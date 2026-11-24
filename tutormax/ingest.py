"""Import the main agent's labels for a chat lesson (max-labels/1) as untrusted input, then log the change."""
import json
import os
import re
from collections import Counter
from datetime import date
from pathlib import Path

from .course import PACK_ID, read_course, select_pack
from .learner import lesson_headings
from .portable import digest, json_bytes, local_path, locked_file, write_atomic
from .trace import EVENTS, ERROR_TYPES, METHODS, RESULTS, compute, read_events, unit_titles
from .workspace import demand

MAX_BYTES, MAX_ATTEMPTS, MAX_TEXT = 2 * 1024 * 1024, 2000, 300
SOURCES = ("chatgpt", "claude", "other")
TOP = {"format", "pack", "session_date", "source", "transcript_sha256", "attempts", "self_reports"}
ATTEMPT = {"turn", "unit", "item", "result", "first_try", "hints", "error_type", "after", "evidence"}
REPORT = {"turn", "unit", "text"}


def words(zh, en):
    return {"zh": zh, "en": en}


def read_labels(path):
    path = Path(path)
    demand(not path.is_symlink() and path.is_file(), "请给出标注文件本身（不能是链接）。 / Give the labels file itself, not a link.")
    data = path.read_bytes()
    demand(len(data) <= MAX_BYTES, "标注文件超过 2 MB。 / The labels file is larger than 2 MB.")
    try:
        labels = json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError) as error:
        raise ValueError("标注文件不是有效的 JSON。 / The labels file is not valid JSON.") from error
    demand(isinstance(labels, dict) and labels.get("format") == "max-labels/1",
           "标注文件的 format 要写 max-labels/1。 / Set format to max-labels/1.")
    demand(set(labels) <= TOP, "标注文件有未知的顶层字段。 / The labels file has unknown top-level fields.")
    demand(isinstance(labels.get("pack"), str) and PACK_ID.fullmatch(labels["pack"]),
           "pack 要写包编号，例如 03。 / Set pack to a pack number such as 03.")
    session = labels.get("session_date")
    demand(isinstance(session, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", session),
           "session_date 用 YYYY-MM-DD。 / Use YYYY-MM-DD for session_date.")
    try:
        date.fromisoformat(session)
    except ValueError as error:
        raise ValueError("session_date 不是有效日期。 / session_date is not a valid date.") from error
    demand(labels.get("source") in SOURCES, "source 写 chatgpt、claude 或 other。 / Set source to chatgpt, claude or other.")
    sha = labels.get("transcript_sha256")
    demand(sha is None or isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha),
           "transcript_sha256 要么不写，要么是 64 位十六进制。 / transcript_sha256 must be 64 hex digits if given.")
    for key in ("attempts", "self_reports"):
        demand(isinstance(labels.get(key, []), list), f"{key} 要是列表。 / {key} must be a list.")
    demand(len(labels.get("attempts", [])) <= MAX_ATTEMPTS, "作答超过 2000 条。 / More than 2000 attempts.")
    return data, labels


def text_ok(value):
    return isinstance(value, str) and value.strip() and len(value) <= MAX_TEXT and "\x00" not in value


def check_attempt(row, units, questions):
    """Return (field, zh, en) for the first problem, or None."""
    if not isinstance(row, dict):
        return "attempt", "不是对象", "not an object"
    unknown = set(row) - ATTEMPT
    if unknown:
        return ", ".join(sorted(unknown)), "未知字段", "unknown field"
    if type(row.get("turn")) is not int or not 0 <= row["turn"] <= 100000:
        return "turn", "要写 0–100000 的整数", "must be a whole number from 0 to 100000"
    unit = row.get("unit")
    if unit not in units:
        return "unit", f"不是这一包 TEACHER.md 的单元（{unit!r}）", f"is not a unit in this pack's TEACHER.md ({unit!r})"
    item = row.get("item")
    if item is not None and item not in questions and not (isinstance(item, str) and re.fullmatch(re.escape(unit) + r"-v[1-9][0-9]{0,2}", item)):
        return "item", f"不是这一包的题号或 {unit} 的变式（{item!r}）", f"is not a question in this pack or a variant of {unit} ({item!r})"
    if row.get("result") not in RESULTS:
        return "result", "要写 correct、partial 或 wrong", "must be correct, partial or wrong"
    if type(row.get("first_try")) is not bool:
        return "first_try", "要写 true 或 false", "must be true or false"
    if type(row.get("hints")) is not int or not 0 <= row["hints"] <= 20:
        return "hints", "要写 0–20 的整数", "must be a whole number from 0 to 20"
    error = row.get("error_type")
    if row["result"] == "correct" and error is not None:
        return "error_type", "答对时要写 null", "must be null for a correct answer"
    if row["result"] != "correct" and error not in ERROR_TYPES:
        return "error_type", "答错或部分答对时要写一个错误类型", "must name an error type when the answer is not correct"
    if row.get("after") not in METHODS:
        return "after", "要写 example、diagram、derivation、analogy 或 none", "must be example, diagram, derivation, analogy or none"
    if not text_ok(row.get("evidence")):
        return "evidence", "要写 1–300 字的学生原话", "must quote the learner in 1–300 characters"
    return None


def check_report(row, units):
    if not isinstance(row, dict) or set(row) - REPORT:
        return "self_report", "不是对象或有未知字段", "not an object or has unknown fields"
    if type(row.get("turn")) is not int or not 0 <= row["turn"] <= 100000:
        return "turn", "要写 0–100000 的整数", "must be a whole number from 0 to 100000"
    if row.get("unit") not in units:
        return "unit", "不是这一包的单元", "is not a unit in this pack"
    if not text_ok(row.get("text")):
        return "text", "要写 1–300 字", "must be 1–300 characters"
    return None


def event_rows(labels, units, questions):
    accepted, skipped = [], []
    common = dict(pack=labels["pack"], session_date=labels["session_date"], source=labels["source"])
    for key, check in (("attempts", lambda row: check_attempt(row, units, questions)),
                       ("self_reports", lambda row: check_report(row, units))):
        for index, row in enumerate(labels.get(key, []), 1):
            problem = check(row)
            if problem:
                field, zh, en = problem
                skipped.append(dict(list=key, index=index, field=field, reason=words(zh, en)))
                continue
            event = dict(common, kind="attempt" if key == "attempts" else "self_report",
                         kc=labels["pack"] + "/" + row["unit"], **row)
            if key == "attempts":
                event["evidence"] = event["evidence"].strip()
            else:
                event["text"] = event["text"].strip()
            event["id"] = digest(json_bytes(event))
            accepted.append(event)
    return accepted, skipped


def keep_copy(pack_path, source, data):
    folder = pack_path / "feedback"
    demand(not folder.is_symlink(), "feedback 需要是普通文件夹。 / feedback must be a regular folder.")
    folder.mkdir(exist_ok=True)
    target = folder / source.name
    if source.resolve() == target.resolve():
        return target
    if target.exists():
        if target.read_bytes() == data:
            return target
        target = folder / f"{source.stem}-{digest(data)[:8]}{source.suffix}"
    write_atomic(target, data)
    return target


def append_events(home, events):
    path = local_path(home, EVENTS)
    demand(not path.exists() or path.is_file(), "learner/events.jsonl 需要是普通文件。 / Use a regular learner/events.jsonl.")
    with locked_file(path, "a+b") as stream:
        known = set()
        for line in stream:
            try:
                known.add(json.loads(line.decode("utf-8")).get("id"))
            except (ValueError, AttributeError, RecursionError):
                continue
        fresh = [event for event in events if event["id"] not in known]
        if fresh:
            stream.seek(0, os.SEEK_END)
            if stream.tell():
                stream.seek(-1, os.SEEK_END)
                if stream.read(1) != b"\n":
                    stream.write(b"\n")
            stream.write(b"".join(json.dumps(event, ensure_ascii=False, sort_keys=True).encode("utf-8") + b"\n"
                                  for event in fresh))
            stream.flush()
            os.fsync(stream.fileno())
    return fresh


def log_entry(home, pack, language, as_of, before, after, fresh):
    zh = language != "en"
    attempts = [event for event in fresh if event["kind"] == "attempt"]
    reports = len(fresh) - len(attempts)
    old = {row["kc"]: row["p_now"] for row in before["knowledge"]}
    new = {row["kc"]: row for row in after["knowledge"]}
    touched = sorted({event["kc"] for event in attempts}, key=lambda kc: (int(kc.split("/")[0]), kc))
    lines = [f"## {as_of.isoformat()} · " + (f"第 {pack} 包" if zh else f"Pack {pack}"), ""]
    lines.append((f"- 作答 {len(attempts)} 次，自报「懂了」{reports} 次（不计入）。" if zh else
                  f"- {len(attempts)} attempts; {reports} self-reports (not counted)."))
    for kc in touched:
        ids = ", ".join(event["id"][:8] for event in attempts if event["kc"] == kc)
        start = old.get(kc, 0.2)
        lines.append((f"- {kc} 掌握 {start:.2f} → {new[kc]['p_now']:.2f}（依据 {ids}）" if zh else
                      f"- {kc} mastery {start:.2f} → {new[kc]['p_now']:.2f} (evidence {ids})"))
    weak = after["weak"][:5]
    if weak:
        parts = ", ".join(f"{kc} {new[kc]['p_now']:.2f}" for kc in weak)
        lines.append(("- 薄弱点：" if zh else "- Weak points: ") + parts)
        lines.append(("- 下一包：开场复习 " if zh else "- Next pack: open with a review of ") + ", ".join(weak))
    errors = Counter(event["error_type"] for event in attempts if event["error_type"])
    if errors:
        kind, count = sorted(errors.items(), key=lambda pair: (-pair[1], pair[0]))[0]
        ids = ", ".join(event["id"][:8] for event in attempts if event["error_type"] == kind)
        lines.append((f"- 下一包多出针对 {kind} 错误的变式（{count} 次，依据 {ids}）。" if zh else
                      f"- Next pack: add variants that target {kind} errors ({count}, evidence {ids})."))
    if not weak and not errors:
        lines.append("- 这一节没有新的薄弱点。" if zh else "- No new weak points from this lesson.")
    path = local_path(home, "learner/log.md")
    text = path.read_text(encoding="utf-8") if path.exists() else ("# 教学日志 / Teaching log\n" if zh else "# Teaching log\n")
    write_atomic(path, (text.rstrip("\n") + "\n\n" + "\n".join(lines) + "\n").encode("utf-8"))


def ingest(home, labels_path, pack_id=None):
    read_course(home)
    learner = local_path(home, "learner")
    demand(learner.is_dir(), "学习档案还没打开：先运行 setup --done learner。 / "
                             "The learner record is off. Run setup --done learner first.")
    data, labels = read_labels(labels_path)
    demand(pack_id is None or pack_id == labels["pack"],
           f"标注写的是第 {labels['pack']} 包，不是第 {pack_id} 包。 / The labels are for pack {labels['pack']}, not {pack_id}.")
    pack = select_pack(home, labels["pack"])
    headings = lesson_headings(pack.path)
    units, questions = headings["TEACHER.md"], headings["PRACTICE.md"]
    demand(units, "这一包的 TEACHER.md 还没有单元。 / This pack's TEACHER.md has no units yet.")
    accepted, skipped = event_rows(labels, units, questions)
    copy = keep_copy(pack.path, Path(labels_path), data)
    before_events = read_events(home)
    fresh = append_events(home, accepted)
    as_of = date.fromisoformat(labels["session_date"])
    if fresh:
        events = read_events(home)
        titles = unit_titles(home, sorted({event["pack"] for event in events}))
        scope = json.loads((pack.path / "scope.json").read_bytes())
        log_entry(home, labels["pack"], scope.get("language"), as_of,
                  compute(before_events, as_of, titles), compute(events, as_of, titles), fresh)
    return dict(schema=1, pack=labels["pack"], accepted=len(accepted), new=len(fresh),
                duplicates=len(accepted) - len(fresh), skipped=skipped,
                copy=copy.relative_to(home).as_posix())


def render(report, lang):
    zh = lang != "en"
    lines = [(f"第 {report['pack']} 包：新导入 {report['new']} 条，重复 {report['duplicates']} 条，跳过 {len(report['skipped'])} 条。" if zh else
              f"Pack {report['pack']}: {report['new']} new, {report['duplicates']} duplicates, {len(report['skipped'])} skipped.")]
    for row in report["skipped"]:
        lines.append((f"  跳过 {row['list']} 第 {row['index']} 条 · {row['field']} {row['reason']['zh']}" if zh else
                      f"  Skipped {row['list']} #{row['index']} · {row['field']} {row['reason']['en']}"))
    lines.append(("标注已存到 " if zh else "Labels saved at ") + report["copy"])
    if report["new"]:
        lines.append("已更新 learner/log.md。接下来运行 trace 查看掌握情况。" if zh else
                     "Updated learner/log.md. Run trace to see mastery.")
    return "\n".join(lines)


def ingest_command(home, labels, pack_id, as_json, lang):
    report = ingest(home, labels, pack_id)
    print(json_bytes(report).decode("utf-8"), end="") if as_json else print(render(report, lang or "zh"))
    return 0

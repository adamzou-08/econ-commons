"""Append local observations and derive the next lesson from independent attempts."""
import json
import os
import re
import sys
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from .portable import digest, json_bytes, local_file
from .workspace import HEADING, demand, nonempty, segment_label


KINDS = ("attempt", "hint", "feedback", "self_report")
RESULTS = {"correct": "答对", "partial": "部分答对", "wrong": "答错"}
STATES = {"mastered": "已掌握", "consolidate": "需巩固", "reteach": "需补讲", "untouched": "未作答"}
HEADING_WITH_TITLE = re.compile(HEADING.pattern + r"([^\n]*)", HEADING.flags)


def lesson_headings(workspace):
    demand(not workspace.is_symlink(), "请选择实际的工作区目录。 / Choose the workspace folder itself.")
    sections = {}
    for name, prefix in (("TEACHER.md", "U"), ("PRACTICE.md", "Q")):
        try:
            text = local_file(workspace, name).read_bytes().decode("utf-8")
        except (ValueError, OSError) as exc:
            raise ValueError(f"请检查能否读取 {name}。 / Check that {name} can be read. {exc}") from exc
        matches = HEADING_WITH_TITLE.findall(text)
        headings = [key for key, _ in matches]
        demand(len(set(headings)) == len(headings) and all(key.startswith(prefix) for key in headings),
               f"请在 {name} 中使用唯一的 {prefix} 编号。 / Use unique {prefix} headings in {name}.")
        sections[name] = {key: title.strip() for key, title in matches}
    return sections


def lesson_anchors(workspace):
    return {name: list(headings) for name, headings in lesson_headings(workspace).items()}


def validate_content(content, anchors):
    unit, item, kind = (content.get(key) for key in ("unit", "item", "kind"))
    demand(isinstance(unit, str) and unit in anchors["TEACHER.md"],
           "单元编号须与 TEACHER.md 中的标题一致。 / Choose a unit listed in TEACHER.md.")
    demand(isinstance(item, str) and (item in anchors["PRACTICE.md"]
           or re.fullmatch(re.escape(unit) + r"-v[1-9]\d*", item)),
           f"请使用 PRACTICE.md 的题号或本单元的变式编号（如 {unit}-v1）。 / "
           f"Choose a question in PRACTICE.md or a variant of this unit such as {unit}-v1.")
    demand(kind in KINDS, "请选用一种记录类型。 / Choose attempt, hint, feedback or self_report.")
    if kind == "attempt":
        result = content.get("result")
        demand(isinstance(result, str) and result in RESULTS,
               "作答必须注明答对、部分答对或答错。 / Give the attempt a result of correct, partial or wrong.")
    else:
        demand("result" not in content, "只有作答才有结果。 / Give a result only for an attempt.")
    demand(type(content.get("first_try")) is bool, "请注明是否首答。 / Use true or false for first_try.")
    demand(type(content.get("hints")) is int and content["hints"] >= 0,
           "提示次数须为非负整数。 / Give a whole number of hints, zero or more.")
    demand(nonempty(content.get("note")), "请写一句作答或观察依据。 / Add a short note about what happened.")
    demand(content.keys() <= {"unit", "item", "kind", "result", "first_try", "hints", "note"},
           "记录含有未知字段。 / The event contains an unknown field.")


def log_path(workspace):
    folder = workspace / "learner"
    path = folder / "events.jsonl"
    demand(not folder.is_symlink() and (not folder.exists() or folder.is_dir()),
           "请检查工作区里的 learner 文件夹。 / Use a regular learner folder inside the workspace.")
    demand(not path.is_symlink() and (not path.exists() or path.is_file()),
           "请检查 learner/events.jsonl。 / Use a regular file for learner/events.jsonl.")
    return path


@contextmanager
def open_log(path, mode):
    # Hold the lock through the duplicate check, append and flush. Closing
    # the handle releases the OS lock, including when a writer exits early.
    with path.open(mode) as stream:
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK if mode == "a+b" else msvcrt.LK_RLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX if mode == "a+b" else fcntl.LOCK_SH)
        yield stream


def read_events(stream, anchors):
    events = {}
    for number, line in enumerate(stream, 1):
        try:
            event = json.loads(line.decode("utf-8"))
            demand(isinstance(event, dict), "每行应有一个事件。 / Expected one event per line.")
            content = event.copy()
            event_id, stamp = content.pop("id"), content.pop("time")
            validate_content(content, anchors)
            demand(isinstance(stamp, str), "请检查 UTC 时间。 / Check the UTC timestamp.")
            when = datetime.fromisoformat(stamp[:-1] + "+00:00" if stamp.endswith("Z") else stamp)
            demand(when.utcoffset() == timedelta(0), "时间须为 UTC。 / Use a UTC timestamp.")
            demand(event_id == digest(json_bytes(content)), "内容与编号不符。 / The event ID differs from its content.")
            events.setdefault(event_id, event)
        except (KeyError, ValueError, RecursionError) as exc:
            print(f"警告 / Warning · events.jsonl 第 {number} 行已跳过 / Skipped line {number}. {exc}", file=sys.stderr)
    return events


def record_event(workspace, unit, item, kind, note, *, result=None, hints=0, first_try=False):
    anchors = lesson_anchors(workspace)
    content = dict(unit=unit, item=item, kind=kind, note=note, hints=hints, first_try=first_try)
    if result is not None:
        content["result"] = result
    validate_content(content, anchors)
    content["note"] = note.strip()
    # Receipt time belongs to the first save. Retrying the same observation
    # later must find the same ID and preserve the original receipt.
    event_id = digest(json_bytes(content))
    path = log_path(workspace)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    with open_log(path, "a+b") as stream:
        if event_id in read_events(stream, anchors):
            return event_id, False
        stamp = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        event = dict(content, id=event_id, time=stamp)
        separator = b""
        if stream.seek(0, os.SEEK_END):
            stream.seek(-1, os.SEEK_END)
            if stream.read(1) != b"\n":
                separator = b"\n"  # Keep even a damaged last line intact.
        line = json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        stream.write(separator + line + b"\n")
        stream.flush()
        os.fsync(stream.fileno())
    return event_id, True


def unit_progress(unit, events):
    """Replay in append order. A retry may repair an error but cannot earn a first pass."""
    attempted, first_pass, needs_correction, variants = set(), set(), set(), set()
    pending_hints = Counter()
    evidence = []
    for event in events:
        kind, item = event["kind"], event["item"]
        if kind == "self_report":
            continue
        variant = item.startswith(unit + "-v")
        if variant:
            variants.add(item)
        ref = {key: event[key] for key in ("id", "item", "kind", "note")}
        if kind == "hint":
            pending_hints[item] += 1
        elif kind == "attempt":
            first = event["first_try"] and item not in attempted
            hints = max(event["hints"], pending_hints.pop(item, 0))
            result = event["result"]
            ref.update(first_try=first, hints=hints, result=result)
            attempted.add(item)
            if first and result == "wrong":
                needs_correction.add(item)
            if hints == 0 and result == "correct":
                needs_correction.discard(item)
                if first:
                    first_pass.add(item)
        elif not variant:
            continue  # Feedback alone is not an attempt.
        evidence.append(ref)

    qualifying = first_pass & variants if variants else first_pass
    if not attempted:
        status = "untouched"
    elif needs_correction:
        status = "reteach"
        evidence = [ref for ref in evidence if ref["item"] in needs_correction]
    elif qualifying:
        status = "mastered"
        evidence = [ref for ref in evidence if ref["item"] in qualifying and ref.get("first_try")]
    else:
        status = "consolidate"
    variant = None
    if status == "consolidate":
        used = {event["item"] for event in events}
        number = 1
        while f"{unit}-v{number}" in used:
            number += 1
        variant = f"{unit}-v{number}"
    return dict(unit=unit, status=status, evidence=evidence, next_variant=variant)


def unresolved_first_error(evidence):
    return next(ref["item"] for ref in evidence if ref.get("first_try") and ref["result"] == "wrong")


def carry_reason(row):
    evidence = row["evidence"]
    if row["status"] == "reteach":
        item = unresolved_first_error(evidence)
        return dict(zh=f"{item} 首答答错，还没有独立改对。",
                    en=f"The first attempt on {item} was wrong and still needs an independent correction.")

    # Once a variant has been offered, mastery depends on a variant attempt.
    variants = [ref for ref in evidence if ref["item"].startswith(row["unit"] + "-v")]
    relevant = variants or evidence
    attempt = next((ref for ref in reversed(relevant) if ref["kind"] == "attempt"), None)
    if attempt is not None:
        item, result = attempt["item"], attempt["result"]
        if result == "partial":
            return dict(zh=f"{item} 部分答对。", en=f"The answer to {item} was partially correct.")
        if result == "wrong":
            return dict(zh=f"{item} 最近一次作答有误。", en=f"The latest attempt on {item} was incorrect.")
        if attempt["hints"]:
            return dict(zh=f"{item} 在提示后答对。", en=f"{item} was answered correctly with hints.")
    item = attempt["item"] if attempt is not None else relevant[-1]["item"]
    return dict(zh=f"{item} 还缺无提示首答答对的记录。",
                en=f"{item} has no recorded first-try correct answer without hints.")


def next_lesson(units):
    for status in ("reteach", "consolidate", "untouched"):
        row = next((row for row in units if row["status"] == status), None)
        if row is None:
            continue
        unit, variant = row["unit"], row["next_variant"]
        if status == "reteach":
            item = unresolved_first_error(row["evidence"])
            reason = dict(zh=f"补讲 {unit}。{item} 首答出错，还需要独立改对。",
                          en=f"Revisit {unit}. The first-try error on {item} still needs an independent correction.")
        elif status == "consolidate":
            reason = dict(zh=f"巩固 {unit}。请 AI 出一道新变式 {variant}，检验能否独立一次做对。",
                          en=f"Consolidate {unit}. Ask for a fresh variant ({variant}) to check for a first-try answer without hints.")
        else:
            reason = dict(zh=f"开始 {unit}。这是第一个尚无作答记录的单元。",
                          en=f"Start {unit}. It is the first unit without an attempt.")
        return dict(unit=unit, action="advance" if status == "untouched" else status, variant=variant, reason=reason)
    if units:
        return dict(unit=None, action="complete", variant=None,
                    reason=dict(zh="所有单元都已掌握。", en="All units are mastered."))
    return dict(unit=None, action="prepare", variant=None,
                reason=dict(zh="请先在 TEACHER.md 写下单元。", en="Add the units to TEACHER.md first."))


def progress(workspace, anchors=None):
    if anchors is None:
        anchors = lesson_anchors(workspace)
    path = log_path(workspace)
    by_unit = defaultdict(list)
    try:
        with open_log(path, "rb") as stream:
            for event in read_events(stream, anchors).values():
                by_unit[event["unit"]].append(event)
    except FileNotFoundError:
        pass  # Existing workspaces have no log until the first observation.
    units = [unit_progress(unit, by_unit[unit]) for unit in anchors["TEACHER.md"]]
    counts = dict.fromkeys(STATES, 0)
    for row in units:
        counts[row["status"]] += 1
    return dict(schema=1, units=units, counts=counts, next=next_lesson(units))


def teach_summary(workspace, anchors):
    try:
        report = progress(workspace, anchors)
    except (OSError, ValueError) as exc:
        # Access to optional learner notes must never become a lesson gate.
        reason = dict(zh="暂时无法读取学习记录，请检查 learner/events.jsonl。",
                      en="Learning records could not be read. Check learner/events.jsonl.")
        print(f"警告 / Warning · {reason['zh']} / {reason['en']} {exc}", file=sys.stderr)
        return dict(counts=dict.fromkeys(STATES), next=dict(unit=None, action="unavailable", variant=None, reason=reason))
    return dict(counts=report["counts"], next=report["next"])


def suggestion_line(suggestion, lang):
    return ("下一节 · " if lang == "zh" else "Next lesson · ") + suggestion["reason"][lang]


def render_progress(report, languages):
    def label(zh, en):
        return " / ".join(zh if lang == "zh" else en for lang in languages)

    lines = [report["label"]] if "label" in report else []
    for row in report["units"]:
        status = row["status"]
        heading = row["unit"] + " · " + label(f"{STATES[status]}（{status}）", status)
        if row["next_variant"]:
            heading += " · " + label("新变式", "Fresh variant") + " " + row["next_variant"]
        lines.append(heading)
        for ref in row["evidence"]:
            if ref["kind"] == "attempt":
                zh, en = ("首答", "first try") if ref["first_try"] else ("再次作答", "retry")
                hints, result = ref["hints"], ref["result"]
                detail = label(f"{zh}，{hints} 次提示，{RESULTS[result]}", f"{en}, hints {hints}, {result}")
            elif ref["kind"] == "hint":
                detail = label("提示", "hint")
            else:
                detail = label("反馈", "feedback")
            lines.append(f"  {ref['item']} · {detail} · {ref['note']} [{ref['id'][:12]}]")
    lines.append(" / ".join(suggestion_line(report["next"], lang) for lang in languages))
    return "\n".join(lines)


def record_command(args):
    try:
        hints = int(args.hints)
    except ValueError as exc:
        raise ValueError("提示次数须为非负整数。 / Give a whole number of hints, zero or more.") from exc
    event_id, added = record_event(args.workspace, args.unit, args.item, args.kind, args.note,
                                  result=args.result, hints=hints, first_try=args.first_try)
    message = "已记录 / Recorded" if added else "已记录过 / Already recorded"
    print(f"{message} · {event_id}")
    return 0


def progress_command(workspace, as_json, lang):
    report = progress(workspace)
    report["label"] = segment_label(workspace)
    if as_json:
        print(json_bytes(report).decode("utf-8"), end="")
    else:
        print(render_progress(report, [lang] if lang else ["zh", "en"]))
    return 0

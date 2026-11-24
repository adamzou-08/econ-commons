"""Knowledge tracing from labelled chat attempts: BKT per knowledge component, forgetting, weak points, profile.

Read-only and recomputable: the same events and date always give the same result.
Method: an LLM labels each attempt, then classic knowledge tracing scores it
(Scarlatos & Lan, LAK 2025, https://arxiv.org/html/2409.16490v2). Parameters follow docs/design/max-v2.md section 10.
"""
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta

from .course import PACK_ID, read_course
from .learner import lesson_headings
from .portable import json_bytes, local_path, locked_file

P_INIT, P_LEARN, P_SLIP, P_GUESS = 0.2, 0.15, 0.1, 0.2
BASE_HALF_LIFE, MAX_HALF_LIFE = 3, 60
REVIEW_AT, WEAK_BELOW, MIN_SAMPLE, MAX_REVIEW_FIRST = 0.7, 0.6, 5, 5
PARAMS = dict(p_init=P_INIT, p_learn=P_LEARN, p_slip=P_SLIP, p_guess=P_GUESS, base_half_life_days=BASE_HALF_LIFE,
              max_half_life_days=MAX_HALF_LIFE, review_at=REVIEW_AT, weak_below=WEAK_BELOW, min_sample=MIN_SAMPLE)
RESULTS = ("correct", "partial", "wrong")
ERROR_TYPES = ("concept", "procedure", "arithmetic", "sign", "notation", "reading", "other")
METHODS = ("example", "diagram", "derivation", "analogy", "none")
EVENTS = "learner/events.jsonl"


def observation(event):
    """1 = first try, no hints, correct; 0.5 = retry correct, hinted correct or partial; 0 = wrong."""
    if event["result"] == "wrong":
        return 0.0
    if event["result"] == "correct" and event["hints"] == 0 and event["first_try"]:
        return 1.0
    return 0.5


def bkt_step(p, o):
    correct = p * (1 - P_SLIP) / (p * (1 - P_SLIP) + (1 - p) * P_GUESS)
    wrong = p * P_SLIP / (p * P_SLIP + (1 - p) * (1 - P_GUESS))
    posterior = o * correct + (1 - o) * wrong
    return posterior + (1 - posterior) * P_LEARN


def valid_event(event):
    """Shape check for rows read back from events.jsonl (ingest validated them on the way in)."""
    if not isinstance(event, dict) or event.get("kind") not in ("attempt", "self_report"):
        return False
    if not (isinstance(event.get("pack"), str) and PACK_ID.fullmatch(event["pack"])
            and isinstance(event.get("unit"), str) and event.get("kc") == event["pack"] + "/" + event["unit"]
            and isinstance(event.get("session_date"), str) and type(event.get("turn")) is int):
        return False
    try:
        date.fromisoformat(event["session_date"])
    except ValueError:
        return False
    if event["kind"] == "self_report":
        return True
    return (event.get("result") in RESULTS and type(event.get("first_try")) is bool
            and type(event.get("hints")) is int and 0 <= event["hints"] <= 20
            and event.get("error_type") in (None, *ERROR_TYPES) and event.get("after") in METHODS)


def read_events(home):
    """All valid events in file order; damaged lines are skipped with a warning."""
    path = local_path(home, EVENTS)
    if not path.exists():
        return []
    events = []
    with locked_file(path, "rb") as stream:
        for number, line in enumerate(stream, 1):
            try:
                event = json.loads(line.decode("utf-8"))
            except (ValueError, RecursionError):
                event = None
            if valid_event(event):
                events.append(event)
            elif line.strip():
                print(f"警告 / Warning · {EVENTS} 第 {number} 行已跳过 / Skipped line {number}.", file=sys.stderr)
    return events


def ordered(events):
    return sorted(enumerate(events), key=lambda pair: (pair[1]["session_date"], pair[1]["turn"], pair[0]))


def unit_titles(home, packs):
    titles = {}
    for pack in packs:
        try:
            headings = lesson_headings(local_path(home, "packs/" + pack))["TEACHER.md"]
        except (OSError, ValueError):
            continue
        titles.update({f"{pack}/{unit}": title for unit, title in headings.items()})
    return titles


def knowledge(events, as_of):
    rows = defaultdict(lambda: dict(p=P_INIT, attempts=0, last=None, mastered_days=set(), ids=[]))
    for _, event in ordered(events):
        if event["kind"] != "attempt":
            continue
        row = rows[event["kc"]]
        row["p"] = bkt_step(row["p"], observation(event))
        row["attempts"] += 1
        row["last"] = max(row["last"] or event["session_date"], event["session_date"])
        row["ids"].append(event["id"])
        if event["result"] == "correct" and event["hints"] == 0:
            row["mastered_days"].add(event["session_date"])
    result = []
    for kc, row in rows.items():
        last = date.fromisoformat(row["last"])
        half_life = min(BASE_HALF_LIFE * 2 ** len(row["mastered_days"]), MAX_HALF_LIFE)
        elapsed = max((as_of - last).days, 0)
        p_now = row["p"] * 2 ** (-elapsed / half_life)
        if row["p"] <= REVIEW_AT:
            review = last
        else:
            review = last + timedelta(days=math.ceil(half_life * math.log2(row["p"] / REVIEW_AT)))
        reasons = []
        if p_now < WEAK_BELOW:
            reasons.append("low")
        if as_of >= review:
            reasons.append("due")
        pack, unit = kc.split("/", 1)
        result.append(dict(kc=kc, pack=pack, unit=unit, p=round(row["p"], 4), p_now=round(p_now, 4),
                           half_life_days=half_life, last_practice=row["last"], review_on=review.isoformat(),
                           attempts=row["attempts"], weak=bool(reasons), reasons=reasons, evidence=row["ids"]))
    return sorted(result, key=lambda row: (int(row["pack"]), row["kc"]))


def share(part, whole):
    return round(part / whole, 4) if whole else None


def profile(events):
    """Statistics only; a figure needs at least MIN_SAMPLE attempts behind it."""
    attempts = [event for event in events if event["kind"] == "attempt"]
    firsts = [event for event in attempts if event["first_try"]]
    corrects = [event for event in attempts if event["result"] == "correct"]
    errors = [event for event in attempts if event["result"] != "correct" and event["error_type"]]
    stats = dict(attempts=len(attempts), self_reports=sum(event["kind"] == "self_report" for event in events))
    if len(firsts) >= MIN_SAMPLE:
        stats["first_try_accuracy"] = share(sum(e["result"] == "correct" and e["hints"] == 0 for e in firsts), len(firsts))
    if len(corrects) >= MIN_SAMPLE:
        stats["hint_dependence"] = share(sum(e["hints"] > 0 for e in corrects), len(corrects))
    if len(errors) >= MIN_SAMPLE:
        counts = Counter(event["error_type"] for event in errors)
        stats["error_types"] = {kind: share(counts[kind], len(errors)) for kind in ERROR_TYPES if counts[kind]}
    by_method = defaultdict(list)
    for event in attempts:
        by_method[event["after"]].append(event)
    methods = {method: share(sum(e["result"] == "correct" and e["hints"] == 0 for e in rows), len(rows))
               for method, rows in sorted(by_method.items()) if len(rows) >= MIN_SAMPLE}
    if methods:
        stats["independent_correct_after"] = methods
    return stats


def compute(events, as_of, titles=None):
    rows = knowledge(events, as_of)
    for row in rows:
        row["title"] = (titles or {}).get(row["kc"], "")
    weak = sorted((row for row in rows if row["weak"]), key=lambda row: (row["p_now"], row["kc"]))
    return dict(schema=1, as_of=as_of.isoformat(), params=PARAMS, knowledge=rows,
                weak=[row["kc"] for row in weak], profile=profile(events))


def trace(home, as_of=None):
    read_course(home)
    events = read_events(home)
    as_of = as_of or date.today()
    return compute(events, as_of, unit_titles(home, sorted({event["pack"] for event in events})))


def review_first(home, as_of=None):
    """Weak points for the next pack's opening review; empty without a learner folder or events."""
    if not local_path(home, "learner").is_dir():
        return []
    report = trace(home, as_of)
    rows = {row["kc"]: row for row in report["knowledge"]}
    return [dict(kc=kc, title=rows[kc]["title"], p_now=rows[kc]["p_now"], reasons=rows[kc]["reasons"])
            for kc in report["weak"][:MAX_REVIEW_FIRST]]


REASON_WORDS = {"low": ("掌握低于 0.6", "below 0.6"), "due": ("到了复习日期", "due for review")}


def render(report, lang):
    zh = lang == "zh"
    lines = [("截至 " if zh else "As of ") + report["as_of"]]
    if not report["knowledge"]:
        lines.append("还没有作答记录。" if zh else "No attempts recorded yet.")
    for row in report["knowledge"]:
        name = f"{row['kc']} {row['title']}".strip()
        flag = ""
        if row["weak"]:
            words = "、".join(REASON_WORDS[r][0] for r in row["reasons"]) if zh else ", ".join(REASON_WORDS[r][1] for r in row["reasons"])
            flag = (" · 薄弱：" if zh else " · weak: ") + words
        lines.append(f"{name} · " + (f"掌握 {row['p_now']:.2f} · 复习 {row['review_on']} · {row['attempts']} 次作答" if zh else
                                     f"mastery {row['p_now']:.2f} · review {row['review_on']} · {row['attempts']} attempts") + flag)
    stats = report["profile"]
    summary = (f"作答 {stats['attempts']} 次，自报「懂了」{stats['self_reports']} 次（不计入）。" if zh else
               f"{stats['attempts']} attempts; {stats['self_reports']} self-reports (not counted).")
    lines.append(summary)
    if "first_try_accuracy" in stats:
        lines.append((f"首答独立答对率 {stats['first_try_accuracy']:.0%}" if zh else
                      f"First-try independent accuracy {stats['first_try_accuracy']:.0%}"))
    if "hint_dependence" in stats:
        lines.append((f"答对里需要提示的比例 {stats['hint_dependence']:.0%}" if zh else
                      f"Correct answers that needed hints {stats['hint_dependence']:.0%}"))
    if "error_types" in stats:
        parts = ", ".join(f"{kind} {value:.0%}" for kind, value in stats["error_types"].items())
        lines.append(("错误类型 " if zh else "Error types ") + parts)
    if "independent_correct_after" in stats:
        parts = ", ".join(f"{kind} {value:.0%}" for kind, value in stats["independent_correct_after"].items())
        lines.append(("各讲法之后的独立答对率 " if zh else "Independent accuracy after each method ") + parts)
    if stats["attempts"] < MIN_SAMPLE:
        lines.append("样本少于 5 次，暂不写画像。" if zh else "Fewer than 5 attempts, so no profile yet.")
    return "\n".join(lines)


def trace_command(home, as_of, as_json, lang):
    report = trace(home, date.fromisoformat(as_of) if as_of else None)
    if as_json:
        print(json_bytes(report).decode("utf-8"), end="")
    else:
        print(render(report, lang or "zh"))
    return 0

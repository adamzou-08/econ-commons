"""Offline, optional teaching-style comparisons. No model calls or lesson approvals."""
import json
import re
import secrets
from pathlib import Path

from .course import ID, SettingsError, create_directory, nonempty
from .i18n import LANGS, pair, tr
from .pedagogy import DEFAULT_STYLE, SECTIONS, comparison_styles, scan_style, section_names, unique_fields
from .portable import digest, json_bytes, local_file, local_path, locked_file, read_submission, reject_link, write_atomic

ARMS = ("baseline", "candidate")
FOLLOWUP_ACTIONS = ("same_route", "finer")
MAX_BYTES = 2 * 1024 * 1024
HEX_ID = re.compile(r"[0-9a-f]{24}\Z")
SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "style-test"


def require(condition, key="input.invalid", **params):
    if not condition:
        raise SettingsError(key, **params)


def fields(row, names):
    return isinstance(row, dict) and set(row) == set(names.split())


def plain(value, limit=4096):
    return nonempty(value) and len(value) <= limit and "\0" not in value


def index_rows(rows, keys, optional=None):
    require(isinstance(rows, list), "style.suite")
    result = {}
    for row in rows:
        shape = fields(row, keys) or (optional and fields(row, keys + " " + optional))
        require(shape and isinstance(row["id"], str) and ID.fullmatch(row["id"])
                and row["id"] not in result, "style.suite")
        result[row["id"]] = row
    return result


def validate_criteria(rows):
    criteria = index_rows(rows, "id criterion")
    require(2 <= len(criteria) <= 5 and all(plain(b["criterion"], 1024) for b in rows), "style.suite")
    require(len({" ".join(b["criterion"].split()).casefold() for b in rows}) == len(rows), "style.suite")
    return criteria


def validate_suite(suite):
    require(fields(suite, "schema settings behaviours cases") and type(suite["schema"]) is int
            and suite["schema"] == 1, "style.suite")
    settings = suite["settings"]
    require(fields(settings, "language model conditions") and settings["language"] in LANGS
            and plain(settings["model"], 128) and plain(settings["conditions"]), "style.suite")
    criteria = validate_criteria(suite["behaviours"])
    cases = index_rows(suite["cases"], "id question reference apply", optional="followup")
    require(4 <= len(cases) <= 32, "style.suite")
    required, questions = set(), set()
    transfers = 0
    for case in cases.values():
        apply = case["apply"]
        require(plain(case["question"]) and plain(case["reference"]) and isinstance(apply, list)
                and all(isinstance(k, str) and k in criteria for k in apply)
                and len(set(apply)) == len(apply), "style.suite")
        question = " ".join(case["question"].split()).casefold()
        if "followup" in case:
            require(plain(case["followup"]) and " ".join(case["followup"].split()).casefold() != question,
                    "style.followup_question")
        questions.add(question)
        transfers += bool(apply)
        required.update(apply)
    require(required == set(criteria) and 2 <= transfers <= len(cases) - 2
            and len(questions) == len(cases), "style.suite")


def parsed_style(data):
    try:
        parts = scan_style(data.decode("utf-8-sig"))
    except UnicodeError as exc:
        raise SettingsError("pedagogy.live_utf8") from exc
    require(plain(parts.teaching_text, 256 * 1024))
    return parts


def observations(parts):
    """For a legacy document, let an independent reader extract criteria before dispatch."""
    fourth = section_names(*SECTIONS[3][:2], "4 ")
    if not parts.behaviours:
        lines = [line for name, lines in parts.sections if name in fourth for line in lines]
        return dict(section4="\n".join(lines)) if lines else dict(legacy_text=parts.teaching_text)
    require(len(parts.behaviours) == 1 and parts.behaviours[0][0] in fourth, "style.declaration")
    try:
        rows = json.loads(parts.behaviours[0][1], object_pairs_hook=unique_fields)
        validate_criteria(rows)
        json_bytes(rows)
    except (ValueError, RecursionError) as exc:
        raise SettingsError("style.declaration") from exc
    return dict(behaviours=rows)


def start(parent, suite, baseline, candidate, author):
    parsed = parsed_style(candidate)
    declared = observations(parsed).get("behaviours")
    if declared is not None:
        if "behaviours" in suite:
            require(validate_criteria(suite["behaviours"]) == validate_criteria(declared), "style.declaration")
        suite = dict(suite, behaviours=declared)
    validate_suite(suite)
    originals = dict(baseline=baseline, candidate=candidate)
    styles = dict(baseline=parsed_style(baseline).teaching_text, candidate=parsed.teaching_text)
    require(styles["baseline"] != styles["candidate"], "style.same")
    root = local_path(parent, "style-tests")
    require(not local_path(root, "course.json").exists(), "style.folder")
    plan = dict(schema=1, suite=suite, author=author, dispatch={}, declared=declared is not None,
                style_sha256={arm: digest(value) for arm, value in originals.items()})
    packets = {}
    for case in suite["cases"]:
        for arm in ARMS:
            key = secrets.token_hex(12)
            packet = dict(schema=1, task=tr(suite["settings"]["language"], "style.teach"),
                          settings=suite["settings"], teaching_style=styles[arm], question=case["question"])
            packets[key] = packet
            plan["dispatch"][key] = dict(case_id=case["id"], arm=arm, prompt_sha256=digest(json_bytes(packet)))
    # Bind the private design, including the random dispatch IDs, to the directory name.
    run_id = digest(json_bytes(plan))[:24]
    run = local_path(root, run_id)
    files = {".gitignore": b"*\n", "private/design.json": json_bytes(plan), "private/lock": b""}
    records = dict(run_id=run_id, answers={}, order=None, report=None)
    if followup_questions(plan):
        records["followups"] = {}
    files["private/records.json"] = seal(records)
    for key, packet in packets.items():
        packet["reply"] = dict(schema=1, run_id=run_id, case_id=plan["dispatch"][key]["case_id"],
                               dispatch_id=key, author_session="", answer="")
        files[f"teach/{key}.json"] = json_bytes(packet)
    create_directory(run, files, ["teach", "private"])
    return run


def request(home, suite_path, draft=False):
    reject_link(home.parent)
    require(home.name.casefold() != "style-tests", "style.folder")
    suite = read_submission(suite_path, 256 * 1024)
    return start(home.parent, suite, *comparison_styles(home, draft))


def demo(parent):
    return start(parent, read_submission(SAMPLE / "style_cases.json"), DEFAULT_STYLE.read_bytes(),
                 (SAMPLE / "style_candidate.md").read_bytes(), "demo-designer")


def check_inputs(run):
    plan = read_submission(local_file(run, "private/design.json"))
    require(digest(json_bytes(plan))[:24] == run.name, "style.changed")
    for key, assignment in plan["dispatch"].items():
        packet = read_submission(local_file(run, f"teach/{key}.json"))
        reply = packet.pop("reply", None)
        require(reply == dict(schema=1, run_id=run.name, case_id=assignment["case_id"],
                              dispatch_id=key, author_session="", answer="")
                and digest(json_bytes(packet)) == assignment["prompt_sha256"], "style.changed")
    return plan


def session_id(value):
    require(plain(value, 128) and value.isprintable(), "style.sessions")
    return value.strip().casefold()


def followup_questions(plan):
    """A second turn is chosen before either arm has seen a question."""
    selected = {c["id"]: c["followup"] for c in plan["suite"]["cases"] if "followup" in c}
    return {key: selected[row["case_id"]] for key, row in plan["dispatch"].items()
            if row["case_id"] in selected}


def answer_digest(first):
    return digest(first["answer"].encode("utf-8"))


def followup_packets(run, plan, records, questions, create):
    """Issue a single batch only after all first answers have been locked."""
    folder = local_path(run, "followup")
    if not questions or set(records["answers"]) != set(plan["dispatch"]):
        require(not create, "style.no_followup")
        return False
    if not folder.exists() and not create:
        require(not records["followups"], "style.changed")
        return False
    files = {}
    task = tr(plan["suite"]["settings"]["language"], "style.teach_followup")
    for key, question in questions.items():
        first = records["answers"][key]
        reply = dict(schema=1, run_id=run.name, case_id=first["case_id"], dispatch_id=key,
                     first_answer_sha256=answer_digest(first), author_session="", answer="")
        files[f"{key}.json"] = json_bytes(dict(schema=1, task=task, question=question, reply=reply))
    if not folder.exists():
        require(not records["followups"], "style.changed")
        create_directory(folder, files, [])
    for name, expected in files.items():
        with local_file(folder, name).open("rb") as packet:
            require(packet.read(len(expected) + 1) == expected, "style.changed")
    return True


def check_answer(run_id, plan, answer, used, *, first=None):
    keys = "schema run_id case_id dispatch_id author_session answer"
    require(fields(answer, keys + (" first_answer_sha256" if first else ""))
            and type(answer["schema"]) is int and answer["schema"] == 1
            and answer["run_id"] == run_id and plain(answer["answer"], 16384), "style.answer")
    key = answer["dispatch_id"]
    require(isinstance(key, str) and key in plan["dispatch"]
            and plan["dispatch"][key]["case_id"] == answer["case_id"], "style.answer")
    author = session_id(answer["author_session"])
    identifying = [run_id, *plan["dispatch"], *plan["style_sha256"].values()]
    if first is None:
        require(author not in used, "style.sessions")
        used.add(author)
    else:
        require(key == first["dispatch_id"] and answer["first_answer_sha256"] == answer_digest(first)
                and author == session_id(first["author_session"]), "style.followup_binding")
        identifying.append(answer["first_answer_sha256"])
    require(not any(k in answer["answer"].casefold() for k in identifying), "style.identifiers")
    return key


def balanced_order(cases):
    """Select the first arm for each pair privately, only once all answers exist."""
    first = [*ARMS] * (len(cases) // 2)
    if len(cases) % 2:
        first.append(secrets.choice(ARMS))
    secrets.SystemRandom().shuffle(first)
    return {case["id"]: arm for case, arm in zip(cases, first)}


def anonymous(order, row):
    return "A" if order[row["case_id"]] == row["arm"] else "B"


def blind_packet(run_id, plan, records):
    suite = plan["suite"]
    answers = {}
    for key, row in plan["dispatch"].items():
        content = records["answers"][key]["answer"]
        if key in records.get("followups", {}):
            content = dict(first=content, second=records["followups"][key]["answer"])
        answers[row["case_id"], anonymous(records["order"], row)] = content
    cases, rows = [], []
    for case in suite["cases"]:
        key = case["id"]
        cases.append(dict(case, answers={label: answers[key, label] for label in ("A", "B")}))
        for label in ("A", "B"):
            checks = [dict(id=b["id"], observed=None, evidence="", reason="") for b in suite["behaviours"]]
            rows.append(dict(case_id=key, anonymous_id=label, behaviours=checks,
                             maths=dict(correct=None, evidence="", reason="")))
            if "followup" in case:
                extra = dict(maths=dict(correct=None, evidence="", reason=""))
                for action in FOLLOWUP_ACTIONS:
                    extra[action] = dict(observed=None, turn=None, evidence="", reason="")
                rows[-1]["followup"] = extra
    packet = dict(schema=1, task=tr(suite["settings"]["language"], "style.judge"),
                  conditions=suite["settings"]["conditions"], behaviours=suite["behaviours"], cases=cases)
    if "followups" in records:
        packet["task"] += "\n" + tr(suite["settings"]["language"], "style.judge_followup")
    packet["reply"] = dict(schema=1, run_id=run_id, review_id=digest(json_bytes(packet))[:24],
                           reviewer_session="", rows=rows)
    return packet


# Width conversion must preserve mathematical distinctions such as x² versus x2.
WIDTH = {value: value - 0xFEE0 for value in range(0xFF01, 0xFF5F)}


def quote_text(value):
    text = " ".join(value.translate(WIDTH).split())
    return re.sub(r"([,;:!?]) +", r"\1", text)


def supported_quote(evidence, answer):
    if not plain(evidence, 1024):
        return False
    quote = quote_text(evidence)
    if quote in answer:
        return True
    parts = re.split(r"(?:…{1,2}|\.{3})", quote)
    if len(parts) == 1:
        return False
    offset = 0
    for part in parts:
        part = part.strip()
        index = answer.find(part, offset)
        if index < 0 or len("".join(part.split())) < 4:
            return False
        offset = index + len(part)
    return True


def check_mark(mark, answer, flag):
    names = "correct evidence reason" if flag == "correct" else "id observed evidence reason"
    if flag == "observed" and fields(mark, "id observed reason") and mark["observed"] is False:
        names = "id observed reason"
    require(fields(mark, names) and type(mark[flag]) is bool and plain(mark["reason"], 1024), "style.evidence")
    if flag == "observed" and not mark[flag] and mark.get("evidence", "") == "":
        return
    require(supported_quote(mark.get("evidence"), answer), "style.evidence")


def check_followup(marks, answers):
    require(fields(marks, "maths " + " ".join(FOLLOWUP_ACTIONS)), "style.report")
    check_mark(marks["maths"], quote_text(answers["second"]), "correct")
    for action in FOLLOWUP_ACTIONS:
        mark = marks[action]
        require(fields(mark, "observed turn evidence reason")
                and type(mark["observed"]) is bool and plain(mark["reason"], 1024), "style.evidence")
        turn = mark["turn"]
        if not mark["observed"] and mark["evidence"] == "":
            require(turn is None, "style.evidence")
            continue
        require(type(turn) is int and turn in (1, 2), "style.evidence")
        source = answers["first" if turn == 1 else "second"]
        require(supported_quote(mark["evidence"], quote_text(source)), "style.evidence")


def check_report(packet, report, excluded):
    template = packet["reply"]
    require(fields(report, "schema run_id review_id reviewer_session rows")
            and report["run_id"] == template["run_id"] and report["review_id"] == template["review_id"]
            and isinstance(report["rows"], list), "style.report")
    require(session_id(report["reviewer_session"]) not in excluded, "style.sessions")
    remaining = {(case["id"], label): value for case in packet["cases"]
                 for label, value in case["answers"].items()}
    criteria = {row["id"] for row in packet["behaviours"]}
    for row in report["rows"]:
        shape = "case_id anonymous_id maths behaviours"
        require((fields(row, shape) or fields(row, shape + " followup")) and plain(row["case_id"])
                and row["anonymous_id"] in ("A", "B") and isinstance(row["behaviours"], list), "style.report")
        answer = remaining.pop((row["case_id"], row["anonymous_id"]), None)
        require(answer is not None and (isinstance(answer, dict) == ("followup" in row)), "style.report")
        if "followup" in row:
            check_followup(row["followup"], answer)
            answer = answer["first"]
        answer = quote_text(answer)
        check_mark(row["maths"], answer, "correct")
        missing = criteria.copy()
        for mark in row["behaviours"]:
            check_mark(mark, answer, "observed")
            require(plain(mark["id"]) and mark["id"] in missing, "style.report")
            missing.remove(mark["id"])
        require(not missing, "style.report")
    require(not remaining, "style.report")


def seal(records):
    return json_bytes(dict(schema=1, sha256=digest(json_bytes(records)), records=records))


def load_records(run, plan, questions):
    saved = read_submission(local_file(run, "private/records.json"), 16 * MAX_BYTES)
    require("records" in saved and digest(json_bytes(saved["records"])) == saved.get("sha256"),
            "style.changed")
    records = saved["records"]
    keys = "run_id answers order report" + (" followups" if questions else "")
    require(fields(records, keys) and records["run_id"] == run.name
            and isinstance(records["answers"], dict), "style.changed")
    used = {plan["author"].strip().casefold()}
    for key, answer in records["answers"].items():
        require(check_answer(run.name, plan, answer, used) == key, "style.changed")
    complete = records["answers"].keys() == plan["dispatch"].keys()
    if questions:
        extra = records["followups"]
        require(isinstance(extra, dict) and extra.keys() <= questions.keys()
                and (not extra or complete), "style.changed")
        for key, reply in extra.items():
            require(check_answer(run.name, plan, reply, used, first=records["answers"][key]) == key,
                    "style.changed")
        complete = complete and extra.keys() == questions.keys()
    if complete:
        order = records["order"]
        require(isinstance(order, dict) and set(order) == {c["id"] for c in plan["suite"]["cases"]}
                and all(arm in ARMS for arm in order.values())
                and abs(2 * list(order.values()).count(ARMS[0]) - len(order)) <= 1, "style.changed")
    else:
        require(records["order"] is None and records["report"] is None, "style.changed")
    return records, used


def summary(plan, records):
    cases = {c["id"]: set(c["apply"]) for c in plan["suite"]["cases"]}
    second_count = sum("followup" in c for c in plan["suite"]["cases"])
    scores = {}
    for arm in ARMS:
        behaviours = {}
        for item in plan["suite"]["behaviours"]:
            count = sum(item["id"] in ids for ids in cases.values())
            behaviours[item["id"]] = dict(observed=0, applicable=count, overused=0, inapplicable=len(cases) - count)
        scores[arm] = dict(maths=dict(correct=0, total=len(cases)), behaviours=behaviours,
                           overuse=dict(count=0, total=sum(b["inapplicable"] for b in behaviours.values())),
                           controls=dict(overused=0, total=sum(not v for v in cases.values())))
        if second_count:
            scores[arm]["followup"] = dict(maths=dict(correct=0, total=second_count),
                                          same_route=0, finer=0, both=0,
                                          correct_to_wrong=[], wrong_to_correct=[])
    mapping = {}
    for row in records["report"]["rows"]:
        key, label = row["case_id"], row["anonymous_id"]
        first = records["order"][key]
        arm = first if label == "A" else next(a for a in ARMS if a != first)
        mapping.setdefault(key, {})[label] = arm
        score = scores[arm]
        score["maths"]["correct"] += row["maths"]["correct"]
        if "followup" in row:
            marks = row["followup"]
            follow = score["followup"]
            first_ok, second_ok = row["maths"]["correct"], marks["maths"]["correct"]
            follow["maths"]["correct"] += second_ok
            if first_ok != second_ok:
                follow["correct_to_wrong" if first_ok else "wrong_to_correct"].append(key)
            for action in FOLLOWUP_ACTIONS:
                follow[action] += marks[action]["observed"]
            follow["both"] += all(marks[action]["observed"] for action in FOLLOWUP_ACTIONS)
        for mark in row["behaviours"]:
            if mark["id"] in cases[key]:
                score["behaviours"][mark["id"]]["observed"] += mark["observed"]
            elif mark["observed"]:
                score["behaviours"][mark["id"]]["overused"] += 1
                score["overuse"]["count"] += 1
        if not cases[key] and any(b["observed"] for b in row["behaviours"]):
            score["controls"]["overused"] += 1
    regression = scores["candidate"]["maths"]["correct"] < scores["baseline"]["maths"]["correct"]
    result = dict(scores=scores, mapping=mapping, style_sha256=plan["style_sha256"], maths_regression=regression)
    if second_count:
        result["followup_maths_regression"] = (scores["candidate"]["followup"]["maths"]["correct"]
                                               < scores["baseline"]["followup"]["maths"]["correct"])
    return result


def accept_answer(run, plan, records, questions, ready, incoming, used):
    if isinstance(incoming, dict) and "first_answer_sha256" in incoming:
        key = incoming.get("dispatch_id")
        require(ready and isinstance(key, str) and key in questions, "style.followup_binding")
        accepted = records["followups"]
        check_answer(run.name, plan, incoming, used, first=records["answers"][key])
    else:
        key = check_answer(run.name, plan, incoming, used)
        accepted = records["answers"]
    require(key not in accepted, "style.duplicate")
    accepted[key] = incoming


def process(run, action, incoming=None):
    """Serialize submissions. Each accepted change replaces exactly one state file."""
    require(HEX_ID.fullmatch(run.name) and run.parent.name == "style-tests", "style.folder")
    reject_link(run.parent)
    with locked_file(local_file(run, "private/lock"), "a+b"):
        plan = check_inputs(run)
        questions = followup_questions(plan)
        records, used = load_records(run, plan, questions)
        answers = records["answers"]
        extra = records.get("followups", {})
        ready = followup_packets(run, plan, records, questions, action == "followup")
        if action == "answer":
            accept_answer(run, plan, records, questions, ready, incoming, used)
            if len(answers) == len(plan["dispatch"]) and len(extra) == len(questions):
                records["order"] = balanced_order(plan["suite"]["cases"])
        pending = sorted(set(plan["dispatch"]) - set(answers))
        pending_second = sorted(set(questions) - set(extra))
        result = dict(schema=1, run_id=run.name, run=str(run), received=len(answers) + len(extra),
                      total=len(plan["dispatch"]) + len(questions))
        if pending:
            require(action in ("answer", "status"), "style.incomplete")
            result.update(status="awaiting_answers", pending=[f"teach/{key}.json" for key in pending])
        elif pending_second:
            require(action in ("answer", "status", "followup"), "style.incomplete")
            if ready:
                result.update(status="awaiting_followup_answers",
                              pending=[f"followup/{key}.json" for key in pending_second])
            else:
                result.update(status="awaiting_followup")
        else:
            packet = blind_packet(run.name, plan, records)
            path = local_path(run, "review.json")
            if path.exists():
                require(read_submission(path, 8 * MAX_BYTES) == packet, "style.changed")
            elif action == "review":
                write_atomic(path, json_bytes(packet))
            if action == "report":
                require(path.is_file(), "style.need_review")
                require(records["report"] is None, "style.duplicate")
                records["report"] = incoming
            if records["report"] is not None:
                check_report(packet, records["report"], used)
                result.update(status="sealed")
                if action == "reveal":
                    result.update(status="revealed", **summary(plan, records))
            else:
                require(action != "reveal", "style.incomplete")
                result.update(status="awaiting_report" if path.exists() else "awaiting_review")
        if action in ("answer", "report"):
            write_atomic(local_file(run, "private/records.json"), seal(records))
        return result


def output(result, lang):
    def say(key, **kwargs):
        return tr(lang, key, **kwargs) if lang else " / ".join(pair(key, **kwargs))

    print(say("style.progress", run=result["run"], received=result["received"], total=result["total"]))
    steps = {"awaiting_answers": "style.next_answer", "awaiting_review": "style.next_review",
             "awaiting_followup": "style.next_followup",
             "awaiting_followup_answers": "style.next_followup_answer",
             "awaiting_report": "style.next_report", "sealed": "style.next_reveal"}
    if result["status"] in steps:
        print(say(steps[result["status"]]))
        for path in result.get("pending", []):
            print(path)
        return
    if result["maths_regression"]:
        print(say("style.regression"))
    if result.get("followup_maths_regression"):
        print(say("style.followup_regression"))
    for arm, score in result["scores"].items():
        print(say("style.score", name=say("style.baseline" if arm == "baseline" else "style.candidate"),
                  correct=score["maths"]["correct"], total=score["maths"]["total"],
                  overused=score["controls"]["overused"], controls=score["controls"]["total"],
                  count=score["overuse"]["count"], opportunities=score["overuse"]["total"]))
        for key, count in score["behaviours"].items():
            print("  " + say("style.count", name=key, **count))
        if "followup" in score:
            follow = score["followup"]
            print("  " + say("style.followup_score", **follow["maths"], same=follow["same_route"],
                             finer=follow["finer"], both=follow["both"]))
            if follow["correct_to_wrong"]:
                print("  " + say("style.followup_lost", cases=", ".join(follow["correct_to_wrong"])))
            if follow["wrong_to_correct"]:
                print("  " + say("style.followup_fixed", cases=", ".join(follow["wrong_to_correct"])))
    print(say("style.limit"))


def style_command(args):
    action = args.operation
    if action == "criteria":
        _, candidate, _ = comparison_styles(args.workspace, args.draft)
        info = observations(parsed_style(candidate))
        if args.json:
            print(json.dumps(dict(schema=1, **info), ensure_ascii=False, separators=(",", ":")))
        elif "behaviours" in info:
            print(json.dumps(info["behaviours"], ensure_ascii=False, indent=2))
        else:
            print(tr(args.lang, "style.criteria") if args.lang else " / ".join(pair("style.criteria")))
            print(info.get("section4") or info["legacy_text"])
        return 0
    if action == "request":
        run = request(args.workspace, args.suite, args.draft)
    elif action == "demo":
        run = demo(local_path(Path.cwd(), "local"))
    else:
        run = args.run
    data = read_submission(args.file, 8 * MAX_BYTES if action == "report" else MAX_BYTES) if action in ("answer", "report") else None
    result = process(run, "status" if action in ("request", "demo") else action, data)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    else:
        output(result, args.lang)
    return 0

"""Measure the Pro full/compact pair offline. Prepare a T-24 experiment only on request."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from tutormax.portable import digest, local_file, local_path, read_submission
from tutormax.style_test import parsed_style, process, session_id, start, validate_suite

# Pro ships as a standalone directory. Never add interpreter artifacts to it.
_previous = sys.dont_write_bytecode
try:
    sys.dont_write_bytecode = True
    from pro.common.pack_tool import appendix_ids, compact_skill, ledger_check, unit_aids
finally:
    sys.dont_write_bytecode = _previous


def aid_selection(use, teacher=None):
    """Use explicit toolbox choices and all marks actually present in a lesson."""
    choices = [item.strip() for item in (use or "").split(",") if item.strip()]
    if teacher is not None:
        units = unit_aids(teacher)
        if not units:
            raise ValueError("No numbered teaching units in the lesson. Check its headings or use --use.")
        choices.extend(item for marks in units.values() for item in marks)
    return list(dict.fromkeys(choices))


def prepare_pair(full, selected, teacher=None):
    """Check that the compact artifact round-trips through Pro's actual appendix reader."""
    plain = full.decode("utf-8-sig")
    compact, kept = compact_skill(plain, selected)
    inventory = appendix_ids(compact)
    if inventory is None:
        raise ValueError("Missing compact appendix")
    appended, retained = inventory
    if (set(appended) != set(kept["rules"] + kept["figures"])
            or not set(selected).issubset(set(appended) | retained)):
        raise ValueError("The compact appendix lost a requested entry")
    problems, warnings = ledger_check(compact, teacher) if teacher is not None else ([], [])
    if problems:
        raise ValueError("\n".join(problems))
    candidate = compact.encode("utf-8")
    before, after = parsed_style(full), parsed_style(candidate)
    if (len(before.sections) < 7 or len(after.sections) < 7
            or any(before.sections[i] != after.sections[i] for i in (0, 1, 2, 5, 6))
            or any(before.sections[i][0] != after.sections[i][0] for i in (3, 4))):
        raise ValueError("A core teaching section changed outside the toolbox")
    raw_size = len(before.teaching_text.encode("utf-8"))
    reduced_size = len(after.teaching_text.encode("utf-8"))
    report = dict(schema=1, status="measured", selected=selected, appendix=kept, warnings=warnings,
                  style_sha256=dict(baseline=digest(full), candidate=digest(candidate)),
                  file_bytes=dict(baseline=len(full), candidate=len(candidate)),
                  teaching_text_bytes=dict(baseline=raw_size, candidate=reduced_size,
                                           saved_per_copy=raw_size - reduced_size))
    return candidate, report


def compare(args):
    teacher = None
    if args.teacher is not None:
        teacher = local_file(args.teacher.parent, args.teacher.name).read_text(encoding="utf-8-sig")
    selected = aid_selection(args.use, teacher)
    full = local_file(ROOT, "pro/common/TEACHING_SKILL.md").read_bytes()
    candidate, result = prepare_pair(full, selected, teacher)
    if teacher is not None and not selected and args.use is None:
        # Legacy plans may predate the annotations. Do not treat missing marks as a measured saving.
        result["status"] = "unmarked_teacher"
        result["warnings"].append("No aid marks found. Check the plan or explicitly choose aids with --use.")
        if args.prepare:
            raise ValueError(result["warnings"][-1])
    if args.cases is None:
        return result
    suite = read_submission(args.cases, 256 * 1024)
    validate_suite(suite)
    count = len(suite["cases"])
    sizes = result["teaching_text_bytes"]
    extra = sum("followup" in case for case in suite["cases"])
    result["planned"] = dict(questions=count, sessions=count * 2, followup_questions=extra,
                             first_responses=count * 2, followup_responses=extra * 2, responses=(count + extra) * 2,
                             teaching_text_bytes=count * (sizes["baseline"] + sizes["candidate"]))
    if args.prepare:
        session_id(args.author_session)
        parent = local_path(Path.cwd(), "local")
        run = start(parent, suite, full, candidate, args.author_session)
        result["experiment"] = process(run, "status")
        result["status"] = result["experiment"]["status"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--use", help="Comma-separated rule and figure IDs as in pack_tool skill")
    parser.add_argument("--teacher", type=Path, help="Read local lesson marks and check the Pro aid ledger")
    parser.add_argument("--cases", type=Path, help="T-24 suite with settings, behaviours and held-out questions")
    parser.add_argument("--prepare", action="store_true", help="Write independent requests under local/style-tests")
    parser.add_argument("--author-session", help="Designer's session ID for the independent review check")
    args = parser.parse_args()
    if args.use is None and args.teacher is None:
        parser.error("Provide --teacher, --use, or both")
    if args.prepare and (args.cases is None or args.author_session is None):
        parser.error("--prepare needs --cases and --author-session")
    try:
        result = compare(args)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())

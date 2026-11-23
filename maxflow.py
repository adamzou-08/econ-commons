"""A small local Max demo: initialise, request reviews, verify and pack a lesson."""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

from portable import digest, json_bytes, local_file, write_atomic, zip_bytes

ROLES = ("coverage-check", "math-check")
DOCUMENTS = ("TEACHER.md", "PRACTICE.md", "ANSWERS.md")
PRIMARY = ("syllabus", "slides")
KINDS = PRIMARY + ("reference", "personal-note")
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}\Z")
HEADING = re.compile(r"^## (U[1-9]\d*|Q[1-9]\d*)(?=\s|$)", re.MULTILINE)


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_ids(rows, field):
    demand(isinstance(rows, list), f"{field} must be a list")
    result = {}
    for row in rows:
        demand(isinstance(row, dict), f"Invalid item in {field}")
        key = row.get("id")
        demand(isinstance(key, str) and ID.fullmatch(key), f"Invalid ID in {field}: {key}")
        demand(key not in result, f"Duplicate ID in {field}: {key}")
        result[key] = row
    return result


def create_workspace(workspace, contents):
    workspace.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=workspace.parent) as staging:
        ready = Path(staging) / "course"
        (ready / "inputs").mkdir(parents=True)
        (ready / "reviews").mkdir()
        (ready / ".gitignore").write_text("*\n", encoding="utf-8")
        for name, data in contents.items():
            write_atomic(ready / name, data)
        if workspace.exists() or workspace.is_symlink():
            raise FileExistsError(f"Choose a new workspace; {workspace} already exists")
        ready.rename(workspace)


def init(workspace, course, language, author):
    demand(all(nonempty(v) for v in (course, language, author)), "Supply a course, language and author session")
    scope = dict(schema=1, course=course, language=language, author_session=author, confirmed=False, sources=[], targets=[])
    contents = dict.fromkeys((*DOCUMENTS, "pedagogy.md"), b"")
    contents["scope.json"] = json_bytes(scope)
    create_workspace(workspace, contents)


def demo(workspace):
    source = Path(__file__).resolve().parent / "examples" / "probability"
    names = ("scope.json", "pedagogy.md", *DOCUMENTS, "inputs/outline.md", "inputs/slides.md")
    contents = {name: local_file(source, name).read_bytes() for name in names}
    create_workspace(workspace, contents)


def citations(entries, available, target):
    demand(isinstance(entries, list), f"{target}: refs must be a list")
    result = set()
    for ref in entries:
        demand(isinstance(ref, dict) and isinstance(ref.get("source"), str) and ref["source"] in available
               and nonempty(ref.get("at")), f"{target}: supply a known source and page/section")
        result.add((ref["source"], ref["at"].strip()))
    return result


def lesson(workspace):
    raw_scope = local_file(workspace, "scope.json").read_bytes()
    scope = json.loads(raw_scope)
    demand(isinstance(scope, dict) and scope.get("schema") == 1, "Expected scope schema 1")
    for key in ("course", "language", "author_session"):
        demand(nonempty(scope.get(key)), f"scope.json needs {key}")
    demand(scope.get("confirmed") is True, "Confirm the scope with the learner first")
    sources = validate_ids(scope.get("sources"), "sources")
    targets = validate_ids(scope.get("targets"), "targets")
    demand(targets, "List at least one confirmed target")
    fingerprints = {"scope.json": digest(raw_scope)}
    primaries = {}
    paths = set()
    for key, source in sources.items():
        demand(source.get("kind") in KINDS and nonempty(source.get("file")), f"{key}: unsupported source or missing file")
        relative = "inputs/" + source["file"]
        item = local_file(workspace, relative)
        demand(item not in paths, f"{key}: source file registered twice")
        paths.add(item)
        content = item.read_bytes()
        demand(content, f"{key}: empty source")
        fingerprints[relative] = digest(content)
        if source["kind"] in PRIMARY:
            primaries[key] = source["kind"]
    basis = "+".join(kind for kind in PRIMARY if kind in primaries.values()) or "learner-goals"
    for key, target in targets.items():
        demand(nonempty(target.get("label")), f"{key}: describe this goal")
        refs = citations(target.get("refs"), sources, key)
        if primaries:
            demand(any(src in primaries for src, _ in refs), f"{key}: add syllabus/slide location or narrow the confirmed scope")
    contents, anchors = {}, {}
    for file in DOCUMENTS:
        data = local_file(workspace, file).read_bytes()
        found = HEADING.findall(data.decode("utf-8"))
        prefix = "U" if file == "TEACHER.md" else "Q"
        demand(found and len(set(found)) == len(found) and all(a.startswith(prefix) for a in found),
               f"{file}: use unique '## {prefix}1 …' headings")
        contents[file], anchors[file], fingerprints[file] = data, found, digest(data)
    demand(set(anchors["PRACTICE.md"]) == set(anchors["ANSWERS.md"]), "Practice and answer Q IDs must match")
    pedagogy = workspace / "pedagogy.md"
    if pedagogy.exists() or pedagogy.is_symlink():
        fingerprints["pedagogy.md"] = digest(local_file(workspace, "pedagogy.md").read_bytes())
    return dict(scope=scope, targets=targets, sources=sources, primary=primaries, basis=basis,
                contents=contents, anchors=anchors, snapshot=digest(json_bytes(fingerprints)))


def template(bundle, role):
    rows = []
    report = dict(schema=1, role=role, snapshot=bundle["snapshot"], reviewer_session="",
                  verdict="pending", unresolved=[], items=rows)
    if role == "coverage-check":
        report["source_checks"] = [{"id": key, "read_range": "", "finding": ""} for key in bundle["primary"]]
        for key in bundle["targets"]:
            rows.append(dict(id=key, status="pending", units=[], questions=[], refs=[], evidence=""))
    else:
        for key in bundle["anchors"]["TEACHER.md"] + bundle["anchors"]["PRACTICE.md"]:
            rows.append(dict(id=key, status="pending", evidence=""))
    return report


def review_request(workspace, role):
    bundle = lesson(workspace)
    return {
        "workspace": str(workspace), "basis": bundle["basis"], "scope": "scope.json",
        "source_files": {key: "inputs/" + source["file"] for key, source in bundle["sources"].items()},
        "documents": list(DOCUMENTS), "instructions": f".claude/agents/{role}.md",
        "report": template(bundle, role),
    }


def anchors_in_report(value, allowed, key):
    demand(isinstance(value, list) and value and all(isinstance(a, str) and a in allowed for a in value),
           f"{key}: cite existing lesson/practice headings")


def reviewed(bundle, role, data):
    demand(isinstance(data, dict) and data.get("schema") == 1 and data.get("role") == role, f"{role}: wrong report type")
    demand(data.get("snapshot") == bundle["snapshot"], f"{role}: stale report; request a new review")
    reviewer = data.get("reviewer_session")
    demand(nonempty(reviewer) and reviewer.strip().casefold() != bundle["scope"]["author_session"].strip().casefold(),
           f"{role}: supply an independent reviewer session")
    demand(data.get("verdict") == "pass" and data.get("unresolved") == [], f"{role}: unresolved or pending")
    rows = validate_ids(data.get("items"), role)
    expected = {r["id"] for r in template(bundle, role)["items"]}
    demand(set(rows) == expected, f"{role}: item IDs must match the current targets or lesson headings")
    for key, row in rows.items():
        demand(row.get("status") == "verified" and nonempty(row.get("evidence")), f"{role}/{key}: missing verified evidence")
        if role == "coverage-check":
            anchors_in_report(row.get("units"), bundle["anchors"]["TEACHER.md"], key)
            anchors_in_report(row.get("questions"), bundle["anchors"]["PRACTICE.md"], key)
            declared = citations(bundle["targets"][key]["refs"], bundle["sources"], key)
            seen = citations(row.get("refs"), bundle["sources"], key)
            demand(declared.issubset(seen), f"{key}: report omits a recorded source location")
            # A dual-source scope requires evidence from both kinds for a verified target.
            covered_kinds = {bundle["primary"][src] for src, _ in seen if src in bundle["primary"]}
            demand(set(bundle["primary"].values()).issubset(covered_kinds), f"{key}: partial source coverage")
    if role == "coverage-check":
        checks = validate_ids(data.get("source_checks"), "source_checks")
        demand(set(checks) == set(bundle["primary"]), "Coverage reviewer must inventory every primary source")
        for key, row in checks.items():
            demand(nonempty(row.get("read_range")) and nonempty(row.get("finding")), f"{key}: document inspected range and findings")
    return reviewer.strip().casefold()


def verify(workspace, bundle):
    reports, sessions, errors = {}, set(), []
    for role in ROLES:
        try:
            data = json.loads(local_file(workspace, f"reviews/{role}.json").read_bytes())
            session = reviewed(bundle, role, data)
            demand(session not in sessions, "Coverage and correctness need separate reviewer sessions")
            sessions.add(session)
            reports[role] = data
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    demand(not errors, " | ".join(errors))
    return reports


def pack(workspace):
    bundle = lesson(workspace)
    reports = verify(workspace, bundle)
    rows = reports["coverage-check"]["items"]
    lines = [f"# {bundle['scope']['course']}", "", "Coverage basis: " + bundle["basis"], "",
             "Confirmed targets and their lesson/practice locations:", ""]
    for item in rows:
        label = bundle["targets"][item["id"]]["label"]
        lines.append(f"- {label} — {', '.join(item['units'] + item['questions'])}")
    members = dict(bundle["contents"])
    members["COVERAGE.md"] = ("\n".join(lines) + "\n").encode()
    members["manifest.json"] = json_bytes({"schema": 1, "snapshot": bundle["snapshot"], "basis": bundle["basis"],
                                          "sha256": {name: digest(data) for name, data in members.items()}})
    data = zip_bytes(members)
    destination = workspace / "exports"
    demand(not destination.is_symlink(), "exports must be a local directory")
    path = destination / f"lesson-{digest(data)[:16]}.zip"
    write_atomic(path, data)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    create = sub.add_parser("init")
    create.add_argument("workspace", type=Path)
    create.add_argument("--course", required=True)
    create.add_argument("--language", default="zh")
    create.add_argument("--author-session", required=True)
    for name in ("demo", "request", "check", "pack"):
        cmd = sub.add_parser(name)
        cmd.add_argument("workspace", type=Path)
        if name == "request":
            cmd.add_argument("role", choices=ROLES)
    args = parser.parse_args()
    try:
        if args.action == "init":
            init(args.workspace, args.course, args.language, args.author_session)
            print(f"Created {args.workspace}; draft scope and lesson, then request both reviews.")
        elif args.action == "demo":
            demo(args.workspace)
            print(f"Copied the original example to {args.workspace}; both reviews are pending.")
        elif args.action == "request":
            print(json_bytes(review_request(args.workspace, args.role)).decode(), end="")
        elif args.action == "check":
            bundle = lesson(args.workspace)
            verify(args.workspace, bundle)
            print(f"PASS {bundle['basis']} {bundle['snapshot']}")
        else:
            print(pack(args.workspace))
    except (ValueError, OSError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

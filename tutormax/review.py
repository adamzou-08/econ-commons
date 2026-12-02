"""Request and verify independent reviews of a frozen lesson."""
import json
import shlex
import sys
from pathlib import Path
from uuid import uuid4

from .course import DOCUMENTS, STYLE, demand, nonempty, select_pack, validate_ids
from .i18n import pair
from .portable import json_bytes, local_file
from .workspace import citations, lesson

ROLES = ("coverage-check", "math-check")


def template(bundle, role):
    rows = []
    report = dict(schema=1, role=role, snapshot=bundle["snapshot"], reviewer_session="",
                  verdict="pending", unresolved=[], items=rows)
    if role == "coverage-check":
        report["source_checks"] = [{"id": key, "read_range": "", "finding": ""} for key in bundle["primary"]]
        if bundle["deferred"]:
            report.update(deferred=[], notes=[])
        for key in bundle["targets"]:
            rows.append(dict(id=key, status="pending", units=[], questions=[], refs=[], evidence=""))
    else:
        for key in bundle["anchors"]["TEACHER.md"] + bundle["anchors"]["PRACTICE.md"]:
            rows.append(dict(id=key, status="pending", evidence=""))
    return report


def review_request(workspace, role, pack_id=None):
    pack = select_pack(workspace, pack_id)
    bundle = lesson(pack)
    folder = pack.path.relative_to(pack.home)
    styles = [name for name in (STYLE, "pedagogy.md") if name in bundle["fingerprints"]]
    report = template(bundle, role)
    report["fingerprints"] = bundle["fingerprints"]
    request = {
        "workspace": str(pack.home), "course_file": "course.json", "pack_id": pack.path.name, "basis": bundle["basis"],
        "scope": (folder / "scope.json").as_posix(), "sources": list(bundle["sources"].values()),
        "source_files": {key: "inputs/" + source["file"] for key, source in bundle["sources"].items()},
        "documents": [(folder / name).as_posix() for name in DOCUMENTS], "pedagogy": styles,
        "instructions": f".claude/agents/{role}.md", "report": report,
    }
    if role == "coverage-check":
        request["deferred"] = bundle["deferred"]
    return request


def request_output(workspace, role, output_format, pack_id=None):
    pack = select_pack(workspace, pack_id)
    request = review_request(pack, role)
    if output_format == "codex-command":
        prompt = shlex.join([Path(sys.executable).as_posix(), "-X", "utf8", "-m", "tutormax", "request", "--codex-prompt",
                             "--pack", pack.path.name, "--", str(pack.home), role])
        return prompt + " | codex exec -s read-only --ephemeral -\n"
    data = json_bytes(request).decode("utf-8")
    if output_format == "codex-prompt":
        return (f"Act as the independent {role} reviewer. Read tutormax/agents/{role}.md for your role. "
                f"Use {role}-{uuid4().hex} for reviewer_session. "
                "Read the files in the specified workspace and return only the completed report JSON.\n\n" + data)
    return data


def anchors_in_report(value, allowed, key):
    demand(isinstance(value, list) and value and all(isinstance(a, str) and a in allowed for a in value),
           f"{key}: cite existing lesson/practice headings")


def review_path(workspace, role):
    return local_file(workspace, f"reviews/{role}.json")


def reviewed(bundle, role, data):
    demand(isinstance(data, dict) and data.get("schema") == 1 and data.get("role") == role, f"{role}: wrong report type")
    demand(data.get("snapshot") == bundle["snapshot"], f"{role}: stale report; request a new review")
    reviewer = data.get("reviewer_session")
    demand(nonempty(reviewer) and reviewer.strip().casefold() != bundle["course"]["author_session"].strip().casefold(),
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
        deferred = data.get("deferred", [])
        deferred_ids = {row["id"] for row in bundle["deferred"]}
        if not (isinstance(deferred, list)
                and all(isinstance(key, str) and key in deferred_ids for key in deferred)
                and len(set(deferred)) == len(deferred)):
            raise ValueError(" / ".join(pair("review.deferred_ids", role=role)))
        checks = validate_ids(data.get("source_checks"), "source_checks")
        demand(set(checks) == set(bundle["primary"]), "Coverage reviewer must inventory every primary source")
        for key, row in checks.items():
            demand(nonempty(row.get("read_range")) and nonempty(row.get("finding")), f"{key}: document inspected range and findings")
    return reviewer.strip().casefold()


def verify(workspace, bundle):
    reports, sessions, errors = {}, set(), []
    for role in ROLES:
        try:
            data = json.loads(review_path(workspace, role).read_bytes())
            session = reviewed(bundle, role, data)
            demand(session not in sessions, "Coverage and correctness need separate reviewer sessions")
            sessions.add(session)
            reports[role] = data
        except (OSError, ValueError, RecursionError) as exc:
            errors.append(str(exc))
    demand(not errors, " | ".join(errors))
    return reports

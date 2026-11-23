"""Request and verify independent reviews of a frozen lesson."""
import json
import shlex
import sys
from pathlib import Path
from uuid import uuid4

from .portable import json_bytes, local_file
from .workspace import DOCUMENTS, citations, demand, lesson, nonempty, validate_ids

ROLES = ("coverage-check", "math-check")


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


def request_output(workspace, role, output_format):
    request = review_request(workspace, role)
    if output_format == "codex-command":
        prompt = shlex.join([Path(sys.executable).as_posix(), "-X", "utf8", "-m", "tutormax", "request", "--codex-prompt",
                             "--", str(workspace), role])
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
            data = json.loads(review_path(workspace, role).read_bytes())
            session = reviewed(bundle, role, data)
            demand(session not in sessions, "Coverage and correctness need separate reviewer sessions")
            sessions.add(session)
            reports[role] = data
        except (OSError, ValueError) as exc:
            errors.append(str(exc))
    demand(not errors, " | ".join(errors))
    return reports

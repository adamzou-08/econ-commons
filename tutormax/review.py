"""Request and verify independent reviews of a frozen lesson."""
import json
import shlex
import sys
from pathlib import Path
from uuid import uuid4

from .course import DOCUMENTS, SHA256, SettingsError, course_lock, demand, nonempty, select_pack, validate_ids
from .i18n import pair
from .portable import digest, json_bytes, local_file, local_path, read_submission, write_atomic
from .workspace import EXCERPTS, HEADING, citations, lesson

# Scope against the sources, maths, and whether a student can follow every step (a simulated student).
ROLES = ("coverage-check", "math-check", "step-check")


def unit_digests(bundle):
    """One digest per U / Q section, so a re-review can focus on the sections that changed."""
    found, layout = {}, {}
    for file in DOCUMENTS:
        text = bundle["contents"][file].decode("utf-8")
        marks = list(HEADING.finditer(text))
        start = marks[0].start() if marks else len(text)
        layout[file] = [digest(text[:start].encode()), [mark.group(1) for mark in marks]]
        for i, mark in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
            key = mark.group(1) + (" answer" if file == "ANSWERS.md" else "")
            found[key] = digest(text[mark.start():end].encode("utf-8"))
    # Unnumbered introductions and section order can affect every unit.
    found["@layout"] = digest(json_bytes(layout))
    return found


def template(bundle, role):
    rows = []
    report = dict(schema=1, role=role, snapshot=bundle["snapshot"], reviewer_session="",
                  verdict="pending", unresolved=[], items=rows)
    if role == "coverage-check":
        report["source_checks"] = [{"id": key, "read_range": "", "finding": ""} for key in bundle["primary"]]
        # Every case the cited sections teach, each tied to a target or a recorded deferral.
        report["inventory"] = []
        if bundle["deferred"]:
            report.update(deferred=[], notes=[])
        for key in bundle["targets"]:
            rows.append(dict(id=key, status="pending", units=[], questions=[], refs=[], claims=[], evidence=""))
    elif role == "step-check":
        report["gaps"] = []
        for key in bundle["anchors"]["TEACHER.md"]:
            rows.append(dict(id=key, status="pending", evidence=""))
    else:
        for key in bundle["anchors"]["TEACHER.md"] + bundle["anchors"]["PRACTICE.md"]:
            rows.append(dict(id=key, status="pending", evidence=""))
    return report


def review_request(workspace, role, pack_id=None):
    pack = select_pack(workspace, pack_id)
    bundle = lesson(pack)
    folder = pack.path.relative_to(pack.home)
    report = template(bundle, role)
    report["fingerprints"] = bundle["fingerprints"]
    report["unit_digests"] = digests = unit_digests(bundle)
    request = {
        "workspace": str(pack.home), "course_file": "course.json", "pack_id": pack.path.name, "basis": bundle["basis"],
        "scope": (folder / "scope.json").as_posix(), "sources": list(bundle["sources"].values()),
        "source_files": {key: "inputs/" + source["file"] for key, source in bundle["sources"].items()},
        "documents": [(folder / name).as_posix() for name in DOCUMENTS], "pedagogy": [bundle["style_path"]] if bundle["style_path"] else [],
        "instructions": f".claude/agents/{role}.md", "report": report,
    }
    if EXCERPTS in bundle["fingerprints"]:
        request["excerpts"] = (folder / EXCERPTS).as_posix()
    if bundle.get("figures") and role != "step-check":
        request["aid_readings"] = sorted((folder / path).as_posix() for path in bundle["fingerprints"]
                                         if path.startswith("aids/") and path.endswith("/readings.json"))
    if role == "coverage-check":
        request["deferred"] = bundle["deferred"]
    request.update(changes_since_last_review(pack, role, bundle, digests))
    return request


def changes_since_last_review(pack, role, bundle, digests):
    """After a fix, point the reviewer at the sections that changed instead of a full re-read."""
    try:
        previous = json.loads(review_path(pack.path, role).read_bytes())
    except (OSError, ValueError, RecursionError):
        return {}
    if not (isinstance(previous, dict) and previous.get("role") == role and previous.get("snapshot") != bundle["snapshot"]
            and isinstance(previous.get("unit_digests"), dict) and isinstance(previous.get("fingerprints"), dict)):
        return {}
    # Scope, sources, excerpts or teaching style changed: everything needs a fresh look.
    def inputs(fingerprints):
        return {name: value for name, value in fingerprints.items() if name not in DOCUMENTS}

    if inputs(previous["fingerprints"]) != inputs(bundle["fingerprints"]):
        return {}
    old = previous["unit_digests"]
    if (old.keys() != digests.keys() or old.get("@layout") != digests["@layout"]
            or not all(isinstance(v, str) and SHA256.fullmatch(v) for v in old.values())):
        return {}
    try:
        if digest(json_bytes(previous["fingerprints"])) != previous["snapshot"]:
            return {}
        # A partial, failed or malformed report must not be reused as verified evidence.
        reviewed(dict(bundle, snapshot=previous["snapshot"]), role, previous)
    except (ValueError, RecursionError):
        return {}
    changed = [key for key, value in digests.items() if old[key] != value]
    if not changed:
        return {}
    folder = pack.path.relative_to(pack.home)
    return {"changed_units": changed, "previous_report": (folder / "reviews" / f"{role}.json").as_posix()}


def brief_request(request):
    """Keep every judgment and the snapshot ID. The local CLI supplies hash tables."""
    lean = dict(request)
    lean["report"] = {k: v for k, v in request["report"].items() if k not in ("fingerprints", "unit_digests")}
    if lean["report"]["role"] == "step-check":
        lean["documents"] = lean["documents"][:1]
        for key in ("sources", "source_files", "excerpts", "course_file", "scope"):
            lean.pop(key, None)
    return lean


def save_review(home, pack_id, role, source):
    """Bind the unedited reviewer judgments to the exact lesson they reviewed."""
    data = read_submission(source, stream=sys.stdin.buffer if source == Path("-") else None, fenced=True)
    with course_lock(home) as (_, course):
        pack = select_pack(home, pack_id, data=course)
        bundle = lesson(pack)
        reviewer = data.get("reviewer_session")
        if (data.get("role") != role or data.get("snapshot") != bundle["snapshot"]
                or data.get("verdict") not in ("pass", "blocked", "pending")
                or not isinstance(data.get("unresolved"), list) or not isinstance(data.get("items"), list)
                or not nonempty(reviewer) or reviewer.strip().casefold() == course["author_session"].strip().casefold()):
            raise SettingsError("review.invalid")
        if data["verdict"] == "pass":
            reviewed(bundle, role, data)
        metadata = dict(fingerprints=bundle["fingerprints"], unit_digests=unit_digests(bundle))
        if any(name in data and data[name] != value for name, value in metadata.items()):
            raise SettingsError("review.invalid")
        for other in ROLES:
            if other == role:
                continue
            try:
                existing = json.loads(review_path(pack.path, other).read_bytes())
            except (OSError, ValueError, RecursionError):
                continue
            if (isinstance(existing, dict) and existing.get("snapshot") == bundle["snapshot"]
                    and nonempty(existing.get("reviewer_session"))
                    and existing["reviewer_session"].strip().casefold() == reviewer.strip().casefold()):
                raise SettingsError("review.independent")
        path = local_path(pack.path, f"reviews/{role}.json")
        write_atomic(path, json_bytes(dict(data, **metadata)))


def request_output(workspace, role, output_format, pack_id=None, *, brief=False):
    pack = select_pack(workspace, pack_id)
    request = review_request(pack, role)
    if output_format == "codex-command":
        prompt = shlex.join([Path(sys.executable).as_posix(), "-X", "utf8", "-m", "tutormax", "request", "--codex-prompt",
                             *(["--brief"] if brief else []), "--pack", pack.path.name, "--", str(pack.home), role])
        return prompt + " | codex exec -s read-only --ephemeral -c model_reasoning_effort=\"medium\" -\n"
    if brief:
        data = json.dumps(brief_request(request), ensure_ascii=False, separators=(",", ":")) + "\n"
    else:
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
            claims = row.get("claims")
            demand(isinstance(claims, list) and claims, f"{key}: map each formula or result to the source that supports it")
            for claim in claims:
                demand(isinstance(claim, dict) and claim.get("unit") in bundle["anchors"]["TEACHER.md"]
                       and nonempty(claim.get("claim")), f"{key}: each claim needs a lesson unit and a statement")
                if bundle["targets"][key]["refs"]:  # goals-only targets have no source to cite
                    citations([{"source": claim.get("source"), "at": claim.get("at")}], bundle["sources"], key)
    if role == "coverage-check":
        deferred = data.get("deferred", [])
        deferred_ids = {row["id"] for row in bundle["deferred"]}
        if not (isinstance(deferred, list)
                and all(isinstance(key, str) and key in deferred_ids for key in deferred)
                and len(set(deferred)) == len(deferred)):
            raise ValueError(" / ".join(pair("review.deferred_ids", role=role)))
        inventory = data.get("inventory")
        sourced = {key for key, target in bundle["targets"].items() if target["refs"]}
        demand(isinstance(inventory, list) and (inventory or not sourced),
               "coverage-check: inventory every case the cited sections teach")
        accounted = set(bundle["targets"]) | deferred_ids
        used = set()
        for entry in inventory:
            demand(isinstance(entry, dict) and nonempty(entry.get("requirement"))
                   and nonempty(entry.get("covered_by")) and entry["covered_by"] in accounted,
                   "coverage-check: tie each inventoried case to a target or a deferral; list the rest in unresolved")
            citations([{"source": entry.get("source"), "at": entry.get("at")}], bundle["sources"], "inventory")
            used.add(entry["covered_by"])
        demand(sourced.issubset(used), "coverage-check: inventory the cited sections of every target")
        checks = validate_ids(data.get("source_checks"), "source_checks")
        demand(set(checks) == set(bundle["primary"]), "Coverage reviewer must inventory every primary source")
        for key, row in checks.items():
            demand(nonempty(row.get("read_range")) and nonempty(row.get("finding")), f"{key}: document inspected range and findings")
    if role == "step-check":
        demand(data.get("gaps") == [], f"{role}: a student could not follow some steps; fill the gaps and review again")
    return reviewer.strip().casefold()


def verify(workspace, bundle):
    reports, sessions, errors = {}, set(), []
    for role in ROLES:
        try:
            data = json.loads(review_path(workspace, role).read_bytes())
            session = reviewed(bundle, role, data)
            demand(session not in sessions, "Each review needs its own reviewer session")
            sessions.add(session)
            reports[role] = data
        except (OSError, ValueError, RecursionError) as exc:
            errors.append(str(exc))
    demand(not errors, " | ".join(errors))
    return reports

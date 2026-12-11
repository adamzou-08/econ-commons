"""Read-only, pack-local map of declared, excerpted, deferred and reviewed material."""
import re

from .course import select_pack, source_registry
from .i18n import text, tr
from .materials import PROBLEMS, problem, purpose
from .portable import digest, json_bytes, local_file, local_path
from .review import verify
from .workspace import (EXCERPTS, citations, confirmation_inputs, lesson_documents, read_scope,
                        recorded_confirmation, scope_entries, scope_inputs, selected_sources)

HEADING = re.compile(r"##\s+(\S+)\s*·\s*(\S+)\s+(.+)")
ROLES = {"syllabus": "usage.syllabus", "slides": "usage.slides", "practice": "usage.practice",
         "reference": "usage.reference", "personal-note": "usage.note"}
STATES = {"declared": "usage.declared", "reviewed": "usage.reviewed", "deferred": "usage.deferred",
          "unassigned": "usage.unassigned", "not_selected": "usage.not_selected", "uncited": "usage.uncited"}


def source_plan(sources, command):
    groups = {}
    for source in sources:
        groups.setdefault(purpose(source), []).append(source["id"])
    # A course can have hundreds of readings. Keep the handoff bounded.
    return dict(ids={k: v[:8] for k, v in groups.items()}, counts={k: len(v) for k, v in groups.items()},
                command=command, action=text("usage.plan") if "practice" in groups else text("usage.plan_basic"))


def excerpts(pack):
    """Index exact citations only. Do not reproduce any body text."""
    if not local_path(pack.path, EXCERPTS).exists():
        return set(), None
    data = local_file(pack.path, EXCERPTS).read_bytes()
    matches, key = set(), None
    for line in data.decode("utf-8-sig").splitlines():
        if line.startswith("## "):
            match = HEADING.fullmatch(line.strip())
            key = match.groups() if match else None
        elif line.strip() and key:
            matches.add(key)
            key = None
    return matches, digest(data)


def evidence(pack, raw, scope, excerpt_hash):
    """Never join old reviews to edited sources, declarations or lesson files."""
    try:
        inputs = scope_inputs(pack, raw, scope)
        expected = confirmation_inputs(scope, inputs[0], inputs[-1], legacy=pack.legacy)
    except (OSError, ValueError):
        return "incomplete", None
    if not scope["confirmed"]:
        return "draft", None
    if recorded_confirmation(pack, scope) != expected:
        return "stale", None
    try:
        bundle = lesson_documents(pack, scope, inputs)
        if bundle["fingerprints"].get(EXCERPTS) == excerpt_hash:
            return "confirmed", verify(pack.path, bundle)["coverage-check"]
    except (OSError, ValueError):
        pass
    return "confirmed", None


def file_issue(pack, source):
    try:
        return problem(local_file(pack.home, "inputs/" + source["file"]))
    except (OSError, ValueError):
        return "unavailable"


def usage(home, pack_id=None):
    pack = select_pack(home, pack_id)
    raw, scope = read_scope(pack)
    registry = source_registry(pack.course["sources"])
    selected = selected_sources(pack, scope)
    targets, later = scope_entries(pack, scope)
    delayed = {row["id"]: row for row in later}
    passages, fingerprint = excerpts(pack)
    state, review = evidence(pack, raw, scope, fingerprint)
    rows = {sid: dict(id=sid, file="inputs/" + src["file"], role=purpose(src), selected=sid in selected,
                      problem=file_issue(pack, src), links=[]) for sid, src in registry.items()}
    links = {}

    def link(key, sid, at):
        at = at.strip()
        token = key, sid, at
        if token not in links:
            link_row = dict(target=key, at=at, excerpt=token in passages, status="unassigned")
            links[token] = link_row
            rows[sid]["links"].append(link_row)
        return links[token]

    for key, entry in list(targets.items()) + list(delayed.items()):
        for sid, at in sorted(citations(entry.get("refs"), registry, key)):
            item = link(key, sid, at)
            if key in delayed:
                item.update(status="deferred", reason=entry["reason"])
            else:
                item.update(status="declared", outside_selection=sid not in selected)

    if review is not None:
        items = {row["id"]: row for row in review["items"]}
        for key, item in items.items():
            for sid, at in sorted(citations(item["refs"], selected, key)):
                link(key, sid, at)["status"] = "reviewed"
            if targets[key]["refs"]:
                for claim in item["claims"]:
                    row = link(key, claim["source"], claim["at"])
                    row["status"] = "reviewed"
                    row.setdefault("claim_units", []).append(claim["unit"])
        for case in review["inventory"]:
            key = case["covered_by"]
            row = link(key, case["source"], case["at"])
            row.setdefault("requirements", []).append(case["requirement"])
            if key in delayed:
                row.update(status="deferred", reason=delayed[key]["reason"])
            else:
                row["status"] = "reviewed"
        for (key, _, _), row in links.items():
            if row["status"] == "reviewed":
                row.update(units=items[key]["units"], questions=items[key]["questions"])
        for check in review["source_checks"]:
            rows[check["id"]]["read_range"] = check["read_range"]

    # Excerpts left behind after editing the scope do not establish coverage.
    for key, sid, at in sorted(passages):
        if sid in registry:
            link(key, sid, at)
    for row in rows.values():
        if not row["links"]:
            row["status"] = "uncited" if row["selected"] else "not_selected"
    goals = {key: item["label"] for key, item in {**targets, **delayed}.items() if isinstance(item.get("label"), str)}
    return dict(schema=1, pack_id=pack.path.name, scope=state, reviewed=review is not None,
                goals=goals, sources=list(rows.values()), deferred_without_refs=[k for k, v in delayed.items() if not v["refs"]])


def render_usage(report, lang):
    states = {"draft": "usage.draft", "stale": "usage.stale", "incomplete": "usage.incomplete", "confirmed": "usage.confirmed"}
    lines = [tr(lang, states[report["scope"]]), tr(lang, "usage.current" if report["reviewed"] else "usage.pending")]
    for row in report["sources"]:
        title = [row["id"], tr(lang, ROLES[row["role"]]), row["file"]]
        if "status" in row:
            title.append(tr(lang, STATES[row["status"]]))
        issue = row["problem"]
        if issue:
            title.append(tr(lang, "usage.unavailable") if issue == "unavailable" else PROBLEMS[issue][int(lang == "en")])
        lines.append(" · ".join(title))
        for item in row["links"]:
            key = item["target"]
            parts = [item["at"], key, report["goals"].get(key, ""), tr(lang, STATES[item["status"]])]
            if item["excerpt"]:
                parts.append(tr(lang, "usage.excerpt"))
            if item.get("outside_selection"):
                parts.append(tr(lang, "usage.not_selected"))
            if item["status"] == "reviewed":
                parts += [", ".join(item["units"]), ", ".join(item["questions"])]
            if "reason" in item:
                parts.append(item["reason"])
            parts.extend(item.get("requirements", []))
            lines.append("  " + " → ".join(filter(None, parts)))
    for key in report["deferred_without_refs"]:
        lines.append(tr(lang, "usage.no_ref", goal=key))
    lines.append(tr(lang, "usage.limit"))
    return "\n".join(lines)


def usage_command(home, pack_id, as_json, lang):
    report = usage(home, pack_id)
    if as_json:
        print(json_bytes(report).decode("utf-8"), end="")
    else:
        print(render_usage(report, lang))
    return 0

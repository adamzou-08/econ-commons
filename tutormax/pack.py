"""Export a reviewed Max lesson as a deterministic ZIP."""
from .chatpack import chat_files
from .course import course_lock, select_pack
from .portable import digest, json_bytes, local_path, write_atomic, zip_bytes
from .progress import record_export
from .review import verify
from .workspace import lesson


def pack(workspace, pack_id=None):
    selected = select_pack(workspace, pack_id)
    if selected.legacy and selected.path == selected.home:
        return export(selected)
    # Serialize publishing with an explicit style refresh, including its exported-pack check.
    with course_lock(selected.home):
        return export(selected)


def export(selected):
    bundle = lesson(selected)
    reports = verify(selected.path, bundle)
    rows = reports["coverage-check"]["items"]
    lines = [f"# {bundle['course']['course']}", "", "Coverage basis: " + bundle["basis"], "",
             "Confirmed targets and their lesson/practice locations:", ""]
    for item in rows:
        label = bundle["targets"][item["id"]]["label"]
        lines.append(f"- {label} — {', '.join(item['units'] + item['questions'])}")
    members = dict(bundle["contents"])
    members.update(bundle["figures"])
    members["COVERAGE.md"] = ("\n".join(lines) + "\n").encode()
    # Teaching in a ChatGPT / Claude chat: start prompt, report format, teaching style, media. Never inputs/ or learner/.
    members.update(chat_files(selected.home, selected.path, bundle["scope"].get("language"), bundle["style_bytes"],
                              has_figures=bool(bundle["figures"])))
    members["manifest.json"] = json_bytes({"schema": 1, "snapshot": bundle["snapshot"], "basis": bundle["basis"],
                                          "sha256": {name: digest(data) for name, data in members.items()}})
    data = zip_bytes(members)
    checksum = digest(data)
    path = local_path(selected.path, f"exports/lesson-{checksum[:16]}.zip")
    write_atomic(path, data)
    if "pedagogy_version" in bundle["scope"]:
        record_export(selected.path, checksum)
    return path

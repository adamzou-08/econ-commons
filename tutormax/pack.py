"""Export a reviewed Max lesson as a deterministic ZIP."""
from .chatpack import chat_files
from .course import select_pack
from .portable import digest, json_bytes, local_path, write_atomic, zip_bytes
from .review import verify
from .workspace import lesson


def pack(workspace, pack_id=None):
    selected = select_pack(workspace, pack_id)
    bundle = lesson(selected)
    reports = verify(selected.path, bundle)
    rows = reports["coverage-check"]["items"]
    lines = [f"# {bundle['course']['course']}", "", "Coverage basis: " + bundle["basis"], "",
             "Confirmed targets and their lesson/practice locations:", ""]
    for item in rows:
        label = bundle["targets"][item["id"]]["label"]
        lines.append(f"- {label} — {', '.join(item['units'] + item['questions'])}")
    members = dict(bundle["contents"])
    members["COVERAGE.md"] = ("\n".join(lines) + "\n").encode()
    # Teaching in a ChatGPT / Claude chat: start prompt, report format, teaching style, media. Never inputs/ or learner/.
    members.update(chat_files(selected.home, selected.path, bundle["scope"].get("language")))
    members["manifest.json"] = json_bytes({"schema": 1, "snapshot": bundle["snapshot"], "basis": bundle["basis"],
                                          "sha256": {name: digest(data) for name, data in members.items()}})
    data = zip_bytes(members)
    path = local_path(selected.path, f"exports/lesson-{digest(data)[:16]}.zip")
    write_atomic(path, data)
    return path

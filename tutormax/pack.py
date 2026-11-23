"""Export a reviewed Max lesson as a deterministic ZIP."""
from .portable import digest, json_bytes, write_atomic, zip_bytes
from .review import verify
from .workspace import demand, lesson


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

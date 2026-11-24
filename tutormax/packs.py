"""Read the shared Pro inventory and prepare a local Max course import."""
import json
from datetime import datetime, timezone

from .portable import digest, json_bytes, local_file


def catalogue(root):
    """List the ready-made course packs in this checkout; an empty list when there are none."""
    try:
        courses = json.loads(local_file(root, "pro/catalogue.json").read_bytes())
    except (OSError, ValueError):
        return []
    if not isinstance(courses, dict):
        return []
    return [{"id": key, "code": row["code"], "title": row["title"]}
            for key, row in sorted(courses.items())
            if isinstance(row, dict) and all(isinstance(row.get(field), str) for field in ("code", "title"))]


def load_pack(root, pack_id):
    """Return the course title, scope sources and workspace files from a checkout."""
    # The Pro builder lives in the checkout. Only pack imports need it.
    from scripts.build_pro import GENERATORS, read_kit

    try:
        kit = read_kit(root)
    except (OSError, ValueError) as error:
        raise ValueError(f"无法读取课程包清单 / Could not read the pack inventory (pro/kit.json). {error}") from error
    if pack_id not in kit["courses"]:
        available = ", ".join(kit["courses"])
        raise ValueError(f"找不到课程包 {pack_id!r}。可用课程包为 {available}。 / "
                         f"Unknown course pack {pack_id!r}. Available packs are {available}.")

    course = kit["courses"][pack_id]
    files = {}
    destinations = set()
    sources, teaching_files, pending = [], [], []
    for entry in kit["entries"]:
        kind = entry.get("max")
        if kind is None or entry["course"] not in ("common", pack_id):
            continue
        name = entry["names"]["zh"]
        if entry["status"] == "gated":
            pending.append({"source": entry["source"], "name": name, "max": kind})
        if entry["status"] != "ready":
            continue

        path = f"pedagogy/{name}" if kind == "pedagogy" else f"inputs/reference/{name}"
        if path.casefold() in destinations:
            raise ValueError(f"课程包中的文件重名 / Duplicate file name in the pack: {path}")
        destinations.add(path.casefold())
        if "generate" in entry:
            data = GENERATORS[entry["generate"]](course, entry["language"])
        else:
            relative = f"pro/{entry['source']}"
            try:
                data = local_file(root, relative).read_bytes()
            except (OSError, ValueError) as error:
                raise ValueError(f"课程包文件缺失或无法读取 / Pack file is missing or unreadable · {relative}") from error
        files[path] = data
        if kind == "pedagogy":
            teaching_files.append(path)
        else:
            sources.append({"id": f"R{len(sources) + 1}", "kind": "reference", "file": f"reference/{name}"})

    files["pack.json"] = json_bytes({
        "id": pack_id,
        "version": kit["version"],
        "imported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": {path: {"sha256": digest(data)} for path, data in files.items()},
        "pending": pending,
    })
    files["pedagogy.md"] = "\n".join([
        "# 讲法 / Teaching approach", "",
        "这里列出从课程包引入的讲法。你可以在本页补充自己的偏好。",
        "This page lists teaching materials from the course pack. Add your own preferences on this page.",
        "", "## 引入的文件 / Imported files", "",
        *(f"- `{path}`" for path in teaching_files),
        "", "## 我自己的补充 / My additions", "",
    ]).encode("utf-8")
    return course["title"], sources, files

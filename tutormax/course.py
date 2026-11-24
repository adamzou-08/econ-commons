"""Course settings, the source registry and numbered lesson packs."""
import json
import math
import re
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from .packs import load_pack
from .portable import digest, json_bytes, local_file, local_path, locked_file, reject_link, relative_parts, write_atomic

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = ("TEACHER.md", "PRACTICE.md", "ANSWERS.md")
STYLE = "pedagogy/TEACHING_SKILL.md"
IMPORTED_STYLE = "pedagogy/11_TEACHING_SKILL.md"
DIRECTORIES = ("inputs/syllabus", "inputs/slides", "inputs/references", "pedagogy", "packs")
OPTIONAL = ("style", "tools", "supplements", "learner")
PRIMARY = ("syllabus", "slides")
KINDS = PRIMARY + ("reference", "personal-note")
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}\Z")
PACK_ID = re.compile(r"(?:0[1-9]|[1-9][0-9]+)\Z")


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


def finite_number(text):
    value = float(text)
    demand(math.isfinite(value), "Expected a finite JSON number")
    return value


def read_object(root, name):
    try:
        raw = local_file(root, name).read_bytes()
        data = json.loads(raw, parse_float=finite_number, parse_constant=finite_number)
        demand(isinstance(data, dict), f"{name} must contain a JSON object")
        # Escaped unpaired surrogates cannot be saved as UTF-8.
        json_bytes(data)
    except (OSError, ValueError, RecursionError) as error:
        raise ValueError(f"无法读取 {name}，请检查文件。 / Could not read {name}. {error}") from error
    return raw, data


def pack_info(workspace):
    path = local_path(workspace, "pack.json")
    if not path.exists():
        return None
    _, data = read_object(workspace, "pack.json")
    demand(isinstance(data, dict) and nonempty(data.get("id")) and nonempty(data.get("version")),
           "pack.json 缺少课程编号或版本。 / The pack ID or version is missing.")
    pending = data.get("pending")
    demand(isinstance(pending, list) and all(isinstance(item, dict) and nonempty(item.get("name")) for item in pending),
           "请检查 pack.json 的待补文件。 / Check the pending files in pack.json.")
    return {"id": data["id"], "version": data["version"], "pending": [item["name"] for item in pending]}


def course_manifest(home, course):
    if course["route"] == "own":
        return None
    manifest = pack_info(home)
    demand(manifest and course["route"] == "ready-made:" + manifest["id"],
           "请检查导入清单。 / Check the course import in pack.json.")
    return manifest


def source_registry(rows):
    registry = validate_ids(rows, "sources")
    files = set()
    for key, row in registry.items():
        name = row.get("file")
        demand(row.get("kind") in KINDS and nonempty(name), f"{key}: unsupported source or missing file")
        relative_parts(name)
        path = Path(name)
        demand(path not in files, f"{key}: source file registered twice")
        files.add(path)
    return registry


def valid_date(value):
    demand(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
           "考试日期用 YYYY-MM-DD。 / Use YYYY-MM-DD for the exam date.")
    try:
        date.fromisoformat(value)
    except ValueError as error:
        raise ValueError("请填写有效的考试日期。 / Enter a valid exam date.") from error


def read_course(home):
    raw, data = read_object(home, "course.json")
    route = data.get("route")
    demand(type(data.get("schema")) is int and data["schema"] == 1 and nonempty(data.get("course"))
           and nonempty(data.get("author_session")) and isinstance(route, str)
           and (route == "own" or route.startswith("ready-made:") and nonempty(route[11:])),
           "请检查 course.json 的版本、课程名、路线和作者。 / Check the course schema, name, route and author.")
    cadence = data.get("cadence")
    demand(isinstance(cadence, dict) and cadence.get("mode") in (None, "weekly", "topic"),
           "请检查 course.json 的学习节奏。 / Check cadence in course.json.")
    if cadence.get("exam_date") is not None:
        valid_date(cadence["exam_date"])
    demand(isinstance(data.get("setup"), dict) and isinstance(data.get("tools", {}), dict),
           "请检查 course.json 的设置。 / Check setup and tools in course.json.")
    demand(all(data["setup"][key] in ("done", "skipped") for key in OPTIONAL if key in data["setup"]),
           "请检查可跳过步骤的状态。 / Use done or skipped for recorded setup steps.")
    if "choices" in data.get("tools", {}):
        choices = data["tools"]["choices"]
        demand(isinstance(choices, list) and all(nonempty(name) for name in choices),
               "请检查工具选择列表。 / Use a list of tool names in course.json.")
    source_registry(data.get("sources"))
    return raw, data


@contextmanager
def course_lock(home):
    # Lock a stable file. course.json itself is replaced by each atomic save.
    lock = local_path(home, ".course.lock")
    if lock.exists():
        demand(lock.is_file(), "课程锁需要普通文件。 / Use a regular course lock file.")
    else:
        read_course(home)  # Refuse damaged settings before creating even a lock file.
    with locked_file(lock, "a+b"):
        yield read_course(home)


@contextmanager
def edit_course(home, *, ensure_folder=None):
    with course_lock(home) as (original, data):
        before = json_bytes(data)
        yield data
        updated = json_bytes(data)
        demand(local_file(home, "course.json").read_bytes() == original,
               "课程设置刚被修改，请重试。 / Course settings changed. Please try again.")
        created = None
        if ensure_folder:
            folder = local_path(home, ensure_folder)
            if not folder.is_dir():
                folder.mkdir()
                created = folder
        try:
            if updated != before:
                write_atomic(home / "course.json", updated)
        except (OSError, ValueError):
            if created is not None:
                created.rmdir()
            raise


def settings(name, author, route, sources):
    return dict(schema=1, course=name, author_session=author, route=route, sources=sources,
                cadence={}, setup={}, tools={}, migrated_from=None)


def confirmation(data):
    return dict(sha256=digest(data), time=datetime.now(timezone.utc).isoformat(timespec="seconds"))


def create_directory(destination, files, directories):
    reject_link(destination.parent)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / "ready"
        staged.mkdir()
        for name in directories:
            (staged / name).mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            write_atomic(local_path(staged, name), data)
        reject_link(destination)
        if destination.exists():
            raise FileExistsError(f"目录已存在，请选新目录。 / Folder already exists: {destination}")
        staged.rename(destination)


def init(home, course, author, *, from_pack=None):
    demand(nonempty(author), "请填写作者会话。 / Supply an author session.")
    if from_pack is None:
        demand(nonempty(course), "请填写课程名称。 / Supply a course name.")
        data, files = settings(course, author, "own", []), {}
    else:
        course, sources, files = load_pack(ROOT, from_pack)
        data = settings(course, author, "ready-made:" + from_pack, sources)
        demand(IMPORTED_STYLE in files, f"课程包缺少讲法 / Teaching file missing: {IMPORTED_STYLE}")
        files[STYLE] = files[IMPORTED_STYLE]
        data["pedagogy_confirmed"] = confirmation(files[STYLE])
        data["setup"]["style"] = "done"
    from .materials import readme_files  # materials imports this module

    files.update({"course.json": json_bytes(data), ".gitignore": b"*\n", **readme_files()})
    create_directory(home, files, DIRECTORIES)


def setup(home, *, cadence=None, exam_date=None, done=None, skip=None):
    demand(any((cadence, exam_date, done, skip)), "请选择要设置的项目。 / Choose a setup option.")
    if exam_date is not None:
        valid_date(exam_date)
    demand(cadence in (None, "weekly", "topic") and done in (None, "learner", "supplements")
           and (skip is None or skip in OPTIONAL) and not (done and skip),
           "请检查设置选项。 / Check the setup options.")
    with edit_course(home, ensure_folder="learner" if done == "learner" else None) as data:
        if cadence:
            data["cadence"]["mode"] = cadence
        if exam_date:
            data["cadence"]["exam_date"] = exam_date
        if done or skip:
            data["setup"][done or skip] = "done" if done else "skipped"


def mandatory_steps(environment_ok, data):
    return dict(environment=environment_ok, course=data is not None,
                materials=bool(data and any(row["kind"] == "syllabus" for row in data["sources"])),
                cadence=bool(data and data["cadence"].get("mode")))


def pack_ids(home):
    folder = local_path(home, "packs")
    ids = []
    for path in folder.iterdir():
        if PACK_ID.fullmatch(path.name):
            reject_link(path)
            demand(path.is_dir(), f"包编号需要目录 / Expected a pack folder: {path.name}")
            ids.append(path.name)
    return sorted(ids, key=int)


@dataclass(frozen=True)
class LessonPack:
    home: Path
    path: Path
    course: dict
    legacy: bool = False


def select_pack(home, pack_id=None, *, data=None):
    """Resolve a course once; reuse that selection through confirmation, review and export."""
    if isinstance(home, LessonPack):
        demand(pack_id is None, "已经选定了包。 / A pack has already been selected.")
        return home
    if data is None:
        _, data = read_course(home)
    if pack_id is None:
        ids = pack_ids(home)
        demand(ids, "请先用 new-pack 建课程包。 / Create a lesson pack with new-pack first.")
        pack_id = ids[-1]
    demand(isinstance(pack_id, str) and PACK_ID.fullmatch(pack_id),
           "包编号格式如 01。 / Use a pack number such as 01.")
    path = local_path(home, "packs/" + pack_id)
    demand(path.is_dir(), f"找不到第 {pack_id} 包。 / Pack {pack_id} does not exist.")
    return LessonPack(home, path, data, pack_id == "01" and data.get("migrated_from") is not None)


def pack_label(pack, scope):
    value = scope.get("label")
    if isinstance(value, str):
        value = value.strip()
        if 0 < len(value) <= 120 and value.splitlines() == [value] and not re.search(r"[\ud800-\udfff]", value):
            return value
    return f"第 {pack.path.name} 包"


def new_pack(home, language, label=None):
    from .doctor import diagnose

    ok = diagnose(ROOT, Path.cwd())["ok"]
    if not ok or not local_path(home, "course.json").exists():
        step = "course" if ok else "environment"
        raise ValueError(f"请先完成设置 / Complete setup first: {step}")
    demand(language in ("zh", "en"), "请为这一包选 zh 或 en。 / Choose zh or en for this pack.")
    if label is not None:
        label = label.strip()
        demand(label and len(label) <= 120 and label.splitlines() == [label],
               "显示名请用一行，最多 120 字。 / Use a single-line label of up to 120 characters.")
    with course_lock(home) as (_, data):
        course_manifest(home, data)
        for step, complete in mandatory_steps(ok, data).items():
            demand(complete, f"请先完成设置 / Complete setup first: {step}")
        ids = pack_ids(home)
        number = int(ids[-1]) + 1 if ids else 1
        path = home / "packs" / f"{number:02d}"
        scope = dict(schema=1, language=language, label=label, targets=[], confirmed=False, sources=[])
        files = {**dict.fromkeys(DOCUMENTS, b""), "scope.json": json_bytes(scope)}
        create_directory(path, files, ["reviews"])
    return path

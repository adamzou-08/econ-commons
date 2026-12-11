"""Course settings, the source registry and numbered lesson packs."""
import json
import math
import re
import tempfile
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path

from .i18n import LANGS, pair, text
from .packs import load_pack
from .portable import digest, json_bytes, local_file, local_path, locked_file, reject_link, relative_parts, write_atomic

ROOT = Path(__file__).resolve().parents[1]
DOCUMENTS = ("TEACHER.md", "PRACTICE.md", "ANSWERS.md")
STYLE = "pedagogy/TEACHING_SKILL.md"
IMPORTED_STYLE = "pedagogy/11_TEACHING_SKILL.md"
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
DIRECTORIES = ("inputs/syllabus", "inputs/slides", "inputs/references", "pedagogy", "packs")
OPTIONAL = ("style", "tools", "supplements", "learner")
PRIMARY = ("syllabus", "slides")
KINDS = PRIMARY + ("reference", "personal-note")
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}\Z")
PACK_ID = re.compile(r"(?:0[1-9]|[1-9][0-9]+)\Z")
CADENCES = ("weekly", "topic")
SWITCHES = ("on", "off")


class SettingsError(ValueError):
    def __init__(self, message_key, **params):
        self.messages = text(message_key, **params)
        super().__init__(" / ".join(self.messages.values()))


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_ids(rows, field):
    if not isinstance(rows, list):
        raise ValueError(" / ".join(pair("course.id_list", field=field)))
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(" / ".join(pair("course.id_item", field=field)))
        key = row.get("id")
        if not isinstance(key, str) or not ID.fullmatch(key):
            raise ValueError(" / ".join(pair("course.invalid_id", field=field, id=key)))
        if key in result:
            raise ValueError(" / ".join(pair("course.duplicate_id", field=field, id=key)))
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


def is_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def valid_date(value):
    if not is_date(value):
        raise SettingsError("settings.use_exam_date")


def valid_tool_name(value):
    return (nonempty(value) and len(value) <= 60 and value.splitlines() == [value]
            and not re.search(r"[\x00\ud800-\udfff]", value))


def require_field(condition, field, hint):
    if not condition:
        raise SettingsError("settings.invalid_field", field=field, repair=text(hint))


def validate_settings(data):
    from .tools import DESCRIPTIONS

    require_field(type(data.get("schema")) is int and data["schema"] == 1, "schema", "settings.use_schema")
    require_field(nonempty(data.get("course")), "course", "settings.use_course_name")
    require_field(nonempty(data.get("author_session")), "author_session", "settings.use_author")
    route = data.get("route")
    require_field(isinstance(route, str) and (route == "own" or route.startswith("ready-made:") and nonempty(route[11:])),
                  "route", "settings.use_route")
    cadence = data.get("cadence")
    require_field(isinstance(cadence, dict), "cadence", "settings.use_object")
    require_field(cadence.get("mode") in (None, *CADENCES), "cadence.mode", "settings.use_cadence")
    exam = cadence.get("exam_date")
    require_field(exam is None or is_date(exam), "cadence.exam_date", "settings.use_exam_date_json")
    setup = data.get("setup")
    require_field(isinstance(setup, dict), "setup", "settings.use_object")
    require_field(type(data.get("quick_start", False)) is bool, "quick_start", "quick.invalid")
    for key in OPTIONAL:
        require_field(key not in setup or setup[key] in ("done", "skipped"), f"setup.{key}", "settings.use_setup_status")
    tools = data.get("tools", {})
    require_field(isinstance(tools, dict), "tools", "settings.use_object")
    choices = tools.get("choices", [])
    require_field(isinstance(choices, list) and all(isinstance(name, str) and name in DESCRIPTIONS for name in choices),
                  "tools.choices", "settings.use_tool_choices")
    other = tools.get("other", [])
    require_field(isinstance(other, list) and all(valid_tool_name(name) for name in other),
                  "tools.other", "settings.use_other_tools")
    require_field(not other or "choices" in tools, "tools.choices", "settings.use_tool_choices")
    if "language_default" in data:
        require_field(data["language_default"] in LANGS, "language_default", "settings.use_language")
    for key in ("learner", "animator"):
        if key in data:
            require_field(data[key] in SWITCHES, key, "settings.use_switch")
    changes = data.get("changes", [])
    require_field(isinstance(changes, list), "changes", "settings.use_changes")
    for i, change in enumerate(changes):
        require_field(isinstance(change, dict) and {"key", "old", "new", "date"} <= change.keys()
                      and nonempty(change["key"]) and is_date(change["date"]), f"changes[{i}]", "settings.use_changes")
    try:
        source_registry(data.get("sources"))
    except ValueError as error:
        raise SettingsError("settings.invalid_sources", detail=error) from error


def read_course(home):
    try:
        raw, data = read_object(home, "course.json")
    except ValueError as error:
        raise SettingsError("settings.read_course", detail=error) from error
    validate_settings(data)
    saved = data.get("pedagogy_confirmed", {})
    if not isinstance(saved, dict):
        raise SettingsError("pedagogy.invalid_version")
    for version in (data.get("pedagogy_version"), saved.get("sha256")):
        if version is not None and (not isinstance(version, str) or not SHA256.fullmatch(version)):
            raise SettingsError("pedagogy.invalid_version")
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


def save_with_course(home, original, course, name, before, after):
    """Commit one related file and its course settings under the caller's course lock."""
    settings_path = local_file(home, "course.json")
    path = local_path(home, name)
    existing = local_file(home, name).read_bytes() if path.exists() else None
    if settings_path.read_bytes() != original or existing != before:
        raise SettingsError("pedagogy.retry_save")
    updated = json_bytes(course)
    if after != before:
        write_atomic(path, after)
    try:
        if updated != original:
            write_atomic(settings_path, updated)
    except (OSError, ValueError):
        if after != before and path.read_bytes() == after:
            if before is None:
                path.unlink()
            else:
                write_atomic(path, before)
        raise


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


def quick_defaults(data, home=None):
    """Only fill unmade choices. Existing preferences and unfinished drafts stay intact."""
    if not data["cadence"].get("mode"):
        data["cadence"]["mode"] = "topic"
    present = {
        "style": data.get("pedagogy_version") or data.get("pedagogy_confirmed"),
        "tools": "choices" in data.get("tools", {}),
        "supplements": False,
        "learner": home is not None and local_path(home, "learner").is_dir() and data.get("learner") != "off",
    }
    for key in OPTIONAL:
        data["setup"].setdefault(key, "done" if present[key] else "skipped")
    # The recording commands enforce this switch, not just the wizard status.
    if data["setup"]["learner"] == "skipped":
        data.setdefault("learner", "off")
    data["quick_start"] = True


def init(home, course, author, *, from_pack=None, quick=False):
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
        data["pedagogy_version"] = data["pedagogy_confirmed"]["sha256"]
        data["setup"]["style"] = "done"
    from .materials import readme_files  # materials imports this module

    if quick:
        quick_defaults(data)
    files.update({"course.json": json_bytes(data), ".gitignore": b"*\n", **readme_files()})
    create_directory(home, files, DIRECTORIES)


def setup(home, *, cadence=None, exam_date=None, done=None, skip=None, quick=False):
    demand(any((cadence, exam_date, done, skip, quick)), "请选择要设置的项目。 / Choose a setup option.")
    if quick and any((cadence, exam_date, done, skip)):
        raise SettingsError("quick.separate")
    if exam_date is not None:
        valid_date(exam_date)
    demand(cadence in (None, "weekly", "topic") and done in (None, "learner", "supplements")
           and (skip is None or skip in OPTIONAL) and not (done and skip),
           "请检查设置选项。 / Check the setup options.")
    with edit_course(home, ensure_folder="learner" if done == "learner" else None) as data:
        if quick:
            quick_defaults(data, home)
        if cadence:
            data["cadence"]["mode"] = cadence
        if exam_date:
            data["cadence"]["exam_date"] = exam_date
        if done or skip:
            data["setup"][done or skip] = "done" if done else "skipped"
            if (done or skip) == "learner" and "learner" in data:
                data["learner"] = "on" if done else "off"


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


def new_pack(home, language=None, label=None):
    from .doctor import diagnose
    from .pedagogy import pack_style

    ok = diagnose(ROOT, Path.cwd())["ok"]
    if not ok or not local_path(home, "course.json").exists():
        step = "course" if ok else "environment"
        raise ValueError(f"请先完成设置 / Complete setup first: {step}")
    if label is not None:
        label = label.strip()
        demand(label and len(label) <= 120 and label.splitlines() == [label],
               "显示名请用一行，最多 120 字。 / Use a single-line label of up to 120 characters.")
    with course_lock(home) as (_, data):
        language = data.get("language_default") if language is None else language
        if language not in LANGS:
            raise SettingsError("settings.choose_pack_language")
        course_manifest(home, data)
        for step, complete in mandatory_steps(ok, data).items():
            demand(complete, f"请先完成设置 / Complete setup first: {step}")
        ids = pack_ids(home)
        number = int(ids[-1]) + 1 if ids else 1
        path = home / "packs" / f"{number:02d}"
        style = pack_style(home, data)
        scope = dict(schema=1, language=language, label=label, targets=[], confirmed=False, sources=[],
                     pedagogy_version=digest(style))
        files = {**dict.fromkeys(DOCUMENTS, b""), "scope.json": json_bytes(scope), "TEACHING_SKILL.md": style}
        create_directory(path, files, ["reviews"])
    return path

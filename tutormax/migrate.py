"""Stage a v1 workspace beside the original and validate it before installing v2."""
import shutil
import stat
import sys
import tempfile
from pathlib import Path

from .course import (
    DIRECTORIES, DOCUMENTS, IMPORTED_STYLE, STYLE, LessonPack, confirmation, demand, pack_ids, pack_info, read_course, read_object,
    select_pack, settings, source_registry,
)
from .pedagogy import describe
from .portable import digest, is_link, json_bytes, local_path, reject_link, write_atomic
from .review import verify
from .workspace import confirmation_inputs, lesson, read_scope, scope_inputs


def legacy_pack(home):
    _, scope = read_object(home, "scope.json")
    demand(all(isinstance(scope.get(key), str) and scope[key].strip() for key in ("course", "author_session")),
           "请检查旧课程名和作者。 / Check the course name and author in the old scope.json.")
    source_registry(scope.get("sources"))
    manifest = pack_info(home)
    route = "ready-made:" + manifest["id"] if manifest else "own"
    course = settings(scope["course"], scope["author_session"], route, scope["sources"])
    course["migrated_from"] = scope.get("schema")
    pack = LessonPack(home, home, course, legacy=True)
    read_scope(pack)
    return pack


def inventory(folder):
    """Detect changes during staging and reject links and special files before copying."""
    result = {}
    pending = [folder]
    while pending:
        path = pending.pop()
        info = path.lstat()
        demand(not is_link(info), f"请移走符号链接 / Symlink in the workspace: {path.name}")
        # Moving the whole tree changes the root's ctime, not its contents.
        signature = (info.st_mode, info.st_ino, info.st_size, info.st_mtime_ns)
        result[path.relative_to(folder)] = signature if path == folder else signature + (info.st_ctime_ns,)
        if stat.S_ISDIR(info.st_mode):
            pending.extend(path.iterdir())
        else:
            demand(stat.S_ISREG(info.st_mode), f"请移走特殊文件 / Move the special file: {path.name}")
    return result


def checked_snapshot(pack):
    try:
        bundle = lesson(pack)
        verify(pack.path, bundle)
    except (ValueError, OSError):
        return None  # Unfinished lessons can migrate too.
    return bundle["snapshot"]


def migrate_settings(pack, reviewed_snapshot):
    home, course = pack.home, pack.course
    raw, scope = read_scope(pack)
    if reviewed_snapshot is not None and scope.get("confirmed_inputs") is None:
        # Two passing reviews bind the old confirmation to these exact bytes.
        # A draft with no evidence still needs the learner to confirm its scope.
        sources, _, _, _, hashes = scope_inputs(pack, raw, scope)
        course["migrated_confirmed_inputs"] = confirmation_inputs(scope, sources, hashes, legacy=True)

    prefs = read_object(home, "progress.json")[1] if (home / "progress.json").exists() else {}
    choices = prefs.get("tool_choices")
    if isinstance(choices, list) or prefs.get("tools") is False:
        course["tools"] = dict(choices=choices if isinstance(choices, list) else [], other=[])
        course["setup"]["tools"] = "done"

    old_style = home / "pedagogy.md"
    imported = home / IMPORTED_STYLE
    target = home / STYLE
    if not target.exists():
        source = old_style
        if course["route"] != "own" and imported.is_file():
            source = imported
        if source.is_file():
            write_atomic(target, source.read_bytes())
    if target.is_file():
        data = target.read_bytes()
        saved = prefs.get("pedagogy_confirmed")
        if isinstance(saved, dict) and saved.get("sha256") == digest(data):
            course["pedagogy_confirmed"] = saved
        elif course["route"] != "own":
            _, manifest = read_object(home, "pack.json")
            files = manifest.get("files")
            original = files.get(IMPORTED_STYLE) if isinstance(files, dict) else None
            if isinstance(original, dict) and original.get("sha256") == digest(data):
                course["pedagogy_confirmed"] = confirmation(data)
        if "pedagogy_confirmed" in course and describe(course, data)["status"] == "confirmed":
            course["setup"]["style"] = "done"
    if (home / "learner").is_dir():
        course["setup"]["learner"] = "done"
    if (home / "supplements.json").is_file():
        read_object(home, "supplements.json")
        course["setup"]["supplements"] = "done"


def assemble(home):
    legacy = legacy_pack(home)
    before = checked_snapshot(legacy)
    if (home / "packs").exists():
        demand(not pack_ids(home), "已有编号的课程包，请核对目录。 / Numbered packs already exist.")
    for folder in DIRECTORIES:
        (home / folder).mkdir(parents=True, exist_ok=True)
    migrate_settings(legacy, before)
    path = home / "packs" / "01"
    path.mkdir()
    for name in ("scope.json", *DOCUMENTS, "reviews", "exports", "sessions", "animations", "media"):
        old = home / name
        if old.exists():
            old.rename(path / name)
    # A v1 event names U/Q inside its single lesson. Preserve those bytes with
    # pack 01; the course-level learner folder is available for v2 labels.
    log = home / "learner/events.jsonl"
    if log.is_file():
        (path / "learner").mkdir()
        log.rename(path / "learner/events.jsonl")
    (path / "reviews").mkdir(exist_ok=True)
    write_atomic(home / "course.json", json_bytes(legacy.course))
    after = checked_snapshot(select_pack(home, "01"))
    demand(before == after, "迁移前后审查结果不同。 / The review result changed during migration.")


def migrate(home):
    reject_link(home)
    # A spelling such as "." or "inputs/.." must still stage beside the
    # workspace. Staging inside the source would copy the staging tree itself.
    home = home.resolve()
    demand(home != home.parent, "请指定课程目录。 / Choose a course directory.")
    demand(home.is_dir(), "请选择原工作区目录。 / Choose the old workspace folder.")
    if local_path(home, "course.json").exists():
        read_course(home)
        return False
    demand((home / "scope.json").is_file(), "找不到旧 scope.json。 / No v1 scope.json was found.")
    original = inventory(home)
    with tempfile.TemporaryDirectory(dir=home.parent) as temporary:
        ready = Path(temporary) / "ready"
        shutil.copytree(home, ready, symlinks=True)
        inventory(ready)
        assemble(ready)
        changed = "原工作区刚有改动，请重试。 / The workspace changed. Please retry."
        demand(inventory(home) == original, changed)
        # Keep the original outside the auto-cleaned staging tree until the new
        # home is installed. Even a failed rollback must never delete user data.
        recovery = Path(tempfile.mkdtemp(prefix=".max-recovery-", dir=home.parent))
        previous = recovery / "original"
        try:
            home.rename(previous)
            try:
                demand(inventory(previous) == original, changed)
                ready.rename(home)
            except BaseException:
                try:
                    previous.rename(home)
                except OSError as error:
                    raise OSError(f"原文件保存在 / Original files preserved at {previous}") from error
                raise
        finally:
            if not previous.exists():
                recovery.rmdir()
        try:
            shutil.rmtree(recovery)
        except OSError:
            print(f"迁移完成，旧副本保存在 / Migration complete. Previous copy kept at {recovery}", file=sys.stderr)
    return True

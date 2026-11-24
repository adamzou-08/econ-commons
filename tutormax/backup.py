"""Create and restore private workspace backups with streaming integrity checks."""
import hashlib
import json
import os
import re
import shutil
import stat
import struct
import tempfile
import zlib
from contextlib import ExitStack, contextmanager, nullcontext
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unicodedata import normalize
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile

from .portable import digest, is_link, json_bytes
from .course import PACK_ID, demand

STAMP = "%Y%m%dT%H%M%S.%fZ"
MANIFEST = "manifest.json"
PAYLOAD = "workspace/"
ROOT_CACHES = {".cache", "build", "dist"}
INVALID_CHARACTERS = re.compile(r'[\x00-\x1f<>:"\\|?*\ud800-\udfff]')
DEVICE_NAMES = re.compile(r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[1-9¹²³]", re.IGNORECASE)


def check_path(name):
    demand(isinstance(name, str) and not any(
        part in ("", ".", "..") or part.endswith((" ", ".")) or INVALID_CHARACTERS.search(part)
        or DEVICE_NAMES.fullmatch(part.split(".", 1)[0].rstrip(" ")) for part in name.split("/")
    ), f"备份内的路径不安全 / Unsafe backup path {name!r}")


def workspace_contents(workspace, include_exports):
    info = workspace.lstat()
    demand(stat.S_ISDIR(info.st_mode) and not is_link(info),
           f"请选择实际的工作区目录 / Choose a workspace directory without a link: {workspace}")
    legacy_exports = not (workspace / "course.json").exists()
    folders = [workspace]
    directories, files = [], []
    while folders:
        folder = folders.pop()
        for path in sorted(folder.iterdir()):
            info = path.lstat()
            directory = stat.S_ISDIR(info.st_mode)
            name = path.relative_to(workspace).as_posix()
            demand(not is_link(info) and (directory or stat.S_ISREG(info.st_mode)),
                   f"请移走链接或特殊文件 / Move links and special files out of the workspace: {name!r}")
            pack_folder = folder.parent == workspace / "packs" and PACK_ID.fullmatch(folder.name)
            export_folder = path.name == "exports" and (pack_folder or (legacy_exports and folder == workspace))
            if directory and (path.name == "__pycache__" or (folder == workspace and path.name in ROOT_CACHES)
                              or (not include_exports and export_folder)):
                continue
            check_path(name)
            if directory:
                directories.append(name)
                folders.append(path)
            else:
                files.append(name)
    return sorted(directories), sorted(files)


def copy_and_hash(source, destination=None):
    sha256 = hashlib.sha256()
    size = 0
    while True:
        chunk = source.read(1024 * 1024)
        if not chunk:
            return {"sha256": sha256.hexdigest(), "bytes": size}
        sha256.update(chunk)
        size += len(chunk)
        if destination is not None:
            destination.write(chunk)


def read_manifest(archive):
    members = {}
    for member in archive.infolist():
        name = member.orig_filename
        check_path(name)
        kind = stat.S_IFMT(member.external_attr >> 16)
        demand(kind in (0, stat.S_IFREG) and not (member.external_attr & stat.FILE_ATTRIBUTE_REPARSE_POINT),
               f"备份含有链接或特殊文件 / Backup contains a link or special file: {name!r}")
        demand(name == member.filename and name not in members,
               f"备份内的路径重复或无效 / Duplicate or invalid backup path {name!r}")
        members[name] = member

    entry = members.pop(MANIFEST, None)
    demand(entry is not None, "找不到备份清单 / Backup manifest is missing")
    raw = archive.read(entry)
    demand(archive.comment == digest(raw).encode("ascii"), "备份清单校验失败 / Backup manifest checksum differs")
    try:
        manifest = json.loads(raw.decode("utf-8"))
        demand(isinstance(manifest, dict) and type(manifest.get("schema")) is int and manifest["schema"] == 1,
               "Unsupported schema")
        created = datetime.strptime(manifest["created_utc"], STAMP).replace(tzinfo=timezone.utc)
        files = manifest["files"]
        directories = manifest["directories"]
        demand(isinstance(files, dict) and isinstance(directories, list), "Invalid file or folder list")
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("备份清单格式有误 / Invalid backup manifest") from exc

    paths = [*directories, *files]
    seen = set()
    for name in paths:
        check_path(name)
        key = normalize("NFC", name).casefold()
        demand(key not in seen, f"备份路径在不同系统上会冲突 / Backup paths collide across systems: {name!r}")
        seen.add(key)
    folders = set(directories)
    for name in paths:
        parent = name.rpartition("/")[0]
        demand(not parent or parent in folders,
               f"备份清单缺少上级目录 / Parent folder is missing from the manifest: {name!r}")
    demand(members.keys() == {PAYLOAD + name for name in files},
           "ZIP 文件与备份清单不一致 / ZIP files do not match the backup manifest")
    for name, record in files.items():
        demand(isinstance(record, dict) and type(record.get("bytes")) is int
               and record["bytes"] == members[PAYLOAD + name].file_size
               and isinstance(record.get("sha256"), str) and re.fullmatch(r"[0-9a-f]{64}", record["sha256"]),
               f"清单中的大小或哈希有误 / Invalid size or hash in the manifest: {name!r}")
    return manifest, created


@contextmanager
def open_backup(path):
    try:
        with ZipFile(path) as archive:
            manifest, created = read_manifest(archive)
            yield archive, manifest, created
    except (BadZipFile, EOFError, OverflowError, RuntimeError, UnicodeError, struct.error, zlib.error) as exc:
        raise ValueError(f"无法读取备份 ZIP / Could not read backup ZIP {path}: {exc}") from exc


def verify_files(archive, files, directory=None):
    for name, expected in files.items():
        with archive.open(PAYLOAD + name) as source:
            output = (directory / name).open("xb") if directory is not None else nullcontext()
            with output as destination:
                actual = copy_and_hash(source, destination)
        demand(actual == expected, f"文件校验失败 / Backup file verification failed: {name!r}")


@contextmanager
def reserve_backup_path(destination, course):
    # Reserve a name before writing so simultaneous backups cannot replace each other.
    created = datetime.now(timezone.utc)
    while True:
        stamp = created.strftime(STAMP)
        created += timedelta(microseconds=1)
        path = destination / f"{course}-backup-{stamp}.zip"
        staging = destination / f".{path.name}.pending"
        try:
            staging.mkdir(mode=0o700)
        except FileExistsError:
            continue
        try:
            if not os.path.lexists(path):
                yield staging, path, stamp
                return
        finally:
            shutil.rmtree(staging)


def backup_workspace(workspace, destination, include_exports=False):
    directories, names = workspace_contents(workspace, include_exports)
    folder_name = normalize("NFC", workspace.resolve().name)
    course = re.sub(r"[^\w-]+", "-", folder_name).strip("-_")[:48] or "workspace"
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    with reserve_backup_path(destination, course) as (staging, path, stamp):
        files = {}
        with tempfile.NamedTemporaryFile(dir=staging, delete=False) as draft:
            with ZipFile(draft, "w", compression=ZIP_DEFLATED) as archive:
                for name in names:
                    with (workspace / name).open("rb") as source:
                        with archive.open(PAYLOAD + name, "w", force_zip64=True) as output:
                            files[name] = copy_and_hash(source, output)
                raw = json_bytes(dict(schema=1, created_utc=stamp, files=files, directories=directories))
                archive.writestr(MANIFEST, raw)
                archive.comment = digest(raw).encode("ascii")
        temporary = Path(draft.name)
        with open_backup(temporary) as (archive, manifest, _):
            verify_files(archive, manifest["files"])
        temporary.rename(path)
    return path


def list_backups(destination):
    summaries, failures = [], []
    if os.path.lexists(destination):
        for path in sorted(destination.iterdir()):
            if not (path.name.endswith(".zip") and "-backup-" in path.name):
                continue
            try:
                with open_backup(path) as (_, manifest, created):
                    summaries.append((created, path, path.stat().st_size, len(manifest["files"])))
            except (OSError, ValueError) as exc:
                failures.append((path, exc))
    return sorted(summaries, reverse=True), failures


def target_exists(target, force):
    try:
        info = target.lstat()
    except FileNotFoundError:
        return False
    demand(stat.S_ISDIR(info.st_mode) and not is_link(info),
           f"请选择实际的目标目录 / Choose a restore directory without a link: {target}")
    demand(force or next(target.iterdir(), None) is None,
           f"目标目录非空。请换一个目录，或用 --force 保留原目录 / "
           f"The destination is not empty. Choose another folder or use --force to keep the original: {target}")
    return True


def install_restore(ready, target, force):
    existed = target_exists(target, force)
    previous = None
    if existed and force:
        created = datetime.now(timezone.utc)
        while True:
            previous = target.with_name(f"{target.name}.before-restore-{created.strftime(STAMP)}")
            if not os.path.lexists(previous):
                break
            created += timedelta(microseconds=1)
        target.rename(previous)
    elif existed:
        target.rmdir()

    try:
        ready.rename(target)
    except OSError as exc:
        if existed and not os.path.lexists(target):
            if previous is None:
                target.mkdir()
            else:
                previous.rename(target)
        elif previous is not None:
            raise OSError(f"原目录已保留 / Original kept at {previous} ({exc})") from exc
        raise
    return previous


def restore_workspace(path, target, force=False):
    demand(target.name not in ("", ".."), "请指定恢复目录的名称 / Give the restore directory a name")
    target_exists(target, force)
    with ExitStack() as cleanup:
        with open_backup(path) as (archive, manifest, _):
            verify_files(archive, manifest["files"])
            target.parent.mkdir(parents=True, exist_ok=True)
            staging = cleanup.enter_context(tempfile.TemporaryDirectory(dir=target.parent))
            ready = Path(staging) / "workspace"
            ready.mkdir(mode=0o700)
            for name in manifest["directories"]:
                (ready / name).mkdir(parents=True, exist_ok=True)
            verify_files(archive, manifest["files"], directory=ready)
        return install_restore(ready, target, force)

"""Small, deterministic local artifacts. Python 3.9+ standard library."""
import hashlib
import io
import json
import os
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from .i18n import pair


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def read_submission(path, limit=2 * 1024 * 1024, *, stream=None, fenced=False):
    """Read one size-bounded, unambiguous UTF-8 schema-1 submission."""
    def unique_fields(items):
        data = dict(items)
        if len(data) != len(items):
            raise ValueError
        return data

    if stream is None:
        with local_file(path.parent, path.name).open("rb") as source:
            raw = source.read(limit + 1)
    else:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(" / ".join(pair("input.large")))
    try:
        body = raw.decode("utf-8-sig").strip()
        if fenced and body.startswith("```"):
            lines = body.split("\n")
            if len(lines) < 3 or lines[0].strip().lower() not in ("```", "```json") or lines[-1].strip() != "```":
                raise ValueError
            body = "\n".join(lines[1:-1])
        data = json.loads(body, object_pairs_hook=unique_fields)
        if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1:
            raise ValueError
        # Also reject non-finite numbers and escaped unpaired surrogates.
        json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return data
    except (ValueError, RecursionError) as error:
        raise ValueError(" / ".join(pair("input.invalid"))) from error


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def reject_link(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if is_link(info):
        raise ValueError(f"请使用实际文件或目录 / Symlink is outside the file contract: {path.name}")


def relative_parts(relative):
    path = PurePosixPath(relative)
    if (path.is_absolute() or not path.parts or ".." in path.parts
            or "\\" in relative or ":" in relative or "\0" in relative):
        raise ValueError(f"无效的相对路径 / Invalid relative file name: {relative}")
    return path.parts


def local_path(root, relative):
    """Check every component, including a missing file's existing parents."""
    reject_link(root)
    current = root
    for part in relative_parts(relative):
        current /= part
        reject_link(current)
    return current


def local_file(root, relative):
    current = local_path(root, relative)
    if not current.is_file():
        raise ValueError(f"Missing file: {relative}")
    return current


@contextmanager
def locked_file(path, mode):
    """Keep a cross-process lock until the stream closes, including on failure."""
    with path.open(mode) as stream:
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK if mode == "a+b" else msvcrt.LK_RLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX if mode == "a+b" else fcntl.LOCK_SH)
        yield stream


def zip_bytes(members):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_STORED) as archive:
        for name, contents in sorted(members.items()):
            entry = ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, contents)
    data = buffer.getvalue()
    with ZipFile(io.BytesIO(data)) as archive:
        if archive.testzip() or set(archive.namelist()) != set(members):
            raise ValueError("ZIP readback failed")
    return data


def write_atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)

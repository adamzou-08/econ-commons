"""Small, deterministic local artifacts. Python 3.9+ standard library."""
import hashlib
import io
import json
import os
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZIP_STORED, ZipFile, ZipInfo


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def local_file(root, relative):
    """Require an ordinary file reached without traversing a symlink."""
    path = PurePosixPath(relative)
    if path.is_absolute() or not path.parts or ".." in path.parts or "\\" in relative or ":" in relative:
        raise ValueError(f"Invalid relative file name: {relative}")
    current = root
    for part in path.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"Symlink is outside the file contract: {relative}")
    if not current.is_file():
        raise ValueError(f"Missing file: {relative}")
    return current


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

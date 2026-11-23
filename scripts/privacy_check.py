#!/usr/bin/env python3
"""Privacy and copyright gate for the public repository.

Blocks anything that must never be published:
  1. course documents (pdf / ppt / pptx / key / doc / docx) - students download originals themselves
  2. files over 2 MB
  3. absolute paths from a personal machine
  4. private-material markers (private question-bank notes, files marked "not for public")
  5. e-mail addresses other than noreply / example ones
  6. links to course-platform file storage (e.g. Moodle pluginfile.php)

Exceptions go in scripts/privacy_allow.txt: one glob per line, then " # reason".
Rules 1-2 can be waived there; rules 3-6 cannot.

Usage: python3 scripts/privacy_check.py [--root DIR]
Exit code 0 = clean, 1 = violations (listed), 2 = usage error.
"""
from __future__ import annotations

import argparse
import fnmatch
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

DOC_EXTENSIONS = {".pdf", ".ppt", ".pptx", ".key", ".doc", ".docx"}
MAX_BYTES = 2 * 1024 * 1024
SELF = Path(__file__).resolve()

TEXT_RULES = [
    ("local path", re.compile(r"/Users/[^/\s]+/|/home/[a-z][^/\s]*/|[A-Za-z]:\\\\?Users\\\\?[^\\\s]+")),
    ("private marker", re.compile("私人题库|张宇|1000题|私人学习调用|不进入公开|不随公开")),
    ("course file link", re.compile(r"pluginfile\.php", re.I)),
]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}")
EMAIL_OK = re.compile(r"(noreply|no-reply)@|@users\.noreply\.github\.com$|@example\.(com|org)$|^git@github\.com$", re.I)


def tracked_files(root: Path) -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=root, capture_output=True, check=True,
        ).stdout
        names = [n for n in out.decode("utf-8").split("\0") if n]
        return [root / n for n in names if (root / n).is_file()]
    except (OSError, subprocess.CalledProcessError):
        skip = {".git", "build", "local", "workspaces", "__pycache__", ".venv"}
        return [p for p in root.rglob("*") if p.is_file() and not skip & set(p.relative_to(root).parts)]


def load_allow(root: Path) -> list[str]:
    path = root / "scripts" / "privacy_allow.txt"
    if not path.exists():
        return []
    globs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            globs.append(line)
    return globs


def file_problems(relative: str, size: int, allow: list[str]) -> list[str]:
    problems = []
    suffix = PurePosixPath(relative).suffix
    allowed = any(fnmatch.fnmatch(relative, g) for g in allow)
    if suffix.lower() in DOC_EXTENSIONS and not allowed:
        problems.append(f"{relative}: course document type {suffix} (students download originals themselves)")
    if size > MAX_BYTES and not allowed:
        problems.append(f"{relative}: larger than 2 MB")
    return problems


def text_problems(relative: str, text: str) -> list[str]:
    problems = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for label, rx in TEXT_RULES:
            if rx.search(line):
                problems.append(f"{relative}:{lineno}: {label}")
        for m in EMAIL.finditer(line):
            if not EMAIL_OK.search(m.group(0)):
                problems.append(f"{relative}:{lineno}: e-mail address")
    return problems


def check(root: Path) -> list[str]:
    allow = load_allow(root)
    problems = []
    for path in sorted(tracked_files(root)):
        rel = path.relative_to(root).as_posix()
        problems.extend(file_problems(rel, path.stat().st_size, allow))
        if path.resolve() == SELF:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        problems.extend(text_problems(rel, text))
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=Path(__file__).resolve().parent.parent, type=Path)
    args = ap.parse_args(argv)
    root = args.root.resolve()
    if not root.is_dir():
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    problems = check(root)
    if problems:
        print(f"privacy check FAILED ({len(problems)}):")
        for p in problems:
            print("  " + p)
        return 1
    print("privacy check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())

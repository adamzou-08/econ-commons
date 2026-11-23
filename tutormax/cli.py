"""A small local Max demo: initialise, request reviews, verify and pack a lesson."""
import argparse
import sys
from pathlib import Path

from . import __version__
from .pack import pack
from .portable import json_bytes
from .review import ROLES, review_request, verify
from .workspace import demo, init, lesson


def main():
    parser = argparse.ArgumentParser(prog="tutormax", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="action", required=True)
    create = sub.add_parser("init")
    create.add_argument("workspace", type=Path)
    create.add_argument("--course", required=True)
    create.add_argument("--language", default="zh")
    create.add_argument("--author-session", required=True)
    for name in ("demo", "request", "check", "pack"):
        cmd = sub.add_parser(name)
        cmd.add_argument("workspace", type=Path)
        if name == "request":
            cmd.add_argument("role", choices=ROLES)
    args = parser.parse_args()
    try:
        if args.action == "init":
            init(args.workspace, args.course, args.language, args.author_session)
            print(f"Created {args.workspace}; draft scope and lesson, then request both reviews.")
        elif args.action == "demo":
            demo(args.workspace)
            print(f"Copied the original example to {args.workspace}; both reviews are pending.")
        elif args.action == "request":
            print(json_bytes(review_request(args.workspace, args.role)).decode(), end="")
        elif args.action == "check":
            bundle = lesson(args.workspace)
            verify(args.workspace, bundle)
            print(f"PASS {bundle['basis']} {bundle['snapshot']}")
        else:
            print(pack(args.workspace))
    except (ValueError, OSError) as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 1
    return 0

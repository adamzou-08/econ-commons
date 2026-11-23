"""A small local Max demo: initialise, request reviews, verify and pack a lesson."""
import argparse
import sys
from pathlib import Path

from . import __version__
from .doctor import doctor_command
from .hooks import hook_command
from .pack import pack
from .review import ROLES, request_output, verify
from .sync import ROOT, sync_command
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
            output = cmd.add_mutually_exclusive_group()
            output.add_argument("--codex-command", dest="output_format", action="store_const", const="codex-command",
                                help="print an independent Codex review command for bash / zsh or Git Bash")
            output.add_argument("--codex-prompt", dest="output_format", action="store_const", const="codex-prompt",
                                help=argparse.SUPPRESS)
    sync = sub.add_parser("sync", help="generate the Claude Code and Codex project files")
    sync.add_argument("--check", action="store_true", help="check for outdated files without writing")
    doctor = sub.add_parser("doctor", help="check Max's local setup")
    doctor.add_argument("--workspace", type=Path)
    doctor.add_argument("--json", action="store_true")
    doctor.add_argument("--lang", choices=("zh", "en"), default="zh")
    hook = sub.add_parser("hook", help="run a Max hook using JSON from stdin")
    hook.add_argument("event", choices=("session-start", "pre-commit-guard"))
    hook.add_argument("--client", choices=("claude", "codex"), default="claude")
    args = parser.parse_args()
    try:
        if args.action == "sync":
            return sync_command(args.check)
        if args.action == "doctor":
            return doctor_command(ROOT, args.workspace, args.json, args.lang)
        if args.action == "hook":
            return hook_command(args.event, args.client)
        if args.action == "init":
            init(args.workspace, args.course, args.language, args.author_session)
            print(f"Created {args.workspace}; draft scope and lesson, then request both reviews.")
        elif args.action == "demo":
            demo(args.workspace)
            print(f"Copied the original example to {args.workspace}; both reviews are pending.")
        elif args.action == "request":
            print(request_output(args.workspace, args.role, args.output_format), end="")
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

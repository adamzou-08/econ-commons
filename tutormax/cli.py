"""管理和备份本地 Max 工作区 / Manage and back up local Max workspaces."""
import argparse
import sys
from pathlib import Path

from . import __version__
from .backup import backup_workspace, list_backups, restore_workspace
from .doctor import doctor_command
from .guide import next_command
from .hooks import hook_command
from .learner import progress_command, record_command
from .pack import pack
from .pedagogy import pedagogy_command
from .progress import guide_request_output
from .review import ROLES, verify
from .sync import ROOT, sync_command
from .tools import animate_command, sym_check_command, tools_command
from .workspace import confirm_scope, demo, init, lesson


def run_backup(args):
    destination = args.to if args.to is not None else Path.home() / "EconCommonsBackups"
    if args.list:
        if args.workspace is not None or args.include_exports:
            raise ValueError("--list 只需指定备份位置 / Use --list with just the optional --to directory")
        backups, failures = list_backups(destination)
        for created, path, size, count in backups:
            print(f"{created:%Y-%m-%d %H:%M:%S} UTC | {size} 字节 / bytes | {count} 个文件 / files | {path}")
        for path, exc in failures:
            print(f"无法列出备份 / Could not list backup {path} ({exc})", file=sys.stderr)
        if not backups and not failures:
            print(f"还没有备份 / No backups in {destination}")
        return int(bool(failures))

    if args.workspace is None:
        raise ValueError("请指定工作区目录 / Give the workspace directory to back up")
    path = backup_workspace(args.workspace, destination, args.include_exports)
    print(f"备份位置 / Backup location  {path}")
    print(f"大小 / Size  {path.stat().st_size} 字节 / bytes")
    print("建议在云盘再存一份。 / Keep another copy in your cloud drive.")
    return 0


def run_init(args):
    continued = init(args.workspace, args.course, args.language, args.author_session,
                     from_pack=args.from_pack, continue_from=args.continue_from)
    if continued is None:
        print(f"Created {args.workspace}; draft scope and lesson, then request both reviews.")
        return 0

    print(f"已创建这一段 / Created this segment · {args.workspace}")
    print(f"课程 / Course · {continued['course']}")
    print(f"语言 / Language · {continued['language']}")
    print(f"带过来的讲法文件数 / Teaching files copied · {continued['teaching_files']}")
    for source in continued["sources"]:
        print(f"带过来的来源 / Copied source · {source['id']} · {source['file']}")
    if continued["slides"]:
        print("留在上一段的课件 / Slides kept in the previous segment · " + ", ".join(continued["slides"]))
    print("接下来放这一段的课件，再定这一段学什么。 / Add the slides for this segment, then decide what to study.")
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(prog="tutormax", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="action", required=True,
                                metavar="{doctor,init,next,record,progress,pedagogy,confirm-scope,demo,request,check,pack,"
                                        "backup,restore,sync,hook,tools,sym-check,animate}")
    create = sub.add_parser("init")
    create.add_argument("workspace", type=Path)
    route = create.add_mutually_exclusive_group(required=True)
    route.add_argument("--course")
    route.add_argument("--from-pack", metavar="COURSE_ID",
                       help="导入现成课程包，可选的 id 见 next --json 的 packs / "
                            "Import a ready-made course pack; see packs in next --json for the ids")
    route.add_argument("--continue-from", type=Path, metavar="WORKSPACE",
                       help="沿用上一段的课程设置和讲法 / Use the previous segment’s course settings and teaching approach")
    create.add_argument("--language")
    create.add_argument("--author-session", required=True)
    guide = sub.add_parser("next", help="查看接下来要做什么 / See the next step")
    guide.add_argument("workspace", type=Path, nargs="?")
    guide.add_argument("--json", action="store_true")
    guide.add_argument("--lang", choices=("zh", "en"))
    record = sub.add_parser("record", help="记录一次学习观察 / Record a learning event")
    record.add_argument("workspace", type=Path)
    record.add_argument("--unit", required=True, help="教案中的单元 / Unit in TEACHER.md")
    record.add_argument("--item", required=True, help="练习题号或变式编号 / Practice question or unit variant")
    record.add_argument("--kind", required=True, metavar="{attempt,hint,feedback,self_report}")
    record.add_argument("--result", metavar="{correct,partial,wrong}", help="作答结果 / Attempt result")
    record.add_argument("--hints", default=0, metavar="N", help="作答前的提示次数 / Number of hints before the attempt")
    record.add_argument("--first-try", action="store_true", help="这是本题首答 / First attempt on this item")
    record.add_argument("--note", required=True, help="一句话依据 / Brief observation")
    progress = sub.add_parser("progress", help="查看各单元的作答依据和建议 / See learning evidence and the next lesson")
    progress.add_argument("workspace", type=Path)
    progress.add_argument("--json", action="store_true")
    progress.add_argument("--lang", choices=("zh", "en"))
    pedagogy = sub.add_parser("pedagogy", help="整理和确认讲法 / Prepare and confirm a teaching approach")
    pedagogy.add_argument("workspace", type=Path, metavar="WS")
    pedagogy_action = pedagogy.add_mutually_exclusive_group(required=True)
    pedagogy_action.add_argument("--template", action="store_true", help="写入七段模板 / Write the seven-section template")
    pedagogy_action.add_argument("--status", action="store_true", help="查看各段的填写情况 / See which sections are filled")
    pedagogy_action.add_argument("--confirm", action="store_true", help="保存学生的确认 / Save the learner's confirmation")
    pedagogy.add_argument("--json", action="store_true", help="输出 JSON / Print JSON")
    pedagogy.add_argument("--lang", choices=("zh", "en"), help="文字输出语言 / Language for text output")
    confirm = sub.add_parser("confirm-scope", help="保存已同意的学习范围 / Save the agreed scope")
    confirm.add_argument("workspace", type=Path)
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
    backup = sub.add_parser("backup", help="创建或列出备份 / Create or list backups")
    backup.add_argument("workspace", type=Path, nargs="?", help="工作区目录 / Workspace directory")
    backup.add_argument("--to", type=Path, metavar="DIR", help="备份目录 / Backup directory")
    backup.add_argument("--include-exports", action="store_true", help="包含导出的课程包 / Include exported lessons")
    backup.add_argument("--list", action="store_true", help="列出已有备份 / List existing backups")
    restore = sub.add_parser("restore", help="恢复工作区 / Restore a workspace")
    restore.add_argument("zip", type=Path, help="备份 ZIP / Backup ZIP")
    restore.add_argument("target", type=Path, help="恢复目录 / Restore directory")
    restore.add_argument("--force", action="store_true", help="改名保留原目录 / Keep the original under a new name")
    sync = sub.add_parser("sync", help="generate the Claude Code and Codex project files")
    sync.add_argument("--check", action="store_true", help="check for outdated files without writing")
    doctor = sub.add_parser("doctor", help="check Max's local setup")
    doctor.add_argument("--workspace", type=Path)
    doctor.add_argument("--json", action="store_true")
    doctor.add_argument("--lang", choices=("zh", "en"), default="zh")
    tools_help = "查看可选工具和安装步骤，或保存选择 / See optional tools and installation steps or save your choices"
    tools = sub.add_parser("tools", help=tools_help, description=tools_help)
    tools.add_argument("--workspace", type=Path, metavar="WS", help="保存选择的工作区 / Workspace for your choices")
    choice = tools.add_mutually_exclusive_group()
    choice.add_argument("--choose", metavar="LIST", help="用逗号分隔工具名，例如 sympy,manim / List tools separated by commas, such as sympy,manim")
    choice.add_argument("--none", action="store_true", help="记录不使用可选工具 / Save a choice to use no optional tools")
    tools.add_argument("--json", action="store_true", help="输出 JSON / Print JSON")
    tools.add_argument("--lang", choices=("zh", "en"), help="文字输出语言 / Language for text output")
    sym_help = "用 SymPy 核对两个数学表达式 / Compare two mathematical expressions with SymPy"
    sym_check = sub.add_parser("sym-check", help=sym_help,
                               description="AI 讲题前和 math-check 审查员复算时，用 SymPy 核对代数结果。 / "
                                           "AI can check algebra before teaching, and math-check reviewers can use it to verify results.",
                               epilog='表达式以 - 开头时，用 -- 分隔选项和表达式，例如 --json -- "-x" "0-x"。 / '
                                      'For an expression starting with -, separate the options with --, as in --json -- "-x" "0-x".')
    sym_check.add_argument("expr_a", metavar="EXPR_A", help="第一个表达式 / First expression")
    sym_check.add_argument("expr_b", metavar="EXPR_B", help="第二个表达式 / Second expression")
    sym_check.add_argument("--json", action="store_true", help="输出 JSON / Print JSON")
    animate_help = "用 Manim 生成动画视频 / Render an animation with Manim"
    animate = sub.add_parser("animate", help=animate_help, description=animate_help)
    animate.add_argument("workspace", type=Path, metavar="WS", help="工作区目录 / Workspace folder")
    animate.add_argument("scene_file", metavar="SCENE_FILE",
                         help="工作区里的 animations/scene.py 等文件 / A file such as animations/scene.py in the workspace")
    animate.add_argument("--scene", metavar="NAME", help="Manim 场景的类名 / Class name of the Manim scene")
    animate.add_argument("--quality", choices=("low", "medium"), default="low",
                         help="视频画质，默认 low / Video quality, low by default")
    hook = sub.add_parser("hook", help="run a Max hook using JSON from stdin")
    hook.add_argument("event", choices=("session-start", "pre-commit-guard"))
    hook.add_argument("--client", choices=("claude", "codex"), default="claude")
    args = parser.parse_args()
    try:
        if args.action == "sync":
            return sync_command(args.check)
        if args.action == "doctor":
            return doctor_command(ROOT, args.workspace, args.json, args.lang)
        if args.action == "tools":
            return tools_command(args)
        if args.action == "sym-check":
            return sym_check_command(args.expr_a, args.expr_b, args.json)
        if args.action == "animate":
            return animate_command(args.workspace, args.scene_file, args.scene, args.quality)
        if args.action == "next":
            return next_command(ROOT, args.workspace, args.json, args.lang)
        if args.action == "record":
            return record_command(args)
        if args.action == "progress":
            return progress_command(args.workspace, args.json, args.lang)
        if args.action == "pedagogy":
            return pedagogy_command(args)
        if args.action == "confirm-scope":
            confirm_scope(args.workspace)
            print("学习范围已确认。 / Scope confirmed.")
            return 0
        if args.action == "hook":
            return hook_command(args.event, args.client)
        if args.action == "init":
            return run_init(args)
        elif args.action == "demo":
            demo(args.workspace)
            print(f"Copied the original example to {args.workspace}; both reviews are pending.")
        elif args.action == "request":
            print(guide_request_output(args.workspace, args.role, args.output_format), end="")
        elif args.action == "check":
            bundle = lesson(args.workspace)
            verify(args.workspace, bundle)
            print(f"PASS {bundle['basis']} {bundle['snapshot']}")
        elif args.action == "pack":
            print(pack(args.workspace))
        elif args.action == "backup":
            return run_backup(args)
        elif args.action == "restore":
            previous = restore_workspace(args.zip, args.target, args.force)
            print(f"工作区已恢复 / Workspace restored to  {args.target}")
            if previous is not None:
                print(f"原目录已保留 / Original kept at  {previous}")
            print(f'接下来运行 / Next run  python3 -m tutormax doctor --workspace "{args.target}"')
    except (ValueError, OSError) as exc:
        prefix = "操作未完成 / BLOCKED:" if args.action in ("backup", "restore") else "BLOCKED:"
        print(f"{prefix} {exc}", file=sys.stderr)
        return 1
    return 0

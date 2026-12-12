"""管理和备份本地 Max 工作区 / Manage and back up local Max workspaces."""
import argparse
import re
import sys
from pathlib import Path

from . import __version__
from .backup import backup_workspace, list_backups, restore_workspace
from .course import CADENCES, OPTIONAL, SettingsError, course_lock, init, new_pack, read_course, select_pack, setup
from .doctor import doctor_command
from .guide import next_command
from .hooks import hook_command
from .i18n import LANGS, text, tr, pair
from .ingest import ingest_command
from .materials import add_command, materials_command
from .learner import progress_command, record_command
from .pack import pack
from .pedagogy import message, pedagogy_command, refresh_style
from .portable import local_path
from .migrate import legacy_pack, migrate
from .review import ROLES, request_output, save_review, verify
from .settings import add_note, require_recording, set_setting, show_settings
from .sync import ROOT, sync_command
from .tools import animate_command, sym_check_command, tools_command
from .star import star_command
from .supplements import supplement_command
from .trace import trace_command
from .workspace import confirm_scope, demo, lesson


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
    if local_path(args.workspace, "course.json").exists():
        read_course(args.workspace)
    path = backup_workspace(args.workspace, destination, args.include_exports)
    print(f"备份位置 / Backup location  {path}")
    print(f"大小 / Size  {path.stat().st_size} 字节 / bytes")
    print("建议在云盘再存一份。 / Keep another copy in your cloud drive.")
    return 0


class RemovedInitOption(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if option_string == "--language":
            parser.error("请用 new-pack --language 为每一包选语言。 / Choose the language with new-pack --language.")
        parser.error("请用 new-pack 在同一门课里开下一包。 / Start the next lesson with new-pack.")


def stray_exports(pack_dir):
    """Only `pack` output may reach the learner; flag anything else sitting in exports/."""
    folder = pack_dir / "exports"
    if folder.is_dir():
        for item in sorted(folder.iterdir()):
            if not re.fullmatch(r"lesson-[0-9a-f]{16}\.zip", item.name):
                print(" / ".join(pair("check.stray_export", name=item.name)), file=sys.stderr)


def help_text(key):
    return " / ".join(text(key).values())


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(prog="tutormax", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="action", required=True)
    create = sub.add_parser("init")
    create.add_argument("workspace", type=Path)
    route = create.add_mutually_exclusive_group(required=True)
    route.add_argument("--course")
    route.add_argument("--from-pack", metavar="COURSE_ID",
                       help="导入现成课程包，可选的 id 见 next --json 的 packs / "
                            "Import a ready-made course pack; see packs in next --json for the ids")
    for removed in ("--language", "--continue-from"):
        create.add_argument(removed, action=RemovedInitOption, help=argparse.SUPPRESS)
    create.add_argument("--author-session", required=True)
    create.add_argument("--quick", action="store_true", help=help_text("quick.help"))
    configure = sub.add_parser("setup", help="保存课程设置 / Save course settings")
    configure.add_argument("workspace", type=Path)
    configure.add_argument("--cadence", choices=CADENCES)
    configure.add_argument("--exam-date", metavar="YYYY-MM-DD")
    outcome = configure.add_mutually_exclusive_group()
    outcome.add_argument("--done", choices=("supplements", "learner"))
    outcome.add_argument("--skip", choices=OPTIONAL)
    outcome.add_argument("--quick", action="store_true", help=help_text("quick.help"))
    settings = sub.add_parser("settings", help=help_text("settings.help"))
    settings.add_argument("workspace", type=Path, metavar="COURSE")
    settings_ops = settings.add_subparsers(dest="op", required=True)
    show = settings_ops.add_parser("show", help=help_text("settings.show_help"))
    show.add_argument("--json", action="store_true")
    change = settings_ops.add_parser("set", help=help_text("settings.set_help"))
    change.add_argument("key")
    change.add_argument("value")
    note = settings_ops.add_parser("note", help=help_text("settings.note_help"))
    note.add_argument("preference")
    for op in (show, change, note):
        op.add_argument("--lang", choices=LANGS)
    new = sub.add_parser("new-pack", help="按语言新建课程包 / Create a lesson pack in the selected language")
    new.add_argument("workspace", type=Path)
    new.add_argument("--language", choices=LANGS, help=help_text("settings.new_pack_language_help"))
    new.add_argument("--label")
    refresh = sub.add_parser("refresh-style", help=help_text("pedagogy.refresh_help"))
    refresh.add_argument("workspace", type=Path)
    refresh.add_argument("--pack", required=True, metavar="NN")
    migration = sub.add_parser("migrate", help="迁移旧工作区 / Migrate a v1 workspace")
    migration.add_argument("workspace", type=Path)
    guide = sub.add_parser("next", help="查看接下来要做什么 / See the next step")
    guide.add_argument("workspace", type=Path, nargs="?")
    guide_format = guide.add_mutually_exclusive_group()
    guide_format.add_argument("--json", action="store_true")
    guide_format.add_argument("--brief", action="store_true", help=help_text("guide.brief"))
    guide_format.add_argument("--card", action="store_true", help=help_text("card.help"))
    guide.add_argument("--lang", choices=LANGS)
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
    stuff = sub.add_parser("materials", help="登记 inputs/ 里的资料 / Register files in inputs/")
    stuff.add_argument("workspace", type=Path, metavar="COURSE")
    stuff.add_argument("op", nargs="?", choices=("add", "scan", "usage"), help=help_text("usage.help"))
    stuff.add_argument("--pack", metavar="NN")
    stuff.add_argument("files", nargs="*", metavar="FILE")
    stuff.add_argument("--kind", choices=("auto", "syllabus", "slides", "reference"), default="auto")
    stuff.add_argument("--scan", action="store_true", help="扫描三个资料文件夹 / Scan the three folders")
    stuff.add_argument("--json", action="store_true")
    stuff.add_argument("--lang", choices=("zh", "en"))
    extra = sub.add_parser("supplement", help="登记公开课补充链接 / Register public course links")
    extra.add_argument("workspace", type=Path, metavar="COURSE")
    extra_ops = extra.add_subparsers(dest="op", required=True)
    added = extra_ops.add_parser("add")
    added.add_argument("--title", required=True)
    added.add_argument("--url", required=True)
    added.add_argument("--license")
    added.add_argument("--note")
    extra_ops.add_parser("list")
    removed = extra_ops.add_parser("remove")
    removed.add_argument("id")
    take = sub.add_parser("ingest", help="导入课后标注 / Import labels for a chat lesson")
    take.add_argument("workspace", type=Path, metavar="COURSE")
    take.add_argument("labels", type=Path, metavar="LABELS_JSON")
    take.add_argument("--pack", metavar="NN", help="核对标注属于这一包 / Check the labels belong to this pack")
    take.add_argument("--json", action="store_true")
    take.add_argument("--lang", choices=("zh", "en"))
    tracing = sub.add_parser("trace", help="计算掌握程度、复习日期和薄弱点 / Compute mastery, review dates and weak points")
    tracing.add_argument("workspace", type=Path, metavar="COURSE")
    tracing.add_argument("--as-of", metavar="YYYY-MM-DD", help="按这一天计算（默认今天） / Compute as of this date (default today)")
    tracing.add_argument("--json", action="store_true")
    tracing.add_argument("--lang", choices=("zh", "en"))
    comparison = sub.add_parser("style-test", help=help_text("style.help"))
    stages = comparison.add_subparsers(dest="operation", required=True)
    stages.add_parser("demo", help=help_text("style.help_demo"))
    experiment = stages.add_parser("request", help=help_text("style.help_request"))
    criteria = stages.add_parser("criteria", help=help_text("style.help_criteria"))
    for command in (criteria, experiment):
        command.add_argument("workspace", type=Path, metavar="COURSE")
        command.add_argument("--draft", action="store_true", help=help_text("style.help_draft"))
    experiment.add_argument("suite", type=Path, metavar="CASES.json")
    for stage, key in (("status", "style.help_status"), ("answer", "style.help_answer"),
                       ("followup", "style.help_followup"),
                       ("review", "style.help_review"), ("report", "style.help_report"),
                       ("reveal", "style.help_reveal")):
        command = stages.add_parser(stage, help=help_text(key))
        command.add_argument("run", type=Path, metavar="RUN")
        if stage in ("answer", "report"):
            command.add_argument("file", type=Path, metavar="FILE.json")
    for command in stages.choices.values():
        command.add_argument("--json", action="store_true")
        command.add_argument("--lang", choices=LANGS)
    pedagogy = sub.add_parser("pedagogy", help=message("pedagogy.help"))
    pedagogy.add_argument("workspace", type=Path, metavar="WS")
    pedagogy_action = pedagogy.add_mutually_exclusive_group(required=True)
    pedagogy_action.add_argument("--template", action="store_true", help=message("pedagogy.help_template"))
    pedagogy_action.add_argument("--status", action="store_true", help=message("pedagogy.help_status"))
    pedagogy_action.add_argument("--confirm", action="store_true", help=message("pedagogy.help_confirm"))
    pedagogy_action.add_argument("--plan", action="store_true", help=message("pedagogy.help_plan"))
    pedagogy_action.add_argument("--done-source", metavar="ID", help=message("pedagogy.help_done"))
    pedagogy_action.add_argument("--portable", action="store_true", help=message("pedagogy.help_portable"))
    pedagogy_action.add_argument("operation", choices=("import", "edit"), nargs="?", help=message("pedagogy.help_draft"))
    pedagogy.add_argument("file", type=Path, nargs="?", metavar="FILE")
    pedagogy_format = pedagogy.add_mutually_exclusive_group()
    pedagogy_format.add_argument("--json", action="store_true", help="输出 JSON / Print JSON")
    pedagogy_format.add_argument("--brief", action="store_true", help=message("pedagogy.help_brief"))
    pedagogy.add_argument("--lang", choices=("zh", "en"), help="文字输出语言 / Language for text output")
    confirm = sub.add_parser("confirm-scope", help="保存已同意的学习范围 / Save the agreed scope")
    confirm.add_argument("workspace", type=Path)
    for name in ("demo", "request", "check", "pack"):
        cmd = sub.add_parser(name)
        cmd.add_argument("workspace", type=Path)
        if name == "request":
            cmd.add_argument("role", choices=ROLES)
            cmd.add_argument("--brief", action="store_true", help=help_text("review.brief"))
            output = cmd.add_mutually_exclusive_group()
            output.add_argument("--codex-command", dest="output_format", action="store_const", const="codex-command",
                                help="print an independent Codex review command for bash / zsh or Git Bash")
            output.add_argument("--codex-prompt", dest="output_format", action="store_const", const="codex-prompt",
                                help=argparse.SUPPRESS)
    store = sub.add_parser("save-review", help=help_text("review.save_help"))
    store.add_argument("workspace", type=Path)
    store.add_argument("role", choices=ROLES)
    store.add_argument("file", type=Path, metavar="REPLY.json")
    store.add_argument("--pack", required=True, metavar="NN")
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
    star = sub.add_parser("star", help=help_text("star.help"))
    star.add_argument("--yes", action="store_true", help=help_text("star.yes_help"))
    tools = sub.add_parser("tools", help=tools_help, description=tools_help)
    tools.add_argument("--workspace", type=Path, metavar="WS", help="保存选择的工作区 / Workspace for your choices")
    choice = tools.add_mutually_exclusive_group()
    choice.add_argument("--choose", metavar="LIST", help="用逗号分隔工具名，例如 sympy,manim / List tools separated by commas, such as sympy,manim")
    choice.add_argument("--none", action="store_true", help="记录不使用可选工具 / Save a choice to use no optional tools")
    tools.add_argument("--json", action="store_true", help="输出 JSON / Print JSON")
    tools.add_argument("--lang", choices=("zh", "en"), help="文字输出语言 / Language for text output")
    from . import figures
    figures.register(sub)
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
    for name in ("next", "confirm-scope", "request", "check", "pack", "record", "progress", "animate"):
        sub.choices[name].add_argument("--pack", metavar="NN", help="指定课程包，默认最新包 / Choose a pack, latest by default")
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
        if args.action == "star":
            return star_command(ROOT, args.yes)
        if args.action == "sym-check":
            return sym_check_command(args.expr_a, args.expr_b, args.json)
        if args.action == "aid":
            return figures.aid_command(args)
        if args.action == "animate":
            folder = args.workspace
            if args.pack is not None or local_path(folder, "course.json").exists():
                folder = select_pack(folder, args.pack).path
            return animate_command(folder, args.scene_file, args.scene, args.quality)
        if args.action == "next":
            return next_command(ROOT, args.workspace, args.json, args.lang, args.pack, card=args.card, brief=args.brief)
        if args.action == "settings":
            if args.op == "show":
                return show_settings(args.workspace, args.json, args.lang)
            if args.op == "set":
                set_setting(args.workspace, args.key, args.value)
                return next_command(ROOT, args.workspace, False, args.lang, card=True)
            add_note(args.workspace, args.preference)
            print(tr(args.lang, "settings.note_saved"))
            return 0
        if args.action == "record":
            with course_lock(args.workspace) as (_, course):
                require_recording(course)
                return record_command(args, select_pack(args.workspace, args.pack, data=course))
        if args.action in ("confirm-scope", "request", "check", "pack", "progress"):
            if (args.action == "check" and args.pack is None and not local_path(args.workspace, "course.json").exists()
                    and local_path(args.workspace, "scope.json").is_file()):
                selected = legacy_pack(args.workspace)
            else:
                selected = select_pack(args.workspace, args.pack)
        if args.action == "progress":
            return progress_command(selected, args.json, args.lang)
        if args.action == "materials":
            if args.op == "usage":
                from .usage import usage_command
                if args.files or args.scan or args.kind != "auto":
                    raise ValueError(help_text("usage.help"))
                return usage_command(args.workspace, args.pack, args.json, args.lang)
            if args.pack is not None:
                raise ValueError(help_text("usage.help"))
            if args.op == "add":
                if not args.files:
                    raise ValueError("请给出要放进去的文件。 / Give at least one file to add.")
                return add_command(args.workspace, args.files, args.kind, args.lang)
            return materials_command(args.workspace, args.json, args.lang)
        if args.action == "supplement":
            return supplement_command(args)
        if args.action == "ingest":
            with course_lock(args.workspace) as (_, course):
                require_recording(course)
                return ingest_command(args.workspace, args.labels, args.pack, args.json, args.lang)
        if args.action == "trace":
            return trace_command(args.workspace, args.as_of, args.json, args.lang)
        if args.action == "save-review":
            save_review(args.workspace, args.pack, args.role, args.file)
            print(message("review.saved", role=args.role))
            return 0
        if args.action == "refresh-style":
            version = refresh_style(args.workspace, args.pack)
            print(message("pedagogy.refresh_saved", version=version[:8]))
            return 0
        if args.action == "style-test":
            from .style_test import style_command
            return style_command(args)
        if args.action == "pedagogy":
            return pedagogy_command(args)
        if args.action == "confirm-scope":
            confirm_scope(selected)
            print("学习范围已确认。 / Scope confirmed.")
            return 0
        if args.action == "hook":
            return hook_command(args.event, args.client)
        if args.action == "init":
            init(args.workspace, args.course, args.author_session, from_pack=args.from_pack, quick=args.quick)
            print(f"课程主页已建好 / Created course home · {args.workspace}")
        elif args.action == "setup":
            setup(args.workspace, cadence=args.cadence, exam_date=args.exam_date, done=args.done, skip=args.skip,
                  quick=args.quick)
            print("课程设置已保存。 / Course settings saved.")
        elif args.action == "new-pack":
            print(new_pack(args.workspace, args.language, args.label))
        elif args.action == "migrate":
            if migrate(args.workspace):
                print("课程已迁移，原课在第 01 包。 / Course migrated. The original lesson is in pack 01.")
            else:
                print("已经是课程主页，无需再次迁移。 / Already a course home. Migration is unnecessary.")
        elif args.action == "demo":
            demo(args.workspace)
            print(f"示例课程已建好，审查待完成 / Demo course created with reviews pending · {args.workspace}")
        elif args.action == "request":
            print(request_output(selected, args.role, args.output_format, brief=args.brief), end="")
        elif args.action == "check":
            stray_exports(selected.path)
            bundle = lesson(selected)
            verify(selected.path, bundle)
            print(f"PASS {bundle['basis']} {bundle['snapshot']}")
            print(" / ".join(pair("check.pass_covers")))
        elif args.action == "pack":
            print(pack(selected))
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
        lang = getattr(args, "lang", None)
        detail = exc.messages[lang] if isinstance(exc, SettingsError) and lang else str(exc)
        print(f"{prefix} {detail}", file=sys.stderr)
        return 1
    return 0

#!/usr/bin/env python3
"""在临时副本中验收 Max。 / Run Max acceptance checks in temporary copies."""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = (sys.executable, "-B", "-X", "utf8")
LABEL = "P1.3 Quadratics"
AUTHOR = "acceptance-fixture"
FIRST = "local/quadratics-01"
SECOND = "local/quadratics-02"
GOALS = ("Factor a monic quadratic", "Complete the square for a monic quadratic")
SYLLABUS = dict(id="Outline", kind="syllabus", file="syllabus.md")
SLIDES = dict(id="Slides", kind="slides", file="slides.md")
LESSON = {
    "TEACHER.md": "## U1 Factoring\nFind two numbers with sum b and product c for x² + bx + c.\n"
                  "\n## U2 Completing the square\nAdd and subtract (b/2)² in x² + bx + c.\n",
    "PRACTICE.md": "## Q1 Factoring\nFactor x² + 5x + 6.\n"
                   "\n## Q2 Completing the square\nWrite x² + 6x + 5 in vertex form.\n",
    "ANSWERS.md": "## Q1 Factoring\n(x + 2)(x + 3).\n"
                  "\n## Q2 Completing the square\n(x + 3)² − 4.\n",
    "pedagogy.md": "# Synthetic teaching approach\nWork one example before stating the rule.\n",
}
REVIEW_FIXTURE = (
    "import sys\n"
    "from pathlib import Path\n"
    "from tests._support import report_fixtures\n"
    "report_fixtures(Path(sys.argv[1]))\n"
)
SYNTHETIC = "check（合成审查夹具 / synthetic review fixtures）"
ignored_files = shutil.ignore_patterns(
    ".git", "local", "build", "__pycache__", "dist", "workspaces", ".venv", ".env*", "settings.local.json",
    ".DS_Store", "*.py[cod]", "*.egg-info", "*.backup.zip", "*-backup-*.zip", "*.pdf", "*.ppt", "*.pptx",
    "*.key", "*.doc", "*.docx",
)
# Also cover absolute paths in diagnostics and Codex output outside the known roots.
ABSOLUTE_PATH = re.compile(r"""(?<![\w:/\\.>])
    (?:[A-Za-z]:[/\\]+|\\{2,}|/{1,2}) (?![/\\])
    [^\s"'`<>()\[\]{},:;，。]+""", re.VERBOSE)


def ignore_copy(directory, names):
    return ignored_files(directory, names) | {name for name in names if (Path(directory) / name).is_symlink()}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def run_command(command, cwd, *, env=None, input=None, timeout=30):
    return subprocess.run(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL if input is None else None,
                          input=input, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout)


def markdown_output(title, output):
    longest = max(map(len, re.findall(r"`{3,}", output)), default=0)
    fence = "`" * max(3, longest + 1)
    newline = "" if output.endswith("\n") else "\n"
    return f"### {title}\n\n{fence}text\n{output}{newline}{fence}"


class Scenario:
    def __init__(self, root, env):
        self.root = root
        self.env = env
        self.transcript = []

    def add(self, title, output):
        self.transcript.append(markdown_output(title, output))

    def run(self, command, *, input=None, expected=0):
        result = run_command(command, self.root, env=self.env, input=input)
        if result.returncode != expected:
            self.add("命令输出 / Command output", result.stdout + result.stderr)
            raise ValueError(f"`{shlex.join(command)}` 退出码 / exit code {result.returncode}"
                             f"（预期 / expected {expected}）")
        return result

    def cli(self, *args, **options):
        return self.run([*PYTHON, "-m", "tutormax", *args], **options)

    def next(self, title, step, number, *, workspace=None, sub=None, status="current"):
        path = [] if workspace is None else [workspace]
        text = self.cli("next", "--lang", "zh", *path).stdout
        self.add(title, text)
        require(text.strip(), f"「{title}」的 next --lang zh 没有输出 / missing guide text")
        state = json.loads(self.cli("next", "--json", *path).stdout)
        wanted = dict(id=step, n=number, sub=sub, status=status)
        require(state["current"] == wanted, f"「{title}」的步骤 / step {state['current']!r}"
                                             f"（预期 / expected {wanted!r}）")
        return state

    def init(self):
        self.cli("init", FIRST, "--course", "Synthetic algebra", "--language", "en", "--author-session", AUTHOR)
        self.next("自建课程后 / After creating a course", "materials", 3)
        return self.root / FIRST

    def hook(self, *options):
        output = self.cli("hook", "session-start", *options, input="{}").stdout
        title = shlex.join(("hook", "session-start", *options))
        if not options:
            self.add(title, output)
            return output
        payload = json.loads(output)
        self.add(title, json.dumps(payload, ensure_ascii=False, indent=2))
        context = payload["hookSpecificOutput"]
        require(context["hookEventName"] == "SessionStart", "Codex hook 未标记 SessionStart / Missing SessionStart event")
        return context["additionalContext"]

    def confirm(self):
        self.cli("confirm-scope", FIRST)
        self.next("确认范围后 / After confirming scope", "lesson_review", 5, sub="write_lesson")

    def prepare_lesson(self):
        for name, data in LESSON.items():
            (self.root / FIRST / name).write_bytes(data.encode("utf-8"))
        return self.next("写好教案后 / After writing the lesson", "lesson_review", 5, sub="request_reviews")

    def synthetic_review(self):
        self.run([*PYTHON, "-c", REVIEW_FIXTURE, FIRST])
        result = self.cli("check", FIRST)
        self.add(SYNTHETIC, result.stdout)
        require(result.stdout.startswith("PASS "), "check 未报告 PASS / check did not report PASS")


def set_scope(workspace, goals=GOALS, *, sources=(), label=None):
    path = workspace / "scope.json"
    scope = json.loads(path.read_bytes())
    scope["sources"] = list(sources)
    scope["targets"] = [dict(id=f"T{i}", label=goal, refs=[dict(source=row["id"], at=str(i)) for row in sources])
                        for i, goal in enumerate(goals, 1)]
    if label is not None:
        scope["label"] = label
    path.write_bytes((json.dumps(scope, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    entries = "".join(f"{i}. {goal}\n" for i, goal in enumerate(goals, 1))
    for source in sources:
        content = f"# Synthetic {source['kind']}\n\n{entries}"
        (workspace / "inputs" / source["file"]).write_bytes(content.encode("utf-8"))


def fresh_session(case):
    case.next("初次打开 / First opening", "start", 0)
    workspace = case.init()
    set_scope(workspace, label=LABEL)
    case.next("填写目标后 / After writing goals", "scope", 4)
    case.confirm()
    state = case.prepare_lesson()
    require(state["workspace"] == FIRST, "无参数 next 未找到已建工作区 / next did not discover the workspace")
    for options in ((), ("--client", "codex")):
        message = case.hook(*options)
        require("「继续」" in message and f"上次停在：{LABEL} 第 5 步 备课与审查" in message
                and f"Last stop: {LABEL} step 5 Prepare and review" in message,
                f"{shlex.join(('hook', 'session-start', *options))} 未提示续做这一段的第 5 步"
                " / did not offer to resume this segment at step 5")
    return ("无参数 next 找到工作区，两种 hook 都显示续做提示、段名和第 5 步。"
            " / Both hooks offer to resume the discovered segment at step 5.")


def changed_slides(case):
    workspace = case.init()
    set_scope(workspace, sources=(SLIDES,))
    case.next("登记课件和目标后 / After registering slides and goals", "scope", 4)
    case.confirm()
    case.prepare_lesson()
    case.synthetic_review()
    case.next("课件改动前 / Before changing slides", "teach", 6)

    slides = "inputs/" + SLIDES["file"]
    with (workspace / slides).open("ab") as stream:
        stream.write(b"\nRevised synthetic slide text.\n")
    state = case.next("课件改动后 / After changing slides", "scope", 4, status="stale")
    require(state["changed"] == [slides], f"changed 应只列出 / should only list {slides}: {state['changed']!r}")
    failure = case.cli("check", FIRST, expected=1)
    case.add("改课件后的 check / check after the slide change", failure.stdout + failure.stderr)
    require("confirm-scope" in failure.stderr, "check 未要求重新确认范围 / check did not require scope confirmation")
    return (f"改动 `{slides}` 后，next 列出该文件并回到第 4 步（`stale`），check 要求重新确认。"
            " / The changed slides returned to step 4 (stale) and blocked check until reconfirmation.")


def goals_only(case):
    workspace = case.init()
    set_scope(workspace, GOALS[:1])
    case.next("只填一条目标后 / After writing one goal", "scope", 4)
    case.confirm()
    return "一条目标即可确认范围并进入第 5 步。 / One goal without materials was enough to confirm scope and reach step 5."


def no_git(case):
    require(not (case.root / ".git").exists(), "副本含 .git / The copy contains .git")
    output = case.cli("doctor", "--json").stdout
    case.add("doctor --json", output)
    diagnosis = json.loads(output)
    repository = next((row for row in diagnosis["checks"] if row["id"] == "repository"), {})
    require(diagnosis["ok"] is True and repository.get("status") == "skip" and repository.get("required") is False,
            f"doctor 应把无 Git 的仓库列作可选警告 / doctor should treat the Git-less checkout as optional: {repository!r}")
    require("codex" in diagnosis["ai_tools"], "doctor 未找到测试用 Codex / doctor did not find the Codex fixture")
    case.next("无工作区时 / Without a workspace", "start", 0)
    require("「开始 Max」" in case.hook("--client", "codex"), "hook 未给出「开始 Max」 / hook did not offer Start Max")
    require((case.root / "AGENTS.md").is_file(), "缺少 / Missing AGENTS.md")
    for skill in ("max-start", "max-continue"):
        relative = f"skills/{skill}/SKILL.md"
        installed = case.root / ".agents" / relative
        source = case.root / "tutormax" / relative
        require(installed.is_file() and installed.read_bytes() == source.read_bytes(),
                f".agents/{relative} 缺失或与源文件不同 / is missing or differs from the source")
    return ("doctor 可继续，hook 提示开始 Max，入口存在且两份 skill 与源文件一致。"
            " / Doctor is ready, the hook offers Start Max, and the entry point and synced skills are present.")


def two_segments(case):
    first = case.init()
    set_scope(first, sources=(SYLLABUS, SLIDES), label=LABEL)
    case.next("登记大纲、课件和目标后 / After registering the syllabus, slides and goals", "scope", 4)
    case.confirm()
    case.prepare_lesson()
    case.synthetic_review()
    case.next("审查通过后 / After loading the synthetic reviews", "teach", 6)

    for unit, item, result in (("U1", "Q1", "correct"), ("U2", "Q2", "partial")):
        case.cli("record", FIRST, "--unit", unit, "--item", item, "--kind", "attempt", "--result", result,
                 "--first-try", "--note", "Synthetic answer")
    progress = json.loads(case.cli("progress", FIRST, "--json").stdout)
    units = [(row["unit"], row["status"]) for row in progress["units"]]
    require(units == [("U1", "mastered"), ("U2", "consolidate")], f"第一段进度 / First segment progress: {units!r}")
    case.next("记录作答后 / After recording attempts", "teach", 6)
    archive = case.cli("pack", FIRST).stdout
    case.add("pack", archive)
    require((case.root / archive.strip()).is_file(), "pack 未生成导出文件 / pack did not create the export")
    exported = case.next("导出后 / After exporting", "teach", 6)
    suggestion = exported["next_segment"]
    command = shlex.split(suggestion["command"])
    wanted = [Path(sys.executable).as_posix(), "-m", "tutormax", "init", SECOND,
              "--continue-from", FIRST, "--author-session", AUTHOR]
    require(suggestion["workspace"] == SECOND and command == wanted,
            f"续建命令 / Unexpected continuation command: {suggestion!r}")
    case.add("运行续建命令 / Running the continuation command", case.run(command).stdout)

    state = case.next("第二段 / Second segment", "scope", 4, workspace=SECOND)
    carry = state["carry_over"]
    units = [(row["unit"], row["status"]) for row in carry["units"]]
    require(carry["available"] is True and carry["untouched"] == [] and units == [("U2", "consolidate")],
            f"第二段应只提醒巩固 U2 / Second segment should carry over only U2: {carry!r}")
    second = case.root / SECOND
    scope = json.loads((second / "scope.json").read_bytes())
    settings = json.loads((second / "progress.json").read_bytes())
    require(scope["sources"] == [SYLLABUS] and not (second / "inputs" / SLIDES["file"]).exists(),
            "第二段应只保留大纲登记和文件 / Only the syllabus should be registered and copied")
    require(scope["language"] == settings["language"] == "en", "第二段未沿用语言 / Language was not carried over")
    for name in ("inputs/" + SYLLABUS["file"], "pedagogy.md"):
        require((first / name).read_bytes() == (second / name).read_bytes(), f"第二段未完整复制 / Copy differs: {name}")
    catalogue = json.loads((case.root / "pro/catalogue.json").read_bytes())
    expected = [dict(id=key, code=row["code"], title=row["title"]) for key, row in sorted(catalogue.items())]
    case.add("next --json 中的 packs / packs from next --json", json.dumps(state["packs"], ensure_ascii=False, indent=2))
    require(state["packs"] == expected, "packs 与课程包目录不同 / packs differs from the catalogue")
    return ("成功导出第一段。第二段到第 4 步，仅有 U2 需要巩固，沿用大纲、语言和讲法，课程包清单齐全。"
            " / The export and continuation worked. Only U2 needs consolidation. The syllabus, language, "
            "teaching approach and pack list were verified.")


CHECKS = (
    ("fresh-session", "全新会话续做 / Resume in a fresh session", fresh_session),
    ("changed-slides", "换课件退回第 4 步 / Changed slides return to step 4", changed_slides),
    ("goals-only", "自建课程走到第 4 步 / Reach step 4 with a learning goal", goals_only),
    ("no-git", "没有 Git 的复制品 / A copy without Git", no_git),
    ("two-segments", "两段流程 / Two segments", two_segments),
)


def codex_notes(executable, temporary, passed):
    if not executable:
        return ["跳过（找不到 Codex） / Skipped (Codex was not found on PATH)."]
    notes = []
    for name, prompt in (("fresh-session", "继续"), ("no-git", "你能做什么？")):
        if not passed[name]:
            notes.append(f"「{prompt}」跳过（对应检查失败） / Skipped because the corresponding check failed.")
            continue
        command = [str(executable), "exec", "-s", "read-only", "--skip-git-repo-check", prompt]
        try:
            result = run_command(command, temporary / name, timeout=180)
        except (OSError, subprocess.SubprocessError) as error:
            notes.append(f"「{prompt}」执行未完成 / Run did not complete · {error}")
            continue
        notes.append(markdown_output(f"「{prompt}」", result.stdout))
        if result.returncode:
            notes.append(markdown_output(f"退出码 / Exit code {result.returncode}", result.stderr))
    return notes


def redact_paths(report, paths):
    replacements = {}
    for path, placeholder in paths:
        for alias in {path, path.resolve()}:
            if alias == alias.parent:
                continue
            for value in {str(alias), alias.as_posix()}:
                for representation in (value, shlex.quote(value), json.dumps(value, ensure_ascii=False)[1:-1],
                                       json.dumps(value)[1:-1]):
                    replacements[representation] = placeholder
    for value in sorted(replacements, key=len, reverse=True):
        report = report.replace(value, replacements[value])
    return ABSOLUTE_PATH.sub("<path>", report)


def acceptance(temporary, with_codex):
    codex = shutil.which("codex") if with_codex else None
    executable = Path(codex).absolute() if codex else None
    shims = temporary / "bin"
    shims.mkdir()
    tool = shims / ("codex.exe" if os.name == "nt" else "codex")
    tool.write_bytes(b"")  # doctor checks discovery only, so this file is never executed.
    tool.chmod(0o755)
    env = dict(os.environ, PATH=str(shims) + os.pathsep + os.environ.get("PATH", ""),
               PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    for key in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CODEX_THREAD_ID", "CODEX_SESSION_ID",
                "PYTHONPATH", "PYTHONHOME", "PYTHONSAFEPATH"):
        env.pop(key, None)

    passed, sections = {}, []
    paths = [(ROOT, "<repo>"), (temporary, "<repo>"), (Path(sys.executable), "<python>")]
    if executable is not None:
        paths.append((executable, "<path>"))
    for number, (name, title, check) in enumerate(CHECKS, 1):
        case = Scenario(temporary / name, env)
        paths.append((case.root, "<repo>"))
        try:
            shutil.copytree(ROOT, case.root, ignore=ignore_copy)
            case.cli("sync")
            reason = check(case)
        except Exception as error:
            # Record CLI regressions and filesystem errors without losing the remaining checks.
            passed[name] = False
            reason = str(error) or type(error).__name__
        else:
            passed[name] = True
        verdict = "PASS" if passed[name] else "FAIL"
        sections.extend([f"## {number}. {title}\n\n**{verdict}** · {reason}", *case.transcript])

    sections.append("## Codex（可选） / Codex (optional)")
    sections.extend(codex_notes(executable, temporary, passed) if with_codex else
                    ["跳过（未启用 `--with-codex`） / Skipped (`--with-codex` was not enabled)."])
    heading = f"# Max 验收 / Max acceptance\n\n**{sum(passed.values())}/{len(CHECKS)} PASS**"
    report = "\n\n".join([heading, *sections]) + "\n"
    return redact_paths(report, paths), int(not all(passed.values()))


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, metavar="REPORT.md", help="写入报告文件 / Write the report to a file")
    parser.add_argument("--keep", action="store_true", help="保留临时副本 / Keep the temporary copies")
    parser.add_argument("--with-codex", action="store_true", help="附上 Codex 回答 / Include responses from Codex")
    args = parser.parse_args()
    temporary = Path(tempfile.mkdtemp(prefix="max-acceptance-"))
    try:
        report, status = acceptance(temporary, args.with_codex)
        if args.out is None:
            print(report, end="")
        else:
            args.out.write_bytes(report.encode("utf-8"))
        return status
    finally:
        if args.keep:
            print(f"临时副本 / Temporary copies · {temporary}", file=sys.stderr)
        else:
            shutil.rmtree(temporary)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as error:
        sys.exit(f"验收未完成 / Could not run acceptance · {error}")

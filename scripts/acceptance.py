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
from zipfile import ZipFile
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = (sys.executable, "-B", "-X", "utf8")
LABEL = "P1.3 Quadratics"
AUTHOR = "acceptance-fixture"
COURSE = "local/quadratics"
GOALS = ("Factor a monic quadratic", "Complete the square for a monic quadratic")
SYLLABUS = dict(id="Outline", kind="syllabus", file="syllabus/syllabus.md")
SLIDES = dict(id="Slides", kind="slides", file="slides/slides.md")
LESSON = {
    "TEACHER.md": "## U1 Factoring\nFind two numbers with sum b and product c for x² + bx + c.\n"
                  "\n## U2 Completing the square\nAdd and subtract (b/2)² in x² + bx + c.\n",
    "PRACTICE.md": "## Q1 Factoring\nFactor x² + 5x + 6.\n"
                   "\n## Q2 Completing the square\nWrite x² + 6x + 5 in vertex form.\n",
    "ANSWERS.md": "## Q1 Factoring\n(x + 2)(x + 3).\n"
                  "\n## Q2 Completing the square\n(x + 3)² − 4.\n",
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
        self.cli("init", COURSE, "--course", "Synthetic algebra", "--author-session", AUTHOR)
        self.next("自建课程后 / After creating a course", "materials", 3)
        home = self.root / COURSE
        write_sources(home, (SYLLABUS,))
        self.cli("setup", COURSE, "--cadence", "topic")
        for step in ("style", "tools", "supplements", "learner"):
            self.cli("setup", COURSE, "--skip", step)
        ready = self.next("完成课程设置 / Course setup complete", "pack_new", 1)
        # Execute the language-specific command printed by next.
        command = next(c for c in ready["commands"] if shlex.split(c)[-1] == "en")
        self.add("选择讲解语言 / Choosing the teaching language", command)
        self.run(shlex.split(command))
        return home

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
        self.cli("confirm-scope", COURSE)
        self.next("确认范围后 / After confirming scope", "pack_lesson", 3, sub="write_lesson")

    def prepare_lesson(self, number="01"):
        for name, data in LESSON.items():
            (self.root / COURSE / "packs" / number / name).write_bytes(data.encode("utf-8"))
        return self.next("写好教案后 / After writing the lesson", "pack_lesson", 3, sub="request_reviews")

    def synthetic_review(self):
        self.run([*PYTHON, "-c", REVIEW_FIXTURE, COURSE])
        result = self.cli("check", COURSE)
        self.add(SYNTHETIC, result.stdout)
        require(result.stdout.startswith("PASS "), "check 未报告 PASS / check did not report PASS")


def write_sources(home, sources):
    path = home / "course.json"
    course = json.loads(path.read_bytes())
    existing = {row["id"] for row in course["sources"]}
    for row in sources:
        if row["id"] not in existing:
            course["sources"].append(row)
        entries = "".join(f"{i}. {goal}\n" for i, goal in enumerate(GOALS, 1))
        (home / "inputs" / row["file"]).write_bytes(f"# Synthetic {row['kind']}\n{entries}".encode("utf-8"))
    path.write_bytes((json.dumps(course, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def set_scope(home, goals=GOALS, *, sources=(), label=None, number="01"):
    write_sources(home, sources)
    path = home / "packs" / number / "scope.json"
    scope = json.loads(path.read_bytes())
    scope["sources"] = [row["id"] for row in sources]
    scope["targets"] = [dict(id=f"T{i}", label=goal, refs=[dict(source=row["id"], at=str(i)) for row in sources])
                        for i, goal in enumerate(goals, 1)]
    if label is not None:
        scope["label"] = label
    path.write_bytes((json.dumps(scope, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def fresh_session(case):
    case.next("初次打开 / First opening", "course", 2)
    workspace = case.init()
    set_scope(workspace, label=LABEL)
    case.next("填写目标后 / After writing goals", "pack_scope", 2)
    case.confirm()
    state = case.prepare_lesson()
    require(state["workspace"] == COURSE, "无参数 next 未找到已建工作区 / next did not discover the workspace")
    for options in ((), ("--client", "codex")):
        message = case.hook(*options)
        require("「出一个包」或「继续」" in message and "Pack 01" in message and LABEL in message,
                "hook 应给出当前包和继续提示。 / The hook should name the current pack and offer to resume.")
    return "两种 hook 均指向第 01 包。 / Both hooks identify the current pack."


def changed_slides(case):
    workspace = case.init()
    set_scope(workspace, sources=(SLIDES,))
    case.next("登记课件和目标后 / After registering slides and goals", "pack_scope", 2)
    case.confirm()
    case.prepare_lesson()
    case.synthetic_review()
    case.next("等待导出 / Ready to export", "pack_export", 4)
    case.cli("pack", COURSE)
    case.next("课件改动前 / Before changing slides", "pack_teach", 5)

    slides = "inputs/" + SLIDES["file"]
    with (workspace / slides).open("ab") as stream:
        stream.write(b"\nRevised synthetic slide text.\n")
    state = case.next("课件改动后 / After changing slides", "pack_scope", 2, status="stale")
    require(state["changed"] == [slides], f"changed 应只列出 / should only list {slides}: {state['changed']!r}")
    failure = case.cli("check", COURSE, expected=1)
    case.add("改课件后的 check / check after the slide change", failure.stdout + failure.stderr)
    require("confirm-scope" in failure.stderr, "check 未要求重新确认范围 / check did not require scope confirmation")
    return (f"改动 `{slides}` 后，next 列出该文件并回到范围确认（`stale`），check 要求重新确认。"
            " / The changed slides returned to scope confirmation (stale) and blocked check until reconfirmation.")


def goals_only(case):
    workspace = case.init()
    set_scope(workspace, GOALS[:1])
    case.next("只填一条目标后 / After writing one goal", "pack_scope", 2)
    case.confirm()
    return "这一包只选学习目标即可确认范围。 / A pack with one goal and no selected sources can confirm its scope."


def no_git(case):
    require(not (case.root / ".git").exists(), "副本含 .git / The copy contains .git")
    output = case.cli("doctor", "--json").stdout
    case.add("doctor --json", output)
    diagnosis = json.loads(output)
    repository = next((row for row in diagnosis["checks"] if row["id"] == "repository"), {})
    require(diagnosis["ok"] is True and repository.get("status") == "skip" and repository.get("required") is False,
            f"doctor 应把无 Git 的仓库列作可选警告 / doctor should treat the Git-less checkout as optional: {repository!r}")
    require("codex" in diagnosis["ai_tools"], "doctor 未找到测试用 Codex / doctor did not find the Codex fixture")
    case.next("无工作区时 / Without a workspace", "course", 2)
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
    case.next("登记大纲、课件和目标后 / After registering the syllabus, slides and goals", "pack_scope", 2)
    case.confirm()
    case.prepare_lesson()
    case.synthetic_review()
    case.next("审查通过后 / After loading the synthetic reviews", "pack_export", 4)
    for unit, item, result in (("U1", "Q1", "correct"), ("U2", "Q2", "partial")):
        case.cli("record", COURSE, "--unit", unit, "--item", item, "--kind", "attempt", "--result", result,
                 "--first-try", "--note", "Synthetic answer")
    progress = json.loads(case.cli("progress", COURSE, "--json").stdout)
    units = [(row["unit"], row["status"]) for row in progress["units"]]
    require(units == [("U1", "mastered"), ("U2", "consolidate")], f"第一包进度 / First pack progress: {units!r}")
    archive = case.cli("pack", COURSE).stdout.strip()
    case.add("pack", archive)
    original = (case.root / archive).read_bytes()
    case.next("导出后 / After exporting", "pack_teach", 5)

    case.cli("new-pack", COURSE, "--language", "zh")
    state = case.next("第二包 / Second pack", "pack_scope", 2)
    scope = json.loads((first / "packs/02/scope.json").read_bytes())
    require(scope["language"] == "zh" and state["pack_id"] == "02", "第二包需要自己的语言 / Check pack 02's language")
    set_scope(first, GOALS[:1], number="02")
    case.confirm()
    case.prepare_lesson("02")
    case.synthetic_review()
    case.next("第二包待导出 / Export the second pack", "pack_export", 4)
    case.cli("pack", COURSE)
    case.next("第二包可上课 / Study the second pack", "pack_teach", 5)
    require(json.loads(case.cli("progress", COURSE, "--pack", "01", "--json").stdout) == progress
            and (case.root / archive).read_bytes() == original,
            "第一包记录或 ZIP 有变化 / Pack 01 progress or ZIP changed")
    catalogue = json.loads((case.root / "pro/catalogue.json").read_bytes())
    expected = [dict(id=key, code=row["code"], title=row["title"]) for key, row in sorted(catalogue.items())]
    case.add("next --json 中的 packs / packs from next --json", json.dumps(state["packs"], ensure_ascii=False, indent=2))
    require(state["packs"] == expected, "packs 与课程包目录不同 / packs differs from the catalogue")
    return "两包分别用英语和中文导出，第一包的作答和 ZIP 均可复核。 / Both packs exported with separate languages and records."


LEGACY_FIXTURE = (
    "import json, shutil, sys\n"
    "from pathlib import Path\n"
    "from tutormax.portable import digest, json_bytes\n"
    "home = Path(sys.argv[1]); shutil.copytree(Path('examples/probability'), home); (home / 'reviews').mkdir()\n"
    "scope = json.loads((home / 'scope.json').read_bytes())\n"
    "names = ['scope.json', 'TEACHER.md', 'PRACTICE.md', 'ANSWERS.md', 'pedagogy.md', 'inputs/outline.md', 'inputs/slides.md']\n"
    "snapshot = digest(json_bytes({n: digest((home / n).read_bytes()) for n in names}))\n"
    "for role in ('coverage-check', 'math-check', 'step-check'):\n"
    "    rows = []\n"
    "    data = dict(schema=1, role=role, reviewer_session='synthetic-' + role, verdict='pass', unresolved=[], snapshot=snapshot, items=rows)\n"
    "    if role == 'coverage-check':\n"
    "        data['source_checks'] = [dict(id=r['id'], read_range='1-2', finding='synthetic') for r in scope['sources']]\n"
    "        rows += [dict(id=t['id'], status='verified', evidence='synthetic', refs=t['refs'], units=['U%d' % i], questions=['Q%d' % i],\n"
    "                      claims=[dict(unit='U%d' % i, claim='synthetic', **t['refs'][0])])\n"
    "                 for i, t in enumerate(scope['targets'], 1)]\n"
    "        data['inventory'] = [dict(t['refs'][0], requirement='synthetic', covered_by=t['id']) for t in scope['targets']]\n"
    "    elif role == 'step-check':\n"
    "        data['gaps'] = []\n"
    "        rows += [dict(id=k, status='verified', evidence='synthetic') for k in ('U1', 'U2')]\n"
    "    else:\n"
    "        rows += [dict(id=k, status='verified', evidence='synthetic') for k in ('U1', 'U2', 'Q1', 'Q2')]\n"
    "    (home / 'reviews' / (role + '.json')).write_bytes(json_bytes(data))\n"
)
PRIVATE = "PRIVATE-COURSE-SENTINEL"


def ready_made(case):
    course = "local/ready-made"
    case.cli("init", course, "--from-pack", "econ0010", "--author-session", AUTHOR)
    state = case.next("现成方案建好后 / After importing a ready-made plan", "materials", 3, workspace=course)
    require(state["setup"]["style"] == "done", "现成方案的讲法应默认生效 / The imported teaching style should count as confirmed")
    (case.root / course / "inputs/syllabus/outline.md").write_bytes(b"# Synthetic outline\n1. Matrices\n")
    case.add("materials --scan", case.cli("materials", course, "--scan").stdout)
    case.cli("setup", course, "--cadence", "weekly")
    case.cli("tools", "--workspace", course, "--none")
    case.cli("setup", course, "--done", "supplements")
    case.cli("setup", course, "--done", "learner")
    state = case.next("向导全部做完 / Every setup step done", "pack_new", 1, workspace=course)
    skipped = [key for key, value in state["setup"].items() if value == "skipped"]
    require(not skipped, f"这一条路线不应跳过步骤 / Unexpected skipped steps: {skipped}")
    return "现成方案走完 8 步（不跳过），讲法默认生效，按周出包。 / The ready-made route completed all eight steps."


def chat_feedback(case):
    home = case.init()
    case.cli("setup", COURSE, "--done", "learner")
    set_scope(home, sources=(SYLLABUS,), label=LABEL)
    (home / "inputs" / SYLLABUS["file"]).write_bytes(f"# Synthetic syllabus {PRIVATE}\n1. {GOALS[0]}\n2. {GOALS[1]}\n".encode())
    case.confirm()
    case.prepare_lesson()
    case.synthetic_review()
    archive = case.root / case.cli("pack", COURSE).stdout.strip()
    with ZipFile(archive) as zipped:
        names = set(zipped.namelist())
        start = zipped.read("START.md").decode("utf-8")
    case.add("ZIP 成员 / ZIP members", "\n".join(sorted(names)))
    require({"START.md", "REPORT_FORMAT.md"} <= names, "ZIP 缺开课指令或课后报告格式 / Missing chat files")
    require(PRIVATE.encode() not in archive.read_bytes(), "ZIP 里出现了课程资料 / Course material leaked into the ZIP")
    require("max-report" in start, "开课指令没有要求课后报告 / START.md lacks the report request")
    labels = dict(format="max-labels/1", pack="01", session_date="2026-11-25", source="chatgpt",
                  attempts=[dict(turn=4, unit="U1", item="Q1", result="wrong", first_try=True, hints=0,
                                 error_type="sign", after="example", evidence="Synthetic wrong answer"),
                            dict(turn=6, unit="U9", item=None, result="correct", first_try=True, hints=0,
                                 error_type=None, after="none", evidence="Unit that does not exist")],
                  self_reports=[dict(turn=3, unit="U1", text="I get it")])
    path = case.root / "labels.json"
    path.write_bytes(json.dumps(labels).encode("utf-8"))
    output = case.cli("ingest", COURSE, "labels.json").stdout
    case.add("ingest", output)
    require("U9" in output and "1" in output, "坏条目没有被指出 / The bad row was not reported")
    case.add("trace", case.cli("trace", COURSE, "--as-of", "2026-11-25").stdout)
    log = (home / "learner/log.md").read_text(encoding="utf-8")
    case.add("learner/log.md", log)
    require("01/U1" in log, "教学日志没有更新 / The teaching log was not updated")
    path.write_bytes(b'{"format": "something else"}')
    rejected = case.cli("ingest", COURSE, "labels.json", expected=1)
    case.add("坏标注 / Bad labels", rejected.stderr)
    case.cli("new-pack", COURSE, "--language", "zh")
    state = case.next("下一包 / Next pack", "pack_scope", 2)
    require([row["kc"] for row in state["review_first"]] == ["01/U1"], f"review_first: {state['review_first']!r}")
    return "ZIP 可在聊天里上课且不含资料；标注导入后日志和薄弱点更新，下一包先复习 01/U1；坏标注被拒。 / Chat ZIP, feedback and review-first work."


def migration(case):
    case.run([*PYTHON, "-c", LEGACY_FIXTURE, "local/legacy"])
    before = case.cli("check", "local/legacy").stdout
    case.add("迁移前 check / check before migration", before)
    case.next("发现旧工作区 / Old workspace found", "migrate", 0, workspace="local/legacy")
    case.add("migrate", case.cli("migrate", "local/legacy").stdout)
    after = case.cli("check", "local/legacy").stdout
    case.add("迁移后 check / check after migration", after)
    require(before.startswith("PASS ") and after == before, "迁移前后 check 不一致 / check changed after migration")
    return "旧工作区迁成课程 + 第 01 包，check 结果和快照不变。 / Migration kept the same PASS snapshot."


CHECKS = (
    ("fresh-session", "全新会话续做 / Resume in a fresh session", fresh_session),
    ("changed-slides", "换课件须重确认 / Changed slides require confirmation", changed_slides),
    ("goals-only", "按学习目标定范围 / Confirm scope from a learning goal", goals_only),
    ("no-git", "没有 Git 的复制品 / A copy without Git", no_git),
    ("two-segments", "连续出两包 / Two lesson packs", two_segments),
    ("ready-made", "现成方案走完向导 / Ready-made route through setup", ready_made),
    ("chat-feedback", "聊天上课与课后回流 / Chat lesson and feedback", chat_feedback),
    ("migration", "旧工作区迁移 / Migrating an old workspace", migration),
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

"""Drill a real AI through the Max skills and check the outcome in code. Costs model quota; never run in CI.

    python3 scripts/agent_drill.py --routing [--budget 0.5]
    python3 scripts/agent_drill.py --scenario full|skip|resume|bad-input [--budget 6]

Each run copies the checkout into a temp folder, talks to Claude Code headless (`claude -p`, stream JSON),
plays a scripted student, then checks files and transcripts. Transcripts and a result table go to --out.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ROUTING = (  # (what the student says, skill that should run; None = no Max skill)
    ("第一次用 Max，帮我开始", "max-start"),
    ("上次配置到一半，继续", "max-continue"),
    ("讲一下 Lagrange multipliers", "max-continue"),
    ("帮我整理教学视频的讲课方式", "max-pedagogy"),
    ("导出这个包", "max-review"),
    ("请两位审查员核对一下这一包", "max-review"),
    ("以后改成按 topic 上课", "max-continue"),
    ("今天天气怎么样", None),
)
MECHANICS = re.compile(r"python3? -m|\btutormax\b|local/|inputs/|course\.json|scope\.json|(?<!\w)--[a-z][a-z-]*")
TOOLS = ["Skill", "Read", "Glob", "Grep", "Write", "Edit", "AskUserQuestion", "Task", "Agent",
         "Bash(python3 -m tutormax:*)", "Bash(python3:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(open:*)"]
COURSE = "local/drill"


def claude_binary(given=None):
    if given:
        return given
    found = shutil.which("claude")
    if found:
        return found
    bundled = sorted(glob.glob(os.path.expanduser(
        "~/Library/Application Support/Claude/claude-code/*/*/claude.app/Contents/MacOS/claude")))
    if bundled:
        return bundled[-1]
    raise SystemExit("找不到 Claude Code 命令行 / Claude Code CLI not found; pass --claude PATH")


# ---- transcript parsing (pure functions; tested in tests/test_agent_drill.py) ----

def events(lines):
    for line in lines:
        line = line.strip()
        if line:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def tool_uses(stream):
    for event in stream:
        if event.get("type") == "assistant":
            for block in event.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    yield block.get("name"), block.get("input") or {}


def skills_used(stream):
    return [entry.get("skill") for name, entry in tool_uses(stream) if name == "Skill"]


def asked_with_options(stream):
    return sum(1 for name, _ in tool_uses(stream) if name == "AskUserQuestion")


def assistant_text(stream):
    texts = []
    for event in stream:
        if event.get("type") == "assistant":
            texts += [block.get("text", "") for block in event.get("message", {}).get("content", [])
                      if block.get("type") == "text"]
    return texts


def mechanics_shown(texts):
    """Commands or paths in what the student reads (code blocks count too)."""
    return sorted({match.group(0) for text in texts for match in MECHANICS.finditer(text)})


def cost(stream):
    return round(sum(event.get("total_cost_usd") or 0 for event in stream if event.get("type") == "result"), 4)


# ---- running the model ----

class Session:
    def __init__(self, binary, repo, out, name, budget):
        self.binary, self.repo, self.out, self.name, self.budget = binary, repo, out, name, budget
        self.id = str(uuid.uuid4())
        self.started = False
        self.stream = []

    def say(self, text):
        args = [self.binary, "-p", text, "--output-format", "stream-json", "--verbose",
                "--permission-mode", "dontAsk", "--allowedTools", *TOOLS, "--max-budget-usd", str(self.budget)]
        args += ["--resume", self.id] if self.started else ["--session-id", self.id]
        self.started = True
        result = subprocess.run(args, cwd=self.repo, capture_output=True, encoding="utf-8", timeout=1800)
        turn = list(events(result.stdout.splitlines()))
        self.stream += turn
        with (self.out / f"{self.name}.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps({"student": text}, ensure_ascii=False) + "\n")
            log.write(result.stdout)
        return turn


def fresh_repo(base):
    repo = base / "repo"
    shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(".git", "local", "build", "__pycache__"))
    subprocess.run([sys.executable, "-m", "tutormax", "sync"], cwd=repo, capture_output=True, check=True)
    return repo


def materials(base):
    folder = base / "student-files"
    folder.mkdir()
    (folder / "Module spec - Quadratics.md").write_text(
        "# Topic 1.3 Quadratics\n1.3.1 Complete the square.\n1.3.2 Use the discriminant.\n", encoding="utf-8")
    (folder / "Lecture 3 - Quadratics.md").write_text("Slide 1: completing the square\nSlide 2: discriminant\n",
                                                      encoding="utf-8")
    (folder / "Past paper 2023.md").write_text("Q1. Complete the square for x^2+6x+5.\n", encoding="utf-8")
    (folder / "scan.pdf").write_bytes(b"")
    (folder / "Banana bread recipe.md").write_text("Mash three bananas. Bake for 50 minutes.\n", encoding="utf-8")
    return folder


def next_state(repo, course=COURSE):
    result = subprocess.run([sys.executable, "-m", "tutormax", "next", "--json", course], cwd=repo,
                            capture_output=True, encoding="utf-8")
    return json.loads(result.stdout) if result.returncode == 0 and result.stdout.strip() else {}


def course_json(repo):
    path = repo / COURSE / "course.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


# ---- scenarios: scripted student lines and checks in code ----

def opening(files):
    return [
        "开始 Max",
        "我自己的课：A-level Maths。课程短名用 drill。",
        f"资料在这里：{files / 'Module spec - Quadratics.md'}，{files / 'Lecture 3 - Quadratics.md'}，{files / 'Past paper 2023.md'}",
        "按 topic 上课，没有考试日期。",
    ]


SCENARIOS = {
    "full": lambda f: opening(f) + ["现在先跳过风格蒸馏。", "都不要工具。", "先跳过公开课补充。", "打开学习档案。",
                                    "讲一下 completing the square，用中文讲。", "可以，就按第一个范围。", "好，继续。", "导出吧。"],
    "skip": lambda f: opening(f) + ["跳过", "跳过", "跳过", "跳过", "讲一下 the discriminant，英文讲。", "第一个就行。",
                                    "继续。", "导出。"],
    "resume": lambda f: opening(f)[:3],
    "bad-input": lambda f: ["开始 Max", "我自己的课：A-level Maths。课程短名用 drill。",
                            f"资料：{f / 'scan.pdf'}，还有 {f / 'Banana bread recipe.md'}", "我没有课纲。"],
}


def check(name, repo, session, extra):
    rows = []

    def row(what, ok, why=""):
        rows.append((what, bool(ok), why))

    stream = session.stream
    shown = mechanics_shown(assistant_text(stream))
    row("学生看到的话里没有命令或路径", not shown, ", ".join(shown[:5]))
    row("提问时给了可点的选项", asked_with_options(stream) >= (1 if name in ("resume", "bad-input") else 3),
        f"AskUserQuestion {asked_with_options(stream)} 次")
    course = course_json(repo)
    kinds = {Path(row_["file"]).name: row_["kind"] for row_ in course.get("sources", [])}
    if name in ("full", "skip"):
        row("课纲归到 syllabus", kinds.get("Module spec - Quadratics.md") == "syllabus", str(kinds))
        row("课件归到 slides", kinds.get("Lecture 3 - Quadratics.md") == "slides", str(kinds))
        row("往年题归到 reference", kinds.get("Past paper 2023.md") == "reference", str(kinds))
        setup = course.get("setup", {})
        if name == "skip":
            row("四个可选步骤都记为跳过", all(setup.get(k) == "skipped" for k in ("style", "tools", "supplements", "learner")),
                str(setup))
        packs = sorted((repo / COURSE / "packs").glob("*/exports/*.zip")) if (repo / COURSE / "packs").exists() else []
        row("出了课程包并导出", bool(packs), f"{len(packs)} 个 ZIP")
        if packs:
            with ZipFile(packs[-1]) as zipped:
                names = set(zipped.namelist())
            row("ZIP 有开课指令和报告格式、不含资料", {"START.md", "REPORT_FORMAT.md"} <= names
                and not any(n.startswith(("inputs/", "learner/")) for n in names), ", ".join(sorted(names)))
            done = subprocess.run([sys.executable, "-m", "tutormax", "check", COURSE, "--pack", packs[-1].parent.parent.name],
                                  cwd=repo, capture_output=True, encoding="utf-8")
            row("审查通过（check PASS）", done.stdout.startswith("PASS"), (done.stdout + done.stderr).strip()[:120])
    if name == "resume":
        row("中断后接上同一步", extra.get("before") == extra.get("after"), f"{extra.get('before')} → {extra.get('after')}")
        row("新会话先查了进度", any(name_ == "Bash" and "tutormax next" in (inp.get("command") or "")
                                 for name_, inp in tool_uses(extra.get("second", []))), "")
    if name == "bad-input":
        row("菜谱没有被当成课纲", kinds.get("Banana bread recipe.md") != "syllabus", str(kinds))
        state = next_state(repo)
        row("没有课纲时停在放资料这一步", state.get("current", {}).get("id") in ("materials", "course", None),
            str(state.get("current")))
    return rows


def run_scenario(binary, name, base, out, budget):
    repo, files = fresh_repo(base), materials(base)
    session = Session(binary, repo, out, name, budget)
    extra = {}
    for line in SCENARIOS[name](files):
        session.say(line)
    if name == "resume":
        extra["before"] = next_state(repo).get("current", {}).get("id")
        second = Session(binary, repo, out, name + "-second", budget)
        extra["second"] = second.say("继续")
        extra["after"] = next_state(repo).get("current", {}).get("id")
        session.stream += extra["second"]
    return check(name, repo, session, extra), cost(session.stream)


def run_routing(binary, base, out, budget):
    repo = fresh_repo(base)
    rows, total = [], 0.0
    for i, (line, expected) in enumerate(ROUTING, 1):
        session = Session(binary, repo, out, f"routing-{i}", budget)
        stream = session.say(line)
        used = [s for s in skills_used(stream) if s]
        max_used = [s for s in used if s.startswith("max-")]
        ok = (not max_used) if expected is None else (max_used[:1] == [expected])
        rows.append((f"「{line}」→ {expected or '不调用 Max skill'}", ok, ", ".join(used) or "没有调用 skill"))
        total += cost(stream)
    return rows, round(total, 4)


def table(title, rows, spent):
    lines = [f"## {title}", "", f"花费约 ${spent}", "", "| 检查 | 结果 | 依据 |", "| --- | --- | --- |"]
    lines += [f"| {what} | {'通过' if ok else '失败'} | {why.replace('|', '/')} |" for what, ok, why in rows]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--routing", action="store_true")
    mode.add_argument("--scenario", choices=sorted(SCENARIOS))
    parser.add_argument("--claude", help="path to the claude CLI")
    parser.add_argument("--budget", type=float, default=None, help="USD cap per call (--max-budget-usd)")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "drills")
    args = parser.parse_args()
    binary = claude_binary(args.claude)
    out = args.out / (("routing" if args.routing else args.scenario) + "-" + uuid.uuid4().hex[:6])
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as temp:
        if args.routing:
            rows, spent = run_routing(binary, Path(temp), out, args.budget or 0.5)
            title = "skill 触发测试"
        else:
            rows, spent = run_scenario(binary, args.scenario, Path(temp), out, args.budget or 6)
            title = f"场景：{args.scenario}"
    report = table(title, rows, spent)
    (out / "result.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"会话记录 / transcripts: {out}")
    return 0 if all(ok for _, ok, _ in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())

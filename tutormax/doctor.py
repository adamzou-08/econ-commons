"""Diagnose a local Max checkout and, optionally, one course workspace."""
import os
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

from .course import DIRECTORIES, course_manifest, demand, pack_ids, read_course, select_pack
from .portable import json_bytes, local_path
from .review import ROLES, review_path
from .sync import pending_updates
from .workspace import confirmation_inputs, read_scope, recorded_confirmation, scope_inputs


def git_output(git, cwd, *args):
    try:
        result = subprocess.run([git, *args], cwd=cwd, timeout=5, capture_output=True,
                                check=True, encoding="utf-8")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return result.stdout.strip()


def missing_reviews(workspace):
    missing = []
    for role in ROLES:
        try:
            review_path(workspace, role)
        except (OSError, ValueError):
            missing.append(f"reviews/{role}.json")
    return missing


def inspect_workspace(workspace):
    details = dict(path=str(workspace), course_valid=False, pack_id=None, scope_valid=None,
                   confirmed=None, missing_reports=[])
    try:
        _, course = read_course(workspace)
        for folder in DIRECTORIES:
            demand(local_path(workspace, folder).is_dir(), f"找不到课程目录 / Missing course folder: {folder}")
        course_manifest(workspace, course)
        ids = pack_ids(workspace)
        details["course_valid"] = True
        if ids:
            pack = select_pack(workspace, ids[-1], data=course)
            details.update(pack_id=pack.path.name, scope_valid=False,
                           missing_reports=[f"packs/{pack.path.name}/{name}" for name in missing_reviews(pack.path)])
            raw, scope = read_scope(pack)
            sources, _, _, _, hashes = scope_inputs(pack, raw, scope)
            details.update(scope_valid=True, confirmed=scope["confirmed"] and
                           recorded_confirmation(pack, scope) == confirmation_inputs(scope, sources, hashes, legacy=pack.legacy))
    except (ValueError, OSError) as error:
        return details, str(error)
    return details, None

def available_module(name):
    try:
        return find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def manim_launcher():
    executable = shutil.which("manim")
    if executable:
        return [executable]
    return [sys.executable, "-m", "manim"] if available_module("manim") else []


def has_repository_marker(root):
    """Read the checkout's single-line project name on Python 3.9 and later."""
    if not (root / "tutormax").is_dir():
        return False
    try:
        project = (root / "pyproject.toml").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False

    in_project = False
    for raw_line in project.splitlines():
        line = raw_line.partition("#")[0].strip()
        if line.startswith("["):
            in_project = line.endswith("]") and line[1:-1].strip() == "project"
        elif in_project:
            key, _, value = line.partition("=")
            if key.strip() == "name":
                return value.strip() in ('"tutormax"', "'tutormax'")
    return False


def detect_running_in(env=None):
    """Which AI tool is running this command, from markers the tools set in their shell environment."""
    env = os.environ if env is None else env
    if env.get("CLAUDECODE") or env.get("CLAUDE_CODE_ENTRYPOINT"):
        return "claude"
    if env.get("CODEX_THREAD_ID") or env.get("CODEX_SESSION_ID"):
        return "codex"
    return None


def diagnose(root, cwd, workspace=None, lang="zh", running_in=None):
    # Claude Code inside the desktop app (and Codex inside ChatGPT) is often not on PATH,
    # but a command it runs is evidently running inside it.
    running_in = running_in or detect_running_in()
    checks = []

    def add(check_id, ready, zh, en, required=True):
        checks.append({"id": check_id, "status": "pass" if ready else ("fail" if required else "skip"),
                       "required": required, "message": zh if lang == "zh" else en})

    python_ok = sys.version_info >= (3, 9)
    version = ".".join(map(str, sys.version_info[:3]))
    if python_ok:
        add("python", True, f"Python {version} 可用。", f"Python {version} is ready.")
    else:
        add("python", False, "从 python.org 安装 Python 3.9 或更新的版本。",
            "Install Python 3.9 or later from python.org.")

    git = shutil.which("git") if (root / ".git").exists() else None
    git_ok = git is not None and bool(git_output(git, cwd, "--version"))
    if git_ok:
        add("git", True, "Git 可用。", "Git is ready.")
    else:
        add("git", False, "要用 Git 更新，请通过 git clone 获取仓库。",
            "To update with Git, get the repository with git clone.", required=False)
    repo_ok = cwd.resolve().is_relative_to(root.resolve()) and has_repository_marker(root)
    if not repo_ok:
        add("repository", False, "在终端打开 ECON Commons 仓库的根目录。",
            "Open the ECON Commons repository folder in your terminal.")
    elif git_ok:
        add("repository", True, "当前位于 ECON Commons 仓库。", "You are in the ECON Commons checkout.")
    else:
        add("repository", False, "已识别 ECON Commons 仓库。当前无法用 Git 更新。",
            "ECON Commons repository found. Git updates are unavailable here.", required=False)

    tools = [name for name in ("claude", "codex") if shutil.which(name)]
    # A hook is only ever started by the AI tool itself, even when that tool is not on PATH
    # (for example Claude Code inside the desktop app).
    if running_in and running_in not in tools:
        tools.append(running_in)
    if tools:
        names = ", ".join(tools)
        add("ai_tools", True, f"可用的 AI 工具有 {names}。", f"Available AI tools include {names}.")
    else:
        add("ai_tools", False, "按本仓库的安装指南安装 Claude Code 或 Codex，然后重新打开终端。",
            "Install Claude Code or Codex using the repository's install guide, then reopen the terminal.")

    try:
        synced = not pending_updates(root)
    except (OSError, ValueError, TypeError, KeyError):
        synced = False
    if synced:
        add("sync", True, "AI 接入配置已同步。", "AI integration files are up to date.")
    else:
        add("sync", False, "在仓库根目录同步配置。macOS 运行 `python3 -m tutormax sync`。Windows 运行 `py -3 -m tutormax sync`。",
            "Sync the files from the repository root. On macOS run `python3 -m tutormax sync`. On Windows run `py -3 -m tutormax sync`.")

    local = root / "local"
    target = local if local.is_dir() else root
    if not local.is_symlink() and os.access(target, os.W_OK | os.X_OK):
        add("local", True, "可以在 local/ 里保存课程。", "Courses can be saved in local/.")
    else:
        add("local", False, "local/ 不可写：把仓库放在自己的用户文件夹里（例如「文稿」），不要放在只读位置。",
            "local/ is not writable. Keep the repository in your own user folder (for example Documents), not a read-only place.")

    optional_tools = {
        "manim": bool(manim_launcher()),
        "sympy": available_module("sympy"),
        "wolframscript": bool(shutil.which("wolframscript")),
    }
    for name, present in optional_tools.items():
        if present:
            add(name, True, f"{name} 可用（可选）。", f"{name} is available (optional).", required=False)
        else:
            add(name, False, f"未找到 {name}（可选），可以继续使用 Max。",
                f"{name} is missing (optional). You can use Max now.", required=False)

    details = None
    if workspace is not None:
        details, scope_issue = inspect_workspace(workspace)
        if details["course_valid"]:
            add("course", True, "课程主页可用。", "The course home is ready.")
        else:
            add("course", False, f"请检查课程主页。{scope_issue}", f"Check the course home. {scope_issue}")
        if details["pack_id"]:
            prefix = f"packs/{details['pack_id']}/"
            if scope_issue is None:
                add("scope", True, f"{prefix}scope.json 合法。", f"{prefix}scope.json is valid.")
            else:
                add("scope", False, f"请检查 {prefix}scope.json。{scope_issue}", f"Check {prefix}scope.json. {scope_issue}")
            add("confirmed", details["confirmed"], "学习范围已确认。" if details["confirmed"] else "请核对范围并运行 confirm-scope。",
                "Learner scope is confirmed." if details["confirmed"] else "Confirm the scope with confirm-scope.")
            missing = details["missing_reports"]
            if missing:
                paths = ", ".join(missing)
                add("reviews", False, f"请取得两份独立审查并补齐 {paths}。", f"Request independent reviews and save {paths}.")
            else:
                add("reviews", True, "两份报告文件齐全，按 max-review 核对内容。",
                    "Both report files are present. Use max-review to verify their contents.")

    return {"schema": 1, "ok": all(row["status"] != "fail" for row in checks),
            "checks": checks, "ai_tools": tools, "workspace": details}


def doctor_command(root, workspace, as_json, lang):
    report = diagnose(root, Path.cwd(), workspace, lang)
    if as_json:
        print(json_bytes(report).decode("utf-8"), end="")
    else:
        marks = {"pass": "✓", "fail": "✗", "skip": "–"}
        if sys.stdout.isatty():
            marks["skip"] = "\x1b[33m–\x1b[0m"
        for check in report["checks"]:
            print(marks[check["status"]], check["message"])
        zh = lang != "en"
        if report["ok"]:
            print("环境好了。下一步对 AI 说「开始 Max」，或者「继续」。" if zh else
                  'Setup is ready. Next, tell the AI "Start Max" or "Continue".')
        else:
            print("先按上面标 ✗ 的说明修好，再运行一次 doctor。" if zh else "Fix the items marked ✗, then run doctor again.")
    return int(not report["ok"])

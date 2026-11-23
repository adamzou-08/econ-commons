"""Diagnose a local Max checkout and, optionally, one course workspace."""
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

from .portable import json_bytes
from .review import ROLES, review_path
from .sync import pending_updates
from .workspace import read_scope, scope_inputs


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
    confirmed = None
    issue = None
    try:
        raw_scope, scope = read_scope(workspace)
        flag = scope.get("confirmed")
        if isinstance(flag, bool):
            confirmed = flag
        scope_inputs(workspace, raw_scope, scope)
    except (ValueError, OSError) as error:
        issue = str(error)
    return {
        "path": str(workspace), "scope_valid": issue is None, "confirmed": confirmed,
        "missing_reports": missing_reviews(workspace),
    }, issue


def available_module(name):
    try:
        return find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def diagnose(root, cwd, workspace=None, lang="zh", running_in=None):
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

    git = shutil.which("git")
    git_ok = git is not None and bool(git_output(git, cwd, "--version"))
    if git_ok:
        add("git", True, "Git 可用。", "Git is ready.")
    else:
        add("git", False, "安装 Git。macOS 运行 `xcode-select --install`。Windows 运行 `winget install --id Git.Git -e`。",
            "Install Git. On macOS run `xcode-select --install`. On Windows run `winget install --id Git.Git -e`.")
    toplevel = git_output(git, cwd, "rev-parse", "--show-toplevel") if git_ok else None
    repo_ok = toplevel is not None and Path(toplevel).resolve() == root.resolve()
    if repo_ok:
        add("repository", True, "当前位于 ECON Commons 仓库。", "You are in the ECON Commons checkout.")
    else:
        add("repository", False, "在终端打开 clone 得到的 econ-commons 文件夹。",
            "Open the cloned econ-commons folder in your terminal.")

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

    optional_tools = {
        "manim": bool(shutil.which("manim")) or available_module("manim"),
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
        if scope_issue is None:
            add("scope", True, "scope.json 合法。", "scope.json is valid.")
        else:
            add("scope", False, f"参照示例修正 scope.json。（{scope_issue}）",
                f"Use the example to fix scope.json. ({scope_issue})")
        if details["confirmed"] is True:
            add("confirmed", True, "学习者已确认范围（confirmed 为 true）。", "Learner scope is confirmed (confirmed is true).")
        else:
            add("confirmed", False, "和学习者确认范围，再把 scope.json 的 confirmed 设为 true。",
                "Confirm the scope with the learner, then set confirmed to true in scope.json.")
        missing = details["missing_reports"]
        if missing:
            paths = ", ".join(missing)
            add("reviews", False, f"缺少 {paths}。按 max-review 取得独立审查报告并保存到这些位置。",
                f"Missing {paths}. Use max-review to get independent reviews and save them at those paths.")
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
        for check in report["checks"]:
            print(marks[check["status"]], check["message"])
    return int(not report["ok"])

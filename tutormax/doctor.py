"""Diagnose a local Max checkout and, optionally, one course workspace."""
import os
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

from .i18n import pair, tr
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
        add("python", True, *pair('doctor.python_is_ready', version=version))
    else:
        add("python", False, *pair('doctor.install_python_3_9_or_later'))

    git = shutil.which("git") if (root / ".git").exists() else None
    git_ok = git is not None and bool(git_output(git, cwd, "--version"))
    if git_ok:
        add("git", True, *pair('doctor.git_is_ready'))
    else:
        add("git", False, *pair('doctor.to_update_with_git_get_the'), required=False)
    repo_ok = cwd.resolve().is_relative_to(root.resolve()) and has_repository_marker(root)
    if not repo_ok:
        add("repository", False, *pair('doctor.open_the_project_repository_folder'))
    elif git_ok:
        add("repository", True, *pair('doctor.you_are_in_the_project'))
    else:
        add("repository", False, *pair('doctor.project_repository_found_git_updates'), required=False)

    tools = [name for name in ("claude", "codex") if shutil.which(name)]
    # A hook is only ever started by the AI tool itself, even when that tool is not on PATH
    # (for example Claude Code inside the desktop app).
    if running_in and running_in not in tools:
        tools.append(running_in)
    if tools:
        names = ", ".join(tools)
        add("ai_tools", True, *pair('doctor.available_ai_tools_include', names=names))
    else:
        add("ai_tools", False, *pair('doctor.install_claude_code_or_codex_using'))

    try:
        synced = not pending_updates(root)
    except (OSError, ValueError, TypeError, KeyError):
        synced = False
    if synced:
        add("sync", True, *pair('doctor.ai_integration_files_are_up_to'))
    else:
        add("sync", False, *pair('doctor.sync_the_files_from_the_repository'))

    local = root / "local"
    target = local if local.is_dir() else root
    if not local.is_symlink() and os.access(target, os.W_OK | os.X_OK):
        add("local", True, *pair('doctor.courses_can_be_saved_in_local'))
    else:
        add("local", False, *pair('doctor.local_is_not_writable_keep_the'))

    optional_tools = {
        "manim": bool(manim_launcher()),
        "sympy": available_module("sympy"),
        "wolframscript": bool(shutil.which("wolframscript")),
    }
    for name, present in optional_tools.items():
        if present:
            add(name, True, *pair('doctor.is_available_optional', name=name), required=False)
        else:
            add(name, False, *pair('doctor.is_missing_optional_you_can_use', name=name), required=False)

    details = None
    if workspace is not None:
        details, scope_issue = inspect_workspace(workspace)
        if details["course_valid"]:
            add("course", True, *pair('doctor.the_course_home_is_ready'))
        else:
            add("course", False, *pair('doctor.check_the_course_home', scope_issue=scope_issue))
        if details["pack_id"]:
            prefix = f"packs/{details['pack_id']}/"
            if scope_issue is None:
                add("scope", True, *pair('doctor.scope_json_is_valid', prefix=prefix))
            else:
                add("scope", False, *pair('doctor.check_scope_json', prefix=prefix, scope_issue=scope_issue))
            add("confirmed", details["confirmed"], "学习范围已确认。" if details["confirmed"] else "请核对范围并运行 confirm-scope。",
                "Learner scope is confirmed." if details["confirmed"] else "Confirm the scope with confirm-scope.")
            missing = details["missing_reports"]
            if missing:
                paths = ", ".join(missing)
                add("reviews", False, *pair('doctor.request_independent_reviews_and_save', paths=paths))
            else:
                add("reviews", True, *pair('doctor.both_report_files_are_present_use'))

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
            print(tr(lang, 'doctor.setup_is_ready_next_tell_the'))
        else:
            print(tr(lang, 'doctor.fix_the_items_marked_then_run'))
    return int(not report["ok"])

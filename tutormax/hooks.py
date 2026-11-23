"""Read local AI hook payloads and apply Max's startup and privacy checks."""
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

from .doctor import diagnose, missing_reviews
from .sync import ROOT
from .workspace import demand


SHELL_SEPARATORS = ";&|()\n"
GIT_VALUE_OPTIONS = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix"}
CHECK_UNAVAILABLE = ("Max 无法运行隐私检查。请从仓库根目录运行 doctor，修好后再试。\n"
                     "Max could not run the privacy check. Run doctor from the repository root, then try again.")


def git_publication(words):
    tokens = iter(words)
    for token in tokens:
        if token in ("env", "command", "exec", "time", "if", "then", "elif", "do", "!"):
            continue
        if re.match(r"[A-Za-z_][A-Za-z_0-9]*=", token):
            continue
        executable = re.split(r"[/\\]", token.strip("\"'"))[-1].lower()
        if executable not in ("git", "git.exe"):
            return False
        break
    for token in tokens:
        if token in GIT_VALUE_OPTIONS:
            next(tokens, None)
        elif not token.startswith("-"):
            return token.strip("\"'") in ("commit", "push")
    return False


def needs_privacy_check(command):
    command = command.replace("\\\r\n", "").replace("\\\n", "")
    lexer = shlex.shlex(command, posix=False, punctuation_chars=SHELL_SEPARATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    words = []
    comment = False
    for token in lexer:
        if token.startswith("#"):
            comment = True
        if not token.strip(SHELL_SEPARATORS):
            if not comment or "\n" in token:
                if git_publication(words):
                    return True
                words.clear()
                comment = False
        elif not comment:
            words.append(token)
    return git_publication(words)


def startup_summary(cwd, client=None):
    ready = diagnose(ROOT, cwd, running_in=client)["ok"]
    if ready:
        lines = ["Max 已就绪。 / Max is ready."]
    else:
        lines = ["Max 需要检查环境，请运行 doctor。 / Run doctor to check Max's setup."]
    local = ROOT / "local"
    if local.is_dir() and not local.is_symlink():
        for workspace in sorted(local.iterdir()):
            if workspace.is_symlink() or not (workspace / "scope.json").is_file():
                continue
            name = workspace.relative_to(ROOT).as_posix()
            missing = missing_reviews(workspace)
            if missing:
                lines.append(f"{name} 缺少 / missing {', '.join(missing)}")
            else:
                lines.append(f"{name} 两份报告齐全。 / Both report files are present.")
    if len(lines) == 1:
        lines.append("local/ 下暂无课程工作区。 / No course workspaces in local/.")
    return "\n".join(lines)


def block(message):
    print(message, file=sys.stderr)
    return 2


def print_startup(summary, client):
    if client == "codex":
        context = {"hookEventName": "SessionStart", "additionalContext": summary}
        print(json.dumps({"hookSpecificOutput": context}))
    else:
        print(summary)


def guard(command):
    if not needs_privacy_check(command):
        return 0
    result = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / "privacy_check.py"),
                             "--root", str(ROOT)], cwd=ROOT, timeout=30, capture_output=True,
                            encoding="utf-8", errors="replace")
    if result.returncode == 0:
        return 0
    if result.returncode == 1 and result.stdout.strip() and not result.stderr.strip():
        return block("Max 拦下了提交或推送。请移出下列文件，或删去它们被标记的内容，再重新检查。\n"
                     "Max blocked the commit or push. Move the listed files out of the repository and staging area, "
                     "or remove the flagged content, then check again.\n" + result.stdout.rstrip())
    return block(CHECK_UNAVAILABLE)


def hook_command(event, client):
    try:
        payload = json.load(sys.stdin.buffer)
        demand(isinstance(payload, dict), "Expected a hook JSON object")
        if event == "session-start":
            print_startup(startup_summary(Path(payload.get("cwd", ".")), client), client)
            return 0
        tool_input = payload.get("tool_input")
        demand(isinstance(tool_input, dict) and isinstance(tool_input.get("command"), str),
               "Missing shell command in hook input")
        return guard(tool_input["command"])
    except Exception:
        if event == "session-start":
            try:
                print_startup("Max 启动检查未完成，请运行 doctor。 / Run doctor to check Max's setup.", client)
            except (OSError, ValueError):
                pass
            return 0
        return block(CHECK_UNAVAILABLE)

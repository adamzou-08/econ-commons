"""Optional thanks at the end of setup: star the project on GitHub, only after the learner says yes."""
import re
import shutil
import subprocess

from .i18n import pair

URL = re.compile(r'^\s*Repository\s*=\s*"(https://github\.com/([\w.-]+/[\w.-]+?))(?:\.git)?/?"\s*$', re.MULTILINE)


def repository(root):
    """The repository URL and owner/name, read from pyproject.toml [project.urls]."""
    try:
        match = URL.search((root / "pyproject.toml").read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        return None
    return (match.group(1), match.group(2)) if match else None


def gh(*args):
    """Exit code of a GitHub CLI call, or None when gh is missing or does not answer."""
    program = shutil.which("gh")
    if not program:
        return None
    try:
        return subprocess.run([program, *args], capture_output=True, timeout=20, check=False).returncode
    except (OSError, subprocess.TimeoutExpired):
        return None


def say(key, **params):
    print(" / ".join(pair(key, **params)))


def star_command(root, yes):
    found = repository(root)
    if not found:
        say("star.unknown")
        return 1
    url, slug = found
    signed_in = gh("auth", "status") == 0  # only looks; never signs in
    if signed_in and gh("api", f"user/starred/{slug}", "--silent") == 0:
        say("star.already")
        return 0
    if not yes:
        say("star.ready" if signed_in else "star.manual", url=url)
        return 0
    if signed_in and gh("api", "-X", "PUT", f"user/starred/{slug}", "--silent") == 0:
        say("star.done")
        return 0
    say("star.manual", url=url)
    return 0

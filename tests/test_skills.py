"""Skills, review roles and entry docs only name commands and flags the CLI really has."""
import re
import subprocess
import sys
import unittest
import warnings
from functools import lru_cache

from tests._support import ROOT

DOCS = sorted([*ROOT.glob("tutormax/skills/*/SKILL.md"), *ROOT.glob("tutormax/agents/*.md"),
               ROOT / "CLAUDE.md", ROOT / "AGENTS.md"])
MENTION = re.compile(r"tutormax ([a-z][a-z-]*)([^`\n]*)")
FLAG = re.compile(r"(?<![\w-])--[a-z][a-z0-9-]*")
# Older words a reader might still use; they only raise a warning (docs/dev/CONVENTIONS.md has the glossary).
DEPRECATED = {"工作区": "课程主页 / 课程包", "本周": "这一包 / 这一周", "这一段": "这一包"}


@lru_cache(maxsize=None)
def help_text(*args):
    result = subprocess.run([sys.executable, "-X", "utf8", "-m", "tutormax", *args, "--help"],
                            capture_output=True, encoding="utf-8", cwd=ROOT)
    return result.stdout if result.returncode == 0 else None


def subcommands(text):
    found = re.search(r"^\s+\{([a-z,-]+)\}\s*$", text or "", re.MULTILINE)  # the positional sub-command line
    return set(found.group(1).split(",")) if found else set()


def mentions():
    for path in DOCS:
        # Line by line: pairing backticks across a file goes wrong once it has code blocks.
        for match in MENTION.finditer(path.read_text(encoding="utf-8")):
            yield path.relative_to(ROOT).as_posix(), match.group(1), match.group(2)


class SkillCommandTest(unittest.TestCase):
    def test_every_command_and_flag_exists(self):
        top = subcommands(help_text())
        self.assertIn("next", top)
        problems, seen = [], 0
        for doc, command, rest in mentions():
            seen += 1
            if command not in top:
                problems.append(f"{doc}: unknown command `tutormax {command}`")
                continue
            words = [word for word in rest.split() if not word.startswith("-")]
            nested = subcommands(help_text(command)) & set(words)
            text = help_text(command, "COURSE", *sorted(nested)[:1]) if nested else help_text(command)
            allowed = set(FLAG.findall(text or "")) | {"--help"}
            for flag in FLAG.findall(rest):
                if flag not in allowed:
                    problems.append(f"{doc}: `tutormax {command}` has no {flag}")
        self.assertGreater(seen, 20)
        self.assertEqual(problems, [])

    def test_the_ai_never_authors_the_panel_or_cards(self):
        start = (ROOT / "tutormax/skills/max-start/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("next --card", start)
        self.assertIn("原样", start)
        self.assertIn("面板只能由这个命令生成", start)
        authoring = re.compile(r"(自己|手动)(写|画|生成)[^。\n]{0,8}(面板|卡片|HTML)|edit setup-panel|写一个面板")
        for path in DOCS:
            text = path.read_text(encoding="utf-8")
            for match in authoring.finditer(text):
                context = text[max(0, match.start() - 12):match.start()]
                self.assertRegex(context, r"不要|不能|不许|never|不", f"{path.name}: {match.group(0)}")

    def test_old_words_only_warn(self):
        for path in DOCS:
            text = path.read_text(encoding="utf-8")
            for old, new in DEPRECATED.items():
                if old in text:
                    warnings.warn(f"{path.relative_to(ROOT)} uses 「{old}」; the glossary says {new}", stacklevel=1)

    def test_a_broken_command_name_would_be_caught(self):
        top = subcommands(help_text())
        self.assertNotIn("nexts", top)
        self.assertNotIn("--cards", set(FLAG.findall(help_text("next"))))

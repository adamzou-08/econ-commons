"""Max's code and skills must work for any course, not only the ECON packs in pro/."""
import re
import unittest

from tests._support import ROOT


# Course-specific words that must not appear in generic Max code or skill text.
PATTERN = re.compile(r"\becon|\bucl\b|moodle|本周|this\s+week\b", re.IGNORECASE)

# Exact phrases that may stay, with the file they belong to (None = any scanned file).
ALLOWED = (
    (None, "ECON Commons"),  # the project's name, not a course
    ("tutormax/cli.py", "EconCommonsBackups"),  # default backup folder, named after the project
    ("tutormax/skills/max-start/SKILL.md", "ECON 课程包用的是 Moodle"),  # the one example for the ECON packs
)


def scanned_files():
    files = [*ROOT.glob("tutormax/**/*.py"), *ROOT.glob("tutormax/skills/**/SKILL.md"), *ROOT.glob("tutormax/agents/*.md")]
    return sorted(path for path in files if "__pycache__" not in path.parts)


def findings(relative, text):
    for file, phrase in ALLOWED:
        if file in (None, relative):
            text = text.replace(phrase, "")
    return [f"{relative}:{number}: {line.strip()}"
            for number, line in enumerate(text.splitlines(), 1) if PATTERN.search(line)]


class CourseNeutralTest(unittest.TestCase):
    def test_pattern_catches_course_words_but_not_ordinary_ones(self):
        for text in ("ECON0010", "econ0005-w7", "UCL", "from Moodle", "本周课件", "This  Week", "this week’s slides"):
            self.assertRegex(text, PATTERN)
        for text in ("seconds", "reconfigure", "include", "this weekend"):
            self.assertNotRegex(text, PATTERN)

    def test_max_code_and_skills_name_no_course(self):
        files = scanned_files()
        self.assertTrue(any(path.name == "SKILL.md" for path in files))
        self.assertTrue(any(path.name == "guide.py" for path in files))
        hits = []
        for path in files:
            relative = path.relative_to(ROOT).as_posix()
            hits += findings(relative, path.read_text(encoding="utf-8"))
        self.assertEqual(hits, [], "Course-specific wording; read the course from the workspace or pro/catalogue.json")

    def test_every_allowed_phrase_is_still_used(self):
        for file, phrase in ALLOWED:
            paths = scanned_files() if file is None else [ROOT / file]
            self.assertTrue(any(phrase in path.read_text(encoding="utf-8") for path in paths), phrase)

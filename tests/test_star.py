"""The optional Star step only looks unless the learner said yes, and never signs in."""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from tests._support import ROOT
from tutormax import star


def run(yes, answers):
    calls = []

    def fake_gh(*args):
        calls.append(args)
        return answers.get(args[:2] if args[0] == "auth" else ("PUT",) if "-X" in args else ("check",))

    out = io.StringIO()
    with patch.object(star, "gh", fake_gh), redirect_stdout(out):
        code = star.star_command(ROOT, yes)
    return code, out.getvalue(), calls


class StarTest(unittest.TestCase):
    def test_repository_comes_from_pyproject(self):
        url, slug = star.repository(ROOT)
        self.assertTrue(url.startswith("https://github.com/"))
        self.assertEqual(url, "https://github.com/" + slug)
        with tempfile.TemporaryDirectory() as empty:
            self.assertIsNone(star.repository(Path(empty)))

    def test_without_yes_it_only_looks(self):
        code, out, calls = run(False, {("auth", "status"): 0, ("check",): 1})
        self.assertEqual(code, 0)
        self.assertFalse(any("-X" in c for c in calls))
        self.assertIn("GitHub", out)

    def test_yes_stars_when_signed_in(self):
        code, out, calls = run(True, {("auth", "status"): 0, ("check",): 1, ("PUT",): 0})
        self.assertEqual(code, 0)
        self.assertTrue(any("-X" in c for c in calls))
        self.assertIn("Starred", out)

    def test_already_starred_is_left_alone(self):
        code, out, calls = run(True, {("auth", "status"): 0, ("check",): 0})
        self.assertIn("Already starred", out)
        self.assertFalse(any("-X" in c for c in calls))

    def test_without_gh_it_gives_the_link_and_never_signs_in(self):
        url, _ = star.repository(ROOT)
        code, out, calls = run(True, {})
        self.assertIn(url, out)
        self.assertNotIn(("auth", "login"), [c[:2] for c in calls])
        self.assertFalse(any("-X" in c for c in calls))


if __name__ == "__main__":
    unittest.main()

"""Skip rules, resuming, and whether an exported pack can be taught in a chat and read back."""
import json
import os
import re
from pathlib import Path
from zipfile import ZipFile

from tests._support import ROOT, report_fixtures
from tests.test_card_settings import Repo

TRANSCRIPT = ROOT / "tests/fixtures/dialogues/chat_transcript.md"


class SkipRuleTest(Repo):
    def test_optional_steps_skip_and_stay_recorded_required_steps_do_not(self):
        name = "local/alg"
        self.run_ok("init", name, "--course", "Algebra", "--author-session", "author")
        for step in ("materials", "cadence", "course", "environment"):
            self.assertNotEqual(self.run_cli_code("setup", name, "--skip", step), 0, step)
        self.assertNotEqual(self.run_cli_code("new-pack", name, "--language", "en"), 0)
        self.assertNotEqual(self.run_cli_code("setup", name, "--done", "style"), 0)
        (self.temp / name / "inputs/syllabus/spec.md").write_bytes(b"1. Factor\n")
        self.run_ok("materials", name, "--scan")
        self.assertNotEqual(self.run_cli_code("new-pack", name, "--language", "en"), 0)  # cadence still missing
        self.run_ok("setup", name, "--cadence", "topic")
        for step in ("style", "tools", "supplements", "learner"):
            self.run_ok("setup", name, "--skip", step)
        state = json.loads(self.run_ok("next", "--json", name))
        self.assertEqual(state["current"]["id"], "pack_new")
        self.assertEqual({row["id"]: row["status"] for row in state["steps"] if row["n"] >= 5 and row["id"] in state["setup"]},
                         {"style": "skipped", "tools": "skipped", "supplements": "skipped", "learner": "skipped"})
        self.run_ok("tools", "--workspace", name, "--choose", "sympy")  # a skipped step can be done later
        self.run_ok("setup", name, "--done", "learner")
        course = json.loads((self.temp / name / "course.json").read_bytes())
        self.assertEqual((course["setup"]["tools"], course["setup"]["learner"]), ("done", "done"))

    def test_quitting_and_coming_back_gives_the_same_step(self):
        name = self.course()
        first = (self.run_ok("next", "--json", name), self.run_ok("next", "--card", name))
        again = (self.run_ok("next", "--json", name), self.run_ok("next", "--card", name))  # a new process each time
        self.assertEqual(first, again)
        self.assertEqual(json.loads(first[0])["current"]["id"], "tools")

    def run_cli_code(self, *args):
        from tests._support import cli
        return cli(*args, cwd=self.temp).returncode


class ChatPackTest(Repo):
    def exported(self):
        name = self.course()
        for step in ("tools", "supplements"):
            self.run_ok("setup", name, "--skip", step)
        self.run_ok("setup", name, "--done", "learner")
        self.run_ok("new-pack", name, "--language", "en")
        pack = self.temp / name / "packs/01"
        source = json.loads((self.temp / name / "course.json").read_bytes())["sources"][0]["id"]
        scope = json.loads((pack / "scope.json").read_bytes())
        scope.update(sources=[source], targets=[dict(id="T1", label="Factor", refs=[dict(source=source, at="1")])])
        (pack / "scope.json").write_text(json.dumps(scope), encoding="utf-8")
        self.run_ok("confirm-scope", name)
        for doc, body in (("TEACHER.md", "## U1 Factoring\n"), ("PRACTICE.md", "## Q1\n"), ("ANSWERS.md", "## Q1\n")):
            (pack / doc).write_text(body, encoding="utf-8")
        cwd = Path.cwd()
        os.chdir(self.temp)
        try:
            report_fixtures(Path(name))
        finally:
            os.chdir(cwd)
        return name, self.temp / self.run_ok("pack", name).strip()

    def test_zip_has_what_a_chat_needs_and_nothing_private(self):
        _, archive = self.exported()
        with ZipFile(archive) as zipped:
            names = set(zipped.namelist())
            self.assertTrue({"START.md", "REPORT_FORMAT.md", "TEACHER.md", "PRACTICE.md", "ANSWERS.md", "manifest.json"} <= names)
            self.assertFalse(any(n.startswith(("inputs/", "learner/")) for n in names))
            start = zipped.read("START.md").decode("utf-8")
            for rule in ("one complete idea per message", "small numbers", "[aid U<unit>·<ID>]", "Hint 1", "max-report", "bring this whole chat back"):
                self.assertIn(rule, start)
            report = zipped.read("REPORT_FORMAT.md").decode("utf-8")
            example = json.loads(re.search(r"```max-report\n(.*?)\n```", report, re.S).group(1))
            self.assertEqual(example["format"], "max-report/1")
            self.assertTrue({"item", "unit", "result", "hints", "note"} <= set(example["attempts"][0]))
            manifest = json.loads(zipped.read("manifest.json"))
            self.assertEqual(set(manifest["sha256"]), names - {"manifest.json"})

    def test_a_chat_transcript_comes_back_as_weak_points(self):
        name, _ = self.exported()
        text = TRANSCRIPT.read_text(encoding="utf-8")
        report = json.loads(re.search(r"```max-report\n(.*?)\n```", text, re.S).group(1))
        self.assertEqual((report["format"], report["pack"]), ("max-report/1", "01"))
        # What the main agent would label from this transcript ("I get it" is not an attempt).
        labels = dict(format="max-labels/1", pack="01", session_date="2026-11-25", source="claude",
                      attempts=[dict(turn=8, unit="U1", item="Q1", result="wrong", first_try=True, hints=0,
                                     error_type="sign", after="example", evidence="(x - 4)(x + 2)"),
                                dict(turn=10, unit="U1", item="Q1", result="correct", first_try=False, hints=1,
                                     error_type=None, after="none", evidence="(x - 4)(x + 3)")],
                      self_reports=[dict(turn=5, unit="U1", text="I get it now.")])
        path = self.temp / "labels.json"
        path.write_text(json.dumps(labels), encoding="utf-8")
        self.run_ok("ingest", name, "labels.json")
        traced = json.loads(self.run_ok("trace", name, "--as-of", "2026-11-25", "--json"))
        self.assertEqual(traced["weak"], ["01/U1"])
        self.assertEqual(traced["profile"]["self_reports"], 1)
        self.assertIn("01/U1", (self.temp / name / "learner/log.md").read_text(encoding="utf-8"))

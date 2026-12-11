"""Local evidence is distinct from a filename, a scope decision and a current review."""
import json
import os
import shlex
from unittest.mock import patch

from tests._support import ROOT, TemporaryTestCase, cli, example, report_fixtures, save
from tutormax.guide import brief_step, next_step
from tutormax.materials import add, guess_kind, purpose
from tutormax.pack import pack
from tutormax.usage import render_usage, usage
from tutormax.workspace import confirm_scope


def source(report, key):
    return next(row for row in report["sources"] if row["id"] == key)


class UsageTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.home = example(self.temp)
        self.folder = self.home / "packs/01"
        self.path = self.folder / "scope.json"
        self.scope = json.loads(self.path.read_bytes())
        self.sheet = self.temp / "Week 3 Problem Set.pdf"
        self.sheet.write_bytes(b"%PDF test practice content")
        self.sid = add(self.home, [self.sheet])[0]["id"]

    def cite(self):
        self.scope["sources"].append(self.sid)
        self.scope["targets"][0]["refs"].append(dict(source=self.sid, at="p. 2 Q4"))
        self.scope["deferred"] = [dict(id="D3", label="Next case", reason="After the basics",
                                       refs=[dict(source="outline", at="§3")])]
        save(self.path, self.scope)
        confirm_scope(self.home)

    @patch.dict(os.environ, {"CODEX_THREAD_ID": "test-writer"})
    def test_auto_and_brief_alert_the_writer_without_registering_a_new_kind(self):
        for name in ("Week 5 - Tutorial_Sheet 2.pdf", "PS3.pdf", "Module 2 - Worksheet 3.pdf", "习题一.pdf"):
            self.assertEqual(guess_kind(self.temp / name), "reference")
            self.assertEqual(purpose({"kind": "reference", "file": name}), "practice")
        self.assertEqual(guess_kind(self.temp / "Tips2 Week 1.nb"), "slides")
        step = brief_step(next_step(ROOT, ROOT, self.home), "en")
        self.assertEqual(step["materials"]["ids"]["practice"], [self.sid])
        self.assertIn("exercise", step["materials"]["action"])
        command = shlex.split(step["materials"]["command"])
        self.assertEqual(json.loads(cli(*command[3:]).stdout), usage(self.home))
        self.assertEqual(source(usage(self.home), self.sid)["status"], "not_selected")

    def test_locations_excerpts_deferral_and_reviewed_practice(self):
        self.cite()
        path = self.folder / "SOURCES.md"
        path.write_text(f"## T1 · {self.sid} p. 2 Q4\nPRIVATE BODY\n## T2 · outline §2\n\n"
                        "## T1 · slides Slide 9\nUnlinked.\n", encoding="utf-8")
        report = usage(self.home)
        self.assertFalse(report["reviewed"])
        link = source(report, self.sid)["links"][0]
        self.assertTrue(link["excerpt"])
        self.assertEqual(link["status"], "declared")
        self.assertNotIn("questions", link)
        self.assertFalse(source(report, "outline")["links"][1]["excerpt"])
        self.assertEqual(source(report, "slides")["links"][-1]["status"], "unassigned")
        report_fixtures(self.home)
        coverage = self.folder / "reviews/coverage-check.json"
        data = json.loads(coverage.read_bytes())
        data["inventory"].append(dict(covered_by="D3", source="outline", at="§3", requirement="Another case"))
        save(coverage, data)
        report = usage(self.home)
        self.assertTrue(report["reviewed"])
        deferred = source(report, "outline")["links"][-1]
        self.assertEqual((deferred["status"], deferred["reason"]), ("deferred", "After the basics"))
        self.assertEqual(deferred["requirements"], ["Another case"])
        self.assertNotIn("units", deferred)
        link = source(report, self.sid)["links"][0]
        self.assertEqual((link["at"], link["units"], link["questions"]), ("p. 2 Q4", ["U1"], ["Q1"]))
        for lang in ("zh", "en"):
            rendered = render_usage(report, lang)
            self.assertIn("After the basics", rendered)
            self.assertNotIn("PRIVATE BODY", rendered)
        path.write_bytes(path.read_bytes() + b"\nrevised")
        self.assertFalse(usage(self.home)["reviewed"])

    def test_selected_does_not_mean_used_and_unavailable_does_not_mean_deferred(self):
        self.scope["sources"].append(self.sid)
        save(self.path, self.scope)
        confirm_scope(self.home)
        self.assertEqual(source(usage(self.home), self.sid)["status"], "uncited")
        path = self.home / source(usage(self.home), self.sid)["file"]
        path.write_bytes(b"%PDF /Encrypt")
        self.assertEqual(source(usage(self.home), self.sid)["problem"], "encrypted")
        path.unlink()
        report = usage(self.home)
        self.assertEqual(report["scope"], "incomplete")
        self.assertEqual(source(report, self.sid)["problem"], "unavailable")

    def test_edit_or_failure_removes_all_review_links(self):
        self.cite()
        report_fixtures(self.home)
        self.assertTrue(usage(self.home)["reviewed"])
        review = self.folder / "reviews/step-check.json"
        save(review, dict(json.loads(review.read_bytes()), gaps=["explain step 2"]))
        self.assertFalse(usage(self.home)["reviewed"])
        report_fixtures(self.home)
        (self.home / source(usage(self.home), self.sid)["file"]).write_bytes(b"edited")
        report = usage(self.home)
        self.assertEqual((report["scope"], report["reviewed"]), ("stale", False))
        self.assertNotIn("questions", source(report, self.sid)["links"][0])

    def test_read_only_cli_and_pack_privacy(self):
        self.cite()
        report_fixtures(self.home)
        exported = pack(self.home).read_bytes()

        def files():
            return {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.home.rglob("*") if p.is_file()}

        before = files()
        result = cli("materials", self.home, "usage", "--json", "--pack", "01")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(self.home), result.stdout)
        self.assertTrue(json.loads(result.stdout)["reviewed"])
        self.assertIn("p. 2 Q4", cli("materials", self.home, "usage", "--lang", "en").stdout)
        self.assertEqual(cli("materials", self.home, "usage", "--scan").returncode, 1)
        self.assertEqual(files(), before)
        self.assertEqual(pack(self.home).read_bytes(), exported)
        self.assertNotIn(self.sheet.name.encode(), exported)
        self.assertNotIn(self.sheet.read_bytes(), exported)

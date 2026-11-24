import json
import os
import shutil
from datetime import date
from unittest.mock import patch

from tests._support import ROOT, TemporaryTestCase, cli, report_fixtures, save, start_pack
from tutormax.guide import next_step
from tutormax.ingest import ingest
from tutormax.trace import P_INIT, bkt_step, compute, trace

FIXTURES = ROOT / "tests/fixtures/dialogues"


class TraceTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        marker = patch.dict(os.environ, {"CODEX_THREAD_ID": "test-author"})
        marker.start()
        self.addCleanup(marker.stop)
        self.home = self.temp / "course"
        cli("init", self.home, "--course", "Algebra", "--author-session", "author")
        self.pack = start_pack(self.home, language="en", label="Quadratics")
        course = json.loads((self.home / "course.json").read_bytes())
        course["setup"]["learner"] = "done"
        save(self.home / "course.json", course)
        (self.home / "learner").mkdir()
        (self.pack / "TEACHER.md").write_text("## U1 Completing the square\n\n## U2 Discriminant\n", encoding="utf-8")
        (self.pack / "PRACTICE.md").write_text("## Q1\n\n## Q2\n", encoding="utf-8")
        (self.pack / "ANSWERS.md").write_text("## Q1\n\n## Q2\n", encoding="utf-8")

    def fixture(self, name):
        target = self.temp / name
        shutil.copyfile(FIXTURES / name, target)
        return target

    def kc(self, as_of, kc="01/U1"):
        return next(row for row in trace(self.home, date.fromisoformat(as_of))["knowledge"] if row["kc"] == kc)

    def test_bkt_step_matches_the_design_formula(self):
        self.assertAlmostEqual(bkt_step(P_INIT, 1.0), 0.6, places=6)
        self.assertAlmostEqual(bkt_step(P_INIT, 0.0), 0.175758, places=6)
        self.assertAlmostEqual(bkt_step(P_INIT, 0.5), 0.387879, places=6)

    def test_scenarios_order_independent_hinted_and_corrected_attempts(self):
        results = {}
        for name in ("said_understood_then_wrong.json", "hinted_correct.json", "slip_then_self_correct.json"):
            shutil.rmtree(self.home / "learner")
            (self.home / "learner").mkdir()
            ingest(self.home, self.fixture(name))
            results[name] = self.kc("2026-11-02")
        wrong, hinted, corrected = (results[n] for n in ("said_understood_then_wrong.json", "hinted_correct.json",
                                                         "slip_then_self_correct.json"))
        self.assertEqual(wrong["p"], 0.1758)  # «I understand» is recorded but not counted
        self.assertEqual(hinted["p"], 0.3879)
        self.assertEqual(corrected["p"], 0.3691)
        self.assertLess(wrong["p"], corrected["p"])
        self.assertLess(corrected["p"], 0.6)  # an independent first-try pass would reach 0.6
        for row in (wrong, hinted, corrected):
            self.assertTrue(row["weak"])

    def test_forgetting_after_a_week(self):
        ingest(self.home, self.fixture("independent_then_week.json"))
        same_day = self.kc("2026-11-01")
        self.assertEqual((same_day["p"], same_day["p_now"], same_day["half_life_days"]), (0.8903, 0.8903, 6))
        self.assertEqual(same_day["review_on"], "2026-11-04")
        self.assertFalse(same_day["weak"])
        later = self.kc("2026-11-08")
        self.assertEqual(later["p_now"], 0.3966)
        self.assertEqual(later["reasons"], ["low", "due"])
        self.assertEqual(trace(self.home, date(2026, 11, 8))["weak"], ["01/U1"])

    def test_bad_rows_are_skipped_with_reasons_and_duplicates_count_once(self):
        report = ingest(self.home, self.fixture("bad_rows.json"))
        self.assertEqual((report["accepted"], report["new"]), (1, 1))
        self.assertEqual([(row["index"], row["field"]) for row in report["skipped"]],
                         [(1, "unit"), (2, "evidence"), (3, "error_type"), (4, "item")])
        again = ingest(self.home, self.fixture("bad_rows.json"))
        self.assertEqual((again["new"], again["duplicates"]), (0, 1))
        log = (self.home / "learner/log.md").read_text(encoding="utf-8")
        self.assertEqual(log.count("## 2026-11-02"), 1)
        self.assertIn("procedure", log)
        self.assertEqual(len((self.home / "learner/events.jsonl").read_bytes().splitlines()), 1)
        self.assertTrue((self.pack / "feedback/bad_rows.json").is_file())

    def test_whole_file_rejections_leave_the_record_unchanged(self):
        bad = self.temp / "labels.json"
        cases = [b"{", json.dumps({"format": "other"}).encode(),
                 json.dumps({"format": "max-labels/1", "pack": "02", "session_date": "2026-11-02",
                             "source": "chatgpt", "attempts": []}).encode(),
                 json.dumps({"format": "max-labels/1", "pack": "01", "session_date": "2026-13-02",
                             "source": "chatgpt", "attempts": []}).encode(),
                 json.dumps({"format": "max-labels/1", "pack": "01", "session_date": "2026-11-02",
                             "source": "chatgpt", "attempts": [], "extra": 1}).encode()]
        for data in cases:
            bad.write_bytes(data)
            result = cli("ingest", self.home, bad)
            self.assertEqual(result.returncode, 1, data)
            self.assertIn("BLOCKED", result.stderr)
            self.assertFalse((self.home / "learner/events.jsonl").exists())
        shutil.rmtree(self.home / "learner")
        result = cli("ingest", self.home, self.fixture("hinted_correct.json"))
        self.assertIn("setup --done learner", result.stderr)

    def test_symlinked_labels_and_damaged_event_lines(self):
        link = self.temp / "link.json"
        try:
            link.symlink_to(FIXTURES / "hinted_correct.json")
        except OSError:
            self.skipTest("Creating symlinks is unavailable")
        self.assertEqual(cli("ingest", self.home, link).returncode, 1)
        ingest(self.home, self.fixture("hinted_correct.json"))
        with (self.home / "learner/events.jsonl").open("ab") as stream:
            stream.write(b"not json\n")
        result = cli("trace", self.home, "--as-of", "2026-11-02", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Skipped line 2", result.stderr)
        self.assertEqual(json.loads(result.stdout)["knowledge"][0]["p"], 0.3879)

    def test_trace_is_deterministic_and_profile_needs_five_attempts(self):
        ingest(self.home, self.fixture("slip_then_self_correct.json"))
        first = cli("trace", self.home, "--as-of", "2026-11-09", "--json").stdout
        self.assertEqual(first, cli("trace", self.home, "--as-of", "2026-11-09", "--json").stdout)
        report = json.loads(first)
        self.assertEqual(report["profile"], {"attempts": 2, "self_reports": 0})
        self.assertEqual(report["params"]["p_learn"], 0.15)
        events = []
        for i in range(6):
            events.append(dict(kind="attempt", pack="01", unit="U1", kc="01/U1", session_date="2026-11-03", turn=i,
                               result="correct" if i % 2 else "wrong", first_try=True, hints=1 if i == 5 else 0,
                               error_type=None if i % 2 else "sign", after="diagram", id=str(i)))
        stats = compute(events, date(2026, 11, 3))["profile"]
        self.assertEqual(stats["first_try_accuracy"], 0.3333)
        self.assertNotIn("hint_dependence", stats)  # only three correct answers
        self.assertEqual(stats["independent_correct_after"], {"diagram": 0.3333})
        self.assertNotIn("error_types", stats)

    def test_next_shows_review_first_and_feedback(self):
        ingest(self.home, self.fixture("said_understood_then_wrong.json"))
        state = next_step(ROOT, ROOT, self.home)
        self.assertEqual(state["current"]["id"], "pack_scope")
        self.assertEqual([row["kc"] for row in state["review_first"]], ["01/U1"])
        self.assertEqual(state["review_first"][0]["title"], "Completing the square")
        log = (self.home / "learner/log.md").read_text(encoding="utf-8")
        self.assertIn("1 self-reports (not counted)", log)
        self.assertIn("open with a review of 01/U1", log)
        no_record = self.temp / "plain"
        cli("init", no_record, "--course", "Plain", "--author-session", "author")
        start_pack(no_record)
        self.assertEqual(next_step(ROOT, ROOT, no_record)["review_first"], [])

    def test_feedback_state_in_pack_teach(self):
        scope = json.loads((self.pack / "scope.json").read_bytes())
        source = json.loads((self.home / "course.json").read_bytes())["sources"][0]["id"]
        scope.update(sources=[source], targets=[dict(id="T1", label="Square", refs=[dict(source=source, at="1")])])
        save(self.pack / "scope.json", scope)
        cli("confirm-scope", self.home)
        report_fixtures(self.home)
        self.assertEqual(cli("pack", self.home).returncode, 0)
        state = next_step(ROOT, ROOT, self.home)
        self.assertEqual(state["current"]["id"], "pack_teach")
        self.assertEqual(state["feedback"], {"imported": False, "last_session": None})
        ingest(self.home, self.fixture("hinted_correct.json"))
        self.assertEqual(next_step(ROOT, ROOT, self.home)["feedback"], {"imported": True, "last_session": "2026-11-02"})

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from tests._support import TemporaryTestCase, cli, start_pack
from tutormax.learner import progress, record_event
from tutormax.portable import json_bytes
from tutormax.course import init


class LearnerTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.ws = self.temp / "course"
        init(self.ws, "Test course", "test-author")
        self.pack = start_pack(self.ws, "zh", "course")
        (self.pack / "TEACHER.md").write_bytes(b"## U2 First unit\n## U1 Second unit\n")
        (self.pack / "PRACTICE.md").write_bytes(b"## Q3 Holdout\n## Q7 Follow-up\n")
        self.log = self.pack / "learner/events.jsonl"

    def record(self, kind, note, unit="U2", item="Q3", **kwargs):
        return record_event(self.pack, unit, item, kind, note, **kwargs)[0]

    def report(self):
        return progress(self.pack)

    def test_schema_1_snapshot_and_text_languages(self):
        args = ("record", self.ws, "--unit", "U2", "--item", "Q3", "--kind", "attempt",
                "--result", "partial", "--first-try", "--note", "Identified the denominator.")
        receipt = cli(*args)
        self.assertEqual(receipt.returncode, 0, receipt.stderr)
        event_id = "467509d8a3ad461242cc99127f62405f078feb326175b2dda5466bf0c1aa2915"
        expected = {
            "schema": 1, "label": "course", "counts": {"mastered": 0, "consolidate": 1, "reteach": 0, "untouched": 1},
            "units": [
                {"unit": "U2", "status": "consolidate", "next_variant": "U2-v1", "evidence": [
                    {"id": event_id, "kind": "attempt", "item": "Q3", "first_try": True, "hints": 0,
                     "result": "partial", "note": "Identified the denominator."}]},
                {"unit": "U1", "status": "untouched", "next_variant": None, "evidence": []},
            ],
            "next": {"unit": "U2", "action": "consolidate", "variant": "U2-v1", "reason": {
                "zh": "巩固 U2。请 AI 出一道新变式 U2-v1，检验能否独立一次做对。",
                "en": "Consolidate U2. Ask for a fresh variant (U2-v1) to check for a first-try answer without hints."}},
        }
        for options in ((), ("--lang", "zh"), ("--lang", "en")):
            reply = cli("progress", self.ws, "--json", *options)
            self.assertEqual(reply.returncode, 0, reply.stderr)
            self.assertEqual(reply.stdout, json_bytes(expected).decode())
        zh = cli("progress", self.ws, "--lang", "zh").stdout
        en = cli("progress", self.ws, "--lang", "en").stdout
        both = cli("progress", self.ws).stdout
        for output in (zh, en, both):
            self.assertEqual(output.splitlines()[0], "course")
            self.assertIn("Q3", output)
            self.assertIn(event_id[:12], output)
            self.assertIn("Identified the denominator.", output)
        self.assertIn("首答，0 次提示，部分答对", zh)
        self.assertNotIn("Next lesson", zh)
        self.assertIn("first try, hints 0, partial", en)
        self.assertNotIn("下一节", en)
        self.assertIn("下一节", both)
        self.assertIn("Next lesson", both)

    def test_missing_log_and_empty_lesson_are_read_only(self):
        self.assertEqual(self.report()["next"]["unit"], "U2")
        self.assertEqual(self.report()["counts"]["untouched"], 2)
        (self.pack / "TEACHER.md").write_bytes(b"")
        result = self.report()
        self.assertEqual(result["units"], [])
        self.assertIsNone(result["next"]["unit"])
        self.assertEqual(result["next"]["action"], "prepare")
        self.assertFalse(self.log.parent.exists())

    def test_record_rejects_unknown_ids_and_invalid_fields_in_both_languages(self):
        invalid = [
            ({"unit": "U3"}, "单元", "TEACHER.md"),
            ({"item": "Q1"}, "题号", "PRACTICE.md"),
            ({"item": "U1-v1"}, "变式", "variant"),
            ({"item": "U2-v0"}, "变式", "variant"),
            ({"item": "U2-v1-extra"}, "变式", "variant"),
            ({"kind": "rating"}, "类型", "Choose"),
            ({"result": None}, "作答", "result"),
            ({"result": "pass"}, "作答", "result"),
            ({"kind": "feedback"}, "只有作答", "only for an attempt"),
            ({"hints": "-1"}, "提示次数", "whole number"),
            ({"hints": "half"}, "提示次数", "whole number"),
            ({"note": " "}, "依据", "note"),
        ]
        for overrides, zh, en in invalid:
            fields = dict(unit="U2", item="Q3", kind="attempt", result="correct", note="A response.")
            fields.update(overrides)
            args = [arg for key, value in fields.items() if value is not None for arg in ("--" + key, value)]
            with self.subTest(overrides=overrides):
                reply = cli("record", self.ws, *args)
                self.assertNotEqual(reply.returncode, 0)
                self.assertIn(zh, reply.stderr)
                self.assertIn(en, reply.stderr)
                self.assertFalse(self.log.parent.exists())

    def test_retries_preserve_original_bytes_and_utc_receipt(self):
        args = ("record", self.ws, "--unit", "U2", "--item", "Q3", "--kind", "self_report", "--note", "我懂了。")
        receipt = cli(*args)
        self.assertEqual(receipt.returncode, 0, receipt.stderr)
        original = self.log.read_bytes()
        row = json.loads(original)
        self.assertEqual(set(row), {"id", "time", "unit", "item", "kind", "first_try", "hints", "note"})
        self.assertEqual(row["note"], "我懂了。")
        self.assertEqual(datetime.fromisoformat(row["time"].replace("Z", "+00:00")).utcoffset(), timedelta(0))
        self.assertIn(row["id"], receipt.stdout)
        self.record("attempt", "One answer.", result="correct", first_try=True)
        before = self.log.read_bytes()
        self.assertTrue(before.startswith(original))
        repeated = cli(*args)
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertIn("Already recorded", repeated.stdout)
        self.assertIn(row["id"], repeated.stdout)
        self.assertEqual(self.log.read_bytes(), before)
        with self.log.open("ab") as stream:
            stream.write(before)  # Even a physically duplicated log replays once.
        duplicate_bytes = self.log.read_bytes()
        self.assertEqual(len(self.report()["units"][0]["evidence"]), 1)
        self.assertEqual(self.log.read_bytes(), duplicate_bytes)

    def test_simultaneous_recorders_append_each_observation_once(self):
        notes = ["Repeated.", "Second.", "Repeated.", "Third.", "Repeated.", "Fourth."]

        def run(note):
            return cli("record", self.ws, "--unit", "U2", "--item", "Q3", "--kind", "feedback", "--note", note)

        with ThreadPoolExecutor(max_workers=len(notes)) as pool:
            receipts = list(pool.map(run, notes))
        for result in receipts:
            self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in self.log.read_bytes().splitlines()]
        self.assertCountEqual([row["note"] for row in rows], set(notes))
        self.assertEqual(sum("Already recorded" in r.stdout for r in receipts), 2)

    def test_bad_lines_skip_individually_and_an_interrupted_tail_can_be_appended_to(self):
        first = self.record("attempt", "Partial.", result="partial", first_try=True)
        valid = json.loads(self.log.read_bytes())
        invalid = [b"{", b"\xff", b"[]", b"[" * 3000 + b"]" * 3000, b"{}"]
        for key, bad in (("id", []), ("first_try", 1), ("hints", True), ("result", {}),
                         ("kind", []), ("time", "wrong"), ("time", "2026-01-01T00:00:00+01:00"),
                         ("item", None), ("note", "tampered")):
            invalid.append(json.dumps(dict(valid, **{key: bad})).encode())
        with self.log.open("ab") as stream:
            stream.write(b"\n".join(invalid))
        damaged = self.log.read_bytes()
        reply = cli("record", self.ws, "--unit", "U1", "--item", "U1-v1", "--kind", "attempt",
                    "--result", "correct", "--first-try", "--note", "Fresh answer.")
        self.assertEqual(reply.returncode, 0, reply.stderr)
        self.assertTrue(self.log.read_bytes().startswith(damaged + b"\n"))
        result = cli("progress", self.ws, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        for output in (reply.stderr, result.stderr):
            self.assertEqual(output.count("Warning"), len(invalid))
            for line in range(2, len(invalid) + 2):
                self.assertIn(f"Skipped line {line}.", output)
        report = json.loads(result.stdout)
        self.assertEqual([row["status"] for row in report["units"]], ["consolidate", "mastered"])
        self.assertEqual([ref["id"] for ref in report["units"][0]["evidence"]], [first])

    def test_current_lesson_ids_filter_history_without_changing_log(self):
        self.record("attempt", "Original Q3.", result="correct", first_try=True)
        self.record("attempt", "Original U1.", unit="U1", item="U1-v1", result="correct", first_try=True)
        before = self.log.read_bytes()
        (self.pack / "TEACHER.md").write_bytes(b"## U2 Kept\n")
        (self.pack / "PRACTICE.md").write_bytes(b"## Q7 Other question\n")
        reply = cli("progress", self.ws, "--json")
        self.assertIn("Skipped line 1.", reply.stderr)
        self.assertIn("Skipped line 2.", reply.stderr)
        self.assertEqual(json.loads(reply.stdout)["units"],
                         [{"unit": "U2", "status": "untouched", "evidence": [], "next_variant": None}])
        self.assertEqual(self.log.read_bytes(), before)

    def test_learner_log_must_stay_inside_workspace(self):
        outside = self.temp / "elsewhere"
        outside.mkdir()
        try:
            self.log.parent.symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("Creating directory symlinks is unavailable")
        with self.assertRaisesRegex(ValueError, "learner folder"):
            self.record("feedback", "Observation.")
        self.assertEqual(list(outside.iterdir()), [])
        self.log.parent.unlink()
        self.log.parent.mkdir()
        target = outside / "other.jsonl"
        target.write_bytes(b"private\n")
        self.log.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "regular file"):
            self.report()
        with self.assertRaisesRegex(ValueError, "regular file"):
            self.record("feedback", "Observation.")
        self.assertEqual(target.read_bytes(), b"private\n")

    def test_self_reports_and_feedback_never_establish_mastery(self):
        empty = self.report()
        self.record("self_report", "I understand.", item="U2-v1")
        self.record("feedback", "Reviewed the explanation.")
        self.assertEqual(self.report(), empty)
        self.record("hint", "Look at the denominator.", item="Q7")
        self.assertEqual(self.report()["units"][0]["status"], "untouched")
        passed = self.record("attempt", "Solved the holdout.", first_try=True, result="correct")
        report = self.report()
        self.assertEqual(report["units"][0]["status"], "mastered")
        self.assertIn(passed, [ref["id"] for ref in report["units"][0]["evidence"]])
        self.record("self_report", "I am unsure.", item="U2-v2")
        self.assertEqual(self.report(), report)

    def test_first_error_requires_an_independent_correction_of_the_same_item(self):
        self.record("self_report", "I understand.")
        wrong = self.record("attempt", "Misspoke on holdout.", result="wrong", first_try=True)
        self.assertEqual(self.report()["next"]["action"], "reteach")
        self.record("attempt", "Retried a different question.", item="Q7", result="correct")
        hinted = self.record("attempt", "Repaired it with help.", result="correct", hints=1)
        report = self.report()
        self.assertEqual(report["units"][0]["status"], "reteach")
        self.assertIn("Q3", report["next"]["reason"]["zh"])
        self.assertEqual([ref["id"] for ref in report["units"][0]["evidence"]], [wrong, hinted])
        repaired = self.record("attempt", "Independently corrected the slip.", result="correct")
        row = self.report()["units"][0]
        self.assertEqual((row["status"], row["next_variant"]), ("consolidate", "U2-v1"))
        self.assertEqual([ref["id"] for ref in row["evidence"] if ref["item"] == "Q3"], [wrong, hinted, repaired])
        # A later save marked "first" cannot turn the same retry into a first attempt.
        self.record("attempt", "Repeated alone.", result="correct", first_try=True)
        row = self.report()["units"][0]
        self.assertFalse(row["evidence"][-1]["first_try"])
        self.assertEqual(row["status"], "consolidate")
        fresh = self.record("attempt", "Solved a fresh variant.", item="U2-v1", result="correct", first_try=True)
        row = self.report()["units"][0]
        self.assertEqual(row["status"], "mastered")
        self.assertEqual([ref["id"] for ref in row["evidence"]], [fresh])

    def test_hinted_correct_and_partial_answers_each_get_a_fresh_variant(self):
        self.record("attempt", "Needed help.", item="U2-v1", result="correct", hints=2, first_try=True)
        self.record("attempt", "Partly solved.", unit="U1", result="partial", first_try=True)
        rows = self.report()["units"]
        self.assertEqual([(r["status"], r["next_variant"]) for r in rows],
                         [("consolidate", "U2-v2"), ("consolidate", "U1-v1")])
        self.assertEqual(self.report()["next"]["unit"], "U2")

    def test_variants_require_a_first_try_pass_without_reported_or_observed_hints(self):
        self.record("attempt", "Independent standard question.", result="correct", first_try=True)
        self.assertEqual(self.report()["units"][0]["status"], "mastered")
        self.record("feedback", "Offered a variant.", item="U2-v1")
        self.assertEqual(self.report()["units"][0]["status"], "consolidate")
        hint = self.record("hint", "Narrowed the options.", item="U2-v1")
        answer = self.record("attempt", "Then solved it.", item="U2-v1", result="correct", first_try=True)
        row = self.report()["units"][0]
        self.assertEqual(row["status"], "consolidate")
        self.assertEqual([ref["id"] for ref in row["evidence"][-2:]], [hint, answer])
        self.assertEqual(row["evidence"][-1]["hints"], 1)
        self.record("attempt", "Solved the next variant alone.", item="U2-v2", result="correct", first_try=True)
        self.assertEqual(self.report()["units"][0]["status"], "mastered")

    def test_recommendation_priority_and_teacher_order_through_completion(self):
        (self.pack / "TEACHER.md").write_bytes(b"## U2 First\n## U1 Second\n## U10 Third\n")
        self.record("attempt", "Partial answer.", result="partial", first_try=True)
        self.record("attempt", "Wrong holdout.", unit="U10", result="wrong", first_try=True)
        self.assertEqual(self.report()["next"]["unit"], "U10")
        self.record("attempt", "Corrected holdout.", unit="U10", result="correct")
        self.assertEqual(self.report()["next"]["unit"], "U2")
        self.record("attempt", "New question solved.", item="U2-v1", result="correct", first_try=True)
        self.assertEqual(self.report()["next"]["unit"], "U10")
        self.record("attempt", "New question solved.", unit="U10", item="U10-v1", result="correct", first_try=True)
        self.assertEqual(self.report()["next"]["unit"], "U1")
        self.assertEqual(self.report()["next"]["action"], "advance")
        self.record("attempt", "Independent.", unit="U1", result="correct", first_try=True)
        self.assertEqual(self.report()["counts"], {"mastered": 3, "consolidate": 0, "reteach": 0, "untouched": 0})
        self.assertIsNone(self.report()["next"]["unit"])
        self.assertEqual(self.report()["next"]["action"], "complete")

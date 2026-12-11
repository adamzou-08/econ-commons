"""Synthetic replies exercise the two-turn protocol. No actual teaching is scored."""
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch

from scripts.compare_pro_styles import compare
from tests._support import TemporaryTestCase, cli, save
from tests.test_style_test import fake_answer, fake_report, load
from tutormax.portable import digest
from tutormax.style_test import SAMPLE, process, quote_text, start, supported_quote


def paired_report(packet):
    # Reuse the single-turn fixture only on the first turn.
    first = deepcopy(packet)
    for case in first["cases"]:
        if "followup" in case:
            case["answers"] = {k: v["first"] for k, v in case["answers"].items()}
    data = fake_report(first)
    for row in data["rows"]:
        if "followup" not in row:
            continue
        case = next(c for c in packet["cases"] if c["id"] == row["case_id"])
        answers = case["answers"][row["anonymous_id"]]
        row["followup"]["maths"].update(correct=True, evidence=answers["second"], reason="Synthetic.")
        row["followup"]["same_route"].update(observed=True, turn=1, evidence=answers["first"],
                                              reason="Same notation in both.")
        row["followup"]["finer"].update(observed=True, turn=2, evidence=answers["second"],
                                         reason="A new step compared to the first answer.")
    return data


class FollowupTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.suite = load(SAMPLE / "style_cases.json")
        self.suite["settings"]["conditions"] = "A short reply per turn."
        for i, item in enumerate(self.suite["cases"][:2]):
            item["followup"] = f"Unseen clarification {i}. What explains the change?"
        self.run_dir = self.new_run(self.suite)
        self.state = self.run_dir / "private/records.json"
        self.first = {}
        for n, file in enumerate(sorted((self.run_dir / "teach").iterdir())):
            self.first[file.stem] = fake_answer(file, n)

    def new_run(self, suite):
        return start(self.temp, suite, b"First style.", b"Second style.", "designer")

    def send(self, stage, data=None):
        return process(self.run_dir, stage, data)

    def issue(self):
        for reply in self.first.values():
            self.send("answer", reply)
        return self.send("followup")["pending"]

    def reply(self, path):
        packet = load(self.run_dir / path)
        key = packet["reply"]["dispatch_id"]
        return dict(packet["reply"], author_session=self.first[key]["author_session"],
                    answer="Added step for " + self.first[key]["author_session"].replace("teacher-", "number "))

    def ready(self):
        for path in self.issue():
            self.send("answer", self.reply(path))
        self.send("review")
        return load(self.run_dir / "review.json")

    def test_original_suite_unchanged_and_malformed_prompts_rejected(self):
        single = self.new_run(load(SAMPLE / "style_cases.json"))
        self.assertEqual(process(single, "status")["total"], 8)
        self.assertNotIn("followups", load(single / "private/records.json")["records"])
        with self.assertRaises(ValueError):
            process(single, "followup")
        for bad in (None, False, " \n", {"text": "abc"}, "x" * 4097, self.suite["cases"][0]["question"]):
            suite = deepcopy(self.suite)
            suite["cases"][0]["followup"] = bad
            with self.assertRaises(ValueError):
                self.new_run(suite)
        suite = deepcopy(self.suite)
        suite["cases"][0]["follow_up"] = "unknown"
        with self.assertRaises(ValueError):
            self.new_run(suite)

    def test_first_locked_before_paired_prompts_no_rubric_or_future_leakage(self):
        run = self.run_dir
        self.assertEqual(self.send("status")["total"], 12)
        self.assertFalse((run / "followup").exists())
        for key, reply in self.first.items():
            self.assertNotIn("Unseen clarification", (run / "teach" / (key + ".json")).read_text(encoding="utf-8"))
            with self.assertRaises(ValueError):
                self.send("followup")
            result = self.send("answer", reply)
        self.assertEqual(result["status"], "awaiting_followup")
        self.assertNotIn("pending", result)
        self.assertEqual(result["received"], 8)
        with self.assertRaises(ValueError):
            self.send("review")
        issued = cli("style-test", "followup", run, "--json")
        self.assertEqual(issued.returncode, 0, issued.stderr)
        status = json.loads(issued.stdout)
        self.assertEqual(status, self.send("followup"))
        self.assertEqual(status["status"], "awaiting_followup_answers")
        self.assertEqual(len(status["pending"]), 4)
        prompts = []
        for path in status["pending"]:
            packet = load(run / path)
            prompts.append(packet["question"])
            self.assertEqual(set(packet), {"schema", "task", "question", "reply"})
            key = packet["reply"]["dispatch_id"]
            self.assertEqual(path, f"followup/{key}.json")
            original = self.first[key]
            self.assertEqual(packet["reply"]["first_answer_sha256"], digest(original["answer"].encode()))
            self.assertNotIn(original["answer"], str(packet))
            self.assertNotIn(original["author_session"], str(packet))
            self.assertNotIn("same_route", str(packet))
        self.assertCountEqual(prompts, [c["followup"] for c in self.suite["cases"][:2]] * 2)
        self.assertIn("原会话", cli("style-test", "status", run, "--lang", "zh").stdout)

    def test_no_dispatch_or_mismatched_session_hash_case_and_replay(self):
        paths = self.issue()
        ok = self.reply(paths[0])
        before = self.state.read_bytes()
        for changes in (dict(author_session="another"), dict(author_session="designer"),
                        dict(first_answer_sha256="0" * 64), dict(case_id="C4"),
                        dict(dispatch_id=[]), dict(dispatch_id=self.reply(paths[1])["dispatch_id"]),
                        dict(answer=ok["first_answer_sha256"].upper()), dict(schema=True),
                        dict(answer="   "), dict(run_id="other")):
            with self.assertRaises(ValueError):
                self.send("answer", dict(ok, **changes))
            self.assertEqual(self.state.read_bytes(), before)
        with patch("tutormax.style_test.write_atomic", side_effect=OSError):
            with self.assertRaises(OSError):
                self.send("answer", ok)
        self.assertEqual(self.state.read_bytes(), before)
        self.send("answer", ok)
        with self.assertRaises(ValueError):
            self.send("answer", ok)
        for path in paths[1:-1]:
            self.send("answer", self.reply(path))
        self.assertEqual(self.send("status")["pending"], [paths[-1]])
        self.assertIsNone(load(self.state)["records"]["order"])
        for action in ("review", "reveal", "report"):
            with self.assertRaises(ValueError):
                self.send(action)
        self.assertFalse((self.run_dir / "review.json").exists())

    def test_modified_followup_and_symlinks_rejected(self):
        paths = self.issue()
        path = self.run_dir / paths[0]
        original = path.read_bytes()
        response = self.reply(paths[0])
        save(path, dict(load(path), question="Changed"))
        with self.assertRaises(ValueError):
            self.send("answer", response)
        path.write_bytes(original)
        self.send("answer", response)
        path.unlink()
        with self.assertRaises(ValueError):
            self.send("status")
        outside = self.temp / "outside"
        outside.write_bytes(original)
        try:
            path.symlink_to(outside)
        except OSError:
            return
        with self.assertRaises(ValueError):
            self.send("status")

    def test_parallel_turns_are_grouped_blind_and_locked(self):
        paths = self.issue()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda p: self.send("answer", self.reply(p)), paths))
        self.assertEqual(sorted(row["received"] for row in results), [9, 10, 11, 12])
        self.send("review")
        packet = load(self.run_dir / "review.json")
        for private in ("teacher-", "designer", "first_answer_sha256", "dispatch_id", "followups/",
                        "teaching_style", "author_session", "baseline", "candidate", *self.first):
            self.assertNotIn(private, str(packet))
        expected = {self.first[r["dispatch_id"]]["answer"]: r["answer"] for r in map(self.reply, paths)}
        for case in packet["cases"]:
            for pair in case["answers"].values():
                if "followup" in case:
                    self.assertEqual(expected[pair["first"]], pair["second"])
                else:
                    self.assertIsInstance(pair, str)
        self.assertIn("same_route", packet["task"])
        data = paired_report(packet)
        self.assertEqual(self.send("report", data)["status"], "sealed")
        with self.assertRaises(ValueError):
            self.send("report", data)
        before = self.send("reveal")
        self.assertEqual(self.send("reveal"), before)
        self.assertNotIn("mapping", self.send("status"))
        self.assertEqual(before["scores"]["candidate"]["followup"]["both"], 2)

    def test_cannot_borrow_evidence_across_turns_or_skip_a_mark(self):
        packet = self.ready()
        data = paired_report(packet)
        first = data["rows"][0]
        for edit in (
                lambda rows: rows[0].pop("followup"),
                lambda rows: rows[0]["followup"].pop("same_route"),
                lambda rows: rows[-1].update(followup=first["followup"]),
                lambda rows: rows[0]["maths"].update(evidence=first["followup"]["maths"]["evidence"]),
                lambda rows: rows[0]["followup"]["maths"].update(evidence=first["maths"]["evidence"]),
                lambda rows: rows[0]["followup"]["same_route"].update(turn=True),
                lambda rows: rows[0]["followup"]["same_route"].update(turn=2),
                lambda rows: rows[0]["followup"]["finer"].update(turn=1),
                lambda rows: rows[0]["followup"]["finer"].update(reason=""),
                lambda rows: rows[0]["followup"]["finer"].update(observed=1),
                lambda rows: rows[0]["followup"]["finer"].update(evidence="")):
            invalid = deepcopy(data)
            edit(invalid["rows"])
            with self.assertRaises(ValueError):
                self.send("report", invalid)
        with self.assertRaises(ValueError):
            self.send("report", dict(data, reviewer_session="TEACHER-0"))
        self.assertEqual(self.send("status")["status"], "awaiting_report")

    def test_first_correct_second_wrong_and_correction_are_not_averaged(self):
        data = paired_report(self.ready())
        order = load(self.state)["records"]["order"]
        for row in data["rows"]:
            if "followup" not in row:
                continue
            candidate = (order[row["case_id"]] == "candidate") == (row["anonymous_id"] == "A")
            if candidate and row["case_id"] == "C1":
                row["followup"]["maths"]["correct"] = False
                row["followup"]["finer"].update(observed=False, evidence="", turn=None)
            if not candidate and row["case_id"] == "C2":
                row["maths"]["correct"] = False
        self.send("report", data)
        result = self.send("reveal")
        self.assertFalse(result["maths_regression"])
        self.assertTrue(result["followup_maths_regression"])
        baseline, candidate = result["scores"]["baseline"], result["scores"]["candidate"]
        self.assertEqual(baseline["followup"]["wrong_to_correct"], ["C2"])
        self.assertEqual(candidate["maths"], dict(correct=4, total=4))
        self.assertEqual(candidate["followup"], dict(maths=dict(correct=1, total=2), same_route=2,
                                                   finer=1, both=1, wrong_to_correct=[], correct_to_wrong=["C1"]))
        output = cli("style-test", "reveal", self.run_dir, "--lang", "en").stdout
        self.assertIn("incorrect after follow-up", output)
        self.assertIn("corrected after follow-up", output)
        self.assertIn("Warning", output)

    def test_pro_budget_counts_replies_without_repeating_instructions(self):
        path = self.temp / "suite.json"
        save(path, self.suite)
        args = SimpleNamespace(use="key-box", teacher=None, cases=path, prepare=False)
        result = compare(args)
        plan = result["planned"]
        self.assertEqual((plan["first_responses"], plan["followup_responses"], plan["responses"]), (8, 4, 12))
        self.assertEqual(plan["sessions"], 8)
        self.assertEqual(plan["teaching_text_bytes"], 4 * (result["teaching_text_bytes"]["baseline"]
                                                         + result["teaching_text_bytes"]["candidate"]))
        self.assertNotIn("experiment", result)

    def test_unmarked_week_is_flagged_before_using_empty_toolbox(self):
        teacher = self.temp / "teacher.md"
        teacher.write_bytes(b"## U1 Test\n### Main line\nNo annotations.\n")
        args = SimpleNamespace(use=None, teacher=teacher, cases=None, prepare=False)
        self.assertEqual(compare(args)["status"], "unmarked_teacher")
        args.prepare = True
        args.cases = self.temp / "suite.json"
        save(args.cases, self.suite)
        with self.assertRaisesRegex(ValueError, "No aid marks"):
            compare(args)
        args.prepare = False
        args.use = ""
        self.assertEqual(compare(args)["status"], "measured")

    def test_second_reply_cannot_arrive_before_question_is_issued(self):
        for reply in self.first.values():
            self.send("answer", reply)
        original = next(x for x in self.first.values() if x["case_id"] == "C1")
        second = dict(original, first_answer_sha256=digest(original["answer"].encode()), answer="Second.")
        with self.assertRaises(ValueError):
            self.send("answer", second)
        self.send("followup")
        save(self.temp / "turn.json", second)
        result = cli("style-test", "answer", self.run_dir, self.temp / "turn.json", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["received"], 9)
        no_turn = next(x for x in self.first.values() if x["case_id"] == "C4")
        with self.assertRaises(ValueError):
            self.send("answer", dict(no_turn, first_answer_sha256=digest(no_turn["answer"].encode())))

    def test_single_ellipsis_keeps_existing_order_and_minimum_evidence_checks(self):
        answer = quote_text("First step. Compute x². Answer is five.")
        self.assertTrue(supported_quote("First step…Answer is five", answer))
        for evidence in ("First step…is", "Answer is five…First step", "First step…Compute x2"):
            self.assertFalse(supported_quote(evidence, answer))

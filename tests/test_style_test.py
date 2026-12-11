"""Use synthetic replies to exercise the protocol, never as evidence of teaching quality."""
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from unittest.mock import patch
from zipfile import ZipFile

from tests._support import TemporaryTestCase, cli, example, report_fixtures, save
from tests.test_pedagogy_workflow import document
from tutormax.backup import backup_workspace
from tutormax.course import IMPORTED_STYLE, STYLE, init, select_pack
from tutormax.pack import pack
from tutormax.pedagogy import DEFAULT_STYLE, confirm, start_draft
from tutormax.portable import digest
from tutormax.style_test import SAMPLE, demo, process, request, validate_suite


def load(path):
    return json.loads(path.read_bytes())


def fake_answer(path, i):
    return dict(load(path)["reply"], author_session=f"teacher-{i}", answer=f"Synthetic reply number {i}.")


def fake_report(packet):
    data = deepcopy(packet["reply"])
    data["reviewer_session"] = "reader"
    answers = {(c["id"], label): value for c in packet["cases"] for label, value in c["answers"].items()}
    for row in data["rows"]:
        quote = answers[row["case_id"], row["anonymous_id"]]
        row["maths"].update(correct=True, evidence=quote, reason="Fixture only.")
        for check in row["behaviours"]:
            check.update(observed=row["case_id"] in ("C1", "C2"), evidence=quote, reason="Fixture only.")
    return data


class ComparisonTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.run_dir = demo(self.temp)
        self.files = sorted((self.run_dir / "teach").glob("*.json"))
        self.answers = [fake_answer(path, i) for i, path in enumerate(self.files)]
        self.suite = SAMPLE / "style_cases.json"
        self.state = self.run_dir / "private/records.json"
        self.review = self.run_dir / "review.json"

    def send(self, action, data=None):
        return process(self.run_dir, action, data)

    def ready(self):
        for answer in self.answers:
            self.send("answer", answer)
        self.send("review")
        return load(self.review)

    def test_frozen_pair_without_rubric_and_balanced_anonymous_review(self):
        self.assertEqual(len(self.files), 8)
        cases = load(self.suite)["cases"]
        for case in cases:
            pair = [load(f) for f in self.files if load(f)["reply"]["case_id"] == case["id"]]
            self.assertEqual(len(pair), 2)
            self.assertNotEqual(pair[0]["teaching_style"], pair[1]["teaching_style"])
            self.assertEqual(pair[0]["settings"], pair[1]["settings"])
            for packet in pair:
                self.assertEqual(packet["question"], case["question"])
                self.assertNotIn(case["reference"], str(packet))
                self.assertEqual(set(packet), {"schema", "settings", "teaching_style", "question", "reply", "task"})
        packet = self.ready()
        for item in ("teacher-0", "demo-designer", "style_sha256", "baseline", "candidate", "author_session",
                     "dispatch_id", "teaching_style", "max-pedagogy", str(self.temp), *(p.stem for p in self.files)):
            self.assertNotIn(item, str(packet))
        self.assertEqual({a for c in packet["cases"] for a in c["answers"].values()},
                         {a["answer"] for a in self.answers})
        before = self.review.read_bytes()
        self.send("review")
        self.assertEqual(self.review.read_bytes(), before)
        self.send("report", fake_report(packet))
        result = self.send("reveal")
        self.assertEqual(result["scores"]["baseline"], result["scores"]["candidate"])
        for score in result["scores"].values():
            self.assertEqual(score["maths"], dict(correct=4, total=4))
            self.assertEqual(score["behaviours"]["predict"], dict(observed=2, applicable=2, overused=0, inapplicable=2))
            self.assertEqual(score["controls"], dict(overused=0, total=2))
        self.assertEqual(sum(v["A"] == "baseline" for v in result["mapping"].values()), 2)
        self.assertEqual(self.send("reveal"), result)
        self.assertNotIn("mapping", self.send("status"))

    def test_maths_and_overuse_are_counted_separately_per_arm(self):
        packet = self.ready()
        data = fake_report(packet)
        data["rows"][0]["maths"]["correct"] = False
        data["rows"][1]["behaviours"][0]["observed"] = False
        for mark in data["rows"][4]["behaviours"]:
            mark["observed"] = True
        self.send("report", data)
        result = self.send("reveal")
        def score(case_id, label):
            return result["scores"][result["mapping"][case_id][label]]
        self.assertEqual(score("C1", "A")["maths"]["correct"], 3)
        self.assertEqual(score("C1", "B")["maths"]["correct"], 4)
        self.assertEqual(score("C1", "B")["behaviours"]["predict"]["observed"], 1)
        self.assertEqual(score("C3", "A")["controls"]["overused"], 1)
        self.assertEqual(score("C3", "B")["controls"]["overused"], 0)

    def test_no_partial_reveal_or_mixed_sessions(self):
        for answer in self.answers[:-1]:
            status = self.send("answer", answer)
        self.assertEqual(status["received"], 7)
        self.assertNotIn("scores", status)
        self.assertIsNone(load(self.state)["records"]["order"])
        for action in ("review", "report", "reveal"):
            with self.assertRaises(ValueError):
                self.send(action)
        self.assertFalse(self.review.exists())
        for change in (dict(author_session="  TEACHER-0 "), dict(answer="  "), dict(case_id="unknown"),
                       dict(dispatch_id="0" * 24), dict(run_id="other"), dict(answer=self.files[0].stem)):
            with self.assertRaises(ValueError):
                self.send("answer", dict(self.answers[-1], **change))
        with self.assertRaises(ValueError):
            self.send("answer", dict(self.answers[0], author_session="another"))
        self.assertEqual(self.send("answer", self.answers[-1])["status"], "awaiting_review")
        with self.assertRaises(ValueError):
            self.send("report", {})
        with self.assertRaises(ValueError):
            self.send("reveal")

    def test_report_validates_every_row_and_quote_then_locks(self):
        packet = self.ready()
        ok = fake_report(packet)
        before = self.state.read_bytes()
        mutations = [
            lambda d: d.update(reviewer_session=" Teacher-1 "),
            lambda d: d.update(reviewer_session="Demo-Designer"),
            lambda d: d.update(run_id="other"), lambda d: d.update(review_id="other"),
            lambda d: d["rows"].pop(), lambda d: d["rows"].append(d["rows"][0]),
            lambda d: d["rows"][0].update(anonymous_id="B"),
            lambda d: d["rows"][0].update(case_id="C2"),
            lambda d: d["rows"][0]["maths"].update(evidence=d["rows"][1]["maths"]["evidence"]),
            lambda d: d["rows"][0]["maths"].update(correct=1),
            lambda d: d["rows"][0]["maths"].update(evidence=""),
            lambda d: d["rows"][0]["behaviours"].pop(),
            lambda d: d["rows"][0]["behaviours"][0].update(observed="false"),
            lambda d: d["rows"][0]["behaviours"][0].update(id="explain"),
            lambda d: d["rows"][0]["behaviours"][0].update(evidence="Fabricated quote."),
            lambda d: d["rows"][0]["behaviours"][0].update(reason=""),
        ]
        for mutate in mutations:
            bad = deepcopy(ok)
            mutate(bad)
            with self.assertRaises(ValueError):
                self.send("report", bad)
            self.assertEqual(self.state.read_bytes(), before)
        self.assertEqual(self.send("report", ok)["status"], "sealed")
        with self.assertRaises(ValueError):
            self.send("report", ok)

    def test_corrupt_or_changed_material_cannot_be_used(self):
        self.send("report", fake_report(self.ready()))
        for path in [self.run_dir / "private/design.json", self.state, self.files[0], self.review]:
            original = path.read_bytes()
            save(path, dict(load(path), changed=True) if path != self.state else dict(load(path), records={}))
            with self.assertRaises(ValueError):
                self.send("reveal")
            path.write_bytes(original)
        self.assertEqual(self.send("reveal")["status"], "revealed")

    def test_real_course_draft_is_opt_in_and_separate_from_backup_and_export(self):
        home = example(self.temp)
        teacher = self.temp / "teacher.md"
        teacher.write_bytes(document())
        pending = start_draft(home, teacher)
        before = (home / "course.json").read_bytes()
        with self.assertRaises(ValueError):
            request(home, self.suite)
        run = request(home, self.suite, draft=True)
        self.assertEqual((home / "course.json").read_bytes(), before)
        self.assertEqual(run.parent.parent, home.parent)
        packets = [load(f)["teaching_style"] for f in (run / "teach").glob("*.json")]
        self.assertFalse(any("notes.md" in p or "max-pedagogy" in p for p in packets))
        saved = load(run / "private/design.json")
        self.assertEqual(saved["style_sha256"]["candidate"], digest(teacher.read_bytes()))
        pending.write_bytes(b"Broken after the experiment")
        with self.assertRaises(ValueError):
            request(home, self.suite, draft=True)
        self.assertEqual(process(run, "status")["total"], 8)
        report_fixtures(home)
        for path in (pack(select_pack(home)), backup_workspace(home, self.temp / "bak")):
            with ZipFile(path) as archive:
                self.assertFalse(any("style-tests/" in name for name in archive.namelist()))

    def test_ready_made_baseline_and_confirmed_style(self):
        home = self.temp / "course"
        init(home, None, "owner", from_pack="econ0010")
        original = (home / IMPORTED_STYLE).read_bytes()
        (home / STYLE).write_bytes(document())
        confirm(home, {})
        run = request(home, self.suite)
        hashes = load(run / "private/design.json")["style_sha256"]
        self.assertEqual(hashes, dict(baseline=digest(original), candidate=digest(document())))
        self.assertNotEqual(hashes["baseline"], digest(DEFAULT_STYLE.read_bytes()))

    def test_bad_suites_are_rejected_before_dispatch(self):
        for edit in (lambda s: s["cases"].pop(), lambda s: s["cases"].pop(0),
                     lambda s: s["cases"][0].update(id="C2"),
                     lambda s: s["cases"][0].update(question=s["cases"][1]["question"]),
                     lambda s: s["cases"][0].update(apply=["unknown"]),
                     lambda s: s["cases"][0].update(apply=["predict", "predict"]),
                     lambda s: s["behaviours"][0].update(criterion=""),
                     lambda s: s["settings"].update(language="unknown")):
            suite = load(self.suite)
            edit(suite)
            with self.assertRaises(ValueError):
                validate_suite(suite)

    def test_parallel_replies_are_not_lost_and_a_failed_write_is_atomic(self):
        before = self.state.read_bytes()
        with patch("tutormax.style_test.write_atomic", side_effect=OSError("simulated")):
            with self.assertRaises(OSError):
                self.send("answer", self.answers[0])
        self.assertEqual(self.state.read_bytes(), before)
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda answer: self.send("answer", answer), self.answers))
        self.assertEqual(self.send("status")["received"], 8)

    def test_symlinks_cannot_redirect_private_files_or_review(self):
        other = self.temp / "elsewhere"
        other.write_bytes(b"untouched")
        try:
            self.review.symlink_to(other)
        except OSError:
            self.skipTest("Symlinks unavailable")
        for answer in self.answers[:-1]:
            self.send("answer", answer)
        with self.assertRaises(ValueError):
            self.send("answer", self.answers[-1])
        self.assertEqual(other.read_bytes(), b"untouched")
        self.review.unlink()
        folder = self.run_dir / "private"
        folder.rename(self.temp / "moved")
        folder.symlink_to(self.temp / "moved", target_is_directory=True)
        with self.assertRaises(ValueError):
            self.send("status")

    def test_cli_fresh_processes_and_strict_json(self):
        def invoke(op, *args, code=0):
            result = cli("style-test", op, self.run_dir, *args, "--json")
            self.assertEqual(result.returncode, code, result.stderr or result.stdout)
            if code:
                self.assertNotIn("Traceback", result.stderr)
                return result.stderr
            return json.loads(result.stdout)
        self.assertIn("Not yet assessed", invoke("reveal", code=1))
        data = self.temp / "input.json"
        for invalid in [b'{"schema":1,"schema":1}', b'[]', b'{', b'\xff', b"[" * 5000,
                        b'{"schema":true}', b'{"schema":1,"answer":"\\ud800"}', b"x" * (2**21 + 1)]:
            data.write_bytes(invalid)
            invoke("answer", data, code=1)
        for answer in self.answers:
            save(data, answer)
            invoke("answer", data)
        self.assertEqual(invoke("review")["status"], "awaiting_report")
        save(data, fake_report(load(self.review)))
        self.assertEqual(invoke("report", data)["status"], "sealed")
        self.assertEqual(invoke("reveal")["status"], "revealed")
        en = cli("style-test", "reveal", self.run_dir, "--lang", "en")
        self.assertIn("4/4", en.stdout)
        self.assertIn("0/2", en.stdout)

    def test_declared_behaviours_drive_the_suite_but_are_hidden_from_teachers(self):
        home = example(self.temp)
        start_draft(home, SAMPLE / "style_candidate.md")
        result = cli("style-test", "criteria", home, "--draft", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        suite = load(self.suite)
        expected = suite.pop("behaviours")
        self.assertEqual(json.loads(result.stdout), dict(schema=1, behaviours=expected))
        path = self.temp / "cases.json"
        save(path, suite)
        run = request(home, path, draft=True)
        private = load(run / "private/design.json")
        self.assertTrue(private["declared"])
        self.assertEqual(private["suite"]["behaviours"], expected)
        for file in (run / "teach").glob("*.json"):
            body = load(file)["teaching_style"]
            self.assertNotIn("max-behaviours", body)
            self.assertNotIn("Original example", body)
            self.assertNotIn(expected[0]["criterion"], body)
            self.assertIn("## 7", body)
        expected[0]["criterion"] = "Change after reading."
        save(path, dict(suite, behaviours=expected))
        with self.assertRaises(ValueError):
            request(home, path, draft=True)

    def test_legacy_style_extracts_only_section_four_before_dispatch(self):
        home = example(self.temp)
        source = self.temp / "draft.md"
        source.write_bytes(document("Legacy"))
        start_draft(home, source)
        output = cli("style-test", "criteria", home, "--draft", "--json")
        self.assertEqual(json.loads(output.stdout), dict(schema=1, section4="Legacy (4)"))
        suite = load(self.suite)
        suite.pop("behaviours")
        path = self.temp / "missing.json"
        save(path, suite)
        with self.assertRaises(ValueError):
            request(home, path, draft=True)
        run = request(home, self.suite, draft=True)
        self.assertFalse(load(run / "private/design.json")["declared"])

    def test_markdown_examples_are_not_metadata_and_malformed_blocks_only_block_testing(self):
        from tutormax.style_test import observations, parsed_style
        fence = chr(96) * 3
        section = "Legacy (4)"
        body = document("Legacy").decode()
        example_text = f"{fence}text\n## Sources\n{fence}max-behaviours\nexample\n{fence}"
        sample = body.replace(section, section + "\n" + example_text + "\n<!-- hidden -->")
        parts = parsed_style(sample.encode())
        self.assertIn("## 7", parts.teaching_text)
        self.assertNotIn("hidden", parts.teaching_text)
        self.assertNotIn("behaviours", observations(parts))
        rows = load(self.suite)["behaviours"]
        block = f"{fence}max-behaviours\n{json.dumps(rows)}\n{fence}"
        for anchor, extra in [("Legacy (3)", block), (section, block + "\n" + block),
                              (section, block.replace("predict", "explain")),
                              (section, block.replace("criterion", "id")),
                              (section, block.replace(json.dumps(rows), "[]"))]:
            data = body.replace(anchor, anchor + "\n" + extra).encode()
            with self.assertRaises(ValueError):
                observations(parsed_style(data))
        home = example(self.temp)
        path = self.temp / "unclear.md"
        path.write_bytes(data)
        start_draft(home, path)
        confirm(home, {})
        self.assertEqual((home / STYLE).read_bytes(), data)
        with self.assertRaises(ValueError):
            request(home, self.suite)

    def test_session_and_digest_information_stays_private(self):
        plan = load(self.run_dir / "private/design.json")
        for fields in (dict(author_session="Demo-Designer"), dict(answer=self.run_dir.name),
                       dict(answer=plan["style_sha256"]["baseline"].upper())):
            with self.assertRaises(ValueError):
                self.send("answer", dict(self.answers[0], **fields))
        self.assertEqual(self.send("status")["received"], 0)

    def test_partial_applicability_and_maths_regression(self):
        from tutormax.style_test import start
        suite = load(self.suite)
        suite["cases"][1]["apply"] = ["predict"]
        run = start(self.temp, suite, b"One", b"Two", "author")
        for i, file in enumerate((run / "teach").glob("*.json")):
            process(run, "answer", fake_answer(file, i))
        process(run, "review")
        data = fake_report(load(run / "review.json"))
        # A synthetic test knows the mapping. Actual reviewers receive review.json only.
        first = load(run / "private/records.json")["records"]["order"]["C1"]
        data["rows"][int(first == "baseline")]["maths"]["correct"] = False
        for row in data["rows"]:
            for mark in row["behaviours"]:
                if not mark["observed"]:
                    mark["evidence"] = ""
        process(run, "report", data)
        result = process(run, "reveal")
        self.assertTrue(result["maths_regression"])
        self.assertIn("Warning", cli("style-test", "reveal", run, "--lang", "en").stdout)
        for score in result["scores"].values():
            self.assertEqual(score["behaviours"]["explain"],
                             dict(observed=1, applicable=1, overused=1, inapplicable=3))
            self.assertEqual(score["overuse"], dict(count=1, total=5))
            self.assertEqual(score["controls"], dict(overused=0, total=2))

    def test_quotes_allow_typography_but_preserve_numbers_and_order(self):
        from tutormax.style_test import check_mark, quote_text
        answer = quote_text("变小？\n算出结果，先核对（x²）再回代。长度是三米。")
        for excerpt in ("变小?  算出结果, 先核对", "先核对(x²)再回代。 ", "算出结果……长度是三米",
                        "算出结果...长度是三米"):
            check_mark(dict(correct=True, evidence=excerpt, reason="Test"), answer, "correct")
        for excerpt in ("(x2)", "长度是三米...算出结果", "先核对……长度是三米", "……", "x³"):
            with self.assertRaises(ValueError):
                check_mark(dict(correct=True, evidence=excerpt, reason="Test"), answer, "correct")
        check_mark(dict(id="act", observed=False, reason="Omitted"), answer, "observed")
        for change in (dict(evidence="invented"), dict(reason=""), dict(observed=True)):
            mark = dict(id="act", observed=False, reason="Omitted")
            mark.update(change)
            with self.assertRaises(ValueError):
                check_mark(mark, answer, "observed")

    def test_confirmed_migration_without_seven_sections_gets_prose_fallback(self):
        import shutil
        from tests._support import ROOT
        from tutormax.course import confirmation
        from tutormax.migrate import migrate
        home = self.temp / "old"
        shutil.copytree(ROOT / "examples/probability", home)
        (home / "reviews").mkdir()
        old = b"Predict the sign first.\nThen explain the change."
        (home / "pedagogy.md").write_bytes(old)
        save(home / "progress.json", dict(pedagogy_confirmed=confirmation(old)))
        migrate(home)
        result = cli("style-test", "criteria", home, "--json")
        self.assertEqual(json.loads(result.stdout), dict(schema=1, legacy_text=old.decode()))
        before = {p: p.read_bytes() for p in (home / "packs").rglob("*") if p.is_file()}
        run = request(home, self.suite)
        self.assertEqual(load(run / "private/design.json")["style_sha256"]["candidate"], digest(old))
        self.assertEqual(before, {p: p.read_bytes() for p in (home / "packs").rglob("*") if p.is_file()})

    def test_pack_freeze_and_refresh_filter_only_the_actual_evaluation_block(self):
        import os
        from tests._support import ready_setup, start_pack
        from tutormax.course import DOCUMENTS
        from tutormax.pedagogy import refresh_style
        from tutormax.review import review_request
        from tutormax.workspace import confirm_scope
        home = self.temp / "own"
        init(home, "Geometry", "owner")
        ready_setup(home)
        first = start_pack(home)
        data = (SAMPLE / "style_candidate.md").read_bytes().replace(b"\n", b"\r\n")
        original = b"\xef\xbb\xbf" + data
        (home / STYLE).write_bytes(original)
        confirm(home, {})
        refresh_style(home, first.name)
        second = start_pack(home)
        frozen = (second / "TEACHING_SKILL.md").read_bytes()
        self.assertEqual(frozen, (first / "TEACHING_SKILL.md").read_bytes())
        self.assertTrue(frozen.startswith(b"\xef\xbb\xbf"))
        self.assertIn(b"\r\n## 7 ", frozen)
        self.assertIn(b"max-pedagogy", frozen)
        self.assertNotIn(b"max-behaviours", frozen)
        self.assertNotIn(b"criterion", frozen)
        self.assertEqual((home / STYLE).read_bytes(), original)
        scope = load(second / "scope.json")
        self.assertEqual(scope["pedagogy_version"], digest(frozen))
        scope["targets"] = [{"id": "T1", "label": "Goal", "refs": []}]
        save(second / "scope.json", scope)
        confirm_scope(home)
        for file, anchor in zip(DOCUMENTS, ("U1", "Q1", "Q1")):
            (second / file).write_bytes(f"## {anchor} One goal\n".encode())
        report_fixtures(home)
        before = review_request(home, "coverage-check")["report"]
        self.assertEqual(before["fingerprints"]["packs/02/TEACHING_SKILL.md"], digest(frozen))
        (home / STYLE).write_bytes(original.replace(b"predict", b"anticipate"))
        confirm(home, {})
        with patch.dict(os.environ, {"CODEX_THREAD_ID": "test-author"}):
            state = json.loads(cli("next", home, "--brief").stdout)
            self.assertEqual(state["current"]["id"], "pack_export")
            self.assertNotIn("style_update", state)
        self.assertEqual(before, review_request(home, "coverage-check")["report"])
        with ZipFile(pack(home)) as archive:
            self.assertEqual(archive.read("TEACHING_SKILL.md"), frozen)

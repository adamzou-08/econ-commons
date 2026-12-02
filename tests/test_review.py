import json

from tests._support import TemporaryTestCase, cli, example, report_fixtures, save


class ReviewTest(TemporaryTestCase):
    def test_coverage_accounts_for_recorded_deferrals_and_blocks_other_omissions(self):
        ws = example(self.temp)
        scope_file = ws / "packs/01/scope.json"
        scope = json.loads(scope_file.read_bytes())
        scope["deferred"] = [
            dict(id="d1", label="Compare further examples", refs=[dict(source="outline", at="§3")],
                 reason="I want more time on the first method."),
            dict(id="d2", label="Read the sample space notation", refs=[dict(source="slides", at="Slide 1")],
                 reason="We can revisit the notation later."),
        ]
        save(scope_file, scope)
        with (ws / "inputs/syllabus/outline.md").open("a", encoding="utf-8") as outline:
            outline.write("\n## §3 Further examples\nCompare further examples. Explain the assumptions.\n")
        result = cli("confirm-scope", ws)
        self.assertEqual(result.returncode, 0, result.stderr)
        coverage = json.loads(cli("request", ws, "coverage-check").stdout)
        self.assertEqual(coverage["deferred"], scope["deferred"])
        self.assertEqual(coverage["report"]["deferred"], [])
        self.assertEqual([row["id"] for row in coverage["report"]["items"]], ["T1", "T2"])
        self.assertNotIn("deferred", json.loads(cli("request", ws, "math-check").stdout))

        report_fixtures(ws)
        path = ws / "packs/01/reviews/coverage-check.json"
        report = json.loads(path.read_bytes())
        del report["deferred"]
        save(path, report)
        self.assertEqual(cli("check", ws).returncode, 0)
        report.update(deferred=["d1", "d2"], notes=["d2 is already taught in U1."])
        save(path, report)
        exported = cli("pack", ws)
        self.assertEqual(exported.returncode, 0, exported.stderr)
        for invalid in ("d1", ["T1"], ["d1", "d1"], [{}]):
            with self.subTest(report_deferred=invalid):
                save(path, dict(report, deferred=invalid))
                self.assertIn("deferred list", cli("check", ws).stderr)

        report.update(verdict="blocked", unresolved=["§3: Missing explanation of the assumptions."])
        save(path, report)
        for action in ("check", "pack"):
            blocked = cli(action, ws)
            self.assertEqual(blocked.returncode, 1, blocked.stderr)
            self.assertIn("coverage-check: unresolved or pending", blocked.stderr)

    def test_missing_reports_block_check_and_export(self):
        ws = example(self.temp)
        for cmd in ("check", "pack"):
            result = cli(cmd, ws)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("coverage-check.json", result.stderr)
            self.assertIn("math-check.json", result.stderr)
        self.assertFalse((ws / "packs/01/exports").exists())
        req = json.loads(cli("request", ws, "math-check").stdout)
        self.assertEqual(req["report"]["verdict"], "pending")
        self.assertEqual([r["id"] for r in req["report"]["items"]], ["U1", "U2", "Q1", "Q2"])

    def test_role_session_and_scope_evidence_fail_closed(self):
        ws = example(self.temp)
        report_fixtures(ws)
        file = ws / "packs/01/reviews/coverage-check.json"
        baseline = file.read_bytes()
        changes = [
            lambda d: d.update(reviewer_session="original-demo-author"),
            lambda d: d.update(reviewer_session="test-fixture-math-check"),
            lambda d: d.update(verdict="blocked"),
            lambda d: d.update(unresolved=["Missing slide objective T3"]),
            lambda d: d["items"].pop(),
            lambda d: d["items"][0].update(questions=["Q99"]),
            lambda d: d["items"][0].update(refs=[{"source":"outline","at":"§1"}]),
            lambda d: d["items"][0].update(evidence=""),
            lambda d: d.update(source_checks=[]),
        ]
        for index, change in enumerate(changes):
            doc = json.loads(baseline)
            change(doc)
            save(file, doc)
            with self.subTest(index=index):
                self.assertNotEqual(cli("pack", ws).returncode, 0)

    def test_dual_source_review_needs_both_kinds_even_if_target_lists_one(self):
        ws = example(self.temp)
        path = ws / "packs/01/scope.json"
        scope = json.loads(path.read_bytes())
        refs = scope["targets"][0]["refs"]
        scope["targets"][0]["refs"] = refs[:1]
        save(path, scope)
        self.assertEqual(cli("confirm-scope", ws).returncode, 0)
        report_fixtures(ws)
        missing = cli("check", ws)
        self.assertEqual(missing.returncode, 1)
        self.assertIn("partial source coverage", missing.stderr)
        coverage = ws / "packs/01/reviews/coverage-check.json"
        report = json.loads(coverage.read_bytes())
        report["items"][0]["refs"] = refs
        save(coverage, report)
        self.assertEqual(cli("check", ws).returncode, 0)
        scope = json.loads(path.read_bytes())
        del scope["confirmed_inputs"]
        save(path, scope)
        for action in (("check", ws), ("pack", ws), ("request", ws, "coverage-check")):
            self.assertIn("confirm-scope", cli(*action).stderr)

    def test_counterexamples_block_current_reports(self):
        ws = example(self.temp)
        for role, file, error in [("coverage-check", "TEACHER.md", "Slide 2's zero-denominator requirement is omitted."),
                                  ("math-check", "ANSWERS.md", "Q1: two of four, not three of four.")]:
            artifact = ws / "packs/01" / file
            original = artifact.read_bytes()
            if role == "coverage-check":
                artifact.write_text(original.decode().split("## U2")[0]+"## U2 Review\nRepeat U1 without a new condition.\n",encoding="utf-8")
            else:
                artifact.write_bytes(original.replace(b"2/4 = 1/2", b"3/4"))
            report_fixtures(ws)
            path = ws / f"packs/01/reviews/{role}.json"
            report = json.loads(path.read_bytes())
            report.update(verdict="blocked", unresolved=[error])
            report["items"][-1 if role == "coverage-check" else 2].update(status="incorrect",evidence=error)
            save(path, report)
            result = cli("pack", ws)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(role, result.stderr)
            artifact.write_bytes(original)

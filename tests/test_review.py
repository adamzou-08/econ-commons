import json

from tests._support import TemporaryTestCase, cli, example, report_fixtures, save


class ReviewTest(TemporaryTestCase):
    def test_missing_reports_block_check_and_export(self):
        ws = example(self.temp)
        for cmd in ("check", "pack"):
            result = cli(cmd, ws)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("coverage-check.json", result.stderr)
            self.assertIn("math-check.json", result.stderr)
        self.assertFalse((ws / "exports").exists())
        req = json.loads(cli("request", ws, "math-check").stdout)
        self.assertEqual(req["report"]["verdict"], "pending")
        self.assertEqual([r["id"] for r in req["report"]["items"]], ["U1", "U2", "Q1", "Q2"])

    def test_role_session_and_scope_evidence_fail_closed(self):
        ws = example(self.temp)
        report_fixtures(ws)
        file = ws / "reviews/coverage-check.json"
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

    def test_counterexamples_block_current_reports(self):
        ws = example(self.temp)
        for role, file, error in [("coverage-check", "TEACHER.md", "Slide 2's zero-denominator requirement is omitted."),
                                  ("math-check", "ANSWERS.md", "Q1: two of four, not three of four.")]:
            artifact = ws / file
            original = artifact.read_bytes()
            if role == "coverage-check":
                artifact.write_text(original.decode().split("## U2")[0]+"## U2 Review\nRepeat U1 without a new condition.\n",encoding="utf-8")
            else:
                artifact.write_bytes(original.replace(b"2/4 = 1/2", b"3/4"))
            report_fixtures(ws)
            path = ws / f"reviews/{role}.json"
            report = json.loads(path.read_bytes())
            report.update(verdict="blocked", unresolved=[error])
            report["items"][-1 if role == "coverage-check" else 2].update(status="incorrect",evidence=error)
            save(path, report)
            result = cli("pack", ws)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(role, result.stderr)
            artifact.write_bytes(original)

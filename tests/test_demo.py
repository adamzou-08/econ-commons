import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

import build_demo
import maxflow
from portable import digest, json_bytes
from site_bridge import with_pro


ROOT = Path(__file__).resolve().parents[1]


def save(path, data):
    path.write_bytes(json_bytes(data))


class DemoTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temp = Path(temporary.name)

    def example(self):
        workspace = self.temp / "probability"
        maxflow.demo(workspace)
        return workspace

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "maxflow.py"), *map(str, args)],
                              capture_output=True, text=True, cwd=self.temp)

    def report_fixtures(self, workspace):
        """Synthetic contract inputs for tests only. Never installed as real reviews."""
        bundle = maxflow.lesson(workspace)
        for role in maxflow.ROLES:
            report = maxflow.template(bundle, role)
            report.update(reviewer_session="test-fixture-" + role, verdict="pass")
            for i, item in enumerate(report["items"], 1):
                item.update(status="verified", evidence="Synthetic test evidence for " + item["id"])
                if role == "coverage-check":
                    item.update(units=[f"U{i}"], questions=[f"Q{i}"], refs=bundle["targets"][item["id"]]["refs"])
            for item in report.get("source_checks", []):
                item.update(read_range="sections 1 and 2", finding="Two specified targets in test fixture")
            save(workspace / "reviews" / f"{role}.json", report)

    def test_site_zip_bytes_match_every_localised_member(self):
        out = self.temp / "out"
        release = build_demo.build(out)
        fragment = json.loads((out / "site/catalogue-fragment.json").read_bytes())
        self.assertEqual(len(release["kits"]), 4)
        for kit in release["kits"]:
            cid, lang = kit["course"], kit["lang"]
            prefix = cid.upper() + (" 前置资料包/" if lang == "zh" else " starter kit/")
            path = out / kit["path"]
            self.assertEqual((path.stat().st_size, digest(path.read_bytes())), (kit["size"], kit["sha256"]))
            with ZipFile(path) as archive:
                self.assertIsNone(archive.testzip())
                expected = {}
                for entry in fragment["starter"][cid]:
                    if entry["lang"] not in (lang, "both"):
                        continue
                    self.assertEqual(set(entry), {"path","name","name_en","zh","en","kind","lang","size"})
                    asset = (out / "site" / entry["path"]).read_bytes()
                    self.assertEqual(len(asset), entry["size"])
                    self.assertTrue(entry["path"].startswith(f"f/starter/{cid}/"))
                    name = entry["name"] if lang == "zh" else entry["name_en"]
                    expected[prefix + name] = asset
                    if entry["kind"] == "instructions":
                        self.assertEqual(asset.decode().strip(), fragment["courses"][cid]["instructions"][lang])
                self.assertEqual(len(expected), 10)
                self.assertEqual({n: archive.read(n) for n in archive.namelist()}, expected)
                self.assertFalse(any(n.lower().endswith((".pdf",".nb",".docx")) for n in expected))
        for doc in fragment["docs"].values():
            self.assertTrue((out / "site" / doc["path"]).is_file())

    def test_pro_reproducible_and_course_specific(self):
        first = build_demo.build(self.temp / "one")
        second = build_demo.build(self.temp / "two")
        self.assertEqual(first, second)
        courses = json.loads((ROOT / "pro/catalogue.json").read_bytes())
        self.assertEqual(set(courses), {"econ0005","econ0010"})
        for course in courses.values():
            self.assertEqual(set(course), {"short","code","title","topics"})
            self.assertTrue(all(set(t) == {"zh","en","slug"} for t in course["topics"]))
        root = self.temp / "one/site/f/starter"
        stats = (root / "econ0005/migration-demo/course-note.md").read_text(encoding="utf-8")
        maths = (root / "econ0010/migration-demo/course-note.md").read_text(encoding="utf-8")
        self.assertIn("slides", stats)
        self.assertIn("AMET", maths)
        self.assertNotEqual(stats, maths)

    def test_init_and_demo_preserve_existing_workspace(self):
        self.assertEqual(self.cli("init", "new", "--course", "Archive studies", "--author-session", "alice").returncode, 0)
        before = (self.temp / "new/scope.json").read_bytes()
        self.assertNotEqual(self.cli("demo", "new").returncode, 0)
        self.assertEqual(before, (self.temp / "new/scope.json").read_bytes())
        self.assertIn("Confirm", self.cli("check", "new").stderr)
        self.assertEqual(self.cli("demo", "second").returncode, 0)
        self.assertEqual(list((self.temp / "second/reviews").iterdir()), [])

    def test_pro_merge_preserves_other_site_routes(self):
        out = self.temp / "build"
        build_demo.build(out)
        fragment = json.loads((out / "site/catalogue-fragment.json").read_bytes())
        original = {"site": {"courses": ["econ0005", "econ0010", "other"]}, "packs": {"week": "unchanged"},
                    "courses": {cid: {"weeks":[1]} for cid in ("econ0005", "econ0010", "other")},
                    "starter": {"econ0005":[{"path":"f/starter/old.md"}], "econ0010":[], "other":[]},
                    "docs": {"old-pro":{"path":"f/starter/old.md"}, "week-one":{"path":"f/week1.md"}}}
        merged = with_pro(original, fragment)
        self.assertIn("old-pro", original["docs"])
        self.assertNotIn("old-pro", merged["docs"])
        self.assertEqual(merged["docs"]["week-one"], original["docs"]["week-one"])
        self.assertEqual(merged["packs"], original["packs"])
        self.assertEqual(merged["courses"]["other"], original["courses"]["other"])
        self.assertEqual(merged["courses"]["econ0005"]["weeks"], [1])
        original["docs"]["e05-formulas"] = {"path":"f/unrelated.md"}
        with self.assertRaisesRegex(ValueError, "already belongs"):
            with_pro(original, fragment)

    def test_missing_reports_block_check_and_export(self):
        ws = self.example()
        for cmd in ("check", "pack"):
            result = self.cli(cmd, ws)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("coverage-check.json", result.stderr)
            self.assertIn("math-check.json", result.stderr)
        self.assertFalse((ws / "exports").exists())
        req = json.loads(self.cli("request", ws, "math-check").stdout)
        self.assertEqual(req["report"]["verdict"], "pending")
        self.assertEqual([r["id"] for r in req["report"]["items"]], ["U1", "U2", "Q1", "Q2"])

    def test_release_reads_verified_bytes_only(self):
        ws = self.example()
        (ws / "inputs/personal-only.txt").write_text("PRIVATE-SENTINEL")
        (ws / "extra.md").write_text("not deliverable")
        self.report_fixtures(ws)
        self.assertEqual(self.cli("check", ws).returncode, 0)
        path = maxflow.pack(ws)
        self.assertEqual(path, maxflow.pack(ws))
        with ZipFile(path) as archive:
            self.assertEqual(set(archive.namelist()), {"TEACHER.md","PRACTICE.md","ANSWERS.md","COVERAGE.md","manifest.json"})
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["basis"], "syllabus+slides")
            for name, checksum in manifest["sha256"].items():
                self.assertEqual(digest(archive.read(name)), checksum)
        self.assertNotIn(b"PRIVATE-SENTINEL", path.read_bytes())

    def test_any_reviewed_input_or_lesson_edit_expires_both(self):
        ws = self.example()
        self.report_fixtures(ws)
        for rel in ["scope.json", "inputs/outline.md", "inputs/slides.md", "TEACHER.md",
                    "PRACTICE.md", "ANSWERS.md", "pedagogy.md"]:
            p = ws / rel
            original = p.read_bytes()
            p.write_bytes(original + b"\n")
            with self.subTest(rel=rel):
                result = self.cli("pack", ws)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("coverage-check: stale", result.stderr)
                self.assertIn("math-check: stale", result.stderr)
            p.write_bytes(original)

    def test_role_session_and_scope_evidence_fail_closed(self):
        ws = self.example()
        self.report_fixtures(ws)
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
                self.assertNotEqual(self.cli("pack", ws).returncode, 0)

    def test_counterexamples_block_current_reports(self):
        ws = self.example()
        for role, file, error in [("coverage-check", "TEACHER.md", "Slide 2's zero-denominator requirement is omitted."),
                                  ("math-check", "ANSWERS.md", "Q1: two of four, not three of four.")]:
            artifact = ws / file
            original = artifact.read_bytes()
            if role == "coverage-check":
                artifact.write_text(original.decode().split("## U2")[0]+"## U2 Review\nRepeat U1 without a new condition.\n",encoding="utf-8")
            else:
                artifact.write_bytes(original.replace(b"2/4 = 1/2", b"3/4"))
            self.report_fixtures(ws)
            path = ws / f"reviews/{role}.json"
            report = json.loads(path.read_bytes())
            report.update(verdict="blocked", unresolved=[error])
            report["items"][-1 if role == "coverage-check" else 2].update(status="incorrect",evidence=error)
            save(path, report)
            result = self.cli("pack", ws)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(role, result.stderr)
            artifact.write_bytes(original)

    def test_goals_and_slides_only_have_distinct_scope(self):
        ws = self.example()
        scope = json.loads((ws / "scope.json").read_bytes())
        scope["sources"] = [s for s in scope["sources"] if s["kind"] == "slides"]
        for target in scope["targets"]:
            target["refs"] = [r for r in target["refs"] if r["source"] == "slides"]
        save(ws / "scope.json", scope)
        self.assertEqual(maxflow.lesson(ws)["basis"], "slides")
        (ws / "inputs/note.md").write_text("PRIVATE-STYLE-MARKER")
        scope["sources"] = [{"id":"own","kind":"personal-note","file":"note.md"}]
        for target in scope["targets"]:
            target["refs"] = []
        scope["course"] = "My elective"
        save(ws / "scope.json", scope)
        self.report_fixtures(ws)
        with ZipFile(maxflow.pack(ws)) as archive:
            self.assertEqual(json.loads(archive.read("manifest.json"))["basis"], "learner-goals")
            self.assertNotIn(b"PRIVATE-STYLE-MARKER", b"".join(archive.read(x) for x in archive.namelist()))

    def test_source_paths_anchors_and_answer_ids_validated(self):
        ws = self.example()
        scope = json.loads((ws / "scope.json").read_bytes())
        scope["sources"][0]["file"] = "../TEACHER.md"
        save(ws / "scope.json", scope)
        self.assertNotEqual(self.cli("request", ws, "coverage-check").returncode, 0)
        shutil.copyfile(ROOT / "examples/probability/scope.json", ws / "scope.json")
        with (ws / "PRACTICE.md").open("a", encoding="utf-8") as handle:
            handle.write("\n## Q3 Extra problem\n")
        self.assertIn("Q IDs must match", self.cli("request", ws, "coverage-check").stderr)

    def test_original_demonstration_arithmetic(self):
        # Independent finite enumeration specific to the teaching example.
        blue, star, green = {1, 2, 3}, {1, 3, 4, 5}, set()
        def conditioned(event, given):
            return Fraction(len(event & given), len(given)) if given else None
        self.assertEqual(conditioned(star, blue), Fraction(2,3))
        self.assertEqual(conditioned(blue, star), Fraction(1,2))
        self.assertIsNone(conditioned(star, green))
        files = ROOT / "examples/probability"
        self.assertIn("2/3", (files / "TEACHER.md").read_text(encoding="utf-8"))
        self.assertIn("2/4 = 1/2", (files / "ANSWERS.md").read_text(encoding="utf-8"))
        self.assertIn("undefined", (files / "ANSWERS.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

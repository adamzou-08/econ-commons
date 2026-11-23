import json
from zipfile import ZipFile

from tests._support import TemporaryTestCase, cli, example, report_fixtures, save
from tutormax.pack import pack
from tutormax.portable import digest
from tutormax.workspace import lesson


class PackTest(TemporaryTestCase):
    def test_release_reads_verified_bytes_only(self):
        ws = example(self.temp)
        (ws / "inputs/personal-only.txt").write_text("PRIVATE-SENTINEL", encoding="utf-8")
        (ws / "extra.md").write_text("not deliverable", encoding="utf-8")
        report_fixtures(ws)
        self.assertEqual(cli("check", ws).returncode, 0)
        path = pack(ws)
        self.assertEqual(path, pack(ws))
        with ZipFile(path) as archive:
            self.assertEqual(set(archive.namelist()), {"TEACHER.md","PRACTICE.md","ANSWERS.md","COVERAGE.md","manifest.json"})
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["basis"], "syllabus+slides")
            for name, checksum in manifest["sha256"].items():
                self.assertEqual(digest(archive.read(name)), checksum)
        self.assertNotIn(b"PRIVATE-SENTINEL", path.read_bytes())

    def test_any_reviewed_input_or_lesson_edit_expires_both(self):
        ws = example(self.temp)
        report_fixtures(ws)
        for rel in ["scope.json", "inputs/outline.md", "inputs/slides.md", "TEACHER.md",
                    "PRACTICE.md", "ANSWERS.md", "pedagogy.md"]:
            p = ws / rel
            original = p.read_bytes()
            p.write_bytes(original + b"\n")
            with self.subTest(rel=rel):
                result = cli("pack", ws)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("coverage-check: stale", result.stderr)
                self.assertIn("math-check: stale", result.stderr)
            p.write_bytes(original)

    def test_goals_and_slides_only_have_distinct_scope(self):
        ws = example(self.temp)
        scope = json.loads((ws / "scope.json").read_bytes())
        scope["sources"] = [s for s in scope["sources"] if s["kind"] == "slides"]
        for target in scope["targets"]:
            target["refs"] = [r for r in target["refs"] if r["source"] == "slides"]
        save(ws / "scope.json", scope)
        self.assertEqual(lesson(ws)["basis"], "slides")
        (ws / "inputs/note.md").write_text("PRIVATE-STYLE-MARKER", encoding="utf-8")
        scope["sources"] = [{"id":"own","kind":"personal-note","file":"note.md"}]
        for target in scope["targets"]:
            target["refs"] = []
        scope["course"] = "My elective"
        save(ws / "scope.json", scope)
        report_fixtures(ws)
        with ZipFile(pack(ws)) as archive:
            self.assertEqual(json.loads(archive.read("manifest.json"))["basis"], "learner-goals")
            self.assertNotIn(b"PRIVATE-STYLE-MARKER", b"".join(archive.read(x) for x in archive.namelist()))

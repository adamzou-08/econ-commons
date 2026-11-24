import json
from zipfile import ZipFile

from tests._support import TemporaryTestCase, cli, example, report_fixtures, save
from tutormax.course import select_pack
from tutormax.pack import pack
from tutormax.portable import digest
from tutormax.workspace import confirm_scope, lesson


class PackTest(TemporaryTestCase):
    def test_release_reads_verified_bytes_only(self):
        ws = example(self.temp)
        (ws / "inputs/personal-only.txt").write_text("PRIVATE-SENTINEL", encoding="utf-8")
        (ws / "extra.md").write_text("not deliverable", encoding="utf-8")
        report_fixtures(ws)
        self.assertEqual(cli("check", ws).returncode, 0)
        path = pack(select_pack(ws))
        self.assertEqual(path, pack(select_pack(ws)))
        with ZipFile(path) as archive:
            self.assertEqual(set(archive.namelist()) - {"TEACHING_SKILL.md"}, {"TEACHER.md", "PRACTICE.md", "ANSWERS.md", "COVERAGE.md", "manifest.json", "START.md", "REPORT_FORMAT.md"})
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["basis"], "syllabus+slides")
            for name, checksum in manifest["sha256"].items():
                self.assertEqual(digest(archive.read(name)), checksum)
        self.assertNotIn(b"PRIVATE-SENTINEL", path.read_bytes())

    def test_any_reviewed_input_or_lesson_edit_expires_both(self):
        ws = example(self.temp)
        report_fixtures(ws)
        directory = ws / "packs/01"
        scope_path = directory / "scope.json"
        confirmed = scope_path.read_bytes()
        for rel in ["scope.json", "inputs/syllabus/outline.md", "inputs/slides/slides.md", "TEACHER.md",
                    "PRACTICE.md", "ANSWERS.md", "pedagogy/TEACHING_SKILL.md"]:
            p = (ws if "/" in rel else directory) / rel
            original = p.read_bytes()
            p.write_bytes(original + b"\n")
            with self.subTest(rel=rel):
                if rel.startswith("inputs/"):
                    blocked = cli("pack", ws)
                    self.assertNotEqual(blocked.returncode, 0)
                    self.assertIn("confirm-scope", blocked.stderr)
                    confirm_scope(select_pack(ws))
                result = cli("pack", ws)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("coverage-check: stale", result.stderr)
                self.assertIn("math-check: stale", result.stderr)
            p.write_bytes(original)
            scope_path.write_bytes(confirmed)

    def test_goals_and_slides_only_have_distinct_scope(self):
        ws = example(self.temp)
        scope = json.loads((ws / "packs/01/scope.json").read_bytes())
        scope["sources"] = ["slides"]
        for target in scope["targets"]:
            target["refs"] = [r for r in target["refs"] if r["source"] == "slides"]
        save(ws / "packs/01/scope.json", scope)
        confirm_scope(select_pack(ws))
        self.assertEqual(lesson(select_pack(ws))["basis"], "slides")
        (ws / "inputs/note.md").write_text("PRIVATE-STYLE-MARKER", encoding="utf-8")
        course = json.loads((ws / "course.json").read_bytes())
        course["sources"].append({"id": "own", "kind": "personal-note", "file": "note.md"})
        course["course"] = "My elective"
        save(ws / "course.json", course)
        scope["sources"] = ["own"]
        for target in scope["targets"]:
            target["refs"] = []
        save(ws / "packs/01/scope.json", scope)
        confirm_scope(select_pack(ws))
        report_fixtures(ws)
        with ZipFile(pack(select_pack(ws))) as archive:
            self.assertEqual(json.loads(archive.read("manifest.json"))["basis"], "learner-goals")
            self.assertNotIn(b"PRIVATE-STYLE-MARKER", b"".join(archive.read(x) for x in archive.namelist()))

import json
import os
from unittest.mock import patch
from zipfile import ZipFile

from tests._support import TemporaryTestCase, cli, copy_max_sources, report_fixtures, save, start_pack
from tutormax.course import init, select_pack
from tutormax.materials import scan
from tutormax.pack import pack
from tutormax.progress import current_export
from tutormax.supplements import add, load, remove
from tutormax.workspace import lesson


class MaterialsTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.home = self.temp / "course"
        init(self.home, "Algebra", "author")

    def test_folders_explain_themselves_and_scan_registers_by_folder(self):
        for folder in ("syllabus", "slides", "references"):
            text = (self.home / "inputs" / folder / "README.md").read_text(encoding="utf-8")
            self.assertIn("不会上传", text)
            self.assertIn("never uploaded", text)
        report = scan(self.home)
        self.assertFalse(report["has_syllabus"])
        (self.home / "inputs/syllabus/spec.pdf").write_bytes(b"%PDF-1.4 /Encrypt 1 0 R")
        (self.home / "inputs/slides/week 1.pptx").write_bytes(b"slides")
        (self.home / "inputs/slides/.DS_Store").write_bytes(b"x")
        (self.home / "inputs/references/old").mkdir()
        (self.home / "inputs/references/old/paper.txt").write_bytes(b"")
        (self.home / "inputs/references/notes.xyz").write_bytes(b"?")
        try:
            (self.home / "inputs/slides/link.pdf").symlink_to(self.home / "inputs/slides/week 1.pptx")
        except OSError:
            pass
        report = scan(self.home)
        rows = {row["file"]: row for row in report["files"]}
        self.assertEqual(set(rows), {"syllabus/spec.pdf", "slides/week 1.pptx", "references/old/paper.txt", "references/notes.xyz"})
        self.assertEqual((rows["syllabus/spec.pdf"]["id"], rows["syllabus/spec.pdf"]["problem"]), ("S1", "encrypted"))
        self.assertEqual((rows["slides/week 1.pptx"]["id"], rows["slides/week 1.pptx"]["kind"]), ("L1", "slides"))
        self.assertEqual(rows["references/old/paper.txt"]["problem"], "empty")
        self.assertEqual(rows["references/notes.xyz"]["problem"], "unknown type")
        self.assertTrue(report["has_syllabus"])
        (self.home / "inputs/slides/week 1.pptx").unlink()
        (self.home / "inputs/slides/week 2.pdf").write_bytes(b"%PDF-1.4")
        again = scan(self.home)
        self.assertEqual([row["id"] for row in again["missing"]], ["L1"])
        self.assertEqual({row["file"]: row["id"] for row in again["files"]}["slides/week 2.pdf"], "L2")
        course = json.loads((self.home / "course.json").read_bytes())
        self.assertIn("slides/week 1.pptx", [row["file"] for row in course["sources"]])  # kept, not deleted

    def test_add_files_handed_over_in_chat(self):
        outside = self.temp / "from the learner"
        outside.mkdir()
        files = {"Module spec 2026.pdf": b"%PDF spec", "Lecture 3.pptx": b"slides", "Textbook ch2.pdf": b"%PDF book",
                 "notes.txt": b"my notes"}
        for name, data in files.items():
            (outside / name).write_bytes(data)
        result = cli("materials", self.home, "add", *(outside / n for n in list(files)[:3]))
        self.assertEqual(result.returncode, 0, result.stderr)
        course = json.loads((self.home / "course.json").read_bytes())
        kinds = {row["file"]: row["kind"] for row in course["sources"]}
        self.assertEqual(kinds, {"syllabus/Module spec 2026.pdf": "syllabus", "slides/Lecture 3.pptx": "slides",
                                 "references/Textbook ch2.pdf": "reference"})
        self.assertIn("Module spec 2026.pdf", result.stdout)
        self.assertEqual(cli("materials", self.home, "add", outside / "notes.txt", "--kind", "syllabus").returncode, 0)
        self.assertTrue((self.home / "inputs/syllabus/notes.txt").is_file())
        (outside / "Lecture 3.pptx").write_bytes(b"new version")
        cli("materials", self.home, "add", outside / "Lecture 3.pptx")
        self.assertEqual(len(list((self.home / "inputs/slides").glob("Lecture 3*.pptx"))), 2)
        for bad in (outside / "missing.pdf", outside):
            failed = cli("materials", self.home, "add", bad)
            self.assertEqual(failed.returncode, 1)
            self.assertNotIn("Traceback", failed.stderr)
        try:
            (outside / "link.pdf").symlink_to(outside / "Textbook ch2.pdf")
        except OSError:
            return
        self.assertEqual(cli("materials", self.home, "add", outside / "link.pdf").returncode, 1)

    def test_supplements_register_https_links_once(self):
        item = add(self.home, "MIT OCW 18.01", "https://ocw.mit.edu/courses/18-01", license="CC BY-NC-SA")
        self.assertEqual(item["id"], "W1")
        self.assertIsNone(add(self.home, "Same link", "https://ocw.mit.edu/courses/18-01"))
        for url in ("http://example.com", "ftp://x", "https://a b", "https://" + "a" * 600):
            with self.assertRaises(ValueError):
                add(self.home, "Bad", url)
        remove(self.home, "W1")
        self.assertEqual(load(self.home)[1]["items"], [])
        (self.home / "supplements.json").write_bytes(b"{")
        result = cli("supplement", self.home, "list")
        self.assertEqual(result.returncode, 1)
        self.assertEqual((self.home / "supplements.json").read_bytes(), b"{")

    def test_other_and_mathematica_choices(self):
        with patch("tutormax.doctor.shutil.which", side_effect=lambda name: "/x/" + name if name == "wolframscript" else None):
            result = cli("tools", "--workspace", self.home, "--choose", 'mathematica,other:"Desmos"', "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        tools = json.loads((self.home / "course.json").read_bytes())["tools"]
        self.assertEqual((tools["choices"], tools["other"]), (["mathematica"], ["Desmos"]))
        self.assertIn("mathematica", tools["available"])
        self.assertNotEqual(cli("tools", "--workspace", self.home, "--choose", "other:" + "x" * 61).returncode, 0)


class ChatPackTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        marker = patch.dict(os.environ, {"CODEX_THREAD_ID": "test-author"})
        marker.start()
        self.addCleanup(marker.stop)
        self.home = self.temp / "course"
        init(self.home, "Algebra", "author")

    def build(self, language):
        path = start_pack(self.home, language=language)
        (self.home / "inputs/syllabus/outline.md").write_bytes(b"PRIVATE-COURSE-SENTINEL outline\n")
        (self.home / "pedagogy/TEACHING_SKILL.md").write_bytes(b"# My style\n")
        scope = json.loads((path / "scope.json").read_bytes())
        source = json.loads((self.home / "course.json").read_bytes())["sources"][0]["id"]
        scope.update(sources=[source], targets=[dict(id="T1", label="Square", refs=[dict(source=source, at="1")])])
        save(path / "scope.json", scope)
        cli("confirm-scope", self.home)
        for name, text in (("TEACHER.md", "## U1 Square\n"), ("PRACTICE.md", "## Q1\n"), ("ANSWERS.md", "## Q1\n")):
            (path / name).write_text(text, encoding="utf-8")
        (path / "media/videos/s/480p15/partial_movie_files").mkdir(parents=True)
        (path / "media/videos/s/480p15/Shift.mp4").write_bytes(b"video")
        (path / "media/videos/s/480p15/partial_movie_files/part.mp4").write_bytes(b"part")
        report_fixtures(self.home)
        return path

    def test_zip_teaches_in_chat_and_never_carries_course_files(self):
        path = self.build("en")
        archive_path = pack(self.home)
        data = archive_path.read_bytes()
        self.assertNotIn(b"PRIVATE-COURSE-SENTINEL", data)
        with ZipFile(archive_path) as archive:
            names = set(archive.namelist())
            self.assertTrue({"START.md", "REPORT_FORMAT.md", "TEACHING_SKILL.md", "media/videos/s/480p15/Shift.mp4"} <= names)
            self.assertFalse(any("partial_movie_files" in name or name.startswith(("inputs/", "learner/")) for name in names))
            self.assertIn("Teach in English", archive.read("START.md").decode())
            report = archive.read("REPORT_FORMAT.md").decode()
            self.assertIn("```max-report", report)
            example = json.loads(report.split("```max-report\n", 1)[1].split("\n```", 1)[0])
            self.assertEqual((example["format"], example["pack"], example["language"]), ("max-report/1", "01", "en"))
        bundle = lesson(select_pack(self.home))
        self.assertTrue(current_export(path, bundle))

    def test_chinese_start_prompt(self):
        self.build("zh")
        with ZipFile(pack(self.home)) as archive:
            start = archive.read("START.md").decode()
            self.assertIn("用中文讲解", start)
            self.assertIn("max-report", start)
            self.assertNotIn("本周", start)

    def test_old_zip_without_chat_files_still_counts(self):
        path = self.build("en")
        with ZipFile(pack(self.home)) as archive:
            kept = {name: archive.read(name) for name in ("TEACHER.md", "PRACTICE.md", "ANSWERS.md", "COVERAGE.md")}
            manifest = json.loads(archive.read("manifest.json"))
        for old in path.glob("exports/*.zip"):
            old.unlink()
        manifest["sha256"] = {name: manifest["sha256"][name] for name in kept}
        with ZipFile(path / "exports/old.zip", "w") as archive:
            for name, content in kept.items():
                archive.writestr(name, content)
            archive.writestr("manifest.json", json.dumps(manifest))
        self.assertTrue(current_export(path, lesson(select_pack(self.home))))


class AnimatorRoleTest(TemporaryTestCase):
    def test_sync_generates_a_writable_animator_and_read_only_reviewers(self):
        copy_max_sources(self.temp)
        self.assertEqual(cli("sync", cwd=self.temp).returncode, 0)
        claude = (self.temp / ".claude/agents/animator.md").read_text(encoding="utf-8")
        self.assertIn("tools: Read, Glob, Grep, Write, Edit, Bash", claude)
        self.assertIn('sandbox_mode = "workspace-write"', (self.temp / ".codex/agents/animator.toml").read_text(encoding="utf-8"))
        for role in ("coverage-check", "math-check"):
            self.assertIn("tools: Read, Glob, Grep\n", (self.temp / f".claude/agents/{role}.md").read_text(encoding="utf-8"))
        role = self.temp / "tutormax/agents/math-check.md"
        role.write_text(role.read_text(encoding="utf-8").replace("read_only: true", "read_only: false"), encoding="utf-8")
        self.assertNotEqual(cli("sync", cwd=self.temp).returncode, 0)

import json
import os
import shlex
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from tests._support import ROOT, TemporaryTestCase, cli, register, report_fixtures, save
from tutormax.course import DOCUMENTS, OPTIONAL, STYLE, init, new_pack, setup
from tutormax.guide import next_step
from tutormax.pedagogy import SECTIONS
from tutormax.portable import digest, write_atomic


class CourseFlowTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        marker = patch.dict(os.environ, {"CODEX_THREAD_ID": "test-author"})
        marker.start()
        self.addCleanup(marker.stop)
        self.home = self.temp / "a course"

    def run_ok(self, *args):
        result = cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def state(self, step, number, *, pack=None, sub=None):
        state = next_step(ROOT, ROOT, self.home, pack_id=pack)
        self.assertEqual(state["current"], dict(id=step, n=number, sub=sub, status="current"))
        return state

    def outline(self):
        (self.home / "inputs/syllabus/spec.md").write_bytes(b"Original outline\n")
        register(self.home, dict(id="S", kind="syllabus", file="syllabus/spec.md"))

    def test_all_eight_setup_steps_and_validation(self):
        with patch.dict(os.environ, {"PATH": "", "CODEX_THREAD_ID": ""}):
            self.state("environment", 1)
            self.assertIn("environment", cli("new-pack", self.home, "--language", "zh").stderr)
        self.state("course", 2)
        self.assertIn("course", cli("new-pack", self.home, "--language", "zh").stderr)
        self.run_ok("init", self.home, "--course", "Algebra", "--author-session", "writer")
        self.state("materials", 3)
        self.assertIn("materials", cli("new-pack", self.home, "--language", "zh").stderr)
        self.outline()
        self.state("cadence", 4)
        self.assertIn("cadence", cli("new-pack", self.home, "--language", "zh").stderr)
        original = (self.home / "course.json").read_bytes()
        for args in (("--done", "style"), ("--done", "tools"), ("--skip", "course"), ("--done", "cadence"),
                     ("--exam-date", "2027-02-29"), ("--exam-date", "20270610"), ("--skip", "learner", "--done", "learner")):
            self.assertNotEqual(cli("setup", self.home, *args).returncode, 0)
            self.assertEqual((self.home / "course.json").read_bytes(), original)
        self.run_ok("setup", self.home, "--cadence", "weekly", "--exam-date", "2027-06-10")
        self.state("style", 5)
        self.run_ok("pedagogy", self.home, "--template")
        text = "\n".join(f"## {i} {zh}\nA learner preference." for i, (zh, _, _) in enumerate(SECTIONS, 1))
        (self.home / STYLE).write_bytes(text.encode())
        self.run_ok("pedagogy", self.home, "--confirm")
        self.state("tools", 6)
        self.run_ok("tools", "--workspace", self.home, "--none")
        self.state("supplements", 7)
        self.run_ok("setup", self.home, "--done", "supplements")
        self.state("learner", 8)
        self.run_ok("setup", self.home, "--done", "learner")
        result = self.state("pack_new", 1)
        self.assertEqual(set(result["setup"].values()), {"done"})
        self.assertTrue((self.home / "learner").is_dir())
        self.assertEqual(result["cadence"], {"mode": "weekly", "exam_date": "2027-06-10"})
        self.assertEqual(result["tools"]["choices"], [])
        self.assertIn("这次是第 1 包：把这一周的课件拖进对话框", result["you_do"]["zh"])
        self.assertIn("第 01 包 ·", self.run_ok("next", self.home, "--lang", "zh"))

        (self.home / STYLE).write_bytes((text + "\nEdited style.").encode())
        self.assertEqual(self.state("style", 5)["pedagogy"]["status"], "changed")
        # Only the first four wizard steps are required to create a pack.
        self.run_ok("new-pack", self.home, "--language", "zh", "--label", "First lesson")
        self.assertEqual(self.state("style", 5)["pack_id"], "01")

    def test_removed_options_and_course_init_contract(self):
        for options in (("--language", "en", "--course", "Algebra"), ("--continue-from", "previous")):
            result = cli("init", self.home, "--author-session", "author", *options)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("new-pack", result.stderr)
            self.assertFalse(self.home.exists())
        for options in (("--course", "Algebra", "--from-pack", "econ0010", "--author-session", "author"),
                        ("--course", "Algebra"), ("--author-session", "author")):
            self.assertEqual(cli("init", self.home, *options).returncode, 2)
            self.assertFalse(self.home.exists())
        init(self.home, "Algebra", "author")
        settings = json.loads((self.home / "course.json").read_bytes())
        self.assertEqual(settings, dict(schema=1, course="Algebra", route="own", author_session="author",
                                        sources=[], setup={}, cadence={}, tools={}, migrated_from=None))
        for name in ("inputs/syllabus", "inputs/slides", "inputs/references", "pedagogy", "packs"):
            self.assertTrue((self.home / name).is_dir())
        for name in (*DOCUMENTS, "scope.json", "progress.json"):
            self.assertFalse((self.home / name).exists())

    def test_skip_all_and_export_two_independent_packs(self):
        init(self.home, None, "author", from_pack="econ0010")
        self.outline()
        self.run_ok("setup", self.home, "--cadence", "topic")
        for key in OPTIONAL:
            self.run_ok("setup", self.home, "--skip", key)
        initial = self.state("pack_new", 1)
        self.assertEqual([row["id"] for row in initial["steps"] if row["status"] == "skipped"], list(OPTIONAL))
        first = None
        for number, lang in (("01", "zh"), ("02", "en")):
            source = f"Deck{number}"
            filename = f"slides/deck{number}.md"
            (self.home / "inputs" / filename).write_bytes(number.encode())
            register(self.home, dict(id=source, kind="slides", file=filename))
            directory = Path(self.run_ok("new-pack", self.home, "--language", lang, "--label", "Lesson " + number).strip())
            self.assertEqual(directory, self.home / "packs" / number)
            path = directory / "scope.json"
            scope = json.loads(path.read_bytes())
            self.assertEqual(scope, dict(schema=1, language=lang, label="Lesson " + number,
                                         confirmed=False, sources=[], targets=[],
                                         pedagogy_version=digest((self.home / STYLE).read_bytes())))
            for name in DOCUMENTS:
                self.assertEqual((directory / name).read_bytes(), b"")
            state = self.state("pack_scope", 2)
            self.assertEqual((state["pack_id"], state["route"], state["pack"]), (number, initial["route"], initial["pack"]))
            refs = [dict(source=key, at="1") for key in ("S", source)]
            scope.update(sources=["S", source], targets=[dict(id="T1", label="Explain page 1", refs=refs)])
            save(path, scope)
            self.run_ok("confirm-scope", self.home)
            self.state("pack_lesson", 3, sub="write_lesson")
            for name, anchor in zip(DOCUMENTS, ("U1", "Q1", "Q1")):
                (directory / name).write_bytes(f"## {anchor} Lesson {number}\n".encode())
            self.state("pack_lesson", 3, sub="request_reviews")
            report_fixtures(self.home)
            self.state("pack_export", 4)
            archive = Path(self.run_ok("pack", self.home).strip())
            self.state("pack_teach", 5)
            if number == "01":
                first = (archive, archive.read_bytes())
                pending_command = self.run_ok("request", self.home, "coverage-check", "--codex-command")
        dispatch = shlex.split(pending_command.partition(" | ")[0])
        prompt = self.run_ok(*dispatch[dispatch.index("request"):])
        self.assertEqual(json.loads(prompt.split("\n\n", 1)[1])["pack_id"], "01")

        (self.home / "inputs/slides/deck02.md").write_bytes(b"Changed deck\n")
        stale = next_step(ROOT, ROOT, self.home)
        self.assertEqual(stale["current"]["id"], "pack_scope")
        self.assertEqual(stale["current"]["status"], "stale")
        self.assertEqual(stale["changed"], ["inputs/slides/deck02.md"])
        self.assertIn("confirm-scope", cli("pack", self.home).stderr)
        self.state("pack_teach", 5, pack="01")
        self.assertTrue(self.run_ok("check", self.home, "--pack", "01").startswith("PASS syllabus+slides"))
        self.assertEqual(first[0].read_bytes(), first[1])
        self.run_ok("record", self.home, "--pack", "01", "--unit", "U1", "--item", "Q1", "--kind", "attempt",
                    "--result", "correct", "--first-try", "--note", "Synthetic response")
        self.assertEqual(json.loads(self.run_ok("progress", self.home, "--pack", "01", "--json"))["counts"]["mastered"], 1)
        self.assertEqual(json.loads(self.run_ok("progress", self.home, "--json"))["counts"]["untouched"], 1)

        (self.home / "inputs/syllabus/spec.md").write_bytes(b"Revised shared outline\n")
        for number in ("01", "02"):
            self.assertIn("confirm-scope", cli("check", self.home, "--pack", number).stderr)
        self.assertEqual(first[0].read_bytes(), first[1])

    def test_new_pack_is_numbered_numerically_and_concurrent_saves_are_preserved(self):
        init(self.home, "Algebra", "author")
        self.outline()
        self.run_ok("setup", self.home, "--cadence", "topic")
        (self.home / "packs/99").mkdir()
        calls = [("new-pack", self.home, "--language", "en"), ("new-pack", self.home, "--language", "zh"),
                 ("setup", self.home, "--exam-date", "2027-06-01"), ("tools", "--workspace", self.home, "--none")]
        with ThreadPoolExecutor(max_workers=len(calls)) as pool:
            for result in pool.map(lambda args: cli(*args), calls):
                self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(path.name for path in (self.home / "packs").iterdir()), {"99", "100", "101"})
        state = self.state("style", 5)
        self.assertEqual(state["pack_id"], "101")
        self.assertEqual(state["tools"]["choices"], [])
        self.assertEqual(state["cadence"]["exam_date"], "2027-06-01")

    def test_incomplete_import_blocks_both_guide_and_new_pack(self):
        init(self.home, None, "author", from_pack="econ0010")
        self.outline()
        self.run_ok("setup", self.home, "--cadence", "topic")
        (self.home / "pack.json").unlink()
        self.assertIn("pack.json", self.state("course", 2)["missing"][0]["en"])
        reply = cli("new-pack", self.home, "--language", "en")
        self.assertNotEqual(reply.returncode, 0)
        self.assertIn("pack.json", reply.stderr)
        self.assertEqual(list((self.home / "packs").iterdir()), [])

    def test_failed_init_or_new_pack_discards_staged_files(self):
        def fail_save(path, data):
            if path.name in ("course.json", "PRACTICE.md"):
                raise OSError("staging failed")
            write_atomic(path, data)

        with patch("tutormax.course.write_atomic", side_effect=fail_save):
            with self.assertRaisesRegex(OSError, "staging failed"):
                init(self.home, "Practice", "author")
        self.assertEqual(list(self.temp.iterdir()), [])
        init(self.home, "Practice", "author")
        self.outline()
        setup(self.home, cadence="topic")
        first = new_pack(self.home, "en")
        before = (first / "scope.json").read_bytes()
        with patch("tutormax.course.write_atomic", side_effect=fail_save):
            with self.assertRaisesRegex(OSError, "staging failed"):
                new_pack(self.home, "zh")
        self.assertEqual(list((self.home / "packs").iterdir()), [first])
        self.assertEqual((first / "scope.json").read_bytes(), before)
        self.assertEqual(new_pack(self.home, "zh").name, "02")

    def test_failed_setup_leaves_settings_and_learner_folder_consistent(self):
        init(self.home, "Algebra", "author")
        path = self.home / "course.json"
        before = path.read_bytes()
        with patch("tutormax.course.write_atomic", side_effect=OSError("simulated failure")):
            with self.assertRaisesRegex(OSError, "simulated failure"):
                setup(self.home, done="learner")
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse((self.home / "learner").exists())
        for data in (b"{", b"[]", b"null", b'{"mode": Infinity}', b"[" * 2000 + b"]" * 2000):
            path.write_bytes(data)
            for action in (("setup", self.home, "--done", "learner"), ("new-pack", self.home, "--language", "zh"),
                           ("tools", "--workspace", self.home, "--none"), ("pedagogy", self.home, "--template")):
                failed = cli(*action)
                self.assertEqual(failed.returncode, 1)
                self.assertIn("course.json", failed.stderr)
                self.assertNotIn("Traceback", failed.stderr)
            self.assertEqual(path.read_bytes(), data)
            self.assertFalse((self.home / STYLE).exists())
            self.assertFalse((self.home / "learner").exists())
            self.assertEqual(list((self.home / "packs").iterdir()), [])

    def test_pack_paths_and_symlinks_cannot_escape_the_course(self):
        self.run_ok("demo", self.home)
        for invalid in ("../01", "packs/01", r"..\01", "C:01", "/01", "00", "001", "1"):
            with self.subTest(invalid=invalid):
                for action in ("confirm-scope", "check", "pack", "progress"):
                    result = cli(action, self.home, "--pack", invalid)
                    self.assertNotEqual(result.returncode, 0)
        outside = self.temp / "outside"
        outside.mkdir()
        path = self.home / "packs/02"
        try:
            path.symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("Creating directory symlinks is unavailable")
        for action in (("new-pack", self.home, "--language", "en"), ("request", self.home, "math-check"),
                       ("progress", self.home), ("check", self.home, "--pack", "02")):
            self.assertIn("Symlink", cli(*action).stderr)
        self.assertEqual(list(outside.iterdir()), [])
        path.unlink()
        original = self.home / "inputs/slides/slides.md"
        original.rename(outside / "deck.md")
        original.symlink_to(outside / "deck.md")
        for action in ("confirm-scope", "check", "pack"):
            self.assertIn("Symlink", cli(action, self.home).stderr)

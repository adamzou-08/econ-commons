"""A short route through setup never bypasses a lesson decision or review."""
import json
import os
from unittest.mock import patch

from tests._support import ROOT, TemporaryTestCase, cli, example, report_fixtures
from tutormax.card import render_card
from tutormax.course import OPTIONAL, SettingsError, init, new_pack, read_course, setup
from tutormax.guide import brief_step, next_step
from tutormax.materials import scan
from tutormax.pack import pack
from tutormax.settings import require_recording, set_setting


class QuickStartTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.home = self.temp / "course"
        env = patch.dict(os.environ, {"CODEX_THREAD_ID": "test-session"})
        env.start()
        self.addCleanup(env.stop)

    def state(self):
        return next_step(ROOT, ROOT, self.home)

    def test_cli_stops_for_course_outline_language_and_agreement(self):
        result = cli("init", self.home, "--course", "Maths", "--author-session", "writer", "--quick")
        self.assertEqual(result.returncode, 0, result.stderr)
        step = self.state()
        self.assertEqual(step["current"]["id"], "materials")
        for lang in ("en", "zh"):
            brief = brief_step(step, lang)
            self.assertTrue(brief["quick_start"])
            self.assertEqual(len(brief["card"].splitlines()), 2)
            self.assertNotIn("/8", brief["card"])
        with self.assertRaisesRegex(ValueError, "materials"):
            new_pack(self.home, "en")
        (self.home / "inputs/syllabus/spec.md").write_text("Topic 1", encoding="utf-8")
        scan(self.home)
        self.assertEqual(self.state()["current"]["id"], "pack_new")
        with self.assertRaises(SettingsError):
            new_pack(self.home)
        new_pack(self.home, "en")
        self.assertEqual(self.state()["current"]["id"], "pack_scope")
        with self.assertRaisesRegex(ValueError, "Confirm the scope"):
            pack(self.home)
        self.assertFalse((self.home / "learner").exists())

    def test_ready_made_keeps_style_and_quick_does_not_choose_a_tool(self):
        init(self.home, None, "writer", from_pack="econ0010", quick=True)
        data = read_course(self.home)[1]
        self.assertEqual(data["setup"]["style"], "done")
        self.assertEqual(data["pedagogy_version"], data["pedagogy_confirmed"]["sha256"])
        self.assertEqual(data["tools"], {})
        self.assertNotIn("language_default", data)
        self.assertEqual(self.state()["current"]["id"], "materials")

    def test_quick_fills_unanswered_choices_and_is_repeatable(self):
        init(self.home, "Maths", "writer")
        setup(self.home, cadence="weekly", exam_date="2027-06-01", done="supplements")
        set_setting(self.home, "learner", "on")
        set_setting(self.home, "tools", "sympy")
        before = read_course(self.home)[1]
        self.assertNotIn("quick_start", self.state())
        self.assertEqual(cli("setup", self.home, "--quick").returncode, 0)
        raw, after = read_course(self.home)
        for key in ("cadence", "tools", "changes", "learner"):
            self.assertEqual(before[key], after[key])
        self.assertEqual(after["setup"], dict(before["setup"], style="skipped"))
        setup(self.home, quick=True)
        self.assertEqual(read_course(self.home)[0], raw)
        with self.assertRaises(SettingsError):
            setup(self.home, quick=True, cadence="topic")
        self.assertEqual(read_course(self.home)[0], raw)

    def test_recording_really_is_off_until_turned_on(self):
        init(self.home, "Maths", "writer", quick=True)
        data = read_course(self.home)[1]
        self.assertEqual(data["setup"], dict.fromkeys(OPTIONAL, "skipped"))
        self.assertEqual(data["cadence"], {"mode": "topic"})
        with self.assertRaises(SettingsError):
            require_recording(data)
        setup(self.home, done="learner")
        require_recording(read_course(self.home)[1])
        self.assertTrue((self.home / "learner").is_dir())

    def test_reminder_stays_on_first_export_and_never_restarts_setup(self):
        home = example(self.temp)
        setup(home, quick=True)
        with self.assertRaises(ValueError):
            pack(home)
        report_fixtures(home)
        pack(home)
        first = next_step(ROOT, ROOT, home)
        self.assertEqual(first["current"]["id"], "pack_teach")
        self.assertIn("随时告诉我", render_card(first, "zh"))
        self.assertIn("at any time", render_card(first, "en"))
        self.assertNotIn("随时告诉我", render_card(dict(first, pack_id="02"), "zh"))
        new_pack(home, "zh")
        self.assertEqual(next_step(ROOT, ROOT, home)["current"]["id"], "pack_scope")

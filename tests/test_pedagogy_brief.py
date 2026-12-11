"""Compact planning must not change what gets validated, selected or saved."""
import json
import os
from unittest.mock import patch

from tests._support import TemporaryTestCase, cli, ready_setup, save, start_pack
from tests.test_pedagogy_workflow import document
from tutormax.course import STYLE, init
from tutormax.pedagogy import MANIFEST, confirm
from tutormax.portable import digest


class BriefPlanTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.home = self.temp / "sample"
        init(self.home, "Geometry", "teacher")
        self.sources = self.home / "inputs/pedagogy"
        self.sources.mkdir()

    def brief(self, *args, code=0):
        response = cli("pedagogy", self.home, *args, "--brief")
        self.assertEqual(response.returncode, code, response.stderr or response.stdout)
        return json.loads(response.stdout)

    def test_only_the_next_source_then_only_current_notes(self):
        self.assertEqual(self.brief("--plan")["notes"], [])
        for name in ("a.md", "b.md"):
            (self.sources / name).write_bytes(b"Hidden source preview")
        full = json.loads(cli("pedagogy", self.home, "--plan", "--json").stdout)
        before = (self.home / MANIFEST).read_bytes()
        brief = self.brief("--plan")
        self.assertEqual((self.home / MANIFEST).read_bytes(), before)
        self.assertEqual(brief["distill"], full["distill"])
        for key in ("estimated_tokens", "estimated_chats"):
            self.assertEqual(brief[key], full["plan"][key])
        self.assertNotIn("b.md", str(brief))
        self.assertNotIn("Hidden", str(brief))
        notes = []
        for row in full["plan"]["sources"]:
            self.assertEqual(brief["next_source"], {k: row[k] for k in ("id", "file", "note", "estimated_tokens")})
            self.assertNotIn("notes", brief)
            notes.append(row["note"])
            (self.home / row["note"]).write_bytes(b"Ask why.")
            brief = self.brief("--done-source", row["id"])
        self.assertIsNone(brief["next_source"])
        self.assertEqual(brief["notes"], notes)
        (self.sources / "a.md").unlink()
        self.assertEqual(self.brief("--plan")["notes"], notes[1:])
        (self.home / notes[1]).unlink()
        self.assertEqual(self.brief("--plan")["next_source"]["id"], "02")

    def test_brief_does_not_weaken_checks_or_mutate_on_invalid_options(self):
        self.assertTrue(self.brief("--template", code=1)["error"])
        self.assertFalse((self.home / STYLE).exists())
        source = self.sources / "a.md"
        source.write_bytes(b"Material.")
        todo = self.brief("--plan")["next_source"]
        before = (self.home / MANIFEST).read_bytes()
        self.assertTrue(self.brief("--done-source", "01", code=1)["error"])
        (self.home / todo["note"]).write_bytes(b"Ask why.")
        source.write_bytes(b"Revised.")
        self.assertTrue(self.brief("--done-source", "01", code=1)["error"])
        self.assertEqual((self.home / MANIFEST).read_bytes(), before)

    @patch.dict(os.environ, {"CODEX_THREAD_ID": "test-author"})
    def test_offer_and_refresh_use_the_same_confirmed_digest(self):
        ready_setup(self.home)
        pack = start_pack(self.home)
        old = digest((pack / "TEACHING_SKILL.md").read_bytes())
        data = document()
        (self.home / STYLE).write_bytes(data)
        confirm(self.home, {})
        settings = self.home / "course.json"
        course = json.loads(settings.read_bytes())
        course["pedagogy_confirmed"]["sha256"] = old
        save(settings, course)
        self.assertIn("style_update", json.loads(cli("next", self.home, "--json").stdout))
        result = cli("refresh-style", self.home, "--pack", pack.name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(digest(data)[:8], result.stdout)
        self.assertNotIn(digest(data), result.stdout)
        self.assertEqual(json.loads((pack / "scope.json").read_bytes())["pedagogy_version"], digest(data))
        self.assertNotIn("style_update", json.loads(cli("next", self.home, "--json").stdout))

    def test_placeholder_hints_and_short_notes_warn_without_invalidating_work(self):
        from tutormax.pedagogy import SECTIONS, describe
        data = document("x")
        (self.home / STYLE).write_bytes(data)
        result = cli("pedagogy", self.home, "--confirm", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(result.stdout)["warnings"]), 7)
        self.assertEqual((self.home / STYLE).read_bytes(), data)
        hint = SECTIONS[0][2]
        for text in (hint, *hint.split(" / ")):
            copied = document().replace(b"Ask for a prediction. (1)", text.encode())
            self.assertEqual(len(describe({}, copied)["warnings"]), 1)
        self.assertNotIn("warnings", describe({}, document()))
        self.assertIn("placeholder", cli("pedagogy", self.home, "--status", "--lang", "en").stdout)
        (self.sources / "a.md").write_bytes(b"Explain.")
        row = self.brief("--plan")["next_source"]
        (self.home / row["note"]).write_text("好  的", encoding="utf-8")
        result = self.brief("--done-source", row["id"])
        self.assertEqual(result["distill"], dict(done=1, total=1))
        self.assertEqual(len(result["warnings"]), 1)
        self.assertEqual(result["notes"], [row["note"]])
        self.assertNotIn("warnings", json.loads((self.home / MANIFEST).read_bytes()))

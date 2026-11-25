"""Step cards and the setup panel come from code, identically every time; settings stay editable."""
import json
import os
import re
import shutil
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from tests._support import ROOT, TemporaryTestCase, cli, copy_max_sources, report_fixtures

SNAPSHOTS = ROOT / "tests/snapshots"
UPDATE = os.environ.get("MAX_UPDATE_SNAPSHOTS") == "1"  # MAX_UPDATE_SNAPSHOTS=1 python3 -m unittest … rewrites them


class Repo(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        copy_max_sources(self.temp)
        shutil.copyfile(ROOT / "pyproject.toml", self.temp / "pyproject.toml")
        shutil.copytree(ROOT / "examples", self.temp / "examples")
        self.assertEqual(cli("sync", cwd=self.temp).returncode, 0)
        env = patch.dict(os.environ, {"CLAUDECODE": "1"})
        env.start()
        self.addCleanup(env.stop)

    def run_ok(self, *args):
        result = cli(*args, cwd=self.temp)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def course(self, name="local/alg"):
        self.run_ok("init", name, "--course", "Algebra", "--author-session", "author")
        (self.temp / name / "inputs/syllabus/spec.md").write_bytes(b"1. Factor quadratics\n")
        self.run_ok("materials", name, "--scan")
        self.run_ok("setup", name, "--cadence", "topic")
        self.run_ok("setup", name, "--skip", "style")
        return name

    def panel(self, *args):
        self.run_ok("ui", *args)
        name = (self.temp / args[0] / "setup-panel.html") if args and not args[0].startswith("-") else self.temp / "local/setup-panel.html"
        return name.read_bytes()


class SnapshotTest(Repo):
    def check(self, name, data):
        text = data.decode("utf-8") if isinstance(data, bytes) else data
        text = re.sub(r"data:image/webp;base64,[A-Za-z0-9+/=]+", "data:image/webp;base64,<image>", text)
        text = text.replace(self.temp.as_posix(), "<repo>")
        path = SNAPSHOTS / name
        if UPDATE or not path.exists():
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.assertEqual(text, path.read_text(encoding="utf-8"), f"{name} changed; rerun with MAX_UPDATE_SNAPSHOTS=1 if intended")

    def states(self):
        yield "fresh", ()
        name = self.course()
        yield "midsetup", (name,)
        for step in ("tools", "supplements", "learner"):
            self.run_ok("setup", name, "--skip", step)
        self.run_ok("new-pack", name, "--language", "zh", "--label", "Factoring")
        yield "pack", (name,)
        shutil.copytree(self.temp / "examples/probability", self.temp / "local/old")
        yield "migrate", ("local/old",)

    def test_cards_and_panels_match_snapshots_and_repeat_byte_for_byte(self):
        for state, args in self.states():
            with self.subTest(state=state):
                for lang in ("zh", "en"):
                    card = self.run_ok("next", "--card", "--lang", lang, *args)
                    self.assertEqual(card, self.run_ok("next", "--card", "--lang", lang, *args))
                    self.check(f"{state}.card.{lang}.txt", card)
                first = self.panel(*args, "--lang", "zh")
                self.assertEqual(first, self.panel(*args, "--lang", "zh"))
                self.check(f"{state}.panel.zh.html", first)

    def test_learner_never_sees_commands_paths_or_shell(self):
        mechanics = re.compile(r"tutormax|inputs/|local/|packs/|course\.json|scope\.json|python|\.md\b|\.json\b|--\w|`|\$ |\|\s*\w+ ")
        for state, args in self.states():
            for lang in ("zh", "en"):
                with self.subTest(state=state, lang=lang):
                    card = self.run_ok("next", "--card", "--lang", lang, *args)
                    self.assertIsNone(mechanics.search(card), card)
                    html = self.panel(*args, "--lang", lang).decode("utf-8")
                    visible = re.sub(r"<style>.*?</style>|<[^>]+>", " ", html, flags=re.S)
                    self.assertIsNone(mechanics.search(visible), mechanics.search(visible))

    def test_panel_uses_the_bundled_template_and_no_network(self):
        html = self.panel("--lang", "en").decode("utf-8")
        self.assertEqual(re.findall(r'(?:src|href)="https?:', html), [])
        self.assertTrue((ROOT / "tutormax/templates/panel.html").is_file())
        self.assertNotRegex(html, r"\b20\d\d-\d\d-\d\dT\d\d:")  # no timestamps


class SettingsTest(Repo):
    def test_every_setting_can_change_with_validation_and_a_record(self):
        name = self.course()
        good = [("cadence", "weekly"), ("exam_date", "2027-06-10"), ("exam_date", "none"), ("language_default", "en"),
                ("tools", 'sympy,other:MATLAB'), ("tools", "none"), ("learner", "on"), ("learner", "off"),
                ("animator", "on"), ("style", "skip")]
        for key, value in good:
            with self.subTest(key=key, value=value):
                self.run_ok("settings", name, "set", key, value)
        course = json.loads((self.temp / name / "course.json").read_bytes())
        self.assertEqual(course["cadence"]["mode"], "weekly")
        self.assertEqual([change["key"] for change in course["changes"]], [key for key, _ in good])
        for key, value in (("cadence", "monthly"), ("exam_date", "June"), ("language_default", "fr"),
                           ("tools", "photoshop"), ("learner", "maybe"), ("unknown", "x")):
            with self.subTest(bad=key):
                result = cli("settings", name, "set", key, value, cwd=self.temp)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("BLOCKED", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
        self.assertIn("weekly", self.run_ok("settings", name, "show", "--json"))

    def test_hand_edits_are_checked_in_plain_words(self):
        name = self.course()
        path = self.temp / name / "course.json"
        course = json.loads(path.read_bytes())
        course["cadence"]["mode"] = "daily"
        path.write_bytes(json.dumps(course).encode())
        card = self.run_ok("next", "--card", "--lang", "en", name)
        self.assertIn("Check the course settings file", card)  # plain words for the learner
        state = json.loads(self.run_ok("next", "--json", name))
        self.assertIn("cadence.mode", " ".join(item["en"] for item in state["missing"]))  # detail for the AI
        path.write_bytes(b"[]")
        result = cli("settings", name, "show", cwd=self.temp)
        self.assertEqual(result.returncode, 1)
        self.assertIn("course.json", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_default_language_and_preferences_reach_the_next_pack(self):
        name = self.course()
        for step in ("tools", "supplements", "learner"):
            self.run_ok("setup", name, "--skip", step)
        self.run_ok("settings", name, "set", "language_default", "en")
        self.run_ok("settings", name, "note", "Go slowly and draw more graphs")
        self.run_ok("new-pack", name)
        pack = self.temp / name / "packs/01"
        self.assertEqual(json.loads((pack / "scope.json").read_bytes())["language"], "en")
        state = json.loads(self.run_ok("next", "--json", name))
        self.assertIn("draw more graphs", state["preferences"])
        scope = json.loads((pack / "scope.json").read_bytes())
        source = json.loads((self.temp / name / "course.json").read_bytes())["sources"][0]["id"]
        scope.update(sources=[source], targets=[dict(id="T1", label="Factor", refs=[dict(source=source, at="1")])])
        (pack / "scope.json").write_text(json.dumps(scope), encoding="utf-8")
        self.run_ok("confirm-scope", name)
        for doc, body in (("TEACHER.md", "## U1 Factor\n"), ("PRACTICE.md", "## Q1\n"), ("ANSWERS.md", "## Q1\n")):
            (pack / doc).write_text(body, encoding="utf-8")
        cwd = Path.cwd()
        os.chdir(self.temp)
        try:
            report_fixtures(Path(name))
        finally:
            os.chdir(cwd)
        archive = self.temp / self.run_ok("pack", name).strip()
        with ZipFile(archive) as zipped:
            joined = b"".join(zipped.read(n) for n in zipped.namelist() if n.endswith(".md"))
        self.assertIn(b"draw more graphs", joined)
        self.assertFalse(any(p.name == "preferences.md" for p in (self.temp / name / "inputs").rglob("*")))

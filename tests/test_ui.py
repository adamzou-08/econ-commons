import json
import os
import re
from unittest.mock import patch

from tests._support import ROOT, TemporaryTestCase, cli, register
from tutormax.course import init, setup
from tutormax.guide import CYCLE, SETUP, next_step
from tutormax.i18n import catalog
from tutormax.ui import page


class PanelTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.home = self.temp / "a <course> & co"
        init(self.home, 'Maths <b>"&"</b>', "author")
        (self.home / "inputs/syllabus/spec.md").write_bytes(b"Outline\n")
        register(self.home, dict(id="S1", kind="syllabus", file="syllabus/spec.md"))
        setup(self.home, cadence="topic")
        setup(self.home, skip="style")

    def panel(self, lang="zh", env=None):
        with patch.dict(os.environ, env or {"CLAUDECODE": "1"}):
            result = next_step(ROOT, ROOT, self.home)
            return result, page(result, lang)

    def test_route_matches_next_and_labels_required_and_optional_steps(self):
        result, html = self.panel()
        self.assertEqual(result["current"]["id"], "tools")
        for row in result["steps"]:
            chip = catalog("zh")["ui.chip_" + (row["status"] if row["status"] in ("done", "current", "skipped", "stale") else "todo")]
            self.assertRegex(html, rf'<span class="n">{row["n"]}</span> <span class="chip">{re.escape(chip)}</span>')
        self.assertIn("第 6/8 步", html)
        self.assertEqual(html.count('class="need required"'), 4)
        self.assertEqual(html.count('class="need optional"'), 4)
        self.assertIn("可以跳过", html)
        self.assertNotIn("以后要补做", html)

    def test_self_contained_escaped_and_bilingual(self):
        for lang in ("zh", "en"):
            _, html = self.panel(lang)
            self.assertEqual(re.findall(r'(?:src|href)="https?:', html), [])
            self.assertNotIn("<b>\"&\"</b>", html)
            self.assertIn("Maths &lt;b&gt;&quot;&amp;&quot;&lt;/b&gt;", html)
            self.assertIn("data:image/webp;base64,", html)
        _, english = self.panel("en")
        self.assertIn("Step 6/8", english)
        self.assertNotRegex(english.split("<style>")[0] + english.split("</style>")[1].split("CrossPet")[0],
                            r"[一-鿿]")

    def test_guide_follows_the_ai_tool(self):
        _, claude = self.panel(env={"CLAUDECODE": "1"})
        self.assertIn('<body class="claude">', claude)
        self.assertIn("Claude Code", claude)
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("CLAUDECODE", None)
            _, codex = self.panel(env={"CODEX_THREAD_ID": "x"})
        self.assertIn('<body class="gpt">', codex)

    def test_command_writes_the_panel_and_opens_it_only_when_asked(self):
        result = cli("ui", self.home, "--lang", "en")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.home / "setup-panel.html").is_file())
        from tutormax.ui import open_file
        with patch("tutormax.ui.subprocess.run") as run, patch("tutormax.ui.os.startfile", create=True) as start:
            open_file(self.home / "setup-panel.html")
            self.assertTrue(run.called or start.called)
        self.assertEqual(cli("ui", self.home, "--pose", "dance").returncode, 2)

    def test_every_step_has_panel_text(self):
        strings = catalog("en")
        for step in (*SETUP, *CYCLE, "migrate"):
            for part in ("what", "why", "time", "tokens"):
                self.assertIn(f"ui.step.{step}.{part}", strings)

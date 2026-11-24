import json
import shutil
from fractions import Fraction

from tests._support import ROOT, TemporaryTestCase, cli, example, save


class WorkspaceTest(TemporaryTestCase):
    def test_init_and_demo_preserve_existing_workspace(self):
        self.assertEqual(cli("init", self.temp / "new", "--course", "Archive studies", "--author-session", "alice").returncode, 0)
        before = (self.temp / "new/scope.json").read_bytes()
        self.assertNotEqual(cli("demo", self.temp / "new").returncode, 0)
        self.assertEqual(before, (self.temp / "new/scope.json").read_bytes())
        pedagogy = (self.temp / "new/pedagogy.md").read_text(encoding="utf-8")
        self.assertIn("写一两条你认可的讲法，例如「先举例再给公式」", pedagogy)
        self.assertTrue(pedagogy.endswith("\n\n-\n"))
        self.assertFalse((self.temp / "new/pack.json").exists())
        self.assertIn("Confirm", cli("check", self.temp / "new").stderr)
        self.assertEqual(cli("demo", self.temp / "second").returncode, 0)
        self.assertEqual(list((self.temp / "second/reviews").iterdir()), [])

    def test_source_paths_anchors_and_answer_ids_validated(self):
        ws = example(self.temp)
        scope = json.loads((ws / "scope.json").read_bytes())
        scope["sources"][0]["file"] = "../TEACHER.md"
        save(ws / "scope.json", scope)
        self.assertNotEqual(cli("request", ws, "coverage-check").returncode, 0)
        shutil.copyfile(ROOT / "examples/probability/scope.json", ws / "scope.json")
        with (ws / "PRACTICE.md").open("a", encoding="utf-8") as handle:
            handle.write("\n## Q3 Extra problem\n")
        self.assertIn("Q IDs must match", cli("request", ws, "coverage-check").stderr)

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


class ScopeConfirmationTests(TemporaryTestCase):
    def test_check_needs_a_fresh_confirmation_after_materials_change(self):
        from tutormax.workspace import confirm_scope, demo, lesson
        workspace = self.temp / "probability"
        demo(workspace)
        confirm_scope(workspace)
        lesson(workspace)
        slides = workspace / "inputs" / "slides.md"
        slides.write_text(slides.read_text(encoding="utf-8") + "\nAn extra slide.\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "confirm-scope"):
            lesson(workspace)
        confirm_scope(workspace)
        lesson(workspace)


import json
from fractions import Fraction

from tests._support import ROOT, TemporaryTestCase, cli, example, register, report_fixtures, save


class WorkspaceTest(TemporaryTestCase):
    def test_init_and_demo_preserve_existing_workspace(self):
        self.assertEqual(cli("init", self.temp / "new", "--course", "Archive studies", "--author-session", "alice").returncode, 0)
        home = self.temp / "new"
        before = (home / "course.json").read_bytes()
        self.assertNotEqual(cli("demo", home).returncode, 0)
        self.assertEqual(before, (home / "course.json").read_bytes())
        self.assertFalse((home / "scope.json").exists())
        self.assertFalse((home / "pack.json").exists())
        self.assertFalse((home / "pedagogy/TEACHING_SKILL.md").exists())
        self.assertEqual(list((home / "packs").iterdir()), [])
        self.assertIn("new-pack", cli("check", home).stderr)
        self.assertEqual(cli("demo", self.temp / "second").returncode, 0)
        self.assertEqual(list((self.temp / "second/packs/01/reviews").iterdir()), [])

    def test_source_paths_anchors_and_answer_ids_validated(self):
        ws = example(self.temp)
        path = ws / "course.json"
        original = path.read_bytes()
        course = json.loads(original)
        course["sources"][0]["file"] = "../TEACHER.md"
        save(path, course)
        self.assertNotEqual(cli("request", ws, "coverage-check").returncode, 0)
        path.write_bytes(original)
        with (ws / "packs/01/PRACTICE.md").open("a", encoding="utf-8") as handle:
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
    def test_deferred_entries_validate_ids_fields_and_registered_sources(self):
        home = example(self.temp)
        path = home / "packs/01/scope.json"
        scope = json.loads(path.read_bytes())
        (home / "inputs/references/supplement.md").write_bytes(b"An original reference.\n")
        register(home, dict(id="Extra", kind="reference", file="references/supplement.md"))
        item = dict(id="d1", label="Another counting method", refs=[dict(source="Extra", at="2")],
                    reason="I want to learn this later.")
        for items, zh, en in (
            (None, "写成列表", "must be a list"),
            ([item, item], "编号 d1 重复", "Duplicate ID in deferred (d1)"),
            ([dict(item, id="T1")], "同时出现在 targets 和 deferred", "ID T1 appears in both targets and deferred"),
            ([dict(item, label="")], "填写名称", "a nonempty label"),
            ([dict(item, reason=" \n")], "写明理由", "Give deferred item d1 a reason"),
            ([dict(item, refs=[dict(source="unknown", at="2")])], "资料（'unknown'）不可用", "unavailable source ('unknown')"),
            ([dict(item, refs=[dict(source="Extra", at=" ")])], "填写页码或小节", "Give the page or section"),
        ):
            with self.subTest(english_error=en):
                save(path, dict(scope, deferred=items))
                original = path.read_bytes()
                invalid = cli("confirm-scope", home)
                self.assertEqual(invalid.returncode, 1, invalid.stderr)
                self.assertIn(zh, invalid.stderr)
                self.assertIn(en, invalid.stderr)
                self.assertEqual(path.read_bytes(), original)
        save(path, dict(scope, deferred=[item]))
        confirmed = cli("confirm-scope", home)
        self.assertEqual(confirmed.returncode, 0, confirmed.stderr)

    def test_adding_editing_and_removing_deferred_entries_requires_confirmation_and_review(self):
        home = example(self.temp)
        path = home / "packs/01/scope.json"
        scope = json.loads(path.read_bytes())
        scope["deferred"] = []
        save(path, scope)
        report_fixtures(home)  # An explicit empty list is compatible with the old confirmation.
        item = dict(id="d1", label="Another counting method", refs=[dict(source="outline", at="3")],
                    reason="Save this for later.")
        for rows in ([item], [dict(item, reason="I want more practice first.")], []):
            with self.subTest(deferred=rows):
                scope = json.loads(path.read_bytes())
                if rows:
                    scope["deferred"] = rows
                else:
                    del scope["deferred"]
                save(path, scope)
                for args in (("check", home), ("request", home, "coverage-check"), ("pack", home)):
                    stale = cli(*args)
                    self.assertEqual(stale.returncode, 1, stale.stderr)
                    self.assertIn("confirm-scope", stale.stderr)
                confirmed = cli("confirm-scope", home)
                self.assertEqual(confirmed.returncode, 0, confirmed.stderr)
                self.assertIn("stale report", cli("check", home).stderr)
                report_fixtures(home)
                self.assertEqual(cli("check", home).returncode, 0)

    def test_check_needs_a_fresh_confirmation_after_materials_change(self):
        from tutormax.course import select_pack
        from tutormax.workspace import confirm_scope, demo, lesson
        workspace = self.temp / "probability"
        demo(workspace)
        confirm_scope(select_pack(workspace))
        lesson(select_pack(workspace))
        slides = workspace / "inputs/slides/slides.md"
        slides.write_text(slides.read_text(encoding="utf-8") + "\nAn extra slide.\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "confirm-scope"):
            lesson(select_pack(workspace))
        confirm_scope(select_pack(workspace))
        lesson(select_pack(workspace))


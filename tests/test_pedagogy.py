import json
import os
import re
from datetime import datetime, timedelta
from unittest.mock import patch

from tests._support import ROOT, TemporaryTestCase, cli, report_fixtures, save
from tutormax.pedagogy import SECTIONS
from tutormax.portable import digest
from tutormax.workspace import DOCUMENTS, PEDAGOGY_TEMPLATE, confirm_scope, init


class PedagogyTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.workspace = self.temp / "own course"
        init(self.workspace, "Elective", "zh", "learner")
        self.path = self.workspace / "pedagogy.md"
        self.progress = self.workspace / "progress.json"

    def report(self, mode, *args, workspace=None, code=0):
        result = cli("pedagogy", workspace or self.workspace, mode, "--json", *args)
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        self.assertEqual(report.keys(), {"schema", "status", "filled", "total", "sections", "sources", "message", "error"})
        self.assertEqual(report["schema"], 1)
        self.assertEqual(report["total"], 7)
        self.assertEqual(report["error"] is None, code == 0)
        return report

    def summary(self, workspace=None):
        with patch.dict(os.environ, {"CODEX_THREAD_ID": "test"}):
            result = cli("next", workspace or self.workspace, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def fill_sections(self):
        data = "\n\n".join(f"## {number} {en}\nA teaching preference." for number, (_, en, _) in enumerate(SECTIONS, 1))
        self.path.write_bytes((data + "\n").encode("utf-8"))

    def make_link(self, path, target, *, directory=False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError):
            self.skipTest("Creating symlinks is unavailable")

    def test_chinese_titles_match_teaching_skill_in_order(self):
        teaching = (ROOT / "pro/common/TEACHING_SKILL.md").read_text(encoding="utf-8")
        found = re.findall(r"^## ([1-9][0-9]*) (.+)$", teaching, re.MULTILINE)
        self.assertEqual(found, [(str(n), zh) for n, (zh, _, _) in enumerate(SECTIONS, 1)])
        self.assertEqual([en for _, en, _ in SECTIONS], [
            "Purpose", "When to use", "Beliefs", "Explanation steps", "Board work and diagrams", "Voice", "Outputs",
        ])

    def test_template_replaces_default_or_creates_missing_file(self):
        scope = self.workspace / "scope.json"
        before = scope.read_bytes()
        self.assertEqual(self.path.read_bytes(), PEDAGOGY_TEMPLATE)
        report = self.report("--template")
        self.assertEqual((report["status"], report["filled"]), ("template", 0))
        self.assertEqual([row["status"] for row in report["sections"]], ["empty"] * 7)
        self.assertEqual(report["sources"]["status"], "empty")
        self.assertIn("inputs/pedagogy/", report["message"])
        skeleton = self.path.read_bytes()
        headings = [f"## {n} {zh} / {en}" for n, (zh, en, _) in enumerate(SECTIONS, 1)] + ["## 出处 / Sources"]
        self.assertEqual(re.findall(r"^## .*", skeleton.decode("utf-8"), re.MULTILINE), headings)
        self.assertEqual(len(re.findall(rb"^## [^\n]+\n<!-- [^\n]+ -->$", skeleton, re.MULTILINE)), 8)
        self.assertNotIn(b"\r", skeleton)
        folder = self.workspace / "inputs/pedagogy"
        marker = folder / "preference.md"
        marker.write_bytes(b"Learner's own teaching notes\n")
        self.path.unlink()
        self.report("--template")
        self.assertEqual(self.path.read_bytes(), skeleton)
        self.assertEqual(marker.read_bytes(), b"Learner's own teaching notes\n")
        self.assertEqual(scope.read_bytes(), before)

    def test_template_refuses_any_existing_bytes_other_than_the_init_template(self):
        for data in (b"", b"Start with a diagram.\n", PEDAGOGY_TEMPLATE.replace(b"\n", b"\r\n")):
            with self.subTest(data=data):
                self.path.write_bytes(data)
                report = self.report("--template", code=1)
                self.assertIn("已有内容，请 AI 在原文件上按七段补充", report["error"])
                self.assertEqual(self.path.read_bytes(), data)
                self.assertFalse((self.workspace / "inputs/pedagogy").exists())
        self.path.write_bytes(PEDAGOGY_TEMPLATE)
        self.report("--template")
        before = self.path.read_bytes()
        self.report("--template", code=1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_status_distinguishes_missing_empty_and_filled(self):
        initial = self.report("--status")
        self.assertEqual(initial["status"], "template")
        self.assertEqual([row["status"] for row in initial["sections"]], ["missing"] * 7)
        self.assertEqual(initial["sources"]["status"], "missing")
        self.path.unlink()
        self.assertEqual(self.report("--status"), initial)
        self.path.write_bytes("## 出处\n- 自己的笔记\n".encode("utf-8"))
        sources_only = self.report("--status")
        self.assertEqual((sources_only["status"], sources_only["filled"], sources_only["sources"]["status"]),
                         ("template", 0, "filled"))
        self.path.write_bytes((
            "\ufeff## 1 目的/Purpose ###\r\n\r\n<!-- First comment -->  <!-- Second comment -->\r\n"
            "<!--\r\n## 2 触发\r\nHeading inside a comment.\r\n-->\r\n"
            "## 3 Beliefs\r\n<!-- Note --> Open with a question.\r\n"
            "````markdown\r\n```\r\n## 4 Explanation steps\r\n<!--\r\n````\r\n"
            "## 5 板书与图\r\n\r\n## 6 Different name\r\nUnknown section.\r\n"
            "## Sources\r\nOne file from the learner.\r\n"
        ).encode("utf-8"))
        report = self.report("--status")
        self.assertEqual((report["status"], report["filled"]), ("draft", 1))
        self.assertEqual([row["status"] for row in report["sections"]],
                         ["empty", "missing", "filled", "missing", "empty", "missing", "missing"])
        self.assertEqual(report["sources"]["status"], "filled")
        self.assertEqual(self.report("--status", "--lang", "en"), self.report("--status", "--lang", "zh"))
        result = cli("pedagogy", self.workspace, "--status", "--lang", "en")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1 Purpose · Comments or whitespace only", result.stdout)
        self.assertIn("Sources · Filled", result.stdout)
        self.assertNotIn("当前讲法", result.stdout)

    def test_confirmation_lists_unfilled_sections_and_preserves_preferences(self):
        self.path.write_bytes("## 1 目的\n先学怎么用。\n## 2 触发\n<!-- 待补 -->\n".encode("utf-8"))
        before = self.progress.read_bytes()
        report = self.report("--confirm", code=1)
        self.assertEqual((report["status"], report["filled"]), ("draft", 1))
        self.assertIn("2 触发、3 教学理念、4 讲解步骤、5 板书与图、6 说话方式、7 产出约定", report["error"])
        self.assertNotIn("1 目的", report["error"])
        self.assertEqual(self.progress.read_bytes(), before)

    def test_hash_confirmation_and_change(self):
        previous = dict(language="en", tools=True, tool_choices=["sympy"], notes=["Use a table"])
        save(self.progress, previous)
        self.fill_sections()
        original = self.path.read_bytes()
        report = self.report("--status")
        self.assertEqual((report["status"], report["filled"], report["sources"]["status"]), ("draft", 7, "missing"))
        self.assertEqual(self.report("--confirm")["status"], "confirmed")
        current = json.loads(self.progress.read_bytes())
        confirmation = current.pop("pedagogy_confirmed")
        self.assertEqual(confirmation.keys(), {"sha256", "time"})
        self.assertEqual(confirmation["sha256"], digest(original))
        self.assertEqual(datetime.fromisoformat(confirmation["time"]).utcoffset(), timedelta(0))
        self.assertEqual(current, previous)
        self.assertEqual(self.report("--status")["status"], "confirmed")
        self.path.write_bytes(original + b"\n<!-- An edit to the file -->\n")
        changed = self.report("--status")
        self.assertEqual((changed["status"], changed["filled"]), ("changed", 7))
        self.path.unlink()
        removed = self.report("--status")
        self.assertEqual((removed["status"], removed["filled"]), ("changed", 0))
        self.path.write_bytes(original)
        self.assertEqual(self.report("--status")["status"], "confirmed")

    def test_confirmation_refuses_invalid_progress_file(self):
        self.fill_sections()
        self.progress.write_bytes(b"[]\n")
        report = self.report("--confirm", code=1)
        self.assertIn("progress.json must contain a JSON object", report["error"])
        self.assertEqual(self.progress.read_bytes(), b"[]\n")
        self.assertEqual(self.report("--status")["status"], "draft")

    def test_pack_status_skips_sections_and_both_writes_are_refused(self):
        pack = self.temp / "pack"
        init(pack, None, "en", "learner", from_pack="econ0010")
        path = pack / "pedagogy.md"
        path.write_bytes(b"\xff\n")
        before = (pack / "progress.json").read_bytes()
        for mode, code in (("--template", 1), ("--status", 0), ("--confirm", 1)):
            with self.subTest(mode=mode):
                report = self.report(mode, workspace=pack, code=code)
                self.assertEqual(report["status"], "pack")
                self.assertEqual(report["sections"], [])
                self.assertIsNone(report["sources"])
                self.assertIn("The course pack already provides", report["error"] or report["message"])
        self.assertEqual(path.read_bytes(), b"\xff\n")
        self.assertEqual((pack / "progress.json").read_bytes(), before)
        self.assertFalse((pack / "inputs/pedagogy").exists())
        result = self.summary(pack)
        self.assertEqual(result["route"], "pack:econ0010")
        self.assertNotIn("pedagogy", result)

    def test_linked_or_dangling_pedagogy_file_is_refused(self):
        self.path.unlink()
        outside = self.temp / "outside.md"
        outside.write_bytes(b"Keep these bytes.\n")
        self.make_link(self.path, outside)
        before = self.progress.read_bytes()
        for target_exists in (True, False):
            for mode in ("--template", "--status", "--confirm"):
                with self.subTest(target_exists=target_exists, mode=mode):
                    self.assertIn("pedagogy.md symlink", self.report(mode, code=1)["error"])
                    self.assertTrue(self.path.is_symlink())
            if target_exists:
                self.assertEqual(outside.read_bytes(), b"Keep these bytes.\n")
                outside.unlink()
            else:
                self.assertFalse(outside.exists())
        self.assertEqual(self.progress.read_bytes(), before)

    def test_template_refuses_linked_input_folders(self):
        outside = self.temp / "outside"
        outside.mkdir()
        inputs = self.workspace / "inputs"
        inputs.rmdir()
        self.make_link(inputs, outside, directory=True)
        self.report("--template", code=1)
        self.assertEqual(list(outside.iterdir()), [])
        if os.name == "nt":
            os.rmdir(inputs)
        else:
            inputs.unlink()
        inputs.mkdir()
        self.make_link(inputs / "pedagogy", outside, directory=True)
        self.report("--template", code=1)
        self.assertEqual(self.path.read_bytes(), PEDAGOGY_TEMPLATE)

    def test_next_summary_matches_status_and_does_not_change_other_fields(self):
        self.assertNotIn("pedagogy", self.summary(self.temp / "no workspace"))
        initial = self.summary()
        self.assertEqual(initial.pop("pedagogy"), dict(status="template", filled=0, total=7))
        self.assertEqual(initial["current"]["id"], "materials")
        self.fill_sections()
        for mode in ("--status", "--confirm"):
            report = self.report(mode)
            result = self.summary()
            self.assertEqual(result.pop("pedagogy"), {key: report[key] for key in ("status", "filled", "total")})
            self.assertEqual(result, initial)
        self.path.write_bytes(self.path.read_bytes() + b"\nEdited after confirmation.\n")
        result = self.summary()
        self.assertEqual(result.pop("pedagogy"), dict(status="changed", filled=7, total=7))
        self.assertEqual(result, initial)
        self.path.write_bytes(b"\xff\n")
        report = self.report("--status", code=1)
        result = self.summary()
        self.assertEqual(result.pop("pedagogy"), {key: report[key] for key in ("status", "filled", "total")})
        self.assertEqual(result, initial)

    def test_next_can_reach_teaching_and_keeps_review_invalidation(self):
        path = self.workspace / "scope.json"
        scope = json.loads(path.read_bytes())
        scope["targets"] = [{"id": "T1", "label": "One goal", "refs": []}]
        save(path, scope)
        self.assertEqual(self.summary()["current"]["id"], "scope")
        confirm_scope(self.workspace)
        self.assertEqual(self.summary()["pedagogy"], dict(status="template", filled=0, total=7))
        for file, heading in zip(DOCUMENTS, ("U1", "Q1", "Q1")):
            (self.workspace / file).write_bytes(f"## {heading} One goal\n".encode("utf-8"))
        self.assertEqual(self.summary()["current"]["sub"], "request_reviews")
        report_fixtures(self.workspace)
        self.assertEqual(cli("check", self.workspace).returncode, 0)
        result = self.summary()
        self.assertEqual(result["current"]["id"], "teach")
        self.assertEqual(result["pedagogy"], dict(status="template", filled=0, total=7))
        self.report("--template")
        self.assertEqual(cli("check", self.workspace).returncode, 1)
        result = self.summary()
        self.assertEqual(result["current"]["sub"], "request_reviews")
        self.assertEqual(result["current"]["status"], "stale")


class PedagogyContinuationTest(TemporaryTestCase):
    def test_next_segment_keeps_confirmation_and_teaching_materials(self):
        import json as _json
        from tutormax.pedagogy import pedagogy_summary
        from tutormax.progress import update_preferences
        from tutormax.portable import digest
        from tutormax.workspace import init
        root = self.temp
        first, second = root / "course-01", root / "course-02"
        init(first, "Course", "en", "author")
        text = "".join(f"## {n} {zh} / {en}\n\nRule {n}.\n\n" for n, (zh, en, _) in enumerate(SECTIONS, 1))
        (first / "pedagogy.md").write_text(text, encoding="utf-8")
        (first / "inputs/pedagogy").mkdir()
        (first / "inputs/pedagogy/notes.md").write_bytes(b"How I like to learn\n")
        update_preferences(first, pedagogy_confirmed={"sha256": digest((first / "pedagogy.md").read_bytes()),
                                                      "time": "2026-11-24T00:00:00Z"})
        self.assertEqual(pedagogy_summary(first)["status"], "confirmed")
        init(second, None, None, "author", continue_from=first)
        self.assertEqual(pedagogy_summary(second)["status"], "confirmed")
        self.assertEqual((second / "inputs/pedagogy/notes.md").read_bytes(), b"How I like to learn\n")
        self.assertNotIn("notes.md", _json.dumps(_json.loads((second / "scope.json").read_bytes())))

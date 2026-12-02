"""Aid ledger in pack_tool.py: 〔教具 ID〕 in TEACHER.md <-> the compact skill's appendix <-> receipts in class."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("pack_tool", ROOT / "pro" / "common" / "pack_tool.py")
pt = importlib.util.module_from_spec(_spec)
_write_bytecode, sys.dont_write_bytecode = sys.dont_write_bytecode, True
try:
    _spec.loader.exec_module(pt)
finally:
    sys.dont_write_bytecode = _write_bytecode

SKILL = """## 1 目的
主线写着 **N3 先给结论**。

## 附：本包用到的工具箱条目

1. **N11 先回答"什么时候需要它"**：先让学生知道为什么需要这个工具。

| 图示 | 什么时候用 | 在聊天里怎么做 | 示范片段 |
| --- | --- | --- | --- |
| 向量场与流（`vector-field-flow`） | x'=f(x) | 画相图 | 3B1B 22:11 |
| 流程图（`flowchart`） | 步骤 | 表格 | 一高数 1:00 |
"""

TEACHER = """# Week 7

## U1 Stationary states
### 情景
Two towns.
### 主线
1. 先问为什么要稳态。〔教具 N11〕
2. 画相图，坐标轴 `x-axis` 是 p1。
〔教具 vector-field-flow〕 figs/U1-phase.html · figs/U1-phase.svg
读图：稳态 (12, 12)；从 (8, 12) 出发 → (12, 10) → (11, 12)。
### 教具提示
相图在主线第 2 步。

## U2 Inverse
### 主线
直接讲。
### Teaching aids
〔教具 flowchart〕 and the kept rule 〔aid N3〕.

## U3 Wrap-up
### 主线
口头总结。
### 教具提示
就口头总结。
"""


class AidLedgerTest(unittest.TestCase):
    def test_unit_aids_reads_marks_only(self):
        appended, kept = pt.appendix_ids(SKILL)
        self.assertEqual(appended, ["N11", "vector-field-flow", "flowchart"])
        self.assertEqual(kept, {"N3"})
        self.assertEqual(pt.unit_aids(TEACHER), {1: ["N11", "vector-field-flow"], 2: ["flowchart", "N3"], 3: []})

    def test_ledger_errors_on_ids_not_in_the_appendix(self):
        errors, _ = pt.ledger_check(SKILL, TEACHER.replace("〔aid N3〕", "〔aid N7〕"))
        self.assertEqual(len(errors), 1)
        self.assertIn("U2 marks 〔教具 N7〕", errors[0])
        self.assertEqual(pt.ledger_check(SKILL, TEACHER)[0], [])

    def test_backticked_words_are_not_ids(self):
        errors, _ = pt.ledger_check(SKILL, TEACHER.replace("`x-axis`", "`x-axis` and `key-box`"))
        self.assertEqual(errors, [])

    def test_ledger_warns_about_placement_and_readings(self):
        _, warnings = pt.ledger_check(SKILL, TEACHER)
        self.assertTrue(any(w.startswith("U2: 〔教具 …〕 is only outside ### 主线") for w in warnings), warnings)
        self.assertTrue(any(w.startswith("U3 has no 〔教具 ID〕 mark") for w in warnings), warnings)
        self.assertFalse(any("读图" in w for w in warnings), warnings)
        _, warnings = pt.ledger_check(SKILL, TEACHER.replace("读图：稳态 (12, 12)；从 (8, 12) 出发 → (12, 10) → (11, 12)。", "看图。"))
        self.assertTrue(any(w.startswith("U1: 〔教具 vector-field-flow〕 shows a figure") for w in warnings), warnings)

    def test_reading_on_the_same_line_counts(self):
        teacher = TEACHER.replace("figs/U1-phase.svg\n读图：", "figs/U1-phase.svg 读图：")
        self.assertFalse(any("shows a figure" in w for w in pt.ledger_check(SKILL, teacher)[1]))

    def test_ledger_is_off_without_appendix(self):
        self.assertEqual(pt.ledger_check("Skill.\n", TEACHER.replace("〔aid N3〕", "〔aid N7〕")), ([], []))

    def test_unused_appendix_entry_warns(self):
        _, warnings = pt.ledger_check(SKILL, TEACHER.replace("〔教具 flowchart〕", "a chart"))
        self.assertIn("appendix entries no 〔教具 ID〕 mark uses: flowchart", warnings)

    def test_audit_counts_receipts_and_is_deterministic(self):
        chat = ("Tutor: ...\n〔教具 U1·N11〕\n[aid U1 · vector-field-flow]\n【教具 U2：flowchart】\n"
                "〔教具 U<单元号>·<条目ID>〕\n〔教具 N3〕 (a copied plan mark is not a receipt)\n〔教具 U9·N1〕\n")
        report = pt.audit(TEACHER, chat)
        self.assertEqual((report["planned"], report["executed"]), (4, 3))
        self.assertEqual(report["units"][1]["missing"], ["N3"])
        self.assertEqual(report["unplanned"], ["U9·N1"])
        self.assertEqual(report, pt.audit(TEACHER, chat))

    def test_make_blocks_a_stray_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for name in pt.REQUIRED_FILES:
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                (work / name).write_text("Q1 x\n" if name in ("PRACTICE.md", "ANSWERS.md") else "x\n", encoding="utf-8")
            (work / "course-sources" / "slides").mkdir(parents=True)
            (work / "course-sources" / "slides" / "w7.pdf").write_bytes(b"%PDF")
            (work / "figs").mkdir()
            for name in ("U1-phase.html", "U1-phase.svg"):
                (work / "figs" / name).write_text("<svg/>", encoding="utf-8")
            (work / "TEACHING_SKILL.md").write_text(SKILL, encoding="utf-8")
            (work / "TEACHER.md").write_text(TEACHER, encoding="utf-8")
            self.assertEqual(pt.check_workdir(work)[0], [])
            (work / "TEACHER.md").write_text(TEACHER.replace("〔aid N3〕", "〔aid N7〕"), encoding="utf-8")
            self.assertTrue(any("〔教具 N7〕" in e for e in pt.check_workdir(work)[0]))


if __name__ == "__main__":
    unittest.main()

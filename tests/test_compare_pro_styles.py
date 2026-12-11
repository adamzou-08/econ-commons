"""Developer-only comparison of unmodified Pro with its existing compact output."""
import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from scripts.compare_pro_styles import compact_skill, prepare_pair
from tests._support import ROOT, TemporaryTestCase, save
from tests.test_style_test import fake_answer, fake_report, load
from tutormax.pedagogy import validate_draft
from tutormax.portable import digest
from tutormax.style_test import SAMPLE, parsed_style, process


SCRIPT = ROOT / "scripts/compare_pro_styles.py"
PRO = ROOT / "pro/common/TEACHING_SKILL.md"


class CompareProTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.cases = SAMPLE / "style_cases.json"
        self.teacher = self.temp / "lesson.md"
        self.teacher.write_text("## U1 Test\n### Main line\nUnshared example 705.\n[aid key-box]\n"
                                "## U2 Test\n### 主线\n〔教具 flowchart〕\n", encoding="utf-8")
        self.author = ("--author-session", "test-designer")
        self.output = self.temp / "local"

    def run_script(self, *args, code=0):
        result = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), *map(str, args)],
                                cwd=self.temp, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr if code else json.loads(result.stdout)

    def test_default_only_measures_and_exactly_matches_pro(self):
        full = PRO.read_bytes()
        compact, _ = compact_skill(full.decode(), ["N11", "S4", "key-box"])
        row = self.run_script("--use", "N11, S4,key-box,N11", "--cases", self.cases)
        self.assertEqual(row["status"], "measured")
        self.assertNotIn("experiment", row)
        self.assertEqual(row["selected"], ["N11", "S4", "key-box"])
        self.assertEqual(row["style_sha256"], dict(baseline=digest(full), candidate=digest(compact.encode())))
        self.assertEqual(row["file_bytes"]["candidate"], len(compact.encode()))
        self.assertEqual(row["planned"]["responses"], 8)
        self.assertGreater(row["teaching_text_bytes"]["saved_per_copy"], 0)
        self.assertFalse(self.output.exists())
        self.assertEqual(PRO.read_bytes(), full)
        self.assertFalse((PRO.parent / "__pycache__").exists())
        with self.assertRaises(ValueError):
            validate_draft(compact.encode())

    def test_explicit_and_automatic_selection_preserve_core_and_marks(self):
        row = self.run_script("--teacher", self.teacher, "--use", "S4,key-box")
        self.assertEqual(row["selected"], ["S4", "key-box", "flowchart"])
        self.assertEqual(set(row["appendix"]["figures"]), {"key-box", "flowchart"})
        self.assertNotIn("Unshared", str(row))
        self.assertFalse(self.output.exists())
        full = PRO.read_bytes()
        compact, _ = prepare_pair(full, row["selected"])
        old, new = parsed_style(full), parsed_style(compact)
        self.assertEqual(old.sections[2], new.sections[2])
        self.assertEqual(old.sections[5:7], new.sections[5:7])
        for heading, lines in new.sections[:7]:
            self.assertTrue(lines, heading)
        with patch("scripts.compare_pro_styles.appendix_ids", return_value=([], set())):
            with self.assertRaises(ValueError):
                prepare_pair(full, row["selected"])

    def test_invalid_setup_writes_no_experiment(self):
        self.run_script(code=2)
        self.run_script("--use", "unknown-tool", code=1)
        self.run_script("--use", "S1", "--prepare", code=2)
        self.run_script("--use", "S1", "--cases", self.cases, "--prepare", code=2)
        self.run_script("--use", "S1", "--cases", self.cases, "--prepare", "--author-session", "  ", code=1)
        self.teacher.write_bytes(b"No unit headings here.")
        self.run_script("--teacher", self.teacher, code=1)
        self.teacher.write_bytes(b"## U1 Test\n[aid unknown-tool]\n")
        self.run_script("--teacher", self.teacher, "--cases", self.cases, "--prepare", *self.author, code=1)
        suite = load(self.cases)
        suite.pop("behaviours")
        invalid = self.temp / "cases.json"
        save(invalid, suite)
        self.run_script("--use", "S4", "--cases", invalid, "--prepare", *self.author, code=1)
        self.assertFalse(self.output.exists())

    def test_only_explicit_prepare_creates_a_reusable_blind_experiment(self):
        original = self.teacher.read_bytes()
        result = self.run_script("--teacher", self.teacher, "--cases", self.cases, "--prepare", *self.author)
        self.assertEqual(result["status"], "awaiting_answers")
        exp = result["experiment"]
        run = Path(exp["run"])
        self.assertEqual(len(exp["pending"]), result["planned"]["responses"])
        self.assertEqual(load(run / "private/design.json")["style_sha256"], result["style_sha256"])
        body_bytes = 0
        for i, name in enumerate(exp["pending"]):
            file = run / name
            packet = load(file)
            self.assertNotIn("Unshared", str(packet))
            self.assertNotIn("test-designer", str(packet))
            self.assertNotIn("reference", packet)
            body_bytes += len(packet["teaching_style"].encode("utf-8"))
            process(run, "answer", fake_answer(file, i))
        self.assertEqual(body_bytes, result["planned"]["teaching_text_bytes"])
        process(run, "review")
        packet = load(run / "review.json")
        self.assertNotIn("teaching_style", str(packet))
        self.assertNotIn("test-designer", str(packet))
        self.assertNotIn("Unshared", str(packet))
        process(run, "report", fake_report(packet))
        revealed = process(run, "reveal")
        self.assertEqual(revealed["style_sha256"], result["style_sha256"])
        self.assertEqual(self.teacher.read_bytes(), original)
        self.assertEqual([p.name for p in self.output.iterdir()], ["style-tests"])

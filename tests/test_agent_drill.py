"""The drill script's transcript parsing and checks, without calling any model."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from tests._support import ROOT

sys.path.insert(0, str(ROOT / "scripts"))
import agent_drill as drill  # noqa: E402


def assistant(*blocks):
    return {"type": "assistant", "message": {"content": list(blocks)}}


class DrillParsingTest(unittest.TestCase):
    def test_reads_skills_options_text_and_cost_from_stream_json(self):
        lines = [json.dumps(e) for e in (
            {"type": "system", "subtype": "init"},
            assistant({"type": "tool_use", "name": "Skill", "input": {"skill": "max-start"}}),
            assistant({"type": "text", "text": "第 3/8 步 · 准备材料：把课纲拖进对话框就行。"},
                      {"type": "tool_use", "name": "AskUserQuestion", "input": {"questions": []}}),
            assistant({"type": "tool_use", "name": "Bash", "input": {"command": "python3 -m tutormax next --card local/drill"}}),
            {"type": "result", "total_cost_usd": 0.12},
        )] + ["not json", ""]
        stream = list(drill.events(lines))
        self.assertEqual(drill.skills_used(stream), ["max-start"])
        self.assertEqual(drill.asked_with_options(stream), 1)
        self.assertEqual(drill.mechanics_shown(drill.assistant_text(stream)), [])
        self.assertEqual(drill.cost(stream), 0.12)

    def test_flags_commands_and_paths_shown_to_the_student(self):
        texts = ["运行 `python3 -m tutormax next local/drill --card`", "文件在 inputs/syllabus/ 里", "第 6/8 步 · 选择工具"]
        self.assertEqual(drill.mechanics_shown(texts), ["--card", "inputs/", "local/", "python3 -m", "tutormax"])
        self.assertEqual(drill.mechanics_shown(["选 Manim 还是先跳过？"]), [])

    def test_scenarios_and_routing_cover_the_plan(self):
        self.assertEqual(sorted(drill.SCENARIOS), ["bad-input", "full", "resume", "skip"])
        self.assertIn(("今天天气怎么样", None), drill.ROUTING)
        self.assertGreaterEqual(len(drill.ROUTING), 8)
        files = Path("/tmp/student-files")
        for name, script in drill.SCENARIOS.items():
            self.assertEqual(script(files)[0], "开始 Max", name)

    def test_no_permission_bypass_and_help_runs_without_a_model(self):
        source = (ROOT / "scripts/agent_drill.py").read_text(encoding="utf-8")
        self.assertNotIn("bypassPermissions", source)
        self.assertNotIn("dangerously", source)
        result = subprocess.run([sys.executable, str(ROOT / "scripts/agent_drill.py"), "--help"],
                                capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("--scenario", result.stdout)

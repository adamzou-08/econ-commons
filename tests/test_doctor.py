import json
import os
from unittest.mock import patch

from tests._support import ROOT, TemporaryTestCase, cli, example
from tutormax.doctor import diagnose, inspect_workspace
from tutormax.workspace import init


class DoctorTest(TemporaryTestCase):
    def test_fake_path_missing_ai_and_optional_tools(self):
        suffix = ".exe" if os.name == "nt" else ""
        for name in ("git", "claude", "codex"):
            exe = self.temp / (name + suffix)
            exe.write_bytes(b"")
            exe.chmod(0o755)
        with patch.dict(os.environ, {"PATH": str(self.temp)}), \
             patch("tutormax.doctor.find_spec", return_value=None), \
             patch("tutormax.doctor.pending_updates", return_value={}), \
             patch("tutormax.doctor.git_output", side_effect=["git version test", str(ROOT)] * 2):
            present = diagnose(ROOT, ROOT, lang="en")
            (self.temp / ("claude" + suffix)).unlink()
            (self.temp / ("codex" + suffix)).unlink()
            missing = diagnose(ROOT, ROOT)

        self.assertFalse(missing["ok"])
        self.assertEqual(missing["ai_tools"], [])
        self.assertTrue(present["ok"])
        self.assertEqual(present["ai_tools"], ["claude", "codex"])
        checks = {check["id"]: check for check in present["checks"]}
        for tool in ("manim", "sympy", "wolframscript"):
            self.assertEqual(checks[tool]["status"], "skip")
            self.assertFalse(checks[tool]["required"])
            self.assertIn("optional", checks[tool]["message"])

    def test_workspace_validation_and_missing_reports(self):
        workspace = example(self.temp)
        result = cli("doctor", "--workspace", workspace, "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["workspace"], {
            "path": str(workspace), "scope_valid": True, "confirmed": True,
            "missing_reports": ["reviews/coverage-check.json", "reviews/math-check.json"],
        })

        draft = self.temp / "draft"
        init(draft, "Draft", "zh", "author-draft")
        state, issue = inspect_workspace(draft)
        self.assertIsNone(issue)
        self.assertTrue(state["scope_valid"])
        self.assertIs(state["confirmed"], False)
        (draft / "scope.json").write_bytes(b"[\n")
        state, issue = inspect_workspace(draft)
        self.assertIsNotNone(issue)
        self.assertFalse(state["scope_valid"])
        self.assertIsNone(state["confirmed"])

    def test_doctor_json_schema_and_exit_status(self):
        result = cli("doctor", "--json", "--lang", "en")
        data = json.loads(result.stdout)
        self.assertEqual(set(data), {"schema", "ok", "checks", "ai_tools", "workspace"})
        self.assertEqual(data["schema"], 1)
        self.assertIsNone(data["workspace"])
        self.assertIsInstance(data["ok"], bool)
        self.assertEqual(result.returncode, int(not data["ok"]))
        self.assertEqual([row["id"] for row in data["checks"]],
                         ["python", "git", "repository", "ai_tools", "sync", "manim", "sympy", "wolframscript"])
        for check in data["checks"]:
            self.assertEqual(set(check), {"id", "status", "required", "message"})
            self.assertIn(check["status"], {"pass", "fail", "skip"})
            self.assertIsInstance(check["required"], bool)
            self.assertIsInstance(check["message"], str)


class RunningInTests(TemporaryTestCase):
    def test_calling_tool_counts_as_available(self):
        with patch("tutormax.doctor.shutil.which", side_effect=lambda name: "/usr/bin/git" if name == "git" else None):
            alone = {c["id"]: c["status"] for c in diagnose(ROOT, ROOT)["checks"]}
            inside = {c["id"]: c["status"] for c in diagnose(ROOT, ROOT, running_in="claude")["checks"]}
        self.assertEqual(alone["ai_tools"], "fail")
        self.assertEqual(inside["ai_tools"], "pass")


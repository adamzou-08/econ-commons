import json
import os
import shutil
from unittest.mock import patch

from tests._support import ROOT, TemporaryTestCase, cli, example, start_pack
from tutormax.doctor import diagnose, inspect_workspace
from tutormax.course import init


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
             patch("tutormax.doctor.git_output", return_value="git version test"):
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

    def test_zip_checkout_passes_without_git_metadata(self):
        checkout = self.temp / "downloaded-zip"
        shutil.copytree(ROOT, checkout, ignore=shutil.ignore_patterns(".git", "__pycache__", "local", "build"))
        self.assertFalse((checkout / ".git").exists())
        tools = self.temp / "tools"
        tools.mkdir()
        codex = tools / ("codex.exe" if os.name == "nt" else "codex")
        codex.write_bytes(b"")
        codex.chmod(0o755)

        with patch.dict(os.environ, {"PATH": str(tools) + os.pathsep + os.environ.get("PATH", "")}):
            text = cli("doctor", cwd=checkout)
            result = cli("doctor", "--json", "--lang", "en", cwd=checkout)
        self.assertEqual(text.returncode, 0, text.stderr)
        self.assertIn("– 要用 Git 更新，请通过 git clone 获取仓库。", text.stdout)
        self.assertIn("– 已识别 ECON Commons 仓库。", text.stdout)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertIs(data["ok"], True)
        checks = {check["id"]: check for check in data["checks"]}
        for check_id in ("git", "repository"):
            self.assertEqual(checks[check_id]["status"], "skip")
            self.assertIs(checks[check_id]["required"], False)
        self.assertIn("git clone", checks["git"]["message"])

    def test_checkout_passes_without_git_command(self):
        with patch("tutormax.doctor.shutil.which", return_value=None):
            data = diagnose(ROOT, ROOT, running_in="codex")
        self.assertIs(data["ok"], True)
        checks = {check["id"]: check["status"] for check in data["checks"]}
        self.assertEqual((checks["git"], checks["repository"]), ("skip", "skip"))

    def test_repository_requires_both_markers(self):
        project = self.temp / "pyproject.toml"
        package = self.temp / "tutormax"
        package.mkdir()
        project.write_text('[project]\nname = "other"\n[tool.example]\nname = "tutormax"\n', encoding="utf-8")
        with patch("tutormax.doctor.pending_updates", return_value={}):
            wrong_project = diagnose(self.temp, self.temp, running_in="codex")
            project.write_text('[project]\nname = "tutormax"\n', encoding="utf-8")
            package.rmdir()
            missing_package = diagnose(self.temp, self.temp, running_in="codex")
        for result in (wrong_project, missing_package):
            self.assertIs(result["ok"], False)
            checks = {check["id"]: check["status"] for check in result["checks"]}
            self.assertEqual(checks["repository"], "fail")

    def test_workspace_validation_and_missing_reports(self):
        workspace = example(self.temp)
        result = cli("doctor", "--workspace", workspace, "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["workspace"], {
            "path": str(workspace), "course_valid": True, "pack_id": "01", "scope_valid": True, "confirmed": True,
            "missing_reports": ["packs/01/reviews/coverage-check.json", "packs/01/reviews/math-check.json",
                                "packs/01/reviews/step-check.json"],
        })

        draft = self.temp / "draft"
        init(draft, "Draft", "author-draft")
        state, issue = inspect_workspace(draft)
        self.assertIsNone(issue)
        self.assertTrue(state["course_valid"])
        self.assertIsNone(state["pack_id"])
        directory = start_pack(draft)
        state, issue = inspect_workspace(draft)
        self.assertIsNone(issue)
        self.assertTrue(state["scope_valid"])
        self.assertIs(state["confirmed"], False)
        (directory / "scope.json").write_bytes(b"[\n")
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
                         ["python", "git", "repository", "ai_tools", "sync", "local", "manim", "sympy", "wolframscript"])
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


class DetectRunningInTests(TemporaryTestCase):
    def test_markers(self):
        from tutormax.doctor import detect_running_in
        self.assertEqual(detect_running_in({"CLAUDE_CODE_ENTRYPOINT": "claude-desktop"}), "claude")
        self.assertEqual(detect_running_in({"CLAUDECODE": "1"}), "claude")
        self.assertEqual(detect_running_in({"CODEX_THREAD_ID": "abc"}), "codex")
        self.assertIsNone(detect_running_in({}))

    def test_inside_claude_desktop_counts_as_available(self):
        with patch.dict(os.environ, {"CLAUDE_CODE_ENTRYPOINT": "claude-desktop"}), \
             patch("tutormax.doctor.shutil.which", side_effect=lambda name: "/usr/bin/git" if name == "git" else None):
            checks = {c["id"]: c["status"] for c in diagnose(ROOT, ROOT)["checks"]}
        self.assertEqual(checks["ai_tools"], "pass")


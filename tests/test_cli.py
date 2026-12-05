import json
import shlex

from tests._support import TemporaryTestCase, cli
from tutormax import __version__
from tutormax.workspace import demo


class CliTest(TemporaryTestCase):
    def test_help_and_version(self):
        help_result = cli("--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        for command in ("doctor", "setup", "new-pack", "migrate", "init", "next", "confirm-scope", "demo", "request", "check", "pack", "backup", "restore", "sync", "hook"):
            self.assertIn(command, help_result.stdout)

        version_result = cli("--version")
        self.assertEqual(version_result.returncode, 0, version_result.stderr)
        self.assertEqual(version_result.stdout.strip(), __version__)

    def test_demo_request_and_check(self):
        workspace = self.temp / "probability"
        demo = cli("demo", workspace)
        self.assertEqual(demo.returncode, 0, demo.stderr)

        request = cli("request", workspace, "coverage-check")
        self.assertEqual(request.returncode, 0, request.stderr)
        report = json.loads(request.stdout)["report"]
        self.assertEqual(report["role"], "coverage-check")
        self.assertEqual(report["verdict"], "pending")

        check = cli("check", workspace)
        self.assertEqual(check.returncode, 1)
        self.assertEqual(check.stderr, "BLOCKED: Missing file: reviews/coverage-check.json | "
                                      "Missing file: reviews/math-check.json | Missing file: reviews/step-check.json\n")

    def test_codex_request_command_preserves_workspace_and_review_template(self):
        workspace = self.temp / "course with 'quote'"
        demo(workspace)
        command = cli("request", workspace, "coverage-check", "--codex-command")
        self.assertEqual(command.returncode, 0, command.stderr)
        prompt_command, _, codex = command.stdout.strip().partition(" | ")
        self.assertEqual(codex, 'codex exec -s read-only --ephemeral -c model_reasoning_effort="medium" -')
        prompt_args = shlex.split(prompt_command)[-7:]
        self.assertEqual(prompt_args, ["request", "--codex-prompt", "--pack", "01", "--", str(workspace), "coverage-check"])

        prompt = cli(*prompt_args)
        self.assertEqual(prompt.returncode, 0, prompt.stderr)
        instructions, data = prompt.stdout.split("\n\n", 1)
        self.assertIn("tutormax/agents/coverage-check.md", instructions)
        self.assertRegex(instructions, r"coverage-check-[a-f0-9]{32} for reviewer_session")
        self.assertEqual(json.loads(data), json.loads(cli("request", workspace, "coverage-check").stdout))

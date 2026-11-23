import json

from tests._support import TemporaryTestCase, cli
from tutormax import __version__


class CliTest(TemporaryTestCase):
    def test_help_and_version(self):
        help_result = cli("--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("{init,demo,request,check,pack}", help_result.stdout)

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
                                      "Missing file: reviews/math-check.json\n")

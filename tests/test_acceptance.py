import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from tests._support import ROOT, TemporaryTestCase


class AcceptanceTest(TemporaryTestCase):
    def run_acceptance(self, *args, root=ROOT, **extra_env):
        env = dict(os.environ, TMPDIR=str(self.temp), TEMP=str(self.temp), TMP=str(self.temp), **extra_env)
        return subprocess.run([sys.executable, str(root / "scripts/acceptance.py"), *map(str, args)], cwd=self.temp,
                              env=env, capture_output=True, encoding="utf-8", timeout=300)

    def assert_paths_redacted(self, report):
        for path in (ROOT, self.temp, Path(sys.executable)):
            for spelling in (str(path), str(path.resolve()), path.as_posix(), path.resolve().as_posix()):
                self.assertNotIn(spelling, report)
                self.assertNotIn(json.dumps(spelling, ensure_ascii=False)[1:-1], report)
        self.assertIn("<python> -m tutormax new-pack", report)

    def test_default_run_passes_and_cleans_up(self):
        result = self.run_acceptance()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count("**PASS**"), 8)
        self.assertIn("**8/8 PASS**", result.stdout)
        self.assertIn("第 01 包 / Pack 01 · P1.3 Quadratics", result.stdout)
        self.assertIn("有改动 · inputs/slides/slides.md", result.stdout)
        self.assertIn("第一包的作答和 ZIP 均可复核", result.stdout)
        self.assertIn("合成审查夹具", result.stdout)
        self.assertIn("跳过（未启用 `--with-codex`）", result.stdout)
        self.assert_paths_redacted(result.stdout)
        self.assertEqual(list(self.temp.iterdir()), [])

    def test_with_codex_passes_arguments_and_runs_in_the_right_copies(self):
        fake = self.temp / "fake_codex.py"
        fake.write_bytes(
            b"import json, sys\n"
            b"from pathlib import Path\n"
            b"print(json.dumps(dict(args=sys.argv[1:], cwd=str(Path.cwd()), "
            b"workspace=Path('local/quadratics/packs/01/scope.json').is_file(), "
            b"local=Path('local').exists(), git=Path('.git').exists()), ensure_ascii=False))\n"
            b"if not Path('local').exists():\n"
            b"    print('Synthetic Codex error', file=sys.stderr)\n"
            b"    sys.exit(7)\n"
        )
        if os.name == "nt":
            launcher = self.temp / "codex.cmd"
            launcher.write_bytes(b'@"%MAX_ACCEPTANCE_TEST_PYTHON%" -X utf8 "%MAX_ACCEPTANCE_TEST_STUB%" %*\r\n')
        else:
            launcher = self.temp / "codex"
            launcher.write_bytes(b'#!/bin/sh\nexec "$MAX_ACCEPTANCE_TEST_PYTHON" -X utf8 "$MAX_ACCEPTANCE_TEST_STUB" "$@"\n')
            launcher.chmod(0o755)
        report = self.temp / "report.md"
        result = self.run_acceptance("--with-codex", "--keep", "--out", report,
                                     PATH=str(self.temp) + os.pathsep + os.environ.get("PATH", ""),
                                     MAX_ACCEPTANCE_TEST_PYTHON=sys.executable, MAX_ACCEPTANCE_TEST_STUB=str(fake))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        output = report.read_text(encoding="utf-8")
        self.assert_paths_redacted(output)
        calls = [json.loads(line) for line in output.splitlines() if line.startswith('{"args":')]
        base = ["exec", "-s", "read-only", "--skip-git-repo-check"]
        self.assertEqual(calls, [dict(args=[*base, "继续"], cwd="<repo>", workspace=True, local=True, git=False),
                                 dict(args=[*base, "你能做什么？"], cwd="<repo>", workspace=False, local=False, git=False)])
        self.assertIn("Exit code 7", output)
        self.assertIn("Synthetic Codex error", output)
        kept = list(self.temp.glob("max-acceptance-*"))
        self.assertEqual(len(kept), 1)
        self.assertIn(str(kept[0]), result.stderr)
        self.assertTrue((kept[0] / "fresh-session/local/quadratics/packs/01/scope.json").is_file())
        self.assertFalse((kept[0] / "no-git/local").exists())

    def test_failed_check_reports_reason_and_continues(self):
        checkout = self.temp / "test checkout"
        shutil.copytree(ROOT, checkout, ignore=shutil.ignore_patterns(".git", "local", "build", "__pycache__"))
        (checkout / "AGENTS.md").unlink()
        sentinel = checkout / "local/unrelated-workspace/scope.json"
        sentinel.parent.mkdir(parents=True)
        sentinel.write_bytes(b"{}\n")
        result = self.run_acceptance(root=checkout)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count("**PASS**"), 7)
        self.assertIn("**FAIL** · 缺少 / Missing AGENTS.md", result.stdout)
        self.assertIn("**7/8 PASS**", result.stdout)
        self.assert_paths_redacted(result.stdout)
        self.assertEqual(sentinel.read_bytes(), b"{}\n")
        self.assertEqual(list(self.temp.iterdir()), [checkout])

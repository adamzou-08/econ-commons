import json
import os
import shutil
import subprocess
import unittest

from tests._support import ROOT, TemporaryTestCase, cli, copy_max_sources, example


def bash_input(command):
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}) + "\n"


class HooksTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        copy_max_sources(self.temp)
        self.privacy = self.temp / "scripts/privacy_check.py"

    def run_hook(self, event, payload, *args):
        return cli("hook", event, *args, cwd=self.temp, input=payload)

    def install_privacy_check(self):
        self.privacy.parent.mkdir()
        shutil.copyfile(ROOT / "scripts/privacy_check.py", self.privacy)

    def test_startup_passes_on_exception(self):
        result = self.run_hook("session-start", '{"cwd": null}')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(result.stderr)
        self.assertEqual(len(result.stdout.splitlines()), 1)

    def test_first_time_and_continue_point_to_the_derived_step(self):
        shutil.copyfile(ROOT / "pyproject.toml", self.temp / "pyproject.toml")
        self.assertEqual(cli("sync", cwd=self.temp).returncode, 0)
        payload = {"hook_event_name": "SessionStart", "cwd": str(self.temp)}
        first = self.run_hook("session-start", json.dumps(payload))
        self.assertEqual(first.returncode, 0)
        self.assertIn("第一次使用", first.stdout)
        self.assertIn('Say "Start Max".', first.stdout)
        example(self.temp / "local")
        for source in ("startup", "resume", "clear"):
            for client in ("claude", "codex"):
                with self.subTest(source=source, client=client):
                    result = self.run_hook("session-start", json.dumps({**payload, "source": source}), "--client", client)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    message = (json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
                               if client == "codex" else result.stdout)
                    self.assertIn("上次停在：第 4 步 确认范围", message)
                    self.assertIn('Say "Continue". Last stop: step 4 Confirm scope.', message)
        shutil.copytree(self.temp / "local/probability", self.temp / "local/second")
        choose = self.run_hook("session-start", json.dumps(payload))
        self.assertIn("上次停在：第 2 步 选择课程", choose.stdout)
        self.assertIn("local/probability, local/second", choose.stdout)

    def test_startup_lists_missing_reports_and_can_wrap_codex_context(self):
        local = self.temp / "local"
        workspace = example(local)
        (workspace / "reviews/coverage-check.json").write_bytes(b"{}\n")
        payload = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(self.temp)})
        result = self.run_hook("session-start", payload)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("local/probability", result.stdout)
        self.assertIn("reviews/math-check.json", result.stdout)
        self.assertNotIn("coverage-check.json", result.stdout)
        codex = self.run_hook("session-start", payload, "--client", "codex")
        self.assertEqual(codex.returncode, 0, codex.stderr)
        self.assertEqual(json.loads(codex.stdout)["hookSpecificOutput"],
                         {"hookEventName": "SessionStart", "additionalContext": result.stdout.rstrip("\n")})

    def test_other_commands_pass_without_a_privacy_checker(self):
        for command in ("git status", "git commit-tree HEAD", 'echo "git commit"', "echo '&&' git push", "ls"):
            with self.subTest(command=command):
                result = self.run_hook("pre-commit-guard", bash_input(command))
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_clean_commit_and_push_pass(self):
        self.install_privacy_check()
        for command in ("git commit -m 'lesson update'", "git push"):
            with self.subTest(command=command):
                result = self.run_hook("pre-commit-guard", bash_input(command))
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))

    def test_privacy_violations_block_compound_and_windows_commands(self):
        self.install_privacy_check()
        (self.temp / "handout.pdf").write_bytes(b"test fixture")
        for command in ("git status && git commit -m review", "git status # comment\ngit push",
                        r'& "C:\Program Files\Git\cmd\git.exe" -C "course folder" push'):
            with self.subTest(command=command):
                result = self.run_hook("pre-commit-guard", bash_input(command), "--client", "codex")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertEqual(result.stdout, "")
                self.assertIn("handout.pdf", result.stderr)
                self.assertIn("Move the listed files", result.stderr)

    def test_unavailable_privacy_check_blocks(self):
        result = self.run_hook("pre-commit-guard", bash_input("git push"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("doctor", result.stderr)
        self.privacy.parent.mkdir()
        self.privacy.write_bytes(b'raise RuntimeError("checker crashed")\n')
        crashed = self.run_hook("pre-commit-guard", bash_input("git commit"))
        self.assertEqual(crashed.returncode, 2)
        self.assertIn("doctor", crashed.stderr)

    @unittest.skipIf(os.name == "nt", "The POSIX hook launcher uses sh")
    def test_posix_launcher_python_fallback_and_exit_codes(self):
        launcher = self.temp / "tutormax/run_hook.sh"
        shims = self.temp / "python-shims"
        shims.mkdir()
        env = {**os.environ, "PATH": str(shims)}

        def launch(policy, event, payload):
            return subprocess.run(["/bin/sh", launcher, policy, event], cwd=self.temp, input=payload,
                                  env=env, capture_output=True, encoding="utf-8")

        startup = launch("allow", "session-start", "{}\n")
        self.assertEqual((startup.returncode, startup.stdout, startup.stderr), (0, "", ""))
        guard = launch("block", "pre-commit-guard", bash_input("git push"))
        self.assertEqual(guard.returncode, 2)
        self.assertIn("doctor", guard.stderr)

        py = shims / "py"
        py.write_bytes(b'#!/bin/sh\n[ "$1" = -3 ] || exit 1\nshift\n[ "$1" = -c ] && exit 0\n'
                       b'IFS= read -r payload\nprintf "%s\\n" "$payload" >&2\nexit 2\n')
        py.chmod(0o755)
        payload = bash_input("git push")
        result = launch("block", "pre-commit-guard", payload)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, "", payload))

    @unittest.skipUnless(os.name == "nt", "The Windows hook launcher uses cmd.exe")
    def test_windows_launcher_passes_stdin_and_block_status(self):
        launcher = ["cmd.exe", "/d", "/c", r"tutormax\run_hook.cmd", "block", "pre-commit-guard", "--client", "codex"]
        clean = subprocess.run(launcher, cwd=self.temp, input=bash_input("git status"),
                               capture_output=True, encoding="utf-8")
        self.assertEqual((clean.returncode, clean.stdout, clean.stderr), (0, "", ""))
        blocked = subprocess.run(launcher, cwd=self.temp, input=bash_input("git push"),
                                 capture_output=True, encoding="utf-8")
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("doctor", blocked.stderr)

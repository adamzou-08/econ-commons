import json
import re

from tests._support import TemporaryTestCase, cli, copy_max_sources, save
from tutormax.sync import generated_files


class SyncTest(TemporaryTestCase):
    def test_repository_generated_files_match_sources(self):
        result = cli("sync", "--check")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_sync_is_idempotent_and_preserves_settings(self):
        copy_max_sources(self.temp)
        settings = self.temp / ".claude/settings.json"
        settings.parent.mkdir()
        extra = {"env": {"MAX_FIXTURE": "keep"}, "permissions": {"deny": ["Edit"]}}
        save(settings, {**extra, "hooks": {"Stop": []}})

        first = cli("sync", cwd=self.temp)
        self.assertEqual(first.returncode, 0, first.stderr)
        actual = json.loads(settings.read_bytes())
        self.assertEqual({key: actual[key] for key in extra}, extra)
        self.assertEqual(set(actual["hooks"]), {"SessionStart", "PreToolUse"})
        self.assertEqual(actual["hooks"]["PreToolUse"][0]["matcher"], "Bash")
        codex = json.loads((self.temp / ".codex/hooks.json").read_bytes())
        for config in (actual, codex):
            groups = config["hooks"]["SessionStart"]
            for source in ("startup", "resume", "clear", "compact", "fork", "restartup", "cleared"):
                with self.subTest(source=source):
                    matches = [group for group in groups if re.search(group["matcher"], source)]
                    self.assertEqual(len(matches), int(source in ("startup", "resume", "clear")))
        handler = codex["hooks"]["PreToolUse"][0]["hooks"][0]
        self.assertIn("run_hook.cmd", handler["commandWindows"])
        self.assertIn("run_hook.sh", handler["command"])
        self.assertGreater(handler["timeout"], 30)
        self.assertIn('sandbox_mode = "read-only"', (self.temp / ".codex/agents/math-check.toml").read_text(encoding="utf-8"))

        paths = [self.temp / relative for relative in generated_files(self.temp)]
        before = [(path.read_bytes(), path.stat().st_mtime_ns) for path in paths]
        second = cli("sync", cwd=self.temp)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual([(path.read_bytes(), path.stat().st_mtime_ns) for path in paths], before)
        self.assertEqual(cli("sync", "--check", cwd=self.temp).returncode, 0)

    def test_check_detects_stale_and_missing_files_without_writing(self):
        copy_max_sources(self.temp)
        self.assertEqual(cli("sync", cwd=self.temp).returncode, 0)
        old = self.temp / ".claude/skills/max-review/SKILL.md"
        missing = self.temp / ".agents/skills/max-new-course/SKILL.md"
        old.write_bytes(b"stale\n")
        missing.unlink()
        mtime = old.stat().st_mtime_ns

        result = cli("sync", "--check", cwd=self.temp)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(old.relative_to(self.temp).as_posix(), result.stderr)
        self.assertIn(missing.relative_to(self.temp).as_posix(), result.stderr)
        self.assertEqual(old.read_bytes(), b"stale\n")
        self.assertEqual(old.stat().st_mtime_ns, mtime)
        self.assertFalse(missing.exists())

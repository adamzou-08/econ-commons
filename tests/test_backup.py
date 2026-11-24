import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from tests._support import ROOT, TemporaryTestCase, cli, example, report_fixtures
from tutormax.backup import backup_workspace, restore_workspace
from tutormax.portable import digest, json_bytes


def contents(workspace):
    return {path.relative_to(workspace).as_posix(): path.read_bytes()
            for path in workspace.rglob("*") if path.is_file()}


class BackupTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.workspace = example(self.temp)
        self.destination = self.temp / "备份 目录"

    def backup(self, *options):
        before = set(self.destination.glob("*.zip"))
        result = cli("backup", self.workspace, "--to", self.destination, *options)
        self.assertEqual(result.returncode, 0, result.stderr)
        paths = set(self.destination.glob("*.zip")) - before
        self.assertEqual(len(paths), 1)
        path = paths.pop()
        self.assertIn(str(path), result.stdout)
        self.assertIn(f"{path.stat().st_size} 字节 / bytes", result.stdout)
        self.assertIn("cloud drive", result.stdout)
        return path

    def test_round_trip_and_list_with_unicode_and_spaces(self):
        self.workspace = self.workspace.rename(self.temp / "概率 课")
        report_fixtures(self.workspace)
        (self.workspace / "inputs/中文 讲义.txt").write_bytes(b"\x00handout\r\n\xff")
        (self.workspace / "notes/未写 笔记").mkdir(parents=True)
        (self.workspace / "manifest.json").write_bytes(b"user file")
        original = contents(self.workspace)
        hashes = {name: hashlib.sha256(data).hexdigest() for name, data in original.items()}
        path = self.backup()
        self.assertRegex(path.name, r"^概率-课-backup-\d{8}T\d{6}\.\d{6}Z\.zip$")
        with ZipFile(path) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["files"], {
                name: {"sha256": hashes[name], "bytes": len(data)} for name, data in original.items()
            })
            for name, data in original.items():
                self.assertEqual(archive.read("workspace/" + name), data)

        (self.destination / "unrelated.zip").write_bytes(b"not a backup")
        listing = cli("backup", "--list", "--to", self.destination)
        self.assertEqual(listing.returncode, 0, listing.stderr)
        self.assertIn(f"UTC | {path.stat().st_size} 字节 / bytes | {len(original)} 个文件 / files | {path}",
                      listing.stdout)
        self.assertNotIn("unrelated.zip", listing.stdout)

        target = self.temp / "恢复 后"
        result = cli("restore", path, target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f'python3 -m tutormax doctor --workspace "{target}"', result.stdout)
        recovered = contents(target)
        self.assertEqual(recovered, original)
        self.assertEqual({name: hashlib.sha256(data).hexdigest() for name, data in recovered.items()}, hashes)
        self.assertTrue((target / "notes/未写 笔记").is_dir())
        before, after = cli("check", self.workspace), cli("check", target)
        self.assertEqual(before.returncode, 0, before.stderr)
        self.assertEqual((after.returncode, after.stdout, after.stderr), (0, before.stdout, before.stderr))

    def test_backup_excludes_only_cache_and_optional_exports(self):
        originals = {"inputs/build/lecture.txt", "inputs/exports/lesson.zip", "notes/notes.txt", "exports/personal.zip"}
        caches = {".cache/index", "build/output", "dist/output", "notes/__pycache__/note.pyc"}
        exported = {"packs/01/exports/lesson.zip", "packs/02/exports/other.zip"}
        for name in originals | caches | exported:
            path = self.workspace / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"sample")
        expected = set(contents(self.workspace)) - caches - exported
        with ZipFile(self.backup()) as archive:
            self.assertEqual(set(json.loads(archive.read("manifest.json"))["files"]), expected)
        with ZipFile(self.backup("--include-exports")) as archive:
            self.assertEqual(set(json.loads(archive.read("manifest.json"))["files"]), expected | exported)

    def test_corrupt_zip_and_tampered_manifest_are_rejected_before_restore(self):
        bad = self.temp / "corrupt.zip"
        bad.write_bytes(b"PK\x03\x04broken")
        target = self.temp / "new-parent" / "restored"
        result = cli("restore", bad, target)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not read backup ZIP", result.stderr)
        self.assertFalse(target.parent.exists())

        with ZipFile(self.backup()) as archive:
            members = {name: archive.read(name) for name in archive.namelist()}
            comment = archive.comment
        target.parent.mkdir()
        target.mkdir()
        original = target / "original.txt"
        original.write_bytes(b"do not move")
        manifest = json.loads(members["manifest.json"])
        manifest["files"]["packs/01/scope.json"]["sha256"] = "0" * 64
        members["manifest.json"] = json_bytes(manifest)
        for seal, error in ((comment, "Backup manifest checksum differs"),
                            (digest(members["manifest.json"]).encode("ascii"), "Backup file verification failed")):
            with self.subTest(error=error):
                with ZipFile(bad, "w") as archive:
                    for name, data in members.items():
                        archive.writestr(name, data)
                    archive.comment = seal
                result = cli("restore", bad, target, "--force")
                self.assertEqual(result.returncode, 1)
                self.assertIn(error, result.stderr)
                self.assertEqual(original.read_bytes(), b"do not move")
                self.assertEqual(list(target.parent.iterdir()), [target])

    def test_rejects_traversal_and_links(self):
        path = self.backup()
        with ZipFile(path) as archive:
            members = {name: archive.read(name) for name in archive.namelist()}
            comment = archive.comment
        link = ZipInfo("workspace/link")
        link.create_system = 3
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        bad = self.temp / "unsafe.zip"
        target = self.temp / "restored"
        cases = [
            ("../outside.txt", "Unsafe backup path"),
            ("workspace/../outside.txt", "Unsafe backup path"),
            ("/outside.txt", "Unsafe backup path"),
            (r"workspace\..\outside.txt", "Unsafe backup path"),
            ("workspace/C:/outside.txt", "Unsafe backup path"),
            ("workspace/NUL.txt", "Unsafe backup path"),
            (link, "Backup contains a link"),
        ]
        for member, error in cases:
            with self.subTest(member=member):
                with ZipFile(bad, "w") as archive:
                    for name, data in members.items():
                        archive.writestr(name, data)
                    archive.writestr(member, b"../outside.txt")
                    archive.comment = comment
                result = cli("restore", bad, target)
                self.assertEqual(result.returncode, 1)
                self.assertIn(error, result.stderr)
                self.assertFalse(target.exists())
                self.assertFalse((self.temp / "outside.txt").exists())

    def test_force_preserves_prior_workspace(self):
        path = self.backup()
        target = self.temp / "restored"
        target.mkdir()
        self.assertEqual(cli("restore", path, target).returncode, 0)
        self.assertTrue((target / "packs/01/reviews").is_dir())
        (target / "original.txt").write_bytes(b"original")
        original = contents(target)
        refused = cli("restore", path, target)
        self.assertEqual(refused.returncode, 1)
        self.assertIn("The destination is not empty", refused.stderr)
        self.assertEqual(contents(target), original)

        result = cli("restore", path, target, "--force")
        self.assertEqual(result.returncode, 0, result.stderr)
        preserved, = self.temp.glob("restored.before-restore-*")
        self.assertIn(str(preserved), result.stdout)
        self.assertEqual(contents(preserved), original)
        self.assertEqual(contents(target), contents(self.workspace))

    def test_failed_install_puts_prior_workspace_back(self):
        path = self.backup()
        target = self.temp / "restored"
        target.mkdir()
        (target / "original.txt").write_bytes(b"original")
        rename = Path.rename

        def fail_install(source, destination):
            if source.name == "workspace" and destination == target:
                raise PermissionError("simulated install failure")
            return rename(source, destination)

        with patch.object(Path, "rename", fail_install):
            with self.assertRaisesRegex(PermissionError, "simulated install failure"):
                restore_workspace(path, target, force=True)
        self.assertEqual(contents(target), {"original.txt": b"original"})
        self.assertEqual(list(self.temp.glob("restored.before-restore-*")), [])

    def test_failed_readback_leaves_no_backup(self):
        with patch("tutormax.backup.verify_files", side_effect=ValueError("simulated verification failure")):
            with self.assertRaisesRegex(ValueError, "simulated verification failure"):
                backup_workspace(self.workspace, self.destination)
        self.assertEqual(list(self.destination.iterdir()), [])

    def test_default_destination_and_utf8_with_ascii_console_encoding(self):
        home = self.temp / "临时 主目录"
        env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), PYTHONIOENCODING="ascii:strict")

        def run(*args):
            return subprocess.run([sys.executable, "-B", "-m", "tutormax", *map(str, args)],
                                  cwd=ROOT, env=env, capture_output=True, encoding="utf-8")

        made = run("backup", self.workspace)
        self.assertEqual(made.returncode, 0, made.stderr)
        path, = (home / "EconCommonsBackups").glob("*.zip")
        self.assertIn(f"备份位置 / Backup location  {path}", made.stdout)
        listing = run("backup", "--list")
        self.assertEqual(listing.returncode, 0, listing.stderr)
        self.assertIn(str(path), listing.stdout)
        blocked = run("backup", self.temp / "不存在")
        self.assertEqual(blocked.returncode, 1)
        self.assertIn("操作未完成", blocked.stderr)
        self.assertIn("不存在", blocked.stderr)

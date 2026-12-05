import json
import shlex
import shutil
from pathlib import Path
from unittest.mock import patch

from tests._support import ROOT, TemporaryTestCase, cli, save
from tutormax.course import DOCUMENTS, IMPORTED_STYLE, STYLE
from tutormax.migrate import migrate
from tutormax.portable import digest, json_bytes
from tutormax.review import ROLES


def tree(home):
    return {p.relative_to(home).as_posix(): (p.read_bytes() if p.is_file() else None) for p in home.rglob("*")}


class MigrationTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.home = self.temp / "old course"
        shutil.copytree(ROOT / "examples/probability", self.home)
        (self.home / "reviews").mkdir()

    def old_reports(self, fingerprints):
        scope = json.loads((self.home / "scope.json").read_bytes())
        for role in ROLES:
            rows = []
            data = dict(schema=1, role=role, reviewer_session="synthetic-" + role, verdict="pass",
                        unresolved=[], snapshot=digest(json_bytes(fingerprints)), items=rows)
            if role == "coverage-check":
                data["source_checks"] = [dict(id=r["id"], read_range="Sections 1–2", finding="Checked headings")
                                         for r in scope["sources"]]
                for i, target in enumerate(scope["targets"], 1):
                    rows.append(dict(id=target["id"], status="verified", evidence="Synthetic coverage",
                                     refs=target["refs"], units=[f"U{i}"], questions=[f"Q{i}"],
                                     claims=[dict(unit=f"U{i}", claim="Synthetic result", **target["refs"][0])]))
                data["inventory"] = [dict(**t["refs"][0], requirement="Synthetic case", covered_by=t["id"])
                                     for t in scope["targets"]]
            elif role == "step-check":
                data["gaps"] = []
                for key in ("U1", "U2"):
                    rows.append(dict(id=key, status="verified", evidence="Synthetic step check"))
            else:
                for key in ("U1", "U2", "Q1", "Q2"):
                    rows.append(dict(id=key, status="verified", evidence="Synthetic maths check"))
            save(self.home / "reviews" / (role + ".json"), data)

    def test_legacy_pass_with_and_without_saved_confirmation_has_identical_snapshot(self):
        source_names = ["inputs/outline.md", "inputs/slides.md"]
        hashes = {name: digest((self.home / name).read_bytes()) for name in source_names}
        for recorded in (False, True):
            with self.subTest(recorded=recorded):
                original = self.home
                self.home = self.temp / f"case-{recorded}"
                shutil.copytree(original, self.home)
                scope_path = self.home / "scope.json"
                scope = json.loads(scope_path.read_bytes())
                if recorded:
                    scope["confirmed_inputs"] = dict(hashes, sources=digest(json_bytes(scope["sources"])),
                                                     targets=digest(json_bytes(scope["targets"])))
                    save(scope_path, scope)
                names = ["scope.json", *DOCUMENTS, "pedagogy.md", *source_names]
                frozen = {name: digest((self.home / name).read_bytes()) for name in names}
                self.old_reports(frozen)
                for name in ("sessions/notes.md", "media/video.mp4", "animations/example.py", "exports/old.zip",
                             "learner/events.jsonl", "inputs/private.md", "user-notes.md"):
                    path = self.home / name
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(b"Original bytes\r\n")
                save(self.home / "progress.json", dict(tool_choices=[], tools=False, notes=["Keep me"]))
                before = tree(self.home)
                check = cli("check", self.home)
                self.assertEqual(check.returncode, 0, check.stderr)
                self.assertIn(digest(json_bytes(frozen)), check.stdout)
                self.assertEqual(cli("migrate", self.home).returncode, 0)
                after = cli("check", self.home, "--pack", "01")
                self.assertEqual((after.returncode, after.stdout, after.stderr), (0, check.stdout, check.stderr))
                report = json.loads(cli("request", self.home, "coverage-check").stdout)
                self.assertEqual(report["report"]["fingerprints"], frozen)
                self.assertEqual(report["pedagogy"], ["pedagogy.md"])
                for name, data in before.items():
                    if data is None:
                        continue
                    moved = name.split("/")[0] in {"scope.json", *DOCUMENTS, "reviews", "exports", "sessions",
                                                  "animations", "media", "learner"}
                    path = self.home / "packs/01" / name if moved else self.home / name
                    self.assertEqual(path.read_bytes(), data, name)
                course = json.loads((self.home / "course.json").read_bytes())
                self.assertEqual(course["migrated_from"], 1)
                self.assertEqual(course["sources"], scope["sources"])
                self.assertEqual(course["course"], scope["course"])
                self.assertEqual(course["author_session"], scope["author_session"])
                self.assertEqual(course["setup"], {"learner": "done", "tools": "done"})
                self.assertFalse((self.home / "scope.json").exists())
                migrated = tree(self.home)
                repeated = cli("migrate", self.home)
                self.assertEqual(repeated.returncode, 0, repeated.stderr)
                self.assertIn("已经是课程主页", repeated.stdout)
                self.assertEqual(tree(self.home), migrated)
                (self.home / source_names[0]).write_bytes(b"Edited syllabus\n")
                self.assertIn("confirm-scope", cli("check", self.home).stderr)
                self.home = original

    def test_next_only_suggests_migration_and_blocked_reviews_stay_blocked(self):
        before = tree(self.home)
        mtimes = {p: p.stat().st_mtime_ns for p in self.home.rglob("*")}
        result = cli("next", self.home, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        state = json.loads(result.stdout)
        self.assertEqual(state["current"]["id"], "migrate")
        self.assertEqual(shlex.split(state["commands"][0])[-2:], ["migrate", self.home.as_posix()])
        self.assertEqual(tree(self.home), before)
        self.assertEqual(mtimes, {p: p.stat().st_mtime_ns for p in self.home.rglob("*")})
        old = cli("check", self.home)
        self.assertNotEqual(old.returncode, 0)
        migrate(self.home)
        new = cli("check", self.home)
        self.assertEqual(new.returncode, old.returncode)
        self.assertIn("confirm-scope", new.stderr)
        self.assertNotIn("migrated_confirmed_inputs", json.loads((self.home / "course.json").read_bytes()))
        self.assertEqual(cli("confirm-scope", self.home).returncode, 0)
        self.assertEqual(cli("check", self.home).stderr, old.stderr)

    def test_relative_spelling_stages_beside_the_course_and_preserves_separate_segments(self):
        earlier = self.temp / "previous"
        shutil.copytree(self.home, earlier)
        untouched = tree(earlier)
        path = self.home / "scope.json"
        scope = json.loads(path.read_bytes())
        scope["previous"] = earlier.name
        save(path, scope)
        raw = path.read_bytes()
        migrate(self.home / "inputs" / "..")
        self.assertEqual(tree(earlier), untouched)
        self.assertEqual((self.home / "packs/01/scope.json").read_bytes(), raw)
        migrate(earlier)
        for home in (earlier, self.home):
            self.assertTrue((home / "course.json").is_file())
            self.assertEqual([p.name for p in (home / "packs").iterdir()], ["01"])

    def test_ready_made_migration_preserves_manifest_and_confirms_imported_style(self):
        (self.home / "pedagogy").mkdir()
        style = (ROOT / "pro/common/TEACHING_SKILL.md").read_bytes()
        (self.home / "pedagogy/11_TEACHING_SKILL.md").write_bytes(style)
        manifest = dict(id="starter", version="1", pending=[], files={IMPORTED_STYLE: {"sha256": digest(style)}})
        save(self.home / "pack.json", manifest)
        migrate(self.home)
        course = json.loads((self.home / "course.json").read_bytes())
        self.assertEqual(course["route"], "ready-made:starter")
        self.assertEqual(course["setup"], {"style": "done"})
        self.assertEqual(course["cadence"], {})
        self.assertEqual((self.home / STYLE).read_bytes(), style)
        self.assertEqual((self.home / "pack.json").read_bytes(), json_bytes(manifest))
        self.assertEqual(json.loads(cli("pedagogy", self.home, "--status", "--json").stdout)["status"], "confirmed")

    def test_locally_edited_imported_style_needs_confirmation(self):
        (self.home / "pedagogy").mkdir()
        style = (ROOT / "pro/common/TEACHING_SKILL.md").read_bytes()
        edited = style + b"\nPrivate course preference\n"
        (self.home / IMPORTED_STYLE).write_bytes(edited)
        save(self.home / "pack.json", dict(id="starter", version="1", pending=[],
                                           files={IMPORTED_STYLE: {"sha256": digest(style)}}))
        migrate(self.home)
        course = json.loads((self.home / "course.json").read_bytes())
        self.assertNotIn("style", course["setup"])
        self.assertNotIn("pedagogy_confirmed", course)
        self.assertEqual((self.home / STYLE).read_bytes(), edited)
        self.assertEqual(json.loads(cli("pedagogy", self.home, "--status", "--json").stdout)["status"], "draft")
        self.assertEqual(cli("pedagogy", self.home, "--confirm").returncode, 0)

    def test_staging_and_install_failures_keep_original_unchanged(self):
        before = tree(self.home)
        rename = Path.rename

        def fail_install(source, target):
            if target == self.home.resolve() and source.name == "ready":
                raise PermissionError("install failed")
            return rename(source, target)

        for failure in (patch("tutormax.migrate.write_atomic", side_effect=OSError("staging failed")),
                        patch.object(Path, "rename", fail_install)):
            with failure, self.assertRaises(OSError):
                migrate(self.home)
            self.assertEqual(tree(self.home), before)
            self.assertEqual(list(self.temp.iterdir()), [self.home])

    def test_bad_json_unsafe_registrations_and_symlinks_do_not_change_original(self):
        scope = self.home / "scope.json"
        original = scope.read_bytes()
        for invalid in (b"{", b"[]", b"\xff", b"[" * 2000 + b"]" * 2000):
            scope.write_bytes(invalid)
            before = tree(self.home)
            self.assertNotEqual(cli("migrate", self.home).returncode, 0)
            self.assertEqual(tree(self.home), before)
        data = json.loads(original)
        for name in ("../escape", "/absolute", r"folder\outside", "C:drive"):
            data["sources"][0]["file"] = name
            save(scope, data)
            before = tree(self.home)
            self.assertNotEqual(cli("migrate", self.home).returncode, 0)
            self.assertEqual(tree(self.home), before)
        scope.write_bytes(original)
        outside = self.temp / "outside"
        outside.mkdir()
        linked = self.home / "inputs/linked"
        try:
            linked.symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("Directory symlinks unavailable")
        result = cli("migrate", self.home)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Symlink", result.stderr)
        self.assertTrue(linked.is_symlink())
        self.assertFalse((self.home / "course.json").exists())
        self.assertEqual(list(outside.iterdir()), [])

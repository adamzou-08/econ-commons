import json
from unittest.mock import patch

from tests._support import TemporaryTestCase, cli, save
from tutormax.portable import write_atomic
from tutormax.workspace import DOCUMENTS, init


class ContinueWorkspaceTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.previous = self.temp / "previous"
        self.target = self.temp / "new"
        init(self.previous, "Algebra practice", "en", "original-author")

    def continue_cli(self, *options, target=None, previous=None):
        return cli("init", target or self.target, "--continue-from", previous or self.previous,
                   "--author-session", "new-author", *options)

    def previous_file(self, name, data):
        path = self.previous / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def set_sources(self, *rows):
        path = self.previous / "scope.json"
        scope = json.loads(path.read_bytes())
        scope["sources"] = list(rows)
        save(path, scope)

    def file_bytes(self, workspace):
        return {path.relative_to(workspace).as_posix(): path.read_bytes()
                for path in workspace.rglob("*") if path.is_file()}

    def test_continuation_preserves_source_bytes_and_resets_lesson(self):
        sources = [
            dict(id="S", kind="syllabus", file="outline.md"),
            dict(id="R9", kind="reference", file="reference/handbook.dat", label="Optional reading"),
            dict(id="N", kind="personal-note", file="notes/my approach.md"),
            dict(id="SL", kind="slides", file="slides.md"),
        ]
        for i, source in enumerate(sources):
            self.previous_file("inputs/" + source["file"], bytes([i, 255, 10]))
        self.set_sources(*sources)
        path = self.previous / "scope.json"
        scope = json.loads(path.read_bytes())
        scope.update(confirmed=True, confirmed_inputs={"sources": "previous fingerprint"},
                     targets=[dict(id="T1", label="Old goal")], label="Old label", previous="older")
        save(path, scope)
        save(self.previous / "progress.json", dict(language="zh", tools=True, notes=["Old note"]))
        kept = {
            "pedagogy.md": b"Start with an example.\n",
            "pedagogy/basics.md": b"Basic method\n",
            "pedagogy/nested/another.md": b"Another method\n",
            "pack.json": b'{"id": "algebra", "version": "1", "pending": []}\n',
        }
        for name, data in kept.items():
            self.previous_file(name, data)
        (self.previous / "pedagogy/nested/empty").mkdir()
        for name in (*DOCUMENTS, "reviews/coverage-check.json", "exports/lesson.zip", "sessions/snapshot.json",
                     "learner/events.jsonl", "inputs/unregistered.md"):
            self.previous_file(name, b"Only in the previous segment.\n")
        original = self.file_bytes(self.previous)

        result = self.continue_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("课程 / Course · Algebra practice", result.stdout)
        self.assertIn("语言 / Language · en", result.stdout)
        self.assertIn("讲法文件数 / Teaching files copied · 3", result.stdout)
        for source in sources[:-1]:
            self.assertIn(f"{source['id']} · {source['file']}", result.stdout)
            kept["inputs/" + source["file"]] = original["inputs/" + source["file"]]
        self.assertIn("Slides kept in the previous segment · SL", result.stdout)
        self.assertIn("放这一段的课件", result.stdout)
        self.assertIn("Add the slides for this segment", result.stdout)
        self.assertEqual(json.loads((self.target / "scope.json").read_bytes()), {
            "schema": 1, "course": "Algebra practice", "language": "en", "author_session": "new-author",
            "confirmed": False, "sources": sources[:-1], "targets": [], "previous": "previous",
        })
        self.assertEqual(json.loads((self.target / "progress.json").read_bytes()),
                         {"language": "en", "tools": True, "notes": []})
        self.assertEqual(self.file_bytes(self.target), {
            **kept, **dict.fromkeys(DOCUMENTS, b""), ".gitignore": b"*\n",
            "progress.json": (self.target / "progress.json").read_bytes(),
            "scope.json": (self.target / "scope.json").read_bytes(),
        })
        self.assertTrue((self.target / "pedagogy/nested/empty").is_dir())
        self.assertEqual(list((self.target / "reviews").iterdir()), [])
        for folder in ("exports", "sessions", "learner"):
            self.assertFalse((self.target / folder).exists())

        override = self.temp / "override"
        result = self.continue_cli("--language", "fr", target=override)
        self.assertEqual(result.returncode, 0, result.stderr)
        for file in ("scope.json", "progress.json"):
            self.assertEqual(json.loads((override / file).read_bytes())["language"], "fr")
        self.assertEqual(self.file_bytes(self.previous), original)

    def test_only_boolean_tool_preferences_carry_over(self):
        for i, (tools, expected) in enumerate(((False, False), (0, None), ("true", None), (None, None))):
            with self.subTest(tools=tools):
                save(self.previous / "progress.json", {"tools": tools, "notes": ["old"]})
                target = self.temp / f"tools-{i}"
                result = self.continue_cli(target=target)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIs(json.loads((target / "progress.json").read_bytes())["tools"], expected)

    def test_init_routes_are_mutually_exclusive_and_need_an_author(self):
        for options in (("--course", "Algebra"), ("--from-pack", "algebra")):
            result = self.continue_cli(*options)
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertFalse(self.target.exists())
        result = cli("init", self.target, "--continue-from", self.previous)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("--author-session", result.stderr)
        self.assertFalse(self.target.exists())
        result = cli("init", self.target, "--course", "Algebra", "--author-session", "author")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads((self.target / "scope.json").read_bytes())["language"], "zh")

    def test_rejects_non_siblings_existing_target_and_same_workspace(self):
        non_sibling = self.temp / "other" / "new"
        result = self.continue_cli(target=non_sibling)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("同一个父目录", result.stderr)
        self.assertIn("same parent folder", result.stderr)
        self.assertFalse(non_sibling.parent.exists())

        self.target.mkdir()
        result = self.continue_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(list(self.target.iterdir()), [])

        before = self.file_bytes(self.previous)
        result = self.continue_cli(target=self.previous)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("different workspace", result.stderr)
        self.assertEqual(self.file_bytes(self.previous), before)

    def test_previous_slides_are_listed_but_never_read(self):
        self.set_sources(dict(id="S1", kind="syllabus", file="outline.md"),
                         dict(id="SL", kind="slides", file="deleted deck.pdf"))
        self.previous_file("inputs/outline.md", b"Outline\n")
        result = self.continue_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("SL", result.stdout)
        scope = json.loads((self.target / "scope.json").read_bytes())
        self.assertEqual([row["id"] for row in scope["sources"]], ["S1"])
        self.assertFalse((self.target / "inputs/deleted deck.pdf").exists())

    def test_rejects_missing_and_empty_registered_sources(self):
        for kind in ("syllabus", "reference", "personal-note"):
            self.set_sources(dict(id="M1", kind=kind, file="missing.md"))
            path = self.previous / "inputs/missing.md"
            for data, message in ((None, "Missing file"), (b"", "source file is empty")):
                with self.subTest(kind=kind, data=data):
                    if data is not None:
                        path.write_bytes(data)
                    before = sorted(self.temp.iterdir())
                    result = self.continue_cli()
                    self.assertEqual(result.returncode, 1, result.stderr)
                    for fragment in ("M1", "inputs/missing.md", message):
                        self.assertIn(fragment, result.stderr)
                    self.assertEqual(sorted(self.temp.iterdir()), before)
            path.unlink()

    def test_rejects_symlinks_without_creating_workspace(self):
        external = self.temp / "external"
        external.mkdir()
        file = external / "syllabus.md"
        file.write_bytes(b"Registered input\n")
        self.set_sources(dict(id="S1", kind="syllabus", file=file.name))
        alias = self.temp / "previous-alias"
        cases = (
            (alias, self.previous, alias),
            (self.previous / "inputs" / file.name, file, self.previous),
            (self.previous / "inputs", external, self.previous),
            (self.previous / "pedagogy/nested/link", external, self.previous),
            (self.previous / "pedagogy/nested/linked.md", file, self.previous),
        )
        self.previous_file("pedagogy/nested/safe.md", b"Ordinary teaching file\n")
        for link, destination, previous in cases:
            with self.subTest(link=link.name):
                replaced_inputs = link.name == "inputs"
                if replaced_inputs:
                    link.rmdir()
                try:
                    link.symlink_to(destination, target_is_directory=destination.is_dir())
                except OSError:
                    if replaced_inputs:
                        link.mkdir()
                        (link / file.name).write_bytes(file.read_bytes())
                    self.skipTest("Creating symlinks is unavailable")
                before = sorted(self.temp.iterdir())
                result = self.continue_cli(previous=previous)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("symlink", result.stderr.lower())
                self.assertFalse(self.target.exists())
                self.assertEqual(sorted(self.temp.iterdir()), before)
                link.unlink()
                if replaced_inputs:
                    link.mkdir()
                    (link / file.name).write_bytes(file.read_bytes())

    def test_write_failure_discards_staged_workspace(self):
        def write(path, data):
            if path.name == "pedagogy.md":
                raise OSError("simulated write failure")
            write_atomic(path, data)

        before = self.file_bytes(self.previous)
        with patch("tutormax.workspace.write_atomic", side_effect=write):
            with self.assertRaisesRegex(OSError, "simulated write failure"):
                init(self.target, None, None, "new-author", continue_from=self.previous)
        self.assertEqual(list(self.temp.iterdir()), [self.previous])
        self.assertEqual(self.file_bytes(self.previous), before)

"""End-to-end contracts for resumable teaching-style preparation."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from tests._support import TemporaryTestCase, cli, ready_setup, report_fixtures, save, start_pack
from tutormax.course import DOCUMENTS, IMPORTED_STYLE, STYLE, init
from tutormax.pedagogy import (
    DEFAULT_STYLE, FORMAT, MANIFEST, MAX_IMPORT_BYTES, SECTIONS, TOKENS_PER_CHAT,
    confirm, refresh_style, source_details, start_draft,
)
from tutormax.portable import digest, write_atomic


def document(note="Ask for a prediction.", lang="en"):
    sections = [f"## {n} {zh if lang == 'zh' else en}\n{note} ({n})"
                for n, (zh, en, _) in enumerate(SECTIONS, 1)]
    meta = {"format": FORMAT, "sources": ["notes.md"], "tool": "Local chat", "date": "2024-02-29"}
    return ("\n\n".join(sections) + "\n\n```max-pedagogy\n" + json.dumps(meta) + "\n```\n").encode()


class StyleWorkflowTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        env = patch.dict(os.environ, {"CODEX_THREAD_ID": "test-author"})
        env.start()
        self.addCleanup(env.stop)
        self.home = self.temp / "a course"
        init(self.home, "Geometry", "test-author")
        self.inputs = self.home / "inputs/pedagogy"
        self.inputs.mkdir()
        self.live = self.home / STYLE
        self.settings_file = self.home / "course.json"
        self.external = self.temp / "web draft.md"

    def run_cli(self, *args, code=0):
        result = cli(*args)
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        return result

    def pedagogy(self, *args, code=0):
        result = self.run_cli("pedagogy", self.home, *args, "--json", code=code)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_estimate_uses_text_counts_binary_fallback_and_rounds_up(self):
        self.assertEqual(self.pedagogy("--plan")["plan"]["estimated_chats"], 0)
        samples = [("en.txt", b"abcd", 2), ("zh.srt", "教学".encode(), 4),
                   ("mixed.md", "问abcd".encode(), 4), ("one.txt", b"a", 1),
                   ("notes.bin", b"\xffabcde", 3), ("split.vtt", b"a" * 65535 + "图".encode(), 32770)]
        for filename, data, estimate in samples:
            path = self.inputs / filename
            path.write_bytes(data)
            row = source_details(path)
            self.assertEqual((row["bytes"], row["sha256"], row["estimated_tokens"]),
                             (len(data), digest(data), estimate))
        report = self.pedagogy("--plan")
        total = sum(row[2] for row in samples)
        self.assertEqual(report["plan"]["estimated_tokens"], total)
        self.assertEqual(report["plan"]["estimated_chats"], 3)
        self.assertEqual(TOKENS_PER_CHAT, 16000)
        by_file = {Path(r["file"]).name: r for r in report["plan"]["sources"]}
        self.assertEqual(by_file["zh.srt"]["summary"], "教学")
        self.assertEqual(by_file["notes.bin"]["summary"], "")
        self.assertIn(str(total), report["message"])
        self.assertEqual(json.loads((self.home / MANIFEST).read_bytes()), report["plan"])

    def test_resume_and_rescan_keep_notes_attached_to_the_source_bytes(self):
        (self.inputs / "b.md").write_bytes(b"First source")
        folder = self.inputs / "nested"
        folder.mkdir()
        (folder / "chat.json").write_bytes(b'["Second source"]')
        report = self.pedagogy("--plan")
        first, second = report["plan"]["sources"]
        self.assertEqual(report["next_source"], first)
        manifest = self.home / MANIFEST
        planned = manifest.read_bytes()
        note = self.home / first["note"]
        self.pedagogy("--done-source", "99", code=1)
        self.pedagogy("--done-source", first["id"], code=1)
        note.write_bytes(b"  \n ")
        self.pedagogy("--done-source", first["id"], code=1)
        self.assertEqual(manifest.read_bytes(), planned)
        note.write_bytes(b"A complete note")
        done = self.pedagogy("--done-source", first["id"])
        recorded = manifest.read_bytes()
        self.assertEqual(done["distill"], {"done": 1, "total": 2})
        self.assertEqual(done["next_source"], second)
        self.assertEqual(self.pedagogy("--plan"), done)  # a fresh CLI process
        self.assertEqual(self.pedagogy("--done-source", first["id"]), done)
        self.assertEqual(manifest.read_bytes(), recorded)
        (self.inputs / "a.md").write_bytes(b"A new source, alphabetically first")
        self.assertEqual(self.pedagogy("--plan")["next_source"], second)
        (self.home / first["file"]).write_bytes(b"A different source now")
        self.pedagogy("--done-source", first["id"], code=1)
        rows = self.pedagogy("--plan")["plan"]["sources"]
        replacement = next(row for row in rows if row["file"] == first["file"])
        self.assertNotEqual(replacement["note"], first["note"])
        self.assertEqual(replacement["status"], "todo")
        self.assertEqual(note.read_bytes(), b"A complete note")

    def test_three_of_seven_on_the_cli_and_card_before_and_after_skip(self):
        ready_setup(self.home, skip=False)
        for i in range(7):
            (self.inputs / f"talk-{i}.vtt").write_bytes(b"Synthetic transcript")
        rows = self.pedagogy("--plan")["plan"]["sources"]
        for row in rows[:3]:
            (self.home / row["note"]).write_bytes(b"Pause for a prediction.")
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(lambda r: cli("pedagogy", self.home, "--done-source", r["id"]), rows[:3]))
        self.assertTrue(all(r.returncode == 0 for r in results))
        for skipped in (False, True):
            if skipped:
                self.run_cli("settings", self.home, "set", "style", "skip")
            state = json.loads(self.run_cli("next", self.home, "--json").stdout)
            self.assertEqual(state["pedagogy"]["distill"], {"done": 3, "total": 7})
            self.assertEqual(state["steps"][4]["status"], "later" if skipped else "current")
            self.assertEqual(state["current"]["id"], "tools" if skipped else "style")
            if not skipped:
                self.assertIn("风格蒸馏 3/7", self.run_cli("next", self.home, "--lang", "zh").stdout)
                self.assertIn("3/7", self.run_cli("next", "--card", self.home, "--lang", "en").stdout)
        (self.home / rows[0]["note"]).unlink()
        state = json.loads(self.run_cli("next", self.home, "--json").stdout)
        self.assertEqual(state["pedagogy"]["distill"]["done"], 2)
        self.assertEqual(self.pedagogy("--plan")["next_source"]["id"], rows[0]["id"])

    def test_corrupt_plan_and_links_cannot_redirect_or_erase_notes(self):
        self.pedagogy("--done-source", "01", code=1)
        (self.inputs / "one.md").write_bytes(b"Source")
        report = self.pedagogy("--plan")
        manifest = self.home / MANIFEST
        row = report["plan"]["sources"][0]
        row["note"] = "../outside.md"
        save(manifest, report["plan"])
        bad = manifest.read_bytes()
        for args in (("--plan",), ("--done-source", row["id"])):
            self.pedagogy(*args, code=1)
            self.assertEqual(manifest.read_bytes(), bad)
        manifest.write_bytes(b"{")
        self.pedagogy("--plan", code=1)
        self.assertEqual(manifest.read_bytes(), b"{")
        manifest.unlink()
        self.external.write_bytes(b"private note")
        try:
            (self.inputs / "linked.md").symlink_to(self.external)
        except OSError:
            self.skipTest("Symlinks unavailable")
        rows = self.pedagogy("--plan")["plan"]["sources"]
        self.assertEqual(len(rows), 1)
        (self.home / rows[0]["note"]).symlink_to(self.external)
        self.pedagogy("--done-source", rows[0]["id"], code=1)
        self.assertEqual(self.external.read_bytes(), b"private note")

    def test_web_prompt_is_localized_and_contains_the_import_contract(self):
        (self.inputs / "private.md").write_bytes(b"PRIVATE-SOURCE")
        for lang in ("zh", "en"):
            prompt = Path(self.pedagogy("--portable", "--lang", lang)["path"])
            self.assertEqual(prompt, self.home / "pedagogy/drafts/PORTABLE_PROMPT.md")
            text = prompt.read_text(encoding="utf-8")
            names = [f"## {n} {zh if lang == 'zh' else en}" for n, (zh, en, _) in enumerate(SECTIONS, 1)]
            self.assertEqual([line for line in text.splitlines() if line.startswith("## ")], names)
            meta = json.loads(text.split("```max-pedagogy\n")[1].split("\n```")[0])
            self.assertEqual(set(meta), {"format", "sources", "tool", "date"})
            self.assertEqual(meta["format"], "max-pedagogy/1")
            self.assertNotIn("PRIVATE-SOURCE", text)
            self.assertNotIn("private.md", text)
            if lang == "en":
                self.assertNotRegex(text, r"[一-鿿]")

    def test_import_refusals_preserve_both_live_version_and_selected_draft(self):
        valid = document()
        self.external.write_bytes(valid)
        draft = Path(self.pedagogy("import", self.external)["path"])
        before = self.settings_file.read_bytes()
        body, footer = valid.split(b"```max-pedagogy\n")
        token = b"```max-pedagogy\n"
        meta = json.loads(footer.split(b"\n```")[0])
        sections = body.rstrip().split(b"\n\n")
        cases = {
            "size": b"x" * (MAX_IMPORT_BYTES + 1), "utf8": b"\xfe" + valid, "nul": b"\0" + valid,
            "absent section": body.replace(b"## 2 When to use", b"### 2 When to use") + token + footer,
            "duplicate": sections[0] + b"\n" + valid,
            "order": b"\n\n".join([sections[1], sections[0], *sections[2:]]) + b"\n" + token + footer,
            "comment only": valid.replace(b"Ask for a prediction. (5)", b"<!-- edit this -->"),
            "footer only": valid.replace(b"Ask for a prediction. (7)", b" "),
            "quoted heading": valid.replace(sections[0], b"```md\n" + sections[0] + b"\n```"),
            "no declaration": body, "unclosed declaration": valid.rsplit(b"```", 1)[0],
            "trailing prose": valid + b"One more line", "two declarations": valid + token + footer,
            "nested declaration": body + b"````markdown\n" + token + footer + b"````\n",
            "malformed JSON": body + token + b"{\n```", "top-level array": body + token + b"[]\n```",
            "duplicate field": valid.replace(b'"tool":', b'"tool": "one", "tool":'),
            "script": b"<ScRiPt type='text/plain'></ScRiPt>\n" + valid,
        }
        for field, value in (("format", "max-pedagogy/2"), ("sources", []), ("sources", "notes"),
                             ("sources", [None]), ("sources", [" "]), ("tool", ""), ("tool", 1),
                             ("date", "2025-02-29"), ("date", "2026-1-1"), ("extra", True)):
            cases[f"{field}={value!r}"] = body + token + json.dumps(dict(meta, **{field: value})).encode() + b"\n```"
        for field in meta:
            fewer = dict(meta)
            del fewer[field]
            cases["missing " + field] = body + token + json.dumps(fewer).encode() + b"\n```"
        for name, bad in cases.items():
            with self.subTest(name=name):
                self.external.write_bytes(bad)
                self.assertTrue(self.pedagogy("import", self.external, code=1)["error"])
                self.assertEqual(self.settings_file.read_bytes(), before)
                self.assertEqual(list(draft.parent.glob("imported-*.md")), [draft])
                self.assertEqual(draft.read_bytes(), valid)
                self.assertFalse(self.live.exists())

    def test_draft_edits_are_revalidated_and_rollback_keeps_the_approved_file(self):
        original = document(lang="zh")
        self.external.write_bytes(b"\xef\xbb\xbf" + original.replace(b"\n", b"\r\n"))
        imported = Path(self.pedagogy("import", self.external)["path"])
        self.assertFalse(self.live.exists())
        self.assertRegex(imported.name, r"^imported-[0-9TZ]+\.md$")
        imported.write_bytes(b"Changed after validation")
        self.pedagogy("--confirm", code=1)
        first = self.external.read_bytes()
        imported.write_bytes(first)
        self.pedagogy("--confirm")
        self.assertEqual(self.live.read_bytes(), first)
        edit = Path(self.pedagogy("edit")["path"])
        self.assertRegex(edit.name, r"^edit-[0-9TZ]+\.md$")
        self.assertEqual(edit.read_bytes(), first)
        second = document("Compare two examples.")
        edit.write_bytes(second.split(b"```max-pedagogy")[0])
        self.pedagogy("--confirm", code=1)
        self.assertEqual(self.live.read_bytes(), first)
        edit.write_bytes(second)
        before = self.settings_file.read_bytes()

        def fail_settings(path, data):
            if path == self.settings_file:
                raise OSError("simulated write failure")
            write_atomic(path, data)

        with patch("tutormax.course.write_atomic", side_effect=fail_settings):
            with self.assertRaises(OSError):
                confirm(self.home, {})
            with self.assertRaises(OSError):
                start_draft(self.home)
        self.assertEqual(list(edit.parent.glob("edit-*.md")), [edit])
        self.assertEqual((self.settings_file.read_bytes(), self.live.read_bytes()), (before, first))
        self.pedagogy("--confirm")
        self.assertEqual(self.live.read_bytes(), second)
        course = json.loads(self.settings_file.read_bytes())
        self.assertNotIn("pedagogy_draft", course)
        self.assertEqual(course["pedagogy_version"], digest(second))
        versions = list((self.home / "pedagogy/versions").glob("*-" + digest(first)[:8] + ".md"))
        self.assertEqual([v.read_bytes() for v in versions], [first])

    def reviewed_pack(self):
        folder = start_pack(self.home)
        scope_path = folder / "scope.json"
        scope = json.loads(scope_path.read_bytes())
        scope["targets"] = [{"id": "T1", "label": "One goal", "refs": []}]
        save(scope_path, scope)
        self.run_cli("confirm-scope", self.home)
        for file, anchor in zip(DOCUMENTS, ("U1", "Q1", "Q1")):
            (folder / file).write_bytes(f"## {anchor} One goal\n".encode())
        report_fixtures(self.home)
        return folder

    def exported(self, folder):
        path = Path(self.run_cli("pack", self.home, "--pack", folder.name).stdout.strip())
        with ZipFile(path) as archive:
            data = archive.read("TEACHING_SKILL.md")
            self.assertEqual(json.loads(archive.read("manifest.json"))["sha256"]["TEACHING_SKILL.md"], digest(data))
            self.assertFalse(any(n.startswith(("inputs/", "pedagogy/", "learner/")) for n in archive.namelist()))
        return path, data

    def test_default_and_custom_versions_stay_pinned_through_review_and_export(self):
        self.run_cli("setup", self.home, "--skip", "style")
        self.pedagogy("--template")
        first = self.reviewed_pack()
        scope = (first / "scope.json").read_bytes()
        default = DEFAULT_STYLE.read_bytes()
        self.assertEqual(json.loads(scope)["pedagogy_version"], digest(default))
        original_zip, data = self.exported(first)
        self.assertEqual(data, default)
        original_bytes = original_zip.read_bytes()
        custom = document()
        self.external.write_bytes(custom)
        self.pedagogy("import", self.external)
        self.run_cli("check", self.home)
        self.assertEqual(self.exported(first), (original_zip, default))
        self.pedagogy("--confirm")
        self.run_cli("check", self.home)
        self.assertNotIn("style_update", json.loads(self.run_cli("next", self.home, "--json").stdout))
        self.run_cli("refresh-style", self.home, "--pack", first.name, code=1)
        self.assert_request_style(first, default)
        second = self.reviewed_pack()
        self.assertEqual(self.exported(first)[1], default)
        self.assertEqual(self.exported(second)[1], custom)
        self.assertEqual((first / "scope.json").read_bytes(), scope)
        self.assertEqual(original_zip.read_bytes(), original_bytes)
        original_zip.unlink()  # The learner took the ZIP elsewhere.
        self.run_cli("refresh-style", self.home, "--pack", first.name, code=1)
        frozen = second / "TEACHING_SKILL.md"
        frozen.write_bytes(b"Unreviewed change to frozen file")
        for removed in (False, True):
            if removed:
                frozen.unlink()
            for args in (("request", "coverage-check"), ("check",), ("pack",)):
                with self.subTest(removed=removed, command=args[0]):
                    reply = self.run_cli(args[0], self.home, *args[1:], code=1)
                    self.assertIn("version", reply.stderr)

    def assert_request_style(self, folder, expected):
        path = (folder / "TEACHING_SKILL.md").relative_to(self.home).as_posix()
        for role in ("coverage-check", "math-check", "step-check"):
            request = json.loads(self.run_cli("request", self.home, role, "--pack", folder.name).stdout)
            self.assertEqual(request["pedagogy"], [path])
            self.assertEqual((self.home / path).read_bytes(), expected)
            self.assertEqual(request["report"]["fingerprints"][path], digest(expected))
            self.assertNotIn(STYLE, request["report"]["fingerprints"])

    def test_default_review_includes_pack_style_with_or_without_a_template(self):
        self.run_cli("setup", self.home, "--skip", "style")
        folder = self.reviewed_pack()
        self.assert_request_style(folder, DEFAULT_STYLE.read_bytes())
        self.pedagogy("--template")
        self.assert_request_style(folder, DEFAULT_STYLE.read_bytes())
        self.run_cli("check", self.home)

    def test_refresh_is_optional_then_requires_a_new_review(self):
        folder = self.reviewed_pack()
        custom = document()
        self.external.write_bytes(custom)
        self.pedagogy("import", self.external)
        self.assertNotIn("style_update", json.loads(self.run_cli("next", self.home, "--json").stdout))
        self.pedagogy("--confirm")
        state = json.loads(self.run_cli("next", self.home, "--json").stdout)
        self.assertEqual(state["current"]["id"], "pack_export")
        offer = state["style_update"]
        self.assertIn("--pack " + folder.name, offer["command"])
        self.assertNotIn(offer["command"], state["commands"])
        for mode in ((), ("--card",)):
            self.assertIn(offer["prompt"]["en"], self.run_cli("next", self.home, "--lang", "en", *mode).stdout)
        self.run_cli("check", self.home)
        before = (folder / "scope.json").read_bytes()
        with patch("tutormax.pedagogy.write_atomic", side_effect=self.fail_scope_write):
            with self.assertRaises(OSError):
                refresh_style(self.home, folder.name)
        self.assertEqual((folder / "scope.json").read_bytes(), before)
        self.assert_request_style(folder, DEFAULT_STYLE.read_bytes())
        self.run_cli("refresh-style", self.home, "--pack", folder.name)
        self.assert_request_style(folder, custom)
        self.assertIn("stale", self.run_cli("check", self.home, code=1).stderr)
        self.run_cli("pack", self.home, code=1)
        self.assertNotIn("style_update", json.loads(self.run_cli("next", self.home, "--json").stdout))
        report_fixtures(self.home, pack_id=folder.name)
        self.run_cli("refresh-style", self.home, "--pack", folder.name)
        self.assertEqual(self.exported(folder)[1], custom)

    @staticmethod
    def fail_scope_write(path, data):
        if path.name == "scope.json":
            raise OSError("scope write failed")
        write_atomic(path, data)

    def test_ready_made_skip_and_edit_use_the_maintainers_confirmed_bytes(self):
        self.home = self.temp / "ready"
        init(self.home, None, "test-author", from_pack="econ0010")
        maintained = (self.home / IMPORTED_STYLE).read_bytes()
        self.run_cli("setup", self.home, "--skip", "style")
        self.assertEqual(Path(self.pedagogy("edit")["path"]).read_bytes(), maintained)
        self.pedagogy("--confirm", code=1)  # The copied T-13 text still needs a declaration.
        folder = self.reviewed_pack()
        self.assertEqual(self.exported(folder)[1], maintained)

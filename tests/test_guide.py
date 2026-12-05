import json
import os
import shlex
import shutil
import sys
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from tests._support import ROOT, TemporaryTestCase, cli, copy_max_sources, example, register, report_fixtures, save, start_pack
from tutormax.guide import next_step, render
from tutormax.portable import digest, json_bytes
from tutormax.review import ROLES
from tutormax.course import DOCUMENTS, init, select_pack
from tutormax.workspace import confirm_scope


STEPS = ("environment", "course", "materials", "cadence", "style", "tools", "supplements", "learner")
CYCLE = ("pack_new", "pack_scope", "pack_lesson", "pack_export", "pack_teach")


class GuideTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        copy_max_sources(self.temp)
        shutil.copyfile(ROOT / "pyproject.toml", self.temp / "pyproject.toml")
        self.assertEqual(cli("sync", cwd=self.temp).returncode, 0)
        tool = self.temp / ("codex.exe" if os.name == "nt" else "codex")
        tool.write_bytes(b"")
        tool.chmod(0o755)
        env = patch.dict(os.environ, {"PATH": str(self.temp) + os.pathsep + os.environ.get("PATH", "")})
        env.start()
        self.addCleanup(env.stop)
        self.local = self.temp / "local"

    def run_cli(self, *args):
        result = cli(*args, cwd=self.temp)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def guide(self, *args):
        return json.loads(self.run_cli("next", "--json", *args))

    def assert_step(self, result, step, sub=None, stale=False):
        phase = STEPS if step in STEPS else CYCLE
        n = phase.index(step) + 1
        status = "stale" if stale else "current"
        self.assertEqual(result["current"], {"id": step, "n": n, "sub": sub, "status": status})
        self.assertEqual(result["steps"][:8], [dict(id=key, n=i, status=result["setup"][key])
                                               for i, key in enumerate(STEPS, 1)])
        if phase == CYCLE:
            self.assertTrue(all(value in ("done", "skipped") for value in result["setup"].values()))
            self.assertEqual(result["steps"][8:], [
                dict(id=key, n=i, status="done" if i < n else status if i == n else "todo")
                for i, key in enumerate(CYCLE, 1)])
        else:
            self.assertEqual(result["steps"][n-1]["status"], status)

    def fill_reviews(self, workspace):
        # Complete reports from the public request formats, including the Codex prompt.
        templates = {}
        for role in ROLES:
            text = self.run_cli("request", workspace, role, *(["--codex-prompt"] if role == "math-check" else []))
            template = json.loads(text.rpartition("\n\n")[2])["report"]
            self.assertEqual(digest(json_bytes(template["fingerprints"])), template["snapshot"])
            templates[role] = template
        report_fixtures(workspace, templates)

    def test_json_contract_first_start(self):
        result = self.guide()
        self.assertEqual(set(result), {"schema", "workspace", "label", "route", "pack", "packs", "current", "steps",
                                       "you_do", "ai_does", "missing", "changed", "commands", "learning", "tools",
                                       "pedagogy", "course", "setup", "pack_id", "cadence"})
        self.assert_step(result, "course")
        self.assertEqual(result["schema"], 1)
        for key in ("workspace", "label", "route", "pack", "pack_id", "course", "learning", "tools", "pedagogy"):
            self.assertIsNone(result[key])
        self.assertEqual(result["cadence"], {})
        self.assertEqual(result["steps"], [dict(id=key, n=i, status="done" if i == 1 else "current" if i == 2 else "todo")
                                           for i, key in enumerate(STEPS, 1)])
        self.assertEqual(result["commands"], [shlex.join([Path(sys.executable).as_posix(), "-m", "tutormax", "init", "--help"])])
        self.assertEqual(self.guide("local/unknown")["current"], result["current"])
        self.assertFalse(self.local.exists())

    def test_packs_are_listed_from_the_catalogue_at_every_step(self):
        self.assertEqual(self.guide()["packs"], [])
        catalogue = self.temp / "pro/catalogue.json"
        catalogue.parent.mkdir()
        shutil.copyfile(ROOT / "pro/catalogue.json", catalogue)
        courses = json.loads(catalogue.read_bytes())
        expected = [{"id": key, "code": row["code"], "title": row["title"]} for key, row in sorted(courses.items())]
        self.assertEqual([row["id"] for row in expected], ["econ0005", "econ0010"])
        self.assertEqual(self.guide()["packs"], expected)
        example(self.local)
        self.assert_step(self.guide(), "pack_lesson", "request_reviews")
        self.assertEqual(self.guide()["packs"], expected)
        for data in (b"{", b"[]", b'{"x": {"code": 1}}'):
            catalogue.write_bytes(data)
            self.assertEqual(self.guide()["packs"], [])

    def test_scope_card_and_json_show_deferrals_while_scope_needs_confirmation(self):
        home = example(self.local)
        path = home / "packs/01/scope.json"
        scope = json.loads(path.read_bytes())
        scope["deferred"] = [dict(id="d1", label="Another\nmethod", refs=[dict(source="outline", at="3")],
                                  reason="Save this for later.")]
        save(path, scope)
        state = self.guide()
        self.assert_step(state, "pack_scope", stale=True)
        self.assertEqual(state["changed"], ["scope.json"])
        self.assertEqual(state["deferred"]["count"], 1)
        self.assertEqual(state["deferred"]["items"], scope["deferred"])
        self.assertNotIn("deferred_candidates", state)
        for lang, count in (("zh", "暂缓 1 项"), ("en", "Deferred items · 1")):
            card = self.run_cli("next", "--card", "--lang", lang)
            self.assertEqual(state["deferred"]["summary"][lang], count)
            self.assertIn(count, card.splitlines())
            self.assertIn(state["deferred"]["acknowledgement"][lang], card.splitlines())
            self.assertIn("Another method", card)
            self.assertNotIn("Save this for later", card)
            self.assertNotIn(count, self.run_cli("next", "--lang", lang))
        self.run_cli("confirm-scope", home)
        self.assert_step(self.guide(), "pack_lesson", "request_reviews")
        self.assertNotIn("deferred", self.guide())
        self.assertNotIn("暂缓 1 项", self.run_cli("next", "--card"))

    def test_new_pack_offers_previous_deferrals_with_learner_weak_points(self):
        home = example(self.local)
        self.run_cli("setup", home, "--done", "learner")
        path = home / "packs/01/scope.json"
        scope = json.loads(path.read_bytes())
        scope["deferred"] = [dict(id="d1", label="Another method", refs=[dict(source="outline", at="3")],
                                  reason="Save this for later.")]
        save(path, scope)
        self.run_cli("confirm-scope", home)
        labels = self.temp / "labels.json"
        labels.write_bytes((ROOT / "tests/fixtures/dialogues/said_understood_then_wrong.json").read_bytes())
        self.run_cli("ingest", home, labels)
        original = path.read_bytes()
        self.run_cli("new-pack", home, "--language", "en")
        state = self.guide()
        self.assert_step(state, "pack_scope")
        self.assertEqual(state["pack_id"], "02")
        self.assertEqual(state["deferred_candidates"], scope["deferred"])
        self.assertEqual([row["kc"] for row in state["review_first"]], ["01/U1"])
        self.assertNotIn("deferred", state)
        draft = json.loads((home / "packs/02/scope.json").read_bytes())
        self.assertEqual(draft["targets"], [])
        self.assertNotIn("deferred", draft)
        self.assertFalse(draft["confirmed"])

        self.run_cli("new-pack", home, "--language", "en")
        self.assertNotIn("deferred_candidates", self.guide())
        self.assertEqual(self.guide("--pack", "02")["deferred_candidates"], scope["deferred"])
        self.assertEqual(path.read_bytes(), original)
        path.write_bytes(b"[]")
        state = self.guide("--pack", "02")
        self.assert_step(state, "pack_scope")
        self.assertNotIn("deferred_candidates", state)

    def test_environment_first_and_hook_client_forwarded(self):
        example(self.local)
        with patch.dict(os.environ, {"PATH": ""}):
            blocked = next_step(self.temp, self.temp)
            ready = next_step(self.temp, self.temp, running_in="codex")
        self.assert_step(blocked, "environment")
        self.assertIn("Install Claude Code or Codex", blocked["missing"][0]["en"])
        self.assert_step(ready, "pack_lesson", "request_reviews")
        self.assertEqual(ready["changed"], [])

    def test_course_selection_and_quoted_commands(self):
        names = ["local/course B", "local/course's A"]
        for name in names:
            init(self.temp / name, "Elective", "test-author")
        (self.local / "not-a-course").mkdir()
        result = self.guide()
        self.assert_step(result, "course")
        self.assertIsNone(result["workspace"])
        self.assertIsNone(result["route"])
        self.assertIsNone(result["label"])
        self.assertEqual(result["workspaces"], sorted(names))
        self.assertNotIn("workspace_details", result)
        for instruction, name in zip(result["commands"], sorted(names)):
            args = shlex.split(instruction)
            self.assertEqual(args[:3], [Path(sys.executable).as_posix(), "-m", "tutormax"])
            selected = json.loads(self.run_cli(*args[3:]))
            self.assert_step(selected, "materials")
            self.assertEqual((selected["workspace"], selected["route"], selected["pack"]), (name, "own", None))
            self.assertIn(name, self.run_cli("next", "--lang", "en"))

    def test_pack_materials_confirmation_and_exact_scope_rollbacks(self):
        ws = self.local / "course"
        init(ws, None, "test-author", from_pack="econ0010")
        result = self.guide()
        self.assert_step(result, "materials")
        manifest = json.loads((ws / "pack.json").read_bytes())
        self.assertEqual((result["route"], result["workspace"]), ("ready-made:econ0010", "local/course"))
        self.assertEqual(result["pack"], {"id": "econ0010", "version": manifest["version"],
                                          "pending": [item["name"] for item in manifest["pending"]]})
        deck = ws / "inputs/slides/week 7.md"
        deck.write_bytes(b"Week 7 slides, page one\n")
        self.assert_step(self.guide(), "materials")
        register(ws, {"id": "S", "kind": "slides", "file": "slides/week 7.md"})
        directory = start_pack(ws, "zh")
        path = directory / "scope.json"
        scope = json.loads(path.read_bytes())
        registry = json.loads((ws / "course.json").read_bytes())["sources"]
        selected = [row for row in registry if row["kind"] != "syllabus"]
        scope["sources"] = [row["id"] for row in selected]
        save(path, scope)
        self.assert_step(self.guide(), "pack_scope")
        before = path.read_bytes()
        self.assertEqual(cli("confirm-scope", ws).returncode, 1)
        self.assertEqual(path.read_bytes(), before)
        goal = {"id": "T1", "label": "Read a matrix", "refs": [{"source": "S", "at": "1"}]}
        scope["targets"] = [goal]
        save(path, scope)
        self.run_cli("confirm-scope", ws)
        self.assert_step(self.guide(), "pack_lesson", "write_lesson")
        confirmed = path.read_bytes()
        stored = json.loads(confirmed)["confirmed_inputs"]
        for row in selected:
            name = "inputs/" + row["file"]
            self.assertEqual(stored[name], digest((ws / name).read_bytes()))
        self.assertEqual(stored["targets"], digest(json_bytes([goal])))
        self.run_cli("confirm-scope", ws)
        self.assertEqual(path.read_bytes(), confirmed)
        (ws / "inputs/unregistered.md").write_bytes(b"private scratch")
        self.assert_step(self.guide(), "pack_lesson", "write_lesson")
        for content in (b"week 8 instead", b"", None):
            if content is None:
                deck.unlink()
            else:
                deck.write_bytes(content)
            result = self.guide()
            self.assert_step(result, "pack_scope", stale=True)
            self.assertEqual(result["changed"], ["inputs/slides/week 7.md"])
        self.assertEqual(result["route"], "ready-made:econ0010")
        deck.write_bytes(b"Revised week 7\n")
        stale = self.guide()
        self.assert_step(stale, "pack_scope", stale=True)
        self.assertEqual((stale["workspace"], stale["route"], stale["pack"], stale["pack_id"]),
                         ("local/course", "ready-made:econ0010", result["pack"], "01"))
        self.assertEqual(stale["changed"], ["inputs/slides/week 7.md"])
        self.assertEqual(shlex.split(stale["commands"][0])[3:], ["confirm-scope", "local/course", "--pack", "01"])
        self.assertIn("确认", stale["ai_does"]["zh"])
        self.assertIn("confirmation", stale["missing"][0]["en"])
        deck.write_bytes(b"Week 7 slides, page one\n")
        scope = json.loads(confirmed)
        scope["sources"].pop()
        save(path, scope)
        result = self.guide()
        self.assert_step(result, "pack_scope", stale=True)
        self.assertEqual(result["changed"], ["inputs/slides/week 7.md", "scope.json"])
        course_path = ws / "course.json"
        original = course_path.read_bytes()
        course = json.loads(original)
        course["sources"][0]["label"] = "Manually revised"
        course_path.write_bytes(json_bytes(course))
        path.write_bytes(confirmed)
        state = self.guide()
        self.assert_step(state, "pack_scope", stale=True)
        self.assertEqual(state["changed"], ["course.json"])
        course_path.write_bytes(original)
        scope = json.loads(confirmed)
        scope["targets"][0]["label"] = "Manually revised"
        save(path, scope)
        state = self.guide()
        self.assert_step(state, "pack_scope", stale=True)
        self.assertEqual(state["changed"], ["scope.json"])
        scope = json.loads(confirmed)
        scope["targets"][0]["refs"][0]["source"] = "unknown"
        save(path, scope)
        before = path.read_bytes()
        self.assert_step(self.guide(), "pack_scope", stale=True)
        result = cli("confirm-scope", ws)
        self.assertEqual(result.returncode, 1)
        self.assertIn("known source", result.stderr)
        self.assertEqual(path.read_bytes(), before)

    def test_own_goals_progress_and_language_are_independent_of_gates(self):
        ws = self.local / "goals"
        init(ws, "Elective", "test-author")
        self.assert_step(self.guide(), "materials")
        directory = start_pack(ws, "en")
        progress = ws / "progress.json"
        self.assertFalse(progress.exists())
        path = directory / "scope.json"
        scope = json.loads(path.read_bytes())
        scope["targets"] = [{"id": "T1", "label": "My goal", "refs": []}]
        save(path, scope)
        self.assert_step(self.guide(), "pack_scope")
        confirm_scope(select_pack(ws))
        self.assert_step(self.guide(), "pack_lesson", "write_lesson")
        for file, heading in zip(DOCUMENTS, ("U1", "Q1", "Q1")):
            (directory / file).write_bytes(f"## {heading} One goal\n".encode())
        waiting = self.guide()
        self.assert_step(waiting, "pack_lesson", "request_reviews")
        self.assertEqual(len(waiting["commands"]), len(ROLES))
        self.fill_reviews(ws)
        self.assertIn("PASS learner-goals", self.run_cli("check", ws))
        self.assert_step(self.guide(), "pack_export")
        self.run_cli("pack", ws)
        self.assertTrue(self.run_cli("next").startswith("Now ·"))
        self.assertTrue(self.run_cli("next", "--lang", "zh").startswith("当前 ·"))
        self.assertEqual(len(self.run_cli("next", "--lang", "en").splitlines()), 6)
        self.assertEqual(self.guide("--lang", "en"), self.guide("--lang", "zh"))
        for data in (b"{", b"[]", b"\xff", b"[" * 2000 + b"]" * 2000, b'{"current":"export_backup","language":[]}', None):
            if data is None:
                progress.unlink()
            else:
                progress.write_bytes(data)
            self.assert_step(self.guide(), "pack_teach")
        save(progress, {"language": "zh", "tools": True, "notes": ["Try an animation"]})
        self.assertIsNone(self.guide()["tools"])

    def test_teach_adds_progress_recommendation_without_changing_other_fields_or_gates(self):
        ws = example(self.local)
        confirm_scope(select_pack(ws))
        waiting = self.guide()
        self.assertIsNone(waiting["learning"])
        self.assertNotIn("carry_over", waiting)
        self.assertEqual(waiting["label"], "第 01 包")
        self.run_cli("record", ws, "--unit", "U2", "--item", "Q2", "--kind", "self_report", "--note", "I understand.")
        self.assertEqual(self.guide(), waiting)
        self.fill_reviews(ws)
        self.run_cli("pack", ws)
        original = self.guide()
        self.assertEqual(original["learning"]["counts"]["untouched"], 2)
        self.run_cli("record", ws, "--unit", "U2", "--item", "Q2", "--kind", "attempt", "--result", "wrong",
                     "--first-try", "--note", "Missed the holdout.")
        after = self.guide()
        report = json.loads(self.run_cli("progress", ws, "--json"))
        self.assertEqual(after["learning"], {"counts": report["counts"], "next": report["next"]})
        self.assertEqual(report["next"]["unit"], "U2")
        self.assertEqual(report["next"]["action"], "reteach")
        self.assertEqual({k: v for k, v in after.items() if k != "learning"},
                         {k: v for k, v in original.items() if k != "learning"})
        bilingual = self.run_cli("next").splitlines()
        self.assertEqual(len(bilingual), 6)
        previous_fields = {k: v for k, v in after.items() if k != "learning"}
        self.assertEqual(render(previous_fields, ["zh", "en"]).splitlines(), bilingual[:4] + bilingual[-1:])
        for lang in ("zh", "en"):
            reason = report["next"]["reason"][lang]
            self.assertIn(reason, bilingual[-2])
            self.assertIn(reason, self.run_cli("next", "--lang", lang).splitlines()[-2])
        with (ws / "packs/01/learner/events.jsonl").open("ab") as stream:
            stream.write(b"damaged row\n")
        result = cli("next", "--json", cwd=self.temp)
        self.assertEqual(json.loads(result.stdout), after)
        self.assertIn("Skipped line 3.", result.stderr)
        self.assertIn("PASS", self.run_cli("check", ws))
        with ZipFile(self.run_cli("pack", ws).strip()) as archive:
            self.assertNotIn("learner/events.jsonl", archive.namelist())
        (ws / "packs/01/reviews/math-check.json").unlink()
        self.assertIsNone(self.guide()["learning"])
        self.assertNotEqual(cli("check", ws).returncode, 0)
        self.assertNotEqual(cli("pack", ws).returncode, 0)

    def test_unreadable_learner_log_does_not_block_teach_or_guess_counts(self):
        ws = example(self.local)
        confirm_scope(select_pack(ws))
        self.fill_reviews(ws)
        self.run_cli("pack", ws)
        (ws / "packs/01/learner/events.jsonl").mkdir(parents=True)
        result = cli("next", "--json", cwd=self.temp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Warning", result.stderr)
        report = json.loads(result.stdout)
        self.assert_step(report, "pack_teach")
        self.assertEqual(report["learning"]["next"]["action"], "unavailable")
        self.assertIsNone(report["learning"]["next"]["unit"])
        self.assertTrue(all(count is None for count in report["learning"]["counts"].values()))

    def test_archive_and_reports_are_rechecked_on_each_call(self):
        ws = example(self.local)
        self.assert_step(self.guide(), "pack_lesson", "request_reviews")
        confirm_scope(select_pack(ws))
        self.fill_reviews(ws)
        self.assert_step(self.guide(), "pack_export")
        state = self.guide()
        self.assertNotIn("next_segment", state)
        self.assertEqual([shlex.split(c)[3:] for c in state["commands"]],
                         [["pack", "local/probability", "--pack", "01"]])
        archive = Path(self.run_cli("pack", ws).strip())
        self.assert_step(self.guide(), "pack_teach")
        path = ws / "packs/01/reviews/math-check.json"
        report = json.loads(path.read_bytes())
        report.update(verdict="blocked", unresolved=["Recheck Q1."])
        save(path, report)
        blocked = self.guide()
        self.assert_step(blocked, "pack_lesson", "fix_findings")
        self.assertIn("Recheck Q1.", blocked["missing"][0]["en"])
        path.unlink()
        self.assert_step(self.guide(), "pack_lesson", "request_reviews")
        save(path, json.loads(self.run_cli("request", ws, "math-check"))["report"])
        pending = self.guide()
        self.assert_step(pending, "pack_lesson", "request_reviews")
        self.assertEqual(shlex.split(pending["commands"][0])[5], "math-check")
        self.fill_reviews(ws)
        for name in (*DOCUMENTS, "pedagogy/TEACHING_SKILL.md", "scope.json"):
            artifact = (ws if "/" in name else ws / "packs/01") / name
            original = artifact.read_bytes()
            artifact.write_bytes(original + b"\n")
            state = self.guide()
            self.assert_step(state, "pack_lesson", "request_reviews", stale=True)
            self.assertEqual(state["changed"], [name])
            self.assertNotEqual(cli("check", ws).returncode, 0)
            artifact.write_bytes(original)
            self.assert_step(self.guide(), "pack_teach")
        archive_data = archive.read_bytes()
        archive.write_bytes(b"damaged archive")
        self.assert_step(self.guide(), "pack_export")
        archive.write_bytes(archive_data)
        with ZipFile(archive) as zf:
            entries = {name: zf.read(name) for name in zf.namelist()}
        with ZipFile(archive, "w") as zf:
            for name, data in entries.items():
                zf.writestr(name, b"different lesson" if name == "TEACHER.md" else data)
        self.assert_step(self.guide(), "pack_export")
        archive.write_bytes(archive_data)
        with (ws / "packs/01/TEACHER.md").open("ab") as handle:
            handle.write(b"Updated explanation\n")
        self.fill_reviews(ws)
        self.assert_step(self.guide(), "pack_export")
        self.run_cli("pack", ws)
        self.assert_step(self.guide(), "pack_teach")

    def test_old_reports_pass_and_unknown_fingerprints_never_blame_a_file(self):
        ws = example(self.local)
        confirm_scope(select_pack(ws))
        report_fixtures(ws)
        self.assert_step(self.guide(), "pack_export")
        report_file = ws / "packs/01/reviews/math-check.json"
        report = json.loads(report_file.read_bytes())
        report["fingerprints"] = {"invented.md": "wrong"}
        save(report_file, report)
        with (ws / "packs/01/ANSWERS.md").open("ab") as handle:
            handle.write(b"\n")
        state = self.guide()
        self.assert_step(state, "pack_lesson", "request_reviews", stale=True)
        self.assertEqual(state["changed"], [])

    def test_old_export_can_identify_changes_for_reports_without_an_inventory(self):
        ws = example(self.local)
        confirm_scope(select_pack(ws))
        report_fixtures(ws)
        self.run_cli("pack", ws)
        for name in ("TEACHER.md", "PRACTICE.md"):
            with (ws / "packs/01" / name).open("ab") as handle:
                handle.write(b"New explanation\n")
        state = self.guide()
        self.assert_step(state, "pack_lesson", "request_reviews", stale=True)
        self.assertEqual(state["changed"], ["PRACTICE.md", "TEACHER.md"])

    def test_own_registered_note_and_invalid_primary_refs(self):
        ws = self.local / "notes"
        init(ws, "Elective", "test-author")
        directory = start_pack(ws)
        (ws / "inputs/note.md").write_bytes(b"Meeting notes\n")
        register(ws, {"id": "N", "kind": "personal-note", "file": "note.md"})
        path = directory / "scope.json"
        scope = json.loads(path.read_bytes())
        scope["sources"] = ["N"]
        save(path, scope)
        self.assert_step(self.guide(), "pack_scope")
        scope["sources"].append("Outline")
        scope["targets"] = [{"id": "T1", "label": "Read a matrix", "refs": [{"source": "N", "at": "1"}]}]
        save(path, scope)
        with self.assertRaisesRegex(ValueError, "syllabus/slide"):
            confirm_scope(select_pack(ws))
        scope["targets"][0]["refs"] = [{"source": "Outline", "at": "1"}]
        save(path, scope)
        confirm_scope(select_pack(ws))
        self.assert_step(self.guide(), "pack_lesson", "write_lesson")

    def test_segment_labels_display_without_affecting_scope_or_review_rules(self):
        ws = example(self.local)
        name = "local/probability"
        path = ws / "packs/01/scope.json"
        self.run_cli("confirm-scope", name)
        self.fill_reviews(ws)
        for value, expected in (
            ("  P1.3 Quadratics \n", "P1.3 Quadratics"),
            ("x" * 120, "x" * 120),
            (42, "第 01 包"),
            ("", "第 01 包"),
            ("\n \t", "第 01 包"),
            ("first\nsecond", "第 01 包"),
            ("first\u2028second", "第 01 包"),
            ("x" * 121, "第 01 包"),
        ):
            with self.subTest(value=value):
                scope = json.loads(path.read_bytes())
                scope["label"] = value
                save(path, scope)
                state = self.guide(name)
                self.assert_step(state, "pack_lesson", "request_reviews", stale=True)
                self.assertEqual(state["changed"], ["scope.json"])
                self.assertEqual(state["label"], expected)
                self.assertEqual(json.loads(self.run_cli("progress", name, "--json"))["label"], expected)
                for lang, prefix in (("zh", "当前 · "), ("en", "Now · ")):
                    self.assertTrue(self.run_cli("next", name, "--lang", lang).startswith(prefix))
                    self.assertIn(expected if expected != "第 01 包" or lang == "zh" else "Pack 01",
                                  self.run_cli("next", name, "--lang", lang).splitlines()[0])
                    self.assertEqual(self.run_cli("progress", name, "--lang", lang).splitlines()[0], expected)
                before = path.read_bytes()
                self.run_cli("confirm-scope", name)
                self.assertEqual(path.read_bytes(), before)
                self.fill_reviews(ws)
                self.assertIn("PASS", self.run_cli("check", name))
                self.run_cli("pack", name)

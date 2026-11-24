import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from tests._support import ROOT, TemporaryTestCase, cli, copy_max_sources, example, report_fixtures, save
from tutormax.guide import next_step, render
from tutormax.portable import digest, json_bytes
from tutormax.review import ROLES
from tutormax.workspace import DOCUMENTS, confirm_scope, init


STEPS = ("environment", "route", "materials", "scope", "lesson_review", "teach", "export_backup")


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

    def assert_step(self, result, step, sub=None, stale=False, exported=False):
        n = STEPS.index(step) + 1
        status = "stale" if stale else "current"
        self.assertEqual(result["current"], {"id": step, "n": n, "sub": sub, "status": status})
        self.assertEqual(result["steps"], [
            {"id": key, "n": i, "status": ("done" if i < n or (i == 7 and exported) else status if i == n else "todo")}
            for i, key in enumerate(STEPS, 1)])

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
        required = {
            "schema": 1, "workspace": None, "label": None, "route": None, "pack": None,
            "current": {"id": "start", "n": 0, "sub": None, "status": "current"},
            "steps": [{"id": step, "n": i, "status": "done" if i == 1 else "todo"}
                      for i, step in enumerate(STEPS, 1)],
            "you_do": {"zh": "告诉我你想学哪门课。", "en": "Tell me which course you want to study."},
            "ai_does": {"zh": "我会帮你选课程包，或建一门自己的课。",
                        "en": "I’ll help you choose a pack or set up your own course."},
            "missing": [{"zh": "还没有课程工作区。", "en": "You don’t have a course workspace yet."}],
            "changed": [], "commands": [shlex.join([Path(sys.executable).as_posix(), "-m", "tutormax", "init", "--help"])],
        }
        self.assertEqual({key: result[key] for key in required}, required)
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
        self.assert_step(self.guide(), "scope", stale=True)
        self.assertEqual(self.guide()["packs"], expected)
        for data in (b"{", b"[]", b'{"x": {"code": 1}}'):
            catalogue.write_bytes(data)
            self.assertEqual(self.guide()["packs"], [])

    def test_environment_first_and_hook_client_forwarded(self):
        example(self.local)
        with patch.dict(os.environ, {"PATH": ""}):
            blocked = next_step(self.temp, self.temp)
            ready = next_step(self.temp, self.temp, running_in="codex")
        self.assert_step(blocked, "environment")
        self.assertIn("Install Claude Code or Codex", blocked["missing"][0]["en"])
        self.assert_step(ready, "scope", stale=True)
        self.assertEqual(ready["changed"], [])

    def test_course_selection_and_quoted_commands(self):
        names = ["local/course B", "local/course's A"]
        for name in names:
            init(self.temp / name, "Elective", "en", "test-author")
        path = self.temp / names[1] / "scope.json"
        scope = json.loads(path.read_bytes())
        scope.update(label="  P1.3 Quadratics ", previous="course B")
        save(path, scope)
        (self.local / "not-a-course").mkdir()
        result = self.guide()
        self.assert_step(result, "route")
        self.assertIsNone(result["workspace"])
        self.assertIsNone(result["route"])
        self.assertIsNone(result["label"])
        self.assertEqual(result["workspaces"], sorted(names))
        self.assertEqual(result["workspace_details"], [
            {"workspace": names[0], "label": "course B", "previous": None},
            {"workspace": names[1], "label": "P1.3 Quadratics", "previous": "course B"},
        ])
        for instruction, name in zip(result["commands"], sorted(names)):
            args = shlex.split(instruction)
            self.assertEqual(args[:3], [Path(sys.executable).as_posix(), "-m", "tutormax"])
            selected = json.loads(self.run_cli(*args[3:]))
            self.assert_step(selected, "materials")
            self.assertEqual((selected["workspace"], selected["route"], selected["pack"]), (name, "own", None))
            self.assertIn(name, self.run_cli("next", "--lang", "en"))

    def test_pack_materials_confirmation_and_exact_scope_rollbacks(self):
        ws = self.local / "course"
        init(ws, None, "zh", "test-author", from_pack="econ0010")
        result = self.guide()
        self.assert_step(result, "materials")
        manifest = json.loads((ws / "pack.json").read_bytes())
        self.assertEqual((result["route"], result["workspace"]), ("pack:econ0010", "local/course"))
        self.assertEqual(result["pack"], {"id": "econ0010", "version": manifest["version"],
                                          "pending": [item["name"] for item in manifest["pending"]]})
        path = ws / "scope.json"
        scope = json.loads(path.read_bytes())
        deck = ws / "inputs/week 7.md"
        deck.write_bytes(b"Week 7 slides, page one\n")
        self.assert_step(self.guide(), "materials")
        scope["sources"].append({"id": "S", "kind": "slides", "file": deck.name})
        save(path, scope)
        self.assert_step(self.guide(), "scope")
        before = path.read_bytes()
        self.assertEqual(cli("confirm-scope", ws).returncode, 1)
        self.assertEqual(path.read_bytes(), before)
        goal = {"id": "T1", "label": "Read a matrix", "refs": [{"source": "S", "at": "1"}]}
        scope["targets"] = [goal]
        save(path, scope)
        self.run_cli("confirm-scope", ws)
        self.assert_step(self.guide(), "lesson_review", "write_lesson")
        confirmed = path.read_bytes()
        stored = json.loads(confirmed)["confirmed_inputs"]
        for row in scope["sources"]:
            name = "inputs/" + row["file"]
            self.assertEqual(stored[name], digest((ws / name).read_bytes()))
        self.assertEqual(stored["targets"], digest(json_bytes([goal])))
        self.run_cli("confirm-scope", ws)
        self.assertEqual(path.read_bytes(), confirmed)
        (ws / "inputs/unregistered.md").write_bytes(b"private scratch")
        self.assert_step(self.guide(), "lesson_review", "write_lesson")
        for content in (b"week 8 instead", b"", None):
            if content is None:
                deck.unlink()
            else:
                deck.write_bytes(content)
            result = self.guide()
            self.assert_step(result, "scope", stale=True)
            self.assertEqual(result["changed"], ["inputs/week 7.md"])
        self.assertEqual(result["route"], "pack:econ0010")
        deck.write_bytes(b"Revised week 7\n")
        stale = self.guide()
        required = {
            "schema": 1, "workspace": "local/course", "route": "pack:econ0010", "pack": result["pack"],
            "current": {"id": "scope", "n": 4, "sub": None, "status": "stale"},
            "steps": [{"id": key, "n": i, "status": status} for i, (key, status) in enumerate(zip(
                STEPS, ("done", "done", "done", "stale", "todo", "todo", "todo")), 1)],
            "you_do": {"zh": "看看这次要学哪些内容，告诉我是否合适。",
                       "en": "Check what this lesson will cover and tell me if it looks right."},
            "ai_does": {"zh": "我会列出目标和出处，等你确认后保存。",
                        "en": "I’ll list the goals and sources, then save them once you confirm."},
            "missing": [{"zh": "你对这次学习范围的确认。", "en": "Your confirmation of this lesson’s scope."}],
            "changed": ["inputs/week 7.md"],
            "commands": [shlex.join([Path(sys.executable).as_posix(), "-m", "tutormax", "confirm-scope", "local/course"])],
        }
        self.assertEqual({key: stale[key] for key in required}, required)
        deck.write_bytes(b"Week 7 slides, page one\n")
        scope = json.loads(confirmed)
        scope["sources"].pop()
        save(path, scope)
        result = self.guide()
        self.assert_step(result, "materials")
        self.assertEqual(result["changed"], ["inputs/week 7.md", "scope.json"])
        for key in ("sources", "targets"):
            scope = json.loads(confirmed)
            scope[key][0]["label"] = "Manually revised"
            save(path, scope)
            state = self.guide()
            self.assert_step(state, "scope", stale=True)
            self.assertEqual(state["changed"], ["scope.json"])
        scope = json.loads(confirmed)
        scope["targets"][0]["refs"][0]["source"] = "unknown"
        save(path, scope)
        before = path.read_bytes()
        self.assert_step(self.guide(), "scope", stale=True)
        result = cli("confirm-scope", ws)
        self.assertEqual(result.returncode, 1)
        self.assertIn("known source", result.stderr)
        self.assertEqual(path.read_bytes(), before)

    def test_own_goals_progress_and_language_are_independent_of_gates(self):
        ws = self.local / "goals"
        init(ws, "Elective", "en", "test-author")
        progress = ws / "progress.json"
        self.assertEqual(json.loads(progress.read_bytes()), {"language": "en", "tools": None, "notes": []})
        self.assert_step(self.guide(), "materials")
        path = ws / "scope.json"
        scope = json.loads(path.read_bytes())
        scope["targets"] = [{"id": "T1", "label": "My goal", "refs": []}]
        save(path, scope)
        self.assert_step(self.guide(), "scope")
        confirm_scope(ws)
        self.assert_step(self.guide(), "lesson_review", "write_lesson")
        for file, heading in zip(DOCUMENTS, ("U1", "Q1", "Q1")):
            (ws / file).write_bytes(f"## {heading} One goal\n".encode())
        waiting = self.guide()
        self.assert_step(waiting, "lesson_review", "request_reviews")
        self.assertEqual(len(waiting["commands"]), 2)
        self.fill_reviews(ws)
        self.assertIn("PASS learner-goals", self.run_cli("check", ws))
        self.assert_step(self.guide(), "teach")
        self.assertTrue(self.run_cli("next").startswith("Now ·"))
        self.assertTrue(self.run_cli("next", "--lang", "zh").startswith("当前 ·"))
        self.assertEqual(len(self.run_cli("next", "--lang", "en").splitlines()), 6)
        self.assertEqual(self.guide("--lang", "en"), self.guide("--lang", "zh"))
        for data in (b"{", b"[]", b"\xff", b"[" * 2000 + b"]" * 2000, b'{"current":"export_backup","language":[]}', None):
            if data is None:
                progress.unlink()
            else:
                progress.write_bytes(data)
            self.assert_step(self.guide(), "teach")
        save(progress, {"language": "zh", "tools": True, "notes": ["Try an animation"]})
        self.assertIn("animation", self.guide()["ai_does"]["en"])

    def test_teach_adds_progress_recommendation_without_changing_other_fields_or_gates(self):
        ws = example(self.local)
        confirm_scope(ws)
        waiting = self.guide()
        self.assertNotIn("learning", waiting)
        self.assertNotIn("carry_over", waiting)
        self.assertEqual(waiting["label"], ws.name)
        self.run_cli("record", ws, "--unit", "U2", "--item", "Q2", "--kind", "self_report", "--note", "I understand.")
        self.assertEqual(self.guide(), waiting)
        self.fill_reviews(ws)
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
        with (ws / "learner/events.jsonl").open("ab") as stream:
            stream.write(b"damaged row\n")
        result = cli("next", "--json", cwd=self.temp)
        self.assertEqual(json.loads(result.stdout), after)
        self.assertIn("Skipped line 3.", result.stderr)
        self.assertIn("PASS", self.run_cli("check", ws))
        with ZipFile(self.run_cli("pack", ws).strip()) as archive:
            self.assertNotIn("learner/events.jsonl", archive.namelist())
        (ws / "reviews/math-check.json").unlink()
        self.assertNotIn("learning", self.guide())
        self.assertNotEqual(cli("check", ws).returncode, 0)
        self.assertNotEqual(cli("pack", ws).returncode, 0)

    def test_unreadable_learner_log_does_not_block_teach_or_guess_counts(self):
        ws = example(self.local)
        confirm_scope(ws)
        self.fill_reviews(ws)
        (ws / "learner/events.jsonl").mkdir(parents=True)
        result = cli("next", "--json", cwd=self.temp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Warning", result.stderr)
        report = json.loads(result.stdout)
        self.assert_step(report, "teach")
        self.assertEqual(report["learning"]["next"]["action"], "unavailable")
        self.assertIsNone(report["learning"]["next"]["unit"])
        self.assertTrue(all(count is None for count in report["learning"]["counts"].values()))

    def test_archive_and_reports_are_rechecked_on_each_call(self):
        ws = example(self.local)
        self.assert_step(self.guide(), "scope", stale=True)
        confirm_scope(ws)
        self.fill_reviews(ws)
        self.assert_step(self.guide(), "teach")
        state = self.guide()
        self.assertNotIn("next_segment", state)
        self.assertEqual([shlex.split(c)[3:] for c in state["commands"]],
                         [["pack", "local/probability"], ["backup", "local/probability"]])
        archive = Path(self.run_cli("pack", ws).strip())
        self.assert_step(self.guide(), "teach", exported=True)
        path = ws / "reviews/math-check.json"
        report = json.loads(path.read_bytes())
        report.update(verdict="blocked", unresolved=["Recheck Q1."])
        save(path, report)
        blocked = self.guide()
        self.assert_step(blocked, "lesson_review", "fix_findings")
        self.assertIn("Recheck Q1.", blocked["missing"][0]["en"])
        path.unlink()
        self.assert_step(self.guide(), "lesson_review", "request_reviews")
        save(path, json.loads(self.run_cli("request", ws, "math-check"))["report"])
        pending = self.guide()
        self.assert_step(pending, "lesson_review", "request_reviews")
        self.assertEqual(shlex.split(pending["commands"][0])[-1], "math-check")
        self.fill_reviews(ws)
        for name in (*DOCUMENTS, "pedagogy.md", "scope.json"):
            artifact = ws / name
            original = artifact.read_bytes()
            artifact.write_bytes(original + b"\n")
            state = self.guide()
            self.assert_step(state, "lesson_review", "request_reviews", stale=True)
            self.assertEqual(state["changed"], [name])
            self.assertNotEqual(cli("check", ws).returncode, 0)
            artifact.write_bytes(original)
            self.assert_step(self.guide(), "teach", exported=True)
        archive_data = archive.read_bytes()
        archive.write_bytes(b"damaged archive")
        self.assert_step(self.guide(), "teach")
        archive.write_bytes(archive_data)
        with ZipFile(archive) as zf:
            entries = {name: zf.read(name) for name in zf.namelist()}
        with ZipFile(archive, "w") as zf:
            for name, data in entries.items():
                zf.writestr(name, b"different lesson" if name == "TEACHER.md" else data)
        self.assert_step(self.guide(), "teach")
        archive.write_bytes(archive_data)
        with (ws / "TEACHER.md").open("ab") as handle:
            handle.write(b"Updated explanation\n")
        self.fill_reviews(ws)
        self.assert_step(self.guide(), "teach")
        self.run_cli("pack", ws)
        self.assert_step(self.guide(), "teach", exported=True)

    def test_old_reports_pass_and_unknown_fingerprints_never_blame_a_file(self):
        ws = example(self.local)
        confirm_scope(ws)
        report_fixtures(ws)
        self.assert_step(self.guide(), "teach")
        report_file = ws / "reviews/math-check.json"
        report = json.loads(report_file.read_bytes())
        report["fingerprints"] = {"invented.md": "wrong"}
        save(report_file, report)
        with (ws / "ANSWERS.md").open("ab") as handle:
            handle.write(b"\n")
        state = self.guide()
        self.assert_step(state, "lesson_review", "request_reviews", stale=True)
        self.assertEqual(state["changed"], [])

    def test_old_export_can_identify_changes_for_reports_without_an_inventory(self):
        ws = example(self.local)
        confirm_scope(ws)
        report_fixtures(ws)
        self.run_cli("pack", ws)
        for name in ("TEACHER.md", "PRACTICE.md"):
            with (ws / name).open("ab") as handle:
                handle.write(b"New explanation\n")
        state = self.guide()
        self.assert_step(state, "lesson_review", "request_reviews", stale=True)
        self.assertEqual(state["changed"], ["PRACTICE.md", "TEACHER.md"])

    def test_own_registered_note_and_invalid_primary_refs(self):
        ws = self.local / "notes"
        init(ws, "Elective", "en", "test-author")
        (ws / "inputs/note.md").write_bytes(b"Meeting notes\n")
        path = ws / "scope.json"
        scope = json.loads(path.read_bytes())
        scope["sources"] = [{"id": "N", "kind": "personal-note", "file": "note.md"}]
        save(path, scope)
        self.assert_step(self.guide(), "scope")
        scope["sources"].append({"id": "S", "kind": "syllabus", "file": "syllabus.md"})
        (ws / "inputs/syllabus.md").write_bytes(b"One aim\n")
        scope["targets"] = [{"id": "T1", "label": "Read a matrix", "refs": [{"source": "N", "at": "1"}]}]
        save(path, scope)
        with self.assertRaisesRegex(ValueError, "syllabus/slide"):
            confirm_scope(ws)
        scope["targets"][0]["refs"] = [{"source": "S", "at": "1"}]
        save(path, scope)
        confirm_scope(ws)
        self.assert_step(self.guide(), "lesson_review", "write_lesson")

    def test_continued_pack_preserves_route_and_pack_metadata(self):
        previous = self.local / "pack-01"
        result = cli("init", previous, "--from-pack", "econ0010", "--author-session", "test-author")
        self.assertEqual(result.returncode, 0, result.stderr)
        original = self.guide("local/pack-01")
        self.assertEqual(original["route"], "pack:econ0010")
        self.run_cli("init", "local/pack-02", "--continue-from", "local/pack-01", "--author-session", "test-author")
        state = self.guide("local/pack-02")
        self.assert_step(state, "materials")
        self.assertNotIn("carry_over", state)
        self.assertEqual(state["route"], original["route"])
        self.assertEqual(state["pack"], original["pack"])
        self.assertEqual((self.local / "pack-02/pack.json").read_bytes(), (previous / "pack.json").read_bytes())

    def test_segment_labels_display_without_affecting_scope_or_review_rules(self):
        ws = example(self.local)
        name = "local/probability"
        path = ws / "scope.json"
        self.run_cli("confirm-scope", name)
        self.fill_reviews(ws)
        for value, expected in (
            ("  P1.3 Quadratics \n", "P1.3 Quadratics"),
            ("x" * 120, "x" * 120),
            (42, ws.name),
            ("", ws.name),
            ("\n \t", ws.name),
            ("first\nsecond", ws.name),
            ("first\u2028second", ws.name),
            ("x" * 121, ws.name),
        ):
            with self.subTest(value=value):
                scope = json.loads(path.read_bytes())
                scope["label"] = value
                save(path, scope)
                state = self.guide(name)
                self.assert_step(state, "lesson_review", "request_reviews", stale=True)
                self.assertEqual(state["changed"], ["scope.json"])
                self.assertEqual(state["label"], expected)
                self.assertEqual(json.loads(self.run_cli("progress", name, "--json"))["label"], expected)
                for lang, prefix in (("zh", "当前 · "), ("en", "Now · ")):
                    self.assertTrue(self.run_cli("next", name, "--lang", lang).startswith(prefix + expected + " · "))
                    self.assertEqual(self.run_cli("progress", name, "--lang", lang).splitlines()[0], expected)
                before = path.read_bytes()
                self.run_cli("confirm-scope", name)
                self.assertEqual(path.read_bytes(), before)
                self.fill_reviews(ws)
                self.assertIn("PASS", self.run_cli("check", name))
                self.run_cli("pack", name)

    def test_scope_carry_over_follows_unit_order_and_current_progress(self):
        previous = example(self.local)
        path = previous / "scope.json"
        scope = json.loads(path.read_bytes())
        scope["label"] = "  P1.3 Quadratics "
        save(path, scope)
        (previous / "TEACHER.md").write_bytes(
            b"## U2    Completing the square  \r\n## U1\n### Subheading\n## U3 Another unit\n## U4 Last unit\n")
        (previous / "PRACTICE.md").write_bytes(b"## Q1 Prompt\n## Q2 Prompt\n## Q3 Prompt\n")

        def attempt(unit, item, result, *options):
            self.run_cli("record", "local/probability", "--unit", unit, "--item", item, "--kind", "attempt",
                         "--note", "Synthetic answer", "--result", result, *options)

        attempt("U2", "U2-v1", "partial", "--first-try")
        attempt("U1", "Q3", "wrong", "--first-try")
        attempt("U1", "Q3", "correct", "--hints", "1")
        attempt("U3", "Q2", "correct", "--first-try")
        self.run_cli("record", "local/probability", "--unit", "U4", "--item", "Q1",
                     "--kind", "hint", "--note", "No attempt yet")
        new = "local/algebra-02"
        self.run_cli("init", new, "--continue-from", "local/probability", "--author-session", "test-author")
        state = self.guide(new)
        self.assert_step(state, "scope")
        carry = state["carry_over"]
        self.assertTrue(carry["available"])
        self.assertEqual((carry["previous"], carry["label"], carry["untouched"]), ("probability", "P1.3 Quadratics", ["U4"]))
        self.assertEqual([(row["unit"], row["title"], row["status"]) for row in carry["units"]],
                         [("U2", "Completing the square", "consolidate"), ("U1", "", "reteach")])
        for row, item in zip(carry["units"], ("U2-v1", "Q3")):
            for lang in ("zh", "en"):
                self.assertIn(item, row["reason"][lang])
        for lang in ("zh", "en"):
            summary = carry["summary"][lang]
            for fragment in ("P1.3 Quadratics", "U2", "U1", "U4"):
                self.assertIn(fragment, summary)
            self.assertNotIn("U3", summary)
            self.assertEqual(self.run_cli("next", new, "--lang", lang).splitlines()[-2], summary)

        path = self.temp / new / "scope.json"
        scope = json.loads(path.read_bytes())
        source = scope["sources"][0]
        scope["targets"] = [dict(id="T1", label="A goal", refs=[dict(source=source["id"], at="1")])]
        save(path, scope)
        self.run_cli("confirm-scope", new)
        state = self.guide(new)
        self.assert_step(state, "lesson_review", "write_lesson")
        self.assertNotIn("carry_over", state)
        (self.temp / new / "inputs" / source["file"]).write_bytes(b"Revised outline.\n")
        stale = self.guide(new)
        self.assert_step(stale, "scope", stale=True)
        self.assertEqual(stale["carry_over"], carry)

        attempt("U2", "U2-v2", "correct", "--first-try")
        attempt("U1", "Q3", "correct")
        attempt("U1", "U1-v1", "correct", "--first-try")
        attempt("U4", "U4-v1", "correct", "--first-try")
        mastered = self.guide(new)["carry_over"]
        self.assertTrue(mastered["available"])
        self.assertEqual((mastered["units"], mastered["untouched"]), ([], []))
        self.assertIn("都已掌握", mastered["summary"]["zh"])
        self.assertIn("All units", mastered["summary"]["en"])

    def test_scope_carry_over_is_optional_when_the_previous_segment_is_unreadable(self):
        previous = example(self.local)
        new = "local/algebra-02"
        self.run_cli("init", new, "--continue-from", "local/probability", "--author-session", "test-author")

        def assert_unavailable():
            state = self.guide(new)
            self.assert_step(state, "scope")
            carry = state["carry_over"]
            self.assertFalse(carry["available"])
            self.assertEqual((carry["units"], carry["untouched"]), ([], []))
            self.assertIn("可以跳过", carry["summary"]["zh"])
            self.assertIn("skip", carry["summary"]["en"])

        teacher = previous / "TEACHER.md"
        for data in (b"\xff", b"No unit headings", b"## U1 First\n## U1 Duplicate\n"):
            with self.subTest(data=data):
                teacher.write_bytes(data)
                assert_unavailable()
        shutil.rmtree(previous)
        assert_unavailable()
        path = self.temp / new / "scope.json"
        scope = json.loads(path.read_bytes())
        for value in ("../escape", "sub\\dir", "C:drive", ".", "..", "\x00", [], 3, None, "algebra-02"):
            with self.subTest(previous=value):
                scope["previous"] = value
                save(path, scope)
                assert_unavailable()

    def test_scope_carry_over_does_not_follow_a_previous_workspace_symlink(self):
        prior = example(self.local)
        new = "local/algebra-02"
        self.run_cli("init", new, "--continue-from", "local/probability", "--author-session", "test-author")
        renamed = prior.rename(self.local / "renamed")
        try:
            prior.symlink_to(renamed, target_is_directory=True)
        except OSError:
            self.skipTest("Creating directory symlinks is unavailable")
        state = self.guide(new)
        self.assert_step(state, "scope")
        self.assertFalse(state["carry_over"]["available"])

    def test_exported_segment_suggests_and_runs_the_next_sibling_command(self):
        old = example(self.local)
        path = old / "scope.json"
        scope = json.loads(path.read_bytes())
        scope["author_session"] = "-author's id"
        save(path, scope)
        confirm_scope(old)
        self.fill_reviews(old)
        self.assertNotIn("next_segment", self.guide("local/probability"))
        self.run_cli("pack", old)

        for name, following in (("probability", "probability-2"), ("w7-9", "w7-10"), ("algebra's topic-01", "algebra's topic-02")):
            if old.name != name:
                old = old.rename(self.local / name)
            state = self.guide(f"local/{name}")
            self.assert_step(state, "teach", exported=True)
            self.assertEqual(state["next_segment"]["workspace"], f"local/{following}")

        (self.local / "algebra's topic-02").mkdir()
        (self.local / "algebra's topic-03").write_bytes(b"Occupied filename\n")
        name = "local/algebra's topic-01"
        state = self.guide(name)
        self.assertEqual([shlex.split(item)[3:] for item in state["commands"]], [["pack", name], ["backup", name]])
        suggestion = state["next_segment"]
        self.assertEqual(suggestion["workspace"], "local/algebra's topic-04")
        text = self.run_cli("next", name, "--lang", "en").splitlines()
        self.assertEqual(text[-3:-1], [suggestion["message"]["en"], suggestion["command"]])
        result = subprocess.run(shlex.split(suggestion["command"]), cwd=self.temp, encoding="utf-8", capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        scope = json.loads((self.temp / suggestion["workspace"] / "scope.json").read_bytes())
        self.assertEqual((scope["previous"], scope["author_session"]), ("algebra's topic-01", "-author's id"))
        self.assert_step(self.guide(suggestion["workspace"]), "scope")

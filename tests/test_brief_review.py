"""Check compact CLI handoffs against full requests and the original pack gate."""
import json
import os
import shlex
from copy import deepcopy
from unittest.mock import patch

from tests._support import TemporaryTestCase, cli, example, report_fixtures, save
from tutormax.course import select_pack
from tutormax.pack import pack
from tutormax.review import ROLES, changes_since_last_review, review_request, save_review, unit_digests
from tutormax.workspace import lesson


def read(path):
    return json.loads(path.read_bytes())


class CompactReviewTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.home = example(self.temp)
        self.pack = select_pack(self.home)
        self.reviews = self.pack.path / "reviews"
        self.source = self.temp / "reply.json"

    def result(self, *args):
        process = cli(*args)
        self.assertEqual(process.returncode, 0, process.stderr or process.stdout)
        return process.stdout

    def fixture(self, brief=False):
        templates = {}
        for role in ROLES:
            args = ["request", self.home, role, "--pack", "01"]
            full = json.loads(self.result(*args))
            compact = json.loads(self.result(*args, "--brief"))
            self.assertEqual(compact["pedagogy"], full["pedagogy"])
            self.assertEqual(compact["report"], {k: v for k, v in full["report"].items()
                                                if k not in ("fingerprints", "unit_digests")})
            if role == "step-check":
                self.assertEqual(compact["documents"], ["packs/01/TEACHER.md"])
                self.assertNotIn("sources", compact)
            else:
                self.assertEqual(dict(compact, report=full["report"]), full)
            templates[role] = (compact if brief else full)["report"]
        report_fixtures(self.home, templates)
        return {role: read(self.reviews / (role + ".json")) for role in ROLES}

    @patch.dict(os.environ, {"CODEX_THREAD_ID": "test-author"})
    def test_card_and_required_actions_match_in_both_languages(self):
        def compare(sub):
            full = json.loads(self.result("next", self.home, "--json"))
            self.assertEqual(full["current"]["sub"], sub)
            for lang in ("zh", "en"):
                row = json.loads(self.result("next", self.home, "--brief", "--lang", lang))
                for key in ("current", "pack_id", "changed", "review_first", "preferences", "feedback"):
                    self.assertEqual(row.get(key), full.get(key))
                self.assertEqual(row["missing"], [e[lang] for e in full["missing"]])
                self.assertEqual(row["card"], self.result("next", self.home, "--card", "--lang", lang).rstrip("\n"))
                self.assertEqual(row["commands"], [cmd + (" --brief" if sub == "request_reviews" else "")
                                                  for cmd in full["commands"]])
                if full.get("learning"):
                    self.assertEqual(row["learning"]["next"], full["learning"]["next"])
        compare("request_reviews")
        report_fixtures(self.home)
        path = self.reviews / "math-check.json"
        report = read(path)
        save(path, dict(report, verdict="blocked", unresolved=["Check the sign."]))
        compare("fix_findings")
        save(path, report)
        pack(self.pack)
        compare(None)

    def test_saved_reports_and_export_are_identical(self):
        original = self.fixture()
        expected = pack(self.pack).read_bytes()
        replies = self.fixture(brief=True)
        for role in ROLES:
            (self.reviews / (role + ".json")).unlink()
        for role in ROLES:
            with self.assertRaises(ValueError):
                pack(self.pack)
            save(self.source, replies[role])
            self.result("save-review", self.home, role, self.source, "--pack", "01")
            self.assertEqual(read(self.reviews / (role + ".json")), original[role])
            self.assertEqual(read(self.source), replies[role])
        self.result("check", self.home, "--pack", "01")
        self.assertEqual(pack(self.pack).read_bytes(), expected)

    def test_invalid_input_cannot_overwrite_a_valid_report(self):
        report_fixtures(self.home)
        role = "coverage-check"
        path = self.reviews / (role + ".json")
        raw = path.read_bytes()
        original = read(path)
        def reject():
            with self.assertRaises(ValueError):
                save_review(self.home, "01", role, self.source)
            self.assertEqual(path.read_bytes(), raw)
        for mutation in (dict(role="step-check"), dict(reviewer_session=""), dict(snapshot="outdated"),
                         dict(schema=True), dict(reviewer_session=self.pack.course["author_session"].upper()),
                         dict(reviewer_session=" Test-Fixture-Math-Check "), dict(fingerprints={}),
                         dict(unit_digests={}), dict(items=[]), dict(inventory=[]), dict(verdict="maybe")):
            save(self.source, dict(original, **mutation))
            reject()
        bad = deepcopy(original)
        bad["inventory"][0]["covered_by"] = []
        save(self.source, bad)
        reject()
        for data in [b'{"schema": 1,"schema": 1}', b'{"schema": 1,"verdict": NaN}', b"[]", b"\xff"]:
            self.source.write_bytes(data)
            reject()
        teacher = self.pack.path / "TEACHER.md"
        teacher.write_bytes(teacher.read_bytes() + b"\nCorrection.\n")
        save(self.source, original)
        reject()
        with self.assertRaises(ValueError):
            pack(self.pack)

    def test_non_passing_reports_keep_their_findings_and_block_exports(self):
        report_fixtures(self.home)
        role = "step-check"
        path = self.reviews / (role + ".json")
        for verdict in ("blocked", "pending"):
            response = dict(read(path), verdict=verdict, unresolved=["Show the missing step."])
            save(self.source, response)
            save_review(self.home, "01", role, self.source)
            self.assertEqual(read(path)["unresolved"], response["unresolved"])
            with self.assertRaises(ValueError):
                pack(self.pack)

    def test_full_recheck_for_structure_preamble_legacy_or_damaged_fingerprints(self):
        role = "math-check"
        old = self.fixture()[role]
        path = self.reviews / (role + ".json")
        save(path, old)
        teacher = self.pack.path / "TEACHER.md"
        original = teacher.read_bytes()
        teacher.write_bytes(b"Additional assumptions\n" + original)
        self.assertNotIn("changed_units", review_request(self.pack, role))
        teacher.write_bytes(original + b"\nChanged line.\n")
        self.assertEqual(review_request(self.pack, role)["changed_units"], ["U2"])
        bundle = lesson(self.pack)
        for change in (lambda d: d["unit_digests"].pop("U1"),
                       lambda d: d["unit_digests"].pop("@layout"),
                       lambda d: d["unit_digests"].update(removed="a" * 64),
                       lambda d: d["unit_digests"].update(U1=123),
                       lambda d: d["fingerprints"].update({"TEACHER.md": "0" * 64})):
            modified = deepcopy(old)
            change(modified)
            save(path, modified)
            self.assertEqual(changes_since_last_review(self.pack, role, bundle, unit_digests(bundle)), {})
        save(path, old)
        intro, first, second = original.split(b"## U")
        for body in (intro + b"## U" + second + b"## U" + first, intro + b"## U" + first):
            bundle["contents"]["TEACHER.md"] = body
            self.assertEqual(changes_since_last_review(self.pack, role, bundle, unit_digests(bundle)), {})

    def test_codex_fallback_forwards_brief_to_the_prompt(self):
        command = self.result("request", self.home, "math-check", "--brief", "--codex-command")
        prefix, suffix = command.split(" | ")
        self.assertIn("codex exec -s read-only", suffix)
        flags = shlex.split(prefix)[5:]
        self.assertIn("--brief", flags)
        prompt = self.result(*flags)
        self.assertIn("math-check", prompt)
        self.assertNotIn("unit_digests", prompt)
        self.assertNotIn("fingerprints", prompt)
        self.assertEqual(json.loads(prompt.split("\n\n", 1)[1])["report"]["snapshot"], lesson(self.pack)["snapshot"])

    def test_stdin_and_single_outer_json_fence_preserve_the_reply(self):
        role = "step-check"
        report_fixtures(self.home)
        path = self.reviews / (role + ".json")
        data = read(path)
        path.unlink()
        fence = chr(96) * 3
        body = json.dumps(data)
        envelope = f"{fence}json\r\n{body}\r\n{fence}\n"
        args = ["save-review", self.home, role, "-", "--pack", "01"]
        for wrong in (envelope * 2, envelope + "extra", "Prefix\n" + envelope, body + body):
            result = cli(*args, input=wrong)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertFalse(path.exists())
        result = cli(*args, input=envelope)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({k: v for k, v in read(path).items() if k in data}, data)

    def test_no_incremental_evidence_from_unfinished_reports(self):
        role = "step-check"
        report_fixtures(self.home)
        path = self.reviews / (role + ".json")
        data = read(path)
        teacher = self.pack.path / "TEACHER.md"
        original = teacher.read_bytes()
        for verdict in ("blocked", "pending"):
            teacher.write_bytes(original)
            data.update(verdict=verdict, unresolved=["Unit one still needs work."])
            data["items"][0].update(status="pending", evidence="")
            save(self.source, data)
            save_review(self.home, "01", role, self.source)
            teacher.write_bytes(original + b"\nEdit to unit two.\n")
            request = review_request(self.pack, role)
            self.assertNotIn("changed_units", request)
            self.assertNotIn("previous_report", request)

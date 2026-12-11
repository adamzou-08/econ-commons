"""Reviews check scope breadth, step-by-step sources and whether a student can follow; packs stay small."""
import json
from zipfile import ZipFile

from tests._support import TemporaryTestCase, cli, example, report_fixtures, save
from tutormax.course import select_pack
from tutormax.pack import pack
from tutormax.review import review_request
from tutormax.workspace import MAX_TARGETS, confirm_scope


class ReviewDepthTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.ws = example(self.temp)
        self.pack = self.ws / "packs/01"

    def report(self, role):
        return json.loads((self.pack / "reviews" / f"{role}.json").read_bytes())

    def blocked_by(self, role, change, message):
        report_fixtures(self.ws)
        data = self.report(role)
        change(data)
        save(self.pack / "reviews" / f"{role}.json", data)
        result = cli("check", self.ws)
        self.assertEqual(result.returncode, 1)
        self.assertIn(message, result.stderr)

    def test_pass_says_what_it_checked(self):
        report_fixtures(self.ws)
        result = cli("check", self.ws)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("simulated student", result.stdout)
        self.assertIn("模拟学生", result.stdout)

    def test_a_student_gap_blocks(self):
        gap = {"unit": "U1", "where": "u'(t) = -1, so u(t) = 3 - t", "missing": "integrate and use the initial value"}
        self.blocked_by("step-check", lambda d: d.update(gaps=[gap]), "step-check: a student could not follow")

    def test_scope_inventory_and_step_sources_are_required(self):
        self.blocked_by("coverage-check", lambda d: d.update(inventory=[]), "inventory every case")
        loose = {"source": "S1", "at": "p. 1", "requirement": "both vary", "covered_by": "elsewhere"}
        self.blocked_by("coverage-check", lambda d: d["inventory"].append(loose), "tie each inventoried case")

        def no_claims(data):
            data["items"][0]["claims"] = []
        self.blocked_by("coverage-check", no_claims, "map each formula or result")

    def test_not_examined_needs_a_source(self):
        teacher = self.pack / "TEACHER.md"
        original = teacher.read_text(encoding="utf-8")
        teacher.write_text(original + "\n这一种情形不用会。\n", encoding="utf-8")
        result = cli("request", self.ws, "coverage-check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("第", result.stderr)
        source = json.loads((self.pack / "scope.json").read_bytes())["targets"][0]["refs"][0]["source"]
        teacher.write_text(original + f"\n这一种情形不用会〔出处 {source} p. 1〕。\n", encoding="utf-8")
        self.assertEqual(cli("request", self.ws, "coverage-check").returncode, 0)
        teacher.write_text(original + "\nWe won't need this; consider the other case first.\n", encoding="utf-8")
        self.assertEqual(cli("request", self.ws, "coverage-check").returncode, 0)

    def test_a_pack_holds_at_most_four_targets(self):
        path = self.pack / "scope.json"
        scope = json.loads(path.read_bytes())
        ref = scope["targets"][0]["refs"]
        scope["targets"] = [dict(id=f"T{i}", label=f"Goal {i}", refs=ref) for i in range(1, MAX_TARGETS + 2)]
        save(path, scope)
        result = cli("confirm-scope", self.ws)
        self.assertEqual(result.returncode, 1)
        self.assertIn(str(MAX_TARGETS), result.stderr)

    def test_excerpts_are_reviewed_but_never_exported(self):
        (self.pack / "SOURCES.md").write_text("## T1 · S1 p. 1\nVerbatim passage.\n", encoding="utf-8")
        request = review_request(select_pack(self.ws), "coverage-check")
        self.assertEqual(request["excerpts"], "packs/01/SOURCES.md")
        self.assertIn("SOURCES.md", request["report"]["fingerprints"])
        report_fixtures(self.ws)
        with ZipFile(pack(select_pack(self.ws))) as archive:
            self.assertNotIn("SOURCES.md", archive.namelist())

    def test_a_re_review_points_at_the_changed_units(self):
        report_fixtures(self.ws)
        for role in ("coverage-check", "math-check", "step-check"):
            data = self.report(role)
            fresh = review_request(select_pack(self.ws), role)["report"]
            data.update(unit_digests=fresh["unit_digests"], fingerprints=fresh["fingerprints"])
            save(self.pack / "reviews" / f"{role}.json", data)
        teacher = self.pack / "TEACHER.md"
        # Append without translating line endings in the unchanged first unit on Windows.
        teacher.write_bytes(teacher.read_bytes() + b"\nOne more line in the last unit.\n")
        request = review_request(select_pack(self.ws), "step-check")
        self.assertEqual(request["changed_units"], ["U2"])
        self.assertEqual(request["previous_report"], "packs/01/reviews/step-check.json")
        # A changed source means a full review: no shortcut.
        outline = self.ws / "inputs/syllabus/outline.md"
        outline.write_text(outline.read_text(encoding="utf-8") + "\nNew line.\n", encoding="utf-8")
        confirm_scope(select_pack(self.ws))
        self.assertNotIn("changed_units", review_request(select_pack(self.ws), "step-check"))

    def test_hand_made_exports_are_flagged(self):
        report_fixtures(self.ws)
        (self.pack / "exports").mkdir(exist_ok=True)
        (self.pack / "exports" / "Week_Teacher_Only.zip").write_bytes(b"not a reviewed pack")
        result = cli("check", self.ws)
        self.assertIn("Week_Teacher_Only.zip", result.stderr)
        self.assertIn("not made by pack", result.stderr)

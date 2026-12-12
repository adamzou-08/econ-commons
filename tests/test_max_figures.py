"""Rendering, evidence, the aid ledger and the same bytes in the student ZIP."""
import json
import os
from unittest.mock import patch
from zipfile import ZipFile

from tests._support import ROOT, TemporaryTestCase, cli, example, report_fixtures, save
from tutormax.course import select_pack
from tutormax.figures import render, teaching_tools
from tutormax.guide import brief_step, next_step
from tutormax.pack import pack
from tutormax.portable import digest
from tutormax.review import brief_request, review_request, verify
from tutormax.workspace import confirm_scope, lesson

PHASE = dict(A="0.7,-0.45;0.45,0.7", x0="4,0", slider="a11=0:1.5")
GRID = dict(prior="0.1", sens="0.9", spec="0.9", n="1000")
INTERVAL = {"from": "-1", "to": "1"}


class MaxFigureTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.home = example(self.temp)
        self.folder = select_pack(self.home).path
        self.teacher = self.folder / "TEACHER.md"
        self.original = self.teacher.read_text(encoding="utf-8")

    def generate(self, kind="density", params=None, unit="U1"):
        args = ["aid", self.home, kind, "--pack", "01", "--unit", unit, "--json"]
        args += ["--" + k + "=" + v for k, v in (params or INTERVAL).items()]
        result = cli(*args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(self.home), result.stdout)
        return json.loads(result.stdout)

    def insert(self, snippet):
        self.teacher.write_text(self.original.replace("## U2", "### Main line\n" + snippet + "\n\n## U2"),
                                encoding="utf-8")

    def test_values_and_offline_assets(self):
        for kind, params, expected in (("phase", PHASE, "(2.8, 1.8)"), ("grid", GRID, "90/180"),
                                       ("density", INTERVAL, "0.6827")):
            row, assets = render(kind, "U1", "en", params)
            self.assertIn(expected, row["reading"])
            self.assertTrue(row["snippet"].startswith("[aid "))
            self.assertIn(b"<svg", assets["figure.svg"])
            self.assertIn(b'type="range"', assets["figure.html"])
            self.assertEqual(digest(assets["figure.svg"]), row["sha256"]["figure.svg"])
        row, assets = render("density", "U1", "en", {"to": "1.96"})
        self.assertIn("0.975", row["reading"])
        self.assertNotIn("figure.html", assets)
        for inputs, answer in (({"dist": "uniform", "from": "0.1", "to": "0.4"}, "0.3"),
                               ({"dist": "exp", "from": "0", "to": "1"}, "0.6321")):
            self.assertIn(answer, render("density", "U1", "zh", inputs)[0]["reading"])

    def test_cli_idempotent_and_reviewers_only_receive_readings(self):
        row = self.generate()
        self.assertEqual(self.generate(), row)
        self.assertTrue(row["snippet"].startswith("〔教具 "))
        self.insert(row["snippet"])
        reading = row["folder"] + "/readings.json"
        for role in ("coverage-check", "math-check", "step-check"):
            request = review_request(self.home, role)
            brief = brief_request(request)
            if role == "step-check":
                self.assertNotIn("aid_readings", request)
                self.assertEqual(brief["documents"], ["packs/01/TEACHER.md"])
            else:
                self.assertEqual(brief["aid_readings"], ["packs/01/" + reading])
                self.assertNotIn(".svg", json.dumps(brief))
            self.assertIn(reading, request["report"]["fingerprints"])

    def test_moving_the_grid_to_zero_has_two_distinct_explanations(self):
        page = render("grid", "U1", "en", GRID)[1]["figure.html"]
        self.assertIn(b"pos ? tp(T.l3,w) : den ?", page)
        self.assertIn(b"undefined", page)
        self.assertIn(b"rounded", page)
        self.insert("Choose study aids/notes for this activity.")
        self.assertFalse(lesson(self.home)["figures"])

    def test_complex_modes_do_not_promise_a_constant_distance_ratio(self):
        # From (1, 0), the first distance doubles even though both roots have modulus 0.5.
        example = dict(A="0,-0.125;2,0", x0="1,0")
        for lang, expected in (("zh", "距离"), ("en", "distance")):
            row, assets = render("phase", "U1", lang, example)
            self.assertIn("t=1 (0, 2)", row["reading"])
            self.assertIn("|λ| = 0.5", row["calculations"][1])
            self.assertIn(expected, row["calculations"][1])
            self.assertIn(expected, assets["figure.html"].decode())
            row, _ = render("phase", "U1", lang, dict(example, A="0.3,-0.125;2,0.3", mode="ode"))
            self.assertIn(expected, row["calculations"][1])

    def test_cited_assets_only_deterministic_and_bound_to_manifest(self):
        row = self.generate("phase", PHASE)
        unused = self.generate("grid", GRID)
        self.insert(row["snippet"])
        private = self.folder / row["folder"] / "draft.html"
        private.write_text("private draft", encoding="utf-8")
        report_fixtures(self.home)
        self.assertEqual(cli("check", self.home).returncode, 0)
        first = pack(self.home).read_bytes()
        path = pack(self.home)
        self.assertEqual(first, path.read_bytes())
        with ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.startswith("aids/")]
            self.assertEqual(len(names), 2)
            self.assertNotIn(unused["folder"], str(names))
            self.assertIn(b"aids/", archive.read("START.md"))
            manifest = json.loads(archive.read("manifest.json"))
            for filename, expected in row["sha256"].items():
                name = row["folder"] + "/" + filename
                self.assertEqual(digest(archive.read(name)), expected)
                self.assertEqual(manifest["sha256"][name], expected)
            self.assertNotIn("readings.json", str(names))
            self.assertNotIn("draft.html", str(names))

    def test_modified_reading_misplaced_mark_and_missing_figure_fail_before_review(self):
        row = self.generate()
        snippet = row["snippet"]
        self.insert(snippet)
        report_fixtures(self.home)
        for bad in (snippet.replace("0.6827", "0.99"), snippet.replace("area-as-probability", "population-grid"),
                    snippet.splitlines()[0], snippet.split(" ", 2)[-1], "〔教具 area-as-probability〕",
                    snippet.replace("aids/", "aids/../"), snippet + " 0.99"):
            self.insert(bad)
            with self.assertRaises(ValueError):
                lesson(self.home)
            self.assertEqual(cli("check", self.home).returncode, 1)
        self.teacher.write_text(self.original + "\n" + snippet, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "U1.*U2"):
            lesson(self.home)
        self.insert(snippet)
        (self.folder / row["folder"] / "figure.svg").unlink()
        with self.assertRaises(ValueError):
            pack(self.home)

    def test_replay_rejects_tampering_and_an_updated_figure_needs_new_reviews(self):
        row = self.generate()
        self.insert(row["snippet"])
        report_fixtures(self.home)
        original = lesson(self.home)
        for name in ("figure.svg", "figure.html", "readings.json"):
            path = self.folder / row["folder"] / name
            data = path.read_bytes()
            path.write_bytes(data + b" ")
            with self.assertRaises(ValueError):
                pack(self.home)
            self.assertEqual(cli("check", self.home).returncode, 1)
            path.write_bytes(data)
        reading = self.folder / row["folder"] / "readings.json"
        data = json.loads(reading.read_bytes())
        data["params"]["output"] = str(self.temp / "forbidden")
        save(reading, data)
        with self.assertRaises(ValueError):
            lesson(self.home)
        self.assertFalse((self.temp / "forbidden.svg").exists())
        new = self.generate("density", {"from": "0", "to": "1"})
        self.insert(new["snippet"])
        changed = lesson(self.home)
        self.assertNotEqual(original["snapshot"], changed["snapshot"])
        with self.assertRaisesRegex(ValueError, "stale"):
            verify(self.folder, changed)
        self.assertNotIn("changed_units", review_request(self.home, "math-check"))

    def test_exclude_invalid_inputs_without_creating_assets(self):
        for kind, params in (("phase", dict(PHASE, steps="0")), ("phase", dict(PHASE, x0="nan,0")),
                             ("phase", dict(PHASE, slider="a11=2:3")), ("grid", dict(GRID, prior="0", spec="1")),
                             ("grid", dict(GRID, labels="a,b,c,<x>")), ("density", dict(INTERVAL, sigma="0")),
                             ("density", dict(INTERVAL, prior="0.1")), ("density", {"from": "2", "to": "1"})):
            with self.assertRaises(ValueError):
                render(kind, "U1", "en", params)
        self.assertNotEqual(cli("aid", self.home, "density", "--unit", "../U1", "--to", "1").returncode, 0)
        self.assertFalse((self.folder / "aids").exists())

    @patch.dict(os.environ, {"CODEX_THREAD_ID": "test-writer"})
    def test_recommendations_keep_the_optional_tool_choice(self):
        path = self.folder / "scope.json"
        data = json.loads(path.read_bytes())
        data["targets"][0]["label"] = "Inspect the eigenvalues in a phase diagram"
        save(path, data)
        confirm_scope(self.home)
        self.teacher.unlink()
        row = brief_step(next_step(ROOT, ROOT, self.home), "en")
        self.assertEqual(row["current"]["sub"], "write_lesson")
        self.assertEqual(row["teaching_tools"]["suggested"], [dict(target="T1", kind="phase")])
        other = [dict(id="T1", label="3×3 eigenvalues"), dict(id="T2", label="条件概率无定义"),
                 dict(id="T3", label="Use Bayes' rule with the base rate")]
        self.assertEqual(teaching_tools(other, None)["suggested"], [dict(target="T3", kind="grid")])
        self.assertNotIn("algebra", row["teaching_tools"])
        settings = dict(choices=["sympy"], available={"sympy": True})
        self.assertIn("sym-check", teaching_tools(data["targets"], settings)["algebra"]["en"])
        settings["available"]["sympy"] = False
        self.assertNotIn("algebra", teaching_tools(data["targets"], settings))

    def test_plain_lessons_and_toolbox_rules(self):
        before = lesson(self.home)["snapshot"]
        self.generate()
        self.assertEqual(before, lesson(self.home)["snapshot"])
        self.insert("[aid N11]")
        self.assertFalse(lesson(self.home)["figures"])
        style = self.home / "pedagogy/TEACHING_SKILL.md"
        style.write_text("## 附：本包用到的工具箱条目\n\n1. **N1 A short rule**\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "N11"):
            lesson(self.home)

"""`pack_tool.py aid`: teaching aids drawn from the week's own numbers, readings computed by the tool.

Fixtures are the worked examples already checked by hand in pro/common/example-dialogues.md
(milk-tea shops, cheating-flag Bayes) plus textbook values (Φ(1.96) = 0.975).
"""
import hashlib
import importlib.util
import io
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("pack_tool", ROOT / "pro" / "common" / "pack_tool.py")
pt = importlib.util.module_from_spec(_spec)
_write_bytecode, sys.dont_write_bytecode = sys.dont_write_bytecode, True
try:
    _spec.loader.exec_module(pt)
finally:
    sys.dont_write_bytecode = _write_bytecode


def run(*argv):
    """(exit code, stdout, {suffix: text}) for `pack_tool.py aid ...` writing into a temp figs/ folder."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "work" / "figs" / "U3-aid"
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = pt.main(["aid", *argv, "-o", str(out)])
        files = {s: out.with_name("U3-aid" + s).read_text(encoding="utf-8")
                 for s in (".svg", ".html") if out.with_name("U3-aid" + s).exists()}
    return code, buf.getvalue(), files


MILK_TEA = ("phase", "--A", "0,0.5;0.5,0", "--b", "6,6", "--x0", "8,12;14,10", "--names", "p1,p2")


class AidTest(unittest.TestCase):
    def test_phase_difference_readings(self):
        code, out, files = run(*MILK_TEA)
        self.assertEqual(code, 0)
        for text in ("稳态 x* = (12, 12)", "λ₁ = 0.5，方向 v₁ = (1, 1)", "λ₂ = −0.5，方向 v₂ = (1, −1)",
                     "每期跳到稳态另一侧", "所有方向都收敛", "(−4, 0) = (−2)·v₁ + (−2)·v₂",
                     "t=1 (12, 10) → t=2 (11, 12) → t=3 (12, 11.5)", "t=1 (11, 13) → t=2 (12.5, 11.5)"):
            self.assertIn(text, out)

    def test_printed_mark_passes_the_ledger(self):
        _code, out, _files = run(*MILK_TEA)
        lines = out.splitlines()
        k = next(i for i, line in enumerate(lines) if line.startswith("〔教具"))
        self.assertEqual(pt._AID_CALL.findall(lines[k]), ["vector-field-flow"])
        self.assertTrue(pt._FIG_REF.search(lines[k]))
        reading = pt._READOUT.search(lines[k + 1])
        self.assertGreaterEqual(len(pt._NUMBER.findall(reading.group(1))), 2)
        self.assertIn("figs/U3-aid.html", lines[k])

    def test_phase_saddle_and_spiral(self):
        _code, out, _files = run("phase", "--A", "2,0;0,0.5", "--x0", "1,1")
        self.assertIn("鞍点：只有正好落在 v₂ 方向上的初值回到稳态，其他初值最终沿 v₁ 方向离开", out)
        _code, out, _files = run("phase", "--A", "0.5,-0.6;0.6,0.5", "--x0", "4,0")
        self.assertIn("λ = 0.5 ± 0.6i，|λ| = 0.781", out)
        self.assertIn("t=1 (2, 2.4) → t=2 (−0.44, 2.4)", out)

    def test_phase_spiral_does_not_promise_a_constant_ratio(self):
        # Both roots have modulus 0.5, yet the first step from (1, 0) doubles the distance.
        for lang, rate, caveat in (("zh", "大约按 0.5^t 缩小", "单独一期可能变远"),
                                   ("en", "roughly like 0.5^t", "a single period can take it farther away")):
            _code, out, _files = run("phase", "--A", "0,-0.125;2,0", "--x0", "1,0", "--lang", lang)
            self.assertIn("t=1 (0, 2)", out)
            self.assertIn(rate, out)
            self.assertIn(caveat, out)
            self.assertNotIn("每期缩到", out)
            self.assertNotIn("× each period", out)
        _code, out, _files = run("phase", "--A=-0.1,-0.125;2,-0.1", "--x0", "1,0", "--mode", "ode")
        self.assertIn("大约按 e^(−0.1t) 缩小，但中途可能暂时变远", out)

    def test_phase_differential(self):
        code, out, _files = run("phase", "--A=-1,0.5;0,-2", "--b", "1,2", "--x0", "2,3", "--mode", "ode", "--lang", "en")
        self.assertEqual(code, 0)
        self.assertIn("Steady state x* = (1.5, 1)", out)
        self.assertIn("λ₂ = −2, direction v₂ = (1, −2)", out)
        self.assertIn("Initial gap x₀ − x* = (0.5, 2) = (1.5)·v₁ + (−1)·v₂", out)
        self.assertIn("t=1 (1.916, 1.271)", out)        # x* + 1.5e^-1 v1 - e^-2 v2

    def test_grid_bayes(self):
        _code, out, _files = run("grid", "--prior", "0.02", "--sens", "0.95", "--spec", "0.9",
                                 "--labels", "作弊,没作弊,被标记,没被标记")
        self.assertIn("被标记的一共 117 人，其中作弊的 19 人：P(作弊 | 被标记) = 19/117 ≈ 0.1624", out)
        self.assertNotIn("精确", out)
        _code, out, _files = run("grid", "--n", "100", "--prior", "0.015", "--sens", "0.9", "--spec", "0.95")
        self.assertIn("按概率精确算", out)                   # whole people differ from the exact answer

    def test_density(self):
        _code, out, _files = run("density", "--dist", "uniform", "--lo", "0", "--hi", "0.5", "--from", "0.125", "--to", "0.25")
        self.assertIn("密度高度 = 1/(0.5 − 0) = 2；区间宽 0.125；面积 = 2 × 0.125 = 0.25", out)
        _code, out, _files = run("density", "--from=-1.96", "--to", "1.96")
        self.assertIn("Φ(1.96) − Φ(−1.96) = 0.975 − 0.025 = 0.95", out)
        _code, out, _files = run("density", "--dist", "exp", "--rate", "0.5", "--from", "1")
        self.assertIn("= 0.6065", out)

    def test_outputs_are_deterministic_small_and_self_contained(self):
        for argv in (MILK_TEA + ("--slider", "a12=0:1.5"),
                     ("grid", "--prior", "0.02", "--sens", "0.95", "--spec", "0.9"),
                     ("density", "--from=-1", "--to", "2")):
            _c1, _o1, first = run(*argv)
            _c2, _o2, second = run(*argv)
            self.assertEqual({k: hashlib.sha256(v.encode()).hexdigest() for k, v in first.items()},
                             {k: hashlib.sha256(v.encode()).hexdigest() for k, v in second.items()})
            ET.fromstring(first[".svg"])
            self.assertLess(len(first[".html"].encode()), 16 * 1024)
            self.assertNotRegex(first[".html"], r"\bsrc=|<link|@import|https?://(?!www\.w3\.org/2000/svg)")

    def test_html_starts_from_the_same_numbers(self):
        _code, out, files = run(*MILK_TEA, "--slider", "a12=0:1.5")
        params = re.search(r"const P=(\{.*?\});\n", files[".html"]).group(1)
        self.assertIn('"A":[[0.0,0.5],[0.5,0.0]]', params)
        self.assertIn('value="0.5"', files[".html"])           # the slider starts at the lesson's value

    def test_fmt(self):
        self.assertEqual(pt._fmt(12.125), "12.13")              # halves away from zero, like JS toFixed
        self.assertEqual(pt._fmt(-0.5), "−0.5")
        self.assertEqual(pt._fmt(1e-12), "0")
        self.assertEqual(pt._fmt(float("-inf")), "−∞")

    def test_bad_input_fails_cleanly(self):
        code, _out, files = run("phase", "--A", "1,2,3", "--x0", "1,1")
        self.assertEqual((code, files), (1, {}))
        code, _out, _files = run("grid", "--prior", "0.02")
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()

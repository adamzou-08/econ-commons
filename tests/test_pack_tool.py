"""Tests for pro/common/pack_tool.py, the standalone helper students' AIs run in a sandbox.

Real-file tests read the UCL originals in place (never copied into the repo) and skip
when the files are absent; set ECON_MATHS_DIR to point at another copy of the folder.
"""
import ast
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "pro" / "common" / "pack_tool.py"
_spec = importlib.util.spec_from_file_location("pack_tool", TOOL)
pack_tool = importlib.util.module_from_spec(_spec)
_write_bytecode, sys.dont_write_bytecode = sys.dont_write_bytecode, True     # no __pycache__ in pro/common
try:
    _spec.loader.exec_module(pack_tool)
finally:
    sys.dont_write_bytecode = _write_bytecode

MATHS = Path(os.environ.get("ECON_MATHS_DIR") or Path.home() / "Downloads" / "Mathematics for Econ")
WEEK7_NB = MATHS / "week 7" / "ECON0006-0010 2026-2027 week 71.nb"
AMET_PDF = MATHS / "amet.pdf"
REPO_SKILL = ROOT / "pro" / "common" / "TEACHING_SKILL.md"
DRAFT_SKILL = Path.home() / "Econ0010-0005" / "PEDAGOGY" / "TEACHING_SKILL.draft.md"

try:
    import pypdf
except ImportError:
    pypdf = None

NO_PDF_LIBS = "import sys\nfor m in ('pypdf', 'PyPDF2', 'fitz', 'pymupdf'):\n    sys.modules[m] = None\n"


def run_tool(*args, block_pdf=False):
    """Run pack_tool.py the way a sandbox would: a fresh, isolated interpreter."""
    if block_pdf:
        code = NO_PDF_LIBS + "import runpy\nsys.argv = %r\nrunpy.run_path(%r, run_name='__main__')\n" % (
            ["pack_tool.py", *map(str, args)], str(TOOL))
        cmd = [sys.executable, "-I", "-c", code]
    else:
        cmd = [sys.executable, "-I", str(TOOL), *map(str, args)]
    return subprocess.run(cmd, capture_output=True, encoding="utf-8")


def cell_blocks(text):
    """{number: (style, body)} from nb2txt output."""
    blocks, current = {}, None
    for line in text.splitlines():
        m = re.match(r"^\[(\d{3,})\] (.*)$", line)
        if m:
            current = int(m.group(1))
            blocks[current] = [m.group(2), []]
        elif current is not None:
            blocks[current][1].append(line)
    return {k: (style, "\n".join(body).strip()) for k, (style, body) in blocks.items()}


TINY_NB = r'''(* Content-type: application/vnd.wolfram.mathematica *)

(*** Wolfram Notebook File ***)
(* Internal cache information:
NotebookDataPosition[       158,          7]
*)

(* Beginning of Notebook Content *)
Notebook[{

Cell[CellGroupData[{
Cell["Tiny \[Sigma] notebook", "Title",
 CellChangeTimes->{{3.99353431505164*^9, 3.9959650136165543`*^9}},
 Background->RGBColor[0.88, 1, 0.88],ExpressionUUID->"e355b5fd"],

Cell[TextData[{
 "Stationary state ",
 Cell[BoxData[
  FormBox[
   RowBox[{
    SubscriptBox["x", "s"], "=",
    RowBox[{"-",
     RowBox[{
      SuperscriptBox["A",
       RowBox[{"-", "1"}]], "b"}]}]}], TraditionalForm]],ExpressionUUID->"b1"],
 " for ",
 StyleBox["all", FontSlant->"Italic"],
 " t, see ",
 ButtonBox["notes",
  BaseStyle->"Hyperlink",
  ButtonData->{
    URL["https://example.org/notes"], None}],
 "."
}], "Text",ExpressionUUID->"c1"],

Cell[CellGroupData[{

Cell["Code", "Section"],

Cell[BoxData[
 RowBox[{"xs", "=",
  RowBox[{
   RowBox[{"Inverse", "[", "A", "]"}], ".", "bv"}]}]], "Input",
 CellLabel->"In[1]:="],

Cell[BoxData[
 GraphicsBox[
  TagBox[RasterBox[CompressedData["
1:eJzt0SECRETBLOBSECRET
"], {{0, 1}, {1, 0}}], BoxForm`ImageTag["Byte"]]]], "Output"]
}, Open  ]],

Cell["\<\
A long string that \
continues here.\
\>", \
"Item1"],

Cell["Label \!\(\*SubscriptBox[\(x\), \(1\)]\) and \:03b1 and \[Alpha]", "Text"],

Cell[BoxData[
 FractionBox["d", RowBox[{"d", "t"}]]], "Equation"]
}, Open  ]]
},
WindowSize->{808, 911},
FrontEndVersion->"14.0 for Mac OS X ARM (64-bit) (December 12, 2023)",
StyleDefinitions->"Default.nb"
]
(* End of Notebook Content *)

(* Internal cache information *)
(*CellTagsOutline
CellTagsIndex->{}
*)
'''


class StandaloneTest(unittest.TestCase):
    def test_imports_standard_library_only(self):
        allowed = {"__future__", "argparse", "decimal", "hashlib", "io", "json", "math", "os", "re", "sys", "unicodedata",
                   "zipfile", "collections", "pathlib", "urllib.parse"}
        tree = ast.parse(TOOL.read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add(node.module)
        self.assertLessEqual(imported, allowed)

    def test_help_runs_in_isolated_interpreter(self):
        result = run_tool("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in ("nb2txt", "amet-map", "amet-pages", "skill", "make"):
            self.assertIn(command, result.stdout)


class Nb2TxtTest(unittest.TestCase):
    def test_tiny_notebook(self):
        text = pack_tool.nb_to_text(TINY_NB, "tiny.nb")
        cells = cell_blocks(text)
        self.assertIn("8 cells, numbered [000]-[007]", text.splitlines()[0])
        self.assertEqual([cells[k][0] for k in range(8)],
                         ["Title", "Text", "Section", "Input", "Output", "Item1", "Text", "Equation"])
        self.assertEqual(cells[0][1], "Tiny σ notebook")
        self.assertEqual(cells[1][1], "Stationary state x_s = -A^(-1) b for all t, see notes <https://example.org/notes>.")
        self.assertEqual(cells[3][1], "xs = Inverse[A].bv")
        self.assertEqual(cells[4][1], "[graphic]")
        self.assertEqual(cells[5][1], "A long string that continues here.")
        self.assertEqual(cells[6][1], "Label x_1 and α and α")
        self.assertEqual(cells[7][1], "(d/dt)")
        self.assertNotIn("SECRET", text)
        self.assertNotIn("CompressedData", text)

    def test_string_decoding(self):
        decode = pack_tool.decode_string
        self.assertEqual(decode(r"\[Lambda]\[CapitalLambda]\[ScriptCapitalS]\[DoubleStruckCapitalR]\[EAcute]"), "λΛ𝒮ℝé")
        self.assertEqual(decode(r"\:03b1\.41\|01d4ae \[NoSuchCharacter] \[ not a name"), "αA𝒮 \\[NoSuchCharacter] \\[ not a name")
        self.assertEqual(decode(r"say \"hi\"\\ \!\(\*SuperscriptBox[\(x\), \(2\)]\)"), 'say "hi"\\ x^2')
        tree = pack_tool.parse_wl('f[a, ButtonData->URL["u"], Background->RGBColor[1, 0, 0]]')
        self.assertEqual(tree[0][2][1][1], ("c", "URL", [[("s", "u")]]))
        self.assertEqual(tree[0][2][2][0], ("a", "Background->"))
        with self.assertRaises(ValueError):
            pack_tool.parse_wl("f[{a]}")

    def test_deep_nesting_has_no_recursion_limit(self):
        depth = 6000
        boxes = 'RowBox[{"a", ' * depth + '"b"' + "}]" * depth
        groups = "Cell[CellGroupData[{" * 1500 + 'Cell[BoxData[%s], "Input"]' % boxes + "}, Open]]" * 1500
        cells = list(pack_tool.notebook_cells("Notebook[{%s}]" % groups))
        self.assertEqual(len(cells), 1)
        self.assertEqual(cells[0], ("Input", "a" * depth + "b"))

    def test_cli_writes_file_and_rejects_non_notebooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            nb, out = Path(tmp) / "tiny.nb", Path(tmp) / "out" / "tiny.txt"
            nb.write_text(TINY_NB, encoding="utf-8")
            result = run_tool("nb2txt", nb, "-o", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("[003] Input\nxs = Inverse[A].bv", out.read_text(encoding="utf-8"))
            stdout = run_tool("nb2txt", nb)
            self.assertEqual(stdout.stdout, out.read_text(encoding="utf-8"))
            bad = Path(tmp) / "bad.nb"
            bad.write_text("just some text", encoding="utf-8")
            result = run_tool("nb2txt", bad)
            self.assertEqual(result.returncode, 1)
            self.assertIn("no Notebook", result.stderr)

    @unittest.skipUnless(WEEK7_NB.is_file(), "Frank week 7 notebook not on this machine")
    def test_real_week7_anchors(self):
        text = pack_tool.nb_to_text(WEEK7_NB.read_text(encoding="utf-8"), WEEK7_NB.name)
        cells = cell_blocks(text)
        self.assertEqual(sorted(cells), list(range(233)))
        style, body = cells[121]                     # stationary state x_s = -A^-1 b
        self.assertEqual(style, "Equation")
        self.assertRegex(body, r"x⃗_s = -\s*A\^\(-1\)\.?\s*b⃗")
        self.assertEqual(cells[131], ("Input", "xs = Inverse[A].bv;\n\nMatrixForm[xs]"))
        style, body = cells[227]                     # sigma_s = (R - zeta A) . eta, inverse missing
        self.assertIn("σ⃗_s = (R-ζ A) . η⃗", body)
        self.assertNotIn("^(-1)", body)
        self.assertIn("will not be on the January Exam", cells[101][1])
        self.assertEqual(cells[232][0], "Section")
        self.assertTrue(cells[232][1].startswith("Reading 16"))
        self.assertNotIn("CompressedData", text)


def pypdf_page_texts():
    """Page texts shaped like pypdf output of AMET: printed number = index - 1."""
    return [
        "v2.0 cover",
        "Contents\n1 Review 1\n1.1 Algebra . . . . . . 2\n2 Term 1 - Linear Algebra 3",
        "1\nReview\nIntroductory text.\n1",
        "21Review 21Review 21Review\nbody text 2",
        "2\nTerm 1 - Linear Algebra\nOpening text\n3",
        "42Term 1 - Linear Algebra 42Term 1 - Linear Algebra\nmatrices\n7",
        "52Term 1 - Linear Algebra 52Term 1 - Linear Algebra\nmore\n(x)",
    ] + ["%d2Term 1 - Linear Algebra %d2Term 1 - Linear Algebra\npage" % (p, p) for p in range(6, 13)]


def fitz_page_texts():
    """The same book as PyMuPDF prints it: header split over lines."""
    out = []
    for t in pypdf_page_texts():
        m = re.match(r"^(\d+?)(\d)(Term 1 - Linear Algebra|Review) .*?\n", t)
        out.append("%s\n%s\n%s\n%s\n%s\n" % (m.group(1), m.group(2), m.group(3), m.group(1), m.group(2))
                   + t[m.end():] if m else t)
    return out


class AmetMapTest(unittest.TestCase):
    def check_map(self, result):
        mapping = result["printed_to_index"]
        self.assertEqual({int(p): i for p, i in mapping.items()}, {p: p + 1 for p in range(1, 13)})
        self.assertEqual(result["unmapped_indices"], [0, 1])
        self.assertEqual(result["chapters"], {"Review": 1, "Term 1 - Linear Algebra": 2})
        self.assertEqual(result["duplicate_printed_numbers"], [])

    def test_concatenated_headers(self):
        result = pack_tool.build_page_map(pypdf_page_texts())
        self.check_map(result)
        self.assertEqual(result["inferred"], [])

    def test_split_line_headers(self):
        self.check_map(pack_tool.build_page_map(fitz_page_texts()))

    def test_title_then_number_headers(self):
        texts = ["cover"] + ["Term 1 - Linear Algebra %d\nbody" % p for p in range(10, 20)]
        mapping = pack_tool.build_page_map(texts)["printed_to_index"]
        self.assertEqual(mapping["10"], 1)
        self.assertEqual(mapping["19"], 10)

    def test_ranges_and_names(self):
        self.assertEqual(pack_tool.parse_ranges("46-47,104-105, 12"), [(46, 47), (104, 105), (12, 12)])
        with self.assertRaises(ValueError):
            pack_tool.parse_ranges("47-46")
        with self.assertRaises(ValueError):
            pack_tool.parse_ranges("p46")
        self.assertEqual(pack_tool.range_filename(46, 47), "AMET_p046-047.pdf")
        self.assertEqual(pack_tool.range_filename(104, 104), "AMET_p104.pdf")

    def test_without_pdf_library_exit_3(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "amet.pdf"
            pdf.write_bytes(minimal_pdf(["1"]))
            for args in (["amet-map", pdf], ["amet-pages", pdf, "--pages", "1", "-o", Path(tmp) / "out"]):
                result = run_tool(*args, block_pdf=True)
                self.assertEqual(result.returncode, 3, result.stderr)
                self.assertEqual(len(result.stderr.strip().splitlines()), 1)
                self.assertIn("pypdf", result.stderr)
            self.assertFalse((Path(tmp) / "out").exists())

    @unittest.skipIf(pypdf is None, "pypdf not installed")
    def test_synthetic_pdf_map_and_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            pdf = tmp / "amet.pdf"
            pdf.write_bytes(minimal_pdf(pypdf_page_texts()))
            result = run_tool("amet-map", pdf, "-o", tmp / "map.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.check_map(json.loads((tmp / "map.json").read_text(encoding="utf-8")))
            result = run_tool("amet-pages", pdf, "--pages", "4-5,12", "-o", tmp / "amet", "--map", tmp / "map.json")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(sorted(p.name for p in (tmp / "amet").iterdir()), ["AMET_p004-005.pdf", "AMET_p012.pdf"])
            pages = pypdf.PdfReader(str(tmp / "amet" / "AMET_p004-005.pdf")).pages
            self.assertEqual([p.extract_text().split()[0] for p in pages], ["42Term", "52Term"])
            result = run_tool("amet-pages", pdf, "--pages", "40", "-o", tmp / "amet")
            self.assertEqual(result.returncode, 1)
            self.assertIn("40", result.stderr)

    @unittest.skipUnless(AMET_PDF.is_file() and pypdf is not None, "AMET PDF or pypdf not available")
    def test_real_amet(self):
        reader = pypdf.PdfReader(str(AMET_PDF))
        result = pack_tool.amet_map(AMET_PDF)
        mapping = result["printed_to_index"]
        for printed, title in ((46, "Term 1 - Linear Algebra"), (104, "Term 1 - Differential and Difference Equations")):
            header = reader.pages[mapping[str(printed)]].extract_text().splitlines()[0]
            self.assertTrue(header.startswith(str(printed)), header[:60])
            self.assertIn(title, header)
        with tempfile.TemporaryDirectory() as tmp:
            result = run_tool("amet-pages", AMET_PDF, "--pages", "46-47", "-o", tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            pages = pypdf.PdfReader(str(Path(tmp) / "AMET_p046-047.pdf")).pages
            self.assertEqual([p.extract_text()[:2] for p in pages], ["46", "47"])


def minimal_pdf(page_texts):
    """A small valid PDF (Helvetica text, one line per Td) for exercising the PDF path."""
    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    count = len(page_texts)
    font_id = 3 + 2 * count
    objects = ["<< /Type /Catalog /Pages 2 0 R >>",
               "<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join("%d 0 R" % (3 + 2 * k) for k in range(count)), count)]
    for k, text in enumerate(page_texts):
        ops = ["BT /F1 11 Tf 72 740 Td"]
        for n, line in enumerate(text.split("\n")):
            ops.append(("0 -16 Td " if n else "") + "(%s) Tj" % esc(line))
        stream = (" ".join(ops) + " ET").encode("latin-1")
        objects.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents %d 0 R "
                       "/Resources << /Font << /F1 %d 0 R >> >> >>" % (4 + 2 * k, font_id))
        objects.append(stream)
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for number, obj in enumerate(objects, 1):
        offsets.append(len(out))
        if isinstance(obj, bytes):
            body = b"<< /Length %d >>\nstream\n" % len(obj) + obj + b"\nendstream"
        else:
            body = obj.encode("latin-1")
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % off for off in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


TEACHER_GOOD = """# Week 7 teacher

## U1 Stationary states
### 情景
Two towns trade.
### 符号表
| x_s | stationary state |
### 教具提示
![phase](figs/u1_phase.png)

## U2 Compute the inverse
<!-- kind: calculation -->
### Symbols
A, b
### Teaching aids
Grid in ./figs/u2_grid.png.
"""


def good_tree(root):
    files = {
        "START.md": "Start here.\n",
        "TEACHING_SKILL.md": "Skill.\n",
        "TEACHER.md": TEACHER_GOOD,
        "PRACTICE.md": "## Q1\nSolve.\n\n**Q2.** Invert A.\n",
        "ANSWERS.md": "## Q1\n1\n\n## Q2\nA^-1\n",
        "SCOPE.md": "Scope F[121], AMET p.104.\n",
        "course-sources/README.md": "Originals for personal study.\n",
        "course-sources/frank/week07.txt": "[000] Title\n",
        "course-sources/amet/AMET_p104-105.pdf": "%PDF-1.4 placeholder\n",
    }
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (root / "course-sources/frank/week07.nb").write_bytes(b"Notebook[{}]")
    (root / "figs").mkdir()
    (root / "figs/u1_phase.png").write_bytes(b"\x89PNG fake 1")
    (root / "figs/u2_grid.png").write_bytes(b"\x89PNG fake 2")
    (root / ".DS_Store").write_bytes(b"junk")
    return root


class MakeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.work = good_tree(self.tmp / "work")
        self.zip = self.tmp / "week07.zip"

    def make(self):
        return run_tool("make", self.work, "-o", self.zip)

    def edit(self, rel, old, new):
        path = self.work / rel
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def test_good_tree_writes_zip_with_manifest(self):
        result = self.make()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ERRORS (0)", result.stdout)
        self.assertIn("WARNINGS (0)", result.stdout)
        self.assertFalse((TOOL.parent / "__pycache__").exists())
        with zipfile.ZipFile(self.zip) as archive:
            names = archive.namelist()
            self.assertEqual(names, sorted(names))
            self.assertNotIn(".DS_Store", names)
            self.assertEqual(set(names), {
                "ANSWERS.md", "PRACTICE.md", "SCOPE.md", "START.md", "TEACHER.md", "TEACHING_SKILL.md",
                "course-sources/README.md", "course-sources/amet/AMET_p104-105.pdf",
                "course-sources/frank/week07.nb", "course-sources/frank/week07.txt",
                "figs/u1_phase.png", "figs/u2_grid.png", "manifest.json"})
            manifest = json.loads(archive.read("manifest.json"))
            listed = {f["path"]: f for f in manifest["files"]}
            self.assertEqual(set(listed), set(names) - {"manifest.json"})
            for name, entry in listed.items():
                data = archive.read(name)
                self.assertEqual(entry["sha256"], hashlib.sha256(data).hexdigest())
                self.assertEqual(entry["bytes"], len(data))
            self.assertEqual(manifest["warnings"], [])
            self.assertTrue(all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in archive.infolist()))

    def test_deterministic_bytes(self):
        self.assertEqual(self.make().returncode, 0)
        first = self.zip.read_bytes()
        for path in self.work.rglob("*"):
            os.utime(path, (1_700_000_000, 1_700_000_000))
        self.assertEqual(self.make().returncode, 0)
        self.assertEqual(self.zip.read_bytes(), first)
        inside = self.work / "week07.zip"            # output inside the workdir is not packed or warned about
        self.assertEqual(run_tool("make", self.work, "-o", inside).returncode, 0)
        self.assertEqual(run_tool("make", self.work, "-o", inside).returncode, 0)
        self.assertEqual(inside.read_bytes(), first)

    def test_missing_fig_is_error_and_no_zip(self):
        self.edit("TEACHER.md", "figs/u1_phase.png", "figs/u1_missing.png")
        result = self.make()
        self.assertEqual(result.returncode, 1)
        self.assertIn("TEACHER.md refers to figs/u1_missing.png", result.stdout)
        self.assertFalse(self.zip.exists())

    def test_missing_scenario_is_warning_only(self):
        self.edit("TEACHER.md", "### 情景\n", "### Notes\n")
        result = self.make()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("WARNINGS (1)", result.stdout)
        self.assertIn("U1 has no ### 情景 / ### Scenario subsection", result.stdout)
        with zipfile.ZipFile(self.zip) as archive:
            self.assertEqual(len(json.loads(archive.read("manifest.json"))["warnings"]), 1)

    def test_calculation_unit_needs_no_scenario(self):
        self.assertNotIn("U2", self.make().stdout)
        self.edit("TEACHER.md", "<!-- kind: calculation -->\n", "")
        result = self.make()
        self.assertEqual(result.returncode, 0)
        self.assertIn("U2 has no ### 情景 / ### Scenario subsection", result.stdout)

    def test_missing_symbols_and_aids_warn_in_calculation_units(self):
        self.edit("TEACHER.md", "### Symbols\nA, b\n### Teaching aids\n", "")
        result = self.make()
        self.assertEqual(result.returncode, 0)
        self.assertIn("U2 has no ### 符号表 / ### Symbols subsection", result.stdout)
        self.assertIn("U2 has no ### 教具提示 / ### Teaching aids subsection", result.stdout)

    def test_q_ids_must_match(self):
        self.edit("ANSWERS.md", "## Q2\n", "## Q3\n")
        result = self.make()
        self.assertEqual(result.returncode, 1)
        self.assertIn("without an answer in ANSWERS.md: Q2", result.stdout)
        self.assertIn("not in PRACTICE.md: Q3", result.stdout)
        self.assertFalse(self.zip.exists())

    def test_empty_frank_and_missing_required_file_are_errors(self):
        for name in ("week07.nb", "week07.txt"):
            (self.work / "course-sources/frank" / name).unlink()
        (self.work / "SCOPE.md").unlink()
        result = self.make()
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing required file SCOPE.md", result.stdout)
        self.assertIn("course-sources/frank/ (ECON0010) and course-sources/slides/ (ECON0005) are both empty",
                      result.stdout)
        self.assertFalse(self.zip.exists())

    def test_econ0005_slides_and_extra_files(self):
        for name in ("week07.nb", "week07.txt"):
            (self.work / "course-sources/frank" / name).unlink()
        (self.work / "course-sources/amet/AMET_p104-105.pdf").unlink()
        extras = {"course-sources/slides/week07_slides.pdf": b"%PDF-1.4 placeholder", "STUDENT_GUIDE.md": b"guide",
                  "course-sources/moodle/page.html": b"<p>moodle</p>", "figs/extra.png": b"png",
                  "notes/Thumbs.db": b"kept", "~$draft.md": b"kept too"}
        for rel, data in extras.items():
            (self.work / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.work / rel).write_bytes(data)
        for rel in ("__pycache__/x.pyc", "figs/.hidden.png", ".git/config"):
            (self.work / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.work / rel).write_bytes(b"skip")
        result = self.make()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("WARNINGS (0)", result.stdout)          # no AMET needed for ECON0005
        with zipfile.ZipFile(self.zip) as archive:
            names = set(archive.namelist())
        self.assertLessEqual(set(extras), names)
        self.assertFalse({n for n in names if "pycache" in n or "/." in n or n.startswith(".")})

    def test_soft_warnings(self):
        (self.work / "course-sources/frank/week07.txt").unlink()
        (self.work / "course-sources/amet/AMET_p104-105.pdf").unlink()
        (self.work / "loose.png").write_bytes(b"png")
        result = self.make()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("has a .nb but no .txt", result.stdout)
        self.assertIn("course-sources/amet/ is empty", result.stdout)
        self.assertIn("picture loose.png is at the top level: move it into figs/", result.stdout)


SKILL_EN = """# Teaching skill

## 1 Purpose
Teach well.

## 4 Steps
<!-- toolbox:start -->

### Toolbox A
1. **N1 Ask a question first**: make the need visible.
   - Example: a shop-review puzzle.
2. **I4 Classify, then choose a method**: name the type first.
   - Example: discrete or continuous.
   - Used in 5 clips.

<!-- toolbox:end -->

### How the toolbox reaches class
Pick entries per unit.

## 5 Board
- **V1 Colours stay bound to objects**.

<!-- toolbox:start -->
| Visual | When |
| --- | --- |
| Flow (`vector-field-flow`) | first-order systems |
| Key box (`key-box`) | the hardest step |
<!-- toolbox:end -->

## 6 Voice
Plain.
"""


class SkillTest(unittest.TestCase):
    def check_compact(self, source, out, rules, figures, appendix_heading):
        src, text = source.read_text(encoding="utf-8"), out.read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^## \d+ .*$", text, re.M), re.findall(r"^## \d+ .*$", src, re.M))
        self.assertNotRegex(text, r"(?m)^\s*<!-- toolbox:(start|end) -->\s*$")
        body, sep, appendix = text.partition("\n%s\n" % appendix_heading)
        self.assertTrue(sep, "appendix heading missing")
        self.assertTrue(text.endswith("\n") and appendix.count("\n## ") == 0)
        expected_body = re.sub(r"<!-- toolbox:start -->.*?<!-- toolbox:end -->\n", "", src, flags=re.S)
        squash = lambda t: re.sub(r"\n{3,}", "\n\n", t).strip()
        self.assertEqual(squash(body), squash(expected_body))
        self.assertEqual(re.findall(r"^\d+\. \*\*([A-Z]{1,2}\d{1,2})", appendix, re.M), rules)
        rows = [line for line in appendix.splitlines() if line.startswith("|")]
        self.assertEqual([re.findall(r"`([a-z0-9-]+)`", r.split("|")[1]) for r in rows[2:]], [[f] for f in figures])
        self.assertEqual(len(rows), 2 + len(figures))
        src_lines = set(src.splitlines())
        for line in appendix.splitlines():
            if line.strip():
                self.assertIn(line, src_lines)           # copied verbatim

    def test_english_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, out = Path(tmp) / "SKILL.md", Path(tmp) / "out" / "TEACHING_SKILL.md"
            source.write_text(SKILL_EN, encoding="utf-8")
            result = run_tool("skill", source, "--use", "key-box,I4,V1,I4", "-o", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("already in the text: V1", result.stdout)
            self.check_compact(source, out, ["I4"], ["key-box"], "## Appendix: toolbox entries used in this pack")
            self.assertIn("2. **I4 Classify, then choose a method**: name the type first.\n"
                          "   - Example: discrete or continuous.\n   - Used in 5 clips.\n",
                          out.read_text(encoding="utf-8"))

    def test_unknown_ids_and_broken_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, out = Path(tmp) / "SKILL.md", Path(tmp) / "out.md"
            source.write_text(SKILL_EN, encoding="utf-8")
            result = run_tool("skill", source, "--use", "N1,Z9,no-such-figure", "-o", out)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Z9, no-such-figure", result.stderr)
            self.assertFalse(out.exists())
            source.write_text(SKILL_EN.replace("<!-- toolbox:end -->\n\n## 6", "\n## 6"), encoding="utf-8")
            result = run_tool("skill", source, "--use", "N1", "-o", out)
            self.assertEqual(result.returncode, 1)
            self.assertIn("no matching", result.stderr)

    def test_real_teaching_skill(self):
        sources = [p for p in (REPO_SKILL, DRAFT_SKILL)
                   if p.is_file() and "<!-- toolbox:start -->" in p.read_text(encoding="utf-8")]
        if not sources:
            self.skipTest("no TEACHING_SKILL.md with toolbox markers on this machine")
        for source in sources:
            with self.subTest(source=source.name), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "TEACHING_SKILL.md"
                result = run_tool("skill", source, "--use", "N11,S4,vector-field-flow,key-box", "-o", out)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("removed 2 toolbox block(s)", result.stdout)
                self.assertEqual(len(re.findall(r"^## \d+ ", out.read_text(encoding="utf-8"), re.M)), 7)
                self.check_compact(source, out, ["N11", "S4"], ["vector-field-flow", "key-box"],
                                   "## 附：本包用到的工具箱条目")


if __name__ == "__main__":
    unittest.main()

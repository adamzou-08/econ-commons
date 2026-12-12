# Pack tool · pack_tool.py

The preparing AI uses this small tool to convert a Mathematica notebook to text with fixed cell numbers, cut out AMET pages by printed page number, build teaching aids from the week's own numbers (a static figure, an interactive page and computed readings), check and assemble the lesson-pack ZIP, and check after class whether the aids actually appeared. Students don't need to run it.

**Don't retype the code.** It is long, and retyping is slow and error-prone. Use this one line of Python to extract it from this file into `pack_tool.py` (first put this file in the sandbox: Claude can fetch the original with project_read; ChatGPT can use the Project file path):

```
import re, pathlib; t = pathlib.Path("03_pack-tool.md").read_text(encoding="utf-8"); pathlib.Path("pack_tool.py").write_text(re.search(r"^`{3,}python
(.*?)
`{3,}$", t, re.S | re.M).group(1) + "
", encoding="utf-8")
```

Only copy the code by hand if you really can't get the file. The tool runs on Python 3 and uses only the standard library. Cutting PDF pages needs `pypdf`; if the platform doesn't have it, the tool says so, and you then include the whole PDF and list the pages in the README.

| Command | What it does |
| --- | --- |
| `python3 pack_tool.py nb2txt <notes.nb> -o <notes-cells.txt>` | Converts a notebook to text, numbering cells [000], [001]… in order. Cite them in the lesson as F[cell number] |
| `python3 pack_tool.py amet-map <AMET.pdf>` | Lists which PDF page carries each printed page number |
| `python3 pack_tool.py amet-pages <AMET.pdf> --pages 46-47,104 -o <work>/course-sources/amet` | Cuts out the cited pages by printed page number; file names include the page numbers |
| `python3 pack_tool.py skill <11_TEACHING_SKILL.md> --use N11,S4,vector-field-flow -o <work>/TEACHING_SKILL.md` | Builds the pack's compact teaching skill: drops the full toolbox and appends only the `--use` entries |
| `python3 pack_tool.py aid phase --A 0,0.5;0.5,0 --b 6,6 --x0 8,12 --names p1,p2 --lang en -o <work>/figs/U3-phase` | Builds a teaching aid from the week's own numbers: `figs/U3-phase.svg`, an interactive `figs/U3-phase.html`, and prints the `[aid ID]` line, the "Reading:" line and every reading to paste into the lesson's main line. Kinds: `phase` (2×2 linear system, `--mode diff` or `ode`, `--slider a12=0:1.5` adds one parameter slider), `grid` (base-rate population grid: `--n --prior --sens --spec`), `density` (area under a density: `--dist normal/uniform/exp --from --to`). Write values that start with a minus as `--A=-1,0.5;0,-2` |
| `python3 pack_tool.py make <work> -o <ECON0010-W07-20261125.zip>` | Checks the work folder and packs it. Missing files, figures the lesson mentions but that don't exist, question/answer mismatches, and an `[aid ID]` that is not in the compact skill's appendix are errors. A unit without a scenario, symbol table or teaching aids, an aid that is not at its main-line step, and a figure without a "Reading:" line holding two numbers only get warnings |
| `python3 pack_tool.py audit <lesson.zip> <class-chat.txt>` | After class: compares each unit's planned `[aid ID]` marks with the receipts `[aid U3·ID]` in the class chat and lists what was shown and what was missed |

Sections 5 and 6 of `02_prepare.md` describe the work folder.

## Code

```python
#!/usr/bin/env python3
"""ECON Commons Pro - lesson pack tool (one standalone file).

Copy this file into any Python 3.9+ sandbox and run it. It uses the standard
library only; reading/cutting PDFs needs pypdf (PyPDF2 or PyMuPDF also work).

  python3 pack_tool.py nb2txt "week 7.nb" -o frank_week07.txt
      Mathematica notebook -> plain text, one block per cell, numbered
      [000], [001], ... in document order. Cite cells as F[121].
  python3 pack_tool.py amet-map amet.pdf -o amet_map.json
      Printed page number -> 0-based PDF page index, read from running headers.
  python3 pack_tool.py amet-pages amet.pdf --pages 46-47,104-105 -o work/course-sources/amet
      One PDF per printed-page range: AMET_p046-047.pdf, AMET_p104-105.pdf.
  python3 pack_tool.py skill TEACHING_SKILL.md --use N11,S4,key-box -o work/TEACHING_SKILL.md
      The pack's compact skill: toolbox blocks removed, the chosen entries appended.
  python3 pack_tool.py make work -o week07.zip
      Check the working folder, then write one deterministic ZIP with manifest.json.
  python3 pack_tool.py aid phase --A 0,0.5;0.5,0 --b 6,6 --x0 8,12 --names p1,p2 -o work/figs/U3-phase
      A teaching aid from this week's own numbers: figs/U3-phase.svg, a self-contained interactive
      figs/U3-phase.html, and the 〔教具 ID〕 mark plus computed readings to paste into TEACHER.md.
      Kinds: phase (2x2 linear system, --mode diff|ode, --slider a12=0:1.5), grid (base rate:
      --n --prior --sens --spec), density (--dist normal|uniform|exp, --from --to).
      A value that starts with a minus needs "=": --A=-1,0.5;0,-2
  python3 pack_tool.py audit week07.zip chat.txt -o audit.json
      Aid ledger: each unit's 〔教具 ID〕 marks vs the receipts 〔教具 U3·ID〕 in the class chat.

Exit codes: 0 ok; 1 check failed or bad input; 2 usage error;
3 no PDF library (then attach the whole AMET PDF plus a list of printed pages).
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import sys
import unicodedata
import zipfile
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from urllib.parse import unquote

TOOL_VERSION = "1.1.0"
EXIT_OK, EXIT_FAIL, EXIT_USAGE, EXIT_NO_PDF = 0, 1, 2, 3


# ---------------------------------------------------------------------------
# Wolfram Language reader (iterative: no recursion limit on deep box nesting)
# ---------------------------------------------------------------------------
# Nodes: ("s", raw string body) | ("a", atom text) | ("c", head name or None, args) | ("l", args)
# where args is a list of sequences and a sequence is a list of nodes (`a -> b` is 3 nodes).

_TOKEN = re.compile(r"""
    (?P<ws>(?:\s|\\\r?\n)+)
  | (?P<comment>\(\*)
  | (?P<str>"[^"\\]*(?:\\.[^"\\]*)*")
  | (?P<open><\||[\[{])
  | (?P<close>\|>|[\]}])
  | (?P<comma>,)
  | (?P<atom>(?:[^\s"\[\]{},(<|\\]|\\(?!\r?\n)|\((?!\*)|<(?!\|)|\|(?!>))+)
""", re.S | re.X)
_HEAD_NAME = re.compile(r"[A-Za-z$][\w`$]*$")
_NAMED_RE = re.compile(r"\[([A-Za-z0-9$]+)\]")


def _skip_comment(text, i):
    depth, n = 1, len(text)
    i += 2
    while i < n and depth:
        if text.startswith("(*", i):
            depth, i = depth + 1, i + 2
        elif text.startswith("*)", i):
            depth, i = depth - 1, i + 2
        else:
            i += 1
    return i


def parse_wl(text):
    """Parse Wolfram Language text into a list of top-level nodes."""
    top = ["top", None, [], []]          # kind, head, finished args, current sequence
    stack = [top]
    i, n = 0, len(text)
    while i < n:
        m = _TOKEN.match(text, i)
        if not m:
            if text[i] == '"':
                raise ValueError("unterminated string at offset %d" % i)
            raise ValueError("cannot read character %r at offset %d" % (text[i], i))
        kind, value = m.lastgroup, m.group()
        if kind == "comment":
            i = _skip_comment(text, i)
            continue
        i = m.end()
        frame = stack[-1]
        if kind == "ws":
            continue
        if kind == "str":
            frame[3].append(("s", value[1:-1]))
        elif kind == "atom":
            frame[3].append(("a", value))
        elif kind == "open":
            if value == "[":
                head = frame[3].pop() if frame[3] else None
                name = None
                if head and head[0] == "a":     # `Background->RGBColor[` is option text + head
                    hm = _HEAD_NAME.search(head[1])
                    if hm and hm.start():
                        frame[3].append(("a", head[1][:hm.start()]))
                    name = hm.group() if hm else None
                stack.append(["c", name, [], []])
            else:
                stack.append(["l", None, [], []])
        elif kind == "comma":
            frame[2].append(frame[3])
            frame[3] = []
        else:  # close
            if len(stack) == 1 or (value == "]") != (frame[0] == "c"):
                raise ValueError("unbalanced %r at offset %d" % (value, m.start()))
            stack.pop()
            if frame[2] or frame[3]:
                frame[2].append(frame[3])
            node = ("c", frame[1], frame[2]) if frame[0] == "c" else ("l", frame[2])
            stack[-1][3].append(node)
    if len(stack) != 1:
        raise ValueError("unexpected end of input: %d bracket(s) still open" % (len(stack) - 1))
    return top[3]


def _single(seq):
    return seq[0] if len(seq) == 1 else None


def _arg(node, k):
    args = node[2] if node[0] == "c" else node[1]
    return args[k] if k < len(args) else []


def _call(seq, name=None):
    node = _single(seq) if isinstance(seq, list) else seq
    if node and node[0] == "c" and (name is None or node[1] == name):
        return node
    return None


def _option(node, name):
    """Value sequence of option `name -> value` among a call's arguments."""
    for seq in node[2][1:]:
        key = ""
        for k, item in enumerate(seq):      # `Name->` may be one atom or `Name`, `->`
            if item[0] != "a":
                break
            key += item[1]
            if key in (name + "->", name + ":>"):
                return seq[k + 1:]
    return None


# ---------------------------------------------------------------------------
# Strings: escapes, named characters, linear box syntax \!\( ... \)
# ---------------------------------------------------------------------------

_NAMED = {
    "LineSeparator": "\n", "ParagraphSeparator": "\n\n", "IndentingNewLine": "\n", "NewLine": "\n",
    "Tab": "\t", "InvisibleSpace": "", "InvisibleComma": "", "InvisibleApplication": "",
    "InvisibleTimes": "", "InvisiblePrefixScriptBase": "", "InvisiblePostfixScriptBase": "",
    "ImplicitPlus": "", "AlignmentMarker": "", "Null": "", "ZeroWidthSpace": "", "NoBreak": "",
    "VeryThinSpace": " ", "ThinSpace": " ", "MediumSpace": " ", "ThickSpace": " ",
    "NonBreakingSpace": " ", "SpaceIndicator": " ", "NegativeVeryThinSpace": "",
    "NegativeThinSpace": "", "NegativeMediumSpace": "", "NegativeThickSpace": "",
    "Rule": "->", "RuleDelayed": ":>", "Equal": "==", "LongEqual": "=", "NotEqual": "≠",
    "LessEqual": "≤", "GreaterEqual": "≥", "LessSlantEqual": "≤", "GreaterSlantEqual": "≥",
    "Times": "×", "Cross": "×", "CenterDot": "·", "Divide": "÷", "PlusMinus": "±",
    "MinusPlus": "∓", "Minus": "−", "Prime": "′", "DoublePrime": "″", "Transpose": "ᵀ",
    "ConjugateTranspose": "ᴴ", "HermitianConjugate": "†", "Conjugate": "*", "Degree": "°",
    "Infinity": "∞", "PartialD": "∂", "Del": "∇", "DifferentialD": "d",
    "CapitalDifferentialD": "D", "ExponentialE": "e", "ImaginaryI": "i", "ImaginaryJ": "j",
    "Pi": "π", "Integral": "∫", "ContourIntegral": "∮", "Sum": "∑", "Product": "∏",
    "Sqrt": "√", "Element": "∈", "NotElement": "∉", "Subset": "⊂", "SubsetEqual": "⊆",
    "Superset": "⊃", "SupersetEqual": "⊇", "Union": "∪", "Intersection": "∩", "ForAll": "∀",
    "Exists": "∃", "NotExists": "∄", "EmptySet": "∅", "Not": "¬", "And": "∧", "Or": "∨",
    "Xor": "⊻", "Implies": "⟹", "Equivalent": "⇔", "Therefore": "∴", "Because": "∵",
    "Proportional": "∝", "Congruent": "≡", "Tilde": "~", "TildeTilde": "≈", "TildeEqual": "≃",
    "Function": "↦", "RightArrow": "→", "LeftArrow": "←", "UpArrow": "↑", "DownArrow": "↓",
    "LeftRightArrow": "↔", "MapsTo": "↦", "Piecewise": "{", "RightVector": "⇀", "LeftVector": "↼",
    "DoubleRightArrow": "⇒", "DoubleLeftArrow": "⇐", "DoubleLeftRightArrow": "⇔",
    "LongRightArrow": "⟶", "LongLeftArrow": "⟵", "LongLeftRightArrow": "⟷",
    "Ellipsis": "…", "CenterEllipsis": "⋯", "VerticalEllipsis": "⋮", "Bullet": "•",
    "Dash": "–", "LongDash": "—", "Hyphen": "-", "Checkmark": "✓",
    "OpenCurlyQuote": "‘", "CloseCurlyQuote": "’", "OpenCurlyDoubleQuote": "“",
    "CloseCurlyDoubleQuote": "”", "LeftAngleBracket": "⟨", "RightAngleBracket": "⟩",
    "LeftFloor": "⌊", "RightFloor": "⌋", "LeftCeiling": "⌈", "RightCeiling": "⌉",
    "LeftDoubleBracket": "[[", "RightDoubleBracket": "]]", "LeftBracketingBar": "|",
    "RightBracketingBar": "|", "LeftDoubleBracketingBar": "‖", "RightDoubleBracketingBar": "‖",
    "VerticalSeparator": "|", "VerticalBar": "|", "CircleTimes": "⊗", "CirclePlus": "⊕",
    "CircleDot": "⊙", "Euro": "€", "Micro": "µ", "HBar": "ℏ", "Aleph": "ℵ", "ScriptL": "ℓ",
    "DoubleStruckCapitalR": "ℝ", "DoubleStruckCapitalN": "ℕ", "DoubleStruckCapitalZ": "ℤ",
    "DoubleStruckCapitalQ": "ℚ", "DoubleStruckCapitalC": "ℂ", "DoubleStruckCapitalI": "𝕀",
    "DoubleStruckCapitalE": "𝔼", "DoubleStruckCapitalP": "ℙ", "ScriptCapitalL": "ℒ",
    "ScriptCapitalI": "ℐ", "ScriptCapitalE": "ℰ", "ScriptCapitalF": "ℱ", "ScriptCapitalH": "ℋ",
    "CurlyEpsilon": "ε", "CurlyPhi": "φ", "CurlyTheta": "ϑ", "CurlyRho": "ϱ", "CurlyPi": "ϖ",
    "CurlyKappa": "ϰ", "FinalSigma": "ς", "Mu": "μ", "Nu": "ν", "Xi": "ξ",
    "Angle": "∠", "Square": "□", "FilledSquare": "■", "EmptySquare": "□", "FilledCircle": "●",
    "EmptyCircle": "○", "FivePointedStar": "★", "Star": "⋆", "Diamond": "◇",
    "Lambda": "λ", "CapitalLambda": "Λ", "DescendingEllipsis": "⋱", "AscendingEllipsis": "⋰",
    "OverBrace": "⏞", "UnderBrace": "⏟", "OverBracket": "⎴", "UnderBracket": "⎵",
    "OverParenthesis": "⏜", "UnderParenthesis": "⏝", "Placeholder": "□", "SelectionPlaceholder": "■",
}

_GREEK = ("Alpha Beta Gamma Delta Epsilon Zeta Eta Theta Iota Kappa Lambda Mu Nu Xi Omicron Pi "
          "Rho Sigma Tau Upsilon Phi Chi Psi Omega").split()


def _named_char(name):
    if name in _NAMED:
        return _NAMED[name]
    candidates = []
    if name in _GREEK:
        candidates.append("GREEK SMALL LETTER " + name.upper())
    if name.startswith("Capital") and name[7:] in _GREEK:
        candidates.append("GREEK CAPITAL LETTER " + name[7:].upper())
    fancy = re.fullmatch(r"(Script|DoubleStruck|Gothic)(Capital)?([A-Za-z])", name)
    if fancy:       # ScriptCapitalS -> 𝒮, DoubleStruckCapitalR -> ℝ, GothicCapitalR -> ℜ
        math, letterlike = {"Script": ("MATHEMATICAL SCRIPT", "SCRIPT"),
                            "DoubleStruck": ("MATHEMATICAL DOUBLE-STRUCK", "DOUBLE-STRUCK"),
                            "Gothic": ("MATHEMATICAL FRAKTUR", "BLACK-LETTER")}[fancy.group(1)]
        size, letter = "CAPITAL" if fancy.group(2) else "SMALL", fancy.group(3).upper()
        candidates += ["%s %s %s" % (math, size, letter), "%s %s %s" % (letterlike, size, letter)]
    words = re.findall(r"[A-Z][a-z]*|\d+", name)
    candidates.append(" ".join(w.upper() for w in words))
    accent = re.fullmatch(r"(Capital)?([A-Z])(Acute|Grave|Hat|DoubleDot|Tilde|Cedilla|Ring|Slash|Bar|Breve|Hacek|DoubleAcute|Dot)", name)
    if accent:
        marks = {"Hat": "CIRCUMFLEX", "DoubleDot": "DIAERESIS", "Ring": "RING ABOVE", "Slash": "STROKE",
                 "Bar": "MACRON", "Hacek": "CARON", "DoubleAcute": "DOUBLE ACUTE", "Dot": "DOT ABOVE"}
        candidates.append("LATIN %s LETTER %s WITH %s" % ("CAPITAL" if accent.group(1) else "SMALL", accent.group(2),
                                                          marks.get(accent.group(3), accent.group(3).upper())))
    for cand in candidates:
        if cand:
            try:
                return unicodedata.lookup(cand)
            except KeyError:
                pass
    return "\\[%s]" % name


def decode_string(raw):
    """Decode the body of a notebook string literal (no surrounding quotes)."""
    out = []
    i, n = 0, len(raw)
    while i < n:
        c = raw[i]
        if c != "\\" or i + 1 >= n:
            out.append(c)
            i += 1
            continue
        d = raw[i + 1]
        if d == "\n":
            i += 2
        elif d == "\r":
            i += 3 if raw.startswith("\n", i + 2) else 2
        elif d in "<>":
            i += 2
        elif d == '"':
            out.append('"'); i += 2
        elif d == "\\":
            out.append("\\"); i += 2
        elif d == "n":
            out.append("\n"); i += 2
        elif d == "t":
            out.append("\t"); i += 2
        elif d == "r":
            i += 2
        elif d == "[":
            m = _NAMED_RE.match(raw, i + 1)
            if m:
                out.append(_named_char(m.group(1))); i = m.end()
            else:
                out.append("\\["); i += 2
        elif d in ":.|" or d.isdigit():
            width, start = {":": 4, ".": 2, "|": 6}.get(d, 3), i + (1 if d.isdigit() else 2)
            code = raw[start:start + width]
            try:
                out.append(chr(int(code, 8 if d.isdigit() else 16)))
                i = start + width
            except ValueError:
                out.append(raw[i:i + 2]); i += 2
        else:   # linear box syntax markers: keep for the next pass
            out.append(raw[i:i + 2]); i += 2
    text = "".join(out)
    if "\\" in text:
        text = _linear_boxes(text)
    return text


def _linear_boxes(text):
    """Render linear box syntax like \\!\\(\\*SubscriptBox[\\(x\\), \\(1\\)]\\) as x_1."""
    pieces, i = [], 0
    while True:
        j = text.find("\\!\\(", i)
        if j < 0:
            pieces.append(text[i:])
            break
        pieces.append(text[i:j])
        depth, k = 1, j + 4
        while k < len(text) and depth:
            if text.startswith("\\(", k):
                depth, k = depth + 1, k + 2
            elif text.startswith("\\)", k):
                depth, k = depth - 1, k + 2
            else:
                k += 1
        inner = text[j + 4:k - 2 if depth == 0 else k]
        flat = re.sub(r"\\[()*!]", "", inner)
        try:
            pieces.append(render(parse_wl(flat), linear=True))
        except ValueError:
            pieces.append(flat)
        i = k
    text = "".join(pieces)
    for a, b in (("\\(", ""), ("\\)", ""), ("\\*", ""), ("\\!", ""), ("\\^", "^"), ("\\_", "_"), ("\\/", "/")):
        text = text.replace(a, b)
    return text


# ---------------------------------------------------------------------------
# Box structures -> readable text
# ---------------------------------------------------------------------------

_PASS_FIRST = {
    "Cell", "StyleBox", "FormBox", "TagBox", "InterpretationBox", "AdjustmentBox", "FrameBox",
    "PaneBox", "PanelBox", "ItemBox", "ErrorBox", "TooltipBox", "DynamicWrapperBox", "Style",
    "ActionMenuBox", "OverlayBox", "TextData", "RawData", "OutputFormData", "HoldForm",
}
_GRAPHIC = {
    "GraphicsBox", "Graphics3DBox", "RasterBox", "GraphicsData", "GraphicsComplexBox",
    "GraphicsGroupBox", "Graphics", "Graphics3D", "Image", "CompressedData", "InsetBox",
    "BezierCurveBox", "ArrowBox", "DiskBox", "LineBox", "PointBox", "PolygonBox", "RectangleBox",
    "CircleBox", "BSplineCurveBox", "Inset3DBox", "Raster3DBox", "Image3D",
}
_INTERACTIVE = {
    "DynamicModuleBox", "DynamicBox", "Dynamic", "DynamicModule", "ManipulateBox",
    "LocatorPaneBox", "SliderBox", "Slider2DBox", "CheckboxBox", "PopupMenuBox", "InputFieldBox",
    "PaneSelectorBox", "SetterBox", "TogglerBox", "AnimatorBox", "NamespaceBox", "RadioButtonBox",
    "ProgressIndicatorBox", "ColorSetterBox",
}
_SPACED = {"=", ":=", "->", ":>", "==", "!=", "===", "&&", "||", "<=", ">=", "≤", "≥", "≠",
           "⇒", "⇔", "⟹", "≡", "≈", "∈"}
_COMBINING = {"⇀": "\u20d7", "→": "\u20d7", "_": "\u0305", "¯": "\u0305", "―": "\u0305",
              "^": "\u0302", "~": "\u0303", ".": "\u0307", "..": "\u0308", "˙": "\u0307"}


def _needs_parens(x):
    """True if x has a space or operator outside brackets, e.g. `a_j t` or `-1`."""
    depth = 0
    for ch in x:
        if ch in "([{⟨":
            depth += 1
        elif ch in ")]}⟩":
            depth -= 1
        elif depth == 0 and ch in " +-−=,±⊗·/<>≤≥":
            return True
    return False


def _sup(x):
    return "(%s)" % x if _needs_parens(x) else x


_ENDS_SCRIPT = re.compile(r"(?:[_^](?:\([^()]*\)|[\w.′\u20d7\u0302\u0305∞]+)|\([^()]*/[^()]*\))$")


def _row(vals):
    out = []
    for k, v in enumerate(vals):
        if out and (v[:1].isalnum() or v[:1] == "(") and _ENDS_SCRIPT.search(out[-1]):
            out.append(" ")     # a_j e^t, not a_je^t; (d/dt) x, not (d/dt)x
        if v in _SPACED:
            if out and not out[-1][-1:].isspace():
                out.append(" ")
            out.append(v)
            if k + 1 < len(vals) and not vals[k + 1][:1].isspace():
                out.append(" ")
        elif v in (",", ";") and k + 1 < len(vals) and vals[k + 1][:1] not in ("", " ", "\n"):
            out.append(v + " ")
        else:
            out.append(v)
    return "".join(out)


def _superscript(v):
    base, sup = v[0], v[1]
    if sup in ("′", "″", "‴", "*", "†", "ᵀ", "ᴴ") or sup == "'":
        return base + sup
    return "%s^%s" % (base, _sup(sup))


def _fraction(v):
    text = "%s/%s" % (_sup(v[0]), _sup(v[1]))
    return text if len(text) <= 3 else "(%s)" % text


def _overscript(v):
    base, over = v[0], v[1].strip()
    if over in _COMBINING:
        return (base if len(base) == 1 else "(%s)" % base) + _COMBINING[over]
    return "%s[over %s]" % (base, over)


def _template(name, vals):
    if name in ("Spacer1", "Spacer2"):
        return " "
    one = vals[0] if vals else ""
    wraps = {"Abs": "|%s|", "Norm": "‖%s‖", "Floor": "⌊%s⌋", "Ceiling": "⌈%s⌉", "Ket": "|%s⟩",
             "Bra": "⟨%s|", "Conjugate": "%s*", "Transpose": "%sᵀ", "ConjugateTranspose": "%sᴴ"}
    if name in wraps:
        return wraps[name] % one
    if name == "BraKet" and len(vals) == 2:
        return "⟨%s|%s⟩" % tuple(vals)
    return "".join(vals)


def _list_items(seq):
    node = _single(seq)
    if node and node[0] == "l":
        return node[1]
    return None


def _plan(node, linear):
    """Return (children, combine) for one node; children are nodes or sequences."""
    join = "".join
    if isinstance(node, list):
        return node, join
    kind = node[0]
    if kind == "s":
        text = decode_string(node[1])
        return [], lambda _v: text
    if kind == "a":
        text = node[1] if linear else ""
        return [], lambda _v: text
    if kind == "l":
        return node[1], join
    name, args = node[1], node[2]
    first = args[0] if args else []
    if name in _GRAPHIC:
        return [], lambda _v: "[graphic]"
    if name in _INTERACTIVE:
        return [], lambda _v: "[interactive]"
    if name == "BoxData":
        items = _list_items(first)
        if items is not None:
            return items, "\n".join
        return [first], join
    if name == "RowBox":
        items = _list_items(first)
        return (items, _row) if items is not None else ([first], join)
    if name == "SuperscriptBox" and len(args) >= 2:
        return args[:2], _superscript
    if name == "SubscriptBox" and len(args) >= 2:
        return args[:2], lambda v: "%s_%s" % (v[0], _sup(v[1]))
    if name == "SubsuperscriptBox" and len(args) >= 3:
        return args[:3], lambda v: "%s_%s^%s" % (v[0], _sup(v[1]), _sup(v[2]))
    if name == "FractionBox" and len(args) >= 2:
        return args[:2], _fraction
    if name == "SqrtBox":
        return [first], lambda v: "√" + _sup(v[0])
    if name == "RadicalBox" and len(args) >= 2:
        return args[:2], lambda v: "%s^(1/%s)" % (_sup(v[0]), v[1])
    if name == "OverscriptBox" and len(args) >= 2:
        return args[:2], _overscript
    if name == "UnderscriptBox" and len(args) >= 2:
        return args[:2], lambda v: "%s_%s" % (v[0], _sup(v[1]))
    if name == "UnderoverscriptBox" and len(args) >= 3:
        return args[:3], lambda v: "%s_%s^%s" % (v[0], _sup(v[1]), _sup(v[2]))
    if name == "GridBox":
        rows = _list_items(first) or []
        cells, shape = [], []
        for row_seq in rows:
            row = _list_items(row_seq)
            row = row if row is not None else [row_seq]
            cells.extend(row)
            shape.append(len(row))

        def grid(v, shape=shape):
            out, k = [], 0
            for width in shape:
                out.append("[" + ", ".join(v[k:k + width]) + "]")
                k += width
            return "[" + ", ".join(out) + "]"
        return cells, grid
    if name == "TemplateBox":
        tname = _single(args[1]) if len(args) > 1 else None
        tname = decode_string(tname[1]) if tname and tname[0] == "s" else ""
        items = _list_items(first)
        items = items if items is not None else [first]
        return items, lambda v, t=tname: _template(t, v)
    if name == "ButtonBox":
        data = _option(node, "ButtonData")
        url = None
        for item in (data or []):
            stack = [item]
            while stack and url is None:
                cur = stack.pop()
                if isinstance(cur, tuple) and cur[0] == "c" and cur[1] == "URL" and cur[2]:
                    s = _single(cur[2][0])
                    url = decode_string(s[1]) if s and s[0] == "s" else None
                elif isinstance(cur, tuple) and cur[0] in ("c", "l"):
                    for seq in (cur[2] if cur[0] == "c" else cur[1]):
                        stack.extend(seq)
        return [first], (lambda v, u=url: "%s <%s>" % (v[0], u) if u else v[0])
    if name == "CounterBox":
        return [], lambda _v: "#"
    if name == "ValueBox":
        return [], lambda _v: ""
    if linear and name and not name.endswith("Box") and name not in _PASS_FIRST:
        return args, lambda v, h=name: "%s[%s]" % (h, ", ".join(v))
    return [first], join


def render(root, linear=False):
    """Flatten a node or sequence into text (iterative post-order walk)."""
    values = []
    todo = [(root, None)]
    while todo:
        node, plan = todo.pop()
        if plan is not None:
            count, combine = plan
            got = values[len(values) - count:]
            del values[len(values) - count:]
            values.append(combine(got))
            continue
        kids, combine = _plan(node, linear)
        if not kids:
            values.append(combine([]))
            continue
        todo.append((node, (len(kids), combine)))
        for kid in reversed(kids):
            todo.append((kid, None))
    return values[0] if values else ""


# ---------------------------------------------------------------------------
# nb2txt
# ---------------------------------------------------------------------------

def notebook_cells(text):
    """Yield (style, text) for every leaf cell of a notebook, in document order.

    Leaf cell = a Cell[...] in the notebook's cell tree whose content is not
    CellGroupData; group wrappers are not numbered, inline cells inside text are
    part of their parent cell.
    """
    top = parse_wl(text)
    notebook = next((n for n in top if n[0] == "c" and n[1] == "Notebook"), None)
    if notebook is None:
        raise ValueError("no Notebook[...] expression found - is this a Mathematica .nb file?")
    items = _list_items(_arg(notebook, 0))
    if items is None:
        raise ValueError("Notebook[...] does not start with a list of cells")
    stack = [iter(items)]
    while stack:
        seq = next(stack[-1], None)
        if seq is None:
            stack.pop()
            continue
        for node in seq:
            if not (node[0] == "c" and node[1] == "Cell"):
                continue
            group = _call(_arg(node, 0), "CellGroupData")
            if group is not None:
                inner = _list_items(_arg(group, 0))
                if inner is not None:
                    stack.append(iter(inner))
                continue
            style_node = _single(_arg(node, 1))
            style = decode_string(style_node[1]) if style_node and style_node[0] == "s" else ""
            yield style, _tidy(render(_arg(node, 0)))


def _tidy(text):
    lines = [line.rstrip() for line in text.replace("\r", "").split("\n")]
    text = "\n".join(lines).strip("\n")
    return re.sub(r"\n{3,}", "\n\n", text)


def nb_to_text(text, name="notebook.nb"):
    cells = list(notebook_cells(text))
    width = max(3, len(str(max(len(cells) - 1, 0))))
    head = ["# %s - %d cells, numbered [%s]-[%s] in document order" % (
                name, len(cells), "0" * width, str(max(len(cells) - 1, 0)).zfill(width)),
            "# nb2txt (pack_tool %s). Cite a cell as F[NNN]. [graphic] = picture, "
            "[interactive] = Manipulate/Dynamic object; open the .nb to see them." % TOOL_VERSION, ""]
    body = []
    for k, (style, content) in enumerate(cells):
        body.append("[%s] %s" % (str(k).zfill(width), style or "(no style)"))
        body.append(content if content else "(empty)")
        body.append("")
    return "\n".join(head + body)


# ---------------------------------------------------------------------------
# PDF backends (optional): pypdf, PyPDF2, PyMuPDF
# ---------------------------------------------------------------------------

class _PypdfDoc:
    def __init__(self, lib, path):
        self.lib, self.reader = lib, lib.PdfReader(str(path))
        self.count = len(self.reader.pages)

    def text(self, i):
        try:
            return self.reader.pages[i].extract_text() or ""
        except Exception:      # a broken page must not stop the whole map
            return ""

    def write(self, indices, out):
        writer = self.lib.PdfWriter()
        for i in indices:
            writer.add_page(self.reader.pages[i])
        with open(out, "wb") as fh:
            writer.write(fh)


class _FitzDoc:
    def __init__(self, lib, path):
        self.lib, self.doc = lib, lib.open(str(path))
        self.count = self.doc.page_count

    def text(self, i):
        return self.doc[i].get_text() or ""

    def write(self, indices, out):
        new = self.lib.open()
        for i in indices:
            new.insert_pdf(self.doc, from_page=i, to_page=i)
        new.save(str(out))


def open_pdf(path):
    """Open a PDF with whichever library exists; None if there is none."""
    for module in ("pypdf", "PyPDF2"):
        try:
            lib = __import__(module)
        except ImportError:
            continue
        if hasattr(lib, "PdfReader") and hasattr(lib, "PdfWriter"):
            return _PypdfDoc(lib, path)
    for module in ("pymupdf", "fitz"):
        try:
            lib = __import__(module)
        except ImportError:
            continue
        if hasattr(lib, "open"):
            return _FitzDoc(lib, path)
    return None


def _no_pdf_library(what):
    print("pack_tool %s: no PDF library (pip install pypdf); attach the whole AMET PDF "
          "and list the printed pages instead." % what, file=sys.stderr)
    return EXIT_NO_PDF


# ---------------------------------------------------------------------------
# AMET printed page -> PDF page index
# ---------------------------------------------------------------------------

_KNOWN_TITLE = re.compile(r"(Term \d+ - \S.*|Opening remarks|Review|EconZones|Further reading and final remarks)$")
_CONTENTS_CHAPTER = re.compile(r"^(\d{1,2})\s+([A-Z][^.]*?)\s+(\d{1,4})$")


def _lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def _learn_chapters(pages):
    chapters = {}
    for lines in pages:
        for line in lines:
            m = _CONTENTS_CHAPTER.match(line)
            if m and _KNOWN_TITLE.match(m.group(2)):
                chapters.setdefault(m.group(2), int(m.group(1)))
        if len(lines) >= 2 and re.fullmatch(r"\d{1,2}", lines[0]) and _KNOWN_TITLE.match(lines[1]):
            chapters.setdefault(lines[1], int(lines[0]))
    return chapters


def _page_candidates(lines, chapters):
    strong, weak = set(), set()
    for line in lines[:3]:
        m = re.match(r"^(\d+)(\s*)(\S.*)$", line)
        if m:
            digits, gap, rest = m.groups()
            repeat = rest.find(" " + digits)
            title = (rest[:repeat] if repeat > 0 else rest).strip()
            if title in chapters or _KNOWN_TITLE.match(title):
                chapter = chapters.get(title)
                if not gap and chapter is not None and digits.endswith(str(chapter)) \
                        and len(digits) > len(str(chapter)):
                    strong.add(int(digits[:-len(str(chapter))]))
                elif not gap:
                    weak.update(int(digits[:-k]) for k in (1, 2) if len(digits) > k)
                else:
                    weak.add(int(digits))
    head = lines[:4]
    for k in range(len(head) - 1):      # header split over lines: "46" / "2" / "Term 1 - ..."
        if not re.fullmatch(r"\d{1,4}", head[k]):
            continue
        number = int(head[k])
        if k + 2 < len(lines) and re.fullmatch(r"\d{1,2}", head[k + 1]) \
                and chapters.get(lines[k + 2]) == int(head[k + 1]):
            strong.add(number)
        elif _KNOWN_TITLE.match(head[k + 1]) or head[k + 1] in chapters:
            chapter = chapters.get(head[k + 1])
            if chapter is None:
                weak.add(number)
            elif chapter != number:       # a bare chapter number is a chapter opener, not a page
                strong.add(number)
    for line in lines[:3] + lines[-2:]:
        m = re.match(r"^(.*\S)\s+(\d{1,4})$", line)
        if m and (m.group(1) in chapters or _KNOWN_TITLE.match(m.group(1))):
            strong.add(int(m.group(2)))
    if lines and re.fullmatch(r"\d{1,4}", lines[-1]):
        weak.add(int(lines[-1]))
    return strong, weak


def build_page_map(texts):
    """Map printed page numbers to 0-based indices from per-page text.

    Pages whose running header names a chapter give the printed number directly.
    Other pages (chapter openers, contents) are accepted when their footer number
    fits the header-based offset of their neighbours, or filled in when the pages
    before and after them agree on the offset ("inferred").
    """
    pages = [_lines(t) for t in texts]
    chapters = _learn_chapters(pages)
    strong, weak = {}, {}
    for i, lines in enumerate(pages):
        s, w = _page_candidates(lines, chapters)
        if len(s) == 1:
            strong[i] = s.pop()
        weak[i] = w
    if not strong:          # no running headers recognised: trust weak hints by majority offset
        offsets = Counter(p - i for i, ws in weak.items() for p in ws)
        if offsets:
            best = offsets.most_common(1)[0][0]
            strong = {i: i + best for i, ws in weak.items() if i + best in ws}
    known = sorted(strong)

    def nearby_offset(i):
        before = [k for k in known if k <= i]
        after = [k for k in known if k >= i]
        ref = before[-1] if before else (after[0] if after else None)
        return None if ref is None else strong[ref] - ref

    accepted, how = {}, {}
    for i in range(len(pages)):
        if i in strong:
            accepted[i], how[i] = strong[i], "header"
            continue
        off = nearby_offset(i)
        if off is not None and i + off in weak.get(i, ()):
            accepted[i], how[i] = i + off, "footer"
    ordered = sorted(accepted)
    for i in range(len(pages)):
        if i in accepted:
            continue
        before = [k for k in ordered if k < i]
        after = [k for k in ordered if k > i]
        if before and after:
            off_a, off_b = accepted[before[-1]] - before[-1], accepted[after[0]] - after[0]
            if off_a == off_b and i + off_a > 0:
                accepted[i], how[i] = i + off_a, "inferred"
    printed_to_index, clashes = {}, []
    for i in sorted(accepted):
        p = accepted[i]
        if p in printed_to_index:
            clashes.append(p)
            continue
        printed_to_index[p] = i
    return {
        "printed_to_index": {str(p): printed_to_index[p] for p in sorted(printed_to_index)},
        "inferred": sorted(accepted[i] for i in accepted if how[i] == "inferred"),
        "unmapped_indices": [i for i in range(len(pages)) if i not in accepted],
        "duplicate_printed_numbers": sorted(set(clashes)),
        "chapters": dict(sorted(chapters.items(), key=lambda kv: kv[1])),
        "pdf_pages": len(pages),
    }


def amet_map(pdf_path):
    doc = open_pdf(pdf_path)
    if doc is None:
        return None
    result = build_page_map([doc.text(i) for i in range(doc.count)])
    result = {"tool": "pack_tool %s amet-map" % TOOL_VERSION, "source": Path(pdf_path).name,
              "index_base": 0, **result}
    return result


def parse_ranges(spec):
    ranges = []
    for part in re.split(r"[,\s]+", spec.strip()):
        if not part:
            continue
        m = re.fullmatch(r"(\d+)(?:\s*[-–]\s*(\d+))?", part)
        if not m:
            raise ValueError("bad page range %r (use e.g. 46-47,104)" % part)
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
        if b < a:
            raise ValueError("bad page range %r: end before start" % part)
        ranges.append((a, b))
    if not ranges:
        raise ValueError("no page ranges given")
    return ranges


def range_filename(a, b):
    return "AMET_p%03d.pdf" % a if a == b else "AMET_p%03d-%03d.pdf" % (a, b)


# ---------------------------------------------------------------------------
# make: check a working folder and write the lesson ZIP
# ---------------------------------------------------------------------------

REQUIRED_FILES = ["START.md", "TEACHING_SKILL.md", "TEACHER.md", "PRACTICE.md", "ANSWERS.md",
                  "SCOPE.md", "course-sources/README.md"]
ORIGINALS = (("frank", "ECON0010"), ("slides", "ECON0005"))
LOOSE_TYPES = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".zip")
SUBSECTIONS = [
    ("scenario", ("情景", "Scenario")),
    ("symbols", ("符号表", "Symbols")),
    ("aids", ("教具提示", "Teaching aids")),
]
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
SIZE_LIMIT = 30 * 1024 * 1024
_FIG_REF = re.compile(r"(?<![\w/.-])(?:\./)?figs/[^\s)\]\"'<>`|]+")
_QID = re.compile(r"^[\s>#*_\-+|]*(?:\d+[.)]\s*)?[*_]*Q(\d+)(?!\d)", re.M)
_UNIT = re.compile(r"^##[ \t]+U(\d+)(?!\d)(.*)$", re.M)
_CALC = re.compile(r"<!--\s*kind\s*:\s*calculation\b[^>]*-->", re.I)


def _skipped(name):
    """Only dot-files/dot-folders and __pycache__ stay out of the ZIP; everything else goes in."""
    return name.startswith(".") or name == "__pycache__"


def _files(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if not _skipped(d))
        for name in filenames:
            if _skipped(name):
                continue
            path = Path(dirpath) / name
            out.append(path.relative_to(root).as_posix())
    return sorted(out)


def _read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def _qids(text):
    return [int(q) for q in _QID.findall(text)]


def check_workdir(root, output=None):
    """Return (errors, warnings) for a lesson working folder (`output` = the ZIP to ignore)."""
    root = Path(root)
    skip = Path(output).resolve() if output else None
    errors, warnings = [], []
    if not root.is_dir():
        return ["%s is not a folder" % root], []
    for rel in REQUIRED_FILES:
        if not (root / rel).is_file():
            errors.append("missing required file %s" % rel)
    originals = {}
    for folder, _course in ORIGINALS:
        path = root / "course-sources" / folder
        originals[folder] = _files(path) if path.is_dir() else []
    if not any(originals.values()):
        errors.append("course-sources/frank/ (ECON0010) and course-sources/slides/ (ECON0005) are both empty: "
                      "put the week's course originals in one of them")
    frank_files = originals["frank"]
    if any(f.endswith(".nb") for f in frank_files) and not any(f.endswith(".txt") for f in frank_files):
        warnings.append("course-sources/frank/ has a .nb but no .txt: run `pack_tool.py nb2txt` so cell refs like F[121] can be checked")
    amet = root / "course-sources" / "amet"
    if frank_files and not (amet.is_dir() and _files(amet)):
        warnings.append("course-sources/amet/ is empty: add AMET page extracts (amet-pages) or the whole PDF plus a page list")
    for rel in ("TEACHER.md", "PRACTICE.md", "ANSWERS.md"):
        path = root / rel
        if not path.is_file():
            continue
        for ref in sorted(set(_FIG_REF.findall(_read(path)))):
            ref = ref.rstrip(".,;:!?。，；：、）")
            ref = ref[2:] if ref.startswith("./") else ref
            if ref.endswith("/") or not ref[5:]:
                continue
            if not ((root / ref).is_file() or (root / unquote(ref)).is_file()):
                errors.append("%s refers to %s, which does not exist" % (rel, ref))
    if (root / "PRACTICE.md").is_file() and (root / "ANSWERS.md").is_file():
        practice, answers = _qids(_read(root / "PRACTICE.md")), _qids(_read(root / "ANSWERS.md"))
        missing = sorted(set(practice) - set(answers))
        extra = sorted(set(answers) - set(practice))
        if missing:
            errors.append("Q ids in PRACTICE.md without an answer in ANSWERS.md: %s" % ", ".join("Q%d" % q for q in missing))
        if extra:
            errors.append("Q ids in ANSWERS.md that are not in PRACTICE.md: %s" % ", ".join("Q%d" % q for q in extra))
        if not practice:
            warnings.append("PRACTICE.md has no Q ids (Q1, Q2, ...) at the start of a line")
        dupes = sorted(q for q, c in Counter(practice).items() if c > 1)
        if dupes:
            warnings.append("PRACTICE.md repeats %s at the start of a line; check numbering" % ", ".join("Q%d" % q for q in dupes))
    if (root / "TEACHER.md").is_file():
        warnings.extend(_unit_warnings(_read(root / "TEACHER.md")))
        if (root / "TEACHING_SKILL.md").is_file():
            more_errors, more_warnings = ledger_check(_read(root / "TEACHING_SKILL.md"), _read(root / "TEACHER.md"))
            errors.extend(more_errors)
            warnings.extend(more_warnings)
    for item in sorted(os.listdir(root)):
        if _skipped(item) or (root / item).resolve() == skip or not (root / item).is_file():
            continue
        if item.lower().endswith(".zip"):
            warnings.append("%s at the top level will be packed inside the ZIP; remove it if it is an old pack" % item)
        elif item.lower().endswith(LOOSE_TYPES):
            warnings.append("picture %s is at the top level: move it into figs/ and refer to it as figs/%s" % (item, item))
    return errors, warnings


def _units(text):
    """[(number, rest of the heading line, body)] for each ## U<n> heading of TEACHER.md."""
    out = []
    for m in _UNIT.finditer(text):
        nxt = re.compile(r"^#{1,2}[ \t]", re.M).search(text, m.end())
        out.append((int(m.group(1)), m.group(2), text[m.end():nxt.start() if nxt else len(text)]))
    return out


def _subsection(body, names):
    """Text under the first ### heading that contains one of `names`, or ''."""
    parts = re.split(r"^###[ \t]+(.*)$", body, flags=re.M)
    for k in range(1, len(parts), 2):
        if any(n.lower() in parts[k].lower() for n in names):
            return parts[k + 1]
    return ""


def _unit_warnings(text):
    warnings = []
    units = _units(text)
    if not units:
        return ["TEACHER.md has no unit headings (## U1 ..., ## U2 ...)"]
    seen = Counter(n for n, _rest, _body in units)
    for number in sorted(n for n, c in seen.items() if c > 1):
        warnings.append("TEACHER.md has more than one ## U%d heading" % number)
    for number, rest, body in units:
        headings = [h.strip() for h in re.findall(r"^###[ \t]+(.+)$", body, re.M)]
        calculation = bool(_CALC.search(body) or _CALC.search(rest))
        for key, names in SUBSECTIONS:
            if key == "scenario" and calculation:
                continue
            if not any(any(name.lower() in h.lower() for name in names) for h in headings):
                warnings.append("U%d has no ### %s / ### %s subsection" % (number, names[0], names[1]))
    return warnings


# ---------------------------------------------------------------------------
# Aid ledger: one mark from lesson plan to class chat
#   TEACHER.md, at the main-line step it serves:  〔教具 vector-field-flow〕 figs/U3-phase.html
#   next line, for a figure:                       读图：... (at least two concrete numbers)
#   class chat, once the tutor has shown it:      〔教具 U3·vector-field-flow〕
# ---------------------------------------------------------------------------

APPENDIX_HEADS = ("## 附：本包用到的工具箱条目", "## Appendix: toolbox entries used in this pack")
_MAIN_LINE = ("主线", "Main line")
_AID_CALL = re.compile(r"[〔\[【]\s*(?:教具|aid)\s*(?!U\d)([A-Za-z0-9][A-Za-z0-9-]*)\s*[〕\]】]", re.I)
_RECEIPT = re.compile(r"[〔\[【]\s*(?:教具|aid)\s*U(\d+)\s*[·・.:：/ -]\s*([A-Za-z0-9-]+)\s*[〕\]】]", re.I)
_READOUT = re.compile(r"(?:读图|Reading|Read)\s*[：:](.*)", re.I)
_NUMBER = re.compile(r"(?<![A-Za-z\d.])[-−]?\d+(?:\.\d+)?")


def appendix_ids(skill_text):
    """(ids appended to a pack's compact skill, rule ids kept in its main text), or None: ledger off."""
    for head in APPENDIX_HEADS:
        k = skill_text.find(head)
        if k >= 0:
            rules, figures = _toolbox_entries([skill_text[k + len(head):].split("\n")])
            return list(rules) + list(figures), set(_KEPT_RULE.findall(skill_text[:k]))
    return None


def unit_aids(teacher_text):
    """{unit number: ids of the 〔教具 ID〕 marks in that unit, in order}."""
    plan = {}
    for number, _rest, body in _units(teacher_text):
        plan[number] = list(dict.fromkeys(plan.get(number, []) + _AID_CALL.findall(body)))
    return plan


def ledger_check(skill_text, teacher_text):
    """(errors, warnings) tying TEACHER.md's 〔教具 ID〕 marks to the compact skill; silent without its appendix."""
    found = appendix_ids(skill_text)
    if found is None:
        return [], []
    appended, kept = found
    errors, warnings, used = [], [], set()
    for number, _rest, body in _units(teacher_text):
        ids = list(dict.fromkeys(_AID_CALL.findall(body)))
        used.update(ids)
        stray = [i for i in ids if i not in appended and i not in kept]
        if stray:
            errors.append("U%d marks %s, not in the TEACHING_SKILL.md appendix: fix the id or rerun `skill --use`"
                          % (number, ", ".join("〔教具 %s〕" % i for i in stray)))
        if not ids:
            warnings.append("U%d has no 〔教具 ID〕 mark: fine for a talk-only unit; otherwise put each aid "
                            "at the ### 主线 step it serves" % number)
        elif not _AID_CALL.search(_subsection(body, _MAIN_LINE)):
            warnings.append("U%d: 〔教具 …〕 is only outside ### 主线 / Main line: move it to the step it serves" % number)
        lines = body.split("\n")
        for k, line in enumerate(lines):
            mark = _AID_CALL.search(line)
            if not (mark and _FIG_REF.search(line)):
                continue
            after = next((x for x in lines[k + 1:] if x.strip()), "")
            readout = _READOUT.search(line[mark.end():]) or _READOUT.search(after)
            if not (readout and len(_NUMBER.findall(readout.group(1))) >= 2):
                warnings.append("U%d: %s shows a figure; add a line 读图：/ Reading: with at least two concrete "
                                "numbers from it" % (number, mark.group(0)))
    unused = [i for i in appended if i not in used]
    if unused:
        warnings.append("appendix entries no 〔教具 ID〕 mark uses: %s" % ", ".join(unused))
    return errors, warnings


def audit(teacher_text, chat_text):
    """Deterministic report: per unit, the 〔教具 ID〕 marks planned vs the receipts in the class chat."""
    plan = unit_aids(teacher_text)
    seen = sorted({(int(u), i) for u, i in _RECEIPT.findall(chat_text)})
    units, planned, executed = [], 0, 0
    for unit, ids in sorted(plan.items()):
        done = [i for i in ids if (unit, i) in seen]
        units.append({"unit": "U%d" % unit, "planned": ids, "executed": done,
                      "missing": [i for i in ids if i not in done]})
        planned, executed = planned + len(ids), executed + len(done)
    return {
        "format": "econ-commons-aid-audit", "tool": "pack_tool %s audit" % TOOL_VERSION,
        "teacher_sha256": hashlib.sha256(teacher_text.encode("utf-8")).hexdigest(),
        "chat_sha256": hashlib.sha256(chat_text.encode("utf-8")).hexdigest(),
        "planned": planned, "executed": executed, "units": units,
        "unplanned": ["U%d·%s" % r for r in seen if r[1] not in plan.get(r[0], [])],
    }


def build_zip(root, out_path, warnings=()):
    """Write a deterministic ZIP of `root` plus manifest.json. Returns the manifest."""
    root, out_path = Path(root), Path(out_path)
    out_resolved = out_path.resolve()
    entries = []
    for rel in _files(root):
        if rel == "manifest.json" or (root / rel).resolve() == out_resolved:
            continue
        data = (root / rel).read_bytes()
        entries.append((rel, data))
    manifest = {
        "format": "econ-commons-pro-lesson",
        "tool": "pack_tool %s make" % TOOL_VERSION,
        "files": [{"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                  for rel, data in entries],
        "warnings": list(warnings),
    }
    entries.append(("manifest.json", (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")))
    entries.sort(key=lambda e: e[0])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for rel, data in entries:
            info = zipfile.ZipInfo(rel, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            zf.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(buf.getvalue())
    return manifest


# ---------------------------------------------------------------------------
# skill: compact TEACHING_SKILL.md for one pack
# ---------------------------------------------------------------------------

TOOLBOX_START, TOOLBOX_END = "<!-- toolbox:start -->", "<!-- toolbox:end -->"
_RULE_ITEM = re.compile(r"^\s*\d+\.\s+\*\*([A-Z]{1,2}\d{1,2})(?!\w)")
_KEPT_RULE = re.compile(r"\*\*([A-Z]{1,2}\d{1,2})(?!\w)")
_TABLE_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
_CODE_ID = re.compile(r"`([a-z0-9][a-z0-9-]*)`")


def _cut_toolbox(lines):
    """Split lines into (kept lines, toolbox blocks). Blank lines around a cut collapse to one."""
    kept, blocks, i = [], [], 0
    while i < len(lines):
        marker = lines[i].strip()
        if marker == TOOLBOX_END:
            raise ValueError("line %d: %s without %s" % (i + 1, TOOLBOX_END, TOOLBOX_START))
        if marker != TOOLBOX_START:
            kept.append(lines[i])
            i += 1
            continue
        j = i + 1
        while j < len(lines) and lines[j].strip() not in (TOOLBOX_START, TOOLBOX_END):
            j += 1
        if j == len(lines) or lines[j].strip() != TOOLBOX_END:
            raise ValueError("line %d: %s has no matching %s" % (i + 1, TOOLBOX_START, TOOLBOX_END))
        blocks.append(lines[i + 1:j])
        i = j + 1
        if kept and not kept[-1].strip() and i < len(lines) and not lines[i].strip():
            i += 1
    return kept, blocks


def _toolbox_entries(blocks):
    """Rule items {id: lines} and figure rows {id: (row, header, separator)}, in document order."""
    rules, figures = {}, {}
    for block in blocks:
        header, k = None, 0
        while k < len(block):
            line = block[k]
            m = _RULE_ITEM.match(line)
            if m:
                entry, k = [line], k + 1
                while k < len(block) and block[k].strip() and block[k][:1] in " \t":
                    entry.append(block[k])
                    k += 1
                rules.setdefault(m.group(1), entry)
                continue
            if line.lstrip().startswith("|"):
                if k + 1 < len(block) and _TABLE_SEPARATOR.match(block[k + 1]):
                    header, k = (line, block[k + 1]), k + 2
                    continue
                first_cell = line.strip().strip("|").split("|")[0]
                ids = _CODE_ID.findall(first_cell)
                if header and ids:
                    figures.setdefault(ids[-1], (line,) + header)
            else:
                header = None
            k += 1
    return rules, figures


def compact_skill(text, use):
    """Return (compact text, report) or raise ValueError listing unknown ids."""
    lines = text.replace("\r\n", "\n").split("\n")
    kept, blocks = _cut_toolbox(lines)
    if not blocks:
        raise ValueError("no %s ... %s blocks found: pass the full TEACHING_SKILL.md" % (TOOLBOX_START, TOOLBOX_END))
    rules, figures = _toolbox_entries(blocks)
    wanted = list(dict.fromkeys(i.strip() for i in use if i.strip()))
    kept_ids = set(_KEPT_RULE.findall("\n".join(kept)))
    unknown = [i for i in wanted if i not in rules and i not in figures and i not in kept_ids]
    if unknown:
        raise ValueError("unknown toolbox id(s): %s" % ", ".join(unknown))
    chosen = set(wanted)
    rule_ids = [i for i in rules if i in chosen]
    figure_ids = [i for i in figures if i in chosen]
    already = [i for i in wanted if i not in rules and i not in figures]
    chinese = "## 1 目的" in text
    out = "\n".join(kept).rstrip("\n") + "\n\n"
    out += "## 附：本包用到的工具箱条目\n" if chinese else "## Appendix: toolbox entries used in this pack\n"
    for i in rule_ids:
        out += "\n" + "\n".join(rules[i])
    if rule_ids:
        out += "\n"
    current = None
    for i in figure_ids:
        row, head, sep = figures[i]
        if (head, sep) != current:
            out += "\n%s\n%s\n" % (head, sep)
            current = (head, sep)
        out += row + "\n"
    report = {"blocks_removed": len(blocks), "rules": rule_ids, "figures": figure_ids, "already_in_text": already}
    return out, report


# ---------------------------------------------------------------------------
# aid: teaching aids drawn from this week's own numbers
#   <out>.svg  static figure (any viewer)      <out>.html  self-contained interactive page
#   stdout     the 〔教具 ID〕 mark, a 读图 line and every reading, all computed here
# ---------------------------------------------------------------------------

AID_IDS = {"phase": "vector-field-flow", "grid": "population-grid", "density": "area-as-probability"}
_STATIC = {"bg": "#fbfaf7", "fg": "#1d2b2a", "mute": "#6b7a77", "line": "#cdd5d2", "soft": "#dfe6e3",
           "a": "#14756c", "b": "#b4532f", "c": "#3b5ba5"}
_LIVE = {k: "var(--%s)" % k for k in _STATIC}
_FONT = "system-ui,-apple-system,'PingFang SC','Microsoft YaHei',sans-serif"
_SUB = ("₁", "₂")

_AID_PAGE = """<!doctype html>
<html lang="__LANG__"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#fbfaf7;--fg:#1d2b2a;--mute:#6b7a77;--line:#cdd5d2;--soft:#dfe6e3;--a:#14756c;--b:#b4532f;--c:#3b5ba5}
@media (prefers-color-scheme:dark){:root{--bg:#141a19;--fg:#e4ebe9;--mute:#94a3a0;--line:#3a4644;--soft:#2a3432;--a:#4fc3b3;--b:#f08a63;--c:#93a9ef}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 __FONT__}
main{max-width:640px;margin:0 auto;padding:16px}
h1{font-size:17px;font-weight:600;margin:0 0 10px}
svg{width:100%;height:auto;display:block;touch-action:none;user-select:none}
label{display:flex;gap:10px;align-items:center;margin:4px 0;font-size:14px}
label span{min-width:4.5em;text-align:right;font-variant-numeric:tabular-nums}
input[type=range]{flex:1;accent-color:var(--a)}
ul{margin:10px 0 0;padding-left:1.2em;font-variant-numeric:tabular-nums}
.hint{color:var(--mute);font-size:13px;margin:8px 0 0}
</style></head><body><main><h1>__TITLE__</h1>__SVG____CONTROLS__<ul id="out"></ul><p class="hint">__HINT__</p></main>
<script>
const P=__PARAMS__;
const NS='http://www.w3.org/2000/svg',$=id=>document.getElementById(id);
function add(g,t,a,s){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(s!=null)e.textContent=s;g.appendChild(e);return e}
function fm(x,s){s=s||4;if(!isFinite(x))return x>0?'∞':'−∞';if(Math.abs(x)<1e-9)return'0';const d=Math.max(0,Math.min(8,s-1-Math.floor(Math.log10(Math.abs(x)))));let t=x.toFixed(d);if(t.includes('.'))t=t.replace(/0+$/,'').replace(/\\.$/,'');return t==='-0'?'0':t.replace('-','−')}
const tp=(s,o)=>s.replace(/\\{(\\w+)\\}/g,(m,k)=>o[k]),pt=v=>'('+v.map(c=>fm(c)).join(', ')+')';
function say(lines){const o=$('out');o.textContent='';for(const l of lines){const li=document.createElement('li');li.textContent=l;o.appendChild(li)}}
{__JS__}
</script></body></html>
"""


def _fmt(x, sig=4):
    """Numbers as the readings show them: `sig` significant figures, halves away from zero, − for minus."""
    x = float(x)
    if not math.isfinite(x):
        return "∞" if x > 0 else "−∞"
    if abs(x) < 1e-9:
        return "0"
    d = max(0, min(8, sig - 1 - math.floor(math.log10(abs(x)))))
    s = str(Decimal(x).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s == "-0" else s.replace("-", "−")


def _pt(v):
    return "(" + ", ".join(_fmt(c) for c in v) + ")"


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _el(tag, text=None, **attrs):
    a = "".join(' %s="%s"' % (k.rstrip("_").replace("_", "-"), _esc(v)) for k, v in attrs.items())
    return "<%s%s/>" % (tag, a) if text is None else "<%s%s>%s</%s>" % (tag, a, _esc(text), tag)


def _num_list(text, what):
    try:
        return [float(v) for v in re.split(r"[,;\s]+", text.replace("−", "-").strip()) if v]
    except ValueError:
        raise ValueError("%s: expected numbers like 0.5,-1 but got %r" % (what, text))


def _bound(text):
    t = text.replace("−", "-").replace("∞", "inf").strip().lower()
    return float(t)


def _ticks(lo, hi, n=5):
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    k = math.ceil(lo / step - 1e-9)
    out = []
    while k * step <= hi + 1e-9 * step:
        out.append(k * step)
        k += 1
    return out


def _frame(box, g, pal, names, title, height):
    """SVG header, plot frame, ticks and axis names. box = [x0, x1, y0, y1]; g = plot rectangle."""
    sx = lambda v: g["L"] + (v - box[0]) / (box[1] - box[0]) * g["w"]
    sy = lambda v: g["T"] + (box[3] - v) / (box[3] - box[2]) * g["h"]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" id="fig" viewBox="0 0 480 %d" role="img" '
           'font-family="%s" font-size="12">' % (height, _esc(_FONT)), _el("title", title)]
    out.append('<defs><clipPath id="clip"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>'
               % (g["L"], g["T"], g["w"], g["h"]))
    for key in ("mute", "a", "b", "c"):
        out.append('<marker id="ah-%s" viewBox="0 0 6 6" refX="5" refY="3" markerWidth="6" markerHeight="6" '
                   'orient="auto"><path d="M0 0L6 3L0 6z" style="fill:%s"/></marker>' % (key, pal[key]))
    out.append("</defs>")
    if pal is _STATIC:
        out.append(_el("rect", width=480, height=height, rx=12, style="fill:%s" % pal["bg"]))
    out.append(_el("rect", x="%.1f" % g["L"], y="%.1f" % g["T"], width="%.1f" % g["w"], height="%.1f" % g["h"],
                   style="fill:none;stroke:%s" % pal["line"]))
    out.append('<g id="ax">')
    for v in _ticks(box[0], box[1]):
        out.append(_el("text", _fmt(v, 6), x="%.1f" % sx(v), y="%.1f" % (g["T"] + g["h"] + 16),
                       text_anchor="middle", style="fill:%s" % pal["mute"]))
    for v in _ticks(box[2], box[3]):
        out.append(_el("text", _fmt(v, 6), x="%.1f" % (g["L"] - 6), y="%.1f" % (sy(v) + 4),
                       text_anchor="end", style="fill:%s" % pal["mute"]))
    out.append("</g>")
    out.append(_el("text", names[0], x="%.1f" % (g["L"] + g["w"]), y="%.1f" % (g["T"] + g["h"] + 32),
                   text_anchor="end", style="fill:%s" % pal["fg"]))
    if names[1]:
        out.append(_el("text", names[1], x="%.1f" % (g["L"] + 4), y="%.1f" % (g["T"] + 14), style="fill:%s" % pal["fg"]))
    return out, sx, sy


def _page(lang, title, svg, controls, hint, params, js):
    blob = json.dumps(params, ensure_ascii=False, sort_keys=True, separators=(",", ":")).replace("</", "<\\/")
    page = _AID_PAGE
    for key, value in (("__LANG__", "zh-Hans" if lang == "zh" else "en"), ("__TITLE__", _esc(title)),
                       ("__FONT__", _FONT), ("__SVG__", svg), ("__CONTROLS__", controls),
                       ("__HINT__", _esc(hint)), ("__PARAMS__", blob), ("__JS__", js)):
        page = page.replace(key, value)
    return page


def _slider(sid, label, lo, hi, value):
    """step="any": the starting value stays exactly what the lesson says (no snapping to a grid)."""
    return ('<label>%s<input type="range" id="%s" min="%s" max="%s" step="any" value="%s"><span id="%s-v"></span></label>'
            % (_esc(label), sid, repr(float(lo)), repr(float(hi)), repr(float(value)), sid))


# --- phase: 2x2 linear system, difference (x_{t+1} = A x_t + b) or differential (x' = A x + b) ---

_PHASE_TEXT = {
    "zh": {
        "title": "相图", "hint": "点一下或拖动图上任意位置换初值。拖滑块改参数时，稳态和初值一起移动，初始偏差保持不变，只看长期结果怎样变。",
        "ss": "稳态 x* = {p}", "noss_d": "没有唯一稳态（I − A 不可逆）", "noss_o": "没有唯一稳态（A 不可逆）",
        "eig": "λ{i} = {l}，方向 v{i} = {v}：{verdict}", "scalar": "λ = {l}，每个方向都一样：{verdict}",
        "cx": "λ = {re} ± {im}i，|λ| = {r}：{verdict}",
        "d_shrink": "每期乘 {l}，偏差缩小（收敛）", "d_shrink_flip": "每期乘 {l}，偏差缩小，每期跳到稳态另一侧（收敛、振荡）",
        "d_grow": "每期乘 {l}，偏差放大（发散）", "d_grow_flip": "每期乘 {l}，偏差放大并来回跳（发散、振荡）",
        "d_keep": "每期乘 {l}，偏差大小不变", "o_shrink": "偏差按 e^({l}t) 缩小（收敛）",
        "o_grow": "偏差按 e^({l}t) 放大（发散）", "o_keep": "偏差不变",
        "d_spiral_in": "绕着稳态转并收敛，长期看离稳态的距离大约按 {r}^t 缩小，但单独一期可能变远", "d_spiral_out": "绕着稳态转并发散，长期看离稳态的距离大约按 {r}^t 放大，但单独一期可能变近",
        "o_spiral_in": "绕着稳态转并收敛，长期看离稳态的距离大约按 e^({re}t) 缩小，但中途可能暂时变远", "o_spiral_out": "绕着稳态转并发散，长期看离稳态的距离大约按 e^({re}t) 放大，但中途可能暂时变近",
        "d_center": "绕着稳态一直转（不收敛也不发散）", "o_center": "绕着稳态一直转（不收敛也不发散）",
        "all_in": "所有方向都收敛：从任何初值出发都回到稳态。",
        "saddle": "鞍点：只有正好落在 v{k} 方向上的初值回到稳态，其他初值最终沿 v{j} 方向离开。",
        "all_out": "所有方向都发散：除非正好从稳态出发，否则都会离开。",
        "split": "初始偏差 x₀ − x* = {d} = ({c1})·v₁ + ({c2})·v₂",
        "sol_d": "解：x_t = x* + ({c1})·({l1})^t·v₁ + ({c2})·({l2})^t·v₂",
        "sol_o": "解：x(t) = x* + ({c1})·e^({l1}t)·v₁ + ({c2})·e^({l2}t)·v₂",
        "path": "从 {p} 出发：{seq}", "mark": "把下面两行放进 TEACHER.md 主线里讲到这张图的那一步：",
        "all": "全部读数（代码算出，可以直接引用）：", "read": "读图：",
    },
    "en": {
        "title": "Phase diagram", "hint": "Tap or drag anywhere on the plot to pick a new starting point. When you move the slider, the steady state and the starting points move together, so the initial gap stays the same and only the long run changes.",
        "ss": "Steady state x* = {p}", "noss_d": "No unique steady state (I − A is singular)", "noss_o": "No unique steady state (A is singular)",
        "eig": "λ{i} = {l}, direction v{i} = {v}: {verdict}", "scalar": "λ = {l}, the same in every direction: {verdict}",
        "cx": "λ = {re} ± {im}i, |λ| = {r}: {verdict}",
        "d_shrink": "each period × {l}, the gap shrinks (converges)", "d_shrink_flip": "each period × {l}, the gap shrinks and jumps to the other side every period (converges, oscillating)",
        "d_grow": "each period × {l}, the gap grows (diverges)", "d_grow_flip": "each period × {l}, the gap grows and jumps from side to side (diverges, oscillating)",
        "d_keep": "each period × {l}, the gap keeps its size", "o_shrink": "the gap shrinks like e^({l}t) (converges)",
        "o_grow": "the gap grows like e^({l}t) (diverges)", "o_keep": "the gap stays the same",
        "d_spiral_in": "circles the steady state and converges; in the long run the distance shrinks roughly like {r}^t, though a single period can take it farther away", "d_spiral_out": "circles the steady state and diverges; in the long run the distance grows roughly like {r}^t, though a single period can bring it closer",
        "o_spiral_in": "circles the steady state and converges; in the long run the distance shrinks roughly like e^({re}t), though it can rise for a while", "o_spiral_out": "circles the steady state and diverges; in the long run the distance grows roughly like e^({re}t), though it can fall for a while",
        "d_center": "keeps circling the steady state (neither converges nor diverges)", "o_center": "keeps circling the steady state (neither converges nor diverges)",
        "all_in": "Every direction converges: from any starting point the system returns to the steady state.",
        "saddle": "Saddle: only starting points exactly on the v{k} line return; every other one eventually leaves along v{j}.",
        "all_out": "Every direction diverges: unless it starts exactly at the steady state, it moves away.",
        "split": "Initial gap x₀ − x* = {d} = ({c1})·v₁ + ({c2})·v₂",
        "sol_d": "Solution: x_t = x* + ({c1})·({l1})^t·v₁ + ({c2})·({l2})^t·v₂",
        "sol_o": "Solution: x(t) = x* + ({c1})·e^({l1}t)·v₁ + ({c2})·e^({l2}t)·v₂",
        "path": "From {p}: {seq}", "mark": "Put these two lines in TEACHER.md at the main-line step where this figure is used:",
        "all": "All readings (computed by the tool, safe to quote):", "read": "Reading: ",
    },
}


def _affine(A, b, x):
    return (A[0][0] * x[0] + A[0][1] * x[1] + b[0], A[1][0] * x[0] + A[1][1] * x[1] + b[1])


def _rk4(A, b, x, h, n):
    for _ in range(n):
        k1 = _affine(A, b, x)
        k2 = _affine(A, b, (x[0] + h / 2 * k1[0], x[1] + h / 2 * k1[1]))
        k3 = _affine(A, b, (x[0] + h / 2 * k2[0], x[1] + h / 2 * k2[1]))
        k4 = _affine(A, b, (x[0] + h * k3[0], x[1] + h * k3[1]))
        x = (x[0] + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]),
             x[1] + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]))
    return x


def _solve2(M, r):
    det = M[0][0] * M[1][1] - M[0][1] * M[1][0]
    if abs(det) < 1e-12:
        return None
    return ((r[0] * M[1][1] - M[0][1] * r[1]) / det, (M[0][0] * r[1] - r[0] * M[1][0]) / det)


def _evec(A, lam):
    (a, b), (c, d) = A
    if abs(b) > 1e-12:
        v = (b, lam - a)
    elif abs(c) > 1e-12:
        v = (lam - d, c)
    else:
        v = (1.0, 0.0) if abs(lam - a) < 1e-12 else (0.0, 1.0)
    k = v[0] if abs(v[0]) > 1e-12 else v[1]
    return (v[0] / k, v[1] / k)


def _eig2(A):
    (a, b), (c, d) = A
    tr, det = a + d, a * d - b * c
    disc = tr * tr - 4 * det
    tol = 1e-12 * max(1.0, tr * tr)
    if disc < -tol:
        return {"kind": "complex", "re": tr / 2, "im": math.sqrt(-disc) / 2}
    if disc <= tol:
        if abs(b) < 1e-12 and abs(c) < 1e-12:
            return {"kind": "scalar", "vals": [tr / 2], "vecs": []}
        return {"kind": "repeated", "vals": [tr / 2], "vecs": [_evec(A, tr / 2)]}
    r = math.sqrt(disc)
    vals = [(tr + r) / 2, (tr - r) / 2]
    return {"kind": "real", "vals": vals, "vecs": [_evec(A, v) for v in vals]}


def _verdict(T, mode, lam):
    if mode == "diff":
        key = "keep" if abs(abs(lam) - 1) < 1e-9 else ("shrink" if abs(lam) < 1 else "grow")
        if key != "keep" and lam < 0:
            key += "_flip"
        return T["d_" + key].format(l=_fmt(lam)), key.split("_")[0]
    key = "keep" if abs(lam) < 1e-9 else ("shrink" if lam < 0 else "grow")
    return T["o_" + key].format(l=_fmt(lam)), key


def _phase_lines(m, T, x0s):
    """Every reading, in the same order the HTML page shows them."""
    A, b, mode = m["A"], m["b"], m["mode"]
    e, ss = _eig2(A), _steady(A, b, mode)
    lines = [T["ss"].format(p=_pt(ss)) if ss else T["noss_d" if mode == "diff" else "noss_o"]]
    states = []
    if e["kind"] == "complex":
        r = math.hypot(e["re"], e["im"])
        size = r if mode == "diff" else e["re"] + 1
        key = "center" if abs(size - 1) < 1e-9 else ("spiral_in" if size < 1 else "spiral_out")
        verdict = T[("d_" if mode == "diff" else "o_") + key].format(r=_fmt(r), re=_fmt(e["re"]))
        lines.append(T["cx"].format(re=_fmt(e["re"]), im=_fmt(e["im"]), r=_fmt(r), verdict=verdict))
        states = ["keep" if key == "center" else ("shrink" if key == "spiral_in" else "grow")]
    elif e["kind"] == "scalar":
        verdict, state = _verdict(T, mode, e["vals"][0])
        lines.append(T["scalar"].format(l=_fmt(e["vals"][0]), verdict=verdict))
        states = [state]
    else:
        for k, (lam, v) in enumerate(zip(e["vals"], e["vecs"])):
            verdict, state = _verdict(T, mode, lam)
            lines.append(T["eig"].format(i=_SUB[k], l=_fmt(lam), v=_pt(v), verdict=verdict))
            states.append(state)
    if states and all(s == "shrink" for s in states):
        lines.append(T["all_in"])
    elif states and all(s == "grow" for s in states):
        lines.append(T["all_out"])
    elif sorted(states) == ["grow", "shrink"]:
        lines.append(T["saddle"].format(k=_SUB[states.index("shrink")], j=_SUB[states.index("grow")]))
    for n, x0 in enumerate(x0s):
        if n == 0 and ss and e["kind"] == "real":
            gap = (x0[0] - ss[0], x0[1] - ss[1])
            c = _solve2([[e["vecs"][0][0], e["vecs"][1][0]], [e["vecs"][0][1], e["vecs"][1][1]]], gap)
            if c:
                lines.append(T["split"].format(d=_pt(gap), c1=_fmt(c[0]), c2=_fmt(c[1])))
                lines.append(T["sol_d" if mode == "diff" else "sol_o"].format(
                    c1=_fmt(c[0]), c2=_fmt(c[1]), l1=_fmt(e["vals"][0]), l2=_fmt(e["vals"][1])))
        seq = ["t=%d %s" % (t, _pt(x)) for t, x in enumerate(_phase_seq(m, x0))]
        lines.append(T["path"].format(p=_pt(x0), seq=" → ".join(seq)))
    return lines


def _phase_seq(m, x0):
    """x at t = 0, 1, ..., steps (periods, or time units solved with RK4)."""
    x, out = tuple(x0), []
    for _ in range(m["steps"] + 1):
        out.append(x)
        x = _affine(m["A"], m["b"], x) if m["mode"] == "diff" else _rk4(m["A"], m["b"], x, 0.01, 100)
    return out


def _steady(A, b, mode):
    if mode == "diff":
        return _solve2([[1 - A[0][0], -A[0][1]], [-A[1][0], 1 - A[1][1]]], b)
    return _solve2(A, (-b[0], -b[1]))


def _phase_box(m):
    ss = _steady(m["A"], m["b"], m["mode"])
    pts = m["x0"]
    c = ss or (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
    hx = max(abs(p[0] - c[0]) for p in pts)
    hy = max(abs(p[1] - c[1]) for p in pts)
    h = max(hx, hy) or max(abs(c[0]), abs(c[1]), 1.0) * 0.5
    if min(hx, hy) == 0 or h / min(hx, hy) <= 4:
        hx = hy = h
    return [c[0] - 1.3 * hx, c[0] + 1.3 * hx, c[1] - 1.3 * hy, c[1] + 1.3 * hy]


def _phase_paths(m, box):
    A, b, mode = m["A"], m["b"], m["mode"]
    span = max(box[1] - box[0], box[3] - box[2])
    out = []
    for x0 in m["x0"]:
        x, pts = tuple(x0), [tuple(x0)]
        if mode == "diff":
            for _ in range(30):
                x = _affine(A, b, x)
                pts.append(x)
                if abs(x[0] - pts[-2][0]) + abs(x[1] - pts[-2][1]) < 1e-4 * span or \
                        not (box[0] - span < x[0] < box[1] + span and box[2] - span < x[1] < box[3] + span):
                    break
        else:
            e = _eig2(A)
            rates = [abs(e["re"])] if e["kind"] == "complex" else [abs(v) for v in e["vals"]]
            slow = min([r for r in rates if r > 1e-9] or [1.0])
            steps = int(min(20.0, 4.0 / slow) / 0.01)
            every = max(1, steps // 150)
            for _ in range(0, steps, every):
                x = _rk4(A, b, x, 0.01, every)
                pts.append(x)
                if not (box[0] - span < x[0] < box[1] + span and box[2] - span < x[1] < box[3] + span):
                    break
        out.append(pts)
    return out


def _phase_svg(m, pal, T, live):
    g = {"L": 50, "T": 14, "w": 416, "h": 284}
    box = m["box"]
    out, sx, sy = _frame(box, g, pal, m["names"], T["title"], 340)
    if live:
        out.append('<g id="dyn" clip-path="url(#clip)"></g><g id="lab"></g></svg>')
        return "".join(out)
    A, b, mode = m["A"], m["b"], m["mode"]
    out.append('<g clip-path="url(#clip)">')
    for i in range(9):
        for j in range(7):
            x = (box[0] + (i + 0.5) / 9 * (box[1] - box[0]), box[2] + (j + 0.5) / 7 * (box[3] - box[2]))
            f = _affine(A, b, x)
            d = (f[0] - x[0], f[1] - x[1]) if mode == "diff" else f
            px, py = d[0] / (box[1] - box[0]) * g["w"], -d[1] / (box[3] - box[2]) * g["h"]
            n = math.hypot(px, py)
            if n < 1e-9:
                continue
            x0, y0 = sx(x[0]), sy(x[1])
            out.append(_el("line", x1="%.1f" % (x0 - 7 * px / n), y1="%.1f" % (y0 - 7 * py / n),
                           x2="%.1f" % (x0 + 7 * px / n), y2="%.1f" % (y0 + 7 * py / n),
                           style="stroke:%s;stroke-width:1" % pal["line"], marker_end="url(#ah-mute)"))
    ss, e = _steady(A, b, mode), _eig2(A)
    labels = []
    if ss and e["kind"] in ("real", "repeated"):
        for k, (lam, v) in enumerate(zip(e["vals"], e["vecs"])):
            dx, dy = v[0] / (box[1] - box[0]) * g["w"], -v[1] / (box[3] - box[2]) * g["h"]
            n = math.hypot(dx, dy)
            dx, dy = dx / n, dy / n
            cx, cy = sx(ss[0]), sy(ss[1])
            color = pal["a" if k == 0 else "c"]
            out.append(_el("line", x1="%.1f" % (cx - 900 * dx), y1="%.1f" % (cy - 900 * dy), x2="%.1f" % (cx + 900 * dx),
                           y2="%.1f" % (cy + 900 * dy), style="stroke:%s;stroke-width:1.5;stroke-dasharray:5 4" % color))
            ts = [t for t in ((g["L"] - cx) / dx if dx < 0 else (g["L"] + g["w"] - cx) / dx if dx > 0 else None,
                              (g["T"] - cy) / dy if dy < 0 else (g["T"] + g["h"] - cy) / dy if dy > 0 else None) if t is not None]
            t = min(ts) - 22
            text = "v%s  %s" % (_SUB[k], ("×" + _fmt(lam)) if mode == "diff" else ("λ=" + _fmt(lam)))
            labels.append(_el("text", text, x="%.1f" % (cx + t * dx), y="%.1f" % (cy + t * dy + 4),
                              text_anchor="middle", style="fill:%s;font-weight:600" % color))
    colors = ("b", "c", "a")
    for k, pts in enumerate(_phase_paths(m, box)):
        color = pal[colors[k % 3]]
        d = "M" + "L".join("%.1f %.1f" % (sx(p[0]), sy(p[1])) for p in pts)
        out.append(_el("path", d=d, style="fill:none;stroke:%s;stroke-width:2" % color,
                       marker_end="url(#ah-%s)" % colors[k % 3]))
        if mode == "diff":
            for p in pts[1:]:
                out.append(_el("circle", cx="%.1f" % sx(p[0]), cy="%.1f" % sy(p[1]), r="2.5", style="fill:%s" % color))
        out.append(_el("circle", cx="%.1f" % sx(pts[0][0]), cy="%.1f" % sy(pts[0][1]), r="4.5",
                       style="fill:%s;stroke:%s;stroke-width:2" % (pal["bg"], color)))
    out.append("</g>")
    if ss:
        out.append(_el("circle", cx="%.1f" % sx(ss[0]), cy="%.1f" % sy(ss[1]), r="4", style="fill:%s" % pal["fg"]))
        out.append(_el("text", "x*", x="%.1f" % (sx(ss[0]) + 7), y="%.1f" % (sy(ss[1]) - 7), style="fill:%s" % pal["fg"]))
    out.extend(labels)
    out.append("</svg>")
    return "".join(out)


_PHASE_JS = r"""
const G={L:50,T:14,w:416,h:284},B=P.box,T=P.T;let A=P.A.map(r=>r.slice()),b=P.b.slice(),X0=P.x0.map(p=>p.slice());
const sx=v=>G.L+(v-B[0])/(B[1]-B[0])*G.w,sy=v=>G.T+(B[3]-v)/(B[3]-B[2])*G.h;
const aff=(x)=>[A[0][0]*x[0]+A[0][1]*x[1]+b[0],A[1][0]*x[0]+A[1][1]*x[1]+b[1]];
function rk(x,h,n){for(let i=0;i<n;i++){const k1=aff(x),k2=aff([x[0]+h/2*k1[0],x[1]+h/2*k1[1]]),k3=aff([x[0]+h/2*k2[0],x[1]+h/2*k2[1]]),k4=aff([x[0]+h*k3[0],x[1]+h*k3[1]]);x=[x[0]+h/6*(k1[0]+2*k2[0]+2*k3[0]+k4[0]),x[1]+h/6*(k1[1]+2*k2[1]+2*k3[1]+k4[1])]}return x}
function sol(M,r){const d=M[0][0]*M[1][1]-M[0][1]*M[1][0];return Math.abs(d)<1e-12?null:[(r[0]*M[1][1]-M[0][1]*r[1])/d,(M[0][0]*r[1]-r[0]*M[1][0])/d]}
function ev(l){const[[a,p],[c,d]]=A;let v=Math.abs(p)>1e-12?[p,l-a]:Math.abs(c)>1e-12?[l-d,c]:(Math.abs(l-a)<1e-12?[1,0]:[0,1]);const k=Math.abs(v[0])>1e-12?v[0]:v[1];return[v[0]/k,v[1]/k]}
function eig(){const[[a,p],[c,d]]=A,tr=a+d,de=a*d-p*c,ds=tr*tr-4*de,tol=1e-12*Math.max(1,tr*tr);if(ds<-tol)return{kind:'complex',re:tr/2,im:Math.sqrt(-ds)/2};if(ds<=tol)return Math.abs(p)<1e-12&&Math.abs(c)<1e-12?{kind:'scalar',vals:[tr/2],vecs:[]}:{kind:'repeated',vals:[tr/2],vecs:[ev(tr/2)]};const r=Math.sqrt(ds),vs=[(tr+r)/2,(tr-r)/2];return{kind:'real',vals:vs,vecs:vs.map(ev)}}
const steady=()=>P.mode==='diff'?sol([[1-A[0][0],-A[0][1]],[-A[1][0],1-A[1][1]]],b):sol(A,[-b[0],-b[1]]);
function verdict(l){if(P.mode==='diff'){let k=Math.abs(Math.abs(l)-1)<1e-9?'keep':Math.abs(l)<1?'shrink':'grow';if(k!=='keep'&&l<0)k+='_flip';return[tp(T['d_'+k],{l:fm(l)}),k.split('_')[0]]}const k=Math.abs(l)<1e-9?'keep':l<0?'shrink':'grow';return[tp(T['o_'+k],{l:fm(l)}),k]}
const S='₁₂';
function lines(){const e=eig(),ss=steady(),L=[ss?tp(T.ss,{p:pt(ss)}):T[P.mode==='diff'?'noss_d':'noss_o']];let st=[];
if(e.kind==='complex'){const r=Math.hypot(e.re,e.im),z=P.mode==='diff'?r:e.re+1,k=Math.abs(z-1)<1e-9?'center':z<1?'spiral_in':'spiral_out';L.push(tp(T.cx,{re:fm(e.re),im:fm(e.im),r:fm(r),verdict:tp(T[(P.mode==='diff'?'d_':'o_')+k],{r:fm(r),re:fm(e.re)})}));st=[k==='center'?'keep':k==='spiral_in'?'shrink':'grow']}
else if(e.kind==='scalar'){const[v,s]=verdict(e.vals[0]);L.push(tp(T.scalar,{l:fm(e.vals[0]),verdict:v}));st=[s]}
else e.vals.forEach((l,k)=>{const[v,s]=verdict(l);L.push(tp(T.eig,{i:S[k],l:fm(l),v:pt(e.vecs[k]),verdict:v}));st.push(s)});
if(st.length&&st.every(s=>s==='shrink'))L.push(T.all_in);else if(st.length&&st.every(s=>s==='grow'))L.push(T.all_out);else if(st.slice().sort().join()==='grow,shrink')L.push(tp(T.saddle,{k:S[st.indexOf('shrink')],j:S[st.indexOf('grow')]}));
X0.forEach((x0,n)=>{if(n===0&&ss&&e.kind==='real'){const g=[x0[0]-ss[0],x0[1]-ss[1]],c=sol([[e.vecs[0][0],e.vecs[1][0]],[e.vecs[0][1],e.vecs[1][1]]],g);if(c){L.push(tp(T.split,{d:pt(g),c1:fm(c[0]),c2:fm(c[1])}));L.push(tp(T[P.mode==='diff'?'sol_d':'sol_o'],{c1:fm(c[0]),c2:fm(c[1]),l1:fm(e.vals[0]),l2:fm(e.vals[1])}))}}
let x=x0,q=[];for(let t=0;t<=P.steps;t++){q.push('t='+t+' '+pt(x));x=P.mode==='diff'?aff(x):rk(x,0.01,100)}L.push(tp(T.path,{p:pt(x0),seq:q.join(' → ')}))});return L}
function paths(){const sp=Math.max(B[1]-B[0],B[3]-B[2]),inb=x=>B[0]-sp<x[0]&&x[0]<B[1]+sp&&B[2]-sp<x[1]&&x[1]<B[3]+sp;return X0.map(x0=>{let x=x0.slice(),p=[x];if(P.mode==='diff'){for(let i=0;i<30;i++){x=aff(x);p.push(x);const q=p[p.length-2];if(Math.abs(x[0]-q[0])+Math.abs(x[1]-q[1])<1e-4*sp||!inb(x))break}}else{const e=eig(),rs=e.kind==='complex'?[Math.abs(e.re)]:e.vals.map(Math.abs),nz=rs.filter(r=>r>1e-9),sl=nz.length?Math.min(...nz):1,n=Math.floor(Math.min(20,4/sl)/0.01),ev=Math.max(1,Math.floor(n/150));for(let i=0;i<n;i+=ev){x=rk(x,0.01,ev);p.push(x);if(!inb(x))break}}return p})}
function draw(){const D=$('dyn'),Lb=$('lab');D.textContent='';Lb.textContent='';
for(let i=0;i<9;i++)for(let j=0;j<7;j++){const x=[B[0]+(i+.5)/9*(B[1]-B[0]),B[2]+(j+.5)/7*(B[3]-B[2])],f=aff(x),d=P.mode==='diff'?[f[0]-x[0],f[1]-x[1]]:f,px=d[0]/(B[1]-B[0])*G.w,py=-d[1]/(B[3]-B[2])*G.h,n=Math.hypot(px,py);if(n<1e-9)continue;const X=sx(x[0]),Y=sy(x[1]);add(D,'line',{x1:X-7*px/n,y1:Y-7*py/n,x2:X+7*px/n,y2:Y+7*py/n,style:'stroke:var(--line);stroke-width:1','marker-end':'url(#ah-mute)'})}
const ss=steady(),e=eig();if(ss&&(e.kind==='real'||e.kind==='repeated'))e.vals.forEach((l,k)=>{const v=e.vecs[k];let dx=v[0]/(B[1]-B[0])*G.w,dy=-v[1]/(B[3]-B[2])*G.h;const n=Math.hypot(dx,dy);dx/=n;dy/=n;const cx=sx(ss[0]),cy=sy(ss[1]),col=k?'var(--c)':'var(--a)';add(D,'line',{x1:cx-900*dx,y1:cy-900*dy,x2:cx+900*dx,y2:cy+900*dy,style:'stroke:'+col+';stroke-width:1.5;stroke-dasharray:5 4'});const ts=[dx<0?(G.L-cx)/dx:dx>0?(G.L+G.w-cx)/dx:null,dy<0?(G.T-cy)/dy:dy>0?(G.T+G.h-cy)/dy:null].filter(t=>t!==null),t=Math.min(...ts)-22;add(Lb,'text',{x:cx+t*dx,y:cy+t*dy+4,'text-anchor':'middle',style:'fill:'+col+';font-weight:600'},'v'+S[k]+'  '+(P.mode==='diff'?'×'+fm(l):'λ='+fm(l)))});
const cs=['b','c','a'];paths().forEach((p,k)=>{const c=cs[k%3];add(D,'path',{d:'M'+p.map(q=>sx(q[0]).toFixed(1)+' '+sy(q[1]).toFixed(1)).join('L'),style:'fill:none;stroke:var(--'+c+');stroke-width:2','marker-end':'url(#ah-'+c+')'});if(P.mode==='diff')p.slice(1).forEach(q=>add(D,'circle',{cx:sx(q[0]),cy:sy(q[1]),r:2.5,style:'fill:var(--'+c+')'}));add(D,'circle',{cx:sx(p[0][0]),cy:sy(p[0][1]),r:k?4.5:7,style:'fill:var(--bg);stroke:var(--'+c+');stroke-width:2'})});
if(ss){add(Lb,'circle',{cx:sx(ss[0]),cy:sy(ss[1]),r:4,style:'fill:var(--fg)'});add(Lb,'text',{x:sx(ss[0])+7,y:sy(ss[1])-7,style:'fill:var(--fg)'},'x*')}say(lines())}
function axes(){const g=$('ax');g.textContent='';const tk=(lo,hi)=>{const raw=(hi-lo)/5,mg=10**Math.floor(Math.log10(raw)),st=[1,2,2.5,5,10].map(m=>m*mg).find(s=>s>=raw),o=[];for(let k=Math.ceil(lo/st-1e-9);k*st<=hi+1e-9*st;k++)o.push(k*st);return o};
for(const v of tk(B[0],B[1]))add(g,'text',{x:sx(v).toFixed(1),y:(G.T+G.h+16).toFixed(1),'text-anchor':'middle',style:'fill:var(--mute)'},fm(v,6));
for(const v of tk(B[2],B[3]))add(g,'text',{x:(G.L-6).toFixed(1),y:(sy(v)+4).toFixed(1),'text-anchor':'end',style:'fill:var(--mute)'},fm(v,6))}
const svg=$('fig');let down=false;function pick(ev){const r=svg.getBoundingClientRect(),X=(ev.clientX-r.left)/r.width*480,Y=(ev.clientY-r.top)/r.height*340;X0[0]=[B[0]+(X-G.L)/G.w*(B[1]-B[0]),B[3]-(Y-G.T)/G.h*(B[3]-B[2])];draw()}
svg.addEventListener('pointerdown',e=>{down=true;svg.setPointerCapture(e.pointerId);pick(e)});svg.addEventListener('pointermove',e=>{if(down)pick(e)});svg.addEventListener('pointerup',()=>down=false);
if(P.slider){const s=$('s'),k=P.slider.key,set=v=>{if(k[0]==='a')A[+k[1]-1][+k[2]-1]=v;else b[+k[1]-1]=v;$('s-v').textContent=k+' = '+fm(v)};s.addEventListener('input',()=>{const o=steady();set(+s.value);const n=steady();if(o&&n){const d=[n[0]-o[0],n[1]-o[1]];B[0]+=d[0];B[1]+=d[0];B[2]+=d[1];B[3]+=d[1];X0.forEach(p=>{p[0]+=d[0];p[1]+=d[1]});axes()}draw()});set(+s.value)}
draw();
"""


def _aid_phase(args, T):
    if not (args.A and args.x0):
        raise ValueError("phase needs --A and --x0")
    A = _num_list(args.A, "--A")
    if len(A) != 4:
        raise ValueError("--A needs four numbers a11,a12;a21,a22 (got %d)" % len(A))
    b = _num_list(args.b, "--b") if args.b else [0.0, 0.0]
    x0 = _num_list(args.x0, "--x0")
    if len(b) != 2 or not x0 or len(x0) % 2:
        raise ValueError("--b needs two numbers; --x0 needs pairs x1,x2;x1,x2")
    names = [s.strip() for s in (args.names or "x1,x2").split(",")][:2] + [""]
    m = {"A": [A[:2], A[2:]], "b": b, "mode": args.mode, "x0": [x0[k:k + 2] for k in range(0, len(x0), 2)],
         "names": names[:2], "steps": args.steps}
    m["box"] = _phase_box(m)
    lines = _phase_lines(m, T, m["x0"])
    controls, slider = "", None
    if args.slider:
        sm = re.fullmatch(r"\s*(a[12][12]|b[12])\s*=\s*([-−\d.eE+]+)\s*:\s*([-−\d.eE+]+)\s*", args.slider)
        if not sm:
            raise ValueError("--slider looks like a12=0:1 (any of a11 a12 a21 a22 b1 b2)")
        key, lo, hi = sm.group(1), _bound(sm.group(2)), _bound(sm.group(3))
        value = m["A"][int(key[1]) - 1][int(key[2]) - 1] if key[0] == "a" else b[int(key[1]) - 1]
        slider = {"key": key}
        controls = _slider("s", key, lo, hi, value)
    params = {"A": m["A"], "b": b, "mode": args.mode, "x0": m["x0"], "box": m["box"], "steps": args.steps,
              "slider": slider, "T": {k: v for k, v in T.items() if k not in ("mark", "all", "read", "title", "hint")}}
    static = _phase_svg(m, _STATIC, T, live=False)
    page = _page(args.lang, args.title or T["title"], _phase_svg(m, _LIVE, T, live=True), controls, T["hint"], params, _PHASE_JS)
    e, ss = _eig2(m["A"]), _steady(m["A"], b, args.mode)
    parts = [T["ss"].format(p=_pt(ss))] if ss else []
    if e["kind"] in ("real", "repeated", "scalar"):
        parts.append("，".join("λ%s = %s" % (_SUB[k], _fmt(v)) for k, v in enumerate(e["vals"])) if args.lang == "zh"
                     else ", ".join("λ%s = %s" % (_SUB[k], _fmt(v)) for k, v in enumerate(e["vals"])))
    else:
        parts.append("λ = %s ± %si" % (_fmt(e["re"]), _fmt(e["im"])))
    seq = ["t=%d %s" % (k, _pt(x)) for k, x in enumerate(_phase_seq(m, m["x0"][0]))]
    parts.append(T["path"].format(p=_pt(m["x0"][0]), seq=" → ".join(seq[1:])))
    reading = ("；" if args.lang == "zh" else "; ").join(parts)
    return static, page, reading, lines


# --- grid: base rate with whole people (natural frequencies) ---

_GRID_TEXT = {
    "zh": {"title": "人数方格", "hint": "拖滑块：基准率、命中率、误报率一变，方格和条件概率跟着变。",
           "labels": "有病,没病,阳性,阴性", "prior": "基准率 P({c})", "sens": "P({e} | {c})", "spec": "P({ne} | {nc})",
           "l1": "{n} 人里 {d} 人{c}（基准率 {pr}）。",
           "l2": "{c}的 {d} 人里 {tp} 人{e}；{nc}的 {h} 人里 {fp} 人也{e}。",
           "l3": "{e}的一共 {pos} 人，其中{c}的 {tp} 人：P({c} | {e}) = {tp}/{pos} ≈ {post}。",
           "exact": "按概率精确算：P({c} | {e}) = {p}（方格人数取了整）。",
           "read": "{e}的 {pos} 人里只有 {tp} 人{c}，P({c} | {e}) = {tp}/{pos} ≈ {post}；基准率只有 {pr}",
           "leg": ("{c}、{e}", "{c}、{ne}", "{nc}、{e}", "{nc}、{ne}")},
    "en": {"title": "Population grid", "hint": "Move the sliders: change the base rate, hit rate or false-alarm rate and watch the grid and the conditional probability.",
           "labels": "condition,no condition,positive,negative", "prior": "base rate P({c})", "sens": "P({e} | {c})", "spec": "P({ne} | {nc})",
           "l1": "Of {n} people, {d} have {c} (base rate {pr}).",
           "l2": "Of the {d} with {c}, {tp} are {e}; of the {h} with {nc}, {fp} are also {e}.",
           "l3": "{pos} are {e} in total, {tp} of them with {c}: P({c} | {e}) = {tp}/{pos} ≈ {post}.",
           "exact": "Exactly, from the probabilities: P({c} | {e}) = {p} (the grid rounds to whole people).",
           "read": "Of the {pos} {e}, only {tp} have {c}: P({c} | {e}) = {tp}/{pos} ≈ {post}; the base rate is only {pr}",
           "leg": ("{c}, {e}", "{c}, {ne}", "{nc}, {e}", "{nc}, {ne}")},
}


def _grid_counts(n, prior, sens, spec):
    d = int(math.floor(n * prior + 0.5))
    tp = int(math.floor(d * sens + 0.5))
    fp = int(math.floor((n - d) * (1 - spec) + 0.5))
    return {"n": n, "d": d, "tp": tp, "fn": d - tp, "h": n - d, "fp": fp, "tn": n - d - fp}


def _grid_words(T, labels, n, prior, sens, spec):
    c, nc, e, ne = labels
    k = _grid_counts(n, prior, sens, spec)
    pos = k["tp"] + k["fp"]
    post = k["tp"] / pos if pos else float("nan")
    exact = prior * sens / (prior * sens + (1 - prior) * (1 - spec)) if prior * sens + (1 - prior) * (1 - spec) else float("nan")
    w = dict(k, c=c, nc=nc, e=e, ne=ne, pos=pos, post=_fmt(post), pr=_fmt(prior * 100) + "%", p=_fmt(exact))
    lines = [T["l1"].format(**w), T["l2"].format(**w), T["l3"].format(**w)]
    if math.isfinite(exact) and abs(exact - post) > 5e-5:
        lines.append(T["exact"].format(**w))
    return k, lines, T["read"].format(**w)


def _grid_runs(start, count, cols):
    out = []
    while count > 0:
        r, c = divmod(start, cols)
        if c == 0 and count >= cols:
            full = count // cols
            out.append((0, r, cols, full))
            start, count = start + full * cols, count - full * cols
        else:
            w = min(count, cols - c)
            out.append((c, r, w, 1))
            start, count = start + w, count - w
    return out


def _grid_svg(n, k, pal, T, labels, live):
    cols = 10 if n <= 100 else 20 if n <= 400 else 40 if n <= 1600 else 50
    rows = -(-n // cols)
    cell = 452.0 / cols
    height = int(14 + rows * cell + (16 if live else 70))
    out = ['<svg xmlns="http://www.w3.org/2000/svg" id="fig" viewBox="0 0 480 %d" role="img" font-family="%s" font-size="12">'
           % (height, _esc(_FONT)), _el("title", T["title"]), "<defs>"]
    fills = (("tp", pal["a"], 1), ("fn", pal["a"], 0.35), ("fp", pal["b"], 1), ("tn", pal["soft"], 1))
    for key, color, op in fills:
        out.append('<pattern id="p-%s" x="14" y="14" width="%.3f" height="%.3f" patternUnits="userSpaceOnUse">'
                   '<rect x="1" y="1" width="%.3f" height="%.3f" rx="%.1f" style="fill:%s;fill-opacity:%s"/></pattern>'
                   % (key, cell, cell, cell - 2, cell - 2, min(3, cell / 4), color, op))
    out.append("</defs>")
    if not live:
        out.append(_el("rect", width=480, height=height, rx=12, style="fill:%s" % pal["bg"]))
    out.append('<g id="dyn">')
    start = 0
    for key, _color, _op in fills:
        for c, r, w, h in _grid_runs(start, k[key], cols):
            out.append(_el("rect", x="%.2f" % (14 + c * cell), y="%.2f" % (14 + r * cell), width="%.2f" % (w * cell),
                           height="%.2f" % (h * cell), fill="url(#p-%s)" % key))
        start += k[key]
    out.append("</g>")
    if not live:
        c, nc, e, ne = labels
        y = 14 + rows * cell + 22
        for i, (key, color, op) in enumerate(fills):
            x = 14 + (i % 2) * 230
            yy = y + (i // 2) * 22
            out.append(_el("rect", x=x, y="%.1f" % (yy - 11), width=14, height=14, rx=3,
                           style="fill:%s;fill-opacity:%s" % (color, op)))
            text = T["leg"][i].format(c=c, nc=nc, e=e, ne=ne) + "  " + str(k[key])
            out.append(_el("text", text, x=x + 20, y="%.1f" % yy, style="fill:%s" % pal["fg"]))
    out.append("</svg>")
    return "".join(out), cols, cell


_GRID_JS = r"""
const T=P.T,[c,nc,e,ne]=P.labels;const cnt=(n,pr,se,sp)=>{const d=Math.floor(n*pr+.5),tp=Math.floor(d*se+.5),fp=Math.floor((n-d)*(1-sp)+.5);return{n,d,tp,fn:d-tp,h:n-d,fp,tn:n-d-fp}};
function runs(s,k,cols){const o=[];while(k>0){const r=Math.floor(s/cols),q=s%cols;if(q===0&&k>=cols){const f=Math.floor(k/cols);o.push([0,r,cols,f]);s+=f*cols;k-=f*cols}else{const w=Math.min(k,cols-q);o.push([q,r,w,1]);s+=w;k-=w}}return o}
function draw(){const v={pr:+$('pr').value,se:+$('se').value,sp:+$('sp').value};$('pr-v').textContent=fm(v.pr*100)+'%';$('se-v').textContent=fm(v.se);$('sp-v').textContent=fm(v.sp);
const k=cnt(P.n,v.pr,v.se,v.sp),D=$('dyn');D.textContent='';let s=0;for(const key of['tp','fn','fp','tn']){for(const[q,r,w,h]of runs(s,k[key],P.cols))add(D,'rect',{x:(14+q*P.cell).toFixed(2),y:(14+r*P.cell).toFixed(2),width:(w*P.cell).toFixed(2),height:(h*P.cell).toFixed(2),fill:'url(#p-'+key+')'});s+=k[key]}
const pos=k.tp+k.fp,post=pos?k.tp/pos:NaN,den=v.pr*v.se+(1-v.pr)*(1-v.sp),ex=den?v.pr*v.se/den:NaN,w=Object.assign({},k,{c,nc,e,ne,pos,post:fm(post),pr:fm(v.pr*100)+'%',p:fm(ex)});
const L=[tp(T.l1,w),tp(T.l2,w),tp(T.l3,w)];if(isFinite(ex)&&Math.abs(ex-post)>5e-5)L.push(tp(T.exact,w));L.push(T.leg.map((t,i)=>tp(t,w)+' '+k[['tp','fn','fp','tn'][i]]).join(' · '));say(L)}
for(const id of['pr','se','sp'])$(id).addEventListener('input',draw);draw();
"""


def _aid_grid(args, T):
    labels = [s.strip() for s in (args.labels or T["labels"]).split(",")]
    if len(labels) != 4:
        raise ValueError("--labels needs four words: condition,no condition,evidence,no evidence")
    if None in (args.prior, args.sens, args.spec):
        raise ValueError("grid needs --prior, --sens and --spec")
    n = int(args.n)
    if not 10 <= n <= 2500:
        raise ValueError("--n must be between 10 and 2500")
    for name in ("prior", "sens", "spec"):
        if not 0 <= getattr(args, name) <= 1:
            raise ValueError("--%s is a probability between 0 and 1" % name)
    k, lines, reading = _grid_words(T, labels, n, args.prior, args.sens, args.spec)
    static, cols, cell = _grid_svg(n, k, _STATIC, T, labels, live=False)
    live, _cols, _cell = _grid_svg(n, k, _LIVE, T, labels, live=True)
    c, nc, e, ne = labels
    controls = "".join((
        _slider("pr", T["prior"].format(c=c), 0, round(min(1.0, max(0.2, args.prior * 3)), 3), args.prior),
        _slider("se", T["sens"].format(c=c, e=e), 0, 1, args.sens),
        _slider("sp", T["spec"].format(nc=nc, ne=ne), 0, 1, args.spec)))
    params = {"n": n, "cols": cols, "cell": cell, "labels": labels,
              "T": {key: T[key] for key in ("l1", "l2", "l3", "exact", "leg")}}
    page = _page(args.lang, args.title or T["title"], live, controls, T["hint"], params, _GRID_JS)
    return static, page, reading, lines


# --- density: probability as area under a density ---

_DENSITY_TEXT = {
    "zh": {"title": "密度下的面积", "hint": "拖两个滑块移动区间端点；拖到最左或最右代表 −∞ 或 ∞。",
           "from": "左端 a", "to": "右端 b",
           "normal": "P({a} < {x} < {b}) = Φ({zb}) − Φ({za}) = {pb} − {pa} = {area}，z = (值 − μ)/σ，μ = {mu}，σ = {sd}",
           "uniform": "密度高度 = 1/({hi} − {lo}) = {h}；区间宽 {w}；面积 = {h} × {w} = {area}",
           "exp": "P({a} < {x} < {b}) = e^(−{r}·{a}) − e^(−{r}·{b}) = {area}",
           "read": "阴影面积 P({a} < {x} < {b}) = {area}"},
    "en": {"title": "Area under a density", "hint": "Move the two sliders to set the interval; the far left and far right mean −∞ and ∞.",
           "from": "left end a", "to": "right end b",
           "normal": "P({a} < {x} < {b}) = Φ({zb}) − Φ({za}) = {pb} − {pa} = {area}, z = (value − μ)/σ, μ = {mu}, σ = {sd}",
           "uniform": "Density height = 1/({hi} − {lo}) = {h}; interval width {w}; area = {h} × {w} = {area}",
           "exp": "P({a} < {x} < {b}) = e^(−{r}·{a}) − e^(−{r}·{b}) = {area}",
           "read": "Shaded area P({a} < {x} < {b}) = {area}"},
}


def _phi(z):
    return 0.5 * math.erfc(-z / math.sqrt(2))


def _density_model(args):
    if args.dist == "normal":
        mu, sd = args.mu, args.sigma
        if sd <= 0:
            raise ValueError("--sigma must be positive")
        return {"dist": "normal", "mu": mu, "sd": sd, "range": [mu - 4 * sd, mu + 4 * sd]}
    if args.dist == "uniform":
        if not args.hi > args.lo:
            raise ValueError("--hi must be larger than --lo")
        w = args.hi - args.lo
        return {"dist": "uniform", "lo": args.lo, "hi": args.hi, "range": [args.lo - 0.25 * w, args.hi + 0.25 * w]}
    if args.rate <= 0:
        raise ValueError("--rate must be positive")
    return {"dist": "exp", "rate": args.rate, "range": [-0.25 / args.rate, 5 / args.rate]}


def _pdf(m, x):
    if m["dist"] == "normal":
        return math.exp(-((x - m["mu"]) / m["sd"]) ** 2 / 2) / (m["sd"] * math.sqrt(2 * math.pi))
    if m["dist"] == "uniform":
        return 1 / (m["hi"] - m["lo"]) if m["lo"] <= x <= m["hi"] else 0.0
    return m["rate"] * math.exp(-m["rate"] * x) if x >= 0 else 0.0


def _density_words(m, T, a, b, name):
    w = {"a": _fmt(a), "b": _fmt(b), "x": name}
    if m["dist"] == "normal":
        za, zb = (a - m["mu"]) / m["sd"], (b - m["mu"]) / m["sd"]
        pa, pb = _phi(za), _phi(zb)
        area = (0.5 * math.erfc(za / math.sqrt(2)) - 0.5 * math.erfc(zb / math.sqrt(2))) if za > 0 else pb - pa
        w.update(za=_fmt(za), zb=_fmt(zb), pa=_fmt(pa), pb=_fmt(pb), mu=_fmt(m["mu"]), sd=_fmt(m["sd"]))
    elif m["dist"] == "uniform":
        lo, hi = max(a, m["lo"]), min(b, m["hi"])
        h = 1 / (m["hi"] - m["lo"])
        width = max(0.0, hi - lo)
        area = h * width
        w.update(h=_fmt(h), w=_fmt(width), lo=_fmt(m["lo"]), hi=_fmt(m["hi"]))
    else:
        cdf = lambda v: 0.0 if v <= 0 else (1.0 if v == float("inf") else 1 - math.exp(-m["rate"] * v))
        area = cdf(b) - cdf(a)
        w.update(r=_fmt(m["rate"]), a=_fmt(max(a, 0.0)))
    w["area"] = _fmt(area)
    return T[m["dist"]].format(**w), T["read"].format(**w)


def _density_svg(m, pal, T, a, b, name, live):
    lo, hi = m["range"]
    top = max(_pdf(m, lo + (hi - lo) * i / 400) for i in range(401)) * 1.15
    g = {"L": 50, "T": 14, "w": 416, "h": 250}
    out, sx, sy = _frame([lo, hi, 0.0, top], g, pal, [name, ""], T["title"], 300)
    curve = [(lo + (hi - lo) * i / 160, _pdf(m, lo + (hi - lo) * i / 160)) for i in range(161)]
    if m["dist"] == "exp":
        curve = [(lo, 0.0), (0.0, 0.0)] + [(hi * i / 160, _pdf(m, hi * i / 160)) for i in range(161)]
    elif m["dist"] == "uniform":
        curve = [(lo, 0.0), (m["lo"], 0.0), (m["lo"], _pdf(m, m["lo"])), (m["hi"], _pdf(m, m["hi"])), (m["hi"], 0.0), (hi, 0.0)]
    out.append('<g clip-path="url(#clip)">')
    if live:
        out.append('<path id="shade" style="fill:%s;fill-opacity:.35"/>' % pal["a"])
    else:
        x0, x1 = max(a, lo), min(b, hi)
        if x1 > x0:
            pts = [(x0, 0.0)] + [(x0 + (x1 - x0) * i / 120, _pdf(m, x0 + (x1 - x0) * i / 120)) for i in range(121)] + [(x1, 0.0)]
            out.append(_el("path", d="M" + "L".join("%.1f %.1f" % (sx(x), sy(y)) for x, y in pts) + "Z",
                           style="fill:%s;fill-opacity:.35" % pal["a"]))
    out.append(_el("path", d="M" + "L".join("%.1f %.1f" % (sx(x), sy(y)) for x, y in curve),
                   style="fill:none;stroke:%s;stroke-width:2" % pal["a"]))
    out.append("</g>")
    if live:
        out.append('<g id="dyn"></g>')
    else:
        for v in (a, b):
            if lo < v < hi:
                out.append(_el("line", x1="%.1f" % sx(v), x2="%.1f" % sx(v), y1="%.1f" % g["T"], y2="%.1f" % (g["T"] + g["h"]),
                               style="stroke:%s;stroke-dasharray:4 3" % pal["b"]))
                out.append(_el("text", _fmt(v), x="%.1f" % sx(v), y="%.1f" % (g["T"] + 12), text_anchor="middle",
                               style="fill:%s;font-weight:600" % pal["b"]))
    out.append("</svg>")
    return "".join(out)


_DENSITY_JS = r"""
const T=P.T,m=P.m,[lo,hi]=m.range,G={L:50,T:14,w:416,h:250},yt=P.top,sx=v=>G.L+(v-lo)/(hi-lo)*G.w,sy=v=>G.T+(yt-v)/yt*G.h;
function erfc(x){const z=Math.abs(x),t=1/(1+.5*z),r=t*Math.exp(-z*z-1.26551223+t*(1.00002368+t*(.37409196+t*(.09678418+t*(-.18628806+t*(.27886807+t*(-1.13520398+t*(1.48851587+t*(-.82215223+t*.17087277)))))))));return x>=0?r:2-r}
const phi=z=>.5*erfc(-z/Math.SQRT2);
function pdf(x){if(m.dist==='normal')return Math.exp(-(((x-m.mu)/m.sd)**2)/2)/(m.sd*Math.sqrt(2*Math.PI));if(m.dist==='uniform')return x>=m.lo&&x<=m.hi?1/(m.hi-m.lo):0;return x>=0?m.rate*Math.exp(-m.rate*x):0}
function words(a,b){const w={a:fm(a),b:fm(b),x:P.name};let area;if(m.dist==='normal'){const za=(a-m.mu)/m.sd,zb=(b-m.mu)/m.sd,pa=phi(za),pb=phi(zb);area=za>0?.5*erfc(za/Math.SQRT2)-.5*erfc(zb/Math.SQRT2):pb-pa;Object.assign(w,{za:fm(za),zb:fm(zb),pa:fm(pa),pb:fm(pb),mu:fm(m.mu),sd:fm(m.sd)})}
else if(m.dist==='uniform'){const l=Math.max(a,m.lo),h=Math.min(b,m.hi),d=1/(m.hi-m.lo),wd=Math.max(0,h-l);area=d*wd;Object.assign(w,{h:fm(d),w:fm(wd),lo:fm(m.lo),hi:fm(m.hi)})}
else{const c=v=>v<=0?0:v===Infinity?1:1-Math.exp(-m.rate*v);area=c(b)-c(a);Object.assign(w,{r:fm(m.rate),a:fm(Math.max(a,0))})}w.area=fm(area);return[tp(T[m.dist],w),tp(T.read,w)]}
function val(id){const s=$(id),v=+s.value;return v<=+s.min?-Infinity:v>=+s.max?Infinity:v}
function draw(){let a=val('fa'),b=val('fb');if(a>b)[a,b]=[b,a];$('fa-v').textContent=fm(a);$('fb-v').textContent=fm(b);
const x0=Math.max(a,lo),x1=Math.min(b,hi);let d='';if(x1>x0){const p=[[x0,0]];for(let i=0;i<=120;i++){const x=x0+(x1-x0)*i/120;p.push([x,pdf(x)])}p.push([x1,0]);d='M'+p.map(q=>sx(q[0]).toFixed(1)+' '+sy(q[1]).toFixed(1)).join('L')+'Z'}$('shade').setAttribute('d',d);
const D=$('dyn');D.textContent='';for(const v of[a,b])if(v>lo&&v<hi){add(D,'line',{x1:sx(v),x2:sx(v),y1:G.T,y2:G.T+G.h,style:'stroke:var(--b);stroke-dasharray:4 3'});add(D,'text',{x:sx(v),y:G.T+12,'text-anchor':'middle',style:'fill:var(--b);font-weight:600'},fm(v))}
say(words(a,b))}for(const id of['fa','fb'])$(id).addEventListener('input',draw);draw();
"""


def _aid_density(args, T):
    m = _density_model(args)
    a, b = _bound(args.lo_end), _bound(args.hi_end)
    if a > b:
        a, b = b, a
    name = args.names or "X"
    full, reading = _density_words(m, T, a, b, name)
    static = _density_svg(m, _STATIC, T, a, b, name, live=False)
    lo, hi = m["range"]
    clamp = lambda v: min(hi, max(lo, v))
    controls = _slider("fa", T["from"], lo, hi, clamp(a)) + _slider("fb", T["to"], lo, hi, clamp(b))
    top = max(_pdf(m, lo + (hi - lo) * i / 400) for i in range(401)) * 1.15
    params = {"m": m, "top": top, "name": name, "T": {k: T[k] for k in ("normal", "uniform", "exp", "read")}}
    page = _page(args.lang, args.title or T["title"], _density_svg(m, _LIVE, T, a, b, name, live=True), controls,
                 T["hint"], params, _DENSITY_JS)
    return static, page, reading, [full]


def _cmd_aid(args):
    builders = {"phase": (_aid_phase, _PHASE_TEXT), "grid": (_aid_grid, _GRID_TEXT), "density": (_aid_density, _DENSITY_TEXT)}
    build, texts = builders[args.kind]
    T = texts[args.lang]
    try:
        static, page, reading, lines = build(args, T)
    except ValueError as exc:
        print("aid: %s" % exc, file=sys.stderr)
        return EXIT_FAIL
    out = Path(args.output)
    if out.suffix in (".svg", ".html"):
        out = out.with_suffix("")
    out.parent.mkdir(parents=True, exist_ok=True)
    svg_path, html_path = out.with_name(out.name + ".svg"), out.with_name(out.name + ".html")
    svg_path.write_text(static + "\n", encoding="utf-8")
    html_path.write_text(page, encoding="utf-8")
    posix = out.as_posix()
    rel = posix[posix.index("figs/"):] if "figs/" in posix else "figs/" + out.name
    P = _PHASE_TEXT[args.lang]
    print("wrote %s (%.1f KB) and %s (%.1f KB)" % (svg_path, svg_path.stat().st_size / 1024,
                                                    html_path, html_path.stat().st_size / 1024))
    print()
    print(P["mark"])
    mark = ("〔教具 %s〕" if args.lang == "zh" else "[aid %s]") % (args.id or AID_IDS[args.kind])
    print("%s %s.html · %s.svg" % (mark, rel, rel))
    print(P["read"] + reading + ("。" if args.lang == "zh" else "."))
    print()
    print(P["all"])
    for line in lines:
        print("- " + line)
    return EXIT_OK


# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------

def _cmd_nb2txt(args):
    path = Path(args.notebook)
    try:
        text = nb_to_text(path.read_text(encoding="utf-8", errors="replace"), path.name)
    except (OSError, ValueError) as exc:
        print("nb2txt: %s: %s" % (path.name, exc), file=sys.stderr)
        return EXIT_FAIL
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(text, encoding="utf-8")
        first = text.splitlines()[0].lstrip("# ")
        print("wrote %s (%s)" % (args.output, first))
    else:
        sys.stdout.write(text)
    return EXIT_OK


def _load_map(args):
    if getattr(args, "map", None):
        return json.loads(Path(args.map).read_text(encoding="utf-8"))
    return amet_map(args.pdf)


def _cmd_amet_map(args):
    try:
        result = amet_map(args.pdf)
    except (OSError, ValueError) as exc:
        print("amet-map: %s" % exc, file=sys.stderr)
        return EXIT_FAIL
    if result is None:
        return _no_pdf_library("amet-map")
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    mapping = result["printed_to_index"]
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(text, encoding="utf-8")
        print("wrote %s" % args.output)
    else:
        sys.stdout.write(text)
    offsets = Counter(i - int(p) for p, i in mapping.items())
    print("mapped %d printed pages over %d PDF pages; index - printed: %s; unmapped indices: %s" % (
        len(mapping), result["pdf_pages"],
        ", ".join("%+d (%d pages)" % kv for kv in offsets.most_common()) or "none",
        result["unmapped_indices"][:10] or "none"), file=sys.stderr)
    return EXIT_OK if mapping else EXIT_FAIL


def _cmd_amet_pages(args):
    try:
        ranges = parse_ranges(args.pages)
    except ValueError as exc:
        print("amet-pages: %s" % exc, file=sys.stderr)
        return EXIT_USAGE
    doc = open_pdf(args.pdf)
    if doc is None:
        return _no_pdf_library("amet-pages")
    try:
        result = _load_map(args)
    except (OSError, ValueError) as exc:
        print("amet-pages: %s" % exc, file=sys.stderr)
        return EXIT_FAIL
    mapping = {int(p): i for p, i in result["printed_to_index"].items()}
    missing = [p for a, b in ranges for p in range(a, b + 1) if p not in mapping]
    if missing:
        print("amet-pages: printed page(s) %s not found in the running headers; attach the whole PDF "
              "and name these pages instead" % ", ".join(map(str, missing)), file=sys.stderr)
        return EXIT_FAIL
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)
    for a, b in ranges:
        indices = [mapping[p] for p in range(a, b + 1)]
        target = out_dir / range_filename(a, b)
        doc.write(indices, target)
        print("wrote %s  printed p.%s = PDF pages %s" % (
            target, a if a == b else "%d-%d" % (a, b), ", ".join(str(i + 1) for i in indices)))
    return EXIT_OK


def _cmd_make(args):
    errors, warnings = check_workdir(args.workdir, args.output)
    print("pack_tool make: %s" % args.workdir)
    print("ERRORS (%d)" % len(errors))
    for e in errors:
        print("  - " + e)
    print("WARNINGS (%d)" % len(warnings))
    for w in warnings:
        print("  - " + w)
    if errors:
        print("no ZIP written: fix the errors above and run make again")
        return EXIT_FAIL
    manifest = build_zip(args.workdir, args.output, warnings)
    size = Path(args.output).stat().st_size
    print("wrote %s (%d files + manifest.json, %.1f MB)" % (args.output, len(manifest["files"]), size / 1048576))
    if size > SIZE_LIMIT:
        print("  warning: larger than 30 MB, too big for a Claude chat upload; cut AMET to page extracts")
    return EXIT_OK


def _cmd_skill(args):
    source = Path(args.source)
    try:
        text, report = compact_skill(source.read_text(encoding="utf-8"), args.use.split(","))
    except (OSError, ValueError) as exc:
        print("skill: %s" % exc, file=sys.stderr)
        return EXIT_FAIL
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(text, encoding="utf-8")
    print("wrote %s: removed %d toolbox block(s); appended rules %s; figures %s%s" % (
        args.output, report["blocks_removed"], ", ".join(report["rules"]) or "none",
        ", ".join(report["figures"]) or "none",
        "; already in the text: %s" % ", ".join(report["already_in_text"]) if report["already_in_text"] else ""))
    return EXIT_OK


def _cmd_audit(args):
    pack = Path(args.pack)
    try:
        if pack.is_dir():
            teacher = _read(pack / "TEACHER.md")
        else:
            with zipfile.ZipFile(pack) as zf:
                teacher = zf.read("TEACHER.md").decode("utf-8", "replace")
        chat = Path(args.chat).read_text(encoding="utf-8", errors="replace")
    except (OSError, KeyError, zipfile.BadZipFile) as exc:
        print("audit: %s" % exc, file=sys.stderr)
        return EXIT_FAIL
    report = audit(teacher, chat)
    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    for u in report["units"]:
        print("%s planned %s executed %s missing %s" % (u["unit"], ",".join(u["planned"]) or "-",
              ",".join(u["executed"]) or "-", ",".join(u["missing"]) or "-"), file=sys.stderr)
    print("aids shown %d/%d; receipts not in the plan: %s" % (report["executed"], report["planned"],
          ", ".join(report["unplanned"]) or "none"), file=sys.stderr)
    return EXIT_OK if report["executed"] == report["planned"] else EXIT_FAIL


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(prog="pack_tool.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--version", action="version", version="pack_tool %s" % TOOL_VERSION)
    sub = parser.add_subparsers(dest="command")
    sub.required = True
    p = sub.add_parser("nb2txt", help="Mathematica notebook -> numbered plain text")
    p.add_argument("notebook")
    p.add_argument("-o", "--output")
    p.set_defaults(func=_cmd_nb2txt)
    p = sub.add_parser("amet-map", help="printed page -> PDF page index (needs pypdf)")
    p.add_argument("pdf")
    p.add_argument("-o", "--output")
    p.set_defaults(func=_cmd_amet_map)
    p = sub.add_parser("amet-pages", help="cut printed-page ranges into separate PDFs (needs pypdf)")
    p.add_argument("pdf")
    p.add_argument("--pages", required=True, help="e.g. 46-47,104-105")
    p.add_argument("-o", "--output", required=True, help="output folder")
    p.add_argument("--map", help="reuse a map.json from amet-map")
    p.set_defaults(func=_cmd_amet_pages)
    p = sub.add_parser("skill", help="compact TEACHING_SKILL.md: drop the toolbox, append the entries this pack uses")
    p.add_argument("source", help="the full TEACHING_SKILL.md")
    p.add_argument("--use", required=True, help="toolbox ids, e.g. N11,S4,vector-field-flow,key-box")
    p.add_argument("-o", "--output", required=True)
    p.set_defaults(func=_cmd_skill)
    p = sub.add_parser("make", help="check a working folder and write the lesson ZIP")
    p.add_argument("workdir")
    p.add_argument("-o", "--output", required=True)
    p.set_defaults(func=_cmd_make)
    p = sub.add_parser("aid", help="teaching aid from this week's numbers: SVG, interactive HTML, readings")
    p.add_argument("kind", choices=sorted(AID_IDS))
    p.add_argument("-o", "--output", required=True, help="e.g. work/figs/U3-phase (writes .svg and .html)")
    p.add_argument("--lang", choices=("zh", "en"), default="zh")
    p.add_argument("--title")
    p.add_argument("--id", help="toolbox id for the 〔教具 ID〕 mark (default: phase vector-field-flow, "
                                "grid population-grid, density area-as-probability)")
    p.add_argument("--names", help="phase: the two axis names, e.g. p1,p2; density: the variable, e.g. X")
    p.add_argument("--A", help="phase: a11,a12;a21,a22")
    p.add_argument("--b", help="phase: b1,b2 (default 0,0)")
    p.add_argument("--x0", help="phase: starting points x1,x2;x1,x2")
    p.add_argument("--mode", choices=("diff", "ode"), default="diff", help="phase: x_{t+1} = A x_t + b, or x' = A x + b")
    p.add_argument("--steps", type=int, default=3, help="phase: periods (or time units) listed in the readings")
    p.add_argument("--slider", help="phase: one live parameter, e.g. a12=0:1.5 (a11 a12 a21 a22 b1 b2)")
    p.add_argument("--n", type=int, default=1000, help="grid: people in the grid (10-2500)")
    p.add_argument("--prior", type=float, help="grid: base rate P(condition)")
    p.add_argument("--sens", type=float, help="grid: P(evidence | condition)")
    p.add_argument("--spec", type=float, help="grid: P(no evidence | no condition)")
    p.add_argument("--labels", help="grid: condition,no condition,evidence,no evidence")
    p.add_argument("--dist", choices=("normal", "uniform", "exp"), default="normal")
    p.add_argument("--mu", type=float, default=0.0)
    p.add_argument("--sigma", type=float, default=1.0)
    p.add_argument("--lo", type=float, default=0.0, help="uniform: lower end")
    p.add_argument("--hi", type=float, default=1.0, help="uniform: upper end")
    p.add_argument("--rate", type=float, default=1.0, help="exp: rate")
    p.add_argument("--from", dest="lo_end", default="-inf", help="density: interval start (-inf allowed)")
    p.add_argument("--to", dest="hi_end", default="inf", help="density: interval end (inf allowed)")
    p.set_defaults(func=_cmd_aid)
    p = sub.add_parser("audit", help="aid ledger: 〔教具 ID〕 marks per unit vs receipts in the class chat")
    p.add_argument("pack", help="the lesson ZIP or working folder (reads TEACHER.md)")
    p.add_argument("chat", help="the class chat exported as text")
    p.add_argument("-o", "--output")
    p.set_defaults(func=_cmd_audit)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
```

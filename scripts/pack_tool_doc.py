"""Write the kit's pack-tool documents (03_打包工具.md / 03_pack-tool.md) from pro/common/pack_tool.py.

The preparing AI in a ChatGPT or Claude Project copies the code block into its sandbox and runs it, so the
documents embed the tool verbatim. tests/test_pack_tool_doc.py fails when they drift from the source.

    python3 scripts/pack_tool_doc.py          # rewrite pro/common/pack-tool.zh.md and pack-tool.en.md
    python3 scripts/pack_tool_doc.py --check  # exit 1 if either is out of date
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "pro" / "common" / "pack_tool.py"
TARGETS = {"zh": ROOT / "pro" / "common" / "pack-tool.zh.md", "en": ROOT / "pro" / "common" / "pack-tool.en.md"}

HEAD = {
    "zh": """# 打包工具 · pack_tool.py

备课的 AI 用这个小工具：把 Mathematica notebook 转成带固定 cell 编号的文字，按印刷页码切出 AMET 的对应页，用本周的数字生成教具（静态图、可交互的网页和算好的读数），检查并组装课程包 ZIP，课后核对教具有没有真的出现。学生不用自己运行。

**不要手抄代码。** 代码很长，手抄又慢又容易错。用下面一行 Python，从这份文件里把代码提取出来存成 `pack_tool.py`（先把这份文件放进沙盒：Claude 用 project_read 取原文件，ChatGPT 用项目里的文件路径）：

```
import re, pathlib; t = pathlib.Path("03_打包工具.md").read_text(encoding="utf-8"); pathlib.Path("pack_tool.py").write_text(re.search(r"^`{3,}python\n(.*?)\n`{3,}$", t, re.S | re.M).group(1) + "\n", encoding="utf-8")
```

只有实在拿不到这份文件时，才照抄文末的代码。工具用 Python 3 运行，只用标准库；切 PDF 页时需要 `pypdf`，平台上没有时，工具会说明，这时附整本 PDF 并在 README 里列出页码。

| 命令 | 做什么 |
| --- | --- |
| `python3 pack_tool.py nb2txt <notes.nb> -o <notes-cells.txt>` | notebook 转文字，cell 按出现顺序编号为 [000]、[001]…，教案里写 F[cell 号] |
| `python3 pack_tool.py amet-map <AMET.pdf>` | 列出印刷页码对应的 PDF 页 |
| `python3 pack_tool.py amet-pages <AMET.pdf> --pages 46-47,104 -o <work>/course-sources/amet` | 按印刷页码切出教案引用的页，文件名带页码 |
| `python3 pack_tool.py skill <11_TEACHING_SKILL.md> --use N11,S4,vector-field-flow -o <work>/TEACHING_SKILL.md` | 生成本包精简版讲法：删掉工具箱全表，只附 `--use` 列出的条目 |
| `python3 pack_tool.py aid phase --A 0,0.5;0.5,0 --b 6,6 --x0 8,12 --names p1,p2 -o <work>/figs/U3-phase` | 用本周的数字生成教具：`figs/U3-phase.svg`、可交互的 `figs/U3-phase.html`，并打印要贴进教案主线的 `〔教具 ID〕` 行、「读图」行和全部读数。种类：`phase`（2×2 线性系统，`--mode diff` 差分 / `ode` 微分，`--slider a12=0:1.5` 加一个参数滑块）、`grid`（基准率人数方格：`--n --prior --sens --spec`）、`density`（密度下的面积：`--dist normal/uniform/exp --from --to`）。负数开头的值写成 `--A=-1,0.5;0,-2` |
| `python3 pack_tool.py make <work> -o <ECON0010-W07-20261125.zip>` | 检查工作目录并打包。缺文件、教案提到的图不存在、题号和答案对不上、`〔教具 ID〕` 不在本包精简版讲法的附录里时报错；单元缺情景、符号表或教具提示，教具不在主线那一步，图下面没有带两个数的「读图」时只提醒 |
| `python3 pack_tool.py audit <课程包.zip> <上课对话.txt>` | 课后对账：每个单元计划的 `〔教具 ID〕` 和上课对话里的回执 `〔教具 U3·ID〕` 对比，列出用了哪些、漏了哪些 |

工作目录 `<work>` 的结构见 `02_备课流程.md` 第 5、6 节。
""",
    "en": """# Pack tool · pack_tool.py

The preparing AI uses this small tool to convert a Mathematica notebook to text with fixed cell numbers, cut out AMET pages by printed page number, build teaching aids from the week's own numbers (a static figure, an interactive page and computed readings), check and assemble the lesson-pack ZIP, and check after class whether the aids actually appeared. Students don't need to run it.

**Don't retype the code.** It is long, and retyping is slow and error-prone. Use this one line of Python to extract it from this file into `pack_tool.py` (first put this file in the sandbox: Claude can fetch the original with project_read; ChatGPT can use the Project file path):

```
import re, pathlib; t = pathlib.Path("03_pack-tool.md").read_text(encoding="utf-8"); pathlib.Path("pack_tool.py").write_text(re.search(r"^`{3,}python\n(.*?)\n`{3,}$", t, re.S | re.M).group(1) + "\n", encoding="utf-8")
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
""",
}


def render(lang):
    code = SOURCE.read_text(encoding="utf-8")
    fence = "````" if "```" in code else "```"
    title = "## 代码" if lang == "zh" else "## Code"
    return f"{HEAD[lang]}\n{title}\n\n{fence}python\n{code.rstrip()}\n{fence}\n"


def main(argv):
    check = "--check" in argv
    stale = []
    for lang, path in TARGETS.items():
        text = render(lang)
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != text:
            stale.append(path.name)
            if not check:
                path.write_text(text, encoding="utf-8")
    if check and stale:
        print("out of date: " + ", ".join(stale) + " (run python3 scripts/pack_tool_doc.py)")
        return 1
    print(("up to date" if check else "written") + ": " + ", ".join(p.name for p in TARGETS.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

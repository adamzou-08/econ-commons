"""Files that let a ChatGPT or Claude chat teach a lesson pack and report back (docs/design/max-v2.md sections 7-8)."""
import json
import os
from pathlib import Path

from .i18n import tr
from .settings import read_preferences

START = {
    "zh": """# 开课指令

把这个 ZIP 传到 ChatGPT 或 Claude 的新聊天里，再把下面这段话粘进去。

---

你是我的老师。这个 ZIP 里有：

- `TEACHING_SKILL.md`：上课的讲法，请照它讲；
- `TEACHER.md`：教案。如果开头有「开场复习」，先做它，再按 U1、U2… 的顺序讲；
- `PRACTICE.md` 和 `ANSWERS.md`：练习和答案。答案只用来核对，不要提前给我看；
- `REPORT_FORMAT.md`：下课时的课后报告格式；
- `media/`（如果有）：图和短视频，讲到对应的地方时提醒我打开。

上课规则：

1. 用中文讲解，专业术语保留英文。
2. 一条消息讲完一个完整知识点：先用小数字把题做一遍，写清每一步在干什么；再讲为什么；一般公式放最后。结论直接给，用原课程的符号，话说白一点。讲完再问一两道诊断题或变式，不要每讲一小步就停下来问我。
3. 讲到教案里的 `〔教具 …〕` 时，在同一条回复里把它做出来，说出「读图」里的数；后面讲到相关结论时回到图上，告诉我看哪里、会看到什么数。每做出一个教具，在那段末尾单独写一行回执 `〔教具 U<单元号>·<ID>〕`。
4. 做练习时先让我自己做。我卡住了才给提示，每次写明「提示 1」「提示 2」……
5. 我说「没懂」，沿同一条路线讲细，不换方法；我说「我会」，就快过。
6. 我说「下课」，或者讲完全部单元时，按 `REPORT_FORMAT.md` 输出一个 `max-report` 代码块，然后提醒我：把这整段聊天记录带回 Max。
{preferences}
现在从 `TEACHER.md` 的第一部分开始。
""",
    "en": """# Start the lesson

Upload this ZIP to a new ChatGPT or Claude chat, then paste the text below.

---

You are my teacher. This ZIP contains:

- `TEACHING_SKILL.md`: how to teach. Please follow it.
- `TEACHER.md`: the lesson plan. If it opens with a review section, do that first, then teach U1, U2 and so on in order.
- `PRACTICE.md` and `ANSWERS.md`: exercises and answers. Use the answers only to check my work; don't show them to me early.
- `REPORT_FORMAT.md`: the after-class report format.
- `media/` (if present): figures and short videos. Tell me when to open each one.

Rules:

1. Teach in English.
2. Teach one complete idea per message: first work the problem with small numbers and say what each step does, then explain why, and give the general formula last. Give conclusions directly, use the course's own notation and keep the language plain. Ask one or two check questions or variants at the end, not after every small step.
3. When the lesson reaches an `[aid …]` mark, build it in the same reply and say the numbers on its "Reading:" line. Later, when a result relates to it, come back to the figure and tell me where to look and what number I'll see. After each aid, add a receipt on its own line: `[aid U<unit>·<ID>]`.
4. Let me try each exercise first. Give hints only when I'm stuck, and number them: "Hint 1", "Hint 2" and so on.
5. If I say "I don't get it", go over the same route in finer steps; don't switch methods. If I say "I know this", move on quickly.
6. When I say "end of class", or we finish every unit, output a `max-report` code block as described in `REPORT_FORMAT.md`, then remind me to bring this whole chat back to Max.
{preferences}
Start with the first part of `TEACHER.md`.
""",
}

EXAMPLE = {"format": "max-report/1", "pack": "{pack}", "language": "{language}", "covered": ["U1", "U2"],
           "attempts": [{"item": "Q1", "unit": "U1", "result": "partial", "hints": 0, "note": "{note}"},
                        {"item": "U1-v1", "unit": "U1", "result": "correct", "hints": 0, "note": "{note2}"}],
           "questions_from_student": ["{question}"], "notes": "{notes}"}

REPORT = {
    "zh": ("# 课后报告格式\n\n"
           "下课时，上课的 AI 输出一个代码块。代码块的语言标记写 `max-report`，内容是一个 JSON 对象：\n\n"
           "| 字段 | 写什么 |\n| --- | --- |\n"
           "| `format` | 固定写 `max-report/1` |\n| `pack` | 包编号 `{pack}` |\n| `language` | `{language}` |\n"
           "| `covered` | 讲到的单元，例如 `[\"U1\", \"U2\"]` |\n"
           "| `attempts` | 每次作答一项：`item`（题号或 `U1-v1` 这样的变式）、`unit`、`result`（`correct` / `partial` / `wrong`）、`hints`（作答前给了几次提示）、`note`（一句话：答了什么、错在哪） |\n"
           "| `questions_from_student` | 学生问过的问题 |\n| `notes` | 其他观察，一两句 |\n\n"
           "学生说「懂了」不算作答，不要写进 `attempts`。\n\n例子：\n\n"),
    "en": ("# After-class report format\n\n"
           "At the end of class, the teaching AI outputs one code block tagged `max-report`. It contains one JSON object:\n\n"
           "| Field | What to write |\n| --- | --- |\n"
           "| `format` | Always `max-report/1` |\n| `pack` | Pack number `{pack}` |\n| `language` | `{language}` |\n"
           "| `covered` | Units taught, for example `[\"U1\", \"U2\"]` |\n"
           "| `attempts` | One entry per answer: `item` (question or a variant such as `U1-v1`), `unit`, `result` (`correct` / `partial` / `wrong`), `hints` (hints given before the answer), `note` (one sentence on what the learner wrote) |\n"
           "| `questions_from_student` | Questions the learner asked |\n| `notes` | Anything else, in a sentence or two |\n\n"
           "\"I get it\" is not an answer; don't list it in `attempts`.\n\nExample:\n\n"),
}
FILL = {"zh": dict(note="提出系数后配方正确，展开时把 −18 写成 +18", note2="不用提示一次做对",
                   question="为什么配方时要先提出 a？", notes="图像讲解之后答得更快。"),
        "en": dict(note="Completed the square but expanded -18 as +18", note2="Correct first time, no hints",
                   question="Why take out a before completing the square?", notes="Answered faster after the graph.")}
MEDIA = {".mp4", ".webm", ".gif", ".png", ".jpg", ".jpeg", ".svg"}
MAX_MEDIA = 200 * 1024 * 1024


def report_format(pack, language):
    lang = "en" if language == "en" else "zh"
    example = json.dumps(EXAMPLE, ensure_ascii=False, indent=2)
    for key, value in dict(FILL[lang], pack=pack, language=lang).items():
        example = example.replace("{" + key + "}", value)
    head = REPORT[lang].replace("{pack}", pack).replace("{language}", lang)
    return (head + "```max-report\n" + example + "\n```\n").encode("utf-8")


def media_files(pack_path):
    """Final figures and videos from the pack's media folder; Manim's partial clips and symlinks are left out."""
    root = pack_path / "media"
    if root.is_symlink() or not root.is_dir():
        return {}
    files, total = {}, 0
    for directory, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(name for name in dirs if name != "partial_movie_files" and not name.startswith(".")
                         and not Path(directory, name).is_symlink())
        for name in sorted(names):
            path = Path(directory, name)
            if path.is_symlink() or not path.is_file() or path.suffix.lower() not in MEDIA:
                continue
            total += path.stat().st_size
            if total > MAX_MEDIA:
                raise ValueError("media/ 超过 200 MB，请删掉不用的视频再导出。 / media/ is over 200 MB; remove unused videos and export again.")
            files["media/" + path.relative_to(root).as_posix()] = path.read_bytes()
    return files


def chat_files(home, pack_path, language, style_bytes, *, has_figures=False):
    lang = "en" if language == "en" else "zh"
    files = {"REPORT_FORMAT.md": report_format(pack_path.name, lang)}
    preferences = read_preferences(home)
    instruction = ""
    if preferences is not None:
        files["PREFERENCES.md"] = preferences.encode("utf-8")
        instruction = "\n" + tr(lang, "chatpack.preferences_instruction") + "\n"
    if has_figures:
        instruction += "\n" + tr(lang, "figure.start") + "\n"
    files["START.md"] = START[lang].replace("{preferences}", instruction).encode("utf-8")
    files["TEACHING_SKILL.md"] = style_bytes
    files.update(media_files(pack_path))
    return files

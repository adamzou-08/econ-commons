"""Prepare and track a learner's local teaching approach."""
import re
import sys

from .course import STYLE, confirmation, demand, edit_course, read_course
from .portable import digest, json_bytes, local_file, local_path, write_atomic


SECTIONS = (
    ("目的", "Purpose",
     "写下这套讲法适合哪些课，希望学生学会什么。 / "
     "Say which classes this approach is for and what learners should be able to do."),
    ("触发", "When to use",
     "写下学生会怎么提问，以及什么时候用哪种讲法。 / "
     "Give examples of what learners ask and say which approach fits each request."),
    ("教学理念", "Beliefs",
     "列出你希望老师遵循的原则，以及这些原则怎么帮助你学。 / "
     "List the principles you want the teacher to follow and how they help you learn."),
    ("讲解步骤", "Explanation steps",
     "按顺序写下老师怎么讲、在哪一步提问、怎样看学生是否学会。 / "
     "Describe the order of the explanation, when to ask questions, and how to check learning."),
    ("板书与图", "Board work and diagrams",
     "写下什么时候写板书或画图，以及学生需要在上面看到什么。 / "
     "Say when to write or draw and what learners should see on the board or in the diagram."),
    ("说话方式", "Voice",
     "写下你喜欢的用词和节奏，以及老师怎么等你作答、回应卡住的地方。 / "
     "Describe the wording and pace you prefer, when to wait for an answer, and how to respond when you get stuck."),
    ("产出约定", "Outputs",
     "写下教案、练习和答案怎么组织，以及课后要留什么记录。 / "
     "Say how to organise the lesson notes, exercises, and answers, and what to record after the lesson."),
)
SOURCES = ("出处", "Sources",
           "学生给的每份材料或链接单独写一行。 / List each item or link the learner shared on its own line.")
EDITED = f"{STYLE} 刚有改动，请重试。 / {STYLE} just changed. Please try again."

COMMENT = re.compile(r"<!--.*?-->")
HEADING = re.compile(r" {0,3}(#{1,2})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
SECTION_LABELS = {
    "missing": ("缺失", "Missing"),
    "empty": ("只有注释或空白", "Comments or whitespace only"),
    "filled": ("有内容", "Filled"),
}
STATUS_LABELS = {
    "template": ("待填写", "Waiting to be filled"),
    "draft": ("草稿", "Draft"),
    "confirmed": ("已确认", "Confirmed"),
    "changed": ("确认后有修改", "Edited since confirmation"),
}


def read_pedagogy(workspace):
    path = local_path(workspace, STYLE)
    if not path.exists():
        return None
    return local_file(workspace, STYLE).read_bytes()


def write_template(workspace):
    original = read_pedagogy(workspace)
    demand(original is None,
           "已有内容，请 AI 在原文件上按七段补充。 / Ask AI to fill in the seven sections in your existing file.")
    local_path(workspace, "inputs/pedagogy").mkdir(parents=True, exist_ok=True)
    sections = [(f"{number} {zh}", en, hint) for number, (zh, en, hint) in enumerate(SECTIONS, 1)]
    blocks = [f"## {zh} / {en}\n<!-- {hint} -->" for zh, en, hint in [*sections, SOURCES]]
    data = ("\n\n".join(["# 讲法 / Teaching approach", *blocks]) + "\n").encode("utf-8")
    demand(read_pedagogy(workspace) == original, EDITED)
    write_atomic(workspace / STYLE, data)
    return data


def section_contents(text):
    """Find level-two headings and whether they have visible body text."""
    sections = {}
    title = None
    fence = ""
    in_comment = False
    for line in text.splitlines():
        if in_comment:
            _, end, line = line.partition("-->")
            if not end:
                continue
            in_comment = False
        marker = FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
            continue
        if marker:
            fence = marker[1]
        else:
            line, comment, _ = COMMENT.sub("", line).partition("<!--")
            in_comment = bool(comment)
            heading = HEADING.fullmatch(line)
            if heading:
                title = None
                if heading[1] == "##" and heading[2]:
                    title = " / ".join(" ".join(part.split()) for part in heading[2].split("/"))
                    sections.setdefault(title, False)
                continue
        if title is not None and line.strip():
            sections[title] = True
    return sections


def section_status(contents, zh, en, prefix=""):
    names = (prefix + zh, prefix + en, prefix + f"{zh} / {en}")
    if any(contents.get(name) for name in names):
        return "filled"
    return "empty" if any(name in contents for name in names) else "missing"


def describe(settings, data):
    try:
        contents = section_contents(data.decode("utf-8-sig")) if data is not None else {}
    except UnicodeDecodeError as error:
        raise ValueError("请把 TEACHING_SKILL.md 保存为 UTF-8。 / Save TEACHING_SKILL.md as UTF-8.") from error
    sections = [dict(number=n, zh=zh, en=en, status=section_status(contents, zh, en, f"{n} "))
                for n, (zh, en, _) in enumerate(SECTIONS, 1)]
    zh, en, _ = SOURCES
    sources = dict(zh=zh, en=en, status=section_status(contents, zh, en))
    filled = sum(row["status"] == "filled" for row in sections)
    status = "draft" if filled else "template"
    confirmation = settings.get("pedagogy_confirmed")
    sha = confirmation.get("sha256") if isinstance(confirmation, dict) else None
    if isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha):
        if data is None or digest(data) != sha:
            status = "changed"
        elif filled == len(SECTIONS):
            status = "confirmed"
    return dict(status=status, filled=filled, sections=sections, sources=sources)


def pedagogy_summary(workspace, settings):
    try:
        report = describe(settings, read_pedagogy(workspace))
    except (OSError, ValueError):
        # The teaching approach is optional when deriving the next step.
        return dict(status=None, filled=0, total=len(SECTIONS))
    return dict(status=report["status"], filled=report["filled"], total=len(SECTIONS))


def confirm(workspace, data, sections):
    missing = [row for row in sections if row["status"] != "filled"]
    if missing:
        zh = "、".join(f'{row["number"]} {row["zh"]}' for row in missing)
        en = ", ".join(f'{row["number"]} {row["en"]}' for row in missing)
        raise ValueError(f"确认前请补齐 {zh}。 / Before confirming, fill in {en}.")
    with edit_course(workspace) as course:
        demand(read_pedagogy(workspace) == data, EDITED)
        course["pedagogy_confirmed"] = confirmation(data)
        course["setup"]["style"] = "done"


def localized(message, lang):
    zh, separator, en = message.partition(" / ")
    if lang == "zh":
        return zh
    if lang == "en" and separator:
        return en
    return message


def render_status(report, lang):
    zh, en = STATUS_LABELS[report["status"]]
    count = f'{report["filled"]}/{report["total"]}'
    lines = [f"当前讲法 · {zh}（{count} 段有内容） / Teaching approach · {en} ({count} sections filled)"]
    for row in [*report["sections"], report["sources"]]:
        zh, en = SECTION_LABELS[row["status"]]
        prefix = f'{row["number"]} ' if "number" in row else ""
        lines.append(f'{prefix}{row["zh"]} · {zh} / {prefix}{row["en"]} · {en}')
    return "\n".join(localized(line, lang) for line in lines)


def pedagogy_command(args):
    workspace = args.workspace
    report = dict(schema=1, status=None, filled=0, total=len(SECTIONS), sections=[], sources=None,
                  message=None, error=None)
    try:
        _, settings = read_course(workspace)
        if args.template:
            with edit_course(workspace) as settings:
                data = write_template(workspace)
            report.update(describe(settings, data), message=(
                f"七段模板已写入 {STYLE}。讲法材料可以放在 inputs/pedagogy/。 / "
                f"The seven-section template is ready in {STYLE}. You can put teaching materials in inputs/pedagogy/."))
        else:
            data = read_pedagogy(workspace)
            report.update(describe(settings, data))
            if args.confirm:
                confirm(workspace, data, report["sections"])
                report.update(status="confirmed", message=(
                    "已保存你对这份讲法的确认。 / Saved your confirmation of this teaching approach."))
    except ValueError as error:
        report["error"] = str(error)
    except OSError as error:
        report["error"] = ("无法访问工作区文件，请检查文件和权限。 / "
                           f"Could not access the workspace files. Check the files and permissions. {error}")

    if args.json:
        print(json_bytes(report).decode("utf-8"), end="")
    elif report["error"]:
        print(localized(report["error"], args.lang), file=sys.stderr)
    elif report["message"]:
        print(localized(report["message"], args.lang))
    else:
        print(render_status(report, args.lang))
    return int(report["error"] is not None)

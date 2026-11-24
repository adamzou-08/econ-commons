"""Derive the next learning step from the workspace on every call."""
import shlex
import sys
from pathlib import Path

from .doctor import diagnose
from .learner import suggestion_line, teach_summary
from .packs import catalogue
from .pedagogy import pedagogy_summary
from .portable import json_bytes
from .progress import carry_over, current_export, pack_info, preferences, review_issues, scope_changes, workspaces
from .tools import tool_summary
from .workspace import (
    DOCUMENTS, KINDS, PRIMARY, confirmation_inputs, lesson_documents, nonempty, optional_metadata, read_scope,
    scope_inputs, segment_label, valid_segment_name,
)


def words(zh, en):
    return {"zh": zh, "en": en}


TITLES = {
    "environment": words("检查环境", "Check setup"),
    "route": words("选择课程", "Choose a course"),
    "materials": words("准备材料", "Gather materials"),
    "scope": words("确认范围", "Confirm scope"),
    "lesson_review": words("备课与审查", "Prepare and review"),
    "teach": words("开始学习", "Study the lesson"),
    "export_backup": words("导出与备份", "Export and back up"),
}
START = words("开始 Max", "Start Max")
SUBTITLES = {
    "write_lesson": words("写教案和练习", "Write the lesson and exercises"),
    "request_reviews": words("请两位审查者核对", "Get independent reviews"),
    "fix_findings": words("处理审查意见", "Resolve review findings"),
}
REVIEW_SUBJECTS = {"coverage-check": words("学习范围", "coverage"), "math-check": words("答案和推导", "correctness")}


def command(*args):
    return shlex.join([Path(sys.executable).as_posix(), "-m", "tutormax", *args])


def display_path(path, cwd):
    if path.is_relative_to(cwd):
        name = path.relative_to(cwd).as_posix()
        return "./" + name if name.startswith("-") else name
    return path.as_posix()


def next_segment(workspace, cwd, name, author):
    prefix, separator, suffix = workspace.name.rpartition("-")
    if separator and suffix.isascii() and suffix.isdecimal():
        number, width = int(suffix) + 1, len(suffix)
    else:
        prefix, number, width = workspace.name, 2, 1
    candidate = workspace.with_name(f"{prefix}-{number:0{width}d}")
    while candidate.exists() or candidate.is_symlink():
        number += 1
        candidate = candidate.with_name(f"{prefix}-{number:0{width}d}")
    destination = display_path(candidate, cwd)
    author_args = (f"--author-session={author}",) if author.startswith("-") else ("--author-session", author)
    return dict(workspace=destination, command=command("init", destination, "--continue-from", name, *author_args),
                message=words("这一段已导出，可以用下面的命令开下一段，沿用课程设置和讲法。",
                              "This segment has been exported, and you can start the next one with the same settings "
                              "and teaching approach using the command below."))


def lesson_issue(error):
    message = str(error)
    for name in DOCUMENTS:
        if name in message:
            return words(f"请补全 {name} 的内容和小节编号。", f"Complete the numbered sections in {name}.")
    if message == "Practice and answer Q IDs must match":
        return words("练习和答案的题号需要一一对应。", "Give every exercise and its answer the same question number.")
    return words(f"请核对教案文件。{message}", f"Check the lesson files. {message}")


def next_step(root, cwd, workspace=None, running_in=None):
    root, cwd = root.resolve(), cwd.resolve()
    choices = workspaces(root) if workspace is None else []
    if workspace is None and len(choices) == 1:
        workspace = choices[0]
    if workspace is not None:
        workspace = cwd / workspace
        if workspace.is_symlink() or not (workspace / "scope.json").is_file():
            workspace = None
    name = display_path(workspace, cwd) if workspace is not None else None
    scope = None
    route = pack = None
    if workspace is not None:
        try:
            pack = pack_info(workspace)
            route = "pack:" + pack["id"] if pack else "own"
        except (ValueError, OSError):
            pass  # An unreadable pack needs attention at the route step.

    packs = catalogue(root)
    diagnosis = diagnose(root, cwd, running_in=running_in)
    environment = []
    setup_commands = []
    if not diagnosis["ok"]:
        english = diagnose(root, cwd, lang="en", running_in=running_in)
        messages = {row["id"]: row["message"] for row in english["checks"]}
        for row in diagnosis["checks"]:
            if row["required"] and row["status"] == "fail":
                environment.append(words(row["message"], messages[row["id"]]))
                if row["id"] == "sync":
                    setup_commands.append(command("sync"))
        setup_commands.append(command("doctor"))

    def at(step, you, ai, *, sub=None, status="current", missing=(), changed=(), commands=(), exported=False):
        steps = [dict(id=key, n=i, status="todo") for i, key in enumerate(TITLES, 1)]
        n = 0
        for row in steps:
            if row["id"] == step:
                n = row["n"]
                row["status"] = status
                break
            if step != "start" or (row["id"] == "environment" and diagnosis["ok"]):
                row["status"] = "done"
        if exported:
            steps[-1]["status"] = "done"
        label = segment_label(workspace, scope) if workspace is not None else None
        result = dict(schema=1, workspace=name, label=label, route=route, pack=pack, packs=packs,
                      current=dict(id=step, n=n, sub=sub, status=status), steps=steps,
                      you_do=you, ai_does=ai, missing=list(missing), changed=list(changed), commands=list(commands))
        if route == "own":
            result["pedagogy"] = pedagogy_summary(workspace)
        if len(choices) > 1:
            result["workspaces"] = [display_path(path, cwd) for path in choices]
            if step == "route":
                details = []
                for path, display in zip(choices, result["workspaces"]):
                    metadata = optional_metadata(path, "scope.json")
                    previous = metadata.get("previous")
                    details.append(dict(workspace=display, label=segment_label(path, metadata),
                                        previous=previous if valid_segment_name(previous) else None))
                result["workspace_details"] = details
        if step == "scope" and "previous" in scope:
            result["carry_over"] = carry_over(workspace, scope["previous"])
        return result

    if workspace is None and not choices:
        return at("start", words("告诉我你想学哪门课。", "Tell me which course you want to study."),
                  words("我会帮你选课程包，或建一门自己的课。", "I’ll help you choose a pack or set up your own course."),
                  missing=[*environment, words("还没有课程工作区。", "You don’t have a course workspace yet.")],
                  commands=setup_commands or [command("init", "--help")])
    if environment:
        if len(choices) > 1:
            names = ", ".join(display_path(path, cwd) for path in choices)
            environment.append(words("随后选择课程 · " + names, "Then choose a course · " + names))
        return at("environment", words("按下面的提示准备好学习环境。", "Follow the setup instructions below."),
                  words("我会再检查一次。", "I’ll check the setup again."),
                  missing=environment, commands=setup_commands)
    if workspace is None:
        names = ", ".join(display_path(path, cwd) for path in choices)
        return at("route", words("选一个要继续的课程工作区。", "Choose the course workspace to continue."),
                  words("我会查看这门课做到哪一步。", "I’ll check where you left off in that course."),
                  missing=[words("待选择 · " + names, "Choose from " + names)],
                  commands=[command("next", "--json", display_path(path, cwd)) for path in choices])
    again = [command("next", "--json", name)]
    if route is None:
        return at("route", words("请找回导入时的 pack.json。", "Find the pack.json from your course import."),
                  words("我会核对课程包的名称和版本。", "I’ll check the pack name and version."),
                  missing=[words("无法读取课程包信息。", "Could not read the pack information.")], commands=again)
    try:
        raw, scope = read_scope(workspace)
    except (ValueError, OSError) as error:
        return at("materials", words("帮我核对这门课的材料清单。", "Help me check the course material list."),
                  words("我会修复 scope.json 后再核对。", "I’ll fix scope.json and check again."),
                  missing=[words(f"无法读取范围文件。{error}", f"Could not read scope.json. {error}")], commands=again)

    sources = scope.get("sources")
    kinds = {row["kind"] for row in (sources if isinstance(sources, list) else ())
             if isinstance(row, dict) and row.get("kind") in KINDS and nonempty(row.get("file"))}
    targets = scope.get("targets")
    has_goals = isinstance(targets, list) and bool(targets)
    if pack and not kinds.intersection(PRIMARY):
        return at("materials", words("把这一段的课件或课程大纲拖进 inputs 文件夹。",
                                     "Drop the slides or syllabus for this segment into the inputs folder."),
                  words("我会登记文件，帮你列出这一段的学习目标。", "I’ll register the file and list the goals for this segment."),
                  missing=[words("一份这一段的课件或课程大纲。", "A registered slide deck or syllabus.")],
                  changed=scope_changes(workspace, scope), commands=again)
    if not pack and not kinds and not has_goals:
        return at("materials", words("给我一份材料，或告诉我你想学会什么。",
                                     "Share a course file or tell me what you want to learn."),
                  words("我会记下材料或目标。", "I’ll record the material or your goals."),
                  missing=[words("一份材料或一个学习目标。", "A course file or a learning goal.")],
                  changed=scope_changes(workspace, scope), commands=again)

    try:
        validated = scope_inputs(workspace, raw, scope)
    except (ValueError, OSError) as error:
        changed = scope_changes(workspace, scope)
        stale = scope.get("confirmed") is True or bool(changed)
        return at("scope", words("和我核对学习目标及对应的页码。", "Check the goals and their source locations with me."),
                  words("我会修正清单，再请你确认。", "I’ll repair the list and ask you to confirm."),
                  status="stale" if stale else "current", changed=changed,
                  missing=[words(f"请检查材料或引用。{error}", f"Check the materials or references. {error}")], commands=again)

    fingerprints = validated[-1]
    recorded = scope.get("confirmed_inputs")
    inputs_match = recorded == confirmation_inputs(scope, fingerprints)
    if not scope["confirmed"] or not inputs_match:
        changed = scope_changes(workspace, scope, fingerprints)
        stale = not inputs_match and (scope["confirmed"] or recorded is not None)
        if not has_goals:
            missing = words("至少一个学习目标。", "At least one learning goal.")
        elif stale and not isinstance(recorded, dict):
            missing = words("旧范围缺少确认时的文件指纹，请再确认一次。",
                            "This scope has no saved file fingerprints. Please confirm it once more.")
        else:
            missing = words("你对这次学习范围的确认。", "Your confirmation of this lesson’s scope.")
        you = (words("看看这次要学哪些内容，告诉我是否合适。",
                     "Check what this lesson will cover and tell me if it looks right.") if has_goals else
               words("告诉我你想从这份材料里学会什么。", "Tell me what you want to learn from this material."))
        return at("scope", you,
                  words("我会列出目标和出处，等你确认后保存。",
                        "I’ll list the goals and sources, then save them once you confirm."),
                  status="stale" if stale else "current", missing=[missing], changed=changed,
                  commands=[command("confirm-scope", name)] if has_goals else again)

    try:
        bundle = lesson_documents(workspace, scope, validated)
    except (ValueError, OSError) as error:
        return at("lesson_review", words("等我按商定的目标备好这节课。", "Give me a moment to prepare the lesson we agreed on."),
                  words("我会准备教案、练习和配套答案。", "I’ll write the lesson, exercises and matching answers."),
                  sub="write_lesson", missing=[lesson_issue(error)], commands=again)
    issues = review_issues(workspace, bundle)
    if issues:
        sub, stale_reports, changed, details = issues
        if sub == "request_reviews":
            missing = []
            for file in details:
                subject = REVIEW_SUBJECTS[Path(file).stem]
                if file in stale_reports:
                    missing.append(words(f'{subject["zh"]}需要重新核对。', f'The {subject["en"]} review needs updating.'))
                else:
                    missing.append(words(f'等待{subject["zh"]}审查报告。', f'Waiting for the {subject["en"]} review.'))
            if stale_reports and not changed:
                missing.append(words("旧指纹不足以确定改动的文件。", "The old snapshot does not identify the changed files."))
            ai = words("我会分别请人核对学习范围和答案。", "I’ll request separate coverage and correctness reviews.")
            if len(details) == 1:
                subject = REVIEW_SUBJECTS[Path(details[0]).stem]
                ai = words(f'我会请人核对{subject["zh"]}。', f'I’ll request the {subject["en"]} review.')
            return at("lesson_review", words("等我拿到本版教案的审查结果。", "Wait for the reviews of this lesson."),
                      ai, sub=sub, status="stale" if stale_reports else "current", missing=missing, changed=changed,
                      commands=[command("request", name, Path(file).stem) for file in details])
        return at("lesson_review", words("和我看看需要修正的地方。", "Look over the findings with me."),
                  words("我会处理审查意见，再核验这版教案。", "I’ll address the findings and check this lesson again."),
                  sub=sub, missing=[words("待处理 · " + item, "Needs attention · " + item) for item in details],
                  commands=[command("check", name)])

    ai = words("我会带你做题。你可以随时导出教案或备份。", "I’ll guide your practice. You can export or back up anytime.")
    settings = preferences(workspace)
    tools_enabled = settings.get("tools") is True
    if tools_enabled:
        ai = words("我会按需用动画或符号计算讲解，也能帮你导出或备份。",
                   "I’ll use animation or symbolic maths where helpful. You can also export or back up.")
    exported = current_export(workspace, bundle)
    result = at("teach", words("选一个目标，或从第一道练习开始。", "Pick a goal or start the first exercise."),
                ai, commands=[command("pack", name), command("backup", name)], exported=exported)
    result["learning"] = teach_summary(workspace, bundle["anchors"])
    if tools_enabled:
        result["tools"] = tool_summary(settings)
    if exported:
        result["next_segment"] = next_segment(workspace, cwd, name, scope["author_session"])
    return result


def render(result, languages):
    current = result["current"]
    marks = {"done": "✓", "current": "→", "stale": "↺", "todo": "·"}

    def lines(lang):
        zh = lang == "zh"
        title = START[lang] if not current["n"] else TITLES[current["id"]][lang]
        if current["n"]:
            title = (f"第 {current['n']}/7 步 " if zh else f"Step {current['n']}/7 ") + title
        if current["sub"]:
            title += " · " + SUBTITLES[current["sub"]][lang]
        if result.get("label"):
            title = result["label"] + " · " + title
        details = [item[lang] for item in result["missing"]]
        if result["changed"]:
            details.append(("有改动 · " if zh else "Changed · ") + ", ".join(result["changed"]))
        output = [
            ("当前 · " if zh else "Now · ") + title,
            ("你要做的 · " if zh else "You do · ") + result["you_do"][lang],
            ("AI 会做的 · " if zh else "AI does · ") + result["ai_does"][lang],
            ("还缺什么 · " if zh else "Missing · ") + (" ".join(" ".join(details).splitlines()) or ("齐了。" if zh else "Nothing.")),
        ]
        if "learning" in result:
            output.append(suggestion_line(result["learning"]["next"], lang))
        if "carry_over" in result:
            output.append(result["carry_over"]["summary"][lang])
        if "next_segment" in result:
            output.append(result["next_segment"]["message"][lang])
        return output

    progress = "  ".join(marks[row["status"]] + " " + TITLES[row["id"]][languages[0]] for row in result["steps"])
    output = [" / ".join(pair) for pair in zip(*(lines(lang) for lang in languages))]
    if "next_segment" in result:
        output.append(result["next_segment"]["command"])
    return "\n".join([*output, progress])


def next_command(root, workspace, as_json, lang):
    result = next_step(root, Path.cwd(), workspace)
    if as_json:
        print(json_bytes(result).decode("utf-8"), end="")
    else:
        preferred = preferences(Path(result["workspace"])).get("language") if result["workspace"] else None
        languages = [lang] if lang else (["en", "zh"] if preferred == "en" else ["zh", "en"])
        print(render(result, languages))
    return 0

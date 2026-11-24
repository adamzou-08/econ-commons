"""Derive the setup wizard and current lesson pack from files on each call."""
import shlex
import sys
from pathlib import Path

from .course import (
    DOCUMENTS, OPTIONAL, STYLE, course_manifest, mandatory_steps, pack_ids, pack_label, read_course, select_pack,
)
from .doctor import diagnose
from .learner import suggestion_line, teach_summary
from .packs import catalogue
from .pedagogy import pedagogy_summary
from .portable import json_bytes, local_path
from .progress import current_export, review_issues, scope_changes
from .tools import saved_choices, tool_summary
from .workspace import confirmation_inputs, lesson_documents, read_scope, recorded_confirmation, scope_inputs
from .trace import read_events, review_first


def words(zh, en):
    return {"zh": zh, "en": en}


SETUP = {
    "environment": words("检查环境", "Check setup"),
    "course": words("选择课程", "Choose a course"),
    "materials": words("准备材料", "Gather materials"),
    "cadence": words("选择学习节奏", "Choose a study schedule"),
    "style": words("确认讲法", "Confirm teaching style"),
    "tools": words("选择工具", "Choose tools"),
    "supplements": words("核对公开课补充", "Review supplements"),
    "learner": words("建立学习档案", "Set up learner records"),
}
CYCLE = {
    "pack_new": words("新建课程包", "Start a lesson pack"),
    "pack_scope": words("确认范围", "Confirm scope"),
    "pack_lesson": words("备课与审查", "Prepare and review"),
    "pack_export": words("导出课程包", "Export the lesson pack"),
    "pack_teach": words("去聊天里上课", "Study in chat"),
}
TITLES = {**SETUP, **CYCLE, "migrate": words("迁移旧工作区", "Migrate the old workspace")}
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


def workspaces(root):
    local = root / "local"
    if local.is_symlink() or not local.is_dir():
        return []
    return sorted(path for path in local.iterdir() if not path.is_symlink() and path.is_dir()
                  and any(not (path / file).is_symlink() and (path / file).is_file()
                          for file in ("course.json", "scope.json")))


def lesson_issue(error):
    message = str(error)
    for name in DOCUMENTS:
        if name in message:
            return words(f"请补全 {name} 的内容和小节编号。", f"Complete the numbered sections in {name}.")
    if message == "Practice and answer Q IDs must match":
        return words("练习和答案的题号需要一一对应。", "Give every exercise and its answer the same question number.")
    return words(f"请核对教案文件。{message}", f"Check the lesson files. {message}")


def new_pack_prompt(mode, number):
    if mode == "weekly":
        return words(f"这次是第 {number} 包，把这一周的课件放进 inputs/slides/，再选讲解语言。",
                     f"For pack {number}, put that week’s slides in inputs/slides/ and choose the teaching language.")
    return words("放一份 PPT 或说想学的主题，再选这一包的讲解语言。",
                 "Share slides or a topic and choose the teaching language.")


def lesson_step(pack, raw, scope, at, cmd, next_number):
    has_goals = bool(scope.get("targets"))
    again = [cmd("next", "--json")]
    try:
        validated = scope_inputs(pack, raw, scope)
    except (ValueError, OSError) as error:
        changed = scope_changes(pack, scope)
        stale = scope.get("confirmed") is True or bool(changed)
        return at("pack_scope", words("和我核对学习目标及对应的页码。", "Check the goals and their source locations with me."),
                  words("我会修正清单，再请你确认。", "I’ll repair the list and ask you to confirm."),
                  status="stale" if stale else "current", changed=changed,
                  missing=[words(f"请检查材料或引用。{error}", f"Check the materials or references. {error}")], commands=again)

    fingerprints = validated[-1]
    recorded = recorded_confirmation(pack, scope)
    inputs_match = recorded == confirmation_inputs(scope, validated[0], fingerprints, legacy=pack.legacy)
    if not scope["confirmed"] or not inputs_match:
        changed = scope_changes(pack, scope, fingerprints)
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
        return at("pack_scope", you,
                  words("我会列出目标和出处，等你确认后保存。",
                        "I’ll list the goals and sources, then save them once you confirm."),
                  status="stale" if stale else "current", missing=[missing], changed=changed,
                  commands=[cmd("confirm-scope")] if has_goals else again)

    try:
        bundle = lesson_documents(pack, scope, validated)
    except (ValueError, OSError) as error:
        return at("pack_lesson", words("等我按商定的目标备好这节课。", "Give me a moment to prepare the lesson we agreed on."),
                  words("我会准备教案、练习和配套答案。", "I’ll write the lesson, exercises and matching answers."),
                  sub="write_lesson", missing=[lesson_issue(error)], commands=again)
    issues = review_issues(pack.path, bundle)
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
            return at("pack_lesson", words("等我拿到本版教案的审查结果。", "Wait for the reviews of this lesson."),
                      ai, sub=sub, status="stale" if stale_reports else "current", missing=missing, changed=changed,
                      commands=[cmd("request", Path(file).stem) for file in details])
        return at("pack_lesson", words("和我看看需要修正的地方。", "Look over the findings with me."),
                  words("我会处理审查意见，再核验这版教案。", "I’ll address the findings and check this lesson again."),
                  sub=sub, missing=[words("待处理 · " + item, "Needs attention · " + item) for item in details],
                  commands=[cmd("check")])

    if not current_export(pack.path, bundle):
        return at("pack_export", words("把审查通过的教案导出为 ZIP。", "Export the reviewed lesson as a ZIP."),
                  words("我会再次核验这版教案并生成课程包。", "I’ll verify the lesson again and build the ZIP."),
                  commands=[cmd("pack")])
    exports = f"packs/{pack.path.name}/exports/"
    result = at("pack_teach", words(f"把 {exports} 里的 ZIP 交给 ChatGPT 或 Claude 聊天，上完课把聊天记录带回。",
                                    f"Give the ZIP from {exports} to a ChatGPT or Claude chat, then bring back the transcript."),
                new_pack_prompt(pack.course["cadence"]["mode"], next_number),
                commands=[cmd("new-pack", "--language", lang) for lang in ("zh", "en")] + [cmd("backup")])
    result["learning"] = teach_summary(pack.path, bundle["anchors"])
    return result


def weak_points(home):
    """Learner-record weak points for the opening review; never a gate."""
    try:
        return review_first(home)
    except (OSError, ValueError) as error:
        print(f"警告 / Warning · 学习档案读取失败 / Could not read the learner record. {error}", file=sys.stderr)
        return []


def feedback_state(home, pack_id):
    try:
        dates = sorted(event["session_date"] for event in read_events(home) if event["pack"] == pack_id)
    except (OSError, ValueError):
        dates = []
    return dict(imported=bool(dates), last_session=dates[-1] if dates else None)


def setup_states(environment, home, course, pedagogy):
    states = {key: "done" if done else "todo" for key, done in mandatory_steps(environment, course).items()}
    recorded = course["setup"] if course else {}
    complete = {}
    if course:
        complete = dict(style=pedagogy["status"] == "confirmed", tools=saved_choices(course) is not None,
                        supplements=recorded.get("supplements") == "done",
                        learner=local_path(home, "learner").is_dir())
    for key in OPTIONAL:
        states[key] = ("skipped" if recorded.get(key) == "skipped" else "done" if complete.get(key) else "todo")
    return states


def next_step(root, cwd, workspace=None, running_in=None, pack_id=None):
    root, cwd = root.resolve(), cwd.resolve()
    choices = workspaces(root) if workspace is None else []
    home = choices[0] if len(choices) == 1 else None
    if workspace is not None:
        home = cwd / workspace
    legacy = False
    if home is not None and not local_path(home, "course.json").exists():
        legacy = local_path(home, "scope.json").is_file()
        if not legacy:
            home = None
    name = display_path(home, cwd) if home is not None else None
    data = manifest = course_error = None
    if home is not None and not legacy:
        try:
            _, data = read_course(home)
            manifest = course_manifest(home, data)
        except (ValueError, OSError) as error:
            course_error = str(error)

    diagnosis = diagnose(root, cwd, running_in=running_in)
    pedagogy = pedagogy_summary(home, data) if data else None
    states = setup_states(diagnosis["ok"], home, data, pedagogy)
    if course_error:
        states["course"] = "todo"
    selected = scope_error = raw = None
    scope = {}
    ids = pack_ids(home) if data and not course_error else []
    next_number = int(ids[-1]) + 1 if ids else 1
    if data and not course_error and (pack_id is not None or ids):
        selected = select_pack(home, pack_id if pack_id is not None else ids[-1], data=data)
        try:
            raw, scope = read_scope(selected)
        except ValueError as error:
            scope_error = str(error)
    label = pack_label(selected, scope) if selected else None
    result = dict(schema=1, workspace=name, label=label, course=data["course"] if data else None,
                  route=data["route"] if data else None, pack=manifest, packs=catalogue(root),
                  setup=states.copy(), pack_id=selected.path.name if selected else None,
                  cadence=data["cadence"] if data else {}, learning=None, pedagogy=pedagogy,
                  tools=tool_summary(data) if data and saved_choices(data) is not None else None)
    if len(choices) > 1:
        result["workspaces"] = [display_path(path, cwd) for path in choices]

    def at(step, you, ai, *, sub=None, status="current", missing=(), changed=(), commands=()):
        rows = [dict(id=key, n=i, status=states[key]) for i, key in enumerate(SETUP, 1)]
        n = 0
        if step in SETUP:
            n = list(SETUP).index(step) + 1
            rows[n - 1]["status"] = result["setup"][step] = status
        if step in CYCLE:
            n = list(CYCLE).index(step) + 1
            rows.extend(dict(id=key, n=i, status="done" if i < n else status if i == n else "todo")
                        for i, key in enumerate(CYCLE, 1))
        row = dict(result, current=dict(id=step, n=n, sub=sub, status=status), steps=rows,
                   you_do=you, ai_does=ai, missing=list(missing), changed=list(changed), commands=list(commands))
        if step in ("pack_scope", "pack_lesson"):
            row["review_first"] = weak_points(home)
        elif step == "pack_teach":
            row["feedback"] = feedback_state(home, result["pack_id"])
        return row

    if legacy:
        return at("migrate", words("将这份旧工作区迁成一门课和第 01 包。", "Migrate this workspace to a course and pack 01."),
                  words("我会保留已有的课程包文件和审查记录。", "I’ll preserve the lesson files and reviews."),
                  commands=[command("migrate", name)])
    if not diagnosis["ok"]:
        english = diagnose(root, cwd, lang="en", running_in=running_in)
        missing = [words(zh["message"], en["message"]) for zh, en in zip(diagnosis["checks"], english["checks"])
                   if zh["required"] and zh["status"] == "fail"]
        commands = [command("sync")] if any(row["id"] == "sync" and row["status"] == "fail" for row in diagnosis["checks"]) else []
        return at("environment", words("按提示准备学习环境。", "Follow the setup instructions."),
                  words("我会再检查一次。", "I’ll check again."), missing=missing, commands=[*commands, command("doctor")])
    if home is None:
        if choices:
            names = result["workspaces"]
            return at("course", words("选一门要继续的课。", "Choose a course to continue."),
                      words("我会查看这门课的进度。", "I’ll check that course’s progress."),
                      missing=[words("待选择 · " + ", ".join(names), "Choose from " + ", ".join(names))],
                      commands=[command("next", "--json", item) for item in names])
        return at("course", words("告诉我你想学哪门课。", "Tell me which course you want to study."),
                  words("我会帮你选现成方案或建自己的课。", "I’ll help you import a course or set up your own."),
                  commands=[command("init", "--help")])
    if course_error:
        return at("course", words("请核对课程设置文件。", "Check the course settings file."),
                  words("我会重新读取设置。", "I’ll read the settings again."),
                  missing=[words(course_error, course_error)], commands=[command("next", name)])

    instructions = {
        "materials": (words("把一份课纲或考纲放进 inputs/syllabus/ 并登记。", "Register a syllabus from inputs/syllabus/."),
                      words("我会把课纲登记到 course.json 的 sources，并核对课件和参考资料。",
                            "I’ll register the syllabus in course.json and check the slides and references.")),
        "cadence": (words("选按周或按专题学习。", "Choose a weekly or topic-based schedule."),
                    words("我会保存节奏和可选的考试日期。", "I’ll save the schedule and optional exam date.")),
        "style": (words("确认七段讲法，或跳过。", "Confirm the seven teaching sections or skip this step."),
                  words("我会核对并保存你的讲法。", "I’ll check and save your teaching approach.")),
        "tools": (words("选择要用的专业工具，或跳过。", "Choose optional tools or skip this step."),
                  words("我会用 --choose 保存工具名，用 --none 记录空选择。",
                            "I’ll save the tool names with --choose or record an empty choice with --none.")),
        "supplements": (words("看过公开课清单后决定，或跳过。", "Review the supplementary courses or skip this step."),
                        words("我会核对审查角色并保存决定。", "I’ll check the review roles and save your decision.")),
        "learner": (words("选择是否建立学习档案。", "Decide whether to keep learner records."),
                    words("我会按你的选择配置学习档案。", "I’ll set up learner records according to your choice.")),
    }
    style_action = "--status"
    if pedagogy["filled"] == pedagogy["total"]:
        style_action = "--confirm"
    elif pedagogy["status"] == "template" and not local_path(home, STYLE).exists():
        style_action = "--template"
    commands = {
        "materials": [command("next", name)], "cadence": [command("setup", name, "--cadence", m) for m in ("weekly", "topic")],
        "style": [command("pedagogy", name, style_action)],
        "tools": [command("tools", "--workspace", name), command("tools", "--workspace", name, "--none")],
        "supplements": [command("setup", name, "--done", "supplements")], "learner": [command("setup", name, "--done", "learner")],
    }
    for step, (you, ai) in instructions.items():
        if states[step] == "todo":
            actions = commands[step]
            if step in OPTIONAL:
                actions.append(command("setup", name, "--skip", step))
            return at(step, you, ai, missing=[you], commands=actions)

    if selected is None:
        you = new_pack_prompt(data["cadence"]["mode"], next_number)
        return at("pack_new", you, words("我会按你选的语言建立课程包。", "I’ll create the pack in your chosen language."),
                  commands=[command("new-pack", name, "--language", lang) for lang in ("zh", "en")])

    def cmd(action, *args):
        selector = () if action in ("new-pack", "backup") else ("--pack", selected.path.name)
        return command(action, name, *args, *selector)

    if scope_error:
        return at("pack_scope", words("请检查范围文件。", "Check the scope file."),
                  words("我会重新核对范围。", "I’ll check the scope again."),
                  missing=[words(scope_error, scope_error)], commands=[cmd("next")])
    return lesson_step(selected, raw, scope, at, cmd, next_number)


def render(result, languages):
    current = result["current"]
    marks = {"done": "✓", "current": "→", "stale": "↺", "todo": "·", "skipped": "–"}

    def lines(lang):
        zh = lang == "zh"
        step, n = current["id"], current["n"]
        title = TITLES[step][lang]
        if step in SETUP:
            title = (f"第 {n}/8 步 " if zh else f"Step {n}/8 ") + title
        elif step in CYCLE:
            number = result["pack_id"] or "01"
            title = (f"第 {number} 包" if zh else f"Pack {number}") + " · " + title
            if result["label"] and result["label"] != f"第 {number} 包":
                title += " · " + result["label"]
        if current["sub"]:
            title += " · " + SUBTITLES[current["sub"]][lang]
        details = [item[lang] for item in result["missing"]]
        if result["changed"]:
            details.append(("有改动 · " if zh else "Changed · ") + ", ".join(result["changed"]))
        output = [
            ("当前 · " if zh else "Now · ") + title,
            ("你要做的 · " if zh else "You do · ") + result["you_do"][lang],
            ("AI 会做的 · " if zh else "AI does · ") + result["ai_does"][lang],
            ("还缺什么 · " if zh else "Missing · ") + (" ".join(" ".join(details).splitlines()) or ("齐了。" if zh else "Nothing.")),
        ]
        if step == "pack_new":
            mode = result["cadence"]["mode"]
            schedule = {"topic": "按专题", "weekly": "按周"}[mode] if zh else mode
            choices = [result["course"], result["route"], schedule]
            if result["cadence"].get("exam_date"):
                choices.append(result["cadence"]["exam_date"])
            if result["tools"] is not None:
                tools = ", ".join(result["tools"]["choices"]) or ("无" if zh else "none")
                choices.append(("工具 " if zh else "Tools ") + tools)
            skipped = [SETUP[key][lang] for key in OPTIONAL if result["setup"][key] == "skipped"]
            if skipped:
                choices.append(("已跳过 " if zh else "Skipped ") + ", ".join(skipped))
            output.append(("配置完成 · " if zh else "Setup complete · ") + " · ".join(choices))
        if result.get("learning"):
            output.append(suggestion_line(result["learning"]["next"], lang))
        return output

    progress = "  ".join(marks[row["status"]] + " " + TITLES[row["id"]][languages[0]] for row in result["steps"])
    output = [" / ".join(pair) for pair in zip(*(lines(lang) for lang in languages))]
    if current["id"] == "migrate":
        output.extend(result["commands"])
    return "\n".join([*output, progress])


def next_command(root, workspace, as_json, lang, pack_id=None):
    result = next_step(root, Path.cwd(), workspace, pack_id=pack_id)
    if as_json:
        print(json_bytes(result).decode("utf-8"), end="")
    else:
        languages = [lang] if lang else ["zh", "en"]
        if not lang and result["pack_id"]:
            try:
                selected = select_pack(Path(result["workspace"]), result["pack_id"])
                _, scope = read_scope(selected)
            except ValueError:
                scope = {}
            if scope.get("language") == "en":
                languages.reverse()
        print(render(result, languages))
    return 0

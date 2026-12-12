"""Derive the setup wizard and current lesson pack from files on each call."""
import json
import shlex
import sys
from pathlib import Path

from .i18n import text, tr
from .course import (
    DOCUMENTS, OPTIONAL, STYLE, SettingsError, course_manifest, mandatory_steps, pack_ids, pack_label, read_course,
    select_pack,
)
from .doctor import diagnose
from .learner import suggestion_line, teach_summary
from .packs import catalogue
from .pedagogy import pedagogy_summary, style_changed
from .portable import json_bytes, local_path
from .progress import current_export, has_export, review_issues, scope_changes
from .settings import read_preferences
from .tools import saved_choices, tool_summary
from .workspace import confirmation_inputs, lesson_documents, read_scope, recorded_confirmation, scope_entries, scope_inputs
from .trace import read_events, review_first


def words(zh, en):
    return {"zh": zh, "en": en}


SETUP = {
    "environment": text('guide.check_setup'),
    "course": text('guide.choose_a_course'),
    "materials": text('guide.gather_materials'),
    "cadence": text('guide.choose_a_study_schedule'),
    "style": text('guide.confirm_teaching_style'),
    "tools": text('guide.choose_tools'),
    "supplements": text('guide.review_supplements'),
    "learner": text('guide.set_up_learner_records'),
}
CYCLE = {
    "pack_new": text('guide.start_a_lesson_pack'),
    "pack_scope": text('guide.confirm_scope'),
    "pack_lesson": text('guide.prepare_and_review'),
    "pack_export": text('guide.export_the_lesson_pack'),
    "pack_teach": text('guide.study_in_chat'),
}
TITLES = {**SETUP, **CYCLE, "migrate": text('guide.migrate_the_old_workspace')}
SUBTITLES = {
    "write_lesson": text('guide.write_the_lesson_and_exercises'),
    "request_reviews": text('guide.get_independent_reviews'),
    "fix_findings": text('guide.resolve_review_findings'),
}
REVIEW_SUBJECTS = {"coverage-check": text('guide.coverage'), "math-check": text('guide.correctness'),
                   "step-check": text('guide.steps')}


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
            return text('guide.complete_the_numbered_sections_in', name=name)
    if message == "Practice and answer Q IDs must match":
        return text('guide.give_every_exercise_and_its_answer')
    return text('guide.check_the_lesson_files', message=message)


def new_pack_prompt(mode, number):
    if mode == "weekly":
        return text('guide.for_pack_put_that_week_s', number=number)
    return text('guide.share_slides_or_a_topic_and')


def lesson_step(pack, raw, scope, at, cmd, next_number):
    has_goals = bool(scope.get("targets"))
    again = [cmd("next", "--json")]
    try:
        validated = scope_inputs(pack, raw, scope)
    except (ValueError, OSError) as error:
        changed = scope_changes(pack, scope)
        stale = scope.get("confirmed") is True or bool(changed)
        return at("pack_scope", text('guide.check_the_goals_and_their_source'),
                  text('guide.i_ll_repair_the_list_and'),
                  status="stale" if stale else "current", changed=changed,
                  missing=[text('guide.check_the_materials_or_references', error=error)], commands=again)

    fingerprints = validated[-1]
    recorded = recorded_confirmation(pack, scope)
    inputs_match = recorded == confirmation_inputs(scope, validated[0], fingerprints, legacy=pack.legacy)
    if not scope["confirmed"] or not inputs_match:
        changed = scope_changes(pack, scope, fingerprints)
        stale = not inputs_match and (scope["confirmed"] or recorded is not None)
        if not has_goals:
            missing = text('guide.at_least_one_learning_goal')
        elif stale and not isinstance(recorded, dict):
            missing = text('guide.this_scope_has_no_saved_file')
        else:
            missing = text('guide.your_confirmation_of_this_lesson_s')
        you = (text('guide.check_what_this_lesson_will_cover') if has_goals else
               text('guide.tell_me_what_you_want_to'))
        return at("pack_scope", you,
                  text('guide.i_ll_list_the_goals_and'),
                  status="stale" if stale else "current", missing=[missing], changed=changed,
                  commands=[cmd("confirm-scope")] if has_goals else again)

    try:
        bundle = lesson_documents(pack, scope, validated)
    except (ValueError, OSError) as error:
        result = at("pack_lesson", text('guide.give_me_a_moment_to_prepare'),
                    text('guide.i_ll_write_the_lesson_exercises'),
                    sub="write_lesson", missing=[lesson_issue(error)], commands=again)
        from .figures import teaching_tools
        result["teaching_tools"] = teaching_tools(scope["targets"], result.get("tools"))
        return result
    issues = review_issues(pack.path, bundle)
    if issues:
        sub, stale_reports, changed, details = issues
        if sub == "request_reviews":
            missing = []
            for file in details:
                subject = REVIEW_SUBJECTS[Path(file).stem]
                if file in stale_reports:
                    missing.append(text('guide.the_review_needs_updating', subject=subject))
                else:
                    missing.append(text('guide.waiting_for_the_review', subject=subject))
            if stale_reports and not changed:
                missing.append(text('guide.the_old_snapshot_does_not_identify'))
            ai = text('guide.i_ll_request_separate_coverage_and')
            if len(details) == 1:
                subject = REVIEW_SUBJECTS[Path(details[0]).stem]
                ai = text('guide.i_ll_request_the_review', subject=subject)
            return at("pack_lesson", text('guide.wait_for_the_reviews_of_this'),
                      ai, sub=sub, status="stale" if stale_reports else "current", missing=missing, changed=changed,
                      commands=[cmd("request", Path(file).stem) for file in details])
        return at("pack_lesson", text('guide.look_over_the_findings_with_me'),
                  text('guide.i_ll_address_the_findings_and'),
                  sub=sub, missing=[words("待处理 · " + item, "Needs attention · " + item) for item in details],
                  commands=[cmd("check")])

    if not current_export(pack.path, bundle):
        return at("pack_export", text('guide.export_the_reviewed_lesson_as_a'),
                  text('guide.i_ll_verify_the_lesson_again'),
                  commands=[cmd("pack")])
    result = at("pack_teach", text('guide.give_the_zip_from_to_a'),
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


def deferred_state(pack, scope, ids):
    state = {}
    try:
        _, items = scope_entries(pack, scope)
    except ValueError:
        items = []  # Scope validation already explains the error in `missing`.
    if items:
        count = len(items)
        labels = [" ".join(row["label"].split()) for row in items]
        state["deferred"] = dict(
            count=count, items=items, summary=text("card.deferred_count", count=count),
            acknowledgement=text("card.deferred_saved", labels=words("、".join(labels), ", ".join(labels))),
        )

    previous_id = next((key for key in reversed(ids) if int(key) < int(pack.path.name)), None)
    if previous_id is not None:
        try:
            previous = select_pack(pack.home, previous_id, data=pack.course)
            _, previous_scope = read_scope(previous)
            _, candidates = scope_entries(previous, previous_scope)
        except (OSError, ValueError):
            candidates = []
        if candidates:
            state["deferred_candidates"] = candidates
    return state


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
        except SettingsError as error:
            course_error = error.messages
        except (ValueError, OSError) as error:
            course_error = words(str(error), str(error))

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
    if data and data.get("quick_start") is True:
        result["quick_start"] = True
    if len(choices) > 1:
        result["workspaces"] = [display_path(path, cwd) for path in choices]

    def at(step, you, ai, *, sub=None, status="current", missing=(), changed=(), commands=()):
        rows = [dict(id=key, n=i, status=states[key]) for i, key in enumerate(SETUP, 1)]
        for row in rows:
            if (row["id"] == "style" and row["status"] == "skipped" and pedagogy["distill"]
                    and pedagogy["distill"]["done"]):
                row["status"] = "later"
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
        if step == "pack_scope":
            row.update(deferred_state(selected, scope, ids))
        if step in ("pack_scope", "pack_lesson"):
            row["review_first"] = weak_points(home)
            try:
                row["preferences"] = read_preferences(home, 2000) or ""
            except SettingsError as error:
                row["preferences"] = ""
                row["missing"].append(error.messages)
        elif step == "pack_teach":
            row["feedback"] = feedback_state(home, result["pack_id"])
        return row

    if legacy:
        return at("migrate", text('guide.migrate_this_workspace_to_a_course'),
                  text('guide.i_ll_preserve_the_lesson_files'),
                  commands=[command("migrate", name)])
    if not diagnosis["ok"]:
        english = diagnose(root, cwd, lang="en", running_in=running_in)
        missing = [words(zh["message"], en["message"]) for zh, en in zip(diagnosis["checks"], english["checks"])
                   if zh["required"] and zh["status"] == "fail"]
        commands = [command("sync")] if any(row["id"] == "sync" and row["status"] == "fail" for row in diagnosis["checks"]) else []
        return at("environment", text('guide.follow_the_setup_instructions'),
                  text('guide.i_ll_check_again'), missing=missing, commands=[*commands, command("doctor")])
    if home is None:
        if choices:
            names = result["workspaces"]
            return at("course", text('guide.choose_a_course_to_continue'),
                      text('guide.i_ll_check_that_course_s'),
                      missing=[words("待选择 · " + ", ".join(names), "Choose from " + ", ".join(names))],
                      commands=[command("next", "--json", item) for item in names])
        return at("course", text('guide.tell_me_which_course_you_want'),
                  text('guide.i_ll_help_you_import_a'),
                  commands=[command("init", "--help")])
    if course_error:
        return at("course", text('guide.check_the_course_settings_file'),
                  text('guide.i_ll_read_the_settings_again'),
                  missing=[course_error], commands=[command("next", name)])

    instructions = {
        "materials": (text('guide.register_a_syllabus_from_inputs_syllabus'),
                      text('guide.i_ll_register_the_syllabus_in')),
        "cadence": (text('guide.choose_a_weekly_or_topic_based'),
                    text('guide.i_ll_save_the_schedule_and')),
        "style": (text('guide.confirm_the_seven_teaching_sections_or'),
                  text('guide.i_ll_check_and_save_your')),
        "tools": (text('guide.choose_optional_tools_or_skip_this'),
                  text('guide.i_ll_save_the_tool_names')),
        "supplements": (text('guide.review_the_supplementary_courses_or_skip'),
                        text('guide.i_ll_check_the_review_roles')),
        "learner": (text('guide.decide_whether_to_keep_learner_records'),
                    text('guide.i_ll_set_up_learner_records')),
    }
    style_action = "--status"
    distill = pedagogy["distill"]
    if data.get("pedagogy_draft"):
        style_action = "--confirm"
        instructions["style"] = (text("guide.read_style_draft"), text("guide.confirm_style_draft"))
    elif distill and distill["done"] < distill["total"]:
        style_action = "--plan"
        instructions["style"] = (text("guide.continue_style"), text("guide.distill_next", **distill))
    elif pedagogy["filled"] == pedagogy["total"]:
        style_action = "--confirm"
    elif pedagogy["status"] == "template" and not local_path(home, STYLE).exists():
        style_action = "--template"
    if distill and distill["total"] and distill["done"] == distill["total"] and not data.get("pedagogy_draft"):
        instructions["style"] = (text("guide.read_style_draft"), text("guide.synthesise_style"))
    commands = {
        "materials": [command("next", name)], "cadence": [command("setup", name, "--cadence", m) for m in ("weekly", "topic")],
        "style": [command("pedagogy", name, option) for option in dict.fromkeys((style_action, "--plan", "--portable"))],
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
        return at("pack_new", you, text('guide.i_ll_create_the_pack_in'),
                  commands=[command("new-pack", name, "--language", lang) for lang in ("zh", "en")])

    def cmd(action, *args):
        selector = () if action in ("new-pack", "backup") else ("--pack", selected.path.name)
        return command(action, name, *args, *selector)

    if scope_error:
        return at("pack_scope", text('guide.check_the_scope_file'),
                  text('guide.i_ll_check_the_scope_again'),
                  missing=[words(scope_error, scope_error)], commands=[cmd("next")])
    result = lesson_step(selected, raw, scope, at, cmd, next_number)
    from .usage import source_plan
    result["materials"] = source_plan(data["sources"], cmd("materials", "usage", "--json"))
    if (selected.path.name == ids[-1] and not has_export(selected.path)
            and style_changed(home, data, scope.get("pedagogy_version"))):
        # Keep this opt-in action out of commands the agent can run as the next step.
        result["style_update"] = dict(prompt=text("guide.offer_pack_style"), command=cmd("refresh-style"))
    return result


def render(result, languages):
    current = result["current"]
    marks = {"done": "✓", "current": "→", "stale": "↺", "todo": "·", "skipped": "–", "later": "–"}

    def lines(lang):
        zh = lang == "zh"
        step, n = current["id"], current["n"]
        title = TITLES[step][lang]
        if step in SETUP:
            title = (tr(lang, 'guide.step_8', n=n)) + title
            if step == "style" and result["pedagogy"]["distill"]:
                title += " · " + tr(lang, "guide.distill_count", **result["pedagogy"]["distill"])
        elif step in CYCLE:
            number = result["pack_id"] or "01"
            title = (tr(lang, 'guide.pack', number=number)) + " · " + title
            if result["label"] and result["label"] != f"第 {number} 包":
                title += " · " + result["label"]
        if current["sub"]:
            title += " · " + SUBTITLES[current["sub"]][lang]
        details = [item[lang] for item in result["missing"]]
        if result["changed"]:
            details.append((tr(lang, 'guide.changed')) + ", ".join(result["changed"]))
        output = [
            (tr(lang, 'guide.now')) + title,
            (tr(lang, 'guide.you_do')) + result["you_do"][lang],
            (tr(lang, 'guide.ai_does')) + result["ai_does"][lang],
            (tr(lang, 'guide.missing')) + (" ".join(" ".join(details).splitlines()) or (tr(lang, 'guide.nothing'))),
        ]
        if step == "pack_new":
            mode = result["cadence"]["mode"]
            schedule = {"topic": "按专题", "weekly": "按周"}[mode] if zh else mode
            choices = [result["course"], result["route"], schedule]
            if result["cadence"].get("exam_date"):
                choices.append(result["cadence"]["exam_date"])
            if result["tools"] is not None:
                tools = ", ".join(result["tools"]["choices"]) or (tr(lang, 'guide.none'))
                choices.append((tr(lang, 'guide.tools')) + tools)
            skipped = [SETUP[key][lang] for key in OPTIONAL if result["setup"][key] == "skipped"]
            if skipped:
                choices.append((tr(lang, 'guide.skipped')) + ", ".join(skipped))
            output.append((tr(lang, 'guide.setup_complete')) + " · ".join(choices))
        if result.get("style_update"):
            output.append(result["style_update"]["prompt"][lang])
        if result.get("learning"):
            output.append(suggestion_line(result["learning"]["next"], lang))
        return output

    progress = "  ".join(marks[row["status"]] + " " + TITLES[row["id"]][languages[0]] for row in result["steps"])
    output = [" / ".join(pair) for pair in zip(*(lines(lang) for lang in languages))]
    if current["id"] == "migrate":
        output.extend(result["commands"])
    return "\n".join([*output, progress])


def brief_step(result, lang):
    """Project the same state and step card once, preserving decisions and blockers."""
    from .card import render_card

    step = result["current"]["id"]
    keys = {"schema", "current", "workspace", "workspaces", "course", "pack_id", "label", "commands", "changed", "quick_start",
            "review_first", "preferences", "deferred_candidates", "feedback", "style_update", "pack"}
    if step == "course":
        keys.add("packs")
    if step in ("style", "tools", "materials", "pack_new", "pack_scope", "pack_lesson"):
        keys.update(("route", "cadence", "tools", "pedagogy"))
    if step in ("pack_new", "pack_teach"):
        keys.add("setup")
    row = {k: v for k, v in result.items() if k in keys and v is not None}
    row["missing"] = [message[lang] for message in result["missing"]]
    row["card"] = render_card(result, lang)
    if "teaching_tools" in result:
        row["teaching_tools"] = {k: v[lang] if isinstance(v, dict) else v for k, v in result["teaching_tools"].items()}
    if result.get("deferred"):
        row["deferred"] = result["deferred"]["items"]
    if result.get("learning"):
        row["learning"] = {"next": result["learning"]["next"]}
    if result.get("materials"):
        plan = result["materials"]
        row["materials"] = dict(plan, action=plan["action"][lang])
    if result["current"]["sub"] == "request_reviews":
        row["commands"] = [cmd + " --brief" for cmd in row["commands"]]
    return row


def next_command(root, workspace, as_json, lang, pack_id=None, *, card=False, brief=False):
    result = next_step(root, Path.cwd(), workspace, pack_id=pack_id)
    if brief:
        print(json.dumps(brief_step(result, lang or "zh"), ensure_ascii=False, separators=(",", ":")))
    elif as_json:
        print(json_bytes(result).decode("utf-8"), end="")
    elif card:
        from .card import render_card

        print(render_card(result, lang or "zh"))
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

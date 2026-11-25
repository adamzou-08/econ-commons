"""Inspect and edit the day-to-day settings of a local course."""
from datetime import date, datetime, timezone

from .course import CADENCES, SWITCHES, SettingsError, course_lock, edit_course, is_date, read_course, valid_tool_name
from .i18n import LANGS, tr
from .portable import json_bytes, local_file, local_path, write_atomic
from .tools import DESCRIPTIONS, availability, saved_choices


PREFERENCES = "preferences.md"
LABELS = {
    "cadence": "settings.label_cadence",
    "exam_date": "settings.label_exam_date",
    "language_default": "settings.label_language",
    "tools": "settings.label_tools",
    "learner": "settings.label_learner",
    "animator": "settings.label_animator",
    "style": "settings.label_style",
}
VALUE_LABELS = {
    None: "settings.unset",
    "weekly": "settings.weekly",
    "topic": "settings.topic",
    "on": "settings.on",
    "off": "settings.off",
    "zh": "settings.chinese",
    "en": "settings.english",
    "skip": "settings.skipped_style",
    "confirmed": "settings.confirmed_style",
}


def current_settings(home, course):
    choices = saved_choices(course)
    tools = None if choices is None else choices + [f"other:{name}" for name in course["tools"].get("other", [])]
    return {
        "cadence": course["cadence"].get("mode"),
        "exam_date": course["cadence"].get("exam_date"),
        "language_default": course.get("language_default"),
        "tools": tools,
        "learner": course.get("learner") or ("on" if local_path(home, "learner").is_dir() else "off"),
        "animator": course.get("animator") or ("on" if choices and "manim" in choices else "off"),
        "style": {"skipped": "skip", "done": "confirmed"}.get(course["setup"].get("style")),
    }


def display_value(value, lang):
    if isinstance(value, list):
        return ", ".join(value) if value else tr(lang, "settings.no_tools")
    key = VALUE_LABELS.get(value)
    return tr(lang, key) if key else value


def show_settings(home, as_json, lang):
    _, course = read_course(home)
    values = current_settings(home, course)
    if as_json:
        report = dict(schema=1, course=course["course"], changes=course.get("changes", []), **values)
        print(json_bytes(report).decode("utf-8"), end="")
    else:
        print(tr(lang, "settings.summary", course=course["course"]))
        for key, value in values.items():
            print(tr(lang, "settings.summary_entry", name=tr(lang, LABELS[key]), value=display_value(value, lang)))
    return 0


def parse_tools(value):
    if value == "none":
        return []
    choices, other = set(), set()
    for name in value.split(","):
        name = name.strip()
        if name in DESCRIPTIONS:
            choices.add(name)
        elif name.startswith("other:") and valid_tool_name(name[6:].strip().strip('"')):
            other.add("other:" + name[6:].strip().strip('"'))
        else:
            raise SettingsError("settings.use_tools")
    return sorted(choices) + sorted(other)


def parse_value(key, value):
    if key == "tools":
        return parse_tools(value)
    if key == "exam_date":
        if value == "none":
            return None
        if not is_date(value):
            raise SettingsError("settings.use_exam_date")
        return value
    choices = {
        "cadence": (CADENCES, "settings.use_cadence"),
        "language_default": (LANGS, "settings.use_language"),
        "learner": (SWITCHES, "settings.use_switch"),
        "animator": (SWITCHES, "settings.use_switch"),
        "style": (("skip",), "settings.use_style"),
    }
    allowed, hint = choices[key]
    if value not in allowed:
        raise SettingsError("settings.bad_value", key=key, repair={lang: tr(lang, hint) for lang in LANGS})
    return value


def set_setting(home, key, value):
    if key not in LABELS:
        raise SettingsError("settings.unknown_key", keys=", ".join(LABELS))
    new = parse_value(key, value)
    folder = "learner" if key == "learner" and new == "on" else None
    with edit_course(home, ensure_folder=folder) as course:
        old = current_settings(home, course)[key]
        if key == "cadence":
            course["cadence"]["mode"] = new
        elif key == "exam_date":
            if new is None:
                course["cadence"].pop(key, None)
            else:
                course["cadence"][key] = new
        elif key == "tools":
            choices = [name for name in new if name in DESCRIPTIONS]
            other = [name.removeprefix("other:") for name in new if name not in DESCRIPTIONS]
            present = availability()
            course.setdefault("tools", {}).update(choices=choices, other=other,
                                                  available={name: present[name] for name in choices},
                                                  checked_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
            course["setup"][key] = "done"
        elif key == "style":
            course["setup"][key] = "skipped"
        else:
            course[key] = new
            if key == "learner":
                course["setup"][key] = "done" if new == "on" else "skipped"
        course.setdefault("changes", []).append(dict(key=key, old=old, new=new, date=date.today().isoformat()))


def require_recording(course):
    if course.get("learner") == "off":
        raise SettingsError("settings.learner_disabled")


def read_preferences(home, limit=-1):
    """Read the optional course note, with a character limit for the guide."""
    try:
        if not local_path(home, PREFERENCES).exists():
            return None
        with local_file(home, PREFERENCES).open(encoding="utf-8") as stream:
            return stream.read(limit)
    except (OSError, ValueError) as error:
        raise SettingsError("settings.read_preferences", path=PREFERENCES) from error


def add_note(home, note):
    note = note.strip()
    if not note or note.splitlines() != [note] or "\x00" in note:
        raise SettingsError("settings.use_note")
    with course_lock(home):
        original = read_preferences(home) or ""
        separator = "" if not original or original.endswith("\n") else "\n"
        line = f"- {date.today().isoformat()} · {note}\n"
        write_atomic(local_path(home, PREFERENCES), (original + separator + line).encode("utf-8"))

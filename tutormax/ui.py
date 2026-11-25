"""`tutormax ui`: a plain, self-contained setup panel built from `next --json`. No network; real choices stay in the AI chat."""
import base64
import html
import math
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from string import Template

from .card import actions, title
from .doctor import detect_running_in
from .guide import CYCLE, SETUP, TITLES, next_step
from .i18n import tr
from .portable import write_atomic

PACKAGE = Path(__file__).resolve().parent
PETS = PACKAGE / "assets" / "pets"
TEMPLATES = PACKAGE / "templates"
POSES = ("greet", "thinking", "happy", "asking", "idle")
FOLDERS = dict(materials="inputs", cadence="course.json", tools="course.json", supplements="course.json",
               course="course.json", style="pedagogy", learner="learner")
# Typical upper estimates per step: (minutes, tokens). The gauges place these on a log scale.
COST = dict(environment=(5, 5e3), course=(1, 2e3), materials=(15, 8e4), cadence=(1, 2e3), style=(60, 3e5),
            tools=(15, 5e3), supplements=(10, 8e4), learner=(1, 1e3), pack_new=(2, 2e3), pack_scope=(10, 5e4),
            pack_lesson=(30, 2.5e5), pack_export=(1, 1e3), pack_teach=(45, 3e4), migrate=(1, 1e3))


@lru_cache(maxsize=None)
def template(name):
    return Template((TEMPLATES / name).read_text(encoding="utf-8"))


def level(minutes_or_tokens, low, high):
    value = max(min(minutes_or_tokens, high), low)
    return math.log(value / low) / math.log(high / low)


def gauge(gid, fill, name, value, lang):
    """A fuel-gauge dial: the needle sits between low (left) and high (right)."""
    angle = -90 + 180 * fill
    return template("gauge.html").substitute(
        gid=gid, angle=f"{angle:.1f}", name=esc(name), value=esc(value),
        low=esc(tr(lang, "ui.gauge_low")), high=esc(tr(lang, "ui.gauge_high")),
    )


def esc(value):
    return html.escape(str(value), quote=True)


def agent():
    running = detect_running_in()
    return "gpt" if running == "codex" else "claude", running


def pose_for(result):
    current = result["current"]
    if current["id"] in ("environment", "course") and not any(row["status"] == "done" for row in result["steps"][1:]):
        return "greet"
    if current["id"] == "pack_lesson" and current["sub"] in ("write_lesson", "request_reviews"):
        return "thinking"
    return "asking"


def step_cards(rows, lang):
    cards = []
    for row in rows:
        status = row["status"] if row["status"] in ("done", "current", "skipped", "stale") else "todo"
        step = row["id"]
        cards.append(template("step.html").substitute(
            status=status, number=row["n"], chip=esc(tr(lang, "ui.chip_" + status)),
            title=esc(TITLES[step][lang]), description=esc(tr(lang, "ui.step." + step + ".what")),
        ))
    return "".join(cards)


def page(result, lang, pose=None):
    who, running = agent()
    pose = pose if pose in POSES else pose_for(result)
    image = base64.b64encode((PETS / f"{who}-{pose}.webp").read_bytes()).decode("ascii")
    step = result["current"]["id"]
    tool = {"claude": "Claude Code", "codex": "Codex"}.get(running)
    answer = tr(lang, "ui.answer_in", tool=tool) if tool else tr(lang, "ui.answer_any")
    setup_rows = [row for row in result["steps"] if row["id"] in SETUP]
    cycle_rows = [row for row in result["steps"] if row["id"] in CYCLE]
    skipped = [row for row in setup_rows if row["status"] == "skipped"]
    later = "".join(template("later-item.html").substitute(
        title=esc(TITLES[row["id"]][lang]), action=esc(tr(lang, "ui.later_item", n=row["n"])),
    ) for row in skipped)
    if not later:
        later = template("later-empty.html").substitute(message=esc(tr(lang, "ui.later_none")))

    pack = result["pack_id"] or "01"
    cycle = ""
    if cycle_rows:
        cycle = template("cycle.html").substitute(
            title=esc(tr(lang, "ui.cycle", pack=pack)), steps=step_cards(cycle_rows, lang),
        )
    target = "packs" if step in CYCLE else FOLDERS.get(step)
    tree_classes = {
        field + "_class": "hi" if name == target else ""
        for field, name in (("inputs", "inputs"), ("pedagogy", "pedagogy"), ("course", "course.json"),
                            ("learner", "learner"), ("packs", "packs"))
    }
    time, tokens = COST[step]
    gauges = (
        gauge("g-time", level(time, 1, 60), tr(lang, "ui.gauge_time"), tr(lang, "ui.step." + step + ".time"), lang)
        + gauge("g-tokens", level(tokens, 1e3, 3e5), tr(lang, "ui.gauge_tokens"), tr(lang, "ui.step." + step + ".tokens"), lang)
    )
    return template("panel.html").substitute(
        language="en" if lang == "en" else "zh-CN",
        css=(TEMPLATES / "panel.css").read_text(encoding="utf-8"),
        agent=who, image=image, title=esc(title(result, lang)), answer=esc(answer),
        page_title=esc(tr(lang, "ui.page_title")), eyebrow=esc(tr(lang, "ui.eyebrow", course=result["course"] or "Max")),
        you_do=esc(result["you_do"][lang]), ai_does=esc(result["ai_does"][lang]), ask_ai=esc(tr(lang, "ui.ask_ai")),
        route_title=esc(tr(lang, "ui.route")), setup_steps=step_cards(setup_rows, lang), cycle=cycle,
        this_step=esc(tr(lang, "ui.this_step", name=TITLES[step][lang])),
        why=esc(tr(lang, "ui.step." + step + ".why")),
        you_do_title=esc(tr(lang, "ui.you_do")), ai_does_title=esc(tr(lang, "ui.ai_does")),
        actions="".join(template("action.html").substitute(action=esc(item)) for item in actions(result, lang)),
        gauges=gauges, estimate=esc(tr(lang, "ui.estimate")),
        files_title=esc(tr(lang, "ui.files")), local_only=esc(tr(lang, "ui.local_only")), pack_number=esc(pack),
        syllabus_note=esc(tr(lang, "ui.tree_syllabus")), slides_note=esc(tr(lang, "ui.tree_slides")),
        references_note=esc(tr(lang, "ui.tree_references")), pedagogy_note=esc(tr(lang, "ui.tree_pedagogy")),
        course_note=esc(tr(lang, "ui.tree_course")), learner_note=esc(tr(lang, "ui.tree_learner")),
        packs_note=esc(tr(lang, "ui.tree_packs")), **tree_classes,
        later_title=esc(tr(lang, "ui.later")), later=later, credit=esc(tr(lang, "ui.credit")),
    )


def open_file(path):
    try:
        if os.name == "nt":
            os.startfile(str(path))  # noqa: S606 - opening the learner's own local file
        else:
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", str(path)],
                           check=False, timeout=10, capture_output=True)
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def ui_command(root, workspace, lang, pose=None, open_it=False):
    result = next_step(root, Path.cwd(), workspace)
    lang = "en" if lang == "en" else "zh"
    home = Path(result["workspace"]) if result.get("workspace") else root / "local"
    home.mkdir(exist_ok=True)
    path = home / "setup-panel.html"
    write_atomic(path, page(result, lang, pose).encode("utf-8"))
    print(tr(lang, "ui.written", path=path))
    if open_it:
        open_file(path)
    return 0

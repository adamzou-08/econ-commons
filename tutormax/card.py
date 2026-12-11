"""Render the step card the AI pastes into the chat, from the steps `next` derives."""
from .guide import CYCLE, SETUP, TITLES
from .i18n import tr


OPTIONS = {
    "course": "card.options_course",
    "cadence": "card.options_cadence",
    "style": "card.options_style",
    "tools": "card.options_tools",
    "supplements": "card.options_supplements",
    "learner": "card.options_learner",
    "pack_new": "card.options_pack_new",
}


def title(result, lang):
    current = result["current"]
    step = current["id"]
    name = TITLES[step][lang]
    if step in SETUP:
        return tr(lang, "ui.title_setup", n=current["n"], name=name)
    if step in CYCLE:
        return tr(lang, "ui.title_pack", pack=result["pack_id"] or "01", name=name)
    return name


def actions(result, lang):
    """Only what the learner does; the AI's checklist (`missing`) stays in the JSON."""
    if result["current"]["id"] == "materials":
        return [tr(lang, "card.need_syllabus"), tr(lang, "card.need_slides"), tr(lang, "card.need_references")]
    return [" ".join(result["you_do"][lang].splitlines())]


def hint(result, lang):
    """A last plain line for steps where the learner hands over files."""
    return tr(lang, "card.drag_hint") if result["current"]["id"] == "materials" else ""


def render_card(result, lang):
    current = result["current"]
    step = current["id"]
    if step == "course" and not (result["workspace"] or result.get("workspaces")):
        return "\n".join([tr(lang, "quick.welcome"), tr(lang, "quick.explain"),
                          tr(lang, "card.options", options=tr(lang, "card.options_course"))])
    if step == "materials" and result.get("quick_start"):
        return "\n".join([tr(lang, "quick.syllabus"), tr(lang, "quick.optional")])
    heading = title(result, lang)
    total = len(SETUP) if step in SETUP else len(CYCLE) if step in CYCLE else 0
    if total:
        previous = current["n"] - 1
        heading += "  " + "■" * previous + "□" * (total - previous)
    lines = [heading, tr(lang, "ui.step." + step + ".why"), tr(lang, "ui.you_do")]
    lines.extend(f"{number}. {action}" for number, action in enumerate(actions(result, lang), 1))
    if hint(result, lang):
        lines.append(hint(result, lang))
    lines.append(tr(lang, "card.ai_does", action=result["ai_does"][lang]))
    if result.get("style_update"):
        lines.append(result["style_update"]["prompt"][lang])
    deferred = result.get("deferred")
    if deferred:
        lines.extend((deferred["summary"][lang], deferred["acknowledgement"][lang]))
    if step == "pack_teach" and result.get("quick_start") and result["pack_id"] == "01":
        lines.append(tr(lang, "quick.later"))
    key = OPTIONS.get(step)
    if key and (step != "course" or not (result["workspace"] or result.get("workspaces"))):
        lines.append(tr(lang, "card.options", options=tr(lang, key)))
    return "\n".join(lines)

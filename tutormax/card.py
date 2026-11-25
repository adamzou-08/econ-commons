"""Render a chat card from the same derived steps as the setup panel."""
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
    items = [result["you_do"], *result["missing"]]
    return list(dict.fromkeys(" ".join(item[lang].splitlines()) for item in items))[:3]


def render_card(result, lang):
    current = result["current"]
    step = current["id"]
    heading = title(result, lang)
    total = len(SETUP) if step in SETUP else len(CYCLE) if step in CYCLE else 0
    if total:
        previous = current["n"] - 1
        heading += "  " + "■" * previous + "□" * (total - previous)
    lines = [heading, tr(lang, "ui.step." + step + ".why"), tr(lang, "ui.you_do")]
    lines.extend(f"{number}. {action}" for number, action in enumerate(actions(result, lang), 1))
    lines.append(tr(lang, "card.ai_does", action=result["ai_does"][lang]))
    key = OPTIONS.get(step)
    if key and (step != "course" or not (result["workspace"] or result.get("workspaces"))):
        lines.append(tr(lang, "card.options", options=tr(lang, key)))
    return "\n".join(lines)

"""`tutormax ui`: a plain, self-contained setup panel built from `next --json`. No network; real choices stay in the AI chat."""
import base64
import html
import math
import os
import subprocess
import sys
from pathlib import Path

from .doctor import detect_running_in
from .guide import CYCLE, SETUP, TITLES, next_step
from .i18n import tr
from .portable import write_atomic

PETS = Path(__file__).resolve().parent / "assets" / "pets"
POSES = ("greet", "thinking", "happy", "asking", "idle")
FOLDERS = dict(materials="inputs", cadence="course.json", tools="course.json", supplements="course.json",
               course="course.json", style="pedagogy", learner="learner")
# Typical upper estimates per step: (minutes, tokens). The gauges place these on a log scale.
COST = dict(environment=(5, 5e3), course=(1, 2e3), materials=(15, 8e4), cadence=(1, 2e3), style=(60, 3e5),
            tools=(15, 5e3), supplements=(10, 8e4), learner=(1, 1e3), pack_new=(2, 2e3), pack_scope=(10, 5e4),
            pack_lesson=(30, 2.5e5), pack_export=(1, 1e3), pack_teach=(45, 3e4), migrate=(1, 1e3))
CSS = """
:root{--bg:#F5F5F7;--card:#FFFFFF;--ink:#1D1D1F;--ink-2:#424245;--ink-3:#6E6E73;--line:#E8E8ED;
--ok:#159A62;--ok-soft:#E4F7EE;--warn:#9A5800;--warn-soft:#FDF0D9;--mute:#6E6E73;--mute-soft:#EFEFF2;
--who:#D4692F;--who-ink:#A44E1E;--who-1:#FFF3EA;--who-2:#FFE1CC;--shadow:0 1px 2px rgba(0,0,0,.04),0 10px 30px rgba(0,0,0,.07);
--f:-apple-system,BlinkMacSystemFont,"SF Pro Text","PingFang SC","Hiragino Sans GB","Helvetica Neue","Segoe UI","Microsoft YaHei",Roboto,sans-serif;
--mono:"SF Mono",ui-monospace,Menlo,Consolas,monospace}
@media (prefers-color-scheme:dark){:root{--bg:#000;--card:#1C1C1E;--ink:#F5F5F7;--ink-2:#D2D2D7;--ink-3:#98989D;--line:#2A2A2D;
--ok:#4FD39A;--ok-soft:#0F2A1E;--warn:#F0B35A;--warn-soft:#352610;--mute:#A1A1A6;--mute-soft:#232325;
--who:#F19A63;--who-ink:#F7B98F;--who-1:#2B1A10;--who-2:#3D2416;--shadow:0 1px 2px rgba(0,0,0,.4),0 10px 30px rgba(0,0,0,.35);color-scheme:dark}}
body.gpt{--who:#4E6FB8;--who-ink:#34508F;--who-1:#EEF3FD;--who-2:#DCE6FA}
@media (prefers-color-scheme:dark){body.gpt{--who:#8FAEF2;--who-ink:#B7CCF7;--who-1:#141C2E;--who-2:#1D2945}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--f);-webkit-font-smoothing:antialiased}
.wrap{max-width:1000px;margin:0 auto;padding:24px max(16px,env(safe-area-inset-left,0px)) 48px;display:grid;gap:16px}
h1,h2,h3{margin:0;font-weight:600;letter-spacing:-.015em;text-wrap:balance}
h1{font-size:clamp(24px,3.4vw,32px)} h2{font-size:17px} p{margin:0}
.eyebrow{font-size:13px;font-weight:600;color:var(--ink-3)}
header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:end;gap:10px}
.who{font-size:13px;padding:4px 12px;border-radius:980px;background:var(--who-1);color:var(--who-ink);font-weight:600}
.card{background:var(--card);border-radius:20px;box-shadow:var(--shadow);padding:18px;min-width:0}
.guide{display:flex;gap:16px;align-items:flex-end}
.pet{flex:none;width:110px;height:126px;object-fit:contain;object-position:50% 100%}
.say{background:var(--card);border:2px solid var(--who-2);border-radius:18px;padding:12px 14px;min-width:0}
.say b{display:block;color:var(--who-ink);font-size:13px;margin-bottom:2px}
.say .hint{margin-top:6px;font-size:13px;color:var(--ink-3)}
.route{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.route.cycle{grid-template-columns:repeat(5,minmax(0,1fr))}
.step{border-radius:14px;padding:10px 12px;background:var(--card);border:1.5px solid var(--line);min-width:0}
.step .n{font:600 12px var(--mono);color:var(--ink-3)}
.step h3{font-size:15px;margin:2px 0 4px}
.chip{display:inline-block;font-size:12px;font-weight:600;padding:1px 8px;border-radius:980px}
.done .chip{background:var(--ok-soft);color:var(--ok)}
.current{border-color:var(--who);box-shadow:0 0 0 3px var(--who-1)}
.current .chip,.stale .chip{background:var(--who);color:#fff}
.skipped .chip{background:var(--warn-soft);color:var(--warn)}
.todo .chip{background:var(--mute-soft);color:var(--mute)}
.grid2{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:16px}
ul,ol{margin:4px 0 0;padding-left:1.2em}
.gauges{display:flex;flex-wrap:wrap;gap:14px;margin-top:12px}
.gauge{display:grid;justify-items:center;gap:2px;background:var(--bg);border-radius:14px;padding:8px 12px 10px;min-width:150px}
.gauge svg{width:132px;height:78px;overflow:visible}
.gauge .v{font-size:13px;color:var(--ink-2);text-align:center}
.gauge .k{font-size:12px;font-weight:600;color:var(--ink-3)}
.tree{font:13px/1.75 var(--mono);margin:8px 0 0;padding:10px 12px;background:var(--bg);border-radius:12px;overflow-x:auto;white-space:pre}
.tree .hi{background:var(--who-1);color:var(--who-ink);border-radius:5px;padding:0 4px}
.tree .c{color:var(--ink-3);font-family:var(--f)}
.later div{background:var(--warn-soft);border-radius:12px;padding:8px 12px;margin-top:8px;font-size:14px}
.note{font-size:12.5px;color:var(--ink-3)}
@media (max-width:820px){.grid2{grid-template-columns:1fr}.route,.route.cycle{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:520px){.guide{flex-direction:column;align-items:flex-start}.pet{width:88px;height:100px}}
"""


def level(minutes_or_tokens, low, high):
    value = max(min(minutes_or_tokens, high), low)
    return math.log(value / low) / math.log(high / low)


def gauge(gid, fill, name, value, lang):
    """A fuel-gauge dial: the needle sits between low (left) and high (right)."""
    angle = -90 + 180 * fill
    return (f'<div class="gauge"><span class="k">{esc(name)}</span>'
            f'<svg viewBox="0 0 132 78" role="img" aria-label="{esc(name)} {esc(value)}">'
            f'<defs><linearGradient id="{gid}" x1="0" x2="1"><stop offset="0" style="stop-color:var(--ok)"/>'
            f'<stop offset=".55" style="stop-color:var(--warn)"/><stop offset="1" style="stop-color:var(--who)"/></linearGradient></defs>'
            f'<path d="M 14 66 A 52 52 0 0 1 118 66" fill="none" stroke="var(--line)" stroke-width="12" stroke-linecap="round"/>'
            f'<path d="M 14 66 A 52 52 0 0 1 118 66" fill="none" stroke="url(#{gid})" stroke-width="8" stroke-linecap="round"/>'
            f'<g transform="rotate({angle:.1f} 66 66)"><line x1="66" y1="66" x2="66" y2="24" stroke="var(--ink)" stroke-width="3" stroke-linecap="round"/></g>'
            f'<circle cx="66" cy="66" r="5" fill="var(--ink)"/>'
            f'<text x="8" y="78" font-size="11" fill="var(--ink-3)">{esc(tr(lang, "ui.gauge_low"))}</text>'
            f'<text x="124" y="78" font-size="11" fill="var(--ink-3)" text-anchor="end">{esc(tr(lang, "ui.gauge_high"))}</text>'
            f'</svg><span class="v">{esc(value)}</span></div>')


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


def title(result, lang):
    current = result["current"]
    name = TITLES[current["id"]][lang]
    if current["id"] in SETUP:
        return tr(lang, "ui.title_setup", n=current["n"], name=name)
    if current["id"] in CYCLE:
        return tr(lang, "ui.title_pack", pack=result.get("pack_id") or "01", name=name)
    return name


def step_cards(rows, lang):
    cards = []
    for row in rows:
        status = row["status"] if row["status"] in ("done", "current", "skipped", "stale") else "todo"
        cards.append(f'<div class="step {status}"><span class="n">{row["n"]}</span> '
                     f'<span class="chip">{esc(tr(lang, "ui.chip_" + status))}</span>'
                     f'<h3>{esc(TITLES[row["id"]][lang])}</h3>'
                     f'<p class="note">{esc(tr(lang, "ui.step." + row["id"] + ".what"))}</p></div>')
    return "".join(cards)


def tree(result, lang):
    current = result["current"]["id"]
    target = "packs" if current in CYCLE else FOLDERS.get(current)
    pack = result.get("pack_id") or "01"
    rows = [("inputs/", "inputs", ""), ("├─ syllabus/", "inputs", "ui.tree_syllabus"),
            ("├─ slides/", "inputs", "ui.tree_slides"), ("└─ references/", "inputs", "ui.tree_references"),
            ("pedagogy/", "pedagogy", "ui.tree_pedagogy"), ("course.json", "course.json", "ui.tree_course"),
            ("learner/", "learner", "ui.tree_learner"), (f"packs/{pack}/", "packs", "ui.tree_packs")]
    lines = []
    for label, group, note in rows:
        shown = f'<span class="hi">{esc(label)}</span>' if group == target and not label.startswith(("├", "└")) else esc(label)
        comment = f'  <span class="c">{esc(tr(lang, note))}</span>' if note else ""
        lines.append(("   " if label.startswith(("├", "└")) else "") + shown + comment)
    return "\n".join(lines)


def page(result, lang, pose=None):
    who, running = agent()
    pose = pose if pose in POSES else pose_for(result)
    image = base64.b64encode((PETS / f"{who}-{pose}.webp").read_bytes()).decode("ascii")
    current = result["current"]
    tool = {"claude": "Claude Code", "codex": "Codex"}.get(running)
    answer = tr(lang, "ui.answer_in", tool=tool) if tool else tr(lang, "ui.answer_any")
    todo = [result["you_do"][lang], *(item[lang] for item in result["missing"])][:3]
    you = "".join(f"<li>{esc(item)}</li>" for item in dict.fromkeys(todo))
    setup_rows = [row for row in result["steps"] if row["id"] in SETUP]
    cycle_rows = [row for row in result["steps"] if row["id"] in CYCLE]
    later = [row for row in setup_rows if row["status"] == "skipped"]
    later_html = "".join(f'<div>{esc(TITLES[row["id"]][lang])} · {esc(tr(lang, "ui.later_item", n=row["n"]))}</div>'
                         for row in later) or f'<p class="note">{esc(tr(lang, "ui.later_none"))}</p>'
    sid = current["id"]
    course = result.get("course") or "Max"
    parts = [
        f'<!doctype html><html lang="{"en" if lang == "en" else "zh-CN"}"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
        f"<title>{esc(tr(lang, 'ui.page_title'))}</title><style>{CSS}</style></head>",
        f'<body class="{who}"><div class="wrap">',
        f'<header><div><div class="eyebrow">{esc(tr(lang, "ui.eyebrow", course=course))}</div>'
        f'<h1>{esc(title(result, lang))}</h1></div><span class="who">{esc(answer)}</span></header>',
        f'<section class="card guide"><img class="pet" alt="" src="data:image/webp;base64,{image}">'
        f'<div class="say"><b>{esc(title(result, lang))}</b><p>{esc(result["you_do"][lang])} {esc(result["ai_does"][lang])}</p>'
        f'<p class="hint">{esc(tr(lang, "ui.ask_ai"))}</p></div></section>',
        f'<section><h2 style="margin-bottom:8px">{esc(tr(lang, "ui.route"))}</h2><div class="route">{step_cards(setup_rows, lang)}</div></section>',
    ]
    if cycle_rows:
        parts.append(f'<section><h2 style="margin-bottom:8px">{esc(tr(lang, "ui.cycle", pack=result.get("pack_id") or "01"))}</h2>'
                     f'<div class="route cycle">{step_cards(cycle_rows, lang)}</div></section>')
    parts += [
        f'<div class="grid2"><section class="card"><h2>{esc(tr(lang, "ui.this_step", name=TITLES[sid][lang]))}</h2>'
        f'<p style="margin-top:6px;color:var(--ink-2)">{esc(tr(lang, "ui.step." + sid + ".why"))}</p>'
        f'<p style="margin-top:10px"><b>{esc(tr(lang, "ui.you_do"))}</b></p><ol>{you}</ol>'
        f'<p style="margin-top:8px"><b>{esc(tr(lang, "ui.ai_does"))}</b></p><ul><li>{esc(result["ai_does"][lang])}</li></ul>'
        '<div class="gauges">'
        + gauge("g-time", level(COST[sid][0], 1, 60), tr(lang, "ui.gauge_time"), tr(lang, "ui.step." + sid + ".time"), lang)
        + gauge("g-tokens", level(COST[sid][1], 1e3, 3e5), tr(lang, "ui.gauge_tokens"), tr(lang, "ui.step." + sid + ".tokens"), lang)
        + f'</div><p class="note" style="margin-top:6px">{esc(tr(lang, "ui.estimate"))}</p></section>',
        f'<section class="card"><h2>{esc(tr(lang, "ui.files"))}</h2><div class="tree">{tree(result, lang)}</div>'
        f'<p class="note" style="margin-top:8px">{esc(tr(lang, "ui.local_only"))}</p></section></div>',
        f'<section class="card later"><h2>{esc(tr(lang, "ui.later"))}</h2>{later_html}</section>',
        f'<p class="note">{esc(tr(lang, "ui.credit"))}</p></div></body></html>\n',
    ]
    return "".join(parts)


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

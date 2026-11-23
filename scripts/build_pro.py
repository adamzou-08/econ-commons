"""Build the two Pro kits and a static fragment compatible with the study hub."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__" and not __package__:
    # Direct script execution starts with scripts/ on the import path.
    sys.path.insert(0, str(ROOT))

from tutormax.portable import digest, json_bytes, local_file, write_atomic, zip_bytes

COURSES = ("econ0010", "econ0005")
LANGS = ("zh", "en")
PRO_DEMO_VERSION = "0.1.0-demo.1"


def select_catalogue(hub):
    """Project only already public navigation fields from the two explicit files."""
    selected = {}
    for cid in COURSES:
        course = json.loads(local_file(hub, f"courses/{cid}/course.json").read_bytes())
        selected[cid] = {
            "code": course["code"], "short": course["short"], "title": course["en"],
            "topics": [{key: t[key] for key in ("slug", "zh", "en")} for t in course["topics"]],
        }
    return selected


def instructions(course):
    code, title = course["code"], course["title"]
    return {
        "zh": f"担任 {code} · {title} 的助教。先问语言、周次和目标，盘点可读资料，用课程说明核定范围。把应试方法与直觉配对。一次问一个问题，等我回答。把缺页、条件冲突和未核事项列出。结束时留续课记录。",
        "en": f"Tutor me in {code} · {title}. Ask for my language, week and goals. Inventory readable materials and apply the course source rule. Pair exam method with intuition. Ask one question, wait, and leave a checkpoint. Identify missing pages, conflicting conditions and open questions.",
    }


def prep_prompt(cid):
    rule = (ROOT / "pro" / "courses" / f"{cid}.md").read_text(encoding="utf-8").splitlines()
    prompts = (ROOT / "pro/common/prepare.md").read_text(encoding="utf-8").strip().split("\n\n")
    return {
        "zh": ["请准备 {code} 第 {n} 周，讲解语言为 {lang}。",
               next(line.removeprefix("**定位** ") for line in rule if line.startswith("**定位** ")), prompts[1]],
        "en": ["Prepare {code} Week {n} in {lang}.",
               next(line.removeprefix("**Scope** ") for line in rule if line.startswith("**Scope** ")), prompts[2]],
    }


def kit_items(cid, course):
    directory = ROOT / "pro"
    setup = instructions(course)
    intro = {
        "zh": "在 Claude 或 ChatGPT 新建 Project，粘贴 01 的文字。上传本包 02–08 的文件和你愿意使用的本周材料。发送 03 备课，确认范围，另开聊天依次用 04 和 05 审阅，回主聊天说「开始上课」。首次试用也可把 07 的原创例子当作自定目标。语言可选。此版本提供示例章节和公式。",
        "en": "Create a Claude or ChatGPT Project. Paste file 01 as project instructions. Upload files 02–08 and the study materials you choose to use. Send 03, agree the scope, then use 04 and 05 in separate review chats. Return and say “start teaching”. For a first trial, use the original example in 07 as a personal goal. Pick your teaching language. This demo includes a sample chapter and formula sheet.",
    }
    # local asset, Chinese and English ZIP names, display labels, kind, language, bytes
    rows = []
    for lang in LANGS:
        suffix = "-en" if lang == "en" else ""
        rows.append((f"readme{suffix}.md", "00_先读我.md", "00_README.md", "先读我", "Start here", "readme", lang,
                     (f"# {course['code']} Pro\n\n{intro[lang]}\n").encode()))
        rows.append((f"instructions{suffix}.txt", "01_项目指令.txt", "01_project-instructions.txt", "项目指令", "Project instructions", "instructions", lang,
                     (setup[lang] + "\n").encode()))

    def add(relative, asset, zh_name, en_name, zh, en, kind):
        content = local_file(directory, relative).read_bytes()
        rows.append((asset, zh_name, en_name, zh, en, kind, "both", content))

    add("common/workflow.md", "workflow.md", "02_WORKFLOW.md", "02_WORKFLOW.md", "授课流程", "Teaching workflow", "doc")
    add("common/prepare.md", "prepare.md", "03_备课.md", "03_prepare.md", "备课", "Prepare", "prompt")
    add("common/coverage.md", "coverage.md", "04_范围核对.md", "04_coverage.md", "范围核对", "Coverage check", "prompt")
    add("common/correctness.md", "correctness.md", "05_正确性复查.md", "05_correctness.md", "正确性复查", "Correctness check", "prompt")
    add("common/method.md", "method.md", "06_教学方法.md", "06_teaching-method.md", "教学方法", "Teaching method", "method")
    add(f"courses/{cid}.md", "course-note.md", "07_课程说明与原创例子.md", "07_course-note.md", "课程说明与原创例子", "Course rule and original note", "note")
    add(f"courses/{cid}-formulas.md", "formulas.md", "08_公式示例.md", "08_formulas.md", "3 条公式示例", "3 sample formulas", "formulas")
    lines = [f"# {course['code']} · 导航 / Topic navigation", "", "实际周次以本次资料为准。 Verify weekly scope against the supplied materials.", ""]
    lines.extend(f"- {t['zh']} · {t['en']}" for t in course["topics"])
    rows.append(("topics.md", "08_主题导航.md", "08_topics.md", "主题导航", "Topic navigation", "index", "both",
                 ("\n".join(lines) + "\n").encode()))
    return rows


def build(out):
    courses = json.loads((ROOT / "pro" / "catalogue.json").read_bytes())
    fragment = {"starter": {}, "docs": {}, "courses": {}}
    release = {"version": PRO_DEMO_VERSION, "kits": [], "max": {
        "status": "local-demo", "entry": "CLAUDE.md", "repo_url": None, "release_tag": None,
        "roles": ["coverage-check", "math-check"],
    }}
    for cid in COURSES:
        course = courses[cid]
        fragment["courses"][cid] = {"instructions": instructions(course), "prep_prompt": prep_prompt(cid)}
        entries, files = [], {}
        for asset, name, name_en, zh, en, kind, lang, data in kit_items(cid, course):
            path = f"f/starter/{cid}/migration-demo/{asset}"
            write_atomic(out / "site" / path, data)
            entry = dict(path=path, name=name, name_en=name_en, zh=zh, en=en, kind=kind, lang=lang, size=len(data))
            entries.append(entry)
            files[path] = data
            if asset.endswith(".md"):
                reader_id = {"doc": "workflow", "note": "demo-note", "method": "demo-method"}.get(kind, asset[:-3])
                fragment["docs"][f"{course['short']}-{reader_id}"] = {k: entry[k] for k in ("path", "zh", "en", "name", "name_en")}
        fragment["starter"][cid] = entries
        for lang in LANGS:
            folder = course["code"] + (" 前置资料包" if lang == "zh" else " starter kit")
            names = "name" if lang == "zh" else "name_en"
            members = {f"{folder}/{item[names]}": files[item["path"]] for item in entries if item["lang"] in ("both", lang)}
            data = zip_bytes(members)
            path = f"kits/pro-{cid}-{lang}.zip"
            write_atomic(out / path, data)
            release["kits"].append(dict(course=cid, lang=lang, path=path, size=len(data), sha256=digest(data)))
    write_atomic(out / "site" / "catalogue-fragment.json", json_bytes(fragment))
    write_atomic(out / "release.json", json_bytes(release))
    return release


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-hub", type=Path, help="compare the snapshot with an existing study-hub directory (read only)")
    parser.add_argument("--out", type=Path, default=ROOT / "build")
    args = parser.parse_args()
    if args.check_hub:
        frozen = json.loads((ROOT / "pro" / "catalogue.json").read_bytes())
        if select_catalogue(args.check_hub) != frozen:
            parser.exit(1, "Course metadata changed; review the named fields before updating pro/catalogue.json.\n")
        print("Verified both courses against the study-hub registry.")
        return
    for kit in build(args.out)["kits"]:
        print(f"{kit['path']}  {kit['sha256']}")


if __name__ == "__main__":
    main()

"""Build the Pro resource kits and study-hub metadata from pro/kit.json."""
import argparse
from datetime import datetime, timedelta
from html import unescape
from html.parser import HTMLParser
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_STORED, BadZipFile, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__" and not __package__:
    # Direct script execution starts with scripts/ on the import path.
    sys.path.insert(0, str(ROOT))

from scripts.privacy_check import file_problems, load_allow, text_problems
from tutormax.portable import digest, json_bytes, local_file, write_atomic

COURSES = ("econ0010", "econ0005")
LANGS = ("zh", "en")
MANIFEST = "manifest.json"
NUMBER = r"(?:0|[1-9][0-9]*)"
PRERELEASE_ID = rf"(?:{NUMBER}|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
SEMVER = re.compile(
    rf"{NUMBER}\.{NUMBER}\.{NUMBER}(?:-{PRERELEASE_ID}(?:\.{PRERELEASE_ID})*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_LITERAL = re.compile(
    r"(?<![\\`])(`+)(?!`)(?:(?!\n[ \t]*\n).)*?(?<!`)\1(?!`)|<!--.*?(?:-->|$)",
    re.DOTALL,
)
BRACKETS = re.compile(r"\\[!-\/:-@\[-`{-~]|[\[\]]|\n[ \t]*\n")
WHITESPACE = re.compile(r"\s*")
REFERENCE = re.compile(
    r"^(?: {0,3}>[ \t]?)* {0,3}\[(?!\^)(?:\\.|[^\]\\\n])+\]:[ \t]*(?:\n(?: {0,3}>[ \t]?)*[ \t]*)?",
    re.MULTILINE,
)
ANGLE_TARGET = re.compile(r"<((?:\\.|[^<>\\\n])*)>")
INLINE_END = re.compile(r"""(?:\s+(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\((?:\\.|[^)\\])*\)))?\s*\)""")
ESCAPE = re.compile(r"\\([!-\/:-@\[-`{-~])")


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


def readme(course, lang):
    amet = course["code"] == "ECON0010"
    weekly = {"zh": "Frank notes（PDF；只有 notebook 时用 .nb）" if amet else "lecture slides ",
              "en": "Frank's notes (PDF, or the .nb if that is all there is)" if amet else "lecture slides"}
    own = {"zh": "Moodle 课程页（含每周目标）、syllabus" + ("、AMET.pdf" if amet else ""),
           "en": "the Moodle course page (with the weekly goals), the syllabus" + (" and AMET.pdf" if amet else "")}
    steps = {
        "zh": (
            "这个包只需要下载一次，用来配置备课用的 Project。配好以后，每周把课件拖进 Project 的新对话，AI 问一句讲解语言，"
            "就会交给你一个课程包 ZIP；再拿这个 ZIP 去另一个新对话上课。\n\n"
            "## 配置（一次）\n\n"
            "1. 解压 ZIP。在 ChatGPT 或 Claude 新建一个 Project，把 `01_项目指令.txt` 的内容粘贴到项目指令（Instructions）。\n"
            "2. 把这些文件传进 Project：`02_备课流程.md`、`03_打包工具.md`、`09_公式表`、`11_TEACHING_SKILL.md`、`12_示范对话.md`、`13_教学风格测试.md`。"
            "想让 AI 记住你会什么、常卡在哪，再传填了几行的 `14_我的情况.md`。\n"
            f"3. 再传你自己从 Moodle 下载的资料：{own['zh']}。以后收到 Tutorial Sheet、Problem Set，也陆续传进来。\n\n"
            "## 每周备课\n\n"
            f"4. 在 Project 里新开一个对话，把本周的 {weekly['zh']}拖进去，有 Tutorial Sheet 或 Problem Set 一起拖，不用写字。"
            "AI 先问一句讲解语言，然后交给你一个课程包 ZIP。如果本周的主要内容在文件里找不到，它会停下来告诉你缺哪份文件。\n\n"
            "## 上课\n\n"
            "5. 另开一个新对话（在不在 Project 里都行），上传 ZIP，打开里面的 `START.md`，把开课指令粘进去。\n"
        ),
        "en": (
            "Download this kit once to set up a Project for preparing lessons. After that, each week you drop the course files into a new chat in the Project; "
            "the AI asks which teaching language you want and gives you a lesson-pack ZIP. You then take the ZIP to another new chat for the lesson.\n\n"
            "## Set up (once)\n\n"
            "1. Extract the ZIP. Create a Project in ChatGPT or Claude and paste `01_project-instructions.txt` into its instructions.\n"
            "2. Add these files to the Project: `02_prepare.md`, `03_pack-tool.md`, the `09_formula-sheet`, `11_TEACHING_SKILL.md`, `12_example-dialogues.md` and `13_teaching-style-tests.md`. "
            "If you want the AI to remember what you know and where you get stuck, also add `14_my-profile.md` with a few lines filled in.\n"
            f"3. Also add {own['en']}, downloaded by you from Moodle. Add Tutorial Sheets and Problem Sets as you get them.\n\n"
            "## Each week\n\n"
            f"4. Open a new chat in the Project and drop in this week's {weekly['en']}, plus any Tutorial Sheet or Problem Set. You don't need to type anything. "
            "The AI asks which teaching language you want, then gives you a lesson-pack ZIP. If this week's main content is missing from the files, it stops and tells you which file is missing.\n\n"
            "## The lesson\n\n"
            "5. Open another new chat (inside the Project or not), upload the ZIP, open `START.md` inside it and paste the start prompt.\n"
        ),
    }
    contents = {
        "zh": (
            "## 包里有什么\n\n"
            "- `01_项目指令.txt`：粘贴到 Project instructions。\n"
            "- `02_备课流程.md`：每周从课件到课程包 ZIP 的流程，备课的 AI 照着做。\n"
            "- `03_打包工具.md`：一个小工具，用来组装 ZIP、把 notebook 转成文字、切出 AMET 对应页。备课的 AI 会自己运行它。\n"
            "- `04_范围核对.md`、`05_正确性复查.md`：可选，想再查一遍时在新对话里用。\n"
            "- `06_教学方法/`、`07_课程说明与原创例子.md`、`08_主题导航.md`、`10_章节笔记/`：参考资料，需要时再传。\n"
            "- `09_公式表`：每条公式带适用条件和出处。\n"
            "- `11_TEACHING_SKILL.md`：讲法；`12_示范对话.md`：讲法示范；`13_教学风格测试.md`：上课时你可以用它测 AI，备课的 AI 也用它自查。\n"
            "- `14_我的情况.md`：可选，记下你已经会的和常卡的地方。\n"
            "- `manifest.json`：版本和每个文件的 SHA-256。\n\n"
            "课程原件不在这个包里，请自己从 Moodle 下载，只在自己的 Project 里使用。备课的 AI 会把本周原件和教材对应页放进课程包，"
            "让讲课的 AI 有据可查；这些只供你自己学习，请不要公开分享。\n"
        ),
        "en": (
            "## What's inside\n\n"
            "- `01_project-instructions.txt`: paste into the Project instructions.\n"
            "- `02_prepare.md`: how each week goes from course files to a lesson-pack ZIP. The preparing AI follows it.\n"
            "- `03_pack-tool.md`: a small tool that assembles the ZIP, converts notebooks to text and cuts out the AMET pages. The preparing AI runs it itself.\n"
            "- `04_coverage.md`, `05_correctness.md`: optional extra checks in a fresh chat.\n"
            "- `06_methods/`, `07_course-note.md`, `08_topics.md`, `10_chapter-notes/`: reference material; add it when needed.\n"
            "- `09_formula-sheet`: every formula with its conditions and source.\n"
            "- `11_TEACHING_SKILL.md`: how to teach; `12_example-dialogues.md`: examples; `13_teaching-style-tests.md`: lines you can use to test the AI in class, which the preparing AI also uses to check itself.\n"
            "- `14_my-profile.md`: optional; note what you already know and where you get stuck.\n"
            "- `manifest.json`: version and the SHA-256 of every file.\n\n"
            "Course files are not included. Download them yourself from Moodle and use them only in your own Project. The preparing AI puts this week's files and the matching textbook pages "
            "into the lesson pack so the teaching AI can back up what it says. They are for your own study only; please don't share them publicly.\n"
            "The teaching notes are written in Chinese with English terms; your AI reads them fine, so ask it to teach in English.\n"
        ),
    }
    return f"# {course['code']} Pro\n\n{steps[lang]}\n{contents[lang]}".encode("utf-8")


def instructions(course, lang):
    code, title = course["code"], course["title"]
    setup = {
        "zh": f"担任 {code} · {title} 的备课助手。我上传本周课件后，先问我讲解语言，再按备课流程一路做到课程包 ZIP，中间不再提问；本周主要内容缺正文时才停下说明。上课在另一个新对话里用 ZIP 进行。",
        "en": f"Prepare lessons for {code} · {title}. When I upload this week's files, ask my teaching language, then follow the preparation workflow through to a lesson-pack ZIP without further questions; stop only if this week's main content is missing. Lessons happen in a separate new chat using the ZIP.",
    }
    return (setup[lang] + "\n").encode("utf-8")


def topics(course, _lang):
    lines = [f"# {course['code']} · 导航 / Topic navigation", "",
             "实际周次以本次资料为准。 Verify weekly scope against the supplied materials.", ""]
    lines.extend(f"- {topic['zh']} · {topic['en']}" for topic in course["topics"])
    return ("\n".join(lines) + "\n").encode("utf-8")


GENERATORS = {"readme": readme, "instructions": instructions, "topics": topics}


def require_path(value, context):
    if not isinstance(value, str) or not value:
        raise ValueError(f"{context} must be a relative path")
    path = PurePosixPath(value)
    if (path.is_absolute() or not path.parts or path.as_posix() != value
            or any(part == ".." or part.endswith((".", " ")) for part in path.parts)
            or re.search(r'[\x00-\x1f\\:<>"|?*]', value)):
        raise ValueError(f"{context} has an invalid path · {value!r}")


def require_text_fields(mapping, keys, context):
    if not isinstance(mapping, dict) or not all(
        isinstance(mapping.get(key), str) and mapping[key].strip() for key in keys
    ):
        raise ValueError(f"{context} requires text fields {', '.join(keys)}")


def read_kit(root):
    kit = json.loads(local_file(root, "pro/kit.json").read_bytes())
    if not isinstance(kit, dict):
        raise ValueError("kit.json must contain an object")
    version = kit.get("version")
    if not isinstance(version, str) or not SEMVER.fullmatch(version):
        raise ValueError("kit.json version must be a semantic version")
    courses = kit.get("courses")
    if not isinstance(courses, dict) or set(courses) != set(COURSES):
        raise ValueError("kit.json courses must contain ECON0005 and ECON0010")
    for cid, course in courses.items():
        require_text_fields(course, ("code", "short", "title"), cid)
        require_path(course["short"], f"{cid} short")
        if not isinstance(course.get("topics"), list):
            raise ValueError(f"{cid} topics must be a list")
        for topic in course["topics"]:
            require_text_fields(topic, ("slug", "zh", "en"), f"{cid} topic")
    if not isinstance(kit.get("entries"), list):
        raise ValueError("kit.json entries must be a list")
    for number, entry in enumerate(kit["entries"], 1):
        context = f"kit.json entry {number}"
        if not isinstance(entry, dict):
            raise ValueError(f"{context} must be an object")
        source = entry.get("source")
        require_path(source, f"{context} source")
        context = f"{context} ({source})"
        if entry.get("status") not in ("ready", "draft", "gated"):
            raise ValueError(f"{context} has an invalid status")
        if "max" in entry and entry["max"] not in ("pedagogy", "reference"):
            raise ValueError(f"{context} has an invalid max field (use pedagogy or reference)")
        if entry.get("course") not in (*COURSES, "common") or entry.get("language") not in (*LANGS, "both"):
            raise ValueError(f"{context} has an invalid course or language")
        require_text_fields(entry.get("purpose"), LANGS, f"{context} purpose")
        names = entry.get("names")
        require_text_fields(names, LANGS, f"{context} names")
        for lang in LANGS:
            name = names[lang]
            require_path(name, f"{context} package name")
            if name.split("/")[0].casefold() == MANIFEST:
                raise ValueError(f"{context} uses the reserved package name {MANIFEST}")
        if "generate" in entry:
            if source != "kit.json" or entry["generate"] not in tuple(GENERATORS):
                raise ValueError(f"{context} has an invalid generator")
            if entry["language"] == "both" and entry["generate"] != "topics":
                raise ValueError(f"{context} generator requires a single language")
        if "site" in entry:
            site = entry["site"]
            require_text_fields(site, ("asset", "zh", "en", "kind"), f"{context} site")
            require_path(site["asset"], f"{context} site asset")
    return kit


def catalogue_bytes(kit):
    return json_bytes({
        cid: {
            **{key: course[key] for key in ("code", "short", "title")},
            "topics": [{key: topic[key] for key in ("slug", "zh", "en")} for topic in course["topics"]],
        }
        for cid, course in kit["courses"].items()
    })


def zip_timestamp():
    value = os.environ.get("SOURCE_DATE_EPOCH")
    if value is None:
        return (2020, 1, 1, 0, 0, 0)
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError("SOURCE_DATE_EPOCH must be a nonnegative integer")
    # ZIP stores UTC calendar values from 1980 to 2107 at two-second resolution.
    epoch = datetime(1970, 1, 1)
    first = (datetime(1980, 1, 1) - epoch).days * 86400
    last = (datetime(2108, 1, 1) - epoch).days * 86400 - 1
    seconds = max(int(value), first)
    if seconds > last:
        raise ValueError("SOURCE_DATE_EPOCH exceeds the ZIP timestamp range")
    return (epoch + timedelta(seconds=seconds - seconds % 2)).timetuple()[:6]


def make_zip(members, timestamp):
    buffer = BytesIO()
    with ZipFile(buffer, "w", compression=ZIP_STORED) as archive:
        for name, data in sorted(members.items()):
            entry = ZipInfo(name, date_time=timestamp)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    return buffer.getvalue()


def verify_zip(data, members, label):
    with ZipFile(BytesIO(data)) as archive:
        if archive.namelist() != sorted(members):
            raise ValueError(f"ZIP member list differs from the whitelist · {label}")
        if any(archive.read(name) != content for name, content in members.items()):
            raise ValueError(f"ZIP content differs from the validated files · {label}")


def markdown_without_code(text):
    lines = []
    fence = ""
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence:
            if match and match[1].startswith(fence) and not match[2].strip():
                fence = ""
        elif match and (match[1][0] != "`" or "`" not in match[2]):
            fence = match[1]
            lines.append("")
        else:
            lines.append(line)
    return INLINE_LITERAL.sub(" ", "\n".join(lines))


def link_target(text, start):
    if text[start:start + 1] == "<":
        match = ANGLE_TARGET.match(text, start)
        return (match[1], match.end()) if match else ("", start)
    end, depth = start, 0
    while end < len(text) and not text[end].isspace():
        char = text[end]
        if ESCAPE.match(text, end):
            end += 2
            continue
        if char == ")" and not depth:
            break
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        end += 1
    return (text[start:end], end) if not depth else ("", start)


class HTMLLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        self.targets.extend(value for key, value in attrs if key in ("href", "src") and value)


def markdown_links(text):
    text = markdown_without_code(text)
    depth = 0
    for token in BRACKETS.finditer(text):
        if token[0].startswith("\n"):
            depth = 0
        elif token[0] == "[":
            depth += 1
        elif token[0] == "]" and depth:
            depth -= 1
            if text[token.end():token.end() + 1] == "(":
                start = WHITESPACE.match(text, token.end() + 1).end()
                url, end = link_target(text, start)
                if url and INLINE_END.match(text, end):
                    yield unescape(ESCAPE.sub(r"\1", url))
    for reference in REFERENCE.finditer(text):
        url, _ = link_target(text, reference.end())
        if url:
            yield unescape(ESCAPE.sub(r"\1", url))
    html = HTMLLinks()
    html.feed(text)
    yield from html.targets


def check_links(name, text, names):
    for url in markdown_links(text):
        if re.match(r"^[A-Za-z]:[/\\]", url):
            raise ValueError(f"{name} has a Markdown link outside the package · {url}")
        parts = urlsplit(url)
        if parts.scheme or parts.netloc or not parts.path:
            continue
        path = unquote(parts.path)
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
        if "\\" in path or resolved not in names:
            raise ValueError(f"{name} has a Markdown link outside the package · {url}")


def reject_privacy(problems):
    if problems:
        raise ValueError("隐私检查失败 / Privacy check failed\n" + "\n".join(problems))


def inspect_members(members, allow):
    for name, data in members.items():
        reject_privacy(file_problems(name, len(data), allow))
        markdown = PurePosixPath(name).suffix.lower() in (".md", ".markdown")
        try:
            content = data.decode("utf-8")
        except UnicodeDecodeError:
            if markdown:
                raise ValueError(f"{name} must be UTF-8 Markdown") from None
            continue
        reject_privacy(text_problems(name, content))
        if markdown:
            check_links(name, content, members)


def load_sources(root, entries, included, allow):
    sources = {}
    for entry in entries:
        if entry["status"] == "gated":
            continue
        relative = f"pro/{entry['source']}"
        path = local_file(root, relative)
        if entry["status"] in included and "generate" not in entry and relative not in sources:
            reject_privacy(file_problems(relative, path.stat().st_size, allow))
            sources[relative] = path.read_bytes()
    return sources


def make_package(cid, lang, version, assets, pending, preview, timestamp, allow):
    selected = [(entry, data) for entry, data in assets if entry["language"] in (lang, "both")]
    if sum(entry.get("generate") == "readme" for entry, _ in selected) != 1:
        raise ValueError(f"Expected one README entry for {cid}/{lang}")
    members = {}
    names = set()
    for entry, data in selected:
        if entry["status"] == "draft" and not preview:
            raise ValueError(f"Draft entry in release · {entry['source']}")
        name = entry["names"][lang]
        if name.casefold() in names:
            raise ValueError(f"Duplicate package name for {cid}/{lang} · {name}")
        names.add(name.casefold())
        members[name] = data
    for name in names:
        if any(parent.as_posix() in names for parent in PurePosixPath(name).parents):
            raise ValueError(f"File and directory use the same package name · {cid}/{lang} · {name}")
    members[MANIFEST] = json_bytes({
        "version": version, "course": cid, "lang": lang, "mode": "preview" if preview else "release",
        "files": {name: {"sha256": digest(data), "size": len(data)} for name, data in members.items()},
        "pending": [entry for entry in pending if entry["language"] in (lang, "both")],
    })
    inspect_members(members, allow)
    folder = cid.upper() + (" 前置资料包" if lang == "zh" else " starter kit")
    archive_members = {f"{folder}/{name}": data for name, data in members.items()}
    data = make_zip(archive_members, timestamp)
    verify_zip(data, archive_members, f"{cid}/{lang}")
    return data


def add_site_files(cid, course, assets, fragment, files):
    entries = []
    for entry, data in assets:
        site = entry.get("site")
        if not site:
            continue
        asset = site["asset"]
        path = f"f/starter/{cid}/migration-demo/{asset}"
        if f"site/{path}" in files:
            raise ValueError(f"Duplicate site asset for {cid} · {asset}")
        files[f"site/{path}"] = data
        item = {
            "path": path, "name": entry["names"]["zh"], "name_en": entry["names"]["en"],
            "zh": site["zh"], "en": site["en"], "kind": site["kind"], "lang": entry["language"], "size": len(data),
        }
        entries.append(item)
        if asset.endswith(".md"):
            reader_id = {"doc": "workflow", "note": "demo-note", "method": "demo-method"}.get(site["kind"], asset[:-3])
            if site["kind"] == "doc" and entry["language"] == "en":
                reader_id += "-en"  # the workflow has separate zh and en files since Pro 1.1
            key = f"{course['short']}-{reader_id}"
            if key in fragment["docs"]:
                raise ValueError(f"Duplicate site reader ID · {key}")
            fragment["docs"][key] = {field: item[field] for field in ("path", "zh", "en", "name", "name_en")}

    fields = {"instructions": {}, "prep_prompt": {}}
    for index, lang in enumerate(LANGS, 1):
        available = {entry["site"]["asset"]: data for entry, data in assets
                     if "site" in entry and entry["language"] in (lang, "both")}
        suffix = "-en" if lang == "en" else ""
        setup = available.get(f"instructions{suffix}.txt", b"")
        notes = available.get("course-note.md", b"").decode("utf-8").splitlines()
        prep = available.get("prepare.md", b"").decode("utf-8").strip().split("\n\n")
        heading = "**定位** " if lang == "zh" else "**Scope** "
        template = "请准备 {code} 第 {n} 周，讲解语言为 {lang}。" if lang == "zh" else "Prepare {code} Week {n} in {lang}."
        fields["instructions"][lang] = setup.decode("utf-8").strip()
        fields["prep_prompt"][lang] = [template]
        scopes = [line.removeprefix(heading) for line in notes if line.startswith(heading)]
        fields["prep_prompt"][lang].extend(scopes[:1])
        fields["prep_prompt"][lang].extend(prep[index:index + 1])
    fragment["starter"][cid] = entries
    fragment["courses"][cid] = fields


def write_site_downloads(site_out, release, files):
    downloads = {cid: {} for cid in COURSES}
    for kit in release["kits"]:
        path = kit["path"]
        name = PurePosixPath(path).name
        write_atomic(site_out / name, files[path])
        downloads[kit["course"]][kit["lang"]] = {
            "name": name, "size": kit["size"], "sha256": kit["sha256"],
        }
    checksums = release["checksums"]
    write_atomic(site_out / PurePosixPath(checksums).name, files[checksums])
    # Publish the index after putting all the files it references in place.
    write_atomic(site_out / "pro-downloads.json", json_bytes({"version": release["version"], "files": downloads}))


def build(out, *, root=ROOT, preview=False, tag=None, site_out=None):
    if preview and site_out is not None:
        raise ValueError("请用发布模式导出网站下载 / Use a release build to export site downloads")
    kit = read_kit(root)
    version = kit["version"]
    release_tag = f"pro-v{version}"
    if tag is not None and tag != release_tag:
        raise ValueError(f"发布标签不匹配 / Release tag mismatch · expected {release_tag}, got {tag!r}")
    if not version.startswith("0."):
        unfinished = [f"  - {entry['source']} [{entry['course']}/{entry['language']}, {entry['status']}]"
                      for entry in kit["entries"] if entry["status"] != "ready"]
        if unfinished:
            raise ValueError(
                f"版本 {version} 要求所有条目就绪（ready）。请补齐以下条目。\n"
                f"Version {version} requires all entries to be ready. Finish the entries below.\n"
                + "\n".join(unfinished)
            )
    timestamp = zip_timestamp()
    allow = load_allow(root)
    included = {"ready", "draft"} if preview else {"ready"}
    sources = load_sources(root, kit["entries"], included, allow)
    pending = [{key: entry[key] for key in ("source", "course", "language", "purpose")}
               for entry in kit["entries"] if entry["status"] == "gated"]
    fragment = {"starter": {}, "docs": {}, "courses": {}}
    files = {}
    release = {
        "version": version, "tag": release_tag, "mode": "preview" if preview else "release",
        "kits": [], "checksums": "kits/SHA256SUMS", "pending": pending,
        "max": {
            "status": "local-demo", "entry": "CLAUDE.md", "repo_url": None, "release_tag": None,
            "roles": ["coverage-check", "math-check"],
        },
    }
    for cid in COURSES:
        course = kit["courses"][cid]
        assets = []
        for entry in kit["entries"]:
            if entry["course"] not in (cid, "common") or entry["status"] not in included:
                continue
            if "generate" in entry:
                data = GENERATORS[entry["generate"]](course, entry["language"])
            else:
                data = sources[f"pro/{entry['source']}"]
            assets.append((entry, data))
        course_pending = [entry for entry in pending if entry["course"] in (cid, "common")]
        for lang in LANGS:
            data = make_package(cid, lang, version, assets, course_pending, preview, timestamp, allow)
            path = f"kits/econ-commons-pro-{cid}-{lang}-{version}.zip"
            files[path] = data
            release["kits"].append(dict(course=cid, lang=lang, path=path, size=len(data), sha256=digest(data)))
        add_site_files(cid, course, assets, fragment, files)

    checksums = [f"{item['sha256']}  {PurePosixPath(item['path']).name}\n"
                 for item in sorted(release["kits"], key=lambda item: item["path"])]
    files[release["checksums"]] = "".join(checksums).encode("utf-8")
    files["site/catalogue-fragment.json"] = json_bytes(fragment)
    files["release.json"] = json_bytes(release)
    for path, data in files.items():
        write_atomic(out / path, data)
    if site_out is not None:
        write_site_downloads(site_out, release, files)
    return release


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--release", action="store_true", help="打包就绪条目 / build ready entries")
    mode.add_argument("--preview", action="store_true", help="预览就绪和草稿条目 / include draft entries")
    mode.add_argument("--check-hub", type=Path, help="核对站点目录 / compare with an existing study hub")
    mode.add_argument("--write-catalogue", action="store_true", help="生成课程目录 / regenerate pro/catalogue.json")
    parser.add_argument("--out", type=Path, help="输出目录 / output directory")
    parser.add_argument("--site-out", type=Path, help="导出网站用发布包 / export release downloads for the site")
    parser.add_argument("--tag", help="核对发布标签 / verify the release tag")
    args = parser.parse_args()
    if args.tag is not None and not args.release:
        parser.error("--tag 需搭配 --release / --tag requires --release")
    if args.site_out is not None and (args.check_hub or args.write_catalogue):
        parser.error("--site-out 需搭配构建 / --site-out requires a build")
    try:
        if args.write_catalogue:
            write_atomic(ROOT / "pro/catalogue.json", catalogue_bytes(read_kit(ROOT)))
            return
        if args.check_hub:
            if catalogue_bytes(read_kit(ROOT)) != json_bytes(select_catalogue(args.check_hub)):
                raise ValueError("课程目录不一致 / Course metadata differs from pro/kit.json")
            print("已核对两门课程 / Verified both courses against the study-hub registry.")
            return
        default_out = ROOT / ("build/preview" if args.preview else "build")
        release = build(args.out or default_out, preview=args.preview, tag=args.tag, site_out=args.site_out)
    except (OSError, ValueError, BadZipFile) as exc:
        parser.exit(1, f"构建失败 / Build failed · {exc}\n")
    for kit in release["kits"]:
        print(f"{kit['path']}  {kit['sha256']}")
    for entry in release["pending"]:
        print(f"待补 / Pending · {entry['source']} [{entry['course']}/{entry['language']}]")
        print(f"  {entry['purpose']['zh']} / {entry['purpose']['en']}")


if __name__ == "__main__":
    main()

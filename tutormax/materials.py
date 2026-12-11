"""Course material folders: what goes where, and registering new files in course.json."""
import os
import re
from pathlib import Path

from .i18n import pair, tr
from .course import demand, edit_course, read_course
from .portable import digest, json_bytes, local_path, write_atomic

FOLDERS = {"syllabus": ("syllabus", "S"), "slides": ("slides", "L"), "references": ("reference", "R")}
READABLE = {".pdf", ".ppt", ".pptx", ".key", ".doc", ".docx", ".md", ".txt", ".tex", ".html", ".htm", ".rtf",
            ".png", ".jpg", ".jpeg", ".csv", ".xlsx", ".ipynb", ".nb", ".epub", ".odt", ".odp"}
README = {
    "syllabus": ("# syllabus · 课纲或考纲\n\n"
                 "放这门课的课纲（syllabus）或考试大纲（spec），至少一份。PDF、Word、网页另存的文件都可以。\n"
                 "AI 用它判断每一包该学什么、考什么。\n\n"
                 "Put the course syllabus or exam specification here: at least one file. PDF, Word or a saved web page all work.\n"
                 "The AI uses it to decide what each lesson pack covers.\n\n"
                 "这里的文件只留在你的电脑上，不会上传，也不会放进课程包。 / Files here stay on your computer. "
                 "They are never uploaded or put in a lesson pack.\n"),
    "slides": ("# slides · 课件\n\n"
               "放课件（PPT、PDF 都可以）。以后每次想出一个新的课程包，就把那次的课件放进来。\n\n"
               "Put lecture slides here (PPT or PDF). Each time you want a new lesson pack, add that lesson's slides.\n\n"
               "这里的文件只留在你的电脑上，不会上传，也不会放进课程包。 / Files here stay on your computer. "
               "They are never uploaded or put in a lesson pack.\n"),
    "references": ("# references · 参考资料（可选）\n\n"
                   "放教材、讲义、往年题等参考资料。没有也可以。\n\n"
                   "Optional: textbooks, handouts, past papers.\n\n"
                   "这里的文件只留在你的电脑上，不会上传，也不会放进课程包。 / Files here stay on your computer. "
                   "They are never uploaded or put in a lesson pack.\n"),
}


def readme_files():
    return {f"inputs/{folder}/README.md": text.encode("utf-8") for folder, text in README.items()}


def candidates(home):
    for folder, (kind, prefix) in FOLDERS.items():
        root = local_path(home, "inputs/" + folder)
        if not root.is_dir():
            continue
        for directory, dirs, names in os.walk(root, followlinks=False):
            dirs[:] = sorted(name for name in dirs if not name.startswith(".") and not Path(directory, name).is_symlink())
            for name in sorted(names):
                path = Path(directory, name)
                if name.startswith(".") or name == "README.md" or path.is_symlink() or not path.is_file():
                    continue
                yield kind, prefix, path, path.relative_to(home / "inputs").as_posix()


def problem(path):
    size = path.stat().st_size
    if size == 0:
        return "empty"
    if path.suffix.lower() not in READABLE:
        return "unknown type"
    if path.suffix.lower() == ".pdf" and size <= 50 * 1024 * 1024 and b"/Encrypt" in path.read_bytes():
        return "encrypted"
    return None


def scan(home):
    read_course(home)
    found = list(candidates(home))
    rows = []
    with edit_course(home) as course:
        registered = {row["file"]: row for row in course["sources"]}
        used = {row["id"] for row in course["sources"]}
        for kind, prefix, path, relative in found:
            status = "known" if relative in registered else "new"
            if status == "new":
                number = 1
                while f"{prefix}{number}" in used:
                    number += 1
                source = dict(id=f"{prefix}{number}", kind=kind, file=relative)
                used.add(source["id"])
                course["sources"].append(source)
                registered[relative] = source
            rows.append(dict(id=registered[relative]["id"], kind=kind, file=relative, bytes=path.stat().st_size,
                             status=status, problem=problem(path)))
        present = {row["file"] for row in rows}
        missing = [dict(id=row["id"], kind=row["kind"], file=row["file"]) for row in course["sources"]
                   if row["file"] not in present and not local_path(home, "inputs/" + row["file"]).is_file()]
        has_syllabus = any(row["kind"] == "syllabus" for row in course["sources"])
    return dict(schema=1, files=rows, missing=missing, has_syllabus=has_syllabus)


PROBLEMS = {"empty": ("0 字节", "empty"), "unknown type": ("未知格式", "unknown file type"),
            "encrypted": ("PDF 已加密，可能读不了", "encrypted PDF, may be unreadable")}


def render(report, lang):
    zh = lang != "en"
    lines = []
    for row in report["files"]:
        state = (tr(lang, 'materials.new')) if row["status"] == "new" else (tr(lang, 'materials.registered'))
        note = ""
        if row["problem"]:
            note = " · " + PROBLEMS[row["problem"]][0 if zh else 1]
        lines.append(f"{row['id']:4} {row['kind']:10} {row['file']} · {row['bytes']} bytes · {state}{note}")
    if not report["files"]:
        lines.append(tr(lang, 'materials.no_files_in_the_three_folders'))
    for row in report["missing"]:
        lines.append((tr(lang, 'materials.registered_is_missing_the_entry_is', p0=row['id'], p1=row['file'])))
    if not report["has_syllabus"]:
        lines.append(tr(lang, 'materials.still_needed_at_least_one_syllabus'))
    return "\n".join(lines)


def materials_command(home, as_json, lang):
    report = scan(home)
    print(json_bytes(report).decode("utf-8"), end="") if as_json else print(render(report, lang or "zh"))
    return 0


KIND_FOLDER = {"syllabus": "syllabus", "slides": "slides", "reference": "references"}
SLIDE_TYPES = {".ppt", ".pptx", ".key", ".odp"}
SYLLABUS_WORDS = re.compile(r"syllabus|spec|outline|handbook|module|课纲|考纲|大纲", re.IGNORECASE)
SLIDE_WORDS = re.compile(r"slide|lecture|week|课件", re.IGNORECASE)
PRACTICE = re.compile(r"problem[\s_-]*sets?|tutorial[\s_-]*sheets?|work[\s_-]*sheets?|"
                      r"(?<![A-Za-z0-9])(?:ps|ts)[\s_-]*\d+(?![A-Za-z])|习题|練習題|练习题", re.IGNORECASE)
MAX_FILE = 200 * 1024 * 1024


def purpose(source):
    """A filename hint, never a new registered kind or an exam requirement."""
    if source["kind"] == "reference" and PRACTICE.search(Path(source["file"]).stem):
        return "practice"
    return source["kind"]


def refuse(message_key, **params):
    raise ValueError(" / ".join(pair(message_key, **params)))


def guess_kind(path):
    """Used only with --kind auto; the AI normally decides after reading the file."""
    if PRACTICE.search(path.stem):
        return "reference"
    if SYLLABUS_WORDS.search(path.name):
        return "syllabus"
    if path.suffix.lower() in SLIDE_TYPES or SLIDE_WORDS.search(path.name):
        return "slides"
    return "reference"


def add(home, files, kind="auto"):
    """Copy files the learner handed over into the right inputs/ folder and register them."""
    read_course(home)
    placed = []
    for given in files:
        source = Path(given).expanduser()
        if source.is_symlink() or not source.is_file():
            refuse("materials.add_not_a_file", name=source.name)
        if source.name.startswith(".") or source.name == "README.md":
            refuse("materials.add_bad_name", name=source.name)
        data = source.read_bytes()
        if len(data) > MAX_FILE:
            refuse("materials.add_too_big", name=source.name)
        chosen = guess_kind(source) if kind == "auto" else kind
        folder = local_path(home, "inputs/" + KIND_FOLDER[chosen])
        folder.mkdir(parents=True, exist_ok=True)
        target = local_path(folder, source.name)
        if target.exists() and target.read_bytes() != data:
            target = local_path(folder, f"{source.stem}-{digest(data)[:8]}{source.suffix}")
        if not target.exists():
            write_atomic(target, data)
        placed.append((source.name, chosen, target.relative_to(home / "inputs").as_posix()))
    report = scan(home)
    ids = {row["file"]: row for row in report["files"]}
    return [dict(name=name, kind=chosen, file=file, id=ids[file]["id"], problem=ids[file]["problem"])
            for name, chosen, file in placed]


def add_command(home, files, kind, lang):
    for row in add(home, files, kind):
        line = tr(lang, "materials.add_placed", name=row["name"], kind=tr(lang, "materials.kind_" + row["kind"]), id=row["id"])
        if row["problem"]:
            line += " · " + PROBLEMS[row["problem"]][0 if lang != "en" else 1]
        print(line)
    return 0

"""Course material folders: what goes where, and registering new files in course.json."""
import os
from pathlib import Path

from .course import demand, edit_course, read_course
from .portable import json_bytes, local_path

FOLDERS = {"syllabus": ("syllabus", "S"), "slides": ("slides", "L"), "references": ("reference", "R")}
READABLE = {".pdf", ".ppt", ".pptx", ".key", ".doc", ".docx", ".md", ".txt", ".tex", ".html", ".htm", ".rtf",
            ".png", ".jpg", ".jpeg", ".csv", ".xlsx", ".ipynb", ".epub", ".odt", ".odp"}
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
        state = ("新登记" if zh else "new") if row["status"] == "new" else ("已登记" if zh else "registered")
        note = ""
        if row["problem"]:
            note = " · " + PROBLEMS[row["problem"]][0 if zh else 1]
        lines.append(f"{row['id']:4} {row['kind']:10} {row['file']} · {row['bytes']} bytes · {state}{note}")
    if not report["files"]:
        lines.append("三个文件夹里还没有文件。" if zh else "No files in the three folders yet.")
    for row in report["missing"]:
        lines.append((f"找不到已登记的 {row['id']}（{row['file']}），登记先保留。" if zh else
                      f"Registered {row['id']} ({row['file']}) is missing; the entry is kept."))
    if not report["has_syllabus"]:
        lines.append("还缺：syllabus/ 里至少放一份课纲或考纲。" if zh else "Still needed: at least one syllabus in syllabus/.")
    return "\n".join(lines)


def materials_command(home, as_json, lang):
    report = scan(home)
    print(json_bytes(report).decode("utf-8"), end="") if as_json else print(render(report, lang or "zh"))
    return 0

"""Create local Max workspaces and validate the lesson inputs."""
import json
import os
import re
import tempfile
from pathlib import Path

from .packs import load_pack
from .portable import digest, json_bytes, local_file, write_atomic

DOCUMENTS = ("TEACHER.md", "PRACTICE.md", "ANSWERS.md")
PRIMARY = ("syllabus", "slides")
KINDS = PRIMARY + ("reference", "personal-note")
ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}\Z")
HEADING = re.compile(r"^## (U[1-9]\d*|Q[1-9]\d*)(?=\s|$)", re.MULTILINE)
SURROGATE = re.compile(r"[\ud800-\udfff]")
PEDAGOGY_TEMPLATE = (
    "# 讲法 / Teaching approach\n\n"
    "写一两条你认可的讲法，例如「先举例再给公式」。\n"
    "Write one or two teaching preferences, such as “Start with an example, then give the formula.”\n\n"
    "-\n"
).encode("utf-8")


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_ids(rows, field):
    demand(isinstance(rows, list), f"{field} must be a list")
    result = {}
    for row in rows:
        demand(isinstance(row, dict), f"Invalid item in {field}")
        key = row.get("id")
        demand(isinstance(key, str) and ID.fullmatch(key), f"Invalid ID in {field}: {key}")
        demand(key not in result, f"Duplicate ID in {field}: {key}")
        result[key] = row
    return result


def create_workspace(workspace, contents, *, directories=()):
    workspace.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=workspace.parent) as staging:
        ready = Path(staging) / "course"
        (ready / "inputs").mkdir(parents=True)
        (ready / "reviews").mkdir()
        (ready / ".gitignore").write_bytes(b"*\n")  # LF on every platform
        for name in directories:
            (ready / name).mkdir(parents=True, exist_ok=True)
        for name, data in contents.items():
            write_atomic(ready / name, data)
        if workspace.exists() or workspace.is_symlink():
            raise FileExistsError(f"Choose a new workspace; {workspace} already exists")
        ready.rename(workspace)


def optional_metadata(workspace, name):
    try:
        data = json.loads(local_file(workspace, name).read_bytes())
    except (ValueError, OSError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def segment_label(workspace, scope=None):
    if scope is None:
        scope = optional_metadata(workspace, "scope.json")
    label = scope.get("label")
    if isinstance(label, str):
        label = label.strip()
        if len(label) <= 120 and label.splitlines() == [label] and not SURROGATE.search(label):
            return label
    return workspace.resolve().name if workspace.name in ("", "..") else workspace.name


def valid_segment_name(name):
    return (isinstance(name, str) and name not in ("", ".", "..")
            and not any(char in name for char in "/\\:\0") and not SURROGATE.search(name)
            and (os.name != "nt" or not name.endswith((" ", "."))))


def initial_files(course, language, author, sources, *, tools=None, previous=None):
    scope = dict(schema=1, course=course, language=language, author_session=author,
                 confirmed=False, sources=sources, targets=[])
    if previous is not None:
        scope["previous"] = previous
    contents = dict.fromkeys(DOCUMENTS, b"")
    contents["scope.json"] = json_bytes(scope)
    contents["progress.json"] = json_bytes({"language": language, "tools": tools, "notes": []})
    return contents


def init(workspace, course, language, author, *, from_pack=None, continue_from=None):
    if continue_from is not None:
        return continue_workspace(workspace, continue_from, language, author)
    if language is None:
        language = "zh"
    if from_pack is None:
        demand(all(nonempty(v) for v in (course, language, author)), "Supply a course, language and author session")
        sources, files = [], {"pedagogy.md": PEDAGOGY_TEMPLATE}
    else:
        demand(nonempty(language) and nonempty(author), "请填写学习语言和作者会话。 / Supply a language and author session.")
        course, sources, files = load_pack(Path(__file__).resolve().parents[1], from_pack)
    contents = initial_files(course, language, author, sources)
    contents.update(files)
    try:
        create_workspace(workspace, contents)
    except OSError as error:
        if from_pack is not None and (workspace.exists() or workspace.is_symlink()):
            raise FileExistsError(f"工作区 {workspace} 已存在。请选择新目录。 / "
                                  f"Workspace {workspace} already exists. Choose a new directory.") from error
        raise


def continued_sources(previous, scope):
    sources, slides, files, paths = [], [], {}, set()
    for key, source in validate_ids(scope.get("sources"), "sources").items():
        kind, name = source.get("kind"), source.get("file")
        demand(kind in KINDS and nonempty(name),
               f"上一段的来源 {key}（{name}）需要有效的类型和文件名。 / "
               f"Source {key} ({name}) from the previous segment needs a valid kind and file name.")
        if kind == "slides":
            slides.append(key)  # Never read: each segment brings its own slides.
            continue
        relative = "inputs/" + name
        try:
            path = local_file(previous, relative)
            demand(path not in paths, "文件重复登记。 / The file is registered twice.")
            paths.add(path)
            content = path.read_bytes()
            demand(content, "文件为空。 / The source file is empty.")
            sources.append(source)
            files[relative] = content
        except (ValueError, OSError) as error:
            raise ValueError(f"请检查上一段的来源 {key}（{relative}）。 / "
                             f"Check source {key} ({relative}) in the previous segment. {error}") from error
    return sources, slides, files


def continued_teaching(previous):
    files, directories = {}, []
    for name in ("pedagogy.md", "pack.json"):
        path = previous / name
        if path.is_symlink() or path.exists():
            files[name] = local_file(previous, name).read_bytes()

    # Teaching files plus the learner's own teaching materials (not course content).
    pending = [folder for folder in (previous / "pedagogy", previous / "inputs" / "pedagogy")
               if folder.is_symlink() or folder.is_dir()]
    while pending:
        path = pending.pop()
        name = path.relative_to(previous).as_posix()
        demand(not path.is_symlink(), f"请使用普通的讲法文件和文件夹（{name}）。 / "
               f"Use regular teaching files and folders instead of symlinks ({name}).")
        if path.is_dir():
            directories.append(name)
            pending.extend(path.iterdir())
        else:
            files[name] = local_file(previous, name).read_bytes()
    return files, directories


def continue_workspace(workspace, previous, language, author):
    demand(not previous.is_symlink() and previous.is_dir(),
           "请选择上一段的实际目录，符号链接不能使用。 / "
           "Choose the previous segment’s own folder. Symlinks cannot be used.")
    if previous.name in ("", ".."):
        previous = previous.resolve()
    demand(valid_segment_name(previous.name),
           "上一段需要一个有效的目录名。 / Give the previous segment a valid folder name.")
    try:
        siblings = workspace.parent.samefile(previous.parent)
    except FileNotFoundError:
        siblings = False
    demand(siblings, "请把新工作区和上一段放在同一个父目录里。 / "
           "Put the new workspace and the previous segment in the same parent folder.")
    occupied = (f"工作区 {workspace} 已存在。请选择新目录。 / "
                f"Workspace {workspace} already exists. Choose a new directory.")
    linked = workspace.is_symlink()
    if linked or workspace.exists():
        demand(linked or not workspace.samefile(previous),
               "请为这一段选择与上一段不同的工作区。 / Choose a different workspace for this segment.")
        raise FileExistsError(occupied)

    try:
        _, scope = read_scope(previous)
        sources, slides, files = continued_sources(previous, scope)
        teaching, directories = continued_teaching(previous)
    except (ValueError, OSError, RecursionError) as error:
        raise ValueError(f"无法沿用上一段的材料或设置。 / "
                         f"Could not carry over the previous segment’s materials or settings. {error}") from error
    if language is None:
        language = scope["language"]
    demand(nonempty(language) and nonempty(author), "请填写学习语言和作者会话。 / Supply a language and author session.")
    settings = optional_metadata(previous, "progress.json")
    tools = settings.get("tools")
    course = scope["course"]
    contents = initial_files(course, language, author, sources, previous=previous.name,
                             tools=tools if isinstance(tools, bool) else None)
    confirmed = settings.get("pedagogy_confirmed")
    if isinstance(confirmed, dict):
        # The hash still has to match the copied pedagogy.md to count as confirmed.
        carried = json.loads(contents["progress.json"])
        carried["pedagogy_confirmed"] = confirmed
        contents["progress.json"] = json_bytes(carried)
    contents.update(files)
    contents.update(teaching)
    try:
        create_workspace(workspace, contents, directories=directories)
    except OSError as error:
        if workspace.is_symlink() or workspace.exists():
            raise FileExistsError(occupied) from error
        raise OSError(f"无法创建这一段的工作区。 / Could not create the workspace for this segment. {error}") from error
    return dict(course=course, language=language, teaching_files=len(teaching) - ("pack.json" in teaching),
                sources=sources, slides=slides)


def demo(workspace):
    source = Path(__file__).resolve().parents[1] / "examples" / "probability"
    names = ("scope.json", "pedagogy.md", *DOCUMENTS, "inputs/outline.md", "inputs/slides.md")
    contents = {name: local_file(source, name).read_bytes() for name in names}
    create_workspace(workspace, contents)


def citations(entries, available, target):
    demand(isinstance(entries, list), f"{target}: refs must be a list")
    result = set()
    for ref in entries:
        demand(isinstance(ref, dict) and isinstance(ref.get("source"), str) and ref["source"] in available
               and nonempty(ref.get("at")), f"{target}: supply a known source and page/section")
        result.add((ref["source"], ref["at"].strip()))
    return result


def read_scope(workspace):
    raw_scope = local_file(workspace, "scope.json").read_bytes()
    scope = json.loads(raw_scope)
    demand(isinstance(scope, dict) and scope.get("schema") == 1, "Expected scope schema 1")
    for key in ("course", "language", "author_session"):
        demand(nonempty(scope.get(key)), f"scope.json needs {key}")
    return raw_scope, scope


def scope_inputs(workspace, raw_scope, scope):
    demand(isinstance(scope.get("confirmed"), bool), "scope.json confirmed must be true or false")
    sources = validate_ids(scope.get("sources"), "sources")
    targets = validate_ids(scope.get("targets"), "targets")
    demand(targets or not scope["confirmed"], "List at least one confirmed target")
    fingerprints = {"scope.json": digest(raw_scope)}
    primaries = {}
    paths = set()
    for key, source in sources.items():
        demand(source.get("kind") in KINDS and nonempty(source.get("file")), f"{key}: unsupported source or missing file")
        relative = "inputs/" + source["file"]
        item = local_file(workspace, relative)
        demand(item not in paths, f"{key}: source file registered twice")
        paths.add(item)
        content = item.read_bytes()
        demand(content, f"{key}: empty source")
        fingerprints[relative] = digest(content)
        if source["kind"] in PRIMARY:
            primaries[key] = source["kind"]
    basis = "+".join(kind for kind in PRIMARY if kind in primaries.values()) or "learner-goals"
    for key, target in targets.items():
        demand(nonempty(target.get("label")), f"{key}: describe this goal")
        refs = citations(target.get("refs"), sources, key)
        if primaries:
            demand(any(src in primaries for src, _ in refs), f"{key}: add syllabus/slide location or narrow the confirmed scope")
    return sources, targets, primaries, basis, fingerprints


def confirmation_inputs(scope, fingerprints):
    # Hash the declarations separately from their file contents. Hashing the
    # whole scope here would include the confirmation itself.
    return {**{name: value for name, value in fingerprints.items() if name.startswith("inputs/")},
            "sources": digest(json_bytes(scope.get("sources"))),
            "targets": digest(json_bytes(scope.get("targets")))}


def confirm_scope(workspace):
    try:
        raw, scope = read_scope(workspace)
        _, targets, _, _, fingerprints = scope_inputs(workspace, raw, scope)
        demand(targets, "至少写一个学习目标。 / Add at least one learning target.")
        inputs = confirmation_inputs(scope, fingerprints)
        if scope["confirmed"] and scope.get("confirmed_inputs") == inputs:
            return
        scope.update(confirmed=True, confirmed_inputs=inputs)
        path = local_file(workspace, "scope.json")
        demand(path.read_bytes() == raw, "范围刚刚被编辑，请重试。 / Scope was edited. Please try again.")
        write_atomic(path, json_bytes(scope))
    except (ValueError, OSError) as error:
        raise ValueError(f"请核对目标、来源和引用位置。 / Check the targets, sources and locations. {error}") from error


def lesson(workspace):
    raw_scope, scope = read_scope(workspace)
    demand(scope.get("confirmed") is True, "Confirm the scope with the learner first")
    validated = scope_inputs(workspace, raw_scope, scope)
    # check and pack must agree with `next`: a confirmation only covers the materials and goals it was given
    recorded = scope.get("confirmed_inputs")
    if recorded is not None:
        demand(recorded == confirmation_inputs(scope, validated[-1]),
               "范围确认后材料或目标变了，请重新确认范围（confirm-scope）。 / "
               "The materials or goals changed after the scope was confirmed; confirm the scope again (confirm-scope).")
    return lesson_documents(workspace, scope, validated)


def lesson_documents(workspace, scope, validated_inputs):
    sources, targets, primaries, basis, fingerprints = validated_inputs
    contents, anchors = {}, {}
    for file in DOCUMENTS:
        data = local_file(workspace, file).read_bytes()
        found = HEADING.findall(data.decode("utf-8"))
        prefix = "U" if file == "TEACHER.md" else "Q"
        demand(found and len(set(found)) == len(found) and all(a.startswith(prefix) for a in found),
               f"{file}: use unique '## {prefix}1 …' headings")
        contents[file], anchors[file], fingerprints[file] = data, found, digest(data)
    demand(set(anchors["PRACTICE.md"]) == set(anchors["ANSWERS.md"]), "Practice and answer Q IDs must match")
    pedagogy = workspace / "pedagogy.md"
    if pedagogy.exists() or pedagogy.is_symlink():
        fingerprints["pedagogy.md"] = digest(local_file(workspace, "pedagogy.md").read_bytes())
    return dict(scope=scope, targets=targets, sources=sources, primary=primaries, basis=basis,
                contents=contents, anchors=anchors, fingerprints=fingerprints, snapshot=digest(json_bytes(fingerprints)))

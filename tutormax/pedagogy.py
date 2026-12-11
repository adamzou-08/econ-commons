"""Prepare and track a learner's local teaching approach."""
import codecs
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

from .course import (
    IMPORTED_STYLE, SHA256, STYLE, confirmation, course_lock, demand, edit_course, is_date,
    read_course, read_object, save_with_course, select_pack,
)
from .i18n import pair, tr
from .portable import digest, is_link, json_bytes, local_file, local_path, reject_link, relative_parts, write_atomic


def message(key, **params):
    return " / ".join(pair(key, **params))


SECTIONS = tuple((*pair(title), message(hint)) for title, hint in (
    ("pedagogy.heading_purpose", "pedagogy.hint_purpose"),
    ("pedagogy.heading_when_to_use", "pedagogy.hint_when_to_use"),
    ("pedagogy.heading_beliefs", "pedagogy.hint_beliefs"),
    ("pedagogy.heading_steps", "pedagogy.hint_steps"),
    ("pedagogy.heading_diagrams", "pedagogy.hint_diagrams"),
    ("pedagogy.heading_voice", "pedagogy.hint_voice"),
    ("pedagogy.heading_outputs", "pedagogy.hint_outputs"),
))
SOURCES = (*pair("pedagogy.heading_sources"), message("pedagogy.hint_sources"))
EDITED = message("pedagogy.file_changed", file=STYLE)

COMMENT = re.compile(r"<!--.*?-->")
HEADING = re.compile(r" {0,3}(#{1,2})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
SECTION_LABELS = {
    "missing": pair("pedagogy.state_missing"),
    "empty": pair("pedagogy.state_empty"),
    "filled": pair("pedagogy.state_filled"),
}
STATUS_LABELS = {
    "template": pair("pedagogy.state_template"),
    "draft": pair("pedagogy.state_draft"),
    "confirmed": pair("pedagogy.state_confirmed"),
    "changed": pair("pedagogy.state_changed"),
}

DEFAULT_STYLE = Path(__file__).with_name("assets") / "DEFAULT_TEACHING_SKILL.md"
VERSIONS = "pedagogy/versions"
MATERIALS = "inputs/pedagogy"
DRAFTS = "pedagogy/drafts"
NOTES = DRAFTS + "/notes"
MANIFEST = DRAFTS + "/manifest.json"
PORTABLE = DRAFTS + "/PORTABLE_PROMPT.md"
DISTILL_OVERHEAD = 2
TOKENS_PER_CHAT = 16_000
MAX_IMPORT_BYTES = 256 * 1024
FORMAT = "max-pedagogy/1"


def source_details(path):
    """Estimate in one bounded-memory pass. Non-UTF-8 material uses its byte count."""
    sha = hashlib.sha256()
    decoder = codecs.getincrementaldecoder("utf-8-sig")()
    size = quarters = 0
    preview = ""
    with path.open("rb") as stream:
        while True:
            chunk = stream.read(65536)
            sha.update(chunk)
            size += len(chunk)
            if decoder is not None:
                try:
                    text = decoder.decode(chunk, final=not chunk)
                except UnicodeDecodeError:
                    decoder = None
                else:
                    if "\0" in text:
                        decoder = None
                    else:
                        ascii_chars = len(text.encode("ascii", "ignore"))
                        quarters += ascii_chars + 4 * (len(text) - ascii_chars)
                        preview += text[:120 - len(preview)]
            if not chunk:
                break
    if decoder is None:
        quarters, preview = size, ""
    return dict(sha256=sha.hexdigest(), bytes=size, summary=" ".join(preview.split()),
                estimated_tokens=(quarters * DISTILL_OVERHEAD + 3) // 4)


def read_plan(home):
    if not local_path(home, MANIFEST).exists():
        return None
    _, plan = read_object(home, MANIFEST)
    invalid = message("pedagogy.invalid_plan")
    rows = plan.get("sources")
    next_id = plan.get("next_id")
    demand(type(plan.get("schema")) is int and plan["schema"] == 1 and isinstance(rows, list)
           and type(next_id) is int and next_id >= 1, invalid)
    ids, files = set(), set()
    for row in rows:
        demand(isinstance(row, dict), invalid)
        key, name = row.get("id"), row.get("file")
        demand(isinstance(key, str) and re.fullmatch(r"(?:0[1-9]|[1-9][0-9]+)", key)
               and int(key) < next_id and key not in ids, invalid)
        demand(isinstance(name, str) and name.startswith(MATERIALS + "/") and name not in files
               and "/".join(relative_parts(name)) == name, invalid)
        demand(isinstance(row.get("sha256"), str) and SHA256.fullmatch(row["sha256"])
               and row.get("note") == f"{NOTES}/{key}.md" and row.get("status") in ("todo", "done")
               and type(row.get("estimated_tokens")) is int and row["estimated_tokens"] >= 0
               and type(row.get("bytes")) is int and row["bytes"] >= 0 and isinstance(row.get("summary"), str), invalid)
        files.add(name)
        ids.add(key)
        if row["status"] == "done" and not note_ready(home, row):
            row["status"] = "todo"
    tokens, chats = plan_estimate(rows)
    demand(plan.get("estimated_tokens") == tokens and plan.get("estimated_chats") == chats, invalid)
    return plan


def note_ready(home, row):
    path = local_path(home, row["note"])
    if not path.is_file():
        return False
    try:
        with path.open(encoding="utf-8-sig") as stream:
            return any(chunk.strip() for chunk in iter(lambda: stream.read(8192), ""))
    except UnicodeDecodeError:
        return False


def plan_counts(plan):
    return dict(done=sum(row["status"] == "done" for row in plan["sources"]), total=len(plan["sources"]))


def plan_estimate(rows):
    tokens = sum(row["estimated_tokens"] for row in rows)
    return tokens, (tokens + TOKENS_PER_CHAT - 1) // TOKENS_PER_CHAT


def save_plan(home, plan):
    plan["estimated_tokens"], plan["estimated_chats"] = plan_estimate(plan["sources"])
    write_atomic(local_path(home, MANIFEST), json_bytes(plan))
    return plan


def make_plan(home):
    with course_lock(home):
        plan = read_plan(home) or dict(schema=1, next_id=1, sources=[])
        previous = {row["file"]: row for row in plan["sources"]}
        rows = []
        root = local_path(home, MATERIALS)
        root.mkdir(parents=True, exist_ok=True)
        for directory, dirs, names in os.walk(root, onerror=raise_walk_error):
            folder = Path(directory)
            dirs[:] = sorted(n for n in dirs if not n.startswith(".") and not is_link((folder / n).lstat()))
            for name in sorted(names):
                path = folder / name
                if name.startswith(".") or is_link(path.lstat()) or not path.is_file():
                    continue
                relative = path.relative_to(home).as_posix()
                details = source_details(local_file(home, relative))
                row = previous.get(relative)
                if row is None or row["sha256"] != details["sha256"]:
                    key = f'{plan["next_id"]:02d}'
                    plan["next_id"] += 1
                    row = dict(id=key, file=relative, note=f"{NOTES}/{key}.md", status="todo")
                rows.append(dict(row, **details))
        plan["sources"] = sorted(rows, key=lambda row: int(row["id"]))
        local_path(home, NOTES).mkdir(parents=True, exist_ok=True)
        return save_plan(home, plan)


def raise_walk_error(error):
    raise error


def finish_source(home, key):
    with course_lock(home):
        plan = read_plan(home)
        demand(plan is not None, message("pedagogy.no_plan"))
        row = next((r for r in plan["sources"] if r["id"] == key.zfill(2)), None)
        demand(row is not None, message("pedagogy.unknown_source", id=key))
        path = local_path(home, row["file"])
        demand(path.is_file() and source_details(path)["sha256"] == row["sha256"],
               message("pedagogy.source_changed", file=row["file"]))
        demand(note_ready(home, row), message("pedagogy.need_note", note=row["note"]))
        if row["status"] != "done":
            row["status"] = "done"
            save_plan(home, plan)
        return plan


def dated_path(home, folder, prefix="", suffix=""):
    """Choose a portable UTC filename while the caller holds the course lock."""
    instant = datetime.now(timezone.utc)
    while True:
        stamp = instant.strftime("%Y%m%dT%H%M%S%fZ")
        path = local_path(home, f"{folder}/{prefix}{stamp}{suffix}.md")
        if not path.exists():
            return path
        instant += timedelta(microseconds=1)


def archived_style(home, version):
    folder = local_path(home, VERSIONS)
    for path in sorted(folder.glob(f"*-{version[:8]}.md")):
        data = local_file(folder, path.name).read_bytes()
        if digest(data) == version:
            return data
    return None


def archive_style(home, data):
    version = digest(data)
    if archived_style(home, version) is None:
        write_atomic(dated_path(home, VERSIONS, suffix="-" + version[:8]), data)
    return version


def effective_style(home, course):
    """A template or an in-place edit awaiting confirmation is never the active version."""
    confirmed = course.get("pedagogy_confirmed") or {}
    version = course.get("pedagogy_version") or confirmed.get("sha256")
    if version is not None:
        if local_path(home, STYLE).exists():
            data = local_file(home, STYLE).read_bytes()
            if digest(data) == version:
                return data
        archived = archived_style(home, version)
        if archived is not None:
            return archived
    data = (DEFAULT_STYLE.read_bytes() if course["route"] == "own"
            else local_file(home, IMPORTED_STYLE).read_bytes())
    demand(version is None or digest(data) == version, message("pedagogy.version_missing", version=version))
    return data


def lesson_style(pack, scope):
    """Return the course-relative review path and the exact bytes used at export."""
    if "pedagogy_version" in scope:
        path = local_path(pack.path, "TEACHING_SKILL.md")
        version = scope["pedagogy_version"]
        invalid = message("pedagogy.pack_version_mismatch")
        demand(isinstance(version, str) and SHA256.fullmatch(version) and path.is_file(), invalid)
        data = path.read_bytes()
        demand(digest(data) == version, invalid)
        return path.relative_to(pack.home).as_posix(), data
    # Older scopes keep their original review path and fingerprint set.
    name = "pedagogy.md" if pack.legacy else STYLE
    if local_path(pack.home, name).exists():
        return name, local_file(pack.home, name).read_bytes()
    return None, effective_style(pack.home, pack.course)


def refresh_style(home, pack_id):
    """Re-pin an unexported pack after the learner explicitly chooses the new style."""
    from .progress import has_export
    from .workspace import read_scope

    with course_lock(home) as (_, course):
        pack = select_pack(home, pack_id, data=course)
        raw, scope = read_scope(pack)
        demand("pedagogy_version" in scope, message("pedagogy.refresh_legacy"))
        _, before = lesson_style(pack, scope)
        after = effective_style(home, course)
        if before == after:
            return scope["pedagogy_version"]
        demand(not has_export(pack.path), message("pedagogy.refresh_exported"))
        scope_path = local_file(pack.path, "scope.json")
        style_path = local_file(pack.path, "TEACHING_SKILL.md")
        scope["pedagogy_version"] = digest(after)
        demand(scope_path.read_bytes() == raw, message("pedagogy.retry_save"))
        write_atomic(style_path, after)
        try:
            demand(scope_path.read_bytes() == raw, message("pedagogy.retry_save"))
            write_atomic(scope_path, json_bytes(scope))
        except (OSError, ValueError):
            write_atomic(style_path, before)
            raise
        return scope["pedagogy_version"]


def read_pedagogy(workspace):
    path = local_path(workspace, STYLE)
    if not path.exists():
        return None
    return local_file(workspace, STYLE).read_bytes()


def write_template(workspace):
    original = read_pedagogy(workspace)
    demand(original is None, message("pedagogy.existing_template"))
    local_path(workspace, "inputs/pedagogy").mkdir(parents=True, exist_ok=True)
    sections = [(f"{number} {zh}", en, hint) for number, (zh, en, hint) in enumerate(SECTIONS, 1)]
    blocks = [f"## {zh} / {en}\n<!-- {hint} -->" for zh, en, hint in [*sections, SOURCES]]
    data = ("\n\n".join(["# " + message("pedagogy.title"), *blocks]) + "\n").encode("utf-8")
    demand(read_pedagogy(workspace) == original, EDITED)
    write_atomic(workspace / STYLE, data)
    return data


def markdown_parts(text):
    """Read actual headings and fenced declarations, in document order."""
    sections, declarations = [], []
    section = declaration = None
    fence = ""
    in_comment = False
    lines = text.rstrip().splitlines()
    for index, line in enumerate(lines):
        if in_comment:
            _, end, line = line.partition("-->")
            if not end:
                continue
            in_comment = False
        marker = FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                if declaration is not None:
                    declarations.append((index == len(lines) - 1, "\n".join(declaration)))
                    declaration = None
                fence = ""
            elif declaration is not None:
                declaration.append(line)
            elif section is not None and line.strip():
                section[1] = True
            continue
        if marker:
            fence = marker[1]
            if fence.startswith("`") and marker[2].strip() == "max-pedagogy":
                declaration = []
            continue
        line, comment, _ = COMMENT.sub("", line).partition("<!--")
        in_comment = bool(comment)
        heading = HEADING.fullmatch(line)
        if heading:
            section = None
            if heading[1] == "##" and heading[2]:
                title = " / ".join(" ".join(part.split()) for part in heading[2].split("/"))
                section = [title, False]
                sections.append(section)
        elif section is not None and line.strip():
            section[1] = True
    return sections, declarations


def section_contents(text):
    sections = {}
    for title, filled in markdown_parts(text)[0]:
        sections[title] = sections.get(title, False) or filled
    return sections


def section_names(zh, en, prefix=""):
    return (prefix + zh, prefix + en, prefix + f"{zh} / {en}")


def section_status(contents, zh, en, prefix=""):
    names = section_names(zh, en, prefix)
    if any(contents.get(name) for name in names):
        return "filled"
    return "empty" if any(name in contents for name in names) else "missing"


def describe(settings, data):
    try:
        contents = section_contents(data.decode("utf-8-sig")) if data is not None else {}
    except UnicodeDecodeError as error:
        raise ValueError(message("pedagogy.live_utf8")) from error
    sections = [dict(number=n, zh=zh, en=en, status=section_status(contents, zh, en, f"{n} "))
                for n, (zh, en, _) in enumerate(SECTIONS, 1)]
    zh, en, _ = SOURCES
    sources = dict(zh=zh, en=en, status=section_status(contents, zh, en))
    filled = sum(row["status"] == "filled" for row in sections)
    status = "draft" if filled else "template"
    confirmation = settings.get("pedagogy_confirmed")
    sha = confirmation.get("sha256") if isinstance(confirmation, dict) else None
    if isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha):
        if data is None or digest(data) != sha:
            status = "changed"
        elif filled == len(SECTIONS):
            status = "confirmed"
    return dict(status=status, filled=filled, sections=sections, sources=sources)


def pedagogy_summary(workspace, settings):
    try:
        report = describe(settings, read_pedagogy(workspace))
    except (OSError, ValueError):
        # The teaching approach is optional when deriving the next step.
        report = dict(status=None, filled=0)
    try:
        plan = read_plan(workspace)
    except (OSError, ValueError):
        plan = None  # --plan reports the damaged manifest without overwriting it.
    return dict(status=report["status"], filled=report["filled"], total=len(SECTIONS),
                distill=plan_counts(plan) if plan is not None else None)


def require_filled(sections):
    missing = [row for row in sections if row["status"] != "filled"]
    if missing:
        zh = "、".join(f'{row["number"]} {row["zh"]}' for row in missing)
        en = ", ".join(f'{row["number"]} {row["en"]}' for row in missing)
        raise ValueError(message("pedagogy.missing_sections", names={"zh": zh, "en": en}))


def read_draft(path):
    reject_link(path)
    demand(path.is_file(), message("pedagogy.file_required", file=path))
    with path.open("rb") as stream:
        data = stream.read(MAX_IMPORT_BYTES + 1)
    demand(len(data) <= MAX_IMPORT_BYTES, message("pedagogy.too_large", limit=MAX_IMPORT_BYTES))
    return data


class CheckHTML(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key.startswith("on") or (key in ("href", "xlink:href", "src", "action", "formaction")
                                        and "".join((value or "").split()).lower().startswith("javascript:")):
                raise ValueError(message("pedagogy.script"))


def unique_fields(pairs):
    result = dict(pairs)
    demand(len(result) == len(pairs), message("pedagogy.bad_declaration"))
    return result


def validate_draft(data):
    demand(len(data) <= MAX_IMPORT_BYTES, message("pedagogy.too_large", limit=MAX_IMPORT_BYTES))
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(message("pedagogy.utf8")) from exc
    demand("\0" not in text, message("pedagogy.utf8"))
    demand(not re.search(r"<\s*/?\s*(?:[\w-]+:)?script\b", text, re.I), message("pedagogy.script"))
    parser = CheckHTML()
    try:
        parser.feed(text)
        parser.close()
    except AssertionError as exc:
        raise ValueError(message("pedagogy.invalid_html")) from exc

    sections, declarations = markdown_parts(text)
    if sections and sections[-1][0] in section_names(*SOURCES[:2]):
        sections.pop()  # T-13's optional human-readable source list.
    demand(len(sections) == len(SECTIONS), message("pedagogy.order"))
    for n, ((title, filled), (zh, en, _)) in enumerate(zip(sections, SECTIONS), 1):
        demand(title in section_names(zh, en, f"{n} "), message("pedagogy.order"))
        demand(filled, message("pedagogy.empty_section", n=n))
    demand(len(declarations) == 1 and declarations[0][0], message("pedagogy.need_declaration"))
    try:
        meta = json.loads(declarations[0][1], object_pairs_hook=unique_fields)
    except (ValueError, RecursionError) as exc:
        raise ValueError(message("pedagogy.bad_declaration")) from exc
    invalid = message("pedagogy.bad_declaration")
    demand(isinstance(meta, dict) and set(meta) == {"format", "sources", "tool", "date"}
           and meta["format"] == FORMAT, invalid)

    def label(value):
        return isinstance(value, str) and value.strip() and value.isprintable()

    demand(isinstance(meta["sources"], list) and meta["sources"] and all(label(s) for s in meta["sources"])
           and label(meta["tool"]), invalid)
    demand(is_date(meta["date"]), invalid)


def portable_prompt(lang):
    headings = "\n".join(f"## {n} {en if lang == 'en' else zh}" for n, (zh, en, _) in enumerate(SECTIONS, 1))
    example = dict(format=FORMAT, sources=[tr(lang, "pedagogy.source_example")],
                   tool="ChatGPT", date="YYYY-MM-DD")
    declaration = "```max-pedagogy\n" + json.dumps(example, ensure_ascii=False, indent=2) + "\n```"
    return tr(lang, "pedagogy.portable_prompt", headings=headings, declaration=declaration) + "\n"


def pending_draft(home, course):
    name = course.get("pedagogy_draft")
    if name is None:
        return None
    demand(isinstance(name, str) and re.fullmatch(DRAFTS + r"/(?:edit|imported)-[0-9]{8}T[0-9]{12}Z\.md", name),
           message("pedagogy.invalid_pending"))
    return local_file(home, name)


def start_draft(home, imported=None):
    data = None
    if imported is not None:
        data = read_draft(imported)
        validate_draft(data)
    with course_lock(home) as (original_settings, course):
        if imported is None:
            data = effective_style(home, course)
        path = dated_path(home, DRAFTS, "edit-" if imported is None else "imported-")
        name = path.relative_to(home).as_posix()
        course["pedagogy_draft"] = name
        save_with_course(home, original_settings, course, name, None, data)
    return path


def confirm(workspace, report):
    with course_lock(workspace) as (original_settings, course):
        path = pending_draft(workspace, course)
        original = read_pedagogy(workspace)
        data = read_draft(path) if path else original
        if path:
            validate_draft(data)
        report.update(describe(course, data))
        require_filled(report["sections"])
        previous = effective_style(workspace, course)
        archive_style(workspace, previous)
        if original is not None and original not in (previous, data):
            archive_style(workspace, original)
        course["pedagogy_version"] = archive_style(workspace, data)
        if (course.get("pedagogy_confirmed") or {}).get("sha256") != course["pedagogy_version"]:
            course["pedagogy_confirmed"] = confirmation(data)
        course["setup"]["style"] = "done"
        course.pop("pedagogy_draft", None)
        demand(path is None or read_draft(path) == data, EDITED)
        save_with_course(workspace, original_settings, course, STYLE, original, data)


def localized(message, lang):
    zh, separator, en = message.partition(" / ")
    if lang == "zh":
        return zh
    if lang == "en" and separator:
        return en
    return message


def render_status(report, lang):
    zh, en = STATUS_LABELS[report["status"]]
    count = f'{report["filled"]}/{report["total"]}'
    lines = [message("pedagogy.status_line", state={"zh": zh, "en": en}, count=count)]
    for row in [*report["sections"], report["sources"]]:
        zh, en = SECTION_LABELS[row["status"]]
        prefix = f'{row["number"]} ' if "number" in row else ""
        lines.append(f'{prefix}{row["zh"]} · {zh} / {prefix}{row["en"]} · {en}')
    return "\n".join(localized(line, lang) for line in lines)


def report_plan(report, plan):
    progress = plan_counts(plan)
    todo = next((row for row in plan["sources"] if row["status"] == "todo"), None)
    if todo:
        hint = pair("pedagogy.next_source", id=todo["id"], file=todo["file"], note=todo["note"])
    elif progress["total"]:
        hint = pair("pedagogy.synthesise")
    else:
        hint = pair("pedagogy.no_sources")
    estimate = pair("pedagogy.plan_estimate", tokens=plan["estimated_tokens"], chats=plan["estimated_chats"],
                    **progress)
    report.update(plan=plan, distill=progress, next_source=todo,
                  message=" / ".join(f"{cost} {step}" for cost, step in zip(estimate, hint)))


def pedagogy_command(args):
    workspace = args.workspace
    report = dict(schema=1, status=None, filled=0, total=len(SECTIONS), sections=[], sources=None,
                  message=None, error=None)
    try:
        _, settings = read_course(workspace)
        demand((args.operation == "import") == (args.file is not None), message("pedagogy.import_argument"))
        if args.plan:
            report_plan(report, make_plan(workspace))
        elif args.done_source is not None:
            report_plan(report, finish_source(workspace, args.done_source))
        elif args.portable:
            path = local_path(workspace, PORTABLE)
            write_atomic(path, portable_prompt(args.lang or "zh").encode("utf-8"))
            report.update(path=str(path), message=message("pedagogy.portable_ready", path=path))
        elif args.operation:
            path = start_draft(workspace, imported=args.file)
            key = "pedagogy.edit_ready" if args.operation == "edit" else "pedagogy.import_ready"
            report.update(path=str(path), message=message(key, path=path))
        elif args.template:
            with edit_course(workspace) as settings:
                data = write_template(workspace)
            report.update(describe(settings, data), message=message("pedagogy.template_ready", file=STYLE))
        elif args.confirm:
            confirm(workspace, report)
            report.update(status="confirmed", message=message("pedagogy.confirmed"))
        else:
            report.update(describe(settings, read_pedagogy(workspace)))
            draft = pending_draft(workspace, settings)
            if draft is not None:
                report.update(draft=str(draft), message=message("pedagogy.pending", path=draft))
    except ValueError as error:
        report["error"] = str(error)
    except OSError as error:
        report["error"] = message("pedagogy.access_error", detail=error)

    if args.json:
        print(json_bytes(report).decode("utf-8"), end="")
    elif report["error"]:
        print(localized(report["error"], args.lang), file=sys.stderr)
    elif report["message"]:
        print(localized(report["message"], args.lang))
    else:
        print(render_status(report, args.lang))
    return int(report["error"] is not None)

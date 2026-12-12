"""Resolve a pack's declared sources and verify its frozen lesson inputs."""
import re

from .course import (
    DIRECTORIES, DOCUMENTS, OPTIONAL, PRIMARY, ROOT, STYLE, course_lock, create_directory, demand, nonempty,
    init, read_object, select_pack, settings, source_registry, validate_ids,
)
from .i18n import pair
from .pedagogy import lesson_style
from .portable import digest, json_bytes, local_file, local_path, write_atomic

HEADING = re.compile(r"^## (U[1-9]\d*|Q[1-9]\d*)(?=\s|$)", re.MULTILINE)
MAX_TARGETS = 4  # small packs: less to read, write and review each time
EXCERPTS = "SOURCES.md"  # optional verbatim excerpts of the cited passages, read by the writer and reviewers
# "Not examined / you don't need this" must be backed by a source, or the lesson quietly narrows the course.
EXCLUSION = re.compile(r"不用会|不需要会|不用掌握|不需要掌握|不用记|不考(?!虑|察)|不会考(?!虑)|不在考试范围|考试不要求|超纲"
                       r"|not examined|not on the exam|not assessed|won't be (?:tested|examined)|you don't need to (?:know|learn)",
                       re.IGNORECASE)
SOURCE_TAG = re.compile(r"〔出处\s*([A-Za-z][\w-]*)[^〕]*〕|\[source\s+([A-Za-z][\w-]*)[^\]]*\]", re.IGNORECASE)


def citations(entries, available, target):
    if not isinstance(entries, list):
        raise ValueError(" / ".join(pair("scope.refs_list", item=target)))
    result = set()
    for ref in entries:
        source = ref.get("source") if isinstance(ref, dict) else None
        if not isinstance(source, str) or source not in available:
            raise ValueError(" / ".join(pair("scope.ref_source", item=target, source=repr(source))))
        if not nonempty(ref.get("at")):
            raise ValueError(" / ".join(pair("scope.ref_location", item=target)))
        result.add((source, ref["at"].strip()))
    return result


def read_scope(pack):
    raw, scope = read_object(pack.path, "scope.json")
    demand(type(scope.get("schema")) is int and scope["schema"] == 1, "Expected scope schema 1")
    demand(nonempty(scope.get("language")) if pack.legacy else scope.get("language") in ("zh", "en"),
           "请检查这一包的语言。 / Check the language in scope.json.")
    return raw, scope


def selected_sources(pack, scope):
    registry = source_registry(pack.course["sources"])
    ids = scope.get("sources")
    if pack.legacy and isinstance(ids, list) and ids and isinstance(ids[0], dict):
        # The first migrated scope retains its original bytes and inline declarations.
        ids = list(source_registry(ids))
    demand(isinstance(ids, list), "请列出资料编号。 / List the source IDs in scope.json.")
    sources = {}
    for key in ids:
        demand(isinstance(key, str) and key in registry, f"未登记的资料 / Unknown course source: {key!r}")
        demand(key not in sources, f"重复的资料 / Duplicate pack source: {key}")
        sources[key] = registry[key]
    return sources


def scope_entries(pack, scope):
    """Validate entry IDs and deferral evidence against the course registry."""
    targets = validate_ids(scope.get("targets"), "targets")
    deferred = validate_ids(scope.get("deferred", []), "deferred")
    if not deferred:
        return targets, []
    registry = source_registry(pack.course["sources"])
    for key, row in deferred.items():
        if key in targets:
            raise ValueError(" / ".join(pair("scope.deferred_overlap", id=key)))
        if not nonempty(row.get("label")):
            raise ValueError(" / ".join(pair("scope.deferred_label", id=key)))
        if not nonempty(row.get("reason")):
            raise ValueError(" / ".join(pair("scope.deferred_reason", id=key)))
        citations(row.get("refs"), registry, key)
    return targets, list(deferred.values())


def scope_inputs(pack, raw_scope, scope):
    demand(isinstance(scope.get("confirmed"), bool), "scope.json confirmed must be true or false")
    sources = selected_sources(pack, scope)
    targets, _ = scope_entries(pack, scope)
    demand(targets or not scope["confirmed"], "List at least one confirmed target")
    fingerprints = {"scope.json": digest(raw_scope)}
    primaries = {}
    for key, source in sources.items():
        relative = "inputs/" + source["file"]
        item = local_file(pack.home, relative)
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


def confirmation_inputs(scope, sources, fingerprints, *, legacy=False):
    # Hash the selected registry declarations as well as their files. A change to
    # another pack's sources must not expire this confirmation.
    record = {name: value for name, value in fingerprints.items() if name.startswith("inputs/")}
    record["sources"] = digest(json_bytes(list(sources.values())))
    record["targets"] = digest(json_bytes(scope.get("targets")))
    # Empty and absent deferrals both preserve pre-existing confirmations.
    if scope.get("deferred", []) != []:
        record["deferred"] = digest(json_bytes(scope["deferred"]))
    if not legacy:
        record["source_ids"] = digest(json_bytes(scope.get("sources")))
    return record


def recorded_confirmation(pack, scope):
    if scope.get("confirmed_inputs") is not None:
        return scope["confirmed_inputs"]
    if pack.legacy:
        return pack.course.get("migrated_confirmed_inputs")
    return None


def confirm_scope(workspace, pack_id=None):
    pack = select_pack(workspace, pack_id)
    if pack.legacy and pack.path == pack.home:
        return _confirm_scope(pack)
    with course_lock(pack.home):
        return _confirm_scope(pack)


def _confirm_scope(pack):
    try:
        raw, scope = read_scope(pack)
        sources, targets, _, _, hashes = scope_inputs(pack, raw, scope)
        demand(targets, "至少写一个学习目标。 / Add at least one learning target.")
        demand(len(targets) <= MAX_TARGETS, " / ".join(pair("scope.too_many", count=len(targets), most=MAX_TARGETS)))
        inputs = confirmation_inputs(scope, sources, hashes, legacy=pack.legacy)
        if scope["confirmed"] and recorded_confirmation(pack, scope) == inputs:
            return
        scope.update(confirmed=True, confirmed_inputs=inputs)
        path = local_file(pack.path, "scope.json")
        demand(path.read_bytes() == raw, "范围刚刚被编辑，请重试。 / Scope was edited. Please try again.")
        write_atomic(path, json_bytes(scope))
    except (ValueError, OSError) as error:
        raise ValueError(f"请核对目标、来源和引用位置。 / Check the targets, sources and locations. {error}") from error


def lesson(workspace, pack_id=None):
    pack = select_pack(workspace, pack_id)
    raw, scope = read_scope(pack)
    demand(scope.get("confirmed") is True, "请先确认范围。 / Confirm the scope with the learner first (confirm-scope).")
    validated = scope_inputs(pack, raw, scope)
    recorded = recorded_confirmation(pack, scope)
    if not (pack.legacy and pack.path == pack.home and recorded is None and not scope.get("deferred")):
        demand(recorded == confirmation_inputs(scope, validated[0], validated[-1], legacy=pack.legacy),
               " / ".join(pair("scope.reconfirm")))
    return lesson_documents(pack, scope, validated)


def lesson_documents(pack, scope, validated_inputs):
    sources, targets, primaries, basis, fingerprints = validated_inputs
    contents, anchors = {}, {}
    for file in DOCUMENTS:
        data = local_file(pack.path, file).read_bytes()
        found = HEADING.findall(data.decode("utf-8"))
        prefix = "U" if file == "TEACHER.md" else "Q"
        demand(found and len(set(found)) == len(found) and all(a.startswith(prefix) for a in found),
               f"{file}: use unique '## {prefix}1 …' headings")
        contents[file], anchors[file], fingerprints[file] = data, found, digest(data)
    demand(set(anchors["PRACTICE.md"]) == set(anchors["ANSWERS.md"]), "Practice and answer Q IDs must match")
    exclusions_have_sources(contents["TEACHER.md"].decode("utf-8"), sources)
    if local_path(pack.path, EXCERPTS).exists():
        fingerprints[EXCERPTS] = digest(local_file(pack.path, EXCERPTS).read_bytes())
    style, style_bytes = lesson_style(pack, scope)
    if style is not None:
        fingerprints[style] = digest(style_bytes)
    from .figures import collect
    figures, figure_hashes = collect(pack, contents["TEACHER.md"].decode("utf-8"), scope["language"], style_bytes)
    fingerprints.update(figure_hashes)
    return dict(scope=scope, course=pack.course, targets=targets, deferred=scope.get("deferred", []),
                figures=figures,
                sources=sources, primary=primaries, basis=basis,
                contents=contents, anchors=anchors, fingerprints=fingerprints, snapshot=digest(json_bytes(fingerprints)),
                style_path=style, style_bytes=style_bytes)


def exclusions_have_sources(text, sources):
    for number, line in enumerate(text.splitlines(), 1):
        if EXCLUSION.search(line):
            tagged = {a or b for a, b in SOURCE_TAG.findall(line)}
            demand(tagged & set(sources), " / ".join(pair("scope.exclusion_source", line=number)))


def demo(home):
    source = ROOT / "examples" / "probability"
    _, original = read_object(source, "scope.json")
    rows, files = [], {}
    for row in original["sources"]:
        name = row["kind"] + "/" + row["file"]
        rows.append({**row, "file": name})
        files["inputs/" + name] = local_file(source, "inputs/" + row["file"]).read_bytes()
    course = settings(original["course"], original["author_session"], "own", rows)
    course.update(cadence={"mode": "topic"}, setup=dict.fromkeys(OPTIONAL, "skipped"))
    scope = dict(schema=1, language="zh", label=None, sources=[row["id"] for row in rows],
                 targets=original["targets"], confirmed=True)
    hashes = {name: digest(data) for name, data in files.items()}
    scope["confirmed_inputs"] = confirmation_inputs(scope, source_registry(rows), hashes)
    files.update({"course.json": json_bytes(course), "packs/01/scope.json": json_bytes(scope),
                  ".gitignore": b"*\n", STYLE: local_file(source, "pedagogy.md").read_bytes()})
    for name in DOCUMENTS:
        files["packs/01/" + name] = local_file(source, name).read_bytes()
    create_directory(home, files, (*DIRECTORIES, "packs/01/reviews"))

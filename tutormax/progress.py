"""Read guide evidence and update local workspace preferences."""
import json
import math
import zlib
from zipfile import BadZipFile, ZipFile

from . import learner
from .portable import digest, json_bytes, local_file, write_atomic
from .review import ROLES, request_output, review_path, verify
from .workspace import (
    DOCUMENTS, confirmation_inputs, demand, lesson, nonempty, optional_metadata, segment_label, valid_segment_name,
)


def preferences(workspace):
    return optional_metadata(workspace, "progress.json")


def _finite_json_number(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(text)
    return value


def update_preferences(workspace, **fields):
    """Update an existing preferences object without replacing unreadable data."""
    demand(not workspace.is_symlink(), "请选择实际的工作区目录。 / Choose the workspace folder itself.")
    try:
        path = local_file(workspace, "progress.json")
        original = path.read_bytes()
    except (OSError, ValueError) as error:
        raise ValueError(f"无法读取 progress.json。 / Could not read progress.json. {error}") from error
    try:
        data = json.loads(original, parse_float=_finite_json_number, parse_constant=_finite_json_number)
    except (ValueError, RecursionError) as error:
        raise ValueError("progress.json 需要有效的 JSON 内容。 / Use valid JSON in progress.json.") from error
    demand(isinstance(data, dict), "progress.json 必须是 JSON 对象。 / progress.json must contain a JSON object.")
    data.update(fields)

    try:
        updated = json_bytes(data)
        demand(local_file(workspace, "progress.json").read_bytes() == original,
               "progress.json 刚有改动，请重试。 / progress.json changed. Please try again.")
        write_atomic(path, updated)
    except (OSError, UnicodeError) as error:
        raise ValueError(f"无法保存 progress.json。 / Could not save progress.json. {error}") from error


def workspaces(root):
    local = root / "local"
    if local.is_symlink() or not local.is_dir():
        return []
    return sorted(path for path in local.iterdir() if not path.is_symlink()
                  and not (path / "scope.json").is_symlink() and (path / "scope.json").is_file())


def carry_over(workspace, name):
    name = name if valid_segment_name(name) else None
    result = dict(previous=name, label=name, available=False, units=[], untouched=[],
                  summary=dict(zh="读不到上一段的学习记录，可以跳过这条提醒。",
                               en="The previous segment’s learning record is unavailable. You can skip this reminder."))
    if name is None:
        return result
    previous = workspace.parent / name
    try:
        if previous.is_symlink() or not previous.is_dir() or previous.samefile(workspace):
            return result
        result["label"] = segment_label(previous)
        headings = learner.lesson_headings(previous)
        titles = headings["TEACHER.md"]
        if not titles:
            return result
        report = learner.progress(previous, headings)
    except (ValueError, OSError):
        return result

    units = [dict(unit=row["unit"], title=titles[row["unit"]], status=row["status"], reason=learner.carry_reason(row))
             for row in report["units"] if row["status"] in ("reteach", "consolidate")]
    untouched = [row["unit"] for row in report["units"] if row["status"] == "untouched"]
    label = " ".join(result["label"].splitlines())
    result.update(available=True, units=units, untouched=untouched, summary=carry_summary(label, units, untouched))
    return result


def carry_summary(label, units, untouched):
    zh, en = [], []
    for ids, zh_action, en_action in (
        ([row["unit"] for row in units if row["status"] == "reteach"], "需要补讲", "to revisit"),
        ([row["unit"] for row in units if row["status"] == "consolidate"], "需要巩固", "to consolidate"),
        (untouched, "还没做过题", "without an attempt"),
    ):
        if ids:
            names = ", ".join(ids)
            zh.append(f"{len(ids)} 个单元{zh_action}（{names}）")
            en.append(f"{len(ids)} {'unit' if len(ids) == 1 else 'units'} {en_action} ({names})")
    if not zh:
        return dict(zh=f"上一段 {label} 的单元都已掌握。", en=f"All units in the previous segment ({label}) are mastered.")
    return dict(zh=f"上一段 {label} 还有 {'，'.join(zh)}。", en=f"The previous segment ({label}) has {', '.join(en)}.")


def pack_info(workspace):
    path = workspace / "pack.json"
    if not (path.exists() or path.is_symlink()):
        return None
    data = json.loads(local_file(workspace, "pack.json").read_bytes())
    demand(isinstance(data, dict) and nonempty(data.get("id")) and nonempty(data.get("version")),
           "pack.json 缺少课程编号或版本。 / The pack ID or version is missing.")
    pending = data.get("pending")
    demand(isinstance(pending, list) and all(isinstance(item, dict) and nonempty(item.get("name")) for item in pending),
           "请检查 pack.json 的待补文件。 / Check the pending files in pack.json.")
    return {"id": data["id"], "version": data["version"], "pending": [item["name"] for item in pending]}


def changed_files(previous, current):
    return sorted(name for name in previous.keys() | current.keys() if previous.get(name) != current.get(name))


def scope_changes(workspace, scope, fingerprints=None):
    previous = scope.get("confirmed_inputs")
    if not isinstance(previous, dict):
        return []
    if fingerprints is None:
        # Validation can stop at a bad ref or a missing file. Still identify
        # every changed input that can be compared with the last confirmation.
        fingerprints = {}
        sources = scope.get("sources")
        for row in sources if isinstance(sources, list) else ():
            if isinstance(row, dict) and nonempty(row.get("file")):
                name = "inputs/" + row["file"]
                try:
                    fingerprints[name] = digest(local_file(workspace, name).read_bytes())
                except (OSError, ValueError):
                    pass
    current = confirmation_inputs(scope, fingerprints)
    return sorted({"scope.json" if name in ("sources", "targets") else name
                   for name in changed_files(previous, current)})


def guide_request_output(workspace, role, output_format):
    """Attach a verifiable file inventory to new reports in both request formats."""
    output = request_output(workspace, role, output_format)
    if output_format == "codex-command":
        # The command calls request --codex-prompt when the reviewer is dispatched.
        return output
    # The Codex prompt ends with the same JSON as the plain request. JSON
    # strings escape newlines, so a blank line can only be the prompt delimiter.
    prompt, separator, body = output.rpartition("\n\n")
    request = json.loads(body)
    bundle = lesson(workspace)
    demand(request["report"]["snapshot"] == bundle["snapshot"],
           "文件刚刚被编辑，请重新请求审查。 / Files changed. Request the review again.")
    request["report"]["fingerprints"] = bundle["fingerprints"]
    return prompt + separator + json_bytes(request).decode("utf-8")


def review_issues(workspace, bundle):
    try:
        verify(workspace, bundle)
    except (OSError, ValueError) as error:
        gate_error = str(error)
    else:
        return None

    needed, stale, changed, findings = [], [], set(), []
    older_snapshots = set()
    for role in ROLES:
        name = f"reviews/{role}.json"
        try:
            report = json.loads(review_path(workspace, role).read_bytes())
        except (OSError, ValueError):
            report = None
        if not isinstance(report, dict) or not nonempty(report.get("snapshot")):
            needed.append(name)
        elif report["snapshot"] != bundle["snapshot"]:
            stale.append(name)
            previous = report.get("fingerprints")
            if isinstance(previous, dict) and digest(json_bytes(previous)) == report["snapshot"]:
                changed.update(changed_files(previous, bundle["fingerprints"]))
            else:
                older_snapshots.add(report["snapshot"])
        elif report.get("verdict") == "pending" and not report.get("unresolved"):
            needed.append(name)
        elif isinstance(report.get("unresolved"), list):
            findings.extend(item for item in report["unresolved"] if nonempty(item))
    # A pre-inventory report can sometimes be explained by its old export.
    # Attribute changes only if those document hashes reproduce the full snapshot.
    if older_snapshots:
        for manifest in export_manifests(workspace, older_snapshots):
            previous = {**bundle["fingerprints"], **{name: manifest["sha256"][name] for name in DOCUMENTS}}
            if digest(json_bytes(previous)) == manifest["snapshot"]:
                changed.update(changed_files(previous, bundle["fingerprints"]))
    if needed or stale:
        return "request_reviews", stale, sorted(changed), needed + stale
    return "fix_findings", [], [], findings or [gate_error]


def export_manifests(workspace, snapshots):
    folder = workspace / "exports"
    if folder.is_symlink() or not folder.is_dir():
        return
    members = {*DOCUMENTS, "COVERAGE.md"}
    for path in folder.glob("*.zip"):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            with ZipFile(path) as archive:
                if sorted(archive.namelist()) != sorted(members | {"manifest.json"}):
                    continue
                manifest = json.loads(archive.read("manifest.json"))
                if not isinstance(manifest, dict) or not nonempty(manifest.get("snapshot")):
                    continue
                if manifest["snapshot"] not in snapshots:
                    continue
                hashes = manifest.get("sha256")
                if not (manifest.get("schema") == 1 and isinstance(hashes, dict) and hashes.keys() == members
                        and all(digest(archive.read(name)) == hashes[name] for name in members)):
                    continue
        except (BadZipFile, EOFError, OSError, ValueError, RuntimeError, zlib.error):
            continue
        yield manifest


def current_export(workspace, bundle):
    return any(manifest.get("basis") == bundle["basis"]
               and all(manifest["sha256"][name] == bundle["fingerprints"][name] for name in DOCUMENTS)
               for manifest in export_manifests(workspace, {bundle["snapshot"]}))

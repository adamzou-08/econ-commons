"""Read package metadata, review findings and verified export manifests."""
import json
import zlib
from zipfile import BadZipFile, ZipFile

from .course import DOCUMENTS, nonempty
from .portable import digest, json_bytes, local_file, local_path, write_atomic
from .review import ROLES, review_path, verify
from .workspace import confirmation_inputs, recorded_confirmation, selected_sources


def changed_files(previous, current):
    return sorted(name for name in previous.keys() | current.keys() if previous.get(name) != current.get(name))


def scope_changes(pack, scope, fingerprints=None):
    previous = recorded_confirmation(pack, scope)
    if not isinstance(previous, dict):
        return []
    try:
        sources = selected_sources(pack, scope)
    except ValueError:
        sources = {}
    if fingerprints is None:
        # Validation can stop at a bad ref or a missing file. Still identify
        # every changed input that can be compared with the last confirmation.
        fingerprints = {}
        for row in sources.values():
            if isinstance(row, dict) and nonempty(row.get("file")):
                name = "inputs/" + row["file"]
                try:
                    fingerprints[name] = digest(local_file(pack.home, name).read_bytes())
                except (OSError, ValueError):
                    pass
    current = confirmation_inputs(scope, sources, fingerprints, legacy=pack.legacy)
    changed = set(changed_files(previous, current))
    paths = {name for name in changed if name.startswith("inputs/")}
    if changed.intersection(("source_ids", "targets", "deferred")):
        paths.add("scope.json")
    if "sources" in changed:
        paths.add("scope.json" if pack.legacy or "source_ids" in changed else "course.json")
    return sorted(paths)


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
        except (OSError, ValueError, RecursionError):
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
                names = set(archive.namelist())
                if not members | {"manifest.json"} <= names:
                    continue
                manifest = json.loads(archive.read("manifest.json"))
                if not isinstance(manifest, dict) or not nonempty(manifest.get("snapshot")):
                    continue
                if snapshots is not None and manifest["snapshot"] not in snapshots:
                    continue
                hashes = manifest.get("sha256")
                # Newer packs add chat files and media; every member must still match the manifest.
                if not (manifest.get("schema") == 1 and isinstance(hashes, dict) and members <= hashes.keys()
                        and hashes.keys() == names - {"manifest.json"}
                        and all(digest(archive.read(name)) == hashes[name] for name in hashes)):
                    continue
        except (BadZipFile, EOFError, OSError, ValueError, RuntimeError, zlib.error):
            continue
        yield manifest


EXPORT_RECEIPT = "first-export.sha256"


def record_export(workspace, checksum):
    """Keep evidence when the learner moves their ZIP or restores an export-free backup."""
    path = local_path(workspace, EXPORT_RECEIPT)
    if not path.exists():
        write_atomic(path, (checksum + "\n").encode("ascii"))


def has_export(workspace):
    return local_path(workspace, EXPORT_RECEIPT).is_file() or next(export_manifests(workspace, None), None) is not None


def current_export(workspace, bundle):
    assets = set(bundle.get("figures", {}))
    return any(manifest.get("basis") == bundle["basis"]
               and {k for k in manifest["sha256"] if k.startswith("aids/")} == assets
               and all(manifest["sha256"].get(name) == bundle["fingerprints"][name] for name in assets.union(DOCUMENTS))
               for manifest in export_manifests(workspace, {bundle["snapshot"]}))

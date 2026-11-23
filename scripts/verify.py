"""Rebuild and check a fresh clone, with optional checks for the study-hub catalogue and Claude loader."""
import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import BadZipFile, ZipFile

if __name__ == "__main__" and not __package__:
    # Direct script execution starts with scripts/ on the import path.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.build_pro import COURSES, LANGS, MANIFEST, ROOT, build, require_path, select_catalogue
from scripts.site_bridge import from_built_page, with_pro
from tutormax.portable import digest, json_bytes, local_file, write_atomic
from tutormax.review import ROLES


def verify_kit(out, release, kit):
    path = local_file(out, kit["path"])
    data = path.read_bytes()
    if (len(data), digest(data)) != (kit["size"], kit["sha256"]):
        raise ValueError(f"{path.name} size or SHA-256 differs from release.json")
    with ZipFile(BytesIO(data)) as archive:
        names = archive.namelist()
        manifests = [name for name in names if name.count("/") == 1 and name.endswith(f"/{MANIFEST}")]
        if len(manifests) != 1:
            raise ValueError(f"{path.name} must contain one {MANIFEST} in its course folder")
        manifest_path = manifests[0]
        folder = manifest_path.split("/", 1)[0]
        require_path(folder, f"{path.name} course folder")
        manifest = json.loads(archive.read(manifest_path))
        identity = {"course": kit["course"], "lang": kit["lang"],
                    "version": release["version"], "mode": release["mode"]}
        if not isinstance(manifest, dict) or any(manifest.get(key) != value for key, value in identity.items()):
            raise ValueError(f"{path.name} manifest metadata differs from release.json")

        files = manifest.get("files")
        if not isinstance(files, dict):
            raise ValueError(f"{path.name} must list its files in {MANIFEST}")
        expected_names = [manifest_path] + [f"{folder}/{name}" for name in files]
        if sorted(names) != sorted(expected_names):
            raise ValueError(f"{path.name} member list differs from {MANIFEST}")
        for name, expected in files.items():
            require_path(name, f"{path.name} manifest member")
            content = archive.read(f"{folder}/{name}")
            if expected != {"size": len(content), "sha256": digest(content)}:
                raise ValueError(f"{path.name} member size or SHA-256 differs from {MANIFEST} · {name}")
        return len(files)


def verify_hub(hub, out):
    frozen = json.loads((ROOT / "pro/catalogue.json").read_bytes())
    if frozen != select_catalogue(hub):
        raise ValueError("The current study-hub registry differs from the frozen course metadata")
    original = from_built_page((hub / "dist/index.html").read_text(encoding="utf-8"))
    fragment = json.loads((out / "site/catalogue-fragment.json").read_bytes())
    merged = with_pro(original, fragment)
    if any(merged[k] != original[k] for k in original if k not in ("starter", "courses", "docs")):
        raise ValueError("Unexpected change outside the Pro catalogue")
    release = json.loads((out / "release.json").read_bytes())
    kits = release["kits"]
    expected = {(cid, lang) for cid in COURSES for lang in LANGS}
    if len(kits) != len(expected) or {(kit["course"], kit["lang"]) for kit in kits} != expected:
        raise ValueError("release.json must list one kit for each of the four course and language combinations")
    return {"site": "study-hub catalogue and prebuilt Pro ZIPs",
            "course_language_combinations": len(kits),
            "files_per_zip": [verify_kit(out, release, kit) for kit in kits]}


def verify_claude(binary):
    # The local SDK control handshake lists agents before any model/user turn.
    request = {"type": "control_request", "request_id": "demo-loader-check", "request": {"subtype": "initialize"}}
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, CLAUDE_CONFIG_DIR=tmp, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC="1",
                   DISABLE_AUTOUPDATER="1", ANTHROPIC_BASE_URL="http://127.0.0.1:1")
        cmd = [str(binary), "-p", "--input-format", "stream-json", "--output-format", "stream-json",
               "--verbose", "--setting-sources", "project", "--strict-mcp-config"]
        child = subprocess.run(cmd, cwd=ROOT, env=env, input=json.dumps(request) + "\n", capture_output=True,
                               encoding="utf-8", timeout=25, check=True)
    for line in child.stdout.splitlines():
        event = json.loads(line)
        payload = event.get("response", {}).get("response", {})
        if "agents" in payload:
            names = {a["name"] if isinstance(a, dict) else a for a in payload["agents"]}
            if set(ROLES).issubset(names):
                return {"version": payload.get("claude_code_version"), "loaded_project_roles": list(ROLES),
                        "model_reviews": "pending"}
    raise ValueError("Claude did not list both project roles in the initialize response")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hub", type=Path, help="check an existing study-hub build and the prebuilt Pro ZIPs")
    parser.add_argument("--claude", help="optional local Claude Code executable, path or PATH name")
    args = parser.parse_args()
    out = ROOT / "build"
    release = build(out)
    tests = unittest.defaultTestLoader.discover(str(ROOT / "tests"), pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=1).run(tests)
    if not result.wasSuccessful():
        return 1
    report = {"tests_passed": result.testsRun, "pro_kits": len(release["kits"]),
              "max_review_status": "pending independent model review of the original example"}
    if args.hub:
        report["upstream"] = verify_hub(args.hub.resolve(), out)
    if args.claude:
        report["claude_loader"] = verify_claude(args.claude)
    write_atomic(out / "verification.json", json_bytes(report))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, BadZipFile, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))

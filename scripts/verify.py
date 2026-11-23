"""Rebuild and check a fresh clone. Optional flags exercise the real site and Claude loader."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

if __name__ == "__main__" and not __package__:
    # Direct script execution starts with scripts/ on the import path.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.build_pro import COURSES, ROOT, build, select_catalogue
from scripts.site_bridge import from_built_page, with_pro
from tutormax.portable import json_bytes, write_atomic
from tutormax.review import ROLES


def verify_hub(hub, out):
    frozen = json.loads((ROOT / "pro/catalogue.json").read_bytes())
    if frozen != select_catalogue(hub):
        raise ValueError("The current study-hub registry differs from the frozen course metadata")
    original = from_built_page((hub / "dist/index.html").read_text(encoding="utf-8"))
    fragment = json.loads((out / "site/catalogue-fragment.json").read_bytes())
    merged = with_pro(original, fragment)
    if any(merged[k] != original[k] for k in original if k not in ("starter", "courses", "docs")):
        raise ValueError("Unexpected change outside the Pro catalogue")
    node = shutil.which("node")
    if not node:
        raise ValueError("Node.js is needed only for --hub")
    # Hand only Pro catalogue fields to the site's own selection functions.
    payload = {"courses": {k: {f: merged["courses"][k][f] for f in ("code", "short", "instructions", "prep_prompt")} for k in COURSES},
               "starter": {k: merged["starter"][k] for k in COURSES}, "docs": fragment["docs"]}
    child = subprocess.run([node, str(ROOT / "tests/site_contract.cjs"), str(hub), str(out)],
                           input=json.dumps(payload), capture_output=True, encoding="utf-8", check=True)
    rows = json.loads(child.stdout)
    if {(r["course"], r["lang"]) for r in rows} != {(c, lang) for c in COURSES for lang in ("en", "zh")}:
        raise ValueError("The site action did not cover the four expected combinations")
    for row in rows:
        path = out / "kits" / f"pro-{row['course']}-{row['lang']}.zip"
        with ZipFile(path) as archive:
            expected = {m["name"]: (out / "site" / m["path"]).read_bytes() for m in row["members"]}
            if expected != {name: archive.read(name) for name in archive.namelist()}:
                raise ValueError(f"Site-selected content differs from {path.name}")
    return {"site": "actual study-hub template, catalogue and download-selection functions",
            "course_language_combinations": len(rows), "files_per_zip": [len(r["members"]) for r in rows]}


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
    parser.add_argument("--hub", type=Path, help="read an already built sites/econ-study-hub")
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
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))

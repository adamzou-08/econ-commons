import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tutormax.course import OPTIONAL, new_pack, select_pack
from tutormax.portable import json_bytes
from tutormax.review import ROLES, template
from tutormax.workspace import demo, lesson


ROOT = Path(__file__).resolve().parents[1]


AI_TOOL_MARKERS = ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CODEX_THREAD_ID", "CODEX_SESSION_ID")


class TemporaryTestCase(unittest.TestCase):
    def setUp(self):
        # tests must behave the same whether or not they run inside Claude Code / Codex
        scrub = mock.patch.dict(os.environ, {})
        scrub.start()
        self.addCleanup(scrub.stop)
        for key in AI_TOOL_MARKERS:
            os.environ.pop(key, None)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.temp = Path(temporary.name)


def cli(*args, cwd=ROOT, input=None):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "tutormax", *map(str, args)],
                          capture_output=True, encoding="utf-8", cwd=cwd, input=input)


def copy_max_sources(destination):
    shutil.copytree(ROOT / "tutormax", destination / "tutormax", ignore=shutil.ignore_patterns("__pycache__"))


def save(path, data):
    path.write_bytes(json_bytes(data))


def example(parent):
    workspace = parent / "probability"
    demo(workspace)
    return workspace


def register(home, *rows):
    path = home / "course.json"
    course = json.loads(path.read_bytes())
    course["sources"].extend(rows)
    save(path, course)


def ready_setup(home, *, skip=True):
    path = home / "course.json"
    course = json.loads(path.read_bytes())
    if not any(row["kind"] == "syllabus" for row in course["sources"]):
        (home / "inputs/syllabus/outline.md").write_bytes(b"An original course outline.\n")
        course["sources"].append(dict(id="Outline", kind="syllabus", file="syllabus/outline.md"))
    course["cadence"] = dict(mode="topic")
    if skip:
        for key in OPTIONAL:
            course["setup"].setdefault(key, "skipped")
    save(path, course)


def start_pack(home, language="en", label=None):
    ready_setup(home)
    with mock.patch.dict(os.environ, {"CODEX_THREAD_ID": "test-author"}):
        return new_pack(home, language, label)


def report_fixtures(workspace, templates=None, pack_id=None):
    """Synthetic contract inputs for tests only. Never installed as real reviews."""
    pack = select_pack(workspace, pack_id)
    bundle = lesson(pack)
    for role in ROLES:
        report = template(bundle, role) if templates is None else templates[role]
        report.update(reviewer_session="test-fixture-" + role, verdict="pass")
        for i, item in enumerate(report["items"], 1):
            item.update(status="verified", evidence="Synthetic test evidence for " + item["id"])
            if role == "coverage-check":
                refs = bundle["targets"][item["id"]]["refs"]
                item.update(units=[f"U{i}"], questions=[f"Q{i}"], refs=refs,
                            claims=[{"unit": f"U{i}", "claim": "Synthetic result", **(refs[0] if refs else {})}])
        if role == "coverage-check":
            report["inventory"] = [{**target["refs"][0], "requirement": "Synthetic case", "covered_by": key}
                                   for key, target in bundle["targets"].items() if target["refs"]]
        for item in report.get("source_checks", []):
            item.update(read_range="sections 1 and 2", finding="Two specified targets in test fixture")
        save(pack.path / "reviews" / f"{role}.json", report)

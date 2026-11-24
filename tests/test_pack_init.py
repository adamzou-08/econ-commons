import hashlib
import json
import shutil
from datetime import datetime, timedelta
from zipfile import ZipFile

from scripts import build_pro
from tests._support import ROOT, TemporaryTestCase, cli, copy_max_sources, save


class PackInitTest(TemporaryTestCase):
    def test_both_course_imports_match_pro_and_record_sources(self):
        out = self.temp / "release"
        release = build_pro.build(out)
        kit = json.loads((ROOT / "pro/kit.json").read_bytes())
        for cid, language in (("econ0005", "zh"), ("econ0010", "en")):
            with self.subTest(course=cid):
                workspace = self.temp / cid
                options = ("--language", language) if language == "en" else ()
                result = cli("init", workspace, "--from-pack", cid, "--author-session", "test-author", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                manifest = json.loads((workspace / "pack.json").read_bytes())
                self.assertEqual((manifest["id"], manifest["version"]), (cid, kit["version"]))
                self.assertEqual(datetime.fromisoformat(manifest["imported_at"]).utcoffset(), timedelta(0))
                mine = [e for e in kit["entries"] if e.get("max") and e["course"] in ("common", cid)]
                self.assertEqual(manifest["pending"], [{"source": e["source"], "name": e["names"]["zh"], "max": e["max"]}
                                                       for e in mine if e["status"] == "gated"])
                pedagogy_names = {e["names"]["zh"] for e in mine if e["max"] == "pedagogy" and e["status"] == "ready"}

                zip_path = next(item["path"] for item in release["kits"]
                                if (item["course"], item["lang"]) == (cid, "zh"))
                with ZipFile(out / zip_path) as archive:
                    prefix = cid.upper() + " 前置资料包/"
                    expected = {}
                    for member in archive.namelist():
                        name = member[len(prefix):]
                        if name.startswith("06_教学方法/") or name in pedagogy_names:
                            expected[f"pedagogy/{name}"] = archive.read(member)
                        elif name.startswith(("07_", "08_", "09_公式表_", "10_章节笔记/")):
                            expected[f"inputs/reference/{name}"] = archive.read(member)
                copied = {p.relative_to(workspace).as_posix(): p.read_bytes() for folder in ("inputs", "pedagogy")
                          for p in (workspace / folder).rglob("*") if p.is_file()}
                self.assertEqual(copied, expected)
                self.assertEqual(manifest["files"], {name: {"sha256": hashlib.sha256(data).hexdigest()}
                                                     for name, data in copied.items()})
                guide = (workspace / "pedagogy.md").read_text(encoding="utf-8")
                self.assertIn("- `pedagogy/06_教学方法/讲法总纲.md`", guide)
                self.assertTrue(guide.endswith("## 我自己的补充 / My additions\n"))

                scope = json.loads((workspace / "scope.json").read_bytes())
                self.assertEqual(scope["course"], kit["courses"][cid]["title"])
                self.assertEqual((scope["language"], scope["author_session"]), (language, "test-author"))
                self.assertIs(scope["confirmed"], False)
                self.assertEqual(scope["targets"], [])
                sources = scope["sources"]
                self.assertTrue(all(source["kind"] == "reference" for source in sources))
                self.assertEqual(len({source["id"] for source in sources}), len(sources))
                self.assertCountEqual(["inputs/" + source["file"] for source in sources],
                                      [name for name in expected if name.startswith("inputs/")])

    def test_unknown_pack_fails_without_creating_workspace(self):
        workspace = self.temp / "unknown"
        result = cli("init", workspace, "--from-pack", "econ9999", "--author-session", "test-author")
        self.assertEqual(result.returncode, 1)
        self.assertIn("找不到课程包", result.stderr)
        self.assertIn("Unknown course pack 'econ9999'", result.stderr)
        self.assertFalse(workspace.exists())

    def test_missing_file_in_checkout_blocks_import(self):
        checkout = self.temp / "checkout"
        copy_max_sources(checkout)
        for folder in ("pro", "scripts"):
            shutil.copytree(ROOT / folder, checkout / folder, ignore=shutil.ignore_patterns("__pycache__"))
        relative = "pro/courses/econ0010/formula-sheet.md"
        (checkout / relative).unlink()
        workspace = self.temp / "missing-file"
        result = cli("init", workspace, "--from-pack", "econ0010", "--author-session", "test-author", cwd=checkout)
        self.assertEqual(result.returncode, 1)
        self.assertIn("课程包文件缺失", result.stderr)
        self.assertIn("Pack file is missing", result.stderr)
        self.assertIn(relative, result.stderr)
        self.assertFalse(workspace.exists())

    def test_existing_workspace_is_preserved(self):
        workspace = self.temp / "existing"
        workspace.mkdir()
        keep = workspace / "keep.txt"
        keep.write_bytes(b"existing work\n")
        result = cli("init", workspace, "--from-pack", "econ0005", "--author-session", "test-author")
        self.assertEqual(result.returncode, 1)
        self.assertIn("已存在", result.stderr)
        self.assertIn("already exists", result.stderr)
        self.assertEqual(list(workspace.iterdir()), [keep])
        self.assertEqual(keep.read_bytes(), b"existing work\n")

    def test_reviews_include_references_after_normal_lesson_preparation(self):
        workspace = self.temp / "lesson"
        created = cli("init", workspace, "--from-pack", "econ0005", "--author-session", "test-author")
        self.assertEqual(created.returncode, 0, created.stderr)
        check = cli("check", workspace)
        self.assertEqual(check.returncode, 1)
        self.assertIn("Confirm the scope", check.stderr)

        scope_path = workspace / "scope.json"
        scope = json.loads(scope_path.read_bytes())
        for primary in ("syllabus", "slides"):
            file = f"{primary}.md"
            (workspace / "inputs" / file).write_bytes(b"# Conditional probability\n")
            scope["sources"].append({"id": primary, "kind": primary, "file": file})
        scope.update(confirmed=True, targets=[{"id": "T1", "label": "Conditional probability",
                                               "refs": [{"source": "slides", "at": "1"}]}])
        save(scope_path, scope)
        for name, heading in (("TEACHER.md", "U1"), ("PRACTICE.md", "Q1"), ("ANSWERS.md", "Q1")):
            (workspace / name).write_bytes(f"## {heading} Conditional probability\n".encode("utf-8"))

        for role in ("coverage-check", "math-check"):
            with self.subTest(role=role):
                result = cli("request", workspace, role)
                self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(result.stdout)
                self.assertEqual(data["basis"], "syllabus+slides")
                self.assertEqual(data["report"]["verdict"], "pending")
                self.assertEqual(data["source_files"], {source["id"]: "inputs/" + source["file"]
                                                        for source in scope["sources"]})
                self.assertTrue(all((workspace / path).is_file() for path in data["source_files"].values()))

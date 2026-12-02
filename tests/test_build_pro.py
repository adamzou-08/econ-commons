import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from scripts import build_pro
from tests._support import ROOT, TemporaryTestCase, save
from tutormax.portable import digest


class BuildProTest(TemporaryTestCase):
    def test_site_zip_bytes_match_every_localised_member(self):
        out = self.temp / "out"
        release = build_pro.build(out)
        fragment = json.loads((out / "site/catalogue-fragment.json").read_bytes())
        self.assertEqual(len(release["kits"]), 4)
        for kit in release["kits"]:
            cid, lang = kit["course"], kit["lang"]
            prefix = cid.upper() + (" 前置资料包/" if lang == "zh" else " starter kit/")
            path = out / kit["path"]
            self.assertEqual(path.name, f"econ-commons-pro-{cid}-{lang}-{release['version']}.zip")
            self.assertEqual((path.stat().st_size, digest(path.read_bytes())), (kit["size"], kit["sha256"]))
            with ZipFile(path) as archive:
                self.assertIsNone(archive.testzip())
                expected = {}
                for entry in fragment["starter"][cid]:
                    if entry["lang"] not in (lang, "both"):
                        continue
                    self.assertEqual(set(entry), {"path", "name", "name_en", "zh", "en", "kind", "lang", "size"})
                    asset = (out / "site" / entry["path"]).read_bytes()
                    self.assertEqual(len(asset), entry["size"])
                    self.assertTrue(entry["path"].startswith(f"f/starter/{cid}/"))
                    name = entry["name"] if lang == "zh" else entry["name_en"]
                    expected[prefix + name] = asset
                    if entry["kind"] == "instructions":
                        self.assertEqual(asset.decode().strip(), fragment["courses"][cid]["instructions"][lang])
                    if entry["kind"] == "readme":
                        self.assertIn(b"ChatGPT", asset)
                        self.assertIn(b"Claude", asset)
                kit = json.loads((ROOT / "pro" / "kit.json").read_text(encoding="utf-8"))
                ready = [e for e in kit["entries"] if e["status"] == "ready"
                         and e["course"] in (cid, "common") and e["language"] in (lang, "both")]
                self.assertEqual(len(expected), len(ready))
                self.assertGreaterEqual(len(expected), 10)
                manifest_path = prefix + "manifest.json"
                manifest_bytes = archive.read(manifest_path)
                manifest = json.loads(manifest_bytes)
                self.assertEqual((manifest["version"], manifest["course"], manifest["lang"]),
                                 (release["version"], cid, lang))
                self.assertEqual(manifest["files"], {name[len(prefix):]: {"size": len(data), "sha256": digest(data)}
                                                     for name, data in expected.items()})
                expected[manifest_path] = manifest_bytes
                self.assertEqual({n: archive.read(n) for n in archive.namelist()}, expected)
                self.assertFalse(any(n.lower().endswith((".pdf", ".nb", ".docx")) for n in expected))
        for doc in fragment["docs"].values():
            self.assertTrue((out / "site" / doc["path"]).is_file())

    def test_pro_reproducible_and_course_specific(self):
        with patch.dict(os.environ):
            os.environ.pop("SOURCE_DATE_EPOCH", None)
            first = build_pro.build(self.temp / "one")
            second = build_pro.build(self.temp / "two")
        self.assertEqual(first, second)
        checksums = []
        for item in first["kits"]:
            path = item["path"]
            archive = (self.temp / "one" / path).read_bytes()
            self.assertEqual(archive, (self.temp / "two" / path).read_bytes())
            checksums.append(f"{digest(archive)}  {Path(path).name}")
            with ZipFile(self.temp / "one" / path) as zipped:
                self.assertEqual({info.date_time for info in zipped.infolist()}, {(2020, 1, 1, 0, 0, 0)})
                self.assertEqual(zipped.namelist(), sorted(zipped.namelist()))
        expected = ("\n".join(sorted(checksums, key=lambda line: line.split("  ")[1])) + "\n").encode("utf-8")
        for folder in ("one", "two"):
            self.assertEqual((self.temp / folder / first["checksums"]).read_bytes(), expected)
        catalogue = (ROOT / "pro/catalogue.json").read_bytes()
        self.assertEqual(catalogue, build_pro.catalogue_bytes(build_pro.read_kit(ROOT)))
        courses = json.loads(catalogue)
        self.assertEqual(set(courses), {"econ0005", "econ0010"})
        for course in courses.values():
            self.assertEqual(set(course), {"short", "code", "title", "topics"})
            self.assertTrue(all(set(t) == {"zh", "en", "slug"} for t in course["topics"]))
        root = self.temp / "one/site/f/starter"
        stats = (root / "econ0005/migration-demo/course-note.md").read_text(encoding="utf-8")
        maths = (root / "econ0010/migration-demo/course-note.md").read_text(encoding="utf-8")
        self.assertIn("slides", stats)
        self.assertIn("AMET", maths)
        self.assertNotEqual(stats, maths)

    def test_source_date_epoch_is_used_for_every_member(self):
        for epoch, timestamp in (("1704067201", (2024, 1, 1, 0, 0, 0)), ("0", (1980, 1, 1, 0, 0, 0))):
            with self.subTest(epoch=epoch), patch.dict(os.environ, {"SOURCE_DATE_EPOCH": epoch}):
                release = build_pro.build(self.temp)
                for item in release["kits"]:
                    with ZipFile(self.temp / item["path"]) as archive:
                        self.assertEqual({row.date_time for row in archive.infolist()}, {timestamp})

    def test_max_markers_do_not_change_release_artifacts(self):
        kit = build_pro.read_kit(ROOT)
        marked, unmarked = self.temp / "marked", self.temp / "unmarked"
        build_pro.build(marked)
        for entry in kit["entries"]:
            entry.pop("max", None)
        with patch.object(build_pro, "read_kit", return_value=kit):
            build_pro.build(unmarked)
        self.assertEqual({p.relative_to(marked): p.read_bytes() for p in marked.rglob("*") if p.is_file()},
                         {p.relative_to(unmarked): p.read_bytes() for p in unmarked.rglob("*") if p.is_file()})

    def test_release_rejects_mismatched_tag(self):
        kit = build_pro.read_kit(ROOT)
        expected = f"pro-v{kit['version']}"
        out = self.temp / "bad-tag"
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "scripts/build_pro.py", "--release",
             "--tag", expected + "-other", "--out", str(out)],
            cwd=ROOT, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"expected {expected}", result.stderr)
        self.assertFalse(out.exists())
        self.assertEqual(build_pro.build(out, tag=expected)["tag"], expected)

    def test_site_out_exports_release_bytes_and_download_index(self):
        out = self.temp / "build"
        site = self.temp / "site"
        site.mkdir()
        unrelated = site / "keep.txt"
        unrelated.write_bytes(b"Unrelated site asset\n")
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "scripts/build_pro.py", "--release",
             "--out", str(out), "--site-out", str(site)],
            cwd=ROOT, capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        release = json.loads((out / "release.json").read_bytes())
        expected_files = {"econ0005": {}, "econ0010": {}}
        expected_names = {"pro-downloads.json", "SHA256SUMS", unrelated.name}
        for kit in release["kits"]:
            path = out / kit["path"]
            data = path.read_bytes()
            self.assertEqual((site / path.name).read_bytes(), data)
            expected_files[kit["course"]][kit["lang"]] = {
                "name": path.name, "size": len(data), "sha256": digest(data),
            }
            expected_names.add(path.name)
        self.assertEqual({path.name for path in site.iterdir()}, expected_names)
        self.assertEqual(unrelated.read_bytes(), b"Unrelated site asset\n")
        self.assertEqual((site / "SHA256SUMS").read_bytes(), (out / "kits/SHA256SUMS").read_bytes())
        self.assertTrue(all(set(languages) == {"zh", "en"} for languages in expected_files.values()))
        self.assertEqual(json.loads((site / "pro-downloads.json").read_bytes()),
                         {"version": release["version"], "files": expected_files})

    def test_site_out_requires_a_release_build(self):
        out, site = self.temp / "build", self.temp / "site"
        with self.assertRaisesRegex(ValueError, "Use a release build to export site downloads"):
            build_pro.build(out, preview=True, site_out=site)
        self.assertFalse(out.exists())
        self.assertFalse(site.exists())


class ProGateTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.pro = self.temp / "pro"
        shutil.copytree(ROOT / "pro", self.pro)
        self.kit = json.loads((self.pro / "kit.json").read_bytes())
        # Gate tests add draft and gated fixtures, so they start from a 0.x kit whatever the real version is.
        self.kit["version"] = "0.9.0"
        save(self.pro / "kit.json", self.kit)
        self.out = self.temp / "out"

    def add_entry(self, source, name, data, *, course="common", language="both", status="ready"):
        if data is not None:
            path = self.pro / source
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.kit["entries"].append({
            "source": source, "names": {"zh": name, "en": name}, "course": course, "language": language,
            "status": status, "purpose": {"zh": "合成验收资料", "en": "Synthetic test document"},
        })
        save(self.pro / "kit.json", self.kit)

    def build(self, *, preview=False):
        return build_pro.build(self.out, root=self.temp, preview=preview)

    def finish_gated_entries(self):
        for entry in self.kit["entries"]:
            if entry["status"] == "gated":
                entry["status"] = "ready"
                if "generate" not in entry:
                    path = self.pro / entry["source"]
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(b"Synthetic ready document.\n")

    def test_zero_major_allows_gated_entries(self):
        self.kit["version"] = "0.9.0"
        self.add_entry("common/pending-test.md", "pending.md", None, status="gated")
        release = self.build()
        self.assertEqual(release["version"], "0.9.0")
        self.assertEqual(len(release["kits"]), 4)
        self.assertIn("common/pending-test.md", {entry["source"] for entry in release["pending"]})

    def test_one_and_higher_major_versions_report_all_gated_entries(self):
        self.add_entry("common/pending-test.md", "pending.md", None, status="gated")
        for version in ("1.0.0", "2.1.0-rc.1"):
            with self.subTest(version=version):
                self.kit["version"] = version
                save(self.pro / "kit.json", self.kit)
                message = rf"Version {re.escape(version)} requires all entries to be ready"
                with self.assertRaisesRegex(ValueError, message) as error:
                    self.build()
                for entry in self.kit["entries"]:
                    if entry["status"] == "gated":
                        self.assertIn(entry["source"], str(error.exception))
                self.assertFalse(self.out.exists())

    def test_one_major_rejects_drafts_even_in_preview(self):
        self.finish_gated_entries()
        self.kit["version"] = "1.0.0"
        self.add_entry("common/draft-test.md", "draft.md", b"Synthetic draft.\n", status="draft")
        for preview in (False, True):
            with self.subTest(preview=preview):
                with self.assertRaisesRegex(ValueError, r"common/draft-test\.md.*draft"):
                    self.build(preview=preview)
                self.assertFalse(self.out.exists())

    def test_one_major_builds_when_every_entry_is_ready(self):
        self.add_entry("common/pending-test.md", "pending.md", None, status="gated")
        self.finish_gated_entries()
        self.kit["version"] = "1.0.0"
        save(self.pro / "kit.json", self.kit)
        release = self.build()
        self.assertEqual(release["version"], "1.0.0")
        self.assertEqual(release["pending"], [])
        self.assertEqual(len(release["kits"]), 4)
        for kit in release["kits"]:
            with ZipFile(self.out / kit["path"]) as archive:
                name = next(member for member in archive.namelist() if member.endswith("/pending.md"))
                self.assertEqual(archive.read(name), b"Synthetic ready document.\n")

    def test_unlisted_file_is_ignored(self):
        unlisted = b"Unlisted fixture.\n"
        (self.pro / "common/unlisted.md").write_bytes(unlisted)
        for item in self.build()["kits"]:
            with ZipFile(self.out / item["path"]) as archive:
                self.assertFalse(any(name.endswith("/unlisted.md") for name in archive.namelist()))
                self.assertNotIn(unlisted, [archive.read(name) for name in archive.namelist()])
        self.assertFalse(any((self.out / "site").rglob("unlisted.md")))

    def test_archive_readback_blocks_an_extra_entry(self):
        make_zip = build_pro.make_zip

        def extra_member(members, timestamp):
            folder = next(iter(members)).split("/")[0]
            return make_zip({**members, f"{folder}/unlisted.txt": b"Extra"}, timestamp)

        with patch.object(build_pro, "make_zip", side_effect=extra_member):
            with self.assertRaisesRegex(ValueError, "differs from the whitelist"):
                self.build()
        self.assertFalse(self.out.exists())

    def test_missing_source_is_reported(self):
        path = self.pro / "common/workflow.md"
        path.rename(path.with_name("renamed.md"))
        with self.assertRaisesRegex(ValueError, r"Missing file: pro/common/workflow\.md"):
            self.build()
        self.assertFalse(self.out.exists())

    def test_invalid_max_marker_is_rejected(self):
        for marker in ("references", None, ["pedagogy"]):
            with self.subTest(marker=marker):
                self.kit["entries"][0]["max"] = marker
                save(self.pro / "kit.json", self.kit)
                with self.assertRaisesRegex(ValueError, r"invalid max field"):
                    build_pro.read_kit(self.temp)

    def test_missing_draft_source_is_reported_even_in_release(self):
        self.add_entry("common/draft.md", "draft.md", None, status="draft")
        with self.assertRaisesRegex(ValueError, r"Missing file: pro/common/draft\.md"):
            self.build()

    def test_privacy_blocks_packaged_text(self):
        fixtures = [
            ("e-mail address", "student@" + "school.invalid"),
            ("local path", "/" + "home" + "/student/slides.md"),
            ("private marker", "私人" + "题库"),
            ("course file link", "pluginfile" + ".php"),
        ]
        self.add_entry("common/private-test.md", "private-test.md", b"")
        for label, content in fixtures:
            with self.subTest(label=label):
                (self.pro / "common/private-test.md").write_bytes((content + "\n").encode("utf-8"))
                with self.assertRaisesRegex(ValueError, rf"private-test\.md:1: {label}"):
                    self.build()
                self.assertFalse(self.out.exists())

    def test_privacy_blocks_original_format_even_if_member_is_markdown(self):
        self.add_entry("common/source.pdf", "renamed.md", b"Synthetic test bytes\n")
        with self.assertRaisesRegex(ValueError, r"source\.pdf: course document type"):
            self.build()
        self.assertFalse(self.out.exists())

    def test_draft_and_gated_entries_respect_mode_course_and_language(self):
        self.add_entry("common/draft.md", "draft.md", b"Draft.\n",
                       status="draft", language="en", course="econ0005")
        self.add_entry("courses/pending.md", "future.md", b"Still gated.\n",
                       status="gated", language="en", course="econ0005")
        self.add_entry("common/pending-common.md", "pending-common.md", None, status="gated")
        for preview in (False, True):
            release = self.build(preview=preview)
            for item in release["kits"]:
                matches_scope = (item["course"], item["lang"]) == ("econ0005", "en")
                with ZipFile(self.out / item["path"]) as archive:
                    members = {name.split("/", 1)[1]: archive.read(name) for name in archive.namelist()}
                manifest = json.loads(members["manifest.json"])
                pending = {entry["source"] for entry in manifest["pending"]}
                self.assertIn("common/pending-common.md", pending)
                self.assertNotIn("pending-common.md", members)
                self.assertNotIn("future.md", members)
                self.assertEqual("courses/pending.md" in pending, matches_scope)
                self.assertEqual("draft.md" in members, preview and matches_scope)

    def test_markdown_links_are_verified_against_selected_zip_paths(self):
        fixtures = (
            '[Missing](file.md "title")\n',
            '![Missing](<assets/my photo.png>)\n',
            '[Missing][alias]\n\n[alias]:\n  ../outside.md\n',
            '> [Missing][alias]\n>\n> [alias]: ../outside.md\n',
            '<a href="missing.md">Read</a>\n',
            '[Outside](%2e%2e/02_WORKFLOW.md)\n',
            '` Unclosed code\n\n[Visible](missing.md)\n\n` Another paragraph\n',
            '`<!--` [Visible](missing.md)\n',
            '[Draft](draft.md)\n',
        )
        self.add_entry("common/draft.md", "draft.md", b"Draft target.\n", status="draft")
        self.add_entry("common/links.md", "links.md", b"")
        for markdown in fixtures:
            with self.subTest(markdown=markdown):
                (self.pro / "common/links.md").write_bytes(markdown.encode("utf-8"))
                with self.assertRaisesRegex(ValueError, r"links\.md has a Markdown link outside the package"):
                    self.build()
                self.assertFalse(self.out.exists())
        self.build(preview=True)

    def test_markdown_links_to_members_and_code_examples_pass(self):
        markdown = (
            "[Skill](../11_TEACHING_SKILL.md#start)\n"
            "[Sample](<my sample(1).md> 'title')\n"
            "[Reference][ref]\n\n[ref]: my%20sample(1).md?view=1\n\n"
            "<a href='../manifest.json'>Manifest</a>\n"
            "[Section](#local) and [external](https://example.org/readme.md)\n\n"
            "<!-- [Example](missing.md) -->\n"
            "`[Example](missing.md)`\n\n"
            "```md\n[Example](missing.md)\n```\n"
        )
        self.add_entry("common/linked.md", "docs/links.md", markdown.encode("utf-8"))
        self.add_entry("common/sample.md", "docs/my sample(1).md", b"Sample.\n")
        self.assertEqual(len(self.build()["kits"]), 4)

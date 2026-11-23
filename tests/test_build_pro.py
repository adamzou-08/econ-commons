import json
from zipfile import ZipFile

from scripts.build_pro import build
from tests._support import ROOT, TemporaryTestCase
from tutormax.portable import digest


class BuildProTest(TemporaryTestCase):
    def test_site_zip_bytes_match_every_localised_member(self):
        out = self.temp / "out"
        release = build(out)
        fragment = json.loads((out / "site/catalogue-fragment.json").read_bytes())
        self.assertEqual(len(release["kits"]), 4)
        for kit in release["kits"]:
            cid, lang = kit["course"], kit["lang"]
            prefix = cid.upper() + (" 前置资料包/" if lang == "zh" else " starter kit/")
            path = out / kit["path"]
            self.assertEqual((path.stat().st_size, digest(path.read_bytes())), (kit["size"], kit["sha256"]))
            with ZipFile(path) as archive:
                self.assertIsNone(archive.testzip())
                expected = {}
                for entry in fragment["starter"][cid]:
                    if entry["lang"] not in (lang, "both"):
                        continue
                    self.assertEqual(set(entry), {"path","name","name_en","zh","en","kind","lang","size"})
                    asset = (out / "site" / entry["path"]).read_bytes()
                    self.assertEqual(len(asset), entry["size"])
                    self.assertTrue(entry["path"].startswith(f"f/starter/{cid}/"))
                    name = entry["name"] if lang == "zh" else entry["name_en"]
                    expected[prefix + name] = asset
                    if entry["kind"] == "instructions":
                        self.assertEqual(asset.decode().strip(), fragment["courses"][cid]["instructions"][lang])
                self.assertEqual(len(expected), 10)
                self.assertEqual({n: archive.read(n) for n in archive.namelist()}, expected)
                self.assertFalse(any(n.lower().endswith((".pdf",".nb",".docx")) for n in expected))
        for doc in fragment["docs"].values():
            self.assertTrue((out / "site" / doc["path"]).is_file())

    def test_pro_reproducible_and_course_specific(self):
        first = build(self.temp / "one")
        second = build(self.temp / "two")
        self.assertEqual(first, second)
        courses = json.loads((ROOT / "pro/catalogue.json").read_bytes())
        self.assertEqual(set(courses), {"econ0005","econ0010"})
        for course in courses.values():
            self.assertEqual(set(course), {"short","code","title","topics"})
            self.assertTrue(all(set(t) == {"zh","en","slug"} for t in course["topics"]))
        root = self.temp / "one/site/f/starter"
        stats = (root / "econ0005/migration-demo/course-note.md").read_text(encoding="utf-8")
        maths = (root / "econ0010/migration-demo/course-note.md").read_text(encoding="utf-8")
        self.assertIn("slides", stats)
        self.assertIn("AMET", maths)
        self.assertNotEqual(stats, maths)

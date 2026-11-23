import json
from zipfile import ZipFile

from scripts import build_pro, verify
from tests._support import ROOT, TemporaryTestCase, save
from tutormax.portable import digest, json_bytes


class VerifyHubTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.out = self.temp / "build"
        self.hub = self.temp / "hub"
        self.release = build_pro.build(self.out)
        courses = json.loads((ROOT / "pro/catalogue.json").read_bytes())
        for cid, course in courses.items():
            directory = self.hub / "courses" / cid
            directory.mkdir(parents=True)
            save(directory / "course.json", {**course, "en": course["title"]})
        catalogue = {
            "site": {"courses": list(courses)}, "docs": {},
            "courses": {cid: {} for cid in courses}, "starter": {cid: [] for cid in courses},
        }
        dist = self.hub / "dist"
        dist.mkdir()
        (dist / "index.html").write_bytes(b"const CAT = " + json_bytes(catalogue).rstrip() + b";\n")

    def test_hub_reads_versioned_zip_paths_from_release_json(self):
        report = verify.verify_hub(self.hub, self.out)
        self.assertEqual(report["course_language_combinations"], 4)
        self.assertEqual(len(report["files_per_zip"]), 4)
        self.assertTrue(all(count > 0 for count in report["files_per_zip"]))

        kit = self.release["kits"][0]
        path = self.out / kit["path"]
        renamed = path.with_name(f"renamed-{self.release['version']}.zip")
        path.rename(renamed)
        kit["path"] = renamed.relative_to(self.out).as_posix()
        save(self.out / "release.json", self.release)
        self.assertEqual(verify.verify_hub(self.hub, self.out), report)

    def test_hub_rejects_files_that_differ_from_manifest(self):
        kit = self.release["kits"][0]
        path = self.out / kit["path"]
        with ZipFile(path) as archive:
            members = {name: archive.read(name) for name in archive.namelist()}
        manifest_path = next(name for name in members if name.endswith("/manifest.json"))
        folder = manifest_path.split("/", 1)[0]
        member_path = next(name for name in members if name != manifest_path)
        member_name = member_path.split("/", 1)[1]
        changed_data = b"\0" + members[member_path][1:]
        wrong_size = json.loads(members[manifest_path])
        wrong_size["files"][member_name]["size"] += 1
        cases = (
            ("missing", "member list", {name: data for name, data in members.items() if name != member_path}),
            ("extra", "member list", {**members, f"{folder}/extra.md": b"Extra.\n"}),
            ("same size, changed contents", "member size or SHA-256", {**members, member_path: changed_data}),
            ("incorrect recorded size", "member size or SHA-256", {**members, manifest_path: json_bytes(wrong_size)}),
        )
        for label, message, changed in cases:
            with self.subTest(label=label):
                data = build_pro.make_zip(changed, build_pro.zip_timestamp())
                path.write_bytes(data)
                # The outer checksum matches so the verifier must detect the inner mismatch.
                kit.update(size=len(data), sha256=digest(data))
                save(self.out / "release.json", self.release)
                with self.assertRaisesRegex(ValueError, rf"{message} differs from manifest\.json"):
                    verify.verify_hub(self.hub, self.out)

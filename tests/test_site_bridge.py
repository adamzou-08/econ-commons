import json

from scripts.build_pro import build
from scripts.site_bridge import with_pro
from tests._support import TemporaryTestCase


class SiteBridgeTest(TemporaryTestCase):
    def test_pro_merge_preserves_other_site_routes(self):
        out = self.temp / "build"
        build(out)
        fragment = json.loads((out / "site/catalogue-fragment.json").read_bytes())
        original = {"site": {"courses": ["econ0005", "econ0010", "other"]}, "packs": {"week": "unchanged"},
                    "courses": {cid: {"weeks":[1]} for cid in ("econ0005", "econ0010", "other")},
                    "starter": {"econ0005":[{"path":"f/starter/old.md"}], "econ0010":[], "other":[]},
                    "docs": {"old-pro":{"path":"f/starter/old.md"}, "week-one":{"path":"f/week1.md"}}}
        merged = with_pro(original, fragment)
        self.assertIn("old-pro", original["docs"])
        self.assertNotIn("old-pro", merged["docs"])
        self.assertEqual(merged["docs"]["week-one"], original["docs"]["week-one"])
        self.assertEqual(merged["packs"], original["packs"])
        self.assertEqual(merged["courses"]["other"], original["courses"]["other"])
        self.assertEqual(merged["courses"]["econ0005"]["weeks"], [1])
        original["docs"]["e05-formulas"] = {"path":"f/unrelated.md"}
        with self.assertRaisesRegex(ValueError, "already belongs"):
            with_pro(original, fragment)

"""Student-facing strings live in tutormax/locales; Chinese and English are kept apart."""
import json
import re
import unittest

from tests._support import ROOT

LOCALES = ROOT / "tutormax/locales"
CJK = re.compile(r"[　-〿㐀-鿿＀-￯]")
KEY_USE = re.compile(r"""\b(?:tr\(\s*\w+,\s*|text\(\s*|pair\(\s*)['"]([\w.]+)['"]""")


def load(lang):
    return json.loads((LOCALES / f"{lang}.json").read_text(encoding="utf-8"))


class LocaleTest(unittest.TestCase):
    def test_both_files_have_the_same_keys_and_placeholders(self):
        zh, en = load("zh"), load("en")
        self.assertEqual(sorted(zh), sorted(en))
        field = re.compile(r"(?<!\{)\{(\w+)")
        for key in zh:
            self.assertEqual(sorted(field.findall(zh[key])), sorted(field.findall(en[key])), key)

    def test_english_file_has_no_chinese(self):
        bad = {key: value for key, value in load("en").items() if CJK.search(value)}
        self.assertEqual(bad, {})

    def test_every_key_used_in_code_exists_and_none_is_orphaned(self):
        used = set()
        for path in (ROOT / "tutormax").rglob("*.py"):
            used |= set(KEY_USE.findall(path.read_text(encoding="utf-8")))
        keys = set(load("zh"))
        self.assertEqual(sorted(used - keys), [])
        self.assertEqual(sorted(keys - used), [])

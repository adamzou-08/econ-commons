"""Student-facing base strings live in tutormax/locales/<lang>.json; code refers to them by key.

Skills are not here: they are instructions to the AI, which speaks the learner's language.
"""
import json
from functools import lru_cache
from pathlib import Path

LANGS = ("zh", "en")


@lru_cache(maxsize=None)
def catalog(lang):
    return json.loads((Path(__file__).resolve().parent / "locales" / f"{lang}.json").read_text(encoding="utf-8"))


def tr(lang, message_key, **params):
    """One language; anything other than "en" reads the Chinese file."""
    lang = "en" if lang == "en" else "zh"
    # A {"zh": …, "en": …} value is read in the matching language.
    params = {name: value[lang] if isinstance(value, dict) and set(value) == set(LANGS) else value
              for name, value in params.items()}
    return catalog(lang)[message_key].format(**params)


def text(message_key, **params):
    """Both languages, as the {"zh": …, "en": …} pairs the guide passes around."""
    return {lang: tr(lang, message_key, **params) for lang in LANGS}


def pair(message_key, **params):
    both = text(message_key, **params)
    return both["zh"], both["en"]

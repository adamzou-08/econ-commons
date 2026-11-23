"""Merge the Pro demo into a study-hub catalogue in memory. No upstream writes."""
import json
import re


def from_built_page(html):
    marker = re.search(r"^const CAT =\s*", html, re.MULTILINE)
    if not marker:
        raise ValueError("Expected the study-hub const CAT catalogue")
    catalogue, end = json.JSONDecoder().raw_decode(html, marker.end())
    if not html[end:].lstrip().startswith(";"):
        raise ValueError("Unrecognised end of study-hub catalogue")
    return catalogue


def with_pro(catalogue, fragment):
    """Return a new catalogue. Replace only these courses' starter data and reader routes."""
    ids = set(fragment["starter"])
    if ids != set(fragment["courses"]) or not ids.issubset(catalogue["site"]["courses"]):
        raise ValueError("Pro course IDs must match installed study-hub courses")
    old_paths = {entry["path"] for cid in ids for entry in catalogue["starter"][cid]}
    # Old Pro notes have reader routes too. Remove only routes owned by replaced assets.
    docs = {key: value for key, value in catalogue["docs"].items() if value["path"] not in old_paths}
    for key, value in fragment["docs"].items():
        if key in docs and docs[key] != value:
            raise ValueError(f"Reader ID already belongs to another asset: {key}")
        docs[key] = value
    courses = dict(catalogue["courses"])
    for cid, fields in fragment["courses"].items():
        if set(fields) != {"instructions", "prep_prompt"}:
            raise ValueError(f"Unexpected course fields for {cid}")
        courses[cid] = {**courses[cid], **fields}
    return {**catalogue, "starter": {**catalogue["starter"], **fragment["starter"]}, "docs": docs, "courses": courses}

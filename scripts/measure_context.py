"""Compare UTF-8 response sizes on identical synthetic inputs. No token or cost estimates."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tutormax.course import init
from tutormax.pedagogy import MANIFEST, comparison_styles, start_draft
from tutormax.review import ROLES
from tutormax.style_test import SAMPLE, request
from tutormax.workspace import demo


def invoke(*args, root=ROOT):
    env = dict(os.environ, CODEX_THREAD_ID="measurement")
    return subprocess.check_output([sys.executable, "-X", "utf8", "-m", "tutormax", *map(str, args)],
                                   env=env, cwd=root)


def measure(folder, count, mode, root):
    home = folder / (mode[2:] or "text")
    init(home, "Geometry", "demo")
    sources = home / "inputs/pedagogy"
    sources.mkdir()
    for i in range(count):
        (sources / f"talk-{i:02d}.md").write_bytes(f"Lesson {i}. Explain the change before calculating.\n".encode())
    size, order = 0, []
    args = ["--plan"]
    for _ in range(count + 1):
        data = invoke("pedagogy", home, *args, *([mode] if mode else []), root=root)
        size += len(data)
        plan = json.loads((home / MANIFEST).read_bytes())
        row = next((item for item in plan["sources"] if item["status"] == "todo"), None)
        if row is None:
            if mode and json.loads(data)["next_source"] is not None:
                raise RuntimeError("Expected no remaining source")
            break
        if mode:
            received = json.loads(data)["next_source"]
            if any(row[k] != received[k] for k in ("file", "note", "id")):
                raise RuntimeError("Different next source")
        elif row["file"] not in data.decode("utf-8"):
            raise RuntimeError("Expected current source in default output")
        order.append(row["id"])
        (home / row["note"]).write_bytes(b"Ask for the direction of change.")
        args = ["--done-source", row["id"]]
    if len(order) != count or row is not None:
        raise RuntimeError("Incomplete plan")
    return size, order, (home / MANIFEST).read_bytes()


def compare(label, full, brief):
    print(f"{label}: {full} -> {brief} UTF-8 bytes ({1 - brief / full:.2%} reduction)")


def measure_workflow(folder, baseline):
    home = folder / "probability"
    demo(home)
    full = invoke("next", home, "--json", root=baseline)
    card = invoke("next", home, "--card", "--lang", "zh", root=baseline)
    brief = invoke("next", home, "--brief", "--lang", "zh")
    if json.loads(full)["current"]["sub"] != "request_reviews":
        raise RuntimeError("Run from a synced source tree")
    if json.loads(brief)["card"] != card.decode("utf-8").rstrip("\r\n"):
        raise RuntimeError("Different learner card")
    compare("next (JSON plus card)", len(full) + len(card), len(brief))
    totals = [0, 0]
    for role in ROLES:
        response = invoke("request", home, role, root=baseline)
        compact = invoke("request", home, role, "--brief")
        template = json.loads(response)["report"]
        reduced = json.loads(compact)["report"]
        if reduced != {k: v for k, v in template.items() if k not in ("unit_digests", "fingerprints")}:
            raise RuntimeError("Different review fields")
        totals[0] += len(response)
        totals[1] += len(compact)
    compare("three requests", *totals)


def measure_dispatch(folder, pack_id=None):
    """Keep the cost of optional teaching experiments separate from normal preparation."""
    home = folder / ("imported" if pack_id else "own")
    init(home, None if pack_id else "Geometry", "demo", from_pack=pack_id)
    start_draft(home, SAMPLE / "style_candidate.md")
    baseline, _, _ = comparison_styles(home, draft=True)
    run = request(home, SAMPLE / "style_cases.json", draft=True)
    packets = [p.read_bytes() for p in (run / "teach").glob("*.json")]
    styles = sum(len(json.loads(data)["teaching_style"].encode("utf-8")) for data in packets)
    print(f"optional trial ({pack_id or 'default'}): {len(baseline)} baseline bytes, "
          f"{sum(map(len, packets))} bytes across {len(packets)} requests, {styles} in teaching text")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=ROOT, help="Trusted local checkout to run for the old commands")
    parser.add_argument("--pack", help="Also measure the teaching requests for one ready-made course ID")
    args = parser.parse_args()
    baseline = args.baseline.resolve()
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        full, *original = measure(folder, 30, "--json", baseline)
        text, *default = measure(folder, 30, "", baseline)
        brief, *again = measure(folder, 30, "--brief", ROOT)
        if original != again or original != default:
            raise RuntimeError("Order or saved plan differs")
        compare("31 distillation responses (default text)", text, brief)
        compare("31 distillation responses (full JSON)", full, brief)
        measure_workflow(folder, baseline)
        measure_dispatch(folder)
        if args.pack:
            measure_dispatch(folder, args.pack)

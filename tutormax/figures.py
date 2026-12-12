"""Build pack-local Max teaching figures through the unmodified Pro CLI."""
import io
import json
import math
import re
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from .course import ROOT, course_lock, create_directory, select_pack
from .i18n import pair, text, tr
from .portable import digest, json_bytes, local_file, local_path, read_submission

OPTIONS = {"phase": ("A", "b", "x0", "mode", "steps", "names", "slider"),
           "grid": ("n", "prior", "sens", "spec", "labels"),
           "density": ("dist", "mu", "sigma", "lo", "hi", "rate", "from", "to", "names")}
UNIT = re.compile(r"U[1-9][0-9]{0,4}")
MARK = re.compile(r"[〔\[【]\s*(?:教具|aid)\s*(?!U\d)([A-Za-z0-9][A-Za-z0-9-]*)\s*[〕\]】]", re.I)
FOLDER = re.compile(r"(aids/U[1-9][0-9]{0,4}-(phase|grid|density)-[a-f0-9]{16})/figure\.svg")
HINTS = {"phase": r"相图|相平面|动态系统|线性系统|特征值|向量场|phase (?:plane|portrait|diagram)|linear systems?|eigenvalues?|vector field",
         "grid": r"贝叶斯|基准率|条件概率|bayes|base rate|\bconditional probability",
         "density": r"概率密度|正态分布|指数分布|均匀分布|density|(?:normal|exponential|uniform) distribution"}


def require(ok, key="figure.invalid"):
    if not ok:
        raise ValueError(" / ".join(pair(key)))


def renderer():
    # Ship Pro unchanged, including when running Max without -B.
    require(local_path(ROOT, "pro/common/pack_tool.py").is_file(), "figure.missing_tool")
    previous = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        from pro.common import pack_tool
    finally:
        sys.dont_write_bytecode = previous
    require(Path(pack_tool.__file__).resolve() == ROOT / "pro/common/pack_tool.py", "figure.missing_tool")
    return pack_tool


def register(sub):
    parser = sub.add_parser("aid", help=" / ".join(pair("figure.help")), allow_abbrev=False)
    parser.add_argument("workspace", metavar="COURSE", type=Path)
    parser.add_argument("kind", choices=tuple(OPTIONS))
    parser.add_argument("--pack", metavar="NN")
    parser.add_argument("--unit", required=True, metavar="U1")
    parser.add_argument("--json", action="store_true")
    for key in dict.fromkeys(name for names in OPTIONS.values() for name in names):
        parser.add_argument("--" + key)


def teaching_tools(targets, tools):
    recommended = []
    for item in targets:
        label = item["label"]
        for kind, pattern in HINTS.items():
            if not re.search(pattern, label, re.I):
                continue
            if kind == "grid" and re.search(r"undefined|not defined|zero.probability|zero denominator|无定义|未定义|没有定义|分母为零", label, re.I):
                continue
            if kind == "phase" and re.search(r"non[- ]?linear|非线性|[3-9]\s*[x×]\s*[3-9]", label, re.I):
                continue
            recommended.append(dict(target=item["id"], kind=kind))
    result = dict(suggested=recommended, action=text("figure.plan"))
    if tools and "sympy" in tools["choices"] and tools["available"]["sympy"]:
        result["algebra"] = text("figure.algebra")
    return result


def numbers(raw):
    values = [float(v) for v in re.split(r"[,;\s]+", raw.replace("−", "-").strip()) if v]
    require(all(math.isfinite(x) for x in values))
    return values


def validate(kind, params):
    """Allow only renderer inputs, including when replaying an untrusted readings file."""
    require(isinstance(params, dict) and params.keys() <= set(OPTIONS[kind]))
    for key, value in params.items():
        require(isinstance(value, str) and 0 < len(value) <= 256 and value.isprintable())
        if key in ("names", "labels"):
            labels = value.split(",")
            require(len(labels) == {"phase": 2, "grid": 4, "density": 1}[kind])
            require(all(re.fullmatch(r"[\w .()+%′'−-]{1,18}", word.strip()) for word in labels))
        elif key not in ("mode", "dist", "slider", "A", "b", "x0", "from", "to"):
            require(math.isfinite(float(value)))
    if kind == "phase":
        require(params.get("mode", "diff") in ("diff", "ode") and 1 <= int(params.get("steps", 3)) <= 20)
        matrix, b, seeds = numbers(params.get("A", "")), numbers(params.get("b", "0,0")), numbers(params.get("x0", ""))
        require(len(matrix) == 4 and len(b) == 2 and 2 <= len(seeds) <= 16 and len(seeds) % 2 == 0)
        if "slider" in params:
            match = re.fullmatch(r"(a[12][12]|b[12])=([-−\d.eE+]+):([-−\d.eE+]+)", params["slider"])
            require(match)
            key, low, high = match.groups()
            values = dict(zip(("a11", "a12", "a21", "a22", "b1", "b2"), matrix + b))
            lo, hi = numbers(low + "," + high)
            require(lo < hi and lo <= values[key] <= hi)
    elif kind == "grid":
        n = int(params.get("n", 1000))
        p, sens, spec = (float(params.get(k, -1)) for k in ("prior", "sens", "spec"))
        require(10 <= n <= 2500 and all(0 <= x <= 1 for x in (p, sens, spec)))
        yes = math.floor(n * p + 0.5)
        require(math.floor(yes * sens + 0.5) + math.floor((n - yes) * (1 - spec) + 0.5) > 0, "figure.empty")
    else:
        dist = params.get("dist", "normal")
        shapes = {"normal": {"mu", "sigma"}, "uniform": {"lo", "hi"}, "exp": {"rate"}}
        require(dist in shapes and params.keys() <= shapes[dist] | {"dist", "from", "to", "names"})
        require("from" in params or "to" in params)
        lo, hi = [float(params.get(k, default).replace("−", "-").replace("∞", "inf"))
                  for k, default in (("from", "-inf"), ("to", "inf"))]
        require(lo < hi)
        # Pro clamps live sliders to the plotted window. Keep tail examples static.
        if dist == "normal":
            mu, sd = float(params.get("mu", 0)), float(params.get("sigma", 1))
            return mu - 4 * sd <= lo < hi <= mu + 4 * sd
        if dist == "exp":
            return 0 <= lo < hi <= 5 / float(params.get("rate", 1))
        return float(params.get("lo", 0)) <= lo < hi <= float(params.get("hi", 1))
    return True


def grid_page(page, lang):
    # Sliders can leave an empty conditioning set, even when the initial grid is valid.
    # If a later Pro version changes the template, fall back to its static figure.
    marker = "tp(T.l3,w)"
    if page.count(marker) != 1:
        return None
    empty = json.dumps(tr(lang, "figure.undefined"))
    rounded = json.dumps(tr(lang, "figure.rounded"))
    return page.replace(marker, "(pos ? tp(T.l3,w) : den ? " + rounded + " : " + empty + ")")


def phase_text(page, details, lang):
    """The spectral rate need not be the one-step Euclidean distance ratio."""
    payload = re.search(r"^const P=(.*);$", page, re.MULTILINE)
    require(payload)
    labels = json.loads(payload.group(1))["T"]
    for key, message in (("d_spiral_in", "figure.discrete_in"), ("d_spiral_out", "figure.discrete_out"),
                         ("o_spiral_in", "figure.continuous_in"), ("o_spiral_out", "figure.continuous_out")):
        original, label = labels[key], tr(lang, message)
        # Only replace the rendered verdict. Keep eigenvalues, trajectories and all calculations intact.
        pattern = re.escape(original).replace(re.escape("{r}"), r"\S+").replace(re.escape("{re}"), r"\S+")
        details = [re.sub(pattern, label, line) for line in details]
        page = page.replace(json.dumps(original, ensure_ascii=False), json.dumps(label, ensure_ascii=False))
    return page, details


def render(kind, unit, lang, params):
    require(kind in OPTIONS and UNIT.fullmatch(unit) and lang in ("zh", "en"))
    tool = renderer()
    stdout, stderr = io.StringIO(), io.StringIO()
    try:
        live = validate(kind, params)
        with tempfile.TemporaryDirectory() as tmp:
            args = ["aid", kind, "--lang", lang, "-o", str(Path(tmp) / "figure")]
            args += ["--" + k + "=" + v for k, v in sorted(params.items())]
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = tool.main(args)
            require(code == 0)
            files = {"figure.svg": (Path(tmp) / "figure.svg").read_bytes().replace(b"\r\n", b"\n")}
            if live:
                page = (Path(tmp) / "figure.html").read_text(encoding="utf-8")
                if kind == "grid":
                    page = grid_page(page, lang)
                if page:
                    files["figure.html"] = page.encode("utf-8")
    except (ArithmeticError, SystemExit, StopIteration, IndexError):
        raise ValueError(" / ".join(pair("figure.invalid"))) from None

    aid = tool.AID_IDS[kind]
    mark = ("〔教具 " + aid + "〕") if lang == "zh" else ("[aid " + aid + "]")
    lines = stdout.getvalue().splitlines()
    index = next((i for i, line in enumerate(lines) if line.startswith(mark + " ")), -1)
    require(0 <= index < len(lines) - 1)
    reading = lines[index + 1]
    details = [line[2:] for line in lines[index + 2:] if line.startswith("- ")]
    require(details and reading.startswith(("读图：", "Reading:")))
    if kind == "phase":
        page, details = phase_text(files["figure.html"].decode("utf-8"), details, lang)
        files["figure.html"] = page.encode("utf-8")
    report = dict(schema=1, unit=unit, kind=kind, id=aid, lang=lang, params=params,
                  reading=reading, calculations=details, sha256={k: digest(v) for k, v in files.items()})
    files["readings.json"] = json_bytes(report)
    folder = f"aids/{unit}-{kind}-{digest(files['readings.json'])[:16]}"
    snippet = f"{mark} {folder}/figure.svg"
    if live:
        snippet += f" · {folder}/figure.html"
    return dict(report, folder=folder, snippet=snippet + "\n" + reading), files


def aid_command(args):
    with course_lock(args.workspace) as (_, data):
        pack = select_pack(args.workspace, args.pack, data=data)
        from .workspace import read_scope
        lang = read_scope(pack)[1]["language"]
        keys = {name for names in OPTIONS.values() for name in names}
        params = {k: v for k, v in vars(args).items() if k in keys and v is not None}
        result, files = render(args.kind, args.unit, lang, params)
        folder = local_path(pack.path, result["folder"])
        if folder.exists():
            require(all(local_file(folder, k).read_bytes() == v for k, v in files.items()), "figure.changed")
        else:
            create_directory(folder, files, [])
    if args.json:
        print(json_bytes(result).decode("utf-8"), end="")
    else:
        print(result["snippet"])
        print(tr(lang, "figure.place"))
    return 0


def collect(pack, teacher, language, style):
    """Replay just the cited figures. Export the verified bytes, never walk the directory."""
    figures, hashes = {}, {}
    if "aids/" not in teacher and not MARK.search(teacher):
        return figures, hashes
    tool = renderer()
    ledger = tool.unit_aids(teacher)
    errors, _ = tool.ledger_check((style or b"").decode("utf-8"), teacher)
    if errors:
        raise ValueError(" / ".join(pair("figure.ledger")) + " " + " ".join(errors))
    lines = teacher.splitlines()
    unit = None
    for i, line in enumerate(lines):
        if line.startswith(("# ", "## ")):
            heading = re.match(r"## (U[1-9][0-9]*)(?:\s|$)", line)
            unit = heading.group(1) if heading else None
        marked = {m.lower() for m in MARK.findall(line)} & set(tool.AID_IDS.values())
        if not marked and not re.search(r"\baids/U\d", line):
            continue
        location = FOLDER.search(line)
        require(unit and UNIT.fullmatch(unit) and location and i + 1 < len(lines), "figure.ledger")
        folder, kind = location.groups()
        intended = folder.split("/")[1].split("-")[0]
        if intended != unit:
            raise ValueError(" / ".join(pair("figure.wrong_unit", intended=intended, actual=unit)))
        require(marked == {tool.AID_IDS[kind]} and tool.AID_IDS[kind] in ledger.get(int(unit[1:]), ()), "figure.ledger")
        reading_file = local_file(pack.path, folder + "/readings.json")
        data = read_submission(reading_file)
        result, files = render(kind, unit, language, data.get("params"))
        require(folder == result["folder"], "figure.changed")
        require(line.strip() + "\n" + lines[i + 1].strip() == result["snippet"], "figure.mismatch")
        for name, contents in files.items():
            relative = folder + "/" + name
            path = local_file(pack.path, relative)
            require(path.stat().st_size == len(contents) and path.read_bytes() == contents, "figure.changed")
            hashes[relative] = digest(contents)
            if name != "readings.json":
                figures[relative] = contents
    return figures, hashes

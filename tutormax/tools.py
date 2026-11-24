"""Describe and run Max's optional local tools."""
import ast
import os
import stat
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from .course import demand, edit_course, read_course
from .doctor import available_module, manim_launcher
from .portable import is_link, json_bytes, local_file


DESCRIPTIONS = {
    "sympy": dict(zh="核对代数和微积分的结果。", en="Check algebra and calculus results."),
    "manim": dict(zh="把教案里的「看见」块做成短动画。", en="Turn the visual part of a lesson into a short animation."),
    "mathematica": dict(zh="做符号和数值计算、画函数图。", en="Symbolic and numerical maths, and function plots."),
}
WOLFRAM = ("wolframscript", "WolframKernel", "MathKernel")


def availability():
    import shutil
    return dict(sympy=available_module("sympy"), manim=bool(manim_launcher()),
                mathematica=any(shutil.which(name) for name in WOLFRAM))


def install_command(name, windows=False):
    python = "py -3" if windows else "python3"
    return f"{python} -m pip install --user {name}"


def install_steps(name):
    if name == "mathematica":
        text = dict(zh="需要学校或个人的 Mathematica / Wolfram Engine 授权：按 Wolfram 官网的说明安装，再运行 `wolframscript -activate` 登录激活（账号密码由你自己输入）。",
                    en="Needs a Mathematica or Wolfram Engine licence from your school or yourself: install it from the Wolfram website, then run `wolframscript -activate` (you type your own account details).")
        return [text]
    unix = f"macOS / Linux · {install_command(name)}"
    windows = f"Windows · {install_command(name, windows=True)}"
    steps = [dict(zh=unix, en=unix), dict(zh=windows, en=windows)]
    if name == "manim":
        steps.extend([
            dict(zh="macOS 安装失败时，先运行下面的命令，再重试 Manim 安装。",
                 en="If installation fails on macOS, run the following command, then try installing Manim again."),
            dict(zh="brew install cairo pango pkg-config", en="brew install cairo pango pkg-config"),
            dict(zh="用 MathTex 显示公式需要 LaTeX。普通动画可以直接做。",
                 en="Install LaTeX to display formulas with MathTex. You can make regular animations without it."),
        ])
    return steps


def show_lines(lines, lang=None, file=None, indent=""):
    languages = (lang,) if lang else ("zh", "en")
    for line in lines:
        print(indent + " / ".join(dict.fromkeys(line[key] for key in languages)), file=file)


def show_json(data):
    print(json_bytes(data).decode("utf-8"), end="")


def saved_choices(settings):
    choices = settings.get("tools", {}).get("choices")
    if not isinstance(choices, list):
        return None
    return sorted({name for name in choices if isinstance(name, str) and name in DESCRIPTIONS})


def tool_summary(settings):
    present = availability()
    choices = saved_choices(settings) or []
    result = dict(choices=choices, available=present)
    hints = {}
    for name in choices:
        if not present[name]:
            if name == "mathematica":
                hints[name] = install_steps(name)[0]
                continue
            command = install_command(name, windows=os.name == "nt")
            hints[name] = dict(zh=f"还未安装 {name}，请运行 `{command}`。",
                               en=f"Install {name} by running `{command}`.")
    if hints:
        result["install_hints"] = hints
    return result


def record_choices(workspace, choose):
    demand(workspace is not None, "请用 --workspace 指定工作区。 / Give the workspace with --workspace.")
    names = sorted({name.strip() for name in choose.split(",")}) if choose is not None else []
    for name in names:
        demand(name, "工具名 '' 无效，请填写 sympy、manim、mathematica 或 other:名称。 / Unknown tool ''. "
                     "Use sympy, manim, mathematica or other:NAME.")
    choices = [name for name in names if not name.startswith("other:")]
    other = sorted({name[6:].strip().strip('"') for name in names if name.startswith("other:")})
    for name in choices:
        demand(name in DESCRIPTIONS, f"工具名 {name!r} 无效，请填写 sympy、manim、mathematica 或 other:名称。 / "
                                     f"Unknown tool {name!r}. Use sympy, manim, mathematica or other:NAME.")
    for name in other:
        demand(name and len(name) <= 60 and "\n" not in name,
               "其他工具的名称请写 1–60 字。 / Name another tool in 1-60 characters.")
    present = availability()
    with edit_course(workspace) as course:
        tools = course.setdefault("tools", {})
        tools["choices"] = choices
        tools["other"] = other
        tools["available"] = {name: present[name] for name in choices}
        tools["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        course["setup"]["tools"] = "done"
    return choices + [f"other:{name}" for name in other]


def tools_command(args):
    workspace = args.workspace
    present = availability()
    details = {name: dict(available=present[name], description=description, install=install_steps(name))
               for name, description in DESCRIPTIONS.items()}
    report = dict(schema=1, workspace=str(workspace) if workspace is not None else None,
                  choices=None, tools=details, error=None)
    saving = args.choose is not None or args.none
    try:
        if saving:
            report["choices"] = record_choices(workspace, args.choose)
        elif workspace is not None:
            _, settings = read_course(workspace)
            report["choices"] = saved_choices(settings)
    except (OSError, ValueError) as error:
        report["error"] = str(error)

    if args.json:
        show_json(report)
    elif report["error"] is not None:
        print(report["error"], file=sys.stderr)
    else:
        if report["choices"] is not None:
            names = ", ".join(report["choices"])
            label = dict(zh="已保存选择", en="Saved choices") if saving else dict(zh="当前选择", en="Current choices")
            show_lines([dict(zh=f'{label["zh"]} · {names or "无"}', en=f'{label["en"]} · {names or "None"}')], args.lang)
        for name, item in details.items():
            if saving and (name not in report["choices"] or item["available"]):
                continue
            status = dict(zh="可用", en="Available") if item["available"] else dict(zh="未安装", en="Unavailable")
            show_lines([status], args.lang, indent=f"{name} · ")
            show_lines([item["description"], *item["install"]], args.lang, indent="  ")
    return int(report["error"] is not None)


MATH_NAMES = (
    "Symbol", "Function", "Integer", "Float", "Rational", "pi", "E", "I", "oo", "zoo", "nan",
    "Abs", "sign", "sqrt", "root", "exp", "log", "ln", "sin", "cos", "tan", "sec", "csc", "cot",
    "asin", "acos", "atan", "atan2", "sinh", "cosh", "tanh", "asinh", "acosh", "atanh",
    "floor", "ceiling", "Min", "Max", "factorial", "binomial", "Derivative", "Integral", "Sum", "Product",
    "diff", "integrate", "limit",
)
MATH_SYNTAX = (ast.Expression, ast.Name, ast.Load, ast.Tuple, ast.BinOp, ast.UnaryOp,
               ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.BitXor, ast.UAdd, ast.USub)


def validate_expression(text):
    demand(len(text) <= 2000, "每个表达式最多 2000 个字符。 / Use up to 2,000 characters per expression.")
    tree = ast.parse(text.strip(), mode="eval")
    # The SymPy parser evaluates its translation. Limit the input before it
    # can turn strings or general Python syntax into executable expressions.
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            allowed = isinstance(node.func, ast.Name)
        elif isinstance(node, ast.Constant):
            allowed = type(node.value) in (int, float, complex)
        else:
            allowed = isinstance(node, MATH_SYNTAX)
        demand(allowed, "请使用数字、变量、数学函数和运算符。 / Use numbers, variables, math functions and operators.")


def compare_expressions(expr_a, expr_b):
    report = dict(schema=1, status=None, difference=None, error=None, install=[])
    try:
        if not available_module("sympy"):
            raise ImportError("sympy")
        import sympy
        from sympy.parsing.sympy_parser import convert_xor, parse_expr, standard_transformations
    except ImportError:
        report.update(error="当前的 Python 无法加载 SymPy。 / This Python cannot load SymPy.", install=install_steps("sympy"))
        return 2, report

    namespace = {name: getattr(sympy, name) for name in MATH_NAMES if hasattr(sympy, name)}
    namespace["__builtins__"] = {}
    transformations = standard_transformations + (convert_xor,)
    expressions = []
    for label, text in (("A", expr_a), ("B", expr_b)):
        try:
            validate_expression(text)
            expression = parse_expr(text, global_dict=namespace, transformations=transformations)
            demand(isinstance(expression, sympy.Expr),
                   "每边都需要一个数学表达式。 / Give one mathematical expression on each side.")
        except Exception as error:
            # SymPy can raise several types of parse or evaluation error.
            report["error"] = f"请检查表达式 {label}。 / Check expression {label}. {error}"
            return 1, report
        expressions.append(expression)

    try:
        difference = sympy.simplify(expressions[0] - expressions[1])
        status = "unknown"
        if difference == 0 or difference.is_zero is True:
            status = "equal"
        elif difference.is_zero is False or (difference.is_number and difference.is_finite is True
                                             and difference.equals(0) is False):
            status = "different"
        report.update(status=status, difference=str(difference))
    except Exception as error:
        report["error"] = f"无法化简两式的差。 / Could not simplify the difference. {error}"
        return 1, report
    return 0, report


def sym_check_command(expr_a, expr_b, as_json):
    code, report = compare_expressions(expr_a, expr_b)
    if as_json:
        show_json(report)
    elif report["error"] is not None:
        print(report["error"], file=sys.stderr)
        show_lines(report["install"], file=sys.stderr)
    else:
        explanations = {
            "equal": "两式恒等。 / The expressions are identical.",
            "different": "两式的差不为零。 / The difference is nonzero.",
            "unknown": "目前无法判断两式是否恒等。 / Could not determine whether the expressions are identical.",
        }
        print(f'{report["status"]} · {explanations[report["status"]]}')
        print(f'化简后的差 / Simplified difference · {report["difference"]}')
    return code


def scene_path(workspace, scene_file):
    relative = Path(scene_file)
    try:
        if relative.is_absolute() or relative.parts[:1] != ("animations",):
            relative = relative.absolute().relative_to(workspace)
        demand(relative.parts[:1] == ("animations",) and relative.suffix == ".py", "animations/*.py")
        path = local_file(workspace, relative.as_posix())
        path.resolve().relative_to(workspace.resolve() / "animations")
    except (ValueError, OSError) as error:
        raise ValueError("请选择工作区 animations/ 中的普通 .py 文件。 / "
                         f"Choose a regular .py file under the workspace's animations/ folder. {error}") from error
    return path


def video_inventory(media, *, check_links=False):
    videos = {}
    if media.is_symlink():
        return videos
    for path in media.rglob("*"):
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if is_link(info):
            demand(not check_links, "请使用没有符号链接的 media 文件夹。 / Use a media folder without symlinks.")
            continue
        if (stat.S_ISREG(info.st_mode) and path.suffix.lower() in (".mp4", ".mov", ".webm", ".gif")
                and "partial_movie_files" not in path.relative_to(media).parts):
            videos[path] = (info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    return videos


def animate_command(workspace, scene_file, scene, quality):
    demand(workspace.is_dir() and not workspace.is_symlink(),
           "请选择实际的工作区目录。 / Choose the workspace folder itself.")
    workspace = workspace.absolute()
    source = scene_path(workspace, scene_file)
    demand(scene is None or scene.isidentifier(), "请填写 Manim 场景的类名。 / Use the Manim scene's class name.")
    launcher = manim_launcher()
    if not launcher:
        print("未找到 Manim。 / Manim is unavailable.", file=sys.stderr)
        show_lines(install_steps("manim"), file=sys.stderr)
        return 2

    media = workspace / "media"
    demand(not media.is_symlink() and (not media.exists() or media.is_dir())
           and media.resolve() == workspace.resolve() / "media",
           "请使用工作区内的普通 media 文件夹。 / Use a regular media folder inside the workspace.")
    before = video_inventory(media, check_links=True)
    arguments = [*launcher, "-q", {"low": "l", "medium": "m"}[quality], "--media_dir", str(media), str(source)]
    if scene is not None:
        arguments.append(scene)
    try:
        result = subprocess.run(arguments, check=False)
    except OSError as error:
        raise ValueError(f"无法启动 Manim。 / Could not start Manim. {error}") from error
    if result.returncode == 0:
        try:
            rendered = video_inventory(media)
        except OSError:
            rendered = {}
        updated = sorted(path for path, signature in rendered.items() if signature != before.get(path))
        if updated:
            for path in updated:
                print(f"生成的视频 / Rendered video · {path}")
        else:
            print(f"请在此目录查看 Manim 的结果 / Check Manim's results in this folder · {media}")
    return result.returncode

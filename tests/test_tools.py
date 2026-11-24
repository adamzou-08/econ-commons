import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from types import ModuleType
from unittest.mock import MagicMock, Mock, patch

from tests._support import TemporaryTestCase, cli, example, report_fixtures, save, start_pack
from tutormax.cli import main
from tutormax.portable import write_atomic
from tutormax.course import init, select_pack
from tutormax.workspace import confirm_scope


def run_command(*args):
    argv = ["tutormax", *map(str, args)]
    output, errors = io.StringIO(), io.StringIO()
    with patch.object(sys, "argv", argv), redirect_stdout(output), redirect_stderr(errors):
        code = main()
    return subprocess.CompletedProcess(argv, code, output.getvalue(), errors.getvalue())


class ToolsTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        modules = patch("tutormax.doctor.find_spec", return_value=None)
        commands = patch("tutormax.doctor.shutil.which", return_value=None)
        self.find_spec = modules.start()
        self.which = commands.start()
        self.addCleanup(modules.stop)
        self.addCleanup(commands.stop)
        self.workspace = self.temp / "course"
        init(self.workspace, "Practice", "tool-test")
        self.progress = self.workspace / "course.json"

    def test_list_with_command_or_module_available(self):
        self.find_spec.side_effect = lambda name: object() if name == "sympy" else None
        self.which.side_effect = lambda name: name + "-on-path" if name in ("manim", "wolframscript") else None
        result = run_command("tools", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(set(report), {"schema", "workspace", "choices", "tools", "error"})
        self.assertEqual(report["schema"], 1)
        self.assertIsNone(report["workspace"])
        self.assertIsNone(report["choices"])
        self.assertIsNone(report["error"])
        self.assertEqual(set(report["tools"]), {"sympy", "manim", "mathematica"})
        mathematica = report["tools"]["mathematica"]
        self.assertIs(mathematica["available"], True)
        self.assertIn("wolframscript -activate", mathematica["install"][0]["en"])
        for name in ("sympy", "manim"):
            tool = report["tools"][name]
            self.assertEqual(set(tool), {"available", "description", "install"})
            self.assertIs(tool["available"], True)
            for lang in ("zh", "en"):
                self.assertTrue(tool["description"][lang])
                self.assertIn(f"python3 -m pip install --user {name}", tool["install"][0][lang])
                self.assertIn(f"py -3 -m pip install --user {name}", tool["install"][1][lang])
        self.find_spec.assert_called_once_with("sympy")

        self.which.side_effect = None
        self.find_spec.side_effect = lambda name: object() if name == "manim" else None
        report = json.loads(run_command("tools", "--json").stdout)
        self.assertIs(report["tools"]["manim"]["available"], True)
        self.assertIs(report["tools"]["sympy"]["available"], False)

    def test_install_text_is_bilingual_or_uses_the_selected_language(self):
        result = run_command("tools")
        self.assertEqual(result.returncode, 0, result.stderr)
        for fragment in ("未安装", "Unavailable", "brew install cairo pango pkg-config", "MathTex", "LaTeX"):
            self.assertIn(fragment, result.stdout)
        en = run_command("tools", "--lang", "en").stdout
        zh = run_command("tools", "--lang", "zh").stdout
        self.assertIn("Unavailable", en)
        self.assertNotIn("未安装", en)
        self.assertIn("未安装", zh)
        self.assertNotIn("Unavailable", zh)

    def test_choose_preserves_fields_and_none_clears_the_choices(self):
        initial = json.loads(self.progress.read_bytes())
        initial.update(notes=["Keep this"], extra={"example": [0.5, True, None]})
        save(self.progress, initial)
        with patch("tutormax.course.write_atomic", wraps=write_atomic) as atomic:
            result = run_command("tools", "--workspace", self.workspace, "--choose", "sympy, manim,sympy", "--json")
            atomic.assert_called_once()
            self.assertEqual(atomic.call_args.args[0], self.progress)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        choices = ["manim", "sympy"]
        self.assertEqual(report["choices"], choices)
        self.assertFalse(report["tools"]["manim"]["available"])
        self.assertFalse(report["tools"]["sympy"]["available"])
        saved = json.loads(self.progress.read_bytes())
        self.assertEqual(saved["tools"].pop("available"), {"manim": False, "sympy": False})
        self.assertTrue(saved["tools"].pop("checked_at"))
        self.assertEqual(saved, dict(initial, tools={"choices": choices, "other": []}, setup={"tools": "done"}))

        result = run_command("tools", "--workspace", self.workspace, "--choose", "manim")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Saved choices · manim", result.stdout)
        self.assertIn("python3 -m pip install --user manim", result.stdout)
        self.assertNotIn("install --user sympy", result.stdout)

        result = run_command("tools", "--workspace", self.workspace, "--none", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["choices"], [])
        saved = json.loads(self.progress.read_bytes())
        self.assertEqual(saved["tools"].pop("available"), {})
        saved["tools"].pop("checked_at")
        self.assertEqual(saved, dict(initial, tools={"choices": [], "other": []}, setup={"tools": "done"}))
        listing = run_command("tools", "--workspace", self.workspace, "--json")
        self.assertEqual(json.loads(listing.stdout), json.loads(result.stdout))

    def test_choice_rejects_unreadable_progress_without_overwriting_it(self):
        for content in (b"{", b"[]", b"null", b"\xff", b'{"notes": NaN}'):
            with self.subTest(content=content):
                self.progress.write_bytes(content)
                result = run_command("tools", "--workspace", self.workspace, "--choose", "sympy", "--json")
                self.assertEqual(result.returncode, 1)
                self.assertIn("course.json", json.loads(result.stdout)["error"])
                self.assertEqual(self.progress.read_bytes(), content)
        self.progress.unlink()
        result = run_command("tools", "--workspace", self.workspace, "--none")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not read course.json", result.stderr)
        self.assertFalse(self.progress.exists())

    def test_choice_requires_a_workspace_and_known_tool_names(self):
        original = self.progress.read_bytes()
        for args in (("--choose", "sympy"), ("--none",)):
            with self.subTest(args=args):
                result = run_command("tools", *args, "--json")
                self.assertEqual(result.returncode, 1)
                self.assertIn("--workspace", json.loads(result.stdout)["error"])
        for names in ("sympy,other", "sympy,", ""):
            with self.subTest(names=names):
                result = run_command("tools", "--workspace", self.workspace, "--choose", names)
                self.assertEqual(result.returncode, 1)
                self.assertIn("Unknown tool", result.stderr)
        result = cli("tools", "--workspace", self.workspace, "--choose", "sympy", "--none")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.progress.read_bytes(), original)

    def test_missing_sympy_returns_2_with_install_steps(self):
        result = run_command("sym-check", "x", "x")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        for fragment in ("SymPy", "python3 -m pip install --user sympy", "py -3 -m pip install --user sympy"):
            self.assertIn(fragment, result.stderr)
        result = run_command("sym-check", "x", "x", "--json")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr, "")
        report = json.loads(result.stdout)
        self.assertEqual(set(report), {"schema", "status", "difference", "error", "install"})
        self.assertEqual(report["schema"], 1)
        self.assertIsNone(report["status"])
        self.assertIn("SymPy", report["error"])
        self.assertEqual(len(report["install"]), 2)

    def test_sym_check_validates_each_input_and_uses_a_restricted_namespace(self):
        self.find_spec.return_value = object()
        sympy = ModuleType("sympy")
        sympy.Expr = int
        sympy.Integer = int
        sympy.simplify = Mock(return_value=0)
        parser = ModuleType("sympy.parsing.sympy_parser")
        parser.standard_transformations = ()
        parser.convert_xor = Mock()
        parser.parse_expr = Mock(side_effect=lambda text, **kwargs: int(text))
        with patch.dict(sys.modules, {"sympy": sympy, "sympy.parsing": ModuleType("sympy.parsing"),
                                      "sympy.parsing.sympy_parser": parser}):
            result = run_command("sym-check", "1", "1", "--json")
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout),
                             dict(schema=1, status="equal", difference="0", error=None, install=[]))
            for call in parser.parse_expr.call_args_list:
                self.assertEqual(call.kwargs["global_dict"], {"Integer": int, "__builtins__": {}})

            for zero, status, text in ((False, "different", "2"), (None, "unknown", "x")):
                difference = MagicMock(is_zero=zero, is_number=False)
                difference.__str__.return_value = text
                sympy.simplify.return_value = difference
                result = run_command("sym-check", "--json", "--", "-1", "1")
                self.assertEqual(result.returncode, 0)
                self.assertEqual(json.loads(result.stdout),
                                 dict(schema=1, status=status, difference=text, error=None, install=[]))

            parser.parse_expr.reset_mock()
            result = run_command("sym-check", "x.real", "1", "--json")
            self.assertEqual(result.returncode, 1)
            self.assertIn("expression A", json.loads(result.stdout)["error"])
            parser.parse_expr.assert_not_called()

            result = run_command("sym-check", "1", "x" * 2001, "--json")
            self.assertEqual(result.returncode, 1)
            self.assertIn("expression B", json.loads(result.stdout)["error"])
            self.assertIn("2,000 characters", json.loads(result.stdout)["error"])
            self.assertEqual([call.args[0] for call in parser.parse_expr.call_args_list], ["1"])

            result = run_command("sym-check", "1", "sin()", "--json")
            self.assertEqual(result.returncode, 1)
            self.assertIn("expression B", json.loads(result.stdout)["error"])

    def test_next_reports_saved_tools_and_install_hints_without_changing_review_gates(self):
        workspace = example(self.temp)
        confirm_scope(select_pack(workspace))
        self.find_spec.side_effect = lambda name: object() if name == "sympy" else None
        with patch.dict(os.environ, {"CODEX_THREAD_ID": "tool-test"}):
            self.assertEqual(run_command("tools", "--workspace", workspace, "--choose", "manim,sympy").returncode, 0)
            waiting = json.loads(run_command("next", workspace, "--json").stdout)
            self.assertEqual(waiting["current"]["sub"], "request_reviews")
            report_fixtures(workspace)
            enabled = json.loads(run_command("next", workspace, "--json").stdout)
            self.assertEqual(enabled["current"]["id"], "pack_export")
            tools = enabled["tools"]
            self.assertEqual(tools, waiting["tools"])
            self.assertEqual(tools["choices"], ["manim", "sympy"])
            self.assertEqual(tools["available"], {"sympy": True, "manim": False, "mathematica": False})
            self.assertEqual(set(tools["install_hints"]), {"manim"})
            self.assertEqual(set(tools["install_hints"]["manim"]), {"zh", "en"})
            for text in tools["install_hints"]["manim"].values():
                self.assertIn("-m pip install --user manim", text)
            self.assertEqual(run_command("tools", "--workspace", workspace, "--none").returncode, 0)
            disabled = json.loads(run_command("next", workspace, "--json").stdout)
            self.assertEqual(disabled.pop("tools"), dict(choices=[], available={"sympy": True, "manim": False, "mathematica": False}))
            self.assertEqual(disabled, {key: value for key, value in enabled.items() if key != "tools"})


@unittest.skipUnless(find_spec("sympy") is not None, "SymPy is optional and is not installed")
class SymPyTest(TemporaryTestCase):
    def test_real_symbolic_results(self):
        cases = (
            ("(x + 1)**2", "x**2 + 2*x + 1", "equal", "0"),
            ("sin(x)^2 + cos(x)^2", "1", "equal", "0"),
            ("diff(x**3, x)", "3*x**2", "equal", "0"),
            ("x + 1", "x", "different", "1"),
            ("x", "0", "unknown", "x"),
        )
        for a, b, status, difference in cases:
            with self.subTest(a=a, b=b):
                result = cli("sym-check", a, b, "--json")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout),
                                 dict(schema=1, status=status, difference=difference, error=None, install=[]))


class AnimateTest(TemporaryTestCase):
    def setUp(self):
        super().setUp()
        self.workspace = self.temp / "course with spaces"
        self.scene = self.workspace / "animations" / "short scene.py"
        self.scene.parent.mkdir(parents=True)
        self.scene.write_bytes(b"# Scene fixture\n")
        self.media = self.workspace / "media"

    def test_uses_a_manim_script_on_path_and_reports_the_rendered_file(self):
        launcher = self.temp / "manim"
        if os.name == "nt":
            launcher = launcher.with_suffix(".cmd")
            launcher.write_bytes(b'@echo off\r\n"%MAX_TEST_PYTHON%" "%MAX_TEST_MANIM%" %*\r\nexit /b %errorlevel%\r\n')
        else:
            launcher.write_bytes(b'#!/bin/sh\nexec "$MAX_TEST_PYTHON" "$MAX_TEST_MANIM" "$@"\n')
            launcher.chmod(0o755)
        script = self.temp / "fake_manim.py"
        script.write_bytes(b"""import json
import os
import sys
from pathlib import Path

args = sys.argv[1:]
media = Path(args[args.index('--media_dir') + 1])
(media / 'arguments.json').write_text(json.dumps(args), encoding='utf-8')
code = int(os.environ.get('MAX_TEST_MANIM_STATUS', '0'))
if code:
    sys.exit(code)
(media / 'partial_movie_files').mkdir()
(media / 'partial_movie_files/segment.mp4').write_bytes(b'part')
(media / 'new.mp4').write_bytes(b'video')
""")
        self.media.mkdir()
        (self.media / "old.mp4").write_bytes(b"old video")
        with patch.dict(os.environ, {"PATH": str(self.temp) + os.pathsep + os.environ.get("PATH", ""),
                                     "MAX_TEST_PYTHON": sys.executable, "MAX_TEST_MANIM": str(script)}):
            result = cli("animate", self.workspace, self.scene, "--scene", "Preview", "--quality", "medium")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads((self.media / "arguments.json").read_bytes()),
                             ["-q", "m", "--media_dir", str(self.media), str(self.scene), "Preview"])
            self.assertIn(str(self.media / "new.mp4"), result.stdout)
            self.assertNotIn("old.mp4", result.stdout)
            self.assertNotIn("segment.mp4", result.stdout)
            with patch.dict(os.environ, {"MAX_TEST_MANIM_STATUS": "7"}):
                failed = cli("animate", self.workspace, "animations/short scene.py")
            self.assertEqual(failed.returncode, 7)
            self.assertEqual(failed.stdout, "")

    def test_course_home_finds_the_scene_in_the_selected_pack(self):
        home = example(self.temp)
        second = start_pack(home)
        first = home / "packs/01"
        for directory in (first, second):
            (directory / "animations").mkdir()
            (directory / "animations/example.py").write_bytes(b"# Scene fixture\n")
        with patch("tutormax.tools.manim_launcher", return_value=["manim"]), \
             patch("tutormax.tools.subprocess.run", return_value=subprocess.CompletedProcess([], 0)) as run:
            for options, expected in (((), second), (("--pack", "01"), first)):
                result = run_command("animate", home, "animations/example.py", *options)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(run.call_args.args[0][-2:], [str(expected / "media"), str(expected / "animations/example.py")])

    def test_module_fallback_uses_the_active_python_and_default_quality(self):
        with patch("tutormax.doctor.shutil.which", return_value=None), \
             patch("tutormax.doctor.find_spec", return_value=object()), \
             patch("tutormax.tools.subprocess.run", return_value=subprocess.CompletedProcess([], 0)) as run:
            result = run_command("animate", self.workspace, "animations/short scene.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        run.assert_called_once_with([sys.executable, "-m", "manim", "-q", "l", "--media_dir", str(self.media),
                                     str(self.scene)], check=False)
        self.assertIn(str(self.media), result.stdout)

    def test_missing_manim_returns_2_with_install_steps(self):
        with patch("tutormax.doctor.shutil.which", return_value=None), patch("tutormax.doctor.find_spec", return_value=None):
            result = run_command("animate", self.workspace, "animations/short scene.py")
        self.assertEqual(result.returncode, 2)
        self.assertIn("python3 -m pip install --user manim", result.stderr)
        self.assertFalse(self.media.exists())

    def test_rejects_scenes_outside_animations_and_non_python_files(self):
        outside = self.workspace / "outside.py"
        outside.write_bytes(b"# Outside animations\n")
        text_file = self.scene.with_suffix(".txt")
        text_file.write_bytes(b"not a Python file\n")
        with patch("tutormax.tools.manim_launcher") as launcher:
            for path in (outside, "animations/../outside.py", "animations/sub/../short scene.py", text_file):
                with self.subTest(path=path):
                    result = run_command("animate", self.workspace, path)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("animations/", result.stderr)
            launcher.assert_not_called()

    def test_rejects_file_and_parent_directory_symlinks(self):
        pointer = self.scene.parent / "link.py"
        folder = self.scene.parent / "linked-dir"
        try:
            pointer.symlink_to(self.scene)
            folder.symlink_to(self.scene.parent, target_is_directory=True)
        except OSError:
            self.skipTest("Creating symlinks is unavailable")
        with patch("tutormax.tools.manim_launcher") as launcher:
            for path in (pointer, folder / self.scene.name):
                with self.subTest(path=path):
                    result = run_command("animate", self.workspace, path)
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("Symlink", result.stderr)
            launcher.assert_not_called()

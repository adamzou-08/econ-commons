"""The kit's pack-tool documents embed pro/common/pack_tool.py verbatim and must not drift from it."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PackToolDocTest(unittest.TestCase):
    def test_documents_match_the_tool(self):
        if not (ROOT / "pro/common/pack_tool.py").exists():
            self.skipTest("pack_tool.py not written yet")
        result = subprocess.run([sys.executable, str(ROOT / "scripts/pack_tool_doc.py"), "--check"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_every_documented_command_exists(self):
        path = ROOT / "pro/common/pack_tool.py"
        if not path.exists():
            self.skipTest("pack_tool.py not written yet")
        result = subprocess.run([sys.executable, str(path), "--help"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in ("nb2txt", "amet-map", "amet-pages", "skill", "make"):
            self.assertIn(command, result.stdout)


if __name__ == "__main__":
    unittest.main()

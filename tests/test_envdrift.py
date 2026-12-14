import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "envdrift.py"


class CliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.env = self.root / ".env"
        self.example = self.root / ".env.example"
        self.example.write_text("A=\n", encoding="utf-8")

    def check(self, code, *args):
        result = subprocess.run(
            [sys.executable, str(CLI), *args], cwd=self.root,
            capture_output=True, text=True, check=False,
        )
        self.assertNotIn("PRIVATE_MARKER", result.stdout + result.stderr)
        self.assertEqual(result.returncode, code)
        return result

    def test_clean(self):
        self.env.write_text('\n # comment\n A = "PRIVATE_MARKER=#=" # ok\n')
        self.assertEqual(self.check(0).stdout, "No inconsistencies found.\n")
        self.assertFalse(any(json.loads(self.check(0, "--json").stdout).values()))

    def test_all_findings(self):
        self.env.write_text("B=PRIVATE_MARKER==\nB=''\nC= # empty\nD=\"\"\n")
        self.example.write_text("A=PRIVATE_MARKER\nA=\n")
        self.assertEqual(json.loads(self.check(1, "--json").stdout), {
            "missing": ["A"], "undocumented": ["B", "C", "D"],
            "empty": ["B", "C", "D"], "duplicates_env": ["B"],
            "duplicates_example": ["A"],
        })
        self.assertIn("Missing: A", self.check(1).stdout)

    def test_invalid_lines(self):
        for line in ("PRIVATE_MARKER", "1A=PRIVATE_MARKER", "A='PRIVATE_MARKER",
                     'A="x" PRIVATE_MARKER'):
            self.env.write_text("# heading\n" + line)
            self.assertIn("line 2", self.check(2).stderr)
            self.assertIn("error", json.loads(self.check(2, "--json").stdout))

    def test_unreadable(self):
        self.check(2)
        self.env.write_bytes(b"A=PRIVATE_MARKER\xff")
        self.check(2)

    def test_demo(self):
        demo = CLI.parent / "examples" / "demo.env"
        self.assertIn("Duplicates env: HOST", self.check(1, demo, str(demo) + ".example").stdout)

"""The commands documented before the package existed must keep working."""
import subprocess
import sys
import unittest
from pathlib import Path

from srt_check import check, main

ROOT = Path(__file__).resolve().parent.parent
GOOD = "1\n00:00:00,000 --> 00:00:01,000\nHola.\n"


class CompatTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(args, cwd=ROOT, capture_output=True, text=True)

    def test_script_from_a_checkout(self):
        done = self.run_cli(sys.executable, "srt_check.py", "example.srt")
        self.assertEqual((done.returncode, done.stdout), (0, "2 cue(s), 0 error(s), 0 warning(s)\n"))

    def test_python_dash_m(self):
        done = self.run_cli(sys.executable, "-m", "srt_check", "--strict", "example.srt")
        self.assertEqual(done.returncode, 0)

    def test_unreadable_file_message_and_exit_code(self):
        done = self.run_cli(sys.executable, "srt_check.py", "absent.srt")
        self.assertEqual(done.returncode, 2)
        self.assertTrue(done.stderr.startswith("Could not read the subtitle file: "))
        self.assertEqual(done.stdout, "")

    def test_python_api_is_unchanged(self):
        self.assertEqual(check(GOOD), (1, [], []))
        self.assertTrue(callable(main))


if __name__ == "__main__":
    unittest.main()

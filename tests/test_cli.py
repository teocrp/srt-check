import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from srt_check import main

FIXTURES = Path(__file__).parent / "fixtures"
GOOD = "1\n00:00:00,000 --> 00:00:01,000\nHola.\n"
OVERLAP = GOOD + "\n2\n00:00:00,900 --> 00:00:02,000\nChau.\n"
BAD = "1\n00:00:02,000 --> 00:00:01,000\nHola.\n"


def run(argv, stdin=None):
    out, err = io.StringIO(), io.StringIO()
    patches = []
    if stdin is not None:
        fake = mock.Mock()
        fake.buffer = io.BytesIO(stdin.encode("utf-8"))
        fake.isatty.return_value = False
        patches.append(mock.patch("sys.stdin", fake))
    for p in patches:
        p.start()
    try:
        with redirect_stdout(out), redirect_stderr(err):
            try:
                code = main(argv)
            except SystemExit as exc:  # argparse errors
                code = exc.code
    finally:
        for p in patches:
            p.stop()
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def write(self, name, text):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_single_file_output_is_unchanged(self):
        code, out, _ = run([self.write("a.srt", GOOD)])
        self.assertEqual((code, out), (0, "1 cue(s), 0 error(s), 0 warning(s)\n"))

    def test_exit_codes(self):
        self.assertEqual(run([self.write("ok.srt", GOOD)])[0], 0)
        self.assertEqual(run([self.write("warn.srt", OVERLAP)])[0], 0)
        self.assertEqual(run(["--strict", self.write("warn.srt", OVERLAP)])[0], 1)
        self.assertEqual(run([self.write("bad.srt", BAD)])[0], 1)
        self.assertEqual(run([str(self.dir / "absent.srt")])[0], 2)
        self.assertEqual(run(["--bogus"])[0], 2)

    def test_non_utf8_is_exit_2(self):
        path = self.dir / "latin.srt"
        path.write_bytes("1\n00:00:00,000 --> 00:00:01,000\nSí, año.\n".encode("latin-1"))
        code, _, err = run([str(path)])
        self.assertEqual(code, 2)
        self.assertIn("Could not read the subtitle file", err)

    def test_multiple_files_and_summary(self):
        a, b = self.write("a.srt", GOOD), self.write("b.srt", BAD)
        code, out, _ = run([a, b])
        self.assertEqual(code, 1)
        self.assertIn(f"{b}: ERROR:", out)
        self.assertIn("Total: 2 file(s), 2 cue(s), 1 error(s), 0 warning(s)", out)

    def test_glob_and_directory_expansion(self):
        self.write("one/a.srt", GOOD)
        self.write("one/deep/b.vtt", "WEBVTT\n\n00:00.000 --> 00:01.000\nHola\n")
        self.write("one/notes.txt", "ignore me")
        code, out, _ = run(["--format", "json", str(self.dir / "one")])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["summary"]["files"], 2)
        code, out, _ = run(["--format", "json", str(self.dir / "**" / "*.srt")])
        self.assertEqual(json.loads(out)["summary"]["files"], 1)

    def test_glob_without_matches_is_exit_2(self):
        code, _, err = run([str(self.dir / "*.srt")])
        self.assertEqual(code, 2)
        self.assertIn("no such file", err)

    def test_stdin(self):
        code, out, _ = run(["-"], stdin=OVERLAP)
        self.assertEqual(code, 0)
        self.assertIn("WARNING: Cue 2: starts before an earlier cue ends.", out)
        code, out, _ = run([], stdin=BAD)
        self.assertEqual(code, 1)

    def test_json_output_has_no_subtitle_text(self):
        code, out, _ = run(["--format", "json", "-"], stdin=OVERLAP)
        data = json.loads(out)
        self.assertEqual(data["tool"], "srt-check")
        self.assertEqual(data["files"][0]["path"], "<stdin>")
        self.assertEqual(data["summary"], {"files": 1, "cues": 2, "errors": 0, "warnings": 1, "unreadable": 0})
        issue = data["files"][0]["issues"][0]
        self.assertEqual((issue["code"], issue["cue"], issue["line"]), ("overlap", 2, 5))
        self.assertNotIn("Hola", out)
        self.assertNotIn("Chau", out)

    def test_json_unreadable_file(self):
        code, out, _ = run(["--format", "json", str(self.dir / "absent.srt")])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["summary"]["unreadable"], 1)

    def test_github_annotations(self):
        path = self.write("sub,title.srt", BAD)
        code, out, _ = run(["--format", "github", path])
        self.assertEqual(code, 1)
        self.assertIn("::error file=", out)
        self.assertIn("%2C", out)  # comma escaped in the property
        self.assertIn(",line=2,title=srt-check end-before-start::Cue 1: end must be after start.", out)

    def test_ignore_codes(self):
        path = self.write("o.srt", OVERLAP)
        code, out, _ = run(["--strict", "--ignore", "overlap", path])
        self.assertEqual((code, out), (0, "2 cue(s), 0 error(s), 0 warning(s)\n"))
        self.assertEqual(run(["--ignore", "nonsense", path])[0], 2)

    def test_list_codes(self):
        code, out, _ = run(["--list-codes"])
        self.assertEqual(code, 0)
        self.assertIn("overlap", out)

    def test_no_input_on_a_terminal_is_a_usage_error(self):
        fake = mock.Mock()
        fake.isatty.return_value = True
        with mock.patch("sys.stdin", fake):
            self.assertEqual(run([])[0], 2)


class QualityCliTests(unittest.TestCase):
    loop = str(FIXTURES / "whisper_loop.srt")
    clean = str(FIXTURES / "whisper_clean.srt")

    def test_quality_checks_are_off_by_default(self):
        code, out, _ = run([self.loop])
        self.assertEqual((code, out), (0, "7 cue(s), 0 error(s), 0 warning(s)\n"))

    def test_whisper_preset_warns_and_strict_fails(self):
        code, out, _ = run(["--whisper", self.loop])
        self.assertEqual(code, 0)
        self.assertIn("the same text repeats in 4 consecutive cues (cues 2-5)", out)
        self.assertEqual(run(["--whisper", "--strict", self.loop])[0], 1)
        self.assertEqual(run(["--whisper", "--strict", self.clean])[0], 0)

    def test_individual_options_and_overrides(self):
        _, out, _ = run(["--max-line-length", "20", self.clean])
        self.assertIn("a line has", out)
        code, out, _ = run(["--whisper", "--max-repeats", "9", "--max-word-repeats", "99", "--strict", self.loop])
        self.assertEqual(code, 0)

    def test_ignore_a_quality_code(self):
        code, out, _ = run(["--whisper", "--strict", "--ignore", "repeated-text", self.loop])
        self.assertEqual(code, 0)

    def test_json_includes_quality_issues(self):
        _, out, _ = run(["--whisper", "--format", "json", self.loop])
        issues = json.loads(out)["files"][0]["issues"]
        self.assertEqual([(i["code"], i["cue"]) for i in issues], [("repeated-text", 2), ("repeated-text", 6)])


if __name__ == "__main__":
    unittest.main()

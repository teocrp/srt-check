import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from srt_check import check, main


GOOD = "1\n00:00:00,000 --> 00:00:01,000\nHola.\n"
TOUCHING = "\n2\n00:00:01,000 --> 00:00:02,000\nChau.\n"
OVERLAP = "\n2\n00:00:00,900 --> 00:00:02,000\nChau.\n"


class CheckTests(unittest.TestCase):
    def test_bom_and_windows_line_endings(self):
        self.assertEqual(check("\ufeff" + GOOD.replace("\n", "\r\n")), (1, [], []))

    def test_touching_is_not_overlap(self):
        self.assertEqual(check(GOOD + TOUCHING), (2, [], []))

    def test_overlap_is_warning(self):
        count, errors, warnings = check(GOOD + OVERLAP)
        self.assertEqual((count, errors), (2, []))
        self.assertEqual(len(warnings), 1)

    def test_end_before_start_is_error(self):
        self.assertTrue(check(GOOD.replace("01,000", "00,000"))[1])

    def test_bad_timestamp_is_error(self):
        self.assertTrue(check(GOOD.replace("00:00:01,000", "00:99:01,000"))[1])

    def test_missing_text_is_error(self):
        self.assertTrue(check(GOOD.replace("Hola.\n", ""))[1])

    def test_missing_separator_is_error(self):
        self.assertTrue(check(GOOD + TOUCHING.lstrip())[1])

    def test_empty_file_is_error(self):
        self.assertTrue(check("\n  \n")[1])

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as path:
            src = Path(path) / "test.srt"
            src.write_text(GOOD + OVERLAP, encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(src)]), 0)
                self.assertEqual(main(["--strict", str(src)]), 1)
                self.assertEqual(main([str(src.with_name("absent.srt"))]), 2)


if __name__ == "__main__":
    unittest.main()

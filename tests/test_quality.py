import unittest
from pathlib import Path

from srt_check import validate
from srt_check.quality import WHISPER, Options, check_quality, merge

FIXTURES = Path(__file__).parent / "fixtures"


def load(name, options=None):
    path = FIXTURES / name
    report = validate(path.read_text(encoding="utf-8"), name=name)
    if options:
        check_quality(report, options)
    return report


def codes(report):
    return [i.code for i in report.issues]


class StructureFixtureTests(unittest.TestCase):
    def test_clean_whisper_output_has_no_issues_even_with_whisper_checks(self):
        report = load("whisper_clean.srt", WHISPER)
        self.assertEqual((report.cues, codes(report)), (4, []))

    def test_broken_file_reports_each_problem_with_its_cue_and_line(self):
        report = load("broken.srt")
        self.assertEqual(
            [(i.code, i.cue, i.line) for i in report.issues],
            [
                ("extra-timing", 1, 1),
                ("bad-index", 2, 8),
                ("bad-timing", 2, 9),
                ("index-mismatch", 3, 12),
                ("end-before-start", 3, 13),
            ],
        )
        self.assertIn("comma", report.issues[2].message)


class WhisperFixtureTests(unittest.TestCase):
    def test_same_timestamps_like_whisperx_issue_608(self):
        report = load("whisper_same_timestamps.srt", WHISPER)
        self.assertEqual(codes(report).count("duplicate-timing"), 2)
        self.assertEqual(codes(report).count("overlap"), 2)
        self.assertEqual(codes(report).count("too-long"), 3)  # 20.2 s each, over the 15 s default
        self.assertEqual(report.errors, [])

    def test_without_whisper_options_quality_checks_are_off(self):
        self.assertEqual(codes(load("whisper_same_timestamps.srt")).count("duplicate-timing"), 0)

    def test_repeated_cues_and_word_loop(self):
        report = load("whisper_loop.srt", WHISPER)
        repeats = [i for i in report.issues if i.code == "repeated-text"]
        self.assertEqual([i.cue for i in repeats], [2, 6])
        self.assertTrue(any("4 consecutive cues (cues 2-5)" in i.message for i in repeats))
        self.assertTrue(any("one word repeats 12 times" in i.message for i in repeats))

    def test_messages_never_contain_subtitle_text(self):
        report = load("whisper_loop.srt", WHISPER)
        joined = " ".join(i.message for i in report.issues).lower()
        self.assertNotIn("gracias", joined)
        self.assertNotIn("no no", joined)

    def test_fast_reading_short_cue_and_markup_ignored(self):
        report = load("whisper_fast_and_short.srt", WHISPER)
        self.assertEqual([(i.code, i.cue) for i in report.issues], [("fast-reading", 1), ("too-short", 2), ("fast-reading", 2)])

    def test_vtt_repeats(self):
        report = load("whisper_loop.vtt", WHISPER)
        self.assertEqual(codes(report), ["repeated-text"])


class OptionTests(unittest.TestCase):
    def test_thresholds_can_be_overridden(self):
        options = merge(WHISPER, max_duration=30.0, max_repeats=5)
        report = load("whisper_loop.srt", options)
        self.assertEqual([i.cue for i in report.issues if i.code == "repeated-text"], [6])
        self.assertNotIn("too-long", codes(load("whisper_same_timestamps.srt", options)))

    def test_long_line_option(self):
        report = load("whisper_clean.srt", Options(max_line_length=30))
        self.assertEqual([(i.code, i.cue) for i in report.issues], [("long-line", n) for n in (1, 2, 3, 4)])

    def test_options_not_active_by_default(self):
        self.assertFalse(Options().active)
        self.assertTrue(WHISPER.active)

    def test_cues_with_bad_timing_are_not_quality_checked(self):
        report = load("broken.srt", WHISPER)
        self.assertNotIn("too-long", codes(report))


if __name__ == "__main__":
    unittest.main()

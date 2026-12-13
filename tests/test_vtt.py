import unittest

from srt_check import validate

VTT = """WEBVTT - demo

NOTE this is a comment
spanning two lines

STYLE
::cue { color: red }

intro
00:00.000 --> 00:01.500 align:start
<v Teo>Hola.</v>

00:01.500 --> 00:03.000
Chau.
"""


def codes(report):
    return [i.code for i in report.issues]


class VttTests(unittest.TestCase):
    def test_valid_file_with_notes_style_ids_and_settings(self):
        report = validate(VTT)
        self.assertEqual((report.format, report.cues, codes(report)), ("vtt", 2, []))

    def test_hours_are_optional_but_allowed(self):
        report = validate("WEBVTT\n\n01:00:00.000 --> 01:00:01.000\nHola\n\n00:02.000 --> 00:03.000\nx\n")
        self.assertEqual(codes(report), ["out-of-order", "overlap"])

    def test_missing_header_is_error(self):
        report = validate("00:00.000 --> 00:01.000\nHola\n", "vtt")
        self.assertEqual(codes(report)[0], "bad-header")

    def test_srt_comma_in_vtt_is_error(self):
        report = validate("WEBVTT\n\n00:00:00,000 --> 00:00:01,000\nHola\n")
        self.assertEqual(codes(report), ["bad-timing"])

    def test_end_before_start_and_overlap(self):
        report = validate("WEBVTT\n\n00:02.000 --> 00:01.000\nx\n\n00:00.000 --> 00:03.000\ny\n\n00:01.000 --> 00:02.000\nz\n")
        self.assertEqual(codes(report), ["end-before-start", "overlap"])

    def test_empty_cue_is_warning(self):
        report = validate("WEBVTT\n\n00:00.000 --> 00:01.000\n")
        self.assertEqual(codes(report), ["missing-text"])
        self.assertEqual(report.errors, [])

    def test_header_only_is_a_warning(self):
        report = validate("WEBVTT\n")
        self.assertEqual((report.cues, codes(report)), (0, ["no-cues"]))
        self.assertEqual(report.errors, [])

    def test_detected_from_header_or_name(self):
        self.assertEqual(validate(VTT).format, "vtt")
        self.assertEqual(validate("1\n00:00:00,000 --> 00:00:01,000\nx\n", name="a.vtt").format, "vtt")
        self.assertEqual(validate(VTT, "srt").format, "srt")

    def test_srt_dotted_milliseconds_get_a_hint(self):
        report = validate("1\n00:00:00.000 --> 00:00:01.000\nHola\n")
        self.assertIn("comma", report.issues[0].message)


if __name__ == "__main__":
    unittest.main()

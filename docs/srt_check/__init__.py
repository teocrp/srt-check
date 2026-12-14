"""Check the structure and timing of SRT and WebVTT files without uploading them."""
from .core import CODES, Cue, Issue, Report, validate

__version__ = "0.1.0"

__all__ = ["CODES", "Cue", "Issue", "Report", "validate", "check", "main", "__version__"]


def check(text):
    """Return (cue_count, errors, warnings) as message lists, without copying subtitle text."""
    report = validate(text, "srt")
    return report.cues, [i.message for i in report.errors], [i.message for i in report.warnings]


def main(argv=None):
    from .cli import main as run

    return run(argv)

import json

from srt_check import validate
from srt_check.quality import WHISPER, Options, check_quality


def run(text, name, whisper):
    """Return the report as JSON. Subtitle text stays in the browser; results never contain it."""
    report = validate(text, "auto", name)
    options = WHISPER if whisper else Options()
    if options.active:
        check_quality(report, options)
    return json.dumps(report.as_dict())

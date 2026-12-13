"""Parse and validate SRT and basic WebVTT files. Never copies subtitle text into results."""
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional

ERROR = "error"
WARNING = "warning"

# Every rule has a short code that can be passed to --ignore.
CODES = {
    "no-cues": "The file contains no subtitle cues.",
    "bad-header": "A WebVTT file must start with WEBVTT.",
    "bad-index": "An SRT cue needs a numeric index.",
    "index-mismatch": "The cue index differs from its position.",
    "missing-text": "A cue has no text.",
    "bad-timing": "The timing line is malformed.",
    "extra-timing": "Two cues are not separated by a blank line.",
    "end-before-start": "A cue ends before it starts, or has zero length.",
    "out-of-order": "A cue starts before the previous one.",
    "overlap": "A cue starts before an earlier cue ends.",
}


_LINEBREAK = re.compile(r"\r\n|\r|\n")
_SRT_TIME = r"(\d{2,6}):([0-5]\d):([0-5]\d),(\d{3})"
_SRT_TIMING = re.compile(rf"^{_SRT_TIME}[ \t]+-->[ \t]+{_SRT_TIME}$")
_SRT_DOTTED = re.compile(r"^\d{2,6}:[0-5]\d:[0-5]\d\.\d{3}[ \t]+-->")
_INDEX = re.compile(r"^[0-9]+$")
_VTT_TIME = r"(?:(\d{2,}):)?([0-5]\d):([0-5]\d)\.(\d{3})"
_VTT_TIMING = re.compile(rf"^{_VTT_TIME}[ \t]+-->[ \t]+{_VTT_TIME}(?:[ \t].*)?$")
_VTT_SKIP = re.compile(r"^(NOTE|STYLE|REGION)(?:[ \t]|$)")


@dataclass(frozen=True)
class Issue:
    severity: str
    code: str
    message: str
    cue: Optional[int] = None
    line: Optional[int] = None

    def as_dict(self) -> Dict[str, object]:
        return {
            "severity": self.severity,
            "code": self.code,
            "cue": self.cue,
            "line": self.line,
            "message": self.message,
        }


@dataclass(frozen=True)
class Cue:
    """A cue with valid timing. Times are in milliseconds."""

    position: int
    line: int
    start: int
    end: int
    text: tuple


@dataclass
class Report:
    cues: int = 0
    format: str = "srt"
    issues: List[Issue] = field(default_factory=list)
    cue_list: List[Cue] = field(default_factory=list, repr=False)

    @property
    def errors(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == ERROR]

    @property
    def warnings(self) -> List[Issue]:
        return [i for i in self.issues if i.severity == WARNING]

    def as_dict(self) -> Dict[str, object]:
        return {
            "format": self.format,
            "cues": self.cues,
            "errors": len(self.errors),
            "warnings": len(self.warnings),
            "issues": [i.as_dict() for i in self.errors + self.warnings],
        }


def detect_format(text: str, name: str = "") -> str:
    """Return "vtt" for WebVTT content or a .vtt name, otherwise "srt"."""
    if text.lstrip("\ufeff").startswith("WEBVTT"):
        return "vtt"
    return "vtt" if name.lower().endswith(".vtt") else "srt"


def _milliseconds(parts) -> int:
    h, m, s, ms = (int(p or 0) for p in parts)
    return (((h * 60) + m) * 60 + s) * 1000 + ms


def _blocks(text: str):
    """Split text into (first_line_number, lines) blocks separated by blank lines."""
    blocks, block, first = [], [], 0
    for number, line in enumerate(_LINEBREAK.split(text.lstrip("\ufeff")), 1):
        if line.strip():
            if not block:
                first = number
            block.append(line)
        elif block:
            blocks.append((first, block))
            block = []
    if block:
        blocks.append((first, block))
    return blocks


class _Collector:
    def __init__(self, fmt: str):
        self.report = Report(format=fmt)
        self.cues: List[Cue] = []
        self._previous_start: Optional[int] = None
        self._latest_end: Optional[int] = None

    def add(self, severity, code, position, line, message):
        self.report.issues.append(Issue(severity, code, f"Cue {position}: {message}", position, line))

    def order(self, position, line, start, end):
        """Order and overlap warnings, shared by both formats."""
        if self._previous_start is not None and start < self._previous_start:
            self.add(WARNING, "out-of-order", position, line, "starts before the previous cue.")
        if self._latest_end is not None and start < self._latest_end:
            self.add(WARNING, "overlap", position, line, "starts before an earlier cue ends.")
        self._latest_end = end if self._latest_end is None else max(end, self._latest_end)
        self._previous_start = start


def _check_srt(blocks, out: _Collector) -> None:
    for position, (line, block) in enumerate(blocks, 1):
        index = block[0].strip()
        if not _INDEX.fullmatch(index):
            out.add(ERROR, "bad-index", position, line, "missing or invalid numeric index.")
        elif index.lstrip("0") != str(position):
            out.add(WARNING, "index-mismatch", position, line, "index differs from its position.")
        if len(block) < 3:
            out.add(ERROR, "missing-text", position, line, "missing subtitle text or timing.")
        timing = block[1].strip() if len(block) >= 2 else ""
        match = _SRT_TIMING.fullmatch(timing)
        if not match:
            hint = " SRT uses a comma before the milliseconds." if _SRT_DOTTED.match(timing) else ""
            out.add(ERROR, "bad-timing", position, line + 1,
                    "invalid timing; use HH:MM:SS,mmm --> HH:MM:SS,mmm." + hint)
            continue
        if any(_SRT_TIMING.fullmatch(extra.strip()) for extra in block[2:]):
            out.add(ERROR, "extra-timing", position, line,
                    "extra timing line; separate cues with a blank line.")
        start = _milliseconds(match.groups()[:4])
        end = _milliseconds(match.groups()[4:])
        if end <= start:
            out.add(ERROR, "end-before-start", position, line + 1, "end must be after start.")
            continue
        out.order(position, line, start, end)
        out.cues.append(Cue(position, line, start, end, tuple(block[2:])))
    out.report.cues = len(blocks)


def _check_vtt(blocks, out: _Collector) -> None:
    if not blocks or not re.match(r"^WEBVTT(?:[ \t]|$)", blocks[0][1][0].lstrip("\ufeff")):
        out.report.issues.append(Issue(ERROR, "bad-header", "File must start with a WEBVTT header.", None, 1))
    else:
        blocks = blocks[1:]
    position = 0
    for line, block in blocks:
        if _VTT_SKIP.match(block[0]):
            continue
        position += 1
        offset = 0 if "-->" in block[0] else 1
        if offset >= len(block) or "-->" not in block[offset]:
            out.add(ERROR, "bad-timing", position, line, "missing timing line.")
            continue
        match = _VTT_TIMING.fullmatch(block[offset].strip())
        if not match:
            out.add(ERROR, "bad-timing", position, line + offset,
                    "invalid timing; use [HH:]MM:SS.mmm --> [HH:]MM:SS.mmm.")
            continue
        text = block[offset + 1:]
        if not text:
            out.add(WARNING, "missing-text", position, line, "cue has no text.")
        if any(_VTT_TIMING.fullmatch(extra.strip()) for extra in text):
            out.add(ERROR, "extra-timing", position, line,
                    "extra timing line; separate cues with a blank line.")
        start = _milliseconds(match.groups()[:4])
        end = _milliseconds(match.groups()[4:])
        if end <= start:
            out.add(ERROR, "end-before-start", position, line + offset, "end must be after start.")
            continue
        out.order(position, line, start, end)
        out.cues.append(Cue(position, line, start, end, tuple(text)))
    out.report.cues = position


def validate(text: str, input_format: str = "auto", name: str = "") -> Report:
    """Validate subtitle text. input_format is "auto", "srt" or "vtt"."""
    fmt = detect_format(text, name) if input_format == "auto" else input_format
    out = _Collector(fmt)
    blocks = _blocks(text)
    (_check_vtt if fmt == "vtt" else _check_srt)(blocks, out)
    if out.report.cues == 0 and fmt == "srt":
        out.report.issues.append(Issue(ERROR, "no-cues", "File contains no subtitle cues.", None, None))
    elif out.report.cues == 0 and fmt == "vtt" and not out.report.errors:
        out.report.issues.append(Issue(WARNING, "no-cues", "File contains no subtitle cues.", None, None))
    out.report.cue_list = out.cues
    return out.report

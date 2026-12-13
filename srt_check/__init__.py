"""Check the structure and timing of an SRT file without uploading it."""
import argparse
import re
import sys
from pathlib import Path

__version__ = "0.1.0"

_TIME = r"(\d{2,6}):([0-5]\d):([0-5]\d),(\d{3})"
_TIMING = re.compile(rf"^{_TIME}[ \t]+-->[ \t]+{_TIME}$")
_INDEX = re.compile(r"^[0-9]+$")


def _milliseconds(parts):
    h, m, s, ms = map(int, parts)
    return (((h * 60) + m) * 60 + s) * 1000 + ms


def check(text):
    """Return (cue_count, errors, warnings), without copying subtitle text."""
    blocks = []
    block = []
    for line in text.lstrip("\ufeff").splitlines():
        if line.strip():
            block.append(line)
        elif block:
            blocks.append(block)
            block = []
    if block:
        blocks.append(block)

    errors, warnings = [], []
    if not blocks:
        errors.append("File contains no subtitle cues.")
    latest_end = None
    previous_start = None
    for position, block in enumerate(blocks, 1):
        label = f"Cue {position}"
        index = block[0].strip()
        if not _INDEX.fullmatch(index):
            errors.append(f"{label}: missing or invalid numeric index.")
        elif index.lstrip("0") != str(position):
            warnings.append(f"{label}: index differs from its position.")
        if len(block) < 3:
            errors.append(f"{label}: missing subtitle text or timing.")
        match = _TIMING.fullmatch(block[1].strip()) if len(block) >= 2 else None
        if not match:
            errors.append(f"{label}: invalid timing; use HH:MM:SS,mmm --> HH:MM:SS,mmm.")
            continue
        if any(_TIMING.fullmatch(line.strip()) for line in block[2:]):
            errors.append(f"{label}: extra timing line; separate cues with a blank line.")
        start = _milliseconds(match.groups()[:4])
        end = _milliseconds(match.groups()[4:])
        if end <= start:
            errors.append(f"{label}: end must be after start.")
            continue
        if previous_start is not None and start < previous_start:
            warnings.append(f"{label}: starts before the previous cue.")
        if latest_end is not None and start < latest_end:
            warnings.append(f"{label}: starts before an earlier cue ends.")
        latest_end = end if latest_end is None else max(end, latest_end)
        previous_start = start
    return len(blocks), errors, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(prog="srt-check", description=__doc__)
    parser.add_argument("file", type=Path, help="Path to a UTF-8 SRT file")
    parser.add_argument("--strict", action="store_true", help="Fail on warnings as well as errors")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    try:
        count, errors, warnings = check(args.file.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError) as exc:
        print(f"Could not read the subtitle file: {exc}", file=sys.stderr)
        return 2
    for issue in errors:
        print(f"ERROR: {issue}")
    for issue in warnings:
        print(f"WARNING: {issue}")
    print(f"{count} cue(s), {len(errors)} error(s), {len(warnings)} warning(s)")
    return int(bool(errors or (args.strict and warnings)))


if __name__ == "__main__":
    raise SystemExit(main())

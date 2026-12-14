"""Optional readability and speech-to-text checks. Messages never include subtitle text."""
import re
from dataclasses import dataclass, replace
from typing import List, Optional

from .core import WARNING, Cue, Issue, Report

QUALITY_CODES = {
    "too-short": "A cue is shorter than --min-duration.",
    "too-long": "A cue is longer than --max-duration.",
    "fast-reading": "A cue has more characters per second than --max-cps.",
    "long-line": "A line is longer than --max-line-length.",
    "duplicate-timing": "A cue has exactly the same start and end as the previous one.",
    "repeated-text": "The same text repeats in a row (--max-repeats) or a word loops inside one cue (--max-word-repeats).",
}

_MARKUP = re.compile(r"<[^>]*>|\{\\[^}]*\}")
_NOT_WORD = re.compile(r"[\W_]+")


@dataclass(frozen=True)
class Options:
    """Thresholds. None disables a check. Durations are in seconds."""

    min_duration: Optional[float] = None
    max_duration: Optional[float] = None
    max_cps: Optional[float] = None
    max_line_length: Optional[int] = None
    max_repeats: Optional[int] = None
    max_word_repeats: Optional[int] = None
    duplicate_timing: bool = False

    @property
    def active(self) -> bool:
        return any(v not in (None, False) for v in self.__dict__.values())


# Defaults for output from Whisper, WhisperX, faster-whisper and similar tools.
WHISPER = Options(
    min_duration=0.1,
    max_duration=15.0,
    max_cps=25.0,
    max_repeats=3,
    max_word_repeats=8,
    duplicate_timing=True,
)


def merge(base: Options, **overrides) -> Options:
    return replace(base, **{k: v for k, v in overrides.items() if v is not None})


def _plain(lines) -> List[str]:
    return [_MARKUP.sub("", line).strip() for line in lines]


def _normal(lines) -> str:
    return _NOT_WORD.sub(" ", " ".join(_plain(lines))).casefold().strip()


def _longest_word_run(words: List[str]) -> int:
    best = run = 0
    for i, word in enumerate(words):
        run = run + 1 if i and word == words[i - 1] else 1
        best = max(best, run)
    return best


def check_quality(report: Report, options: Options) -> None:
    """Append warnings for cues that parsed correctly. Only cues with valid timing are looked at."""
    cues: List[Cue] = report.cue_list

    def warn(code: str, cue: Cue, message: str) -> None:
        report.issues.append(Issue(WARNING, code, f"Cue {cue.position}: {message}", cue.position, cue.line))

    previous: Optional[Cue] = None
    for cue in cues:
        seconds = (cue.end - cue.start) / 1000
        plain = _plain(cue.text)
        if options.min_duration is not None and seconds < options.min_duration:
            warn("too-short", cue, f"lasts {seconds:.3f} s; the minimum is {options.min_duration:g} s.")
        if options.max_duration is not None and seconds > options.max_duration:
            warn("too-long", cue, f"lasts {seconds:.1f} s; the maximum is {options.max_duration:g} s.")
        if options.max_cps is not None:
            characters = sum(len(line) for line in plain)
            if characters / seconds > options.max_cps:
                warn("fast-reading", cue, f"{characters / seconds:.1f} characters per second; the maximum is {options.max_cps:g}.")
        if options.max_line_length is not None:
            longest = max((len(line) for line in plain), default=0)
            if longest > options.max_line_length:
                warn("long-line", cue, f"a line has {longest} characters; the maximum is {options.max_line_length}.")
        if options.duplicate_timing and previous and (previous.start, previous.end) == (cue.start, cue.end):
            warn("duplicate-timing", cue, f"same start and end as cue {previous.position}.")
        if options.max_word_repeats is not None:
            run = _longest_word_run(_normal(cue.text).split())
            if run >= options.max_word_repeats:
                warn("repeated-text", cue, f"one word repeats {run} times in a row; possible loop in the transcription.")
        previous = cue

    if options.max_repeats is not None:
        start = 0
        while start < len(cues):
            text = _normal(cues[start].text)
            end = start + 1
            while end < len(cues) and text and _normal(cues[end].text) == text:
                end += 1
            if text and end - start >= options.max_repeats:
                warn("repeated-text", cues[start],
                     f"the same text repeats in {end - start} consecutive cues (cues {cues[start].position}-{cues[end - 1].position}); "
                     "possible hallucination or loop.")
            start = end
    report.issues.sort(key=lambda i: i.cue or 0)  # stable: keeps the order within a cue

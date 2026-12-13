"""Command line interface."""
import argparse
import glob
import json
import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple

from . import __version__
from .core import CODES, ERROR, Report, validate
from .quality import QUALITY_CODES, WHISPER, Options, check_quality, merge

ALL_CODES = {**CODES, **QUALITY_CODES}

EXTENSIONS = (".srt", ".vtt")

DESCRIPTION = """Check the structure and timing of SRT and WebVTT files without uploading them.
Exit codes: 0 no problems, 1 errors (or warnings with --strict), 2 a file could not be read or the usage is wrong."""


def _expand(patterns: List[str]) -> List[Tuple[str, Optional[str]]]:
    """Turn paths, directories and globs into (path, error) pairs. "-" means stdin."""
    found: List[Tuple[str, Optional[str]]] = []
    seen = set()

    def add(path: str) -> None:
        if path not in seen:
            seen.add(path)
            found.append((path, None))

    for pattern in patterns:
        if pattern == "-":
            add("-")
        elif os.path.isdir(pattern):
            matches = sorted(
                str(p) for p in Path(pattern).rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS
            )
            if not matches:
                found.append((pattern, "no .srt or .vtt files found in this folder"))
            for match in matches:
                add(match)
        elif os.path.exists(pattern) or not glob.has_magic(pattern):
            add(pattern)  # a plain path that does not exist is reported when it is read
        else:
            matches = sorted(m for m in glob.glob(pattern, recursive=True) if os.path.isfile(m))
            if not matches:
                found.append((pattern, "no such file"))
            for match in matches:
                add(match)
    return found


def _read(path: str) -> str:
    if path == "-":
        stream = getattr(sys.stdin, "buffer", None)
        data = stream.read() if stream is not None else sys.stdin.read().encode("utf-8")
    else:
        data = Path(path).read_bytes()
    return data.decode("utf-8-sig")


def _escape(value: str, prop: bool = False) -> str:
    value = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return value.replace(":", "%3A").replace(",", "%2C") if prop else value


def _label(path: str) -> str:
    return "<stdin>" if path == "-" else path


def main(argv=None):
    parser = argparse.ArgumentParser(prog="srt-check", description=DESCRIPTION)
    parser.add_argument("files", nargs="*", help="SRT or WebVTT files, folders or globs such as 'subs/**/*.srt'; '-' reads stdin")
    parser.add_argument("--strict", action="store_true", help="fail on warnings as well as errors")
    parser.add_argument("--format", choices=("text", "json", "github"), default="text", dest="output",
                        help="output format (default: text); 'github' prints workflow annotations")
    parser.add_argument("--input-format", choices=("auto", "srt", "vtt"), default="auto",
                        help="subtitle format (default: auto, from the WEBVTT header or the extension)")
    parser.add_argument("--ignore", action="append", default=[], metavar="CODE",
                        help="skip a rule by code; repeat or separate with commas (see --list-codes)")
    parser.add_argument("--list-codes", action="store_true", help="print the rule codes and exit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    _add_quality_options(parser)
    args = parser.parse_args(argv)

    if args.list_codes:
        for code, text in ALL_CODES.items():
            print(f"{code:18} {text}")
        return 0
    ignored = {c.strip() for item in args.ignore for c in item.split(",") if c.strip()}
    unknown = sorted(ignored - set(ALL_CODES))
    if unknown:
        parser.error(f"unknown rule code(s): {', '.join(unknown)}; see --list-codes")
    options = _quality_options(args)

    files = args.files
    if not files:
        if sys.stdin is None or sys.stdin.isatty():
            parser.error("no input: pass files, folders or globs, or pipe subtitles on stdin ('-')")
        files = ["-"]

    results = []
    for path, problem in _expand(files):
        entry = {"path": _label(path), "report": None, "error": problem}
        if problem is None:
            try:
                text = _read(path)
            except (OSError, UnicodeError) as exc:
                entry["error"] = str(exc)
            else:
                report = validate(text, args.input_format, "" if path == "-" else path)
                _quality_checks(report, options)
                report.issues = [i for i in report.issues if i.code not in ignored]
                entry["report"] = report
        results.append(entry)

    failed = False
    unreadable = any(e["error"] for e in results)
    for e in results:
        report = e["report"]
        if report and (report.errors or (args.strict and report.warnings)):
            failed = True
    _print(results, args)
    return 2 if unreadable else int(failed)


def _print(results, args) -> None:
    many = len(results) > 1
    if args.output == "json":
        files = []
        for e in results:
            item = {"path": e["path"]}
            if e["error"]:
                item.update(error=e["error"], cues=0, errors=0, warnings=0, issues=[])
            else:
                item.update(e["report"].as_dict())
            files.append(item)
        summary = {
            "files": len(files),
            "cues": sum(f["cues"] for f in files),
            "errors": sum(f["errors"] for f in files),
            "warnings": sum(f["warnings"] for f in files),
            "unreadable": sum(1 for f in files if f.get("error")),
        }
        print(json.dumps({"tool": "srt-check", "version": __version__, "files": files, "summary": summary}, indent=2))
        return
    total_errors = total_warnings = total_cues = 0
    for e in results:
        prefix = f"{e['path']}: " if many else ""
        if e["error"]:
            if args.output == "github":
                print(f"::error file={_escape(e['path'], True)}::{_escape('Could not read the subtitle file: ' + e['error'])}")
            where = f"{e['path']}: " if many else ""
            print(f"{where}Could not read the subtitle file: {e['error']}", file=sys.stderr)
            continue
        report: Report = e["report"]
        total_cues += report.cues
        total_errors += len(report.errors)
        total_warnings += len(report.warnings)
        for issue in report.errors + report.warnings:
            if args.output == "github":
                kind = "error" if issue.severity == ERROR else "warning"
                where = f",line={issue.line}" if issue.line else ""
                print(f"::{kind} file={_escape(e['path'], True)}{where},title=srt-check {issue.code}::{_escape(issue.message)}")
            else:
                print(f"{prefix}{issue.severity.upper()}: {issue.message}")
        print(f"{prefix}{report.cues} cue(s), {len(report.errors)} error(s), {len(report.warnings)} warning(s)")
    if many:
        print(f"Total: {len(results)} file(s), {total_cues} cue(s), {total_errors} error(s), {total_warnings} warning(s)")


def _add_quality_options(parser) -> None:
    group = parser.add_argument_group(
        "readability and transcription checks (warnings, off by default)",
        "Use --whisper for sensible defaults for speech-to-text output; any option below overrides it.",
    )
    group.add_argument("--whisper", action="store_true",
                       help="enable the checks below with defaults for Whisper, WhisperX and faster-whisper output")
    group.add_argument("--min-duration", type=float, metavar="SEC", help="warn on cues shorter than this (whisper: 0.1)")
    group.add_argument("--max-duration", type=float, metavar="SEC", help="warn on cues longer than this (whisper: 15)")
    group.add_argument("--max-cps", type=float, metavar="N", help="warn above this many characters per second (whisper: 25)")
    group.add_argument("--max-line-length", type=int, metavar="N", help="warn on lines longer than this many characters")
    group.add_argument("--max-repeats", type=int, metavar="N",
                       help="warn when the same text repeats in N consecutive cues (whisper: 3)")
    group.add_argument("--max-word-repeats", type=int, metavar="N",
                       help="warn when one word repeats N times in a row inside a cue (whisper: 8)")
    group.add_argument("--duplicate-timing", action="store_true",
                       help="warn when a cue has the same start and end as the previous one (whisper: on)")


def _quality_options(args) -> Options:
    base = WHISPER if args.whisper else Options()
    options = merge(
        base,
        min_duration=args.min_duration,
        max_duration=args.max_duration,
        max_cps=args.max_cps,
        max_line_length=args.max_line_length,
        max_repeats=args.max_repeats,
        max_word_repeats=args.max_word_repeats,
    )
    return merge(options, duplicate_timing=True if args.duplicate_timing else None)


def _quality_checks(report: Report, options: Options) -> None:
    if options.active:
        check_quality(report, options)

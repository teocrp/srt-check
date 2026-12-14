# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - not yet released

First packaged release. Existing usage (`python3 srt_check.py FILE`, `--strict`, exit codes 0/1/2, the `check()` function) is unchanged.

### Added
- Installable `srt-check` command and `python -m srt_check`; `--version`.
- Basic WebVTT (.vtt) validation, detected from the `WEBVTT` header or the extension.
- Several files at once, folders, globs (`'subs/**/*.srt'`) and stdin (`-`).
- `--format json` and `--format github` (workflow annotations), with cue and line numbers.
- Rule codes, `--ignore CODE` and `--list-codes`.
- Opt-in checks for speech-to-text output: `--whisper`, `--min-duration`, `--max-duration`,
  `--max-cps`, `--max-line-length`, `--max-repeats`, `--max-word-repeats`, `--duplicate-timing`.
- A composite GitHub Action (`action.yml`) and pre-commit hooks (`srt-check`, `srt-check-whisper`).
- CI for Python 3.9 to 3.13, and a PyPI release workflow with trusted publishing.
- A browser demo in `docs/` (runs locally in the page, no upload).
- CONTRIBUTING, SECURITY, issue and pull request templates.

### Changed
- The code moved from a single `srt_check.py` into the `srt_check/` package. `python3 srt_check.py`
  still works from a checkout through a small launcher.
- With several files, each issue line starts with the file path. Output for a single file is unchanged.
- A SRT timestamp with a period instead of a comma now gets a hint in its error message.

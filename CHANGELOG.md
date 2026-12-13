# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - Unreleased

First packaged release.

### Added
- Installable `srt-check` command and `python -m srt_check`.
- Offline validation of UTF-8 SubRip (.srt) files: cue numbering, missing text,
  invalid timestamps, end before start, out-of-order and overlapping cues.
- `--strict` mode, where warnings also fail the check.

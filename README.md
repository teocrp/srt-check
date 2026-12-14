# SRT Check

[![CI](https://github.com/teocrp/srt-check/actions/workflows/ci.yml/badge.svg)](https://github.com/teocrp/srt-check/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen)
<!-- Add the PyPI badge after the first release:
[![PyPI](https://img.shields.io/pypi/v/srt-check.svg)](https://pypi.org/project/srt-check/) -->

A small offline validator for UTF-8 SubRip (.srt) files, with basic WebVTT (.vtt) support.
It checks cue numbering, missing text, invalid timestamps, out-of-order cues, and overlaps.
It reports structure and timing, not caption accuracy or platform-specific requirements.
It never edits the file, never uploads it, and never prints caption text.

Optional checks look for problems that speech-to-text tools such as Whisper, WhisperX and
faster-whisper can produce: cues with identical timestamps, the same text repeated in a row,
a word looping inside a cue, and cues that are too short, too long or too fast to read.
They are heuristics that produce warnings, and they are off unless you ask for them.

It has no dependencies and needs Python 3.9 or newer.

## Install and run

From a checkout, with nothing to install:

```sh
python3 srt_check.py captions.srt
```

As a command (this works today):

```sh
pip install git+https://github.com/teocrp/srt-check
srt-check captions.srt
```

From PyPI, once release 0.1.0 is published: `pip install srt-check`.

Try it in the browser, without installing anything, in the [web demo](https://teocrp.github.io/srt-check/)
(available once GitHub Pages is enabled for this repository). The page runs the checks
locally in your browser and does not upload the file.

## Usage

```sh
srt-check captions.srt                  # one file
srt-check --strict captions.srt         # warnings fail the check too
srt-check 'subs/**/*.srt' episode.vtt   # several files and globs (quote globs so the tool expands them)
srt-check subs/                         # a folder: every .srt and .vtt inside it
cat captions.srt | srt-check -          # stdin
srt-check --format json captions.srt    # machine-readable output
srt-check --format github subs/         # GitHub Actions annotations
srt-check --ignore overlap,index-mismatch captions.srt
srt-check --list-codes                  # every rule code
```

The program exits with 0 on success, 1 for validation errors (or warnings in strict mode),
and 2 if a file can't be read or the command line is wrong. When several files are checked,
2 wins over 1, and 1 wins over 0. Adjacent cues whose boundaries touch are allowed. SRT
timestamps must use a comma before the milliseconds (`00:00:01,000`); WebVTT uses a period.

### Checks for Whisper and other speech-to-text output

```sh
srt-check --whisper talk.srt
```

`--whisper` turns on these warnings with starting values you can override:

| Code | Warns when | Default | Option |
|---|---|---|---|
| `too-short` | a cue lasts less than | 0.1 s | `--min-duration` |
| `too-long` | a cue lasts more than | 15 s | `--max-duration` |
| `fast-reading` | characters per second above | 25 | `--max-cps` |
| `duplicate-timing` | a cue has the same start and end as the previous one | on | `--duplicate-timing` |
| `repeated-text` | the same text repeats in this many consecutive cues | 3 | `--max-repeats` |
| `repeated-text` | one word repeats this many times in a row in a cue | 8 | `--max-word-repeats` |
| `long-line` | a line is longer than this many characters | off | `--max-line-length` |

Markup such as `<i>` is ignored when counting characters. Messages give the cue number and
line in the file, never the text itself. These checks cannot tell whether a transcription is
correct, and the thresholds are starting points, not a style guide.

### Example: check a Whisper transcription

```sh
whisper talk.mp3 --model small --output_format srt
srt-check --whisper talk.srt
```

A script version is in [examples/whisper_pipeline.sh](examples/whisper_pipeline.sh).

### Use it as a Python module

```python
from srt_check import validate

report = validate(open("captions.srt", encoding="utf-8-sig").read())
for issue in report.issues:
    print(issue.severity, issue.code, issue.cue, issue.line, issue.message)
```

## GitHub Action

```yaml
- uses: actions/checkout@v4
- uses: teocrp/srt-check@v0.1.0
  with:
    files: "subtitles/**/*.srt subtitles/**/*.vtt"
    whisper: "false"   # "true" adds the Whisper checks
    strict: "true"
```

Problems appear as annotations on the changed files. See [examples/workflows](examples/workflows).
The `v0.1.0` tag exists once the release is made; until then use a commit SHA or `main`.

## pre-commit

```yaml
repos:
  - repo: https://github.com/teocrp/srt-check
    rev: v0.1.0
    hooks:
      - id: srt-check
```

Use `srt-check-whisper` for the Whisper checks.

## Español

Valida subtítulos SRT (y WebVTT básico) sin conexión, sin modificar ni subir el archivo y sin
imprimir el texto de los subtítulos. Útil antes de entregar o publicar un video. En modo
estricto (`--strict`), los avisos también hacen fallar el control.

Con `--whisper` se activan avisos pensados para transcripciones automáticas: cues con los
mismos tiempos, texto repetido, palabras en bucle y cues demasiado cortos, largos o rápidos.
Son heurísticas y no sustituyen la revisión humana.

```sh
python3 srt_check.py subtitulos.srt
srt-check --whisper transcripcion.srt
```

Códigos de salida: 0 todo bien, 1 errores (o avisos con `--strict`), 2 archivo ilegible o uso
incorrecto. También funciona como GitHub Action y hook de pre-commit (ver arriba).

## Development

```sh
python3 -m unittest -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md). To report an issue,
share a small synthetic example instead of private captions.

MIT license. See [LICENSE](LICENSE).

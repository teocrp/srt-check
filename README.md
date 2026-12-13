# SRT Check

A small offline validator for UTF-8 SubRip (.srt) files. It checks cue numbering,
missing text, invalid timestamps, out-of-order cues, and overlaps. It reports
structure and timing, not caption accuracy or platform-specific requirements.
It never edits the file or prints caption text.

## Run

Requires Python 3.9+; no third-party dependencies.

```sh
python3 srt_check.py captions.srt
python3 srt_check.py --strict captions.srt
python3 -m unittest -v
```

The program exits with 0 on success, 1 for validation errors (or warnings in
strict mode), and 2 if the file can't be read. Adjacent cues whose boundaries
touch are allowed. This tool expects standard comma-separated SRT timestamps.

## Español

Valida subtítulos SRT sin conexión, sin modificar ni subir el archivo. Útil
antes de entregar o publicar un video. En modo estricto, los avisos también
hacen fallar el control.

To report an issue, share a small synthetic example instead of private captions.

MIT license. See LICENSE.

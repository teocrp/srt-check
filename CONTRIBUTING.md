# Contributing

Thanks for helping. This is a small project, and a small change with a test is the best kind.

## Ground rules

- No dependencies. The tool runs on the Python standard library, Python 3.9 and newer.
- Offline. Nothing is uploaded, and subtitle text is never printed or put in results.
- Existing commands keep working: `python3 srt_check.py FILE`, `srt-check FILE`, `--strict` and the exit codes.
- Please use synthetic examples in issues, fixtures and tests, never real private captions.

## Setup

```sh
git clone https://github.com/teocrp/srt-check
cd srt-check
python3 -m unittest -v
```

## Making a change

1. Open an issue first for anything larger than a small fix, so we can agree on the approach.
2. Add or update tests in `tests/`. Put new example files in `tests/fixtures/`.
3. Update README.md and CHANGELOG.md (under "Unreleased") when behavior changes.
4. If you change `srt_check/core.py` or `srt_check/quality.py`, refresh the browser demo copy: `python3 scripts/sync_demo.py`.
5. Open a pull request and describe what changed and why.

## Releasing (maintainers)

One-time setup:

1. On PyPI, add a trusted publisher for the project `srt-check`: owner `teocrp`, repository `srt-check`, workflow `release.yml`, environment `pypi`. For a project that does not exist yet, use PyPI's "pending publisher" form.
2. In the GitHub repository settings, create an environment named `pypi`.

For each release:

1. Update `__version__` in `srt_check/__init__.py` and move the "Unreleased" notes in CHANGELOG.md under the new version and date.
2. Merge to `main` once CI is green.
3. Create a GitHub release with the tag `v<version>`. The workflow checks the tag against the version, runs the tests, builds and publishes.

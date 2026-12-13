"""Copy the validation code into docs/srt_check/ for the browser demo (it runs in Pyodide).

Usage: python3 scripts/sync_demo.py
The command line parts (cli.py, __main__.py) are not needed in the browser.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "docs" / "srt_check"
SKIP = {"cli.py", "__main__.py"}

TARGET.mkdir(parents=True, exist_ok=True)
for old in TARGET.glob("*.py"):
    old.unlink()
for source in sorted((ROOT / "srt_check").glob("*.py")):
    if source.name not in SKIP:
        shutil.copyfile(source, TARGET / source.name)
        print("copied", source.name)

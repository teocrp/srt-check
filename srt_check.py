"""Run from a checkout without installing: python3 srt_check.py captions.srt

This is the same command as the installed `srt-check`. The code lives in the srt_check/ package.
"""
from srt_check import main

if __name__ == "__main__":
    raise SystemExit(main())

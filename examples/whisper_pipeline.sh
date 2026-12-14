#!/usr/bin/env bash
# Transcribe a file with Whisper and fail when the subtitles look broken.
# Usage: ./whisper_pipeline.sh talk.mp3 [model]
set -euo pipefail

audio="${1:?usage: whisper_pipeline.sh audio-file [model]}"
model="${2:-small}"
out="${audio%.*}.srt"

whisper "$audio" --model "$model" --output_format srt --output_dir "$(dirname "$audio")"

# Exit code 1 means errors; add --strict to fail on warnings too.
srt-check --whisper "$out"

#!/bin/bash
# usage: chunk.sh A B OUT   (renders film seconds [A,B) using a trimmed A-roll, so frame extraction does not fill the disk)
set -eo pipefail
cd "$(dirname "$0")/.."
A=$1; B=$2; OUT=$3; PY=$(command -v python || command -v python3)
export DUR=$(ffprobe -v error -select_streams v:0 -show_entries stream=duration -of csv=p=0 assets/aroll.mp4 | tr -d '\r')
ffmpeg -v error -y -ss $A -i assets/aroll.mp4 -t $($PY -c "print($B-$A)") -c:v libx264 -preset fast -crf 16 -g 25 -pix_fmt yuv420p -c:a aac -b:a 256k assets/aroll_c.mp4
CHUNK=$A:$B $PY tools/build.py
npx --yes hyperframes@${HF_VERSION:-0.10.61} render --fps 25 --crf 18 --workers 1 --frames-cache-dir off --start $A --end $B -o "$OUT" > "$OUT.log" 2>&1 || { tail -20 "$OUT.log"; exit 1; }
ls -la "$OUT"

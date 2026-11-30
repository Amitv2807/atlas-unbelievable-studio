#!/bin/bash
# Render a client compilation: timeline + mix -> source frames -> canvas effects capture (2560x1440) -> 24 Mbps H.264 + AAC 320k -> checks.
# Run from the repo root:  bash tools/compilation/render.sh clients/NAME OUT.mp4 [WORKERS=4]
# Long videos: frames are captured into PROJECT/build/fx (≈ 0.25 MB per frame at 1440p ⇒ ~27 MB per second of video); they are deleted after encoding.
set -e
source setup/env.sh
PJ=${1%/}; OUT=$2; WK=${3:-4}; mkdir -p "$(dirname "$OUT")"
[ -f "$PJ/project.json" ] || { echo "no $PJ/project.json"; exit 1; }
python -I tools/compilation/timeline.py "$PJ"
python -I tools/compilation/frames.py "$PJ"
T=$(python -c "import json;print(json.load(open('$PJ/build/timeline_full.json'))['total'])")
# serve the repo root for the effects page
if [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8790/tools/compilation/fx/index.html)" != 200 ]; then
  pkill -f "http.server 8790" || true
  (python -m http.server 8790 --bind 127.0.0.1 --directory "$PWD" >/dev/null 2>&1 &); sleep 1
fi
URL="http://127.0.0.1:8790/tools/compilation/fx/index.html?p=$PJ" node tools/capture.js 0 "$T" "$PJ/build/fx" "$WK" 30
ffmpeg -v error -y -framerate 30 -i "$PJ/build/fx/frame_%06d.jpg" -i "$PJ/build/mix.wav" -map 0:v -map 1:a \
  -c:v libx264 -preset slow -b:v 24000k -maxrate 28000k -bufsize 48000k -pix_fmt yuv420p \
  -c:a aac -b:a 320k -t "$T" -movflags +faststart "$OUT"
rm -r -- "$PJ/build/fx"
python -I ext/motionmaxxing/scripts/look.py "$OUT" --expect-audio | grep -E "integrated|FLAG|G0|G2"
echo "RENDER DONE $OUT"

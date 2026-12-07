#!/usr/bin/env bash
# Runs ON the pod: render a frame range in the background (survives SSH disconnects). Resumable:
# re-running skips frames that already exist; empty placeholders left by a crash are removed first.
#   pod_render.sh START END [SAMPLES] [STEP]
set -euo pipefail
S=$1; E=$2; N=${3:-96}; STEP=${4:-1}
cd /workspace/film
mkdir -p renders/frames_4k logs
find renders/frames_4k -name 'f*.png' -size 0 -delete
nohup /opt/blender/blender -b blend/film.blend --python scripts/04_render.py -- \
  --start "$S" --end "$E" --step "$STEP" --samples "$N" --out renders/frames_4k > "logs/render_${S}_${E}.log" 2>&1 &
echo "started pid $! frames $S-$E samples $N"

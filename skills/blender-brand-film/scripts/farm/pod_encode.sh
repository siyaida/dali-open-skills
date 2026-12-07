#!/usr/bin/env bash
# Runs ON the pod: pack a contiguous frame range into a visually lossless 10-bit 4:4:4 mezzanine
# (so tens of GB of 16-bit PNGs do not have to travel), plus a checksum.
#   pod_encode.sh START END [FPS]
set -euo pipefail
S=$1; E=$2; FPS=${3:-24}
cd /workspace/film
mkdir -p mezz
n=$((E - S + 1))
have=$(for i in $(seq "$S" "$E"); do f=$(printf 'renders/frames_4k/f%04d.png' "$i"); [ -s "$f" ] && echo ok; done | wc -l)
if [ "$have" -ne "$n" ]; then echo "MISSING frames: have $have of $n"; exit 1; fi
out=$(printf 'mezz/cg_%04d_%04d.mkv' "$S" "$E")
ffmpeg -y -hide_banner -loglevel error -framerate "$FPS" -start_number "$S" -i renders/frames_4k/f%04d.png -frames:v "$n" \
  -c:v libx264 -preset medium -crf 5 -pix_fmt yuv444p10le -g 24 \
  -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -color_range pc -vf "scale=out_color_matrix=bt709:out_range=pc" "$out"
sha256sum "$out" | tee "$out.sha256"
ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames,width,height,pix_fmt -of csv=p=0 "$out"
ls -la mezz/

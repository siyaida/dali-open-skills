#!/usr/bin/env bash
# Runs ON the rented pod. Installs Blender + FFmpeg, unpacks the project, and proves GPU rendering
# with one small test frame before any real work is queued.
#   BLENDER_VER=5.3.0 TEST_FRAME=500 bash pod_setup.sh
# Blender 5.3.0 is the current release and 5.2.5 the LTS (download.blender.org/release, Dec 2026).
# Use the same version you built the .blend with.
set -euo pipefail
BLENDER_VER=${BLENDER_VER:-5.3.0}
TEST_FRAME=${TEST_FRAME:-100}
W=/workspace/film
mkdir -p "$W" /opt
cd /workspace
if [ ! -x /opt/blender/blender ]; then
  url="https://download.blender.org/release/Blender${BLENDER_VER%.*}/blender-${BLENDER_VER}-linux-x64.tar.xz"
  echo "downloading $url"
  curl -fL --retry 3 -o /tmp/blender.tar.xz "$url"
  mkdir -p /opt/blender && tar -xJf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 && rm /tmp/blender.tar.xz
fi
export DEBIAN_FRONTEND=noninteractive
if ! command -v ffmpeg >/dev/null || ! ldconfig -p | grep -q libXi.so.6; then
  apt-get update -qq
  apt-get install -y -qq --no-install-recommends ffmpeg libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 libice6 libegl1 >/dev/null
fi
if [ -f /workspace/project.tar ]; then
  tar -xf /workspace/project.tar -C "$W" && rm /workspace/project.tar
fi
/opt/blender/blender --version | head -1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
cd "$W"
rm -rf renders/_gpu_test
/opt/blender/blender -b blend/film.blend --python scripts/04_render.py -- --start "$TEST_FRAME" --end "$TEST_FRAME" --scale 25 --samples 32 --out renders/_gpu_test 2>&1 | grep -E "cycles device|RENDER|Error|Traceback" || true
ls -la renders/_gpu_test/
test -s "$(printf 'renders/_gpu_test/f%04d.png' "$TEST_FRAME")" && echo "SETUP_OK"

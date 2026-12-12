#!/bin/bash
# Rebuild the photoreal 1080p print from Blender. Keep work and finished
# files together until the new release has been reviewed.
set -euo pipefail
cd "$(dirname "$0")/.."
CACHE="${CACHE:-$(mktemp -d)}"
mkdir -p "$CACHE"
CACHE="$(cd "$CACHE" && pwd)"
work="$CACHE/frames"
mix="$CACHE/mix"
release="$CACHE/release"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
scene="$CACHE/main.blend"
echo "Working directory: $CACHE"
if [[ "${REUSE:-0}" != 1 ]]; then
  if [[ -e "$scene" || -e "$work/render.json" ]]; then
    echo 'Use a new CACHE directory or REUSE=1 for a frame-exact resume.' >&2
    exit 2
  fi
  "$BLENDER" -t 12 -b --factory-startup --python-exit-code 1 -P blender/build.py -- \
    --metal "$CACHE" --output "$scene"
  sh blender/metal/textures.sh "$CACHE"
fi
[[ -s "$scene" && -s "$CACHE/cameras.bin" && -s "$CACHE/anim.bin" ]]
node blender/foley/mix.mjs "$CACHE" "$mix"
if [[ ! -s "$release/taohuayuan.blend" ]]; then
  "$BLENDER" -t 12 -b "$scene" --python-exit-code 1 -P blender/attach.py -- \
    "$mix/effects.flac" "$release/taohuayuan.blend"
fi
"$BLENDER" -t 12 -b "$release/taohuayuan.blend" --python-exit-code 1 -P blender/verify.py
python3 -u blender/metal/production.py "$CACHE" "$work" --reels main --width 1920 \
  --samples "${SAMPLES:-720}" --phases "${PHASES:-30}" --rows 360 --overlap
EDITIONS=subtitled bash blender/metal/finish.sh "$CACHE" "$work" "$release"
echo "1080p print: $release/taohuayuan.mp4"
echo "Blender project: $release/taohuayuan.blend"

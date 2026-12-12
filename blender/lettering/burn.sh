#!/bin/bash
# For the project's silent 1080p BT.709 master. Audio can be remuxed later.
set -euo pipefail
if [[ $# != 2 ]]; then
  echo "usage: bash blender/lettering/burn.sh silent.mp4 captioned.mp4" >&2
  exit 2
fi
here="$(cd "$(dirname "$0")" && pwd)"
spec="$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames -of csv=p=0 "$1")"
if [[ "$spec" != 1920,1080,24/1,5952 ]]; then
  echo "Expected 1920x1080, 24 fps, 5952 frames; received $spec" >&2
  exit 2
fi
node "$here/overlay.mjs" | ffmpeg -hide_banner -nostdin -n -i "$1" \
  -f rawvideo -framerate 24 -video_size 1280x288 -pixel_format rgba -i pipe:0 \
  -filter_complex '[1:v]scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuva420p[ink];[0:v][ink]overlay=x=320:y=792:alpha=straight:shortest=1[v]' \
  -map '[v]' -an -c:v libx264 -threads 8 -preset fast -crf 15 -g 48 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart "$2"

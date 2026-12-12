#!/bin/bash
# The default deliverable is the 1080p print with animated lettering.
# EDITIONS=all also exports a clean master and a 720p file on request.
# Encode each version directly from the lossless RGB reel. Each output gets
# just one RGB > BT.709 conversion. Project and cue sheet are assembled separately.
set -euo pipefail
cache="${1:?cache directory}"
work="${2:?RGB shot directory}"
out="${3:?release directory}"
title="${4:-taohuayuan}"
editions="${EDITIONS:-subtitled}"
case "$editions" in subtitled|all) ;; *) echo 'Expected EDITIONS=subtitled or all' >&2; exit 2;; esac
# ffmpeg only writes to private intermediary names on retries; release files
# are atomically replaced by mv after validating a complete video stream.
mkdir -p "$out"
framecheck() {
  [[ "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames -of csv=p=0 "$1")" == "$2" ]] || {
    echo "Unexpected stream in $1" >&2
    exit 1
  }
}
encode=(-map_metadata -1 -map_chapters -1 -c:v libx264 -pix_fmt yuv420p -threads 10 -preset slow -refs 4 -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 -crf 14 -g 48 -force_key_frames 4
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -video_track_timescale 24000 -movflags +faststart)
color='scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p'
for short in jiquan xichun; do
  src="$work/$short-rgb.mp4"
  [[ -e "$src" ]] || continue
  expected=288
  [[ $short != xichun ]] || expected=432
  framecheck "$src" "1080,1920,24/1,$expected"
  if [[ ! -e "$out/$short-vertical.mp4" ]]; then
    ffmpeg -nostdin -y -v error -i "$src" -i "$cache/mix/$short.m4a" -vf "$color" \
      -map 0:v -map 1:a "${encode[@]}" -c:a copy "$work/$short-post.mp4"
    framecheck "$work/$short-post.mp4" "1080,1920,24/1,$expected"
    mv "$work/$short-post.mp4" "$out/$short-vertical.mp4"
  fi
done

src="$work/main-rgb.mp4"
[[ -e "$src" ]] || exit 0
framecheck "$src" "1920,1080,24/1,5952"
mix="${5:-$cache/mix/ambient.m4a}"
# Preserve the lower margin within 听雨's 2:1 gate on the 16:9 deliverable.
type_y=792
if [[ "$title" == tingyu ]]; then type_y=742; fi
mux() {
  local key="$1" stamp="$2"
  if [[ ! -e "$out/$key.mp4" ]]; then
    local attempt
    attempt="$(mktemp -d "$work/$key-mux-XXXXXXXX")"
    local print="$work/$key-silent.mp4"
    local cover="film/cover.jpg"
    if [[ "$key" == taohuayuan && "$editions" == subtitled && -s "$cover" ]]; then
      # Dissolve during the instrumental opening. All subsequent GOPs are copied.
      python3 blender/lettering/opening.py "$print" "$src" "$cover" "$attempt/titled.mp4"
      ffmpeg -nostdin -v error -n -i "$cover" -vf 'scale=1920:1080:flags=lanczos' -frames:v 1 -q:v 1 "$attempt/poster.jpg"
      node blender/soundtrack.mjs "$attempt/titled.mp4" "$attempt/video.mp4" "$attempt/cues.srt" "$mix" "$attempt/poster.jpg"
      mv "$attempt/poster.jpg" "$out/poster.jpg"
      mv "$attempt/titled.mp4" "$work/$key-titled.mp4"
    else
      node blender/soundtrack.mjs "$print" "$attempt/video.mp4" "$attempt/cues.srt" "$mix"
    fi
    framecheck "$attempt/video.mp4" "$stamp"
    mv "$attempt/cues.srt" "$work/$key.srt"
    mv "$attempt/video.mp4" "$out/$key.mp4"
    rmdir "$attempt"
  fi
}
if [[ "$editions" == all && ! -e "$out/$title-clean.mp4" ]];then
  ffmpeg -nostdin -v error -y -i "$src" -vf "$color" -an "${encode[@]}" "$work/$title-clean-silent.mp4"
  mux "$title-clean" '1920,1080,24/1,5952'
fi
if [[ "$editions" == subtitled ]]; then
  if [[ ! -e "$out/$title.mp4" ]]; then
    early="${EARLY_SUBTITLED:-$(dirname "$0")/early.py}"
    if [[ "$title" == taohuayuan && -f "$early" && -f "$work/.early-subtitled/worker.lock" ]] &&
       python3 "$early" take "$cache" "$work" --wait 180 --recipe "$title" "$type_y" "$color" "${encode[@]}"; then
      framecheck "$work/$title-silent.mp4" '1920,1080,24/1,5952'
    else
      node blender/lettering/overlay.mjs | ffmpeg -v error -nostdin -y -i "$src" \
        -f rawvideo -framerate 24 -video_size 1280x288 -pixel_format rgba -i pipe:0 \
        -filter_complex "[0:v][1:v]overlay=x=320:y=$type_y:alpha=straight:format=rgb:shortest=1,$color[full]" \
        -map '[full]' -an "${encode[@]}" "$work/$title-silent.mp4"
    fi
    mux "$title" '1920,1080,24/1,5952'
  fi
elif [[ ! -e "$out/$title.mp4" || ! -e "$out/$title-720p.mp4" ]];then
  # Place the brush strokes before chroma subsampling and downsampling.
  node blender/lettering/overlay.mjs | ffmpeg -v error -nostdin -y -i "$src" \
     -f rawvideo -framerate 24 -video_size 1280x288 -pixel_format rgba -i pipe:0 \
     -filter_complex "[0:v][1:v]overlay=x=320:y=$type_y:alpha=straight:format=rgb:shortest=1,split=2[f][s];[f]$color[full];[s]scale=1280:720:in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p[small]" \
     -map '[full]' -an "${encode[@]}" "$work/$title-silent.mp4" \
     -map '[small]' -an "${encode[@]}" -crf 18 -threads 6 -maxrate 8500k -bufsize 17M "$work/$title-720p-silent.mp4"
  mux "$title" '1920,1080,24/1,5952'
  mux "$title-720p" '1280,720,24/1,5952'
fi
cp "$work/$title.srt" "$out/$title.srt"
if [[ ! -e "$out/poster.jpg" ]]; then
  ffmpeg -nostdin -v error -y -ss 20.5 -i "$src" -frames:v 1 -q:v 1 "$work/$title-poster.jpg"
  mv "$work/$title-poster.jpg" "$out/poster.jpg"
fi

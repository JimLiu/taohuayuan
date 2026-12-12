#!/bin/sh
# MTKTextureLoader may reject JPEG streams from some versions of libavcodec.
set -eu
cd "$1"
while IFS= read -r src; do
  case "$src" in
    */faces/*.jpg)
      target="$PWD/$(basename "$src").png"
      ffmpeg -loglevel error -nostdin -y -i "$src" -frames:v 1 "$target"
      echo "$target";;
    *) echo "$src";;
  esac
done < textures.txt > textures.tmp
mv textures.tmp textures.txt

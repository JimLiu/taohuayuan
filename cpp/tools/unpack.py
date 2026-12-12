#!/usr/bin/env python3
"""Recover Wuling mesh and motion packets without executing any JavaScript."""
import argparse
import base64
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import subprocess


def read_chunks(root, key, meta, out):
    size = 0
    with out.open('wb') as dst:
        for i, (name, length) in enumerate(meta):
            match = re.fullmatch(rf'{key}-{i}-([0-9a-f]{{14}})\.js', name)
            if not match or not 0 < length <= 4194304:
                raise ValueError(f'Invalid chunk entry {key}[{i}]')
            script = (root / name).read_bytes().strip()
            start = f'window.WulingData("{name}","'.encode()
            if not script.startswith(start) or not script.endswith(b'");'):
                raise ValueError(f'Incomplete {name}')
            block = base64.b64decode(script[len(start):-3], validate=True)
            if sha256(block).hexdigest()[:14] != match[1]:
                raise ValueError(f'Bad checksum in {name}')
            data = gzip.decompress(block)
            if len(data) != length:
                raise ValueError(f'Length mismatch in {name}')
            dst.write(data)
            size += len(data)
    return size


def decode_textures(dst):
    raw = (dst / 'textures.bin').read_bytes()
    with (dst / 'atlas.part').open('wb') as f:
        i = index = 0
        while i < len(raw):
            length, alpha = struct.unpack_from('<II', raw, i)
            i += 8
            if len(raw) - i < length or alpha not in (0, 1):
                raise ValueError(f'Bad texture number {index}')
            block = raw[i:i + length]
            rgba = subprocess.run(
                ['ffmpeg', '-nostdin', '-v', 'error', '-i', 'pipe:0', '-frames:v', '1',
                 '-pix_fmt', 'rgba', '-f', 'rawvideo', 'pipe:1'], input=block,
                stdout=subprocess.PIPE, check=True).stdout
            if len(rgba) != 768 * 768 * 4:
                raise ValueError(f'Unexpected image size in texture {index}')
            f.write(rgba)
            i += length
            index += 1
    (dst / 'atlas.part').replace(dst / 'atlas.rgba')
    print('Decoded', index, 'texture layers')


def prepare(src, dest):
    dest.mkdir(parents=True, exist_ok=True)
    manifest = (src / 'manifest.js').read_text().strip()
    prefix = 'window.WulingManifest='
    if not manifest.startswith(prefix) or not manifest.endswith(';'):
        raise ValueError('Not a Wuling scene')
    book = json.loads(manifest[len(prefix):-1])
    for key in ('world', 'geometry', 'textures', 'tracks'):
        part = dest / (key + '.part')
        print(key, read_chunks(src, key, book[key], part), 'bytes', flush=True)
        part.replace(dest / (key + '.bin'))
    decode_textures(dest)
    (dest / 'manifest.json').write_text(json.dumps(book, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dest', type=Path, help='directory for the C++ scene cache')
    parser.add_argument('--scene', type=Path, default=Path(__file__).resolve().parents[2] / 'film/scene')
    args = parser.parse_args()
    prepare(args.scene, args.dest)

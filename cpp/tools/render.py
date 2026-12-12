#!/usr/bin/env python3
"""Render 墨渡 from a decoded live scene. See cpp/README.md."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess as sp
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'blender/metal'))
from spool import digest, render_parts


def cuts(world):
    # Material, instance, lens, vegetation, pole, impact and blossom tables.
    data = world.read_bytes()
    offset = 0
    for i in range(7):
        length, = struct.unpack_from('<I', data, offset)
        if i == 2 and length != 128*5952:
            raise ValueError('Requires the full set of 5952 cameras')
        offset += 4 + length
    starts = [x[0] for x in struct.iter_unpack('<I', data[offset:])]
    if not starts or starts[0] != 1 or starts != sorted(set(starts)) or starts[-1] > 5952:
        raise ValueError('Invalid shot boundaries')
    return list(zip(starts, [x-1 for x in starts[1:]] + [5952]))


def build(dst, cache, args):
    dst.mkdir(parents=True, exist_ok=True)
    program = [ROOT/'cpp/src'/f for f in ('movie.cpp','wash.hpp','raster.hpp','scene.hpp','brush.hpp')]
    data = [cache/p for p in ('world.bin','geometry.bin','tracks.bin','atlas.rgba')]
    compiler = os.environ.get('CXX', 'c++')
    opts = ['-std=c++17','-O3','-ffast-math','-Wall','-Wextra','-pedantic','-pthread']
    spec = dict(compiler=compiler, flags=opts, width=args.width, aa=args.aa, shadow=args.shadow,
                cache=str(cache), inputs={f.name:digest(f) for f in program+data})
    marker = dst/'render.json'
    if marker.exists():
        if json.loads(marker.read_text()) != spec:
            raise ValueError('Program, scene or quality changed. Choose a different output folder.')
    else:
        if any(dst.glob('main/shot-*.mp4')):
            raise ValueError('Unidentified image files in destination')
        marker.write_text(json.dumps(spec,indent=2)+'\n')
    for src in program:
        dest = dst/src.name
        if not dest.exists():
            shutil.copyfile(src, dest)
        if digest(dest) != spec['inputs'][src.name]:
            raise ValueError('Staged source changed')
    binary = dst/'modu'
    if not binary.exists():
        tmp = dst/'modu.build'
        sp.run([compiler, *opts, dst/'movie.cpp', '-o', tmp], check=True)
        tmp.replace(binary)
    return binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cache',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--width',type=int,default=1920)
    parser.add_argument('--aa',type=int,choices=(1,2,3),default=2)
    parser.add_argument('--shadow',type=int,default=3072)
    parser.add_argument('--jobs',type=int,choices=range(1,17),default=4)
    parser.add_argument('--shots',nargs='+',type=int)
    args = parser.parse_args()
    if args.width % 16 or not 128 <= args.width*args.aa <= 5760 or args.width < 128:
        parser.error('Invalid width. Use a multiple of 16, at least 128, at most 5760/aa.')
    if not 128 <= args.shadow <= 6144:
        parser.error('Shadow map must be 128…6144')
    dst, cache = args.out.resolve(), args.cache.resolve()
    spans = cuts(cache/'world.bin')
    binary = build(dst, cache, args)

    def command(first, last):
        return [str(binary),str(cache),'--start',str(first),'--end',str(last),
                '--width',str(args.width),'--aa',str(args.aa),'--jobs',str(args.jobs),
                '--shadow',str(args.shadow)]

    render_parts(dst,'main',args.width,args.width*9//16,spans,command,
                 shots=args.shots,pixels='rgb24')


if __name__ == '__main__':
    main()

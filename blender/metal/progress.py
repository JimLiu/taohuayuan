"""Read an offline main film render without opening the GPU or the media files."""
import argparse
import json
from pathlib import Path
import re
import time


def progress(directory):
    work = directory if (directory/'render.json').is_file() else directory/'frames'
    config = json.loads((work/'render.json').read_text())
    cache = Path(config['cache'])
    cuts = list(map(int, (cache/'cuts.txt').read_text().split())) + [5953]
    if cuts[0] != 1 or sorted(set(cuts)) != cuts or config['style'] == 'year':
        raise ValueError('需要主片的分镜表')
    complete = frames = timed = underway = 0
    elapsed = rest_of_shot = 0.
    partial = []
    for i, (first, stop) in enumerate(zip(cuts, cuts[1:]), 1):
        base = work/'main'/f'shot-{i:02}-{first:04}-{stop-1:04}'
        done = base.with_suffix('.mp4').is_file()
        if done:
            complete += 1
            frames += stop - first
        log = base.with_suffix('.log')
        if not log.is_file():
            continue  # A verified shot imported from an earlier run may have no log.
        rows = re.findall(r'Frame (\d+) .*? ([0-9.]+)s elapsed', log.read_text(errors='replace'))
        if not rows:
            continue
        frame, seconds = int(rows[-1][0]), float(rows[-1][1])
        if not first <= frame < stop:
            raise ValueError(f'分镜和帧号不一致 {log}')
        timed += frame - first + 1
        elapsed += seconds
        if not done:
            frames += frame - first + 1
            partial.append((i, frame, stop-1, max(0, int(time.time()-log.stat().st_mtime))))
            if len(rows) > 1:
                # Use the current lighting and geometry for this shot only.
                underway += stop-1-frame
                rest_of_shot += (stop-1-frame)*seconds/(frame-first+1)
    total = cuts[-1] - 1
    print(f'渲染日志共 {frames}/{total} 帧（{frames/total:.1%}），已写完 {complete}/{len(cuts)-1} 镜')
    for shot, frame, last, age in partial:
        print(f'第 {shot} 镜已记录至 {frame}/{last} 帧，上次更新距今 {age} 秒')
    if timed and frames < total:
        rate = elapsed/timed
        seconds = rate*(total-frames-underway) + rest_of_shot
        eta = f'约 {round(seconds/60)} 分钟' if seconds >= 60 else '不足 1 分钟'
        print(f'已计时 {timed} 帧，平均 {rate:.2f} 秒/帧，预计剩余渲染{eta}')
    if (work/'main-rgb.mp4').is_file():
        print('已生成整片 RGB 缓存')
    status = work/'.early-subtitled/status.json'
    if status.is_file():
        data = json.loads(status.read_text())
        n = sum(part['frames'] for part in data['parts'])
        print(f'已送入字幕编码器 {n}/{total} 帧，进程记录为 {data["status"]}')
    if (directory/'release/taohuayuan.mp4').is_file():
        print('已找到成片', directory/'release/taohuayuan.mp4')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, help='CACHE 或主片分镜缓存目录')
    try:
        progress(parser.parse_args().directory)
    except FileNotFoundError as exc:
        parser.exit(1, f'未找到渲染记录或分镜表 {exc.filename}\n')

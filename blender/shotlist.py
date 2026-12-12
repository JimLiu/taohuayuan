"""Write timing and camera information from the actual project. Run in Blender."""
from pathlib import Path
import bpy

s=bpy.context.scene
root=Path(__file__).resolve().parent


def stamp(frame):
    t=(frame-1)/s.render.fps
    return f'{int(t//60):02d}:{t%60:06.3f}'


def shots():
    markers=sorted((m for m in s.timeline_markers if m.camera),key=lambda m:m.frame)
    yield '# 《桃花源记》镜头表\n'
    edition='绮春' if s.get('petal_style') else '武陵春'
    yield f'《{edition}》按李立宏的完整朗读编排，共 {len(markers)} 个主镜头。表中参数从 Blender 工程逐镜导出。时间从 00:00.000 起算，帧号从 1 开始，范围含末帧。'
    if edition=='武陵春':
        yield '写实、墨渡和听雨共用机位。可对照[写实分镜图](stills/storyboard.jpg)和[逐句字幕](../lettering/reading.srt)查阅。\n'
    else:
        yield '动画场景使用独立的镜头和造型，朗读及字幕的时间与写实版一致。\n'
    yield '| 镜号 | 机位 | 入点 | 帧范围 | 焦距 | 光圈 | 快门角 |'
    yield '| ---: | --- | ---: | ---: | ---: | ---: | ---: |'
    for i,mark in enumerate(markers):
        title=mark.camera.name.split(' · ',1)[-1]
        a=mark.frame
        b=markers[i+1].frame-1 if i<len(markers)-1 else s.frame_end
        d=mark.camera.data
        yield f'| {i+1:02d} | {title} | {stamp(a)} | {a}–{b} | {d.lens:g} mm | f/{d.dof.aperture_fstop:g} | {d.get("shutter_angle",162):g}° |'
    yield '\n以下为工程内预留的竖屏机位，单独编排，未剪入 1080p 正片。'
    for reel,label in [('jiquan','鸡犬相闻'),('xichun','溪春')]:
        yield f'\n## 竖屏短片《{label}》\n'
        yield '| 机位 | 短片入点 | 在工程中的帧范围 | 焦距 | 光圈 | 快门角 |'
        yield '| --- | ---: | ---: | ---: | ---: | ---: |'
        n=1
        for cam in sorted((o for o in s.objects if o.get('reel')==reel),key=lambda o:o['order']):
            a=cam['in']
            b=cam['out']
            d=cam.data
            yield f'| {cam.name} | {stamp(n)} | {a}–{b} | {d.lens:g} mm | f/{d.dof.aperture_fstop:g} | {d["shutter_angle"]:g}° |'
            n+=b-a+1
        yield f'\n共 {n-1} 帧，时长 {stamp(n)}。'


target='shots-petal.md' if s.get('petal_style') else 'shots.md'
(root/'notes'/target).write_text('\n'.join(shots())+'\n')

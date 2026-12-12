"""Finalize only the portable Blender project, after the engine-neutral bake."""
import bpy, hashlib
from pathlib import Path

def project(scene):
    import wind,story
    wind.install(scene)
    # Direct F12 renders use the same centred shutter, tapering at edits so
    # night/day changes and relocations are not exposed as streaks.
    r=scene.render
    r.use_motion_blur=True
    r.motion_blur_position='CENTER'
    angles={k.frame:k.camera.data.get('shutter_angle',162.)/360. for k in scene.timeline_markers if k.camera}
    prev=.45
    for f in sorted(set(list(angles)+[scene.frame_end+1])):
        now=angles.get(f,.45)
        for k,v in [(f-2,prev),(f-1,.0002),(f,.0002),(f+1,now)]:
            if 1<=k<=scene.frame_end:
                r.motion_blur_shutter=v
                r.keyframe_insert('motion_blur_shutter',frame=k)
        prev=now
    story.linear(scene)
    scene.frame_set(1)
    # Consolidated credits and fast navigation for an isolated copy.
    src=Path(__file__).resolve().parent
    script=scene.sequence_editor.strips[0]
    original=story.ROOT/'src/assets/audio/taohuayuan-lilihong.m4a'
    scene['audio_file_sha256']=hashlib.sha256(original.read_bytes()).hexdigest()
    scene['放映']='24 帧／秒，1–5952 帧，04:08。可直接拖动时间线，镜头标记已绑定相机。'
    scene['手册']='文本编辑器 → 00 · 读我'
    guide=bpy.data.texts.new('00 · 读我')
    title='绮春' if scene.get('petal_style') else '武陵春'
    guide.write(f"""《桃花源记 · {title}》
陶渊明 原作　｜　李立宏 朗读

时间从第 1 帧开始，24 帧每秒。原声放在视频序列编辑器第 1 通道，和图片素材一起打包。
在 3D 视图按小键盘 0 切换摄影机。时间线上可按镜头标记查找场面。实际位置单位为米。
前半段沿 +Y 逆流。溪口在 Y 约 42 米处，过山后到田畴。郡府、书斋在村子西面另设场地。
场景集合以编号排序。树、房舍与篱笆有共享母体，编辑前可先制作单用户副本。
“篙尖 • 水线”记录竹篙轴线与水面的交点，Z 记录篙尖的标高。风动保存在增量旋转曲线。
“武陵渔人 · 留记”控制放石头的手。席间渔人与村老的表情、口部和手势按旁白安排。

Cycles 设为 3840 × 2160、64 采样。建议先将分辨率百分比改为 25% 检查机位。
随附影片由 Blender 逐帧数据经独立 Metal 光线追踪输出。F12 使用 Cycles，色彩、水雾、
风动、快门和材质细节会有差异。模型和动作保留创作处理，村落没有对应的考古复原结论。
朗读和配乐来自原项目，公开发行前请确认使用范围。

镜头起始帧
""")
    for m in scene.timeline_markers:
        if not m.camera:continue
        guide.write(f"{m.frame:5d}     {m.name}\n")
    for label,name in [('11 · 人物与舟','cast.md'),('12 · 桃林与白鹭','orchard.md'),('13 · 屋舍与器物','hamlet.md'),('15 · 桃枝与山雀','boughs.md')]:
        bpy.data.texts.new(label).write((src/'notes'/name).read_text())
    bpy.data.texts.new('14 · 贴图与原声').write((src.parent/'assets-src/LICENSES.md').read_text()+'\n'+(src/'faces/SOURCES.md').read_text())
    bpy.ops.file.pack_all()
    assert script.sound.packed_file is not None
    assert hashlib.sha256(script.sound.packed_file.data).hexdigest()==scene['audio_file_sha256']

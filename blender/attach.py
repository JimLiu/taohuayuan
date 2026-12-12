"""Pack the field recordings and notes after the final geometry / sound bake.

Blender -b main.blend --python-exit-code 1 -P blender/attach.py -- effects.flac final.blend
"""
from pathlib import Path
import bpy
import sys
import hashlib

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import vertical


def install(scene,source,output):
    if not source.is_file() or output.exists():
        raise ValueError('Expected an effects stem and a new .blend path')
    strips=scene.sequence_editor.strips
    assert len(strips)==1 and strips[0].channel==1
    strip=strips.new_sound('武陵 · 溪流与村声',str(source.resolve()),2,1)
    strip.sound.name='溪流、风声、飞禽与鸡犬 · 48 kHz'
    assert strip.frame_final_start==1 and strip.frame_final_end==5953
    scene['effects_sha256']=hashlib.sha256(source.read_bytes()).hexdigest()
    guide=bpy.data.texts['00 · 读我']
    guide.write("""
音画与竖画幅
第 1 通道保留李立宏朗读原录音，第 2 通道是自然声与动作音效。任一通道均可独立静音。
“竖屏番外”集合内的相机另设 9∶16 机位，无需裁切宽银幕。选中相机后查看自定义属性，
in、out 为首尾帧（含末帧），order 为剪辑顺序。在副本中把输出设为 1080 × 1920 并
解除时间线相机绑定，再指定对应摄影机。本次仅交付横屏的 1080p 字幕视频。
书法字随朗读显现，影片中的字已与画面合成。实时网页可开关字幕。字形与动画的复现方法见 19 · 字幕，逐句时间表见 23 · 逐句校样。

""")
    for label,first,last,*_ in vertical.lenses():
        guide.write(f"{first:4d}–{last:4d}   {label}\n")
    # Refresh revised documentation on a geometry cache created before the final review.
    cast=bpy.data.texts['11 · 人物与舟']
    cast.clear()
    cast.write((root/'notes/cast.md').read_text())
    sheet='notes/shots-petal.md' if scene.get('petal_style') else 'notes/shots.md'
    for name,path in [('16 · 鸡犬与鱼','notes/animals.md'),('17 · 田野录音','foley/SOURCES.md'),
                      ('18 · 镜头表',sheet),('19 · 字幕','lettering/README.md'),
                      ('20 · 字体许可','lettering/OFL.txt'),('21 · 制作记录','notes/iterations.md'),
                      ('22 · 材料署名','notes/credits.md'),('23 · 逐句校样','lettering/reading.srt')]:
        bpy.data.texts.new(name).write((root/path).read_text())
    if scene.get('petal_style'):
        guide.write('\n绮春篇使用独立的圆润人物、花树、山体、灯光和服装配色。两版共用朗读时间线。\n')
    cover=root.parent/'film'/'cover.jpg'
    if not scene.get('petal_style') and cover.is_file():
        image=bpy.data.images.load(str(cover))
        image.name='桃花源记 · 片头封面'
        image.use_fake_user=True
        image.pack()
        assert hashlib.sha256(image.packed_file.data).digest()==hashlib.sha256(cover.read_bytes()).digest()
        guide.write('\n图像编辑器中的“桃花源记 · 片头封面”随工程打包。封面和书法在后期合成，'
                    '标题静置 66 帧，随后用 27 帧淡入第一镜，时间线不另加时长。\n')
    scene.frame_set(1)
    bpy.ops.file.pack_all()
    assert hashlib.sha256(strip.sound.packed_file.data).hexdigest()==scene['effects_sha256']
    output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()),compress=True)
    print('Packed',len(strips),'sound strips and',len(bpy.data.texts),'texts',flush=True)


if __name__=='__main__':
    install(bpy.context.scene,*map(Path,sys.argv[sys.argv.index('--')+1:]))

"""Blender read-only packed audio and documentation check. Does not link the scene or execute file scripts."""
from pathlib import Path
import sys,bpy,hashlib,re
root=Path.cwd()
args=sys.argv[sys.argv.index('--')+1:]
file=Path(args[0]).resolve()
assert file.is_file()
# Only load sounds and text data-blocks, unconnected to the working scene.
with bpy.data.libraries.load(str(file),link=False) as (src,dst):
    names=list(src.objects)
    dst.sounds=list(src.sounds)
    dst.texts=list(src.texts)
    dst.images=[name for name in src.images if name=='桃花源记 · 片头封面']
ref=[root/'src/assets/audio/taohuayuan-lilihong.m4a']
if len(args)>1:ref.append(Path(args[1]).resolve())
actual={}
for audio in dst.sounds:
    assert audio and audio.packed_file,audio.name
    digest=hashlib.sha256(audio.packed_file.data).hexdigest()
    actual[digest]=audio.name
    print('PACKED',audio.name,digest,flush=True)
assert len(dst.sounds)==len(ref),(list(actual.values()),[str(p)for p in ref])
for path in ref:
    assert hashlib.sha256(path.read_bytes()).hexdigest() in actual,path
contents={t.name:t.as_string() for t in dst.texts}
assert '00 · 读我' in contents
guide=contents['00 · 读我']
print('GUIDE',len(guide),repr(guide[:50]),repr(guide[-42:]),flush=True)
portrait=[o for o in names if re.match(r'^竖 \d+ · ',o)]
shots=[o for o in names if re.match(r'^\d\d · ',o)]
print('TEXTS',sorted(contents),flush=True)
print('CAMERAS',len(shots),len(portrait),flush=True)
assert len(portrait)==16
assert all((' · '+token) in guide for token in ('田间归牧','牛背倒骑','牧童短笛','处处志之','余韵'))
assert all(row in names for row in ('牧归 · 驮童','牧归 · 骑座','田塍 · 牧童'))
if len(ref)==2:
    for name,rel in [('11 · 人物与舟','notes/cast.md'),('16 · 鸡犬与鱼','notes/animals.md'),('17 · 田野录音','foley/SOURCES.md'),('18 · 镜头表','notes/shots-petal.md' if '绮春' in guide[:50] else 'notes/shots.md'),('19 · 字幕','lettering/README.md'),('20 · 字体许可','lettering/OFL.txt'),('21 · 制作记录','notes/iterations.md'),('22 · 材料署名','notes/credits.md'),('23 · 逐句校样','lettering/reading.srt')]:
        want=(root/'blender'/rel).read_text().strip()
        assert contents[name].strip()==want,name+' 与仓库版本不一致'
    assert '2 通道' in guide and '竖屏番外' in guide
    if '片头封面' in guide:
        assert len(dst.images)==1
        cover=dst.images[0].packed_file
        assert cover and hashlib.sha256(cover.data).digest()==hashlib.sha256((root/'film/cover.jpg').read_bytes()).digest()
        print('PACKED title card OK')
    print('PACKED release OK')
else:print('PACKED pre-mix stage OK')

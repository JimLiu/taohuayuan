"""Standalone travelling shot of the small landing from 桃花源记."""
import argparse
from hashlib import sha256
from math import sin,cos,tau,hypot
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'metal')]
import camera,terrain,ford,islet_grove
from seasons import weather,canopy,snow,lens
from story import linear

ap=argparse.ArgumentParser()
ap.add_argument('--output',type=Path)
ap.add_argument('--metal',type=Path)
ap.add_argument('--audio',type=Path)
ap.add_argument('--review',type=Path)
ap.add_argument('--layout',action='store_true',help='omit visiting birds, fish and airborne particles')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='桃花源记 · 柳汀四时'
camera.configure(s,3840,96)
s.render.fps=weather.FPS
s.render.fps_base=1
s.frame_start,s.frame_end=1,weather.FRAMES
s.render.use_motion_blur=True
s.render.motion_blur_position='CENTER'
s.render.motion_blur_shutter=.46
s['season_year']=True
s.render.filepath='//frames/islet-'

def block(name,fn,*values):
    col=bpy.data.collections.new(name)
    s.collection.children.link(col)
    result=fn(*values)
    for ob in list(s.collection.objects):
        col.objects.link(ob)
        s.collection.objects.unlink(ob)
    print(name,len(col.objects),flush=True)
    return result

def pool():
    # Model the submerged shelves and bed as well as the water interface.
    def depth(u,v):
        x=(u-.5)*73
        y=(v-.5)*73
        r=hypot(x*.812,y)
        cobble=.15*sin(2.117*x+3.127*y)+.066*cos(8.117*y+.625*x)*cos(6.47*x)
        z=-1.21-.72*min(1,max(0,(r-2.5)*.374))-.212*max(0,r-5)+cobble
        return ford.CX+x,ford.CY+y,z
    floor=terrain.material('潭底 · 卵石',(.062,.093,.082),.91)
    terrain.grid('深潭与砂床',260,260,depth,floor)
    water=terrain.stream()
    water.name='清溪 · 四时云影'
    terrain.grid('柳汀 · 一泓春水',48,48,
        lambda u,v:(ford.CX+(u-.5)*120,ford.CY+(v-.5)*120,ford.WATER),water)
    shader=water.node_tree.nodes['Principled BSDF']
    shader.inputs['Transmission Weight'].default_value=.73
    shader.inputs['Roughness'].default_value=.059
    field=next(n for n in water.node_tree.nodes if n.type=='TEX_NOISE')
    field.inputs['W'].driver_remove('default_value')
    field.inputs['W'].driver_add('default_value').driver.expression='1.7*sin(2*pi*(frame-1)/2280)'
    for t,weights in weather.KEYS:
        season=((.026,.101,.195),(.026,.221,.179),(.078,.108,.136),(.068,.131,.198))
        sock=shader.inputs['Base Color']
        sock.default_value=(*tuple(sum(w*tint[j] for w,tint in zip(weights,season)) for j in range(3)),1.)
        sock.keyframe_insert('default_value',frame=1+round(t*weather.FPS))
    return water

def lighting():
    sun,sky,haze=camera.environment(s)
    # This study is confined to a pond. There are no lamps from the tunnel.
    for name in ('仿佛若有光','洞壁返照'):
        bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
    haze.default_value=.0026
    keys=[((-.67,.426,.68),6.65,(1.,.864,.681),.572,.137),
          ((-.474,.461,.896),6.98,(1.,.954,.807),.633,.114),
          ((-.707,.558,.363),7.275,(1.,.483,.174),.446,.154),
          ((-.63,.335,.611),4.61,(.877,.918,1.),.793,.002)]
    for t,w in weather.KEYS:
        frame=1+round(t*weather.FPS)
        direction,energy,c,env,ev=(sum((Vector(k[j])*q for k,q in zip(keys,w)),Vector((0,0,0)))
                    if j in (0,2) else sum(k[j]*q for k,q in zip(keys,w)) for j in range(5))
        r=(-direction).to_track_quat('-Z','Y').to_euler()
        if frame>1:r.make_compatible(sun.rotation_euler)
        sun.rotation_euler=r
        sun.data.energy=energy
        sun.data.color=c
        sky.default_value=env
        s.view_settings.exposure=ev
        sun.keyframe_insert('rotation_euler',frame=frame)
        sun.data.keyframe_insert('energy',frame=frame)
        sun.data.keyframe_insert('color',frame=frame)
        sky.keyframe_insert('default_value',frame=frame)
        s.view_settings.keyframe_insert('exposure',frame=frame)
    linear(sun)
    linear(sun.data)
    cam=camera.eye('四时 · 环岛',*lens.camera_at(0.),lens.LENS,lens.STOP)
    cam.data['shutter_angle']=165.6
    for f in range(1,weather.FRAMES+2,4):
        pos,aim=lens.camera_at((f-1)/weather.FPS)
        cam.location=pos
        r=(aim-pos).to_track_quat('-Z','Y').to_euler()
        if f>1:r.make_compatible(cam.rotation_euler)
        cam.rotation_euler=r
        cam.data.dof.focus_distance=(aim-pos).length
        for k in ['location','rotation_euler']:cam.keyframe_insert(k,frame=f)
        cam.data.dof.keyframe_insert('focus_distance',frame=f)
    linear(cam)
    linear(cam.data)
    s.camera=cam
    first=s.timeline_markers.new('春 · 云影',frame=1)
    first.camera=cam
    for t,title in [(10.42,'夏 · 荷风'),(18.51,'秋 · 流丹'),(26.61,'冬 · 初雪'),(35.65,'春 · 新芽')]:
        s.timeline_markers.new(title,frame=round(t*weather.FPS)+1)
    return cam

block('01 | 天光与镜头',lighting)
block('02 | 深潭',pool)
block('03 | 水亭石矶',ford.build)
block('04 | 榆树与荇叶',islet_grove.build)
block('05 | 荣枯',canopy.prepare)
block('06 | 积雪',snow.build)
if not args.layout:
    from seasons import visitors,drift,banks
    block('07 | 鱼与鸟',visitors.build)
    block('08 | 落花、秋叶与飞雪',drift.build)
    block('09 | 近岸双樟',banks.build)
s.frame_set(1)
if args.metal:
    from export import bake
    bake(args.metal,s,review=args.review)
if args.audio:
    audio=args.audio.resolve()
    track=s.sequence_editor_create().strips.new_sound('岛边 · 38 秒',str(audio),1,1)
    if track.frame_final_end!=weather.FRAMES+1:raise ValueError('Wrong duration of island score')
    s['audio_file_sha256']=sha256(audio.read_bytes()).hexdigest()
if args.output:
    args.output.parent.mkdir(parents=True,exist_ok=True)
    guide=bpy.data.texts.new('00 · 读我')
    guide.write("""柳汀四时  |  《桃花源记》番外
从“良田、美池”的水榭出发，同一座岛的完整四季。三维环拍 38 秒，60 帧每秒。
第一帧是春分光景，十秒后荷风吹过，十八秒后入秋，二十七秒前后积雪，
末尾树叶重新萌生。相机沿封闭轨道运动。可在时间线上选择季节标记。
树和灌木用真实叶片形态键与季节调色。屋瓦、枝条、栏杆与石阶上各有独立雪层。
工程可用 Cycles 以 4K 渲染。随附影片为同一场景经自制 Metal 渲染器生成的 1080p 版。
""")
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active
            v.overlay.show_overlays=False
            v.region_3d.view_perspective='CAMERA'
            v.shading.color_type='MATERIAL'
    s.frame_set(1)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()),compress=True)

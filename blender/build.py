"""Blender 5.3+ background entry point. See README.md for examples."""
import bpy, sys, os, argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'metal')]
import vertical, fish, marsh, songbirds, splash, cricket, cascade, terrain, camera, basin, orchard, hamlet, story, egrets, spring, meadow
from math import pi
ap=argparse.ArgumentParser()
ap.add_argument('--output',type=Path)
ap.add_argument('--metal',type=Path)
ap.add_argument('--petal',action='store_true',help='build the rounded, animated companion edition')
ap.add_argument('--quick',action='store_true')
ap.add_argument('--review',type=Path,help='only evaluate matrices for the listed frames, for preview')
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='桃花源记 • 武陵春'
camera.configure(s,3840,64)
if args.petal:
    import petal_world
    s['petal_style']=True
    petal_world.install()
else:
    import natural_cast
    s['willow_landing']=True
    basin.WIDE_POOL=True
    fish.BREACHES=(fish.BREACHES[0],(2149,(-19.81,96.91,-.13),(1.29,.613),.575,.351))
    natural_cast.install()

def block(name,fn,*args):
    col=bpy.data.collections.new(name)
    s.collection.children.link(col)
    result=fn(*args)
    for o in list(s.collection.objects):
        col.objects.link(o)
        s.collection.objects.unlink(o)
    print(name,len(col.objects),flush=True)
    return result

lights=block('01 | 日光与水汽',camera.environment,s)
block('02 | 武陵群山',terrain.mountains)
spray=block('03 | 忽逢桃花林',terrain.river,orchard)
block('03b | 芳草鲜美',meadow.build)
block('04 | 落英缤纷',orchard.fall,(0,0,.006),(13,80,5.4),2470)
block('04b | 离枝花雨',cascade.build)
block('05 | 初极狭',terrain.cave)
block('05b | 山林',terrain.cliff_grove,orchard)
block('05c | 溪源与垂根',spring.build)
block('06 | 良田美池',basin.fields)
block('07 | 屋舍俨然',basin.village,hamlet,orchard)
block('07b | 炊烟',camera.cooking)
block('07c | 白鹭',egrets.build)
shoal=block('07d | 溪鱼与池鱼',fish.build)
block('07e | 水岸泽蛙',marsh.build)
block('07f | 还枝',songbirds.build)
ground=block('08 | 往来种作',story.actors)
block('08b | 入水与涟漪',splash.build)
block('08c | 促织',cricket.build)
if not args.quick:
    import annex
    block('09 | 郡下与南阳',annex.build)
if s.get('willow_landing'):
    import ford,islet_grove,waterside,root_bank
    block('07g | 柳汀 · 水榭与石阶',ford.build)
    block('07h | 石矶 · 草木',islet_grove.build)
    block('07i | 汀前 · 游鱼',waterside.shoal,shoal)
    block('07j | 岸树 · 根盘',root_bank.build)
import buffalo, herdboy, pasture
s['spring_tillage']=True
block('08d | 春耕 · 水牛与木耙',buffalo.build,args.petal)
ox=block('08e | 出洞 · 田间归牧',pasture.build,ground,args.petal)
block('08f | 牛背 · 倒骑横笛',herdboy.build,ox,args.petal)
s['pasture_footfalls']=list(pasture.CONTACTS)
block('10 | 分镜与原声',story.direct,s,lights)
block('11 | 竖屏番外 · 9比16',vertical.build)
if args.petal:petal_world.finish(s)
s.frame_set(1)
s.render.filepath='//frames/ty-'
s.render.image_settings.file_format='PNG'
if args.metal:
    from export import bake
    bake(args.metal,s,args.quick,args.review)
if args.output:
    args.output.parent.mkdir(parents=True,exist_ok=True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            v=area.spaces.active
            v.clip_end=1600
            v.overlay.show_overlays=False
            v.region_3d.view_perspective='CAMERA'
            v.shading.color_type='MATERIAL'
    import finish
    finish.project(s)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()),compress=True)

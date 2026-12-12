"""Run with Blender -b <file> --python-exit-code 1 -P blender/verify.py."""
from pathlib import Path
import sys
from mathutils import Vector
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import story

s=bpy.context.scene
assert (s.frame_start,s.frame_end,s.render.fps)==(1,5952,24)
assert (s.render.resolution_x,s.render.resolution_y)==(3840,2160)
shots=story.shots(s.get('petal_style',False),s.get('willow_landing',False),s.get('spring_tillage',False))
assert len(s.timeline_markers)==len(shots)
assert all(img.packed_file for img in bpy.data.images if img.source=='FILE' and img.users)
tracks=2 if s.get('effects_sha256') else 1
assert len(bpy.data.sounds)==tracks and all(sound.packed_file for sound in bpy.data.sounds)
for shot in shots:
    t,name,origin,_,_,_,lens,_=shot
    s.frame_set(story.frame(t))
    assert s.camera.name.endswith(name), (s.frame_current,s.camera.name,name)
    assert (s.camera.location-Vector(origin)).length < .001, (name, s.camera.location, origin)
    assert abs(s.camera.data.lens-lens)<.001
    expected, _ = story.boat_pos((s.frame_current-1)/s.render.fps)
    assert (s.objects['武陵 · 渔舟'].location-Vector(expected)).length<.001, (name, s.frame_current)
    assert s.camera.data.dof.focus_distance > .1
def where(f):
    s.frame_set(f)
    return tuple(s.objects['武陵 · 渔舟'].location)
assert where(45)!=where(72)
assert where(1230)[2]>-.05 and where(1540)[2]<-50 and where(5000)[2]<-50
assert len([o for o in s.objects if o.name.startswith('竹') or o.name.startswith('斑竹')]) > 10
print('Verified',len(s.objects),'scene objects,',len(bpy.data.images),'images,',
      len(bpy.data.sounds),'audio,',len(s.timeline_markers),'cuts,',len(bpy.data.shape_keys),'morph tracks')

# The portable file can be moved away from the source tree. Check the
# original compressed recording itself, not only a VSE strip name or path.
import hashlib
from mathutils import Vector
assert s.sequence_editor and len(s.sequence_editor.strips)==tracks
for i,strip in enumerate(sorted(s.sequence_editor.strips,key=lambda a:a.channel),1):
    assert strip.type=='SOUND' and not strip.mute and strip.channel==i
    assert strip.frame_final_start==1 and strip.frame_final_end==5953
    assert hashlib.sha256(strip.sound.packed_file.data).hexdigest()==s['audio_file_sha256' if i==1 else 'effects_sha256']
if tracks==2:
    assert '16 · 鸡犬与鱼' in bpy.data.texts and '18 · 镜头表' in bpy.data.texts
import vertical
portrait=sorted([o for o in s.objects if o.type=='CAMERA' and o.get('reel')],key=lambda o:o['order'])
assert len(portrait)==len(vertical.lenses())==16
frames={'jiquan':0,'xichun':0}
for ob,row in zip(portrait,vertical.lenses()):
    name,start,end,*_,lens,aperture,angle=row
    assert ob.name.endswith(name) and (ob['in'],ob['out'])==(start,end)
    frames[ob['reel']]+=end-start+1
    assert ob.data.sensor_fit=='HORIZONTAL' and abs(ob.data.lens-lens)<.001
    for frame in (start,(start+end)//2,end):
        s.frame_set(frame)
        eye,aim=map(Vector,vertical.pose(row,frame))
        assert (eye-ob.location).length<.001
        assert abs((aim-eye).length-ob.data.dof.focus_distance)<.001
assert frames=={'jiquan':288,'xichun':432}
assert '00 · 读我' in bpy.data.texts
assert s.render.use_motion_blur
assert len([o for o in s.objects if o.get('wind_rig')])>=8500
for mid in [137,596,805,1188,1708,2096,3230,4311,4940,5655,5904]:
    s.frame_set(mid)
    assert abs(s.render.motion_blur_shutter-s.camera.data.get('shutter_angle',162.)/360.)<.001
    assert s.camera.data.dof.use_dof and s.camera.data.dof.aperture_fstop>1.
for marker in s.timeline_markers:
    s.frame_set(marker.frame)
    assert s.render.motion_blur_shutter<.001
    assert s.camera is marker.camera

# Check moving mesh / shader anchors against the actual bamboo tube.
actor=s.objects['武陵渔人 · punt']
shaft=next(o for o in actor.children if o.name.startswith('衣袖'))
for f in [1,17,39,58,79,493,546,705,813,1014,4865,5097,5300]:
    s.frame_set(f)
    po=shaft.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a,b=[po.matrix_world@(sum((po.data.vertices[i].co for i in range(n,n+14)),Vector())/14.) for n in (0,14)]
    contact=a.lerp(b,-a.z/(b.z-a.z))
    contact.z=a.z
    assert (contact-s.objects['篙尖 • 水线'].location).length<.0001, f

hand=s.objects['武陵渔人 · 留记']
stones=[o for o in hand.parent.children if o.name.startswith('溪石 • 路标')]
assert len(stones)==3
for f in [4924,4930,4939,4940,4945]:
    s.frame_set(f)
    assert min((hand.location-k.location).length for k in stones)<.0001
s.frame_set(4968)
assert min((hand.location-k.location).length for k in stones)>.28
s.frame_set(5205)
assert all(k.matrix_world.translation.z < -10. for k in stones)
print('Verified packed narration, shutter, editable wind, pole and marker continuity.')

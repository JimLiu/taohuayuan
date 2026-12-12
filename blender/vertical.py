"""Two short films photographed in the same Blender world at 9:16.

These cameras do not take over the full-length timeline. Each has a source
interval and a reel identifier, so a user can change position, focal length
or focus in the .blend and rebake the additional cameras along with the film.
"""
from math import sin,cos,pi
from pathlib import Path
import struct


def move(a,b,t):
    return tuple(u+(v-u)*t for u,v in zip(a,b))


def lenses():
    # title, source interval inclusive, start/end positions and targets,
    # focal length for a 36 mm horizontal gate, aperture, shutter angle.
    takes=[
        ('鸡犬 · 一粒粟',2574,2592, (.264,110.321,.308),(.301,110.37,.262),
         (.068,111.541,.218),(.214,111.575,.211),59,4.65,117),
        ('鸡犬 · 觊觎',2593,2607, (.274,110.237,.317),(.431,110.287,.31),
         (.745,111.609,.243),(.763,111.6,.267),68,4.1,119),
        ('鸡犬 · 争先',2608,2641, (.427,109.264,.534),(.861,109.285,.486),
         (.493,111.593,.323),(.494,111.597,.416),56,3.1,94),
        ('鸡犬 · 回扑',2642,2664, (-1.284,110.354,1.337),(-1.248,110.286,1.188),
         (.439,111.564,.316),(.433,111.574,.311),66,6.12,86),
        ('鸡犬 · 退让',2665,2693, (.201,110.251,.526),(.237,110.415,.491),
         (.726,111.614,.306),(1.18,111.777,.285),51,4.35,122),
        ('鸡犬 · 收翅',4436,4481,(-1.16,109.645,.466),(-.718,109.775,.469),
         (-1.106,111.608,.383),(-.768,111.617,.359),53,2.61,111),
        ('鸡犬 · 拾遗',4482,4514,(-.026,110.965,.493),(.103,110.995,.384),
         (.463,112.486,.302),(.427,112.575,.303),60,2.86,117),
        ('鸡犬 · 侧耳',4515,4555,(2.092,110.108,.563),(2.216,110.149,.582),
         (2.129,111.768,.334),(2.203,111.544,.317),38,3.39,114),
        ('鸡犬 · 报晓',4556,4603,(1.89,110.262,.431),(2.317,110.35,.489),
         (2.145,111.612,.339),(2.26,111.486,.363),56,3.26,120),
        ('溪春 · 跃鲤',213,271, (-.59,-59.97,1.904),(.97,-60.328,.75),
         (-.224,-58.113,-.048),(.942,-57.917,.058),82,7.05,94),
        ('溪春 · 夹岸',476,551, (None,), (None,), (0.,0.,0.),(0.,0.,0.),34,6.95,162),
        ('溪春 · 桃蕊',567,625, (-4.025,-4.75,1.926),(-3.962,-4.66,1.908),
         (-4.015,-4.014,1.888),(-3.997,-4.004,1.894),86,10.54,151),
        ('溪春 · 花雨',678,759, (-3.057,-13.213,.321),(-2.367,-10.952,.346),
         (-3.07,-6.71,.655),(-1.429,-3.78,.722),49,4.04,152),
        ('溪春 · 两跳',2191,2256,(None,),(None,),(0,0,0),(0,0,0),109,10.35,89),
        ('溪春 · 春声',2531,2573, (-15.646,94.545,2.312),(-15.573,94.601,2.293),
         (-15.735,95.297,2.124),(-15.722,95.308,2.136),158,9.5,128),
        ('溪春 · 灯下',4329,4375,(None,),(None,),(0,0,0),(0,0,0),127,17.,126)]
    return takes


def pose(row,f):
    import marsh,story,cricket
    label,start,end,pos1,pos2,q1,q2,lens,ap,sh=row
    t=(f-start)/(end-start)
    u=t+.21*t*(1-t)*(2*t-1)
    if label.endswith('两跳'):
        eye,aim=marsh.track(f)
        return eye,aim
    if label.endswith('夹岸'):
        (x,y,z),ang=story.boat_pos((f-1)/24)
        return (x+.8-u*.84,y-8.32+1.45*u,2.24-.69*u),(x-.25,y+.25,.91+.15*u)
    if label.endswith('灯下'):
        pos1,pos2,q1,q2=cricket.SHOT[:4]
        pos1=(*pos1[:2],pos1[2]+.011)
        pos2=(*pos2[:2],pos2[2]+.008)
    eye=move(pos1,pos2,u)
    aim=move(q1,q2,u)
    return eye,aim


def build():
    from mathutils import Vector
    import bpy,camera,story
    for i,row in enumerate(lenses()):
        name,start,end,*_,lens,ap,sh=row
        ob=camera.eye(f'竖 {i+1:02} · '+name,*pose(row,start),lens,ap)
        ob['reel']='jiquan' if name.startswith('鸡犬') else 'xichun'
        ob['in']=start
        ob['out']=end
        ob['order']=i
        ob.data['shutter_angle']=sh
        ob.data.sensor_fit='HORIZONTAL'
        ob.data.sensor_width=36.
        ob.data.display_size=.2
        for f in range(start,end+1):
            eye,target=map(Vector,pose(row,f))
            ob.location=eye
            a=(target-eye).to_track_quat('-Z','Y').to_euler()
            if f>start:a.make_compatible(ob.rotation_euler)
            ob.rotation_euler=a
            ob.data.dof.focus_distance=(target-eye).length
            ob.data.dof.keyframe_insert('focus_distance',frame=f)
            for prop in ('location','rotation_euler'):
                ob.keyframe_insert(prop,frame=f)
        story.linear(ob)
        story.linear(ob.data)


class Cache:
    def __init__(self,folder,scene):
        self.lookup={}
        self.folder=Path(folder)
        self.cuts=set()
        self.blob=bytearray(scene.frame_end*128)
        streams={}
        for ob in sorted((x for x in scene.objects if x.get('reel') and x.type=='CAMERA'),
                         key=lambda x:x['order']):
            ids=range(int(ob['in']),int(ob['out'])+1)
            streams.setdefault(ob['reel'],[]).extend(ids)
            self.cuts.update((ids.start,ids.stop))
            for f in ids:
                if f in self.lookup:raise ValueError('Portrait cameras overlap')
                self.lookup[f]=ob
        for reel,frames in streams.items():
            (self.folder/(reel+'.txt')).write_text('\n'.join(map(str,frames)))
        self.streams=streams

    def write(self,f,params):
        if f not in self.lookup:return
        ob=self.lookup[f]
        mat=ob.matrix_world.to_3x3()
        d=ob.data
        data=list(struct.unpack('<32f',params))
        data[:15]=[*ob.matrix_world.translation,d.lens,*(-mat.col[2]),d.dof.focus_distance,
                   *mat.col[0],d.dof.aperture_fstop,*mat.col[1]]
        data[27]=d.get('shutter_angle',162.)
        struct.pack_into('<32f',self.blob,(f-1)*128,*data)

    def save(self):
        if not self.lookup:return
        (self.folder/'portrait-cameras.bin').write_bytes(self.blob)
        (self.folder/'portrait-cuts.txt').write_text('\n'.join(map(str,sorted(self.cuts))))
        print('Vertical frame counts',[(k,len(v)) for k,v in self.streams.items()],flush=True)

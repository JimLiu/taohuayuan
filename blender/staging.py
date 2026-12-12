"""Floor contact, walking trajectories and the fisherman's wayfinding stones."""
from math import cos, sin, pi, tau, atan2
from random import Random
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import basin, terrain, cast

class Footing:
    """Measure the actual triangulated lane, courtyard and tunnel surfaces."""
    def __init__(self):
        deps=bpy.context.evaluated_depsgraph_get()
        self.surfaces=[]
        for ob in bpy.context.scene.objects:
            if not ob.name.startswith(('田埂','桃源 • 平旷','晒场','阡陌 • 主径','田间小道','石径','武陵 • 溪滩')):
                continue
            lo,hi=ob.bound_box[0],ob.bound_box[6]
            self.surfaces.append((*lo[:2], *hi[:2],BVHTree.FromObject(ob,deps)))
    def ground(self,x,y):
        h=-99.
        for left,front,right,back,tree in self.surfaces:
            if left<=x<=right and front<=y<=back:
                p,*_=tree.ray_cast((x,y,10),(0,0,-1),20.)
                if p is not None: h=max(h,p.z)
        if h< -2.:raise ValueError(('actor outside the walking surfaces',x,y))
        return h
    def soles(self,x,y,yaw,r=.112):
        z=[self.ground(x+d*cos(yaw)+.061*sin(yaw),y+d*sin(yaw)-.061*cos(yaw)) for d in [-r,r]]
        return min(z)-.004
    def person(self,k,x,y,yaw,pose):
        return cast.person(k,(x,y,self.soles(x,y,yaw)),yaw,pose)
    def walk(self,kind,start,end,x,y,yaw,scale=1.,lane=False):
        import story
        f0=story.frame(start); f1=story.frame(end)
        ob=cast.person(kind,(x,y,0.),yaw,'walk',scale)
        speed=ob['walk_stride']/ob['walk_period']
        # Keep feet on a curved path, advancing by measured stride length.
        sgn=1 if cos(yaw)<0. else -1
        shift=x-basin.lane(y)
        for f in range(f0,f1):
            if lane:
                derivative=(basin.lane(y+.03)-basin.lane(y-.03))/.06
                yaw=atan2(sgn*derivative,-sgn)
                if sgn==1 and yaw<0:yaw+=tau
                x=basin.lane(y)+shift
            z=self.ground(x,y)-.004
            ob.location=(x,y,z)
            ob.rotation_euler.z=yaw
            ob.keyframe_insert('location',frame=f)
            ob.keyframe_insert('rotation_euler',frame=f)
            x+=speed*sin(yaw)
            y-=speed*cos(yaw)
        for f in [1,f0-1,f1,5952]:
            ob.location=(x,y,-700.)
            ob.keyframe_insert('location',frame=f)
        story.linear(ob)
        return ob

def stack():
    """Three river stones stacked above the waterline serve as route marks."""
    import story
    rng=Random(622)
    rock=terrain.soil('lichen_rock',1.2,(.91,.968,.88),.56)
    stone=terrain.soil('mossy_rock',.78,(1.45,1.34,1.16),.28)
    quartz=terrain.soil('lichen_rock',.54,(2.1,1.74,1.53),.36)
    shale=terrain.soil('mossy_rock',1.93,(.82,.87,.91),.24)
    for j,(x,y) in enumerate([(8.52,24.2),(-2.64,12.3),(7.05,30.85)]):
        root=terrain.place('处处志之 • 叠石',None,(x,y,0))
        level=.46
        for i,(rx,ry,rz) in enumerate([(.79,.58,.59),(.238,.184,.077),(.166,.118,.072),(.041,.04,.038)]):
            phase=rng.random()*tau
            def pebble(u,v):
                a=u*tau
                h=(v-.5)*pi
                dx=cos(a)*cos(h)
                dy=sin(a)*cos(h)
                noise=terrain.fb(dx*1.4,dy*1.4,phase+.88*sin(h))
                w=1.+.165*noise+.098*sin(a*3+phase)*cos(h)
                if i==3:
                    # A rounded 8 cm stone. Leave the thumb and forefinger in
                    # contact without fitting the stone to a single camera.
                    k=1.+.039*noise+.021*sin(a*3+phase)*cos(h)
                    return rx*dx*k,ry*dy*k,rz*max(-.873,sin(h))*k
                return (rx*dx*w,ry*dy*w,
                        min(.946,max(-.935,sin(h)*1.23))*(1.+.115*noise+.051*dx)*rz)
            o=terrain.grid('水石' if i==0 else '溪石 • 路标',42,24,pebble,[rock,stone,quartz,shale][i])
            o.parent=root
            o.location=([.0,-.01,.027,.037][i]+rng.uniform(-.011,.011),[.0,-.014,.026,.004][i]+rng.uniform(-.011,.011),level-.54 if i==0 else level+.868*rz)
            o.rotation_euler.z=phase
            if i>0:
                level+=1.785*rz
                if i==3 and j==0:
                    place_marker(root,o)
                else:
                    story.hide_between(o,203.67,212.01)

def place_marker(base,stone):
    """An insert from the same shoreline, with physical contact at frame 4940."""
    import story
    release=4940
    wrist=cast.stone_hand(parent=base,release=release)
    contact=stone.location.copy()
    contact.z+=.002
    # Seize the stone along its shorter axis. Palm and stone descend together.
    # First let the thumb open, only then allow the arm to lift away.
    def move(obj,f,pos,angles):
        obj.location=pos
        obj.rotation_euler=angles
        obj.keyframe_insert('location',frame=f)
        obj.keyframe_insert('rotation_euler',frame=f)
    def ease(t):
        v=min(1.,max(.0,t))
        return v*v*(3.-2.*v)
    spin=stone.rotation_euler.z
    hidden=Vector((0.,0.,-90.))
    for o in (wrist,stone):
        move(o,1,hidden,(0.,0.,0.))
        move(o,4923,hidden,(0.,0.,0.))
    for f in range(4924,4973):
        t=ease((release-f)/19)
        arm=ease((f-release-6)/19)
        # Take the fingers over the small crest, then exit the frame uphill.
        draw=ease((f-release-10)/15)
        spot=contact+Vector((-.05*t,-.136*t,.189*t))
        spot.z+=.003*t*sin(7.*t)
        turn=.087*t
        move(stone,f,spot,(0.,.058*t,spin+turn))
        pos=spot+Vector((-.13*arm,-.45*draw,.376*arm-.059*draw))
        rot=(-.055-.099*t-.3*arm,.058*t-.17*arm,-.093+turn-.32*draw)
        move(wrist,f,pos,rot)
    for o in (wrist,stone):
        move(o,4973,hidden,(0.,0.,0.))
        move(o,5952,hidden,(0.,0.,0.))
        story.linear(o)

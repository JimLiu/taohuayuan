"""Peach petals carried out over the creek by successive gusts.

The suspended background petals use orchard.fall's field. These foreground
ones leave actual points on the animated bank canopies. Their paths are baked
as ordinary Blender channels, so a petal can be followed from another lens.
"""
from math import sin,cos,tau,pi,exp,sqrt
from random import Random
from mathutils import Vector,Matrix
import bpy
import numpy as np
import orchard


def template(i):
    m=orchard._ColorMesh()
    orchard._petal(m,0,1,.089+.044*i,1,1.44*i+.6,True)
    # The centre of pressure is near the broad end, away from the claw.
    for p in m.v:
        p.x-=.56
        p.z-=.109+.028*i
    tint=[(1.,.48,.67),(.98,.73,.88),(1.,.95,.99),(.98,.35,.53),
          (1.,.66,.81),(.98,.88,1.)][i]
    m.rgb=[tuple(a*b for a,b in zip(c,tint)) for c in m.rgb]
    obj=orchard._ColorMesh()
    obj.add(m,Vector(),Vector((0,0,1)),1,0,(1.,1.,1.))
    proto=obj.build('春雪 · 旋瓣 '+str(i+1),bpy.context.scene.collection)
    data=proto.data
    bpy.data.objects.remove(proto,do_unlink=True)
    return data


def release_candidates():
    # Fix a reproducible selection on the bloom mesh. Pure white belongs to
    # the bark's unused colour channel. Pink vertices are on the corollas.
    scene=bpy.context.scene
    scene.frame_set(1)
    rng=Random(1889)
    pool=[]
    for ob in scene.objects:
        if not ob.name.startswith('春风枝组'):continue
        if ob.matrix_world.translation.x>1.4:continue
        mesh=ob.data
        colors=mesh.color_attributes['春色'].data
        for _ in range(59):
            i=rng.randrange(len(colors))
            r,g,b,_=colors[i].color
            if r<.5 or r<g*1.16 or b<.131:continue
            pt=mesh.vertices[i].co
            pos=ob.matrix_world@pt
            if 1.89<pos.z<6.2 and pos.x<1.:
                pool.append((ob,pt.copy(),pos))
    return pool


def at(ob,pt,f):
    # Evaluate just the parent and twig axes at the instant of detachment.
    # This avoids advancing the other 15,000 objects for every single petal.
    while ob.parent:
        ad=ob.animation_data
        curve=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves[0]
        pt=Matrix.Rotation(curve.evaluate(f),3,Vector(ob.rotation_axis_angle[1:]))@pt+ob.location
        ob=ob.parent
    return ob.matrix_world@pt


def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)


def publish(obj,keys):
    # Authoring directly into a channel bag keeps hundreds of independently
    # editable fluttering petals cheap to build and scrub.
    action=bpy.data.actions.new('离枝 · 回旋 · 逐流')
    slot=action.slots.new('OBJECT',obj.name)
    strip=action.layers.new('花信风').strips.new(type='KEYFRAME')
    bag=strip.channelbag(slot,ensure=True)
    ad=obj.animation_data_create()
    ad.action,ad.action_slot=action,slot
    a=np.asarray(keys,dtype='f')
    for prop,start in [('location',1),('rotation_euler',4),('scale',7)]:
        for j in range(3):
            series=a[:,start+j] if prop!='scale' else a[:,7]
            d=np.abs(np.diff(series))>1e-10
            keep=np.r_[True,d]|np.r_[d,True]
            data=np.column_stack((a[keep,0],series[keep])).ravel()
            curve=bag.fcurves.new(prop,index=j)
            pts=curve.keyframe_points
            pts.add(len(data)//2)
            pts.foreach_set('co',data)
            pts.foreach_set('interpolation',np.full(len(pts),1,dtype='i'))
            curve.update()


def build():
    pool=release_candidates()
    if not pool:return
    shapes=[template(i) for i in range(6)]
    rng=Random(4813)
    rnd=rng.uniform
    # Centres of air currents, not image coordinates. The broad gust reaches
    # the water just as the reading says 落英, then a tail follows the boat.
    volumes=[
        (20.68,-3.97,-16.9,1.97,3.9,2.9,100),
        (22.51,-2.38,-10.18,2.43,3.9,3.4,106),
        (27.97,-1.89,-7.22,1.48,3.7,2.3,94),
        (29.32,-2.05,-7.34,.86,2.85,2.57,211),
        (30.26,-2.11,-5.41,.94,3.1,2.52,146),
        (33.84,-.57,-3.71,1.97,3.1,3.11,53),
        (36.61,1.16,2.73,1.55,4.28,4.08,143),
        (38.21,2.98,7.37,2.,4.2,4.6,73)]
    items=[]
    used=set()
    for peak,x,y,z,dx,dy,count in volumes:
        subset=[row for row in pool if y-6<row[2].y<y+3.6 and x-11<row[2].x<x-.9]
        if not subset:continue
        for _ in range(count):
            moment=rng.gauss(peak,.89)
            target_x=rng.gauss(x,dx*.43)
            target_y=rng.gauss(y,dy*.58)
            target_z=max(.051,rng.gauss(z,.63))
            for attempt in range(38):
                ob,pt,q=rng.choice(subset)
                # Accept gusts that travel downstream of a branch at plausible
                # speeds. Spread the travel time and terminal velocity by size.
                dt=(q.z-target_z)/rnd(.57,.91)+.17
                if dt<1.52 or dt>7.63:continue
                vx=(target_x-q.x)/dt
                vy=(target_y-q.y)/dt
                if not .64<vx<2.33 or not -.46<vy<.88:continue
                key=(ob.name,tuple(pt))
                if key in used:continue
                used.add(key)
                break
            else:continue
            f0=round(24*(moment-dt))
            origin=at(ob,pt,f0)
            speed=(origin.z-target_z)/(dt-.17)
            if speed<.45:continue
            x0,y0,z0=origin
            radius=rnd(.018,.035)*(1.08 if peak>27. and peak<32. else 1.)
            drift=.77+.044*x0
            omega=rnd(2.51,6.27)*rng.choice([-1,1])
            omega2=rnd(-3.0,3.)
            phase=rnd(0,tau)
            spin0=rnd(-pi,pi)
            phase2=f0/24*1.72-.76*x0-.64*y0
            def pos(t):
                tilt=phase+t*omega
                g=1-exp(-4.6*t)
                gust=phase2+1.72*t
                wave=.37*sin(gust)+.109*sin(tilt)
                u=x0+vx*(t-.119*g)+g*wave
                v=y0+vy*t+g*(.26*cos(gust)+.143*cos(tilt*.78))
                h=z0-speed*(t-.17*(1-exp(-5.88*t)))+(.121*sin(gust)+.047*cos(tilt))*g
                return u,v,h
            flight=0
            while pos(flight)[2]>.01:
                flight+=1/24
            lx,ly,h=pos(flight)
            first=round(24*flight)
            frames=sorted(set(list(range(0,first,3))+[first-1,first,first+1,first+5]+
                              list(range(first+9,first+103,6))+[first+107]))
            vx2=rnd(.018,.109)
            vy2=rnd(.126,.313)
            keys=[]
            for i in frames:
                t=i/24
                afloat=max(0,t-flight)
                tilt=phase+min(t,flight)*omega
                sweep=spin0+omega2*min(t,flight)+.38*sin(tilt*.65)
                u,v,h=pos(min(t,flight))
                if i>=first:
                    u=lx+vx2*afloat+.023*sin(3*afloat)
                    v=ly-vy2*afloat
                    h=.009+.0015*sin(3.2*afloat+phase)
                    sweep+=afloat*.15
                roll=.91*cos(tilt*.91)
                flap=1.64*sin(tilt)
                # Impact: settle on the upper surface, then drift with the creek.
                rest=smooth((i-first+3)/4)
                roll=(1-rest)*roll+.051*rest*sin(5.2*t+phase)
                flap=(1-rest)*flap+.047*rest*cos(4.2*t+phase)
                scale=radius*max(.0004,smooth(i/3.)*smooth((first+107-i)/32.))
                keys.append((f0+i,u,v,h,roll,flap,sweep,scale))
            obj=bpy.data.objects.new('落英 · '+ob.name,rng.choice(shapes))
            bpy.context.scene.collection.objects.link(obj)
            obj['start']=f0
            obj['touch_water']=first+f0
            obj['branch']=ob.name
            publish(obj,keys)
            items.append(obj)
    print('Timed gusts',len(items),'from',len(pool),'points on the actual trees',flush=True)

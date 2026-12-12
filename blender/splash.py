"""Local spray and expanding wave packets from measured waterline crossings.

The same five contact markers are the source for the Cycles bump field, the
editable droplet trajectories, and the analytic Metal surface perturbations.
"""
from math import sin,cos,tau,pi,exp
from random import Random
from mathutils import Vector
import bpy
from livestock import _Model
import terrain, story, fish, marsh

def contacts():
    events=[]
    for j,(peak,position,(vx,vy),size,_) in enumerate(fish.BREACHES):
        label='武陵溪' if j==0 else '美池'
        for side in (-1,1):
            x,y,z=position
            at=(x+side*.25*vx,y+side*.25*vy,z)
            events.append((label+(' · 出水' if side<0 else ' · 归水'),
                          peak+6*side,at,(.79 if side<0 else 1.14)*size/.49))
    events.append(('美池 · 泽蛙',2240,(*marsh.C.xy,marsh.POOL),.43))
    return events


def spray(label,location,first,amount,prototype,rng):
    root=terrain.place(label,None,location)
    root.empty_display_size=.038*amount
    root['water_contact_frame']=first
    root['water_contact_strength']=amount
    rand=rng.uniform
    n=int(amount*71)
    for j in range(n):
        angle=rand(0,tau)
        # The broken rim is a fraction of the width of the entering body.
        dense=j<int(n*.36)
        r=rand(.008,.036)*amount
        length=rand(.0067,.018)*amount if dense else rand(.0013,.0054)*amount
        if label.endswith('泽蛙'):length*=.88
        speed=rand(.19,.98)*amount**.56
        vz=rand(.37,1.16) if dense else rand(.45,1.94)
        vz*=amount**.6
        shift=rand(-.65,1.34)
        az=Vector((cos(angle),sin(angle),0))
        drift=Vector((.154,0,0)) if '溪' in label else Vector((.07,.036,0))
        v=az*speed+drift
        base=az*r
        if dense:
            v*=.84
            length*=.611
        bead=terrain.place('飞沫 · '+label,prototype,(0,0,-.5))
        bead.parent=root
        bead.rotation_mode='QUATERNION'
        end=2*vz/9.81
        for i in range(-2,int(end*24)+6):
            age=(i-shift)/24.
            a=max(.00041,min(1.,1.5+age*76,(end-age)*95+.9))
            pos=base+v*age
            pos.z=age*(vz-4.905*age)-.0034*amount
            bead.location=pos
            speed=v+Vector((0,0,vz-9.81*age))
            bead.rotation_quaternion=Vector((0,0,1)).rotation_difference(speed.normalized())
            elongation=1.+(1.32 if dense else .31)*speed.length
            scale=length*a
            bead.scale=(scale,scale*.93,scale*elongation)
            for prop in ('location','rotation_quaternion','scale'):
                bead.keyframe_insert(prop,frame=i+first)
        story.linear(bead)
    return root


def nodes(mat,markers):
    """Shader wave height for native Cycles renders. Time starts at impact."""
    n=mat.node_tree.nodes
    link=mat.node_tree.links.new
    def op(name,x,y,*values):
        node=terrain.node(mat,'Math',x,y)
        node.operation=name
        for i,v in enumerate(values):
            if isinstance(v,(int,float)):node.inputs[i].default_value=v
            else:link(v,node.inputs[i])
        return node.outputs[0]
    bs=n['Principled BSDF']
    combined=0.
    for i,ob in enumerate(markers):
        x,y=-3470,-2810-766*i
        co=terrain.node(mat,'TexCoord',x,y)
        co.object=ob
        r=terrain.node(mat,'VectorMath',x+200,y)
        r.operation='LENGTH'
        link(co.outputs['Object'],r.inputs[0])
        age=terrain.node(mat,'Value',x,y-370)
        age.label=ob.name
        age.outputs[0].driver_add('default_value').driver.expression=(
            '(frame-'+str(ob['water_contact_frame'])+')/24')
        t=age.outputs[0]
        wet=op('GREATER_THAN',x+290,y-290,t,0.)
        wave=op('MULTIPLY_ADD',x+500,y,t,-.63,r.outputs['Value'])
        w=op('MULTIPLY_ADD',x+720,y-170,t,.079,.057)
        d=op('DIVIDE',x+880,y-10,wave,op('MAXIMUM',x+721,y-340,.019,w))
        d2=op('MULTIPLY',x+1100,y,d,d)
        packet=op('EXPONENT',x+1420,y,op('MULTIPLY',x+1250,y,d2,-1.))
        oscillate=op('COSINE',x+1420,y-288,op('MULTIPLY',x+1100,y-288,wave,61.))
        fade=op('MULTIPLY_ADD',x+860,y-431,t,-.658,1.)
        fade.node.use_clamp=True
        env=op('MULTIPLY',x+1100,y-518,wet,fade)
        amp=op('MULTIPLY',x+1360,y-511,ob['water_contact_strength'],env)
        both=op('MULTIPLY',x+1730,y-109,packet,oscillate)
        combined=op('MULTIPLY_ADD',x+2000,y-210,amp,both,combined)
    bump=terrain.node(mat,'Bump',-641,-2238,Strength=.79,Distance=.0058)
    link(combined,bump.inputs['Height'])
    if bs.inputs['Normal'].is_linked:
        link(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    link(bump.outputs[0],bs.inputs['Normal'])


def build():
    m=_Model()
    m.oval((0,0,0),(1.,1.,1.),(.84,.93,.96),sides=10)
    mesh=m.build('飞沫 · 凝珠')
    water=terrain.material('溪池 · 水珠',(.86,.94,1.),.062)
    bs=water.node_tree.nodes['Principled BSDF']
    bs.inputs['Transmission Weight'].default_value=.88
    bs.inputs['IOR'].default_value=1.333
    mesh.materials[0]=water
    rng=Random(7118)
    events=[spray(name,p,f,v,mesh,rng) for name,f,p,v in contacts()]
    for name,marks in [('一溪春水',events[:2]),('美池',events[2:])]:
        nodes(bpy.data.objects[name].data.materials[0],marks)

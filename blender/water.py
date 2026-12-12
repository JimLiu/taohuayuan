"""Prepare the creek shader and the actual contact of the ferrule with water.

Input geometry is in metres. Each contact is reconstructed from the centres
of the first two rings of the bamboo cylinder in the deforming actor mesh.
"""
from pathlib import Path
from math import floor,pi
import struct
import bpy
from mathutils import Vector, Matrix, Euler
import terrain as t

def pole_samples(boat):
    root=next(o for o in boat.children if 'punt' in o.name)
    arm=next(o for o in root.children if o.type=='MESH' and '衣袖' in o.name)
    keys=arm.data.shape_keys
    # Read both fan caps of the shaft. Hands stay attached to this same axis.
    n=len(arm.data.polygons[0].vertices)
    assert n==4 and '竹篙' in arm.data.materials[0].name
    assert len(arm.data.polygons[14].vertices)==14
    def center(block,off):
        return sum((block.data[i].co for i in range(off,off+14)),Vector())/14.
    pts=[(center(k,0),center(k,14)) for k in keys.key_blocks]
    count=len(pts)-1
    parent=root.matrix_basis@arm.matrix_basis
    for a,b in pts:
        assert 3.55 < (a-b).length < 3.57
    action=keys.animation_data
    tracks=action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves
    period=next(f for f in tracks if f.data_path=='eval_time').keyframe_points[-1].co.x - 1
    def sample(frame,pos,rot):
        m=Matrix.LocRotScale(Vector(pos),Euler(rot),Vector((1,1,1)))@parent
        t=((frame-1)%period)/period*count
        i=floor(t)
        a,b=(m@pts[i][j].lerp(pts[i+1][j],t-i) for j in range(2))
        hit=a.lerp(b, -a.z/(b.z-a.z))
        return (hit.x,hit.y,a.z) if pos[2]>-10. else (pos[0],pos[1],100.)
    return sample

def attach(boat,path):
    sample=pole_samples(boat)
    marker=t.place('篙尖 • 水线',None,(0,0,0))
    marker.empty_display_type='SPHERE'
    marker.empty_display_size=.024
    marker['说明']='XY 为篙轴与水线交点，Z 为篙尖标高。负值表示浸入水中。'
    for f in range(1,bpy.context.scene.frame_end+1):
        marker.location=sample(f,*path((f-1)/24))
        marker.keyframe_insert('location',frame=f)
    import story
    story.linear(marker)
    interface=bpy.data.objects['一溪春水'].data.materials[0]
    install(interface,boat,marker)
    return marker

def positions(folder,s):
    anchor=s.objects.get('篙尖 • 水线')
    if anchor is None:raise ValueError("Missing punt contact track")
    data=anchor.animation_data
    curves=data.action.layers[0].strips[0].channelbag(data.action_slot).fcurves
    coords=sorted((f for f in curves if f.data_path=='location'),key=lambda f:f.array_index)
    assert len(coords)==3
    with (Path(folder)/'pole.bin').open('wb') as fp:
        for f in range(1,s.frame_end+1):
            fp.write(struct.pack('<3f',*(c.evaluate(f) for c in coords)))

def install(mat,boat,pole):
    """Make a boat-relative wake and local disturbance around the pole in Cycles."""
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    bs=nodes['Principled BSDF']
    def operand(socket,a):
        if isinstance(a,(int,float)):socket.default_value=a
        else:links.new(a,socket)
    def op(what,x,y,*args):
        o=t.node(mat,'Math',x,y)
        o.operation=what
        for p,a in zip(o.inputs,args):operand(p,a)
        return o.outputs[0]
    def local(ob,z):
        a=t.node(mat,'TexCoord',-2470,z)
        a.object=ob
        return t.link(mat,a,t.node(mat,'SeparateXYZ',-2250,z),'Object').outputs
    # Crests either side of the stern attenuate outside the Kelvin wedge.
    x,y,h=local(boat,-1340)
    across=op('ABSOLUTE',-2050,-1310,x)
    along=op('MULTIPLY_ADD',-2050,-1490,y,.32,-.83)
    wedge=op('ADD',-1850,-1340,across,along)
    phase=op('MULTIPLY',-1650,-1340,wedge,23.)
    wave=op('SINE',-1450,-1340,phase)
    envelope=op('MULTIPLY_ADD',-1410,-1540,op('ABSOLUTE',-1650,-1540,wedge),-1.43,1)
    decay=op('MAXIMUM',-1190,-1530,0.,envelope)
    trail=op('MULTIPLY',-981,-1410,decay,wave)
    gg=op('MULTIPLY_ADD',-2010,-1760,y,.07,.88)
    gg.node.use_clamp=True
    fade=op('MULTIPLY_ADD',-1800,-1770,y,-.81,1.48)
    fade.node.use_clamp=True
    visible=op('LESS_THAN',-1660,-1960,op('ABSOLUTE',-1960,-1970,h),1.)
    weight=op('MULTIPLY',-1300,-1820,op('MULTIPLY',-1520,-1780,gg,fade),visible)
    trail=op('MULTIPLY',-750,-1500,trail,weight)
    # A small travelling packet of waves when the pole enters the water.
    x,y,z=local(pole,-690)
    radius=op('SQRT',-1660,-690,op('ADD',-1850,-690,
        op('MULTIPLY',-2060,-540,x,x),op('MULTIPLY',-2060,-770,y,y)))
    phase=op('MULTIPLY_ADD',-1420,-690,radius,58.,0.)
    phase.node.inputs[2].driver_add('default_value').driver.expression='-frame * 0.98'
    strength=op('MULTIPLY_ADD',-1470,-913,radius,-2.6,1.)
    strength.node.use_clamp=True
    underwater=op('GREATER_THAN',-1750,-1055,z,0.)
    ripple=op('MULTIPLY',-1010,-745,
        op('MULTIPLY',-1210,-770,op('SINE',-1260,-599,phase),strength),underwater)
    joined=op('MULTIPLY_ADD',-539,-836,ripple,.71,trail)
    bump=t.node(mat,'Bump',-213,-635,Strength=.79,Distance=.007)
    operand(bump.inputs['Height'],joined)
    links.new(bs.inputs['Normal'].links[0].from_socket,bump.inputs['Normal'])
    links.new(bump.outputs['Normal'],bs.inputs['Normal'])

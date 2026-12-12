"""桃枝迎风。Local fork pivots for the high-detail peach trees.

A tree shares all its geometry with its siblings. Branches, the shoots they
carry, their blossoms and their leaves form a single rigid mesh per joint.
Only the joint angle changes, so the fork never separates and no whole-canopy
shape-key movie is needed. Coordinates are metres, time in frames at 24 fps.
"""
from math import sin, cos, pi
import bpy
import numpy as np
from mathutils import Vector, Matrix


def group(col, wood, crown, scaffold, rank, pivot, bark, silk):
    """Pack a fork with both material domains, keeping the original UVs and colours."""
    points=[np.asarray(wood.v,dtype='f')]
    n=len(wood.v)
    colours=[np.ones((n,3),dtype='f')]
    indices=[np.asarray(wood.f,dtype='i').ravel()]
    for proto,items in crown.groups.items():
        pose=np.asarray(items,dtype='f')
        verts=np.asarray(proto.v,dtype='f')
        points.append((verts @ pose[:,1:4]+pose[:,:1]).reshape(-1,3))
        tint=np.asarray(proto.rgb,dtype='f')
        colours.append((tint*pose[:,4:]).reshape(-1,3))
        ids=np.arange(len(items),dtype='i')*len(verts)+n
        indices.append((ids[:,None,None]+np.asarray(proto.f,dtype='i')).ravel())
        n+=len(items)*len(verts)
    local=np.concatenate(points)-np.asarray(pivot,dtype='f')
    corners=np.concatenate(indices)
    quads=len(wood.f)
    triangles=(len(corners)-4*quads)//3
    starts=np.concatenate((np.arange(quads,dtype='i')*4,
                           4*quads+np.arange(triangles,dtype='i')*3))
    uv=np.zeros(len(corners)*2,dtype='f')
    uv[:len(wood.uv)]=wood.uv
    rgba=np.ones((len(local),4),dtype='f')
    rgba[:,:3]=np.concatenate(colours)
    mesh=bpy.data.meshes.new(f'春风枝组 · {scaffold+1} · {rank+1}')
    mesh.materials.append(bark)
    mesh.materials.append(silk)
    mesh.vertices.add(len(local))
    mesh.vertices.foreach_set('co',local.ravel())
    mesh.loops.add(len(corners))
    mesh.loops.foreach_set('vertex_index',corners)
    mesh.polygons.add(len(starts))
    mesh.polygons.foreach_set('loop_start',starts)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(starts),dtype=bool))
    mesh.polygons.foreach_set('material_index',(starts>=4*quads).astype('i'))
    mesh.update()
    mesh.uv_layers.new(name='年轮').uv.foreach_set('vector',uv)
    attr=mesh.color_attributes.new('春色','BYTE_COLOR','POINT')
    attr.data.foreach_set('color',rgba.ravel())
    ob=bpy.data.objects.new(mesh.name,mesh)
    ob.location=pivot
    # Store geometry-relative metadata on the template, not on the shot objects.
    ob['scaffold']=scaffold
    ob['rank']=rank
    ob['lever']=local[len(wood.v):].mean(axis=0).tolist()
    col.objects.link(ob)


def _motion(obj,p,q,flutter,tip,scale):
    """One scalar animation serves many boughs with different local axes."""
    obj.keyframe_insert('rotation_axis_angle',index=0,frame=1)
    ad=obj.animation_data
    ad.action.name='桃梢 · 余颤' if tip else '桃枝 · 风过'
    curve=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves[0]
    strength=(.069 if tip else .059)/max(.88,scale**.65)
    delay=.127 if tip else 0.
    for gain,speed,phase in [(.68,1.72,p),(.32,3.22,q+pi*.5),
                             (.19,5.,.8*p),(.196 if tip else .063,7.27,flutter)]:
        wave=curve.modifiers.new('FNGENERATOR')
        wave.function_type='SIN'
        wave.use_additive=True
        wave.amplitude=gain*strength
        wave.phase_multiplier=speed/24
        wave.phase_offset=phase-speed*delay
    return ad.action,ad.action_slot


def plant(name,col,loc,yaw,scale):
    """Use real scene objects so each side of the stream sees a different gust."""
    scene=bpy.context.scene.collection
    root=bpy.data.objects.new('春风母树 · '+name,None)
    scene.objects.link(root)
    root.location=loc
    root.rotation_euler.z=yaw
    root.scale=(scale,)*3
    root.empty_display_size=.141
    orientation=Matrix.Rotation(yaw,3,'Z')
    actions={}
    anchored={}
    templates=sorted(col.objects,key=lambda ob:(ob.get('scaffold',-1),ob.get('rank',0)))
    for src in templates:
        ob=bpy.data.objects.new(src.data.name,src.data)
        scene.objects.link(ob)
        ob.parent=root
        if 'rank' not in src:
            continue
        i,j=src['scaffold'],src['rank']
        tip=j==7
        if tip:
            # The twig's hinge rides the parent branch, not a fixed point in space.
            ob.parent,anchor=anchored[i]
            ob.location=src.location-anchor
        else:
            ob.location=src.location
            if j==6:
                anchored[i]=(ob,src.location.copy())
        lever=Vector(src['lever'])
        centre=orientation @ ((src.location+.5*lever)*scale) + Vector(loc)
        # Split the gust across the canopy. End and inner boughs on one
        # scaffold share timing while their hinge axes follow the actual wood.
        key=(i,j//4,tip)
        x,y=centre.x,centre.y
        p=-.76*x-.64*y
        q=.62*x-.82*y
        skew=1.692*i+2.461*j+y*.631
        force=Vector((1.,.38+.22*cos(skew),.28*sin(skew)))
        axis=lever.cross(orientation.transposed() @ force)
        if axis.length<.007:
            axis=lever.orthogonal()
        axis.normalize()
        ob.rotation_mode='AXIS_ANGLE'
        ob.rotation_axis_angle=(0.,*axis)
        if key not in actions:
            actions[key]=_motion(ob,p,q,skew,tip,scale)
        else:
            ad=ob.animation_data_create()
            ad.action,slot=actions[key]
            ad.action_slot=slot
    return root

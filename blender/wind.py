"""Wind in the editable scene and the portable render cache.

Branches in the near grove have real fork pivots (boughs.py). Trees on the
ridges use a Geometry Nodes rotation field before the instance node. Everything
else is driven by shared F-curves. The wind is in world space, even if the
individual plant has a random orientation.
"""
from math import tau, pi
import bpy

FAR = .0105
GREEN = .012
PEACH = .010
BAMBOO = .033
RICE = .099
REED = .075
GRASS = .056


def kind(obj):
    if obj.instance_type=='COLLECTION' and obj.instance_collection:
        name=obj.instance_collection.name
        if name.startswith(('桃源 · 桃林','桃源 · 近岸桃')):return PEACH
        if name.startswith('桃源 · 春木'):return GREEN
    if obj.type=='MESH':
        name=obj.data.name
        if obj.name.startswith('美池 • 菖蒲'):return REED
        if obj.name.startswith('石隙 • 羽蕨'):return .026
        if obj.name.startswith(('路肩 • 碎草','宅旁草','庭边 • 碎草','芳草.')):return GRASS
        if name.startswith(('禾 • 母株','秧田 • 母株')):return RICE
        if name.startswith('斑竹'):return BAMBOO
        if name.startswith('远林 • 树冠'):return FAR
        if obj.name.startswith(('fern_02','shrub_03')):return .021
    return None


def phases(x,y,strength):
    p,q=-x*.76-y*.64,x*.62-y*.82
    if strength in (BAMBOO,GREEN,PEACH,FAR):return p,q
    # The third harmonic uses .8*p. Its phase also repeats after five cycles.
    return round((p%(5*tau))*9/tau)*tau/9,round((q%tau)*8/tau)*tau/8


def key(obj,strength,p,q):
    for axis,amount in enumerate((-.38*strength,strength)):
        obj.keyframe_insert('delta_rotation_euler',index=axis,frame=1)
        track=obj.animation_data
        action=track.action
        curves=action.layers[0].strips[0].channelbag(track.action_slot).fcurves
        curve=next(c for c in curves if c.array_index==axis)
        waves=[(.68,1.72,p),(.32,3.22,q+pi/2),(.19,5.,.8*p)]
        if axis==0:waves.append((-.49,2.47,.37*q-p))
        for multipl,speed,phase in waves:
            wave=curve.modifiers.new('FNGENERATOR')
            wave.function_type='SIN'
            wave.use_additive=True
            wave.amplitude=multipl*amount
            wave.phase_multiplier=speed/24
            wave.phase_offset=phase
    action.name='春风 • 根部弯曲'
    return action,track.action_slot


def forest(graph):
    """Tilt individual treetops about the placement point, never the mountain."""
    inst=next(n for n in graph.nodes if n.type=='INSTANCE_ON_POINTS')
    rot=inst.inputs['Rotation']
    old=rot.links[0].from_socket
    link=graph.links.new
    def node(ty,x,y):
        n=graph.nodes.new(ty)
        n.location=x,y
        return n
    def op(kind,a,b,x,y):
        n=node('ShaderNodeMath',x,y)
        n.operation=kind
        for i,v in enumerate((a,b)):
            if isinstance(v,bpy.types.NodeSocket):link(v,n.inputs[i])
            elif v is not None:n.inputs[i].default_value=v
        return n.outputs[0]
    point=node('GeometryNodeInputPosition',-2710,-676).outputs[0]
    time=node('GeometryNodeInputSceneTime',-2710,-1050).outputs['Seconds']
    def phase(axis,y):
        n=node('ShaderNodeVectorMath',-2480,y)
        n.operation='DOT_PRODUCT'
        link(point,n.inputs[0])
        n.inputs[1].default_value=(*axis,0)
        return n.outputs['Value']
    p=phase((-.76,-.64),-745)
    q=phase((.62,-.82),-955)
    def harmonic(a,w,phase,y,fn='SINE'):
        advance=op('MULTIPLY',time,w,-2220,y)
        angle=op('ADD',advance,phase,-2020,y)
        wave=op(fn,angle,None,-1820,y)
        return op('MULTIPLY',wave,a,-1620,y)
    wave1=harmonic(.68,1.72,p,-613)
    wave2=harmonic(.32,3.22,q,-819,'COSINE')
    wave3=harmonic(.19,5.,op('MULTIPLY',p,.8,-2430,-1210),-1051)
    wave4=harmonic(.49*.38,2.47,op('SUBTRACT',op('MULTIPLY',q,.37,-2640,-1340),p,-2430,-1430),-1284)
    gust=op('ADD',op('ADD',wave1,wave2,-1420,-681),wave3,-1220,-809)
    side=op('ADD',op('MULTIPLY',gust,-.38,-1040,-1072),wave4,-842,-1187)
    direction=node('ShaderNodeCombineXYZ',-626,-914)
    link(side,direction.inputs[0])
    link(gust,direction.inputs[1])
    value=node('ShaderNodeValue',-617,-1140)
    value.name='岭上风力'
    value.label='岭上风力'
    value.outputs[0].default_value=FAR
    amp=node('ShaderNodeVectorMath',-436,-896)
    amp.operation='SCALE'
    link(value.outputs[0],amp.inputs['Scale'])
    link(direction.outputs[0],amp.inputs[0])
    euler=node('FunctionNodeEulerToRotation',-225,-826)
    link(amp.outputs[0],euler.inputs[0])
    n=node('FunctionNodeRotateRotation',-15,-519)
    n.rotation_space='GLOBAL'
    n.label='树根不动 · 顺风摆动'
    link(old,n.inputs['Rotation'])
    link(euler.outputs[0],n.inputs['Rotate By'])
    link(n.outputs[0],rot)
    inst.location.x=234
    next(x for x in graph.nodes if x.type=='GROUP_OUTPUT').location.x=524


def install(scene):
    acts={}
    count=0
    behind=0
    for obj in scene.objects:
        if obj.name.startswith('山林 • 远林') and obj.modifiers.get('林地'):
            forest(obj.modifiers['林地'].node_group)
            obj['forest_wind']=len(obj.data.vertices)
            behind+=len(obj.data.vertices)
            continue
        n=kind(obj)
        if not n or obj.animation_data:continue
        p,q=phases(*obj.location[:2],n)
        tag=n,p,q
        if tag not in acts:
            acts[tag]=key(obj,n,p,q)
        else:
            track=obj.animation_data_create()
            track.action,slot=acts[tag]
            track.action_slot=slot
        obj['wind_rig']=True
        count+=1
    scene.frame_set(1)
    print('Wind on',count,'plants using',len(acts),'shared Blender actions and',
          behind,'individual mountain trees using Geometry Nodes',flush=True)

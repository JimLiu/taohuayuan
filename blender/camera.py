"""Cycles lighting rig and camera controls shared by all shots."""
from math import radians, pi, sin, cos, atan2
from mathutils import Vector
import bpy
from terrain import mesh, place, node, link, ramp

def configure(scene, width, samples):
    scene.render.engine='CYCLES'
    p=bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type='METAL'
        p.refresh_devices()
        if any(d.type=='METAL' for d in p.devices):
            for d in p.devices:
                d.use=d.type=='METAL'
            scene.cycles.device='GPU'
    except TypeError:
        pass
    scene.render.resolution_x=width
    scene.render.resolution_y=round(width*9/16)
    scene.render.resolution_percentage=100
    scene.render.fps=24
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=2
    scene.cycles.transmission_bounces=3
    scene.cycles.glossy_bounces=2
    scene.cycles.volume_bounces=0
    scene.cycles.sample_clamp_indirect=4
    scene.cycles.caustics_reflective=False
    scene.cycles.caustics_refractive=False
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.use_persistent_data=True

def light(name,kind,loc,color,energy,target=None,size=1):
    data=bpy.data.lights.new(name,kind)
    data.energy=energy
    data.color=color
    ob=place(name,data,loc)
    if kind=='SUN':
        data.angle=radians(size)
    elif kind=='AREA':
        data.shape='DISK'
        data.size=size
    else:
        data.shadow_soft_size=size
    if target:
        ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
    return ob

def environment(scene):
    world=scene.world=bpy.data.worlds.new('云天 • 春晓')
    world.use_nodes=True
    tex=node(world,'TexCoord',-1050)
    sep=link(world,tex,node(world,'SeparateXYZ',-815))
    h=node(world,'Math',-610)
    h.operation='MULTIPLY_ADD'
    h.inputs[1].default_value=1.15
    h.inputs[2].default_value=.2
    link(world,sep,h,'Z')
    cols=[(0,(.47,.52,.66)),(.19,(2.15,2.28,2.25)),(.34,(1.21,1.67,2.09)),(.75,(.46,.82,1.17)),(1,(.25,.48,.78))]
    sky=ramp(world,h,cols,-405)
    bg=world.node_tree.nodes.get('Background')
    bg.inputs['Strength'].default_value=.61
    link(world,sky,bg)
    sun=light('斜阳','SUN',(-26,28,40),(1,.757,.50),7.3,(0,0,0),3.8)
    m=bpy.data.materials.new('薄霭 • 溪气')
    m.use_nodes=True
    m.node_tree.nodes.remove(m.node_tree.nodes.get('Principled BSDF'))
    mist=node(m,'VolumeScatter',-228,Color=(.76,.86,1,1),Density=.006,Anisotropy=.48)
    link(m,mist,m.node_tree.nodes.get('Material Output'),0,'Volume')
    mesh('山岚',[(x,y,z) for z in [-12,43] for y in [-170,300] for x in [-207,207]],
          [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(1,3,7,5),(0,4,6,2)],m,False).display_type='WIRE'
    light('仿佛若有光','AREA',(-.17,49.76,2.67),(1,.77,.45),26,(0,43,1.2),1.18)
    light('洞壁返照','AREA',(.08,61.7,5.62),(.57,.79,1),13,(-.23,51,3),.84)
    return sun, bg.inputs['Strength'], mist.inputs['Density']

def eye(name,loc,target,lens=40,aperture=6,focus=None):
    data=bpy.data.cameras.new(name)
    data.lens=lens
    data.clip_start=.035
    data.clip_end=1500
    data.dof.use_dof=True
    data.dof.focus_distance=focus or (Vector(loc)-Vector(target)).length
    data.dof.aperture_fstop=aperture
    data.dof.aperture_blades=9
    cam=place(name,data,loc)
    cam.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return cam

def cooking():
    """Volume envelopes for curling smoke above the outdoor stoves."""
    import math
    stoves=[(-10.75,122.22,.95),(-21.37,119.49,.95),(3.46,133.22,.95)]
    for i,(x,y,z) in enumerate(stoves):
        m=bpy.data.materials.new('柴烟')
        m.use_nodes=True
        m.node_tree.nodes.remove(m.node_tree.nodes.get('Principled BSDF'))
        p=node(m,'TexCoord',-1050)
        n=link(m,p,node(m,'TexNoise',-825,Scale=6,Detail=4),'Generated')
        n.noise_dimensions='4D'
        n.inputs['W'].driver_add('default_value').driver.expression='frame * .009'
        rho=ramp(m,n,[(.26,(0,0,0)),(.46,(.011,)*3),(.67,(.17,)*3)],-550)
        scatter=node(m,'VolumeScatter',-224,Color=(.84,.86,.94,1),Anisotropy=.24)
        link(m,rho,scatter,0,'Density')
        link(m,scatter,m.node_tree.nodes.get('Material Output'),0,'Volume')
        vs=[];faces=[]
        for j in range(24):
            t=j/23
            cx=2.28*t*t+.26*t*sin(t*16+i)
            cy=.6*t+.33*t*cos(t*12+i)
            r=.081+.71*t+.19*t*sin(t*19+i)
            for k in range(14):
                a=k*math.tau/14
                vs.append((cx+r*cos(a),cy+r*sin(a),t*6.45))
                if j:
                    b=j*14+k
                    c=j*14+(k+1)%14
                    faces.append((b-14,c-14,c,b))
        faces.extend([tuple(reversed(range(14))),tuple(range(322,336))])
        o=mesh('炊烟',vs,faces,m)
        o.location=(x,y,z)
        o.display_type='WIRE'
    light('席前 • 返照','AREA',(-7.74,120.19,1.99),(1,.8,.63),18.,(-7.57,121.7,.94),2.4)

"""Bake evaluated scene instances. Vertex streams stay in Blender coordinates."""
import bpy, numpy as np
from mathutils import Vector, Euler
from pathlib import Path
import struct, os, sys, time
sys.path.insert(0,str(Path(__file__).parent))
from export_mesh import Export

def bake(folder, s, quick=False, review=None):
    from morphs import Morphs
    folder.mkdir(exist_ok=True, parents=True)
    s.frame_set(1)
    dg=bpy.context.evaluated_depsgraph_get()
    import water, wind as air
    year=bool(s.get('season_year'))
    if year:
        # An empty wake channel for the free camera at the landing.
        (folder/'pole.bin').write_bytes(struct.pack('<3f',0,0,4.)*s.frame_end)
    else:
        water.positions(folder,s)
        if 'pasture_footfalls' in s:
            (folder/'pasture.txt').write_text(' '.join(map(str,s['pasture_footfalls']))+'\n')
    with (folder/'impacts.bin').open('wb') as out:
        for o in s.objects:
            if 'water_contact_frame' in o:
                out.write(struct.pack('<4f',*o.matrix_world.translation[:2],
                                      o['water_contact_strength'],o['water_contact_frame']))
    import vertical
    portrait=None if year else vertical.Cache(folder,s)
    ex=Export(folder)
    morph=Morphs(folder)
    (folder/'cuts.txt').write_text('\n'.join(str(k.frame) for k in s.timeline_markers if k.camera))
    dynamic=[]
    breeze=[]
    matrices=[]
    seen=set()
    def add(obj, transform, animated=False, planter=None):
        if obj.type!='MESH' or obj.display_type=='WIRE' or not len(obj.data.polygons):
            return
        mid=ex.add(obj,dg)
        if mid is None or mid<0: return
        if mid not in seen and obj.original and obj.original.data.shape_keys:
            morph.add(obj.original,mid,dg)
        seen.add(mid)
        if animated:dynamic.append((len(matrices),obj.original))
        x,y,z=transform.translation
        amount=air.kind(planter) if planter else None
        if not amount:amount=air.kind(obj)
        if amount and not animated:
            p,q=air.phases(x,y,amount)
            breeze.append(struct.pack('<Ifff',len(matrices),amount,p,q))
        mask=2 if any('清溪' in m.name for m in obj.data.materials if m) else 1
        matrices.append(struct.pack('<12f4I', *np.array(transform,dtype='f')[:3].T.ravel(),1,mask,0,mid))
    for obj in dg.object_instances:
        ob=obj.object
        if ob.type!='MESH' or ob.original.name.startswith('飞花'):continue
        p=ob
        while p and not p.animation_data: p=p.parent
        add(ob,obj.matrix_world,bool(p) and not obj.is_instance,
            obj.parent.original if obj.is_instance and obj.parent else None)
    # Moving particles are instances of the same GN petal. Evaluate their
    # continuous wind field analytically instead of storing 5M depsgraph pairs.
    wind=next((o for o in s.objects if o.name.startswith('飞花')),None)
    if wind:
        for obj in dg.object_instances:
            if obj.is_instance and obj.parent and obj.parent.original==wind:
                ob=obj.object
                if len(ob.data.polygons):
                    count=len(wind.data.vertices)-max(wind.data.polygons[-1].vertices)-1
                    start=len(matrices)
                    add(ob,obj.matrix_world)
                    matrices.extend([matrices[-1]]*(count-1))
                    break
        else: wind=None
    print('Exported',len(matrices),'instances',len(dynamic),'animated',flush=True)
    (folder/'breeze.bin').write_bytes(b''.join(breeze))
    ex.finish()
    morph.finish()
    (folder/'instances.bin').write_bytes(b''.join(matrices))
    if wind:
        m=wind.data
        def a(name):
            data=np.empty(len(m.vertices),dtype='f')
            m.attributes[name].data.foreach_get('value',data)
            return data[-count:]
        seed=np.array([tuple(v.co) for v in m.vertices[-count:]],dtype='f')
        wind_props=np.column_stack((seed[:,:2],a('花期'),a('沉降'),a('初相'),a('旋速'),a('瓣长')))
        with (folder/'petals.bin').open('wb') as f:
            f.write(struct.pack('<II4f',start,count,*wind.location,5.4))
            wind_props.astype('f').tofile(f)
    else:(folder/'petals.bin').write_bytes(bytes(24))
    selection={int(f) for f in Path(review).read_text().split()} if review else None
    total=s.frame_end
    if year:from seasons.weather import weights
    with (folder/'anim.bin').open('wb') as fp,(folder/'cameras.bin').open('wb') as cam:
        fp.write(struct.pack('<I',len(dynamic)))
        for i in range(1,total+1):
            if selection and i not in selection:
                cam.write(bytes(128))
                fp.write(bytes(len(dynamic)*52))
                continue
            if not quick or i==1:s.frame_set(i)
            mat=s.camera.matrix_world.to_3x3()
            d=s.camera.data
            direction=s.objects['斜阳'].matrix_world.to_3x3() @ Vector((0,0,1))
            light=s.objects['斜阳'].data
            payload=weights((i-1)/s.render.fps) if year else (
                *s.objects['武陵 · 渔舟'].location,s.objects['武陵 · 渔舟'].rotation_euler.z)
            packet=struct.pack('<32f',*s.camera.location,d.lens,*(-mat.col[2]),d.dof.focus_distance,
                *mat.col[0],d.dof.aperture_fstop,*mat.col[1],s.view_settings.exposure+d.get('iris_ev',0.),
                *direction,light.energy,*light.color,s.world.node_tree.nodes.get('Background').inputs['Strength'].default_value,
                0,0,0,d.get('shutter_angle',162.),*payload)
            cam.write(packet)
            if portrait:portrait.write(i,packet)
            for idx,o in dynamic:
                fp.write(struct.pack('<I12f',idx,*[v for c in o.matrix_world.col for v in c[:3]]))
            if i%500==0:print('Animation frame',i,flush=True)
    if portrait:portrait.save()
    s.frame_set(1)

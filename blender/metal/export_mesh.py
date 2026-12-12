"""Stream evaluated Blender meshes into the 桃花源 Metal binary layout.

Coordinates stay local. UVs follow Blender's bottom-left convention. In addition
to authored UV maps we support the terrain's BOX image nodes; each triangle
uses its dominant world-space projection (no triplanar blending in this ABI).
"""

from pathlib import Path
import numpy as np
import bpy


_VERTEX = np.dtype([('pos','<f4',3), ('normal','<f4',3), ('uv','<f4',2),
                    ('albedo','<f4',3), ('material','<u4')])
assert _VERTEX.itemsize == 48
_WHITE = np.ones(3,dtype='f')


def _read(collection, prop, width, dtype='f'):
    data = np.empty(len(collection)*width, dtype=dtype)
    if data.size:
        collection.foreach_get(prop,data)
    return data.reshape(-1,width) if width>1 else data


def _node(socket):
    return socket.links[0].from_node if socket.is_linked else None


def _rgb(socket):
    return np.asarray(socket.default_value[:3],dtype='f')


def _base(socket):
    """Return a linear colour factor, one diffuse image node, and a colour layer."""
    n = _node(socket)
    if n is None:
        return _rgb(socket), None, None
    if n.type == 'TEX_IMAGE' and n.image:
        return _WHITE, n, None
    if n.type == 'VERTEX_COLOR':
        return _WHITE, None, n.layer_name
    if n.type == 'ATTRIBUTE':
        return _WHITE, None, n.attribute_name
    if n.type == 'VALTORGB':
        return np.asarray(n.color_ramp.evaluate(.5)[:3],dtype='f'), None, None
    if n.type == 'RGB':
        return _rgb(n.outputs[0]), None, None
    if n.type == 'TEX_NOISE':
        return _WHITE*.5, None, None
    if n.type == 'MIX_RGB' or (n.type=='MIX' and n.data_type=='RGBA'):
        a,b = (1,2) if n.type=='MIX_RGB' else (6,7)
        c1,im1,vc1 = _base(n.inputs[a])
        c2,im2,vc2 = _base(n.inputs[b])
        fac = n.inputs[0].default_value
        if n.blend_type == 'MULTIPLY':
            return c1*(1-fac+c2*fac), im1 or im2, vc1 if vc1 is not None else vc2
        # The orchard bark mixes two photographs. Use its dominant texture.
        if im1 or im2:
            return (c1,im1,vc1) if fac < .5 else (c2,im2,vc2)
        return c1*(1-fac)+c2*fac, None, vc1 or vc2
    return _rgb(socket), None, None


def _flag(name, shader):
    if name.startswith('柳汀四时 · 透光花叶'):
        if name.endswith(('榆叶','灌叶','藤叶')):return 30
        if name.endswith(('地被','莎草','水草','浮叶')):return 31
        return 1
    if name.startswith(('柳汀 · 积雪','柳汀四时 · 新梢霜')):return 32
    if name.startswith('柳汀四时 · 飞雪'):return 33
    if name.startswith('柳汀四时 · 木梢'):return 7
    if name.startswith('春耕 · 青灰短绒'):return 28
    if name.startswith('春耕 · 鼻镜'):return 29
    name=name.removeprefix('绮春 · ')
    if '露滴' in name: return 22
    if '鱼鳞' in name: return 23
    if '鱼鳍' in name: return 24
    if any(w in name for w in ('鱼眼','蛙眼','犬眼','琥珀眼','琥珀虹膜')): return 25
    if '蛙衣' in name: return 26
    if '水珠' in name or '飞沫' in name: return 27
    if '泉流' in name: return 20
    if '泉沫' in name: return 21
    if '灯纱' in name: return 14
    if '灯芯' in name or '余烬' in name: return 15
    if any(w in name for w in ('熟肉','鸡皮','酥皮')): return 13
    if '铜' in name or '铁' in name: return 12
    if any(w in name for w in ('青瓷','釉','酒','酱汁','漆')): return 11
    if any(w in name for w in ('黄泥','白灰','土坯','旧石','砂石','青瓦','灰瓦','瓦当','火泥')): return 16
    if any(w in name for w in ('茅草','芦秆','陈草','稻草','箍绳')): return 17
    if '羽毛' in name or '短绒' in name: return 18
    if '山林' in name or '山树' in name: return 19
    if '掌心' in name or '面容' in name or '眼睑' in name or '唇' in name: return 5
    if '透光花叶' in name:
        return 1
    if '清溪' in name or '水面' in name:
        return 2
    if '远岫' in name:
        return 3
    if name.startswith(('竹','春草','禾苗')):
        return 4
    if (shader and 'Alpha' in shader.inputs and shader.inputs['Alpha'].is_linked) or any(
            word in name for word in ('瞳','眉','睫','fern_','shrub_')):
        return 6
    if any(word in name for word in ('木','老干','杉皮','竹篙','竹节','鞋底','tree_trunk','root_cluster')):
        return 7
    if any(word in name for word in ('衣','领','绢','带','靛','麻布','行縢')):
        return 8
    if name.startswith(('土石','rock_','boulder_','stone_','mountainside')) or '苔石' in name:
        return 9
    if any(word in name for word in ('霜鬓','乌发','银丝','鬓丝','发梢','须发','胡须')):
        return 10
    return 0


def _box_scale(tex):
    if not tex or tex.projection != 'BOX':
        return None
    mapping = _node(tex.inputs['Vector'])
    if mapping and mapping.type == 'VECT_MATH':
        if mapping.operation == 'SCALE':
            return _WHITE*mapping.inputs['Scale'].default_value
        if mapping.operation == 'MULTIPLY':
            return _rgb(mapping.inputs[1])
    return _WHITE


def _project(positions, matrix, scale):
    world = positions @ matrix[:3,:3].T + matrix[:3,3]
    normal = np.cross(world[:,1]-world[:,0], world[:,2]-world[:,0])
    axis = np.abs(normal).argmax(axis=1)
    world *= scale
    out = np.empty((*positions.shape[:2],2),dtype='f')
    for major,(u,v) in enumerate(((1,2),(0,2),(0,1))):
        sel = axis==major
        out[sel,:,0] = world[sel,:,u]
        out[sel,:,1] = world[sel,:,v]
    return out


class Export:
    """One export run. Call finish() after all mesh instances have been added."""

    def __init__(self,directory):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True,exist_ok=True)
        self.meshes = []
        self.materials = []
        self.labels = []
        self.textures = {}
        self._materials = {}
        self._ids = {}
        self._world_mapped = set()
        self._offset = 0
        self._stream = (self.directory/'tri.bin').open('wb')

    def _texture(self,tex):
        if tex is None:
            return 0
        image = tex.image
        path = Path(bpy.path.abspath(image.filepath,library=image.library)).resolve()
        # The glTF points at the JPEG even for the MASK material. The project
        # ships the same colour map combined with Poly Haven's fern opacity.
        if path.name=='fern_02_diff_1k.jpg':
            rgba = Path(__file__).resolve().parents[2]/'assets-src/web/tex/fern_02_diff_1k.webp'
            if rgba.is_file():
                path = rgba
        if not path.is_file():
            if not image.packed_file:
                raise FileNotFoundError(f'{image.name}: {path}')
            # Packed Blender projects can have images without on-disk originals.
            data = image.packed_file.data
            suffix = '.png' if data.startswith(b'\x89PNG') else '.jpg'
            path = self.directory.resolve()/('packed-'+bpy.path.clean_name(image.name)+suffix)
            path.write_bytes(data)
        if path not in self.textures:
            if len(self.textures)>=63:
                raise ValueError('Metal texture table only holds 63 colour images')
            self.textures[path] = len(self.textures)+1
        return self.textures[path]

    def _material(self,mat):
        key = mat.original.as_pointer() if mat else 0
        if key in self._materials:
            return self._materials[key]
        nodes = mat.node_tree.nodes if mat and mat.node_tree else ()
        bs = next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
        rough = mat.roughness if mat else .7
        strength = 0.
        if bs:
            color, tex, layer = _base(bs.inputs['Base Color'])
            rough = bs.inputs['Roughness'].default_value
            if bs.inputs['Roughness'].is_linked:
                rough = .79
            strength = bs.inputs['Emission Strength'].default_value
            if strength and max(bs.inputs['Emission Color'].default_value[:3])>0:
                color = _rgb(bs.inputs['Emission Color'])
        else:
            diffuse = next((n for n in nodes if n.type=='BSDF_DIFFUSE'),None)
            if diffuse:
                color, tex, layer = _base(diffuse.inputs['Color'])
            else:
                color = mat.diffuse_color[:3] if mat else (.5,.5,.5)
                tex = layer = None
        flag = _flag(mat.name if mat else '',bs)
        slot = len(self.materials)
        if flag in (30,31):
            # The editable MixRGB graph has four seasons. Export the spring
            # channel, then use the lens's four weights in the ray tracer.
            color,tex,layer=_WHITE,None,'春色'
        if mat and '浸水杉木' in mat.name:
            rough = .54
        self.labels.append(mat.name if mat else 'default')
        # A negative emission slot denotes the inverse metre-scale of a
        # non-emissive isotropic rock or soil box texture. Blend the three
        # orthogonal projections in the shader to remove seams at the arch.
        box = _box_scale(tex)
        if box is not None and flag==9 and not strength and np.allclose(box,box[0]):
            strength=-float(box[0])
        self.materials.append((rough,strength,flag,self._texture(tex)))
        result = slot, color, layer, _box_scale(tex)
        self._materials[key] = result
        return result

    def add(self,obj,depsgraph):
        # A GN instance may have different geometry from its original emitter.
        # Keep an evaluated object passed by depsgraph.object_instances intact.
        ev = obj if obj.is_evaluated else obj.evaluated_get(depsgraph)
        mesh = ev.data
        if ev.type!='MESH':
            raise TypeError(f'{ev.name} is not a mesh')
        original = obj.original
        key = original.data.as_pointer()
        if original.modifiers:
            key = (key,original.as_pointer(),len(mesh.polygons))
        if any(s.link=='OBJECT' for s in ev.material_slots):
            key = (key, tuple(s.material.as_pointer() if s.material else 0 for s in ev.material_slots))
        if key not in self._ids:
            slots = [self._material(s.material) for s in ev.material_slots]
            if any(s[3] is not None for s in slots):
                self._world_mapped.add(key)
        if key in self._world_mapped:
            key = (key,tuple(v for row in ev.matrix_world for v in row))
        if key in self._ids:
            return self._ids[key]
        mesh.calc_loop_triangles()
        count = len(mesh.loop_triangles)
        if count:
            self._write(ev,mesh)
        mesh_id = len(self.meshes)
        self._ids[key] = mesh_id
        self.meshes.append((self._offset,count))
        self._offset += count
        return mesh_id

    def _write(self,ev,mesh):
        slots = [self._material(s.material) for s in ev.material_slots] or [self._material(None)]
        mat_ids = np.asarray([s[0] for s in slots],dtype='<u4')
        tints = np.asarray([s[1] for s in slots],dtype='f')
        matrix = np.asarray(ev.matrix_world,dtype='f')
        xyz = _read(mesh.vertices,'co',3)
        normals = _read(mesh.corner_normals,'vector',3)
        triangles = mesh.loop_triangles
        loops = _read(triangles,'loops',3,'i')
        vertices = _read(triangles,'vertices',3,'i')
        mats = _read(triangles,'material_index',1,'i')
        mats.clip(0,len(slots)-1,out=mats)
        uv_map = mesh.uv_layers.active
        uv = _read(uv_map.uv,'vector',2) if uv_map else None
        wet = {i for i,s in enumerate(ev.material_slots)
               if s.material and '浸水杉木' in s.material.name}
        # Use the original mesh coordinates as rest UVs on linen. Otherwise
        # movement of the arm would cause the weave to slide across the sleeve.
        fabric={i for i,k in enumerate(mat_ids) if self.materials[k][2] in (8,28,29)}
        cloth=xyz[:,[0,2]]+xyz[:,1:2]*np.array([[.43,.25]],dtype='f') if fabric else None
        channels = {}
        for _,_,layer,_ in slots:
            if layer is not None and layer not in channels:
                attr = mesh.color_attributes.get(layer) if layer else mesh.color_attributes.active_color
                if attr:
                    channels[layer] = attr.domain, _read(attr.data,'color',4)[:,:3]
        # Keep temporary buffers bounded even for dense flower canopies.
        for start in range(0,len(triangles),131072):
            span = slice(start,start+131072)
            l,v,m = loops[span],vertices[span],mats[span]
            out = np.empty((len(m),3),dtype=_VERTEX)
            out['pos'] = xyz[v]
            out['normal'] = normals[l]
            out['uv'] = uv[l] if uv is not None else 0.
            out['albedo'] = tints[m,None,:]
            out['material'] = mat_ids[m,None]
            for i in fabric:
                mask=m==i
                out['uv'][mask]=cloth[v[mask]]
            for slot,(_,_,layer,scale) in enumerate(slots):
                if layer not in channels and scale is None and slot not in wet:
                    continue
                sel = slice(None) if len(slots)==1 else (m==slot)
                if slot in wet:
                    # Hull's Map Range smoothstep darkens wood near the waterline.
                    t = np.clip((out['pos'][sel][...,2]-.03)/.095,0,1)
                    out['albedo'][sel] *= (.43+.57*t*t*(3-2*t))[...,None]
                if layer in channels:
                    domain, values = channels[layer]
                    index = l if domain=='CORNER' else v
                    out['albedo'][sel] *= values[index[sel]]
                if scale is not None:
                    out['uv'][sel] = _project(out['pos'][sel],matrix,scale)
            out.tofile(self._stream)

    def finish(self):
        self._stream.close()
        np.asarray(self.meshes,dtype='<u4').tofile(self.directory/'meshes.bin')
        np.asarray(self.materials,dtype='<f4').tofile(self.directory/'materials.bin')
        (self.directory/'materials.txt').write_text('\n'.join(self.labels)+'\n')
        (self.directory/'textures.txt').write_text(
            ''.join(str(path)+'\n' for path in self.textures),encoding='utf-8')

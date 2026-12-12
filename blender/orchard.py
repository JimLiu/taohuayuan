"""桃林 • metre-scale, seeded orchard assets for Blender / Cycles.

Library collections are deliberately not linked into the scene.  Each tree is
one collection instance with separate, editable meshes for wood and canopy.
Petals, leaves and stamens have geometry on both the wide and macro sets.
"""

from math import atan2, cos, exp, sin, pi, sqrt, tau
from pathlib import Path
from random import Random

import bpy
import numpy as np
from mathutils import Vector

UP = Vector((0, 0, 1))
X = Vector((1, 0, 0))
Y = Vector((0, 1, 0))
BARK = Path(__file__).resolve().parents[1] / 'assets-src' / 'polyhaven'
GOLDEN = pi * (3 - sqrt(5))
_MACRO_GRID = (21, 32)


def _bark():
    name = '桃源 · 苔斑老干'
    if m := bpy.data.materials.get(name):
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (.13, .061, .031, 1)
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    shader = nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .86

    def texture(key, channel, y):
        filename = BARK / key / f'{key}_{channel}_1k.jpg'
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(filename), check_existing=True)
        tex.location = (-970, y)
        if channel == 'nor_gl':
            tex.image.colorspace_settings.name = 'Non-Color'
        return tex.outputs[0]

    old = texture('pine_bark', 'diff', 250)
    new = texture('chinese_hackberry_bark', 'diff', -50)
    mix = nodes.new('ShaderNodeMixRGB')
    mix.location = (-625, 240)
    mix.inputs[0].default_value = .26
    link(old, mix.inputs[1])
    link(new, mix.inputs[2])
    tone = nodes.new('ShaderNodeMixRGB')
    tone.location = (-375, 240)
    tone.blend_type = 'MULTIPLY'
    tone.inputs[0].default_value = 1
    tone.inputs[2].default_value = (.69, .735, .757, 1)
    link(mix.outputs[0], tone.inputs[1])
    link(tone.outputs[0], shader.inputs['Base Color'])
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = (-350, -170)
    normal.inputs['Strength'].default_value = .68
    link(texture('pine_bark', 'nor_gl', -350), normal.inputs['Color'])
    link(normal.outputs['Normal'], shader.inputs['Normal'])
    return m


def _silk(macro=False):
    name = '桃源 · 透光花叶' + (' · 花蕊' if macro else '')
    if m := bpy.data.materials.get(name):
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = (.95, .425, .519, 1)
    nodes = m.node_tree.nodes
    nodes.clear()
    link = m.node_tree.links.new
    color = nodes.new('ShaderNodeVertexColor')
    color.layer_name = '春色'
    color.location = (-620, 80)
    mix = nodes.new('ShaderNodeMixShader')
    mix.inputs[0].default_value = .41 if macro else .34
    mix.location = (-130, 120)
    for i, shader in enumerate(('BsdfDiffuse', 'BsdfTranslucent')):
        bsdf = nodes.new('ShaderNode' + shader)
        bsdf.location = (-380, 225 - i * 200)
        link(color.outputs[0], bsdf.inputs[0])
        link(bsdf.outputs[0], mix.inputs[i+1])
    output = nodes.new('ShaderNodeOutputMaterial')
    output.location = (90, 120)
    link(mix.outputs[0], output.inputs[0])
    return m


def _place(name, collection, loc, yaw, scale):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.instance_type = 'COLLECTION'
    obj.instance_collection = collection
    obj.empty_display_size = .15
    obj.location = loc
    obj.rotation_euler.z = yaw
    obj.scale = (scale,) * 3
    return obj


def _link(mesh, mat, collection):
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    return obj


def _radial(axis, angle):
    a = axis.orthogonal().normalized()
    b = axis.cross(a)
    return a * cos(angle) + b * sin(angle)


def _wander(rng, vector, amount):
    return (vector + _radial(vector.normalized(), rng.random() * tau) * amount).normalized()


class _Wood:
    """Tapered sweeps with a parallel-transport frame and a bark UV seam."""

    def __init__(self, rng):
        self.rng = rng
        self.v, self.f, self.uv = [], [], []
        self.ends = []

    def stem(self, path, radii, sides):
        rand = self.rng.uniform
        z = (path[1] - path[0]).normalized()
        right = z.orthogonal().normalized()
        u, v = rand(0, 1), rand(0, 1)
        tile_height = max(.176, min(.93, radii[0]*12))
        width = min(1., max(.168, tau * radii[0] / tile_height))
        phase = rand(0, tau)
        ridges = [rand(-.05, .05) for _ in range(sides)]
        first = len(self.v)
        for i, (point, r) in enumerate(zip(path, radii)):
            if i:
                prev_v = v
                v += (point - path[i-1]).length / tile_height
            z = (path[min(i+1, len(path)-1)] - path[max(0, i-1)]).normalized()
            front = z.cross(right).normalized()
            right = front.cross(z).normalized()
            start = len(self.v)
            for k in range(sides):
                a = tau * k / sides
                swell = 1 + ridges[k] + .08 * sin(4*a + phase + .24*i) + rand(-.028, .028)
                self.v.append(point + r * swell * (right * cos(a) + front * sin(a)))
                if i:
                    n = start + k
                    m = start + (k+1) % sides
                    self.f.append((n-sides, m-sides, m, n))
                    lo, hi = u + k * width / sides, u + (k+1) * width / sides
                    self.uv.extend((lo, prev_v, hi, prev_v, hi, v, lo, v))

        self.ends.append((first, len(self.v)-sides, sides))

    def build(self, collection, graft=False):
        if graft:
            # Close the large sweeps before voxel union. Tiny twigs keep their
            # transported UVs and do not need a submillimetre voxel grid.
            for first,last,n in self.ends:
                self.f.append(tuple(reversed(range(first,first+n))))
                self.f.append(tuple(range(last,last+n)))
                self.uv.extend([0,0]*(2*n))
        mesh = bpy.data.meshes.new('老干 · 根脉' if graft else '枝干 · 鳞皮')
        mesh.from_pydata(self.v, [], self.f)
        mesh.polygons.foreach_set('use_smooth', np.ones(len(self.f), dtype=bool))
        layer = mesh.uv_layers.new(name='年轮')
        layer.uv.foreach_set('vector', np.asarray(self.uv, dtype='f'))
        mesh.update()
        obj = _link(mesh, _bark(), collection)
        if graft:
            _graft(obj)
        return obj


def _graft(obj):
    """Join the root flare, bole and main forks into continuous cambium."""
    import bmesh
    mesh = obj.data
    mesh.remesh_voxel_size = .019
    mesh.use_remesh_fix_poles = False
    mesh.use_remesh_preserve_volume = False
    mesh.use_remesh_preserve_attributes = True
    with bpy.context.temp_override(object=obj, active_object=obj):
        bpy.ops.object.voxel_remesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    verts = bm.verts[:]
    for _ in range(5):
        bmesh.ops.smooth_vert(bm, verts=verts, factor=.73, use_axis_x=True,
                              use_axis_y=True, use_axis_z=True)
    for face in bm.faces:
        face.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()



class _ColorMesh:
    """Batch many oriented flowers into one mesh, no object per blossom."""

    def __init__(self):
        self.v, self.f, self.rgb = [], [], []
        self.groups = {}

    def part(self, p, color):
        self.v.append(p)
        self.rgb.append(color)
        return len(self.v) - 1

    def quad(self, a, b, c, d):
        self.f.extend(((a,b,c), (c,d,a)))

    def dot(self, center, axis, width, height, color, sides=6):
        v = _radial(axis, 0)
        w = axis.cross(v)
        base = self.part(center - axis * height, color)
        for i in range(sides):
            ang = tau * i / sides
            self.part(center + width*(v*cos(ang) + w*sin(ang)), color)
        end = self.part(center + axis * height, color)
        for i in range(sides):
            p = base + 1 + i
            q = base + 1 + (i+1) % sides
            self.f.extend(((base,q,p), (p,q,end)))

    def add(self, prototype, center, direction, size, spin, tint):
        v = _radial(direction, spin)
        w = direction.cross(v)
        self.groups.setdefault(prototype, []).append((center, v*size, w*size, direction*size, tint))

    def build(self, name, collection):
        points, colors, faces = [], [], []
        n = 0
        for proto, instances in self.groups.items():
            count = len(instances)
            transforms = np.asarray(instances, dtype='f')
            verts = np.asarray(proto.v, dtype='f')
            rgb = np.asarray(proto.rgb, dtype='f')
            positions = verts @ transforms[:, 1:4] + transforms[:, :1]
            points.append(positions.reshape(-1,3))
            colors.append((rgb * transforms[:, 4:]).reshape(-1,3))
            ids = np.arange(count, dtype='i') * len(verts) + n
            faces.append((ids[:, None, None] + np.asarray(proto.f, dtype='i')).reshape(-1,3))
            n += count * len(verts)
        if not n:
            return None
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(n)
        mesh.vertices.foreach_set('co', np.concatenate(points).ravel())
        faces = np.concatenate(faces)
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set('vertex_index', faces.ravel())
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set('loop_start', np.arange(0, faces.size, 3, dtype='i'))
        mesh.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
        mesh.update()
        rgba = np.ones((n, 4), dtype='f')
        rgba[:, :3] = np.concatenate(colors)
        attr = mesh.color_attributes.new('春色', 'BYTE_COLOR', 'POINT')
        attr.data.foreach_set('color', rgba.ravel())
        return _link(mesh, _silk('细蕊' in name), collection)


def _leaf(lush, detail=False):
    """Curved lamina with a narrow petiole, midrib and serrated margin."""
    m = _ColorMesh()
    n = 22 if detail else (6 if lush else 3)
    width = .221 if lush else .133
    color = (.111,.256,.035) if lush else (.241,.376,.055)
    ribs = (-1,-.91,-.63,-.25,-.037,0,.037,.25,.63,.91,1) if detail else (-1,0,1)
    for i in range(n+1):
        t = i/n
        z = (.126 if lush else .079) * sin(pi*t) - .057*t*t
        w = width * (.009 + sin(pi*t)**.78) * (1.38-.78*t)
        for k,j in enumerate(ribs):
            margin = .046 if abs(j)==1 and i%2 and detail else 0.
            midrib = .013 if not j and detail else 0.
            vein = max(0,cos(46*t-3*abs(j)))**3 if detail else 0.
            light = 1.44 if not j and detail else 1.05 if not j else .85+.071*sin(15*t+j*5)+.19*vein
            if detail and abs(j)==1:
                light += .11
            p = m.part((t, w*(j*(1-margin)+.134*sin(4.1*t)),
                        z+(.21*abs(j)+.45*t*j)*w+midrib*w),
                        tuple(c*light for c in color))
            if k and i:
                m.quad(p-len(ribs)-1,p-1,p,p-len(ribs))
    return m


def _bloom(near, cup):
    """Five overlapping lobes. Each one turns independently at the rim."""
    m = _ColorMesh()
    eye = m.part((0,0,0), (.73,.081,.133))
    for i in range(5):
        a = tau*i/5
        # The rim is rounded rather than star-shaped, even across the stream.
        ring = []
        for j in range(7 if near else 5):
            t = j/(6 if near else 4)
            r = (.376+.62*sin(pi*t)**.72) * (1-.24*cup)
            turn = a+.735*(2*t-1)
            z = (.16+cup)*r + .093*cos(2*a)+.107*(.5-t)
            z += .038*cos(tau*t + i)
            blush = .09*sin(i+cup*3)+.19*sin(pi*t)
            ring.append(m.part((cos(turn)*r,sin(turn)*r,z),(1,.475+blush,.624+.82*blush)))
        for a,b in zip(ring,ring[1:]):
            m.f.append((eye,a,b))
    # Small auburn calyx where flower meets fruiting shoot.
    a = m.part((0,0,-.395), (.13,.041,.024))
    b = m.part((.139,.028,.051), (.37,.078,.061))
    c = m.part((-.127,.054,.04), (.37,.078,.061))
    d = m.part((.021,-.129,.032), (.37,.078,.061))
    m.f.extend(((a,c,b),(a,d,c),(a,b,d)))
    if near:
        for i in range(7):
            a = GOLDEN*i
            z = .39+.042*sin(3*a)
            p = m.part((.24*cos(a),.24*sin(a),z), (1,.51,.138))
            q = m.part((.28*cos(a+.18),.28*sin(a+.18),z+.07), (1,.72,.27))
            m.f.append((eye,p,q))
    return m

def _sample(path, t):
    u = min(1,max(0,t)) * (len(path)-1)
    i = min(len(path)-2, int(u))
    return path[i].lerp(path[i+1],u-i), (path[i+1]-path[i]).normalized()


def _grow(rng, point, heading, length, n, bend, lift):
    path = [point]
    for _ in range(n):
        heading = _wander(rng, heading + UP*(lift/n), bend)
        if point.z > .4 and path[-1].z < 1.38:
            heading.z = max(heading.z,(1.07 - path[-1].z)*1.24)
            heading.normalize()
        path.append(path[-1] + heading * (length/n * rng.uniform(.82, 1.18)))
    return path


def _taper(path, r, end):
    return [end + (r-end)*(1-i/(len(path)-1))**.86 for i in range(len(path))]


def _tree(collection, seed, green, near):
    if near:
        import boughs
        bark,silk=_bark(),_silk()
    rng = Random(seed)
    rand = rng.uniform
    wood = _Wood(rng)
    heartwood = _Wood(rng)
    crown = _ColorMesh()
    leaf = _leaf(green)
    blossoms = [_bloom(near, t) for t in (.05, .28, .61)]
    petal_tint = rand(.79, 1.21)
    # Vary blossom abundance separately from the limb skeleton so a change in
    # flowering stage does not move a trunk or a branch across an actor's face.
    phenology = Random(41*seed)
    stage = phenology.uniform(.86,1.12)
    flush = phenology.uniform(.67,1.1)
    fruit = phenology.random
    offset = rand(0,tau)
    lean = Vector((cos(offset),sin(offset),0)) * rand(.17,.53)
    height = rand(1.12, 1.67) + (.38 if green else 0)
    trunk = _grow(rng, Vector((0,0,-.19)), (UP+lean).normalized(), height+.25, 12, .113, .64)
    tr = [.39,.34,.29,.24,.22,.2,.193,.184,.172,.166,.154,.15,.125]
    heartwood.stem(trunk,tr,22)
    root_rng = Random(seed*127+21)
    laterals = []
    for i in range(10):
        a = tau*i/10 + rand(-.15,.15)
        outward = Vector((cos(a),sin(a),0))
        side = Vector((-sin(a),cos(a),0))
        radius = rand(.4,.97)
        bend = root_rng.uniform(-.19,.19)
        dip = root_rng.uniform(-.078,.014)
        root = [trunk[4],trunk[3]+outward*.13+side*bend*.13,
                outward*.29+UP*(.07+dip*.35)-side*bend*.26,
                outward*(.25+radius*.26)+side*bend*.38+UP*dip,
                outward*(.33+radius*.49)+side*bend-UP*(.14-dip),
                outward*(.4+radius*.8)+side*bend*.57-UP*.31]
        girth = root_rng.uniform(.68,1.08)
        heartwood.stem(root,[girth*r for r in (.12,.11,.093,.066,.039,.009)],9)
        if root_rng.random()<.5:
            fork = side*root_rng.choice((-1,1))
            laterals.append([root[2],root[2].lerp(root[3],.62)+fork*.061,
                             root[3]+fork*.12-UP*.017,root[4]+fork*.17-UP*.056])

    def shoot(point, direction, length):
        path = _grow(rng, point, direction, length, 4, .115, rand(.05,.65))
        wood.stem(path, [.0055,.0048,.0038,.0024,.0008],3)
        spin = rand(0,tau)
        tint = rand(.72,1.19)
        if green:
            tint *= rand(.83,1.2)
            leaves = int(length*34)
        else:
            leaves = rng.randint(1,4)
            # Growth comes in spurts. Some shoots are still in bud, some have
            # gaps, others carry pairs of flowers at successive leaf nodes.
            bearing = (.27 if fruit()<.067 else .72+.28*fruit())*stage
            petals = int(length * (42 if near else 34))
            phase = fruit()*tau
            for k in range(petals):
                t = (k+rand(.15,.8)+(.245 if k%2==0 else -.245)) / petals
                p, d = _sample(path, t)
                angle = spin + k * GOLDEN + rand(-.29,.29)
                axis = (_radial(d,angle) + d*.24 + UP*rand(.08,.52)).normalized()
                factor = rand(.77,1.18) * tint
                size = rand(.031,.044) if near else rand(.038,.059)
                bud = t > .84 and rng.random() < .65
                bloom = blossoms[2] if bud else blossoms[rng.randrange(2)]
                if bud:
                    size *= .57
                    factor *= .6
                if fruit() > bearing + .16*sin(phase+13*t):
                    continue
                factor *= 1.08-.27*max(0,t-.67)
                size *= .92+.13*fruit()
                # Sun and shade change together across one bough.
                blush = factor*petal_tint
                shade = .78+.21*max(0,min(1,(point.z-1.1)*.33))
                crown.add(bloom, p + axis*(size*.37), axis, size, angle,
                          (shade,.91*shade*blush,shade*(.37+.53*blush)))
        for k in range(leaves):
            t = (k+.3) / leaves if green else rand(.69,1.)
            p,d = _sample(path,t)
            radial = _radial(d, spin+k*GOLDEN)
            direction = (d*rand(.15,.72)+radial+UP*rand(-.6,.08)).normalized()
            normal = (UP-direction*UP.dot(direction)).normalized()
            v = normal.orthogonal().normalized()
            angle = atan2(normal.cross(v).dot(direction), v.dot(direction))
            if green:
                color = (tint*rand(.57,1.27)*flush,tint*rand(.69,1.19),tint*rand(.73,1.15))
                size = rand(.088,.158)
            else:
                color = (tint*rand(.78,1.31), tint*.88, tint)
                size = rand(.039,.079)
            crown.add(leaf,p,normal,size,angle+rand(-.3,.3),color)

    # Each scaffold has its own ascent and spread. Fruit wood forks from
    # irregular intervals; the lower limbs sweep into, then out of, the banks.
    for i in range(6):
        a = offset + GOLDEN*i + rand(-.3,.3)
        radial = Vector((cos(a),sin(a),0))
        p, _ = _sample(trunk, [1.,.92,.84,.78,.68,.58][i])
        heading = (radial + UP*[2.0,1.25,.84,.61,.38,.21][i]).normalized()
        length = rand(1.72, 2.25) * (1.17 if i < 2 else 1)
        limb = _grow(rng,p,heading,length,11,.159,rand(.38,1.14))
        heartwood.stem(limb, _taper(limb,.132-i*.008,.022), 11)
        for j in range(7):
            t = .277 + (j+rand(-.23,.23))*.12
            p,d = _sample(limb, t)
            axis = (d + _radial(d, a + j*GOLDEN)*rand(.79,1.82) + UP*.26).normalized()
            branch = _grow(rng,p,axis,rand(.88,1.57),7,.187,rand(-.28,.53))
            wood.stem(branch, _taper(branch,.037-.013*t,.008),7)
            for k in range(5):
                p,d = _sample(branch, .23+k*.19+rand(-.065,.065))
                axis = (d + _radial(d, k*GOLDEN+a)*rand(.47,1.58) + UP*.18).normalized()
                twig = _grow(rng,p,axis,rand(.43,.93),5,.162,rand(-.39,.62))
                if near and j==6 and k==4:
                    # The last flowering spur gets a second, flexible pivot.
                    boughs.group(collection,wood,crown,i,j,branch[0],bark,silk)
                    wood,crown=_Wood(rng),_ColorMesh()
                wood.stem(twig, _taper(twig,.012,.0037),4)
                for l in range(rng.randint(4,6)):
                    p,d = _sample(twig,.19+l*.19+rand(-.08,.08))
                    axis = (d + _radial(d, l*GOLDEN+a)*rand(.39,1.61) + UP*.22).normalized()
                    shoot(p,axis,rand(.32,.72))
            if near:
                pivot,rank=(twig[0],7) if j==6 else (branch[0],j)
                boughs.group(collection,wood,crown,i,rank,pivot,bark,silk)
                wood,crown=_Wood(rng),_ColorMesh()
    for path in laterals:
        heartwood.stem(path,[.065,.049,.037,.009],7)
    trunk=heartwood.build(collection, graft=True)
    if near:
        trunk.name=trunk.data.name='春风母树 · 根脉与主干'
        return
    wood.build(collection)
    crown.build('初叶' if green else '桃之夭夭', collection)


def tree(loc, yaw=0, scale=1, variant=0, green=False, near=False):
    """Orchard tree, with independently moving forks on the near banks."""
    near = near and not green
    if not green and not near:
        variant += 4 * int(sin(loc[1]*1.74+loc[0]*.45)>.42)
        variant %= 8
    else:
        variant %= 3
    kind = '春木' if green else ('近岸桃' if near else '桃林')
    name = f'桃源 · {kind} {variant+1}'
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        _tree(col, 853+variant*39+(203 if green else 0),green,near)
    if near:
        import boughs
        return boughs.plant(name,col,loc,yaw,scale)
    return _place(name, col, loc, yaw, scale)


def _petal(m, angle, spread, curl, length, phase, fine):
    """Rounded obovate outline. The rim and thin veins fan out from the claw."""
    radial = Vector((cos(angle),sin(angle),0))
    sideways = UP.cross(radial)
    rows, cols = _MACRO_GRID if fine else (6,6)
    for i in range(rows+1):
        # Denser rings at the base and at the curved distal edge.
        t = .5-.5*cos(pi*i/rows)
        width = (.007+.458*sin(pi*t)**.54) * (.694+.545*t)
        for j in range(cols+1):
            d = j*2/cols-1
            w = width*(1+.076*sin(phase+t*5)*d)
            q = t - exp(-74*(d*w)**2)*.027*t**6
            q += .019*t**2*w*sin(phase+12*d)
            # Avoid a twisted ribbon at the distal pole by scaling all terms
            # which depend on the cross-section by the width of that section.
            rib = 22*d + 1.17*sin(phase + 5*t + 1.39*d)
            forks = sin(2.17*rib + 1.8*sin(8*t + 5*d))
            vein = max(0.,cos(rib))**5
            roll = .172 + .11*sin(phase)
            h = curl*q + .065*sin(pi*q) + w*(.187*d*d+roll*d)
            h += w*(.006*sin(phase+17*d+5*t)+.0046*vein+.0037*forks)
            h += .061*q*q*sin(phase-.42)
            u = radial*(.047 + q*spread) + sideways*(d*w+.041*q*q*sin(phase))
            p = (u + UP*h)*length
            # Bright silk at the edge, raspberry claw and branching pigment.
            pale = 1-exp(-4.6*q**1.62)
            vein_strength = (.118*vein+.032*forks) * (.23+.77*sin(pi*t))
            base = .79+.12*sin(phase)+.081*cos(phase+11*d*t)
            tint = .98 - vein_strength + .076*d*d
            color = ((base+(1-base)*pale)*(.997-.053*vein),
                     (.017+.703*pale)*tint, (.067+.69*pale)*(.33+.67*tint))
            idx = m.part(p,color)
            if j and i:
                m.quad(idx-cols-2,idx-1,idx,idx-cols-1)


def _breeze(root, pivot, yaw, scale, bend, period):
    """Small, cyclic rotations about a fixed anchor or a floating patch centre."""
    from mathutils import Euler
    loc = root.location.copy()
    pivot = Vector(pivot)*scale
    anchor = loc + root.rotation_euler.to_matrix() @ pivot
    steps = 24
    for i in range(steps+1):
        euler, displacement = bend(tau*i/steps)
        frame = 1 + i*period/steps
        root.rotation_euler = Euler((euler[0],euler[1],yaw+euler[2]))
        root.location = anchor + Vector(displacement) - root.rotation_euler.to_matrix() @ pivot
        root.keyframe_insert('location',frame=frame)
        root.keyframe_insert('rotation_euler',frame=frame)
    ad = root.animation_data
    curves = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    for f in curves:
        f.modifiers.new('CYCLES')
        for k in f.keyframe_points:
            k.interpolation = 'BEZIER'
    return root

def petals(loc, size, count):
    """Low petals drift in small eddies on the stream, in three moving rafts."""
    rng = Random(431 + round(loc[0]*423) + round(loc[1]*911))
    rand = rng.uniform
    shapes = []
    for i in range(4):
        p = _ColorMesh()
        _petal(p, 0, 1, rand(.012,.083), 1, i*1.61, False)
        # Settle the lowest surface on the local waterline.
        z0 = min(v.z for v in p.v)
        for v in p.v:
            v.z -= z0
        shapes.append(p)
    root = bpy.data.objects.new('水上落英',None)
    bpy.context.scene.collection.objects.link(root)
    root.empty_display_size = .04
    root.location = (*loc[:2],max(.005,loc[2]))
    for k in range(3):
        raft = _ColorMesh()
        for i in range(k,count,3):
            center = (rand(-.5,.5)*size[0],rand(-.5,.5)*size[1],rand(0,.0005))
            raft.add(shapes[i%4],center,UP,rand(.013,.03),rand(0,tau),
                     (1,rand(.57,1.13),rand(.72,1.04)))
        obj = raft.build('落英 · 逐水',bpy.context.scene.collection)
        if obj:
            obj.parent = root
            phase = rand(0,tau)
            def drift(a):
                roll = .024*sin(2*a+phase)
                offset = (.19*sin(a+phase)+.06*sin(2*a), .39*cos(a+phase), .0007*(1+sin(3*a+phase)))
                return (0,0,roll),offset
            _breeze(obj,(0,0,0),0,1,drift,rng.randint(210,338))
    return root

def _filament(m, base, tip, radius, color):
    axis = (tip-base).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    places = [base,base.lerp(tip,.29)+UP*.039,
              base.lerp(tip,.62)+UP*.047,base.lerp(tip,.83)+UP*.018,tip]
    start = len(m.v)
    for j, p in enumerate(places):
        for k in range(4):
            a = tau*k/4
            mix = j/(len(places)-1)
            c = tuple(s*mix+t*(1-mix) for s,t in zip(color,(.78,.121,.171)))
            m.part(p+(u*cos(a)+v*sin(a))*radius*(1.17-.41*mix),c)
        if j:
            for k in range(4):
                i = start+j*4+k
                h = start+j*4+(k+1)%4
                m.quad(i-4,h-4,h,i)


def _macro(rng, cup, loose=None):
    m = _ColorMesh()
    rand = rng.uniform
    m.dot(UP*-.061,UP,.142,.138,(.29,.057,.036),8)
    m.dot(UP*.028,UP,.154,.068,(.77,.154,.20),12)
    for i in range(5):
        a = tau*i/5+rand(-.095,.095)
        blade = loose if i == 0 and loose is not None else m
        _petal(blade,a,1-cup*.33,cup+rand(-.071,.089),rand(.91,1.04),rand(0,tau),True)
        a += pi/5
        outward = Vector((cos(a),sin(a),.18)).normalized()
        m.dot(.188*outward-.053*UP,outward,.087,.176,(.267,.042,.022),5)
    for i in range(27):
        a = GOLDEN*i
        d = Vector((cos(a),sin(a),0))
        origin = UP*.058 + d*rand(.05,.114)
        tip = d*rand(.112,.397) + UP*rand(.326,.513)
        _filament(m,origin,tip,rand(.005,.009),(1,.776,.681))
        ochre = (.969,rand(.24,.65),.057)
        for k in (-1,1):
            m.dot(tip+d*.008*k, d.cross(UP),.009,.024,ochre,7)
    tip = UP*.595 + X*.042
    _filament(m,UP*.053,tip,.013,(.81,.836,.321))
    m.dot(tip,UP,.031,.019,(.767,.873,.33),9)
    return m


def _bud():
    m = _ColorMesh()
    m.dot(UP*.05,UP,.42,.51,(.318,.048,.036),9)
    segments = 38
    for j in range(16):
        t = j/15
        z = .016+1.091*t
        radius = .006+.438*sin(pi*t)**.53*(1.14-.28*t)
        for k in range(segments):
            a = k*tau/segments
            channel = .5+.5*sin(5*a+4*t)
            w = radius*(1+.107*sin(3*a+3*t)-.095*channel**4)
            c = (.48+.48*t-.09*channel,.022+.233*t*(1-.48*channel),.054+.35*t)
            m.part((w*cos(a),w*sin(a),z+.066*t*t*channel),c)
        if j:
            start = len(m.v)-segments
            for k in range(segments):
                p = start+k
                q = start+(k+1)%segments
                m.quad(p-segments,q-segments,q,p)
    for i in range(5):
        a = tau*i/5
        d = (UP + X*cos(a)*.67 + Y*sin(a)*.67).normalized()
        m.dot(d*.416-UP*.153,d,.139,.352,(.273,.054,.027),5)
    return m


def _spray(col, seed):
    rng = Random(2+seed)
    rand = rng.uniform
    wood = _Wood(rng)
    color = _ColorMesh()
    flowers = []
    loose, petal = _ColorMesh(), _ColorMesh()
    for cup in (.052,.13,.26,.38,.56):
        if cup == .13:
            # Clone the random state for the single blossom at the focus
            # mark. The lower blade goes into its own mesh just once.
            local = Random(0)
            local.setstate(rng.getstate())
            hero = _macro(local,cup,loose)
        flowers.append(_macro(rng,cup))
    bud = _bud()
    leaf = _leaf(False,True)

    def flower(p, axis, radius, stage, base_radius=.003, focus=False):
        q = p + axis*(radius*.28+base_radius)
        wood.stem([p,q], [radius*.139,radius*.081], 5)
        pink = rand(.62,1.2)
        placement = (q,axis,radius,rand(0,tau),(rand(.92,1.05),pink,.41+.59*pink))
        if focus:
            color.add(hero,*placement)
            petal.add(loose,*placement)
        else:
            color.add(flowers[stage] if stage>=0 else bud,*placement)

    path = [Vector(v) for v in [
        (-.81,.17,-.275),(-.604,.115,-.214),(-.449,.082,-.204),
        (-.348,.029,-.152),(-.252,.038,-.138),(-.168,.026,-.096),
        (-.099,.006,-.071),(-.046,.011,-.035),(-.004,.005,-.011),
        (.065,.015,.003),(.119,.028,.03),(.222,.092,.054),(.33,.132,.139),
        (.426,.151,.176),(.554,.188,.2),(.683,.244,.221)]]
    wood.stem(path,_taper(path,.018,.0017),10)
    # Camera looks along +Y. A single open blossom sits at the focus mark.
    flower(path[8], Vector((.17,-1,.53)).normalized(),.0237,1,.009,focus=True)
    flower(path[8], Vector((-.15,.56,.82)).normalized(),.018,3,.01)
    for i in range(3,15):
        if i == 8:
            continue
        p = path[i]
        a = i*GOLDEN
        direction = Vector((rand(.01,.85),sin(a),cos(a)+.19)).normalized()
        branch_axis = (path[i+1]-path[i-1]).normalized()
        direction = (direction - .83*branch_axis*direction.dot(branch_axis)).normalized()
        if i == 9:
            direction = Vector((.397,-.934,.346)).normalized()
        if i == 6:
            direction = Vector((-.31,-.866,-.462)).normalized()
        stem_radius = .016-i*.0009
        flower(p, direction,rand(.015,.024),rng.randrange(5),stem_radius)
        if i in (4,6,9,11):
            flower(p,Vector((.4,-.83,-.63)).normalized(),.009,-1,stem_radius)
        if i not in (3,5,6,9,11,13):
            continue
        d = Vector((.63,rand(-.48,.51), -1 if i in (3,9,13) else 1)).normalized()
        twig = _grow(rng,p,d,rand(.162,.349),9,.153,.27)
        wood.stem(twig,_taper(twig,.0049,.001),7)
        for j in range(1,10):
            p = twig[j]
            axis = (p - twig[j-1]).normalized()
            direction = (_radial(axis,GOLDEN*j)+axis*.37).normalized()
            if j==9 or rng.random()<.28:
                flower(p,direction,rand(.006,.011),-1)
            else:
                flower(p,direction,rand(.016,.022),rng.randrange(5))
            if rng.random()<.34 or j==9:
                n = (direction.cross(axis)).normalized()
                u = n.orthogonal().normalized()
                spin = atan2(n.cross(u).dot(axis),u.dot(axis))
                length = rand(.027,.054)
                spin += rand(-.82,.82)
                # The leaf below the forward-facing lateral flower emerges to
                # its left, clear of the stigma and the tips of the stamens.
                if i==6 and -.071<p.x<-.052:
                    tip = Vector((-.87,-.18,.42)).normalized()
                    n = tip.cross(axis).normalized()
                    u = n.orthogonal().normalized()
                    spin = atan2(n.cross(u).dot(tip),u.dot(tip))
                    length = .032
                color.add(leaf,p,n,length,spin,(.91,.83,.68))
    flower(Vector((.039,.012,-.002)), Vector((-.21,-.47,.857)).normalized(),.010,-1,.009)
    flower(Vector((.024,.009,-.006)), Vector((.36,-.25,-.86)).normalized(),.019,2,.009)
    flower(Vector((-.032,.009,-.025)), Vector((-.63,-.41,.89)).normalized(),.011,-1,.009)
    wood.build(col)
    color.build('灼灼其华 · 细蕊',col)
    petal.build('一瓣 · 细蕊',col)


def _release(ob):
    """The petal holds at its claw, then turns about its own centre of mass."""
    from mathutils import Quaternion
    mesh = ob.data
    # The central sample of the first ring sits inside the receptacle.
    claw = mesh.vertices[_MACRO_GRID[1]//2].co.copy()
    area = sum(p.area for p in mesh.polygons)
    centre = sum((p.center*p.area for p in mesh.polygons),Vector((0,0,0)))/area
    frame = 5885
    ob.rotation_mode = 'QUATERNION'
    for f in [1,*range(frame-18,5953)]:
        t = (f-frame)/24
        u = max(0.,min(1.,1+t/.61))
        bend = -.19*u*u*(3-2*u) + .062*sin(t*13)*u*(1-u)
        tilt = Quaternion((1,.24,-.08),bend)
        if t<=0:
            rotation = tilt
            shift = claw - tilt @ claw
        else:
            # Macro slow motion. Drag limits the downward velocity. A small
            # eddy catches the edge as the blade turns towards the lens.
            fall = t-.116*(1-exp(-t/.116))
            gust = (1-exp(-t*6.8))**2
            drift = Vector((.041*fall-.009*(1-cos(6.57*t)),
                            -.026*fall-.011*sin(3.82*t),
                            -.116*fall+.006*gust*sin(9.6*t+.5)))
            rotation = (Quaternion((.91,-.24,-.21),-.94*sin(6.7*t)) @
                        Quaternion((.17,-.22,.96),2.86*t) @
                        Quaternion((.3,-1,.24),1.65*t) @ tilt)
            shift = claw + tilt @ (centre-claw) + drift - rotation @ centre
        if rotation.dot(ob.rotation_quaternion)<0:
            rotation = -rotation
        ob.location, ob.rotation_quaternion = shift, rotation
        ob.keyframe_insert('location',frame=f)
        ob.keyframe_insert('rotation_quaternion',frame=f)
    ad = ob.animation_data
    for curve in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
        for k in curve.keyframe_points:
            k.interpolation='LINEAR'


def spray(loc, yaw=0, scale=1, variant=0, shed=True):
    """Focus on loc, facing -Y. Set shed=False to keep the fifth petal attached."""
    name = f'桃源 · 一枝春 {variant+1}'
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        _spray(col,variant)
    root = bpy.data.objects.new(name,None)
    root.location = loc
    root.rotation_euler.z = yaw
    root.scale = (scale,)*3
    root.empty_display_size = .034
    sc = bpy.context.scene.collection
    sc.objects.link(root)
    for part in col.objects:
        ob = bpy.data.objects.new(part.name,part.data)
        sc.objects.link(ob)
        ob.parent = root
        if shed and part.name.startswith('一瓣 · 细蕊'):
            _release(ob)

    def flutter(a):
        pitch = .0039*sin(a)+.0018*sin(3*a+.26)+.00061*cos(7*a)
        yaw = .0021*cos(2*a-.62)+.0011*sin(4*a+.27)
        return (.0041*sin(2*a),pitch,yaw), (0,0,0)
    return _breeze(root,(-.81,.17,-.275),yaw,scale,flutter,153)


def fall(loc, size, count):
    """Place a wind-driven petal volume with its lower centre on *loc*.

    Free-running Geometry Nodes use scene seconds, so scrubbing is deterministic
    and requires no simulation bake or external frame handler. The same input
    mesh holds the template petal and the isolated points to scatter it on.
    """
    if count <= 0:
        return None
    width, length, height = size
    if min(size) <= 0:
        raise ValueError('fall() needs positive dimensions')
    rand = Random(5927 + round(93*loc[0]) + round(31*loc[1])).uniform
    petal = _ColorMesh()
    _petal(petal, 0, 1, .165, 1, 1.21, True)
    points = [(rand(-.5,.5)*width-.71,rand(-.5,.5)*length-.445,0.) for _ in range(count)]
    mesh = bpy.data.meshes.new('飞花 · 风场与原瓣')
    mesh.from_pydata(petal.v+points, [], petal.f)
    mesh.polygons.foreach_set('use_smooth', [True]*len(petal.f))
    colors = mesh.color_attributes.new('春色', 'BYTE_COLOR', 'POINT')
    for v, rgb in zip(colors.data,petal.rgb):
        v.color = (*rgb,1)
    mesh.update()
    obj = _link(mesh,_silk(),bpy.context.scene.collection)
    obj.location = loc
    nt = bpy.data.node_groups.new('飞花 · 溪风', 'GeometryNodeTree')
    nt.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    nt.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    mod = obj.modifiers.new(name='落英缤纷',type='NODES')
    mod.node_group = nt

    def node(type_id, x, y, label=''):
        n = nt.nodes.new(type_id)
        n.location = x,y
        n.label = label
        return n

    def feed(dest, source):
        if isinstance(source,bpy.types.NodeSocket):
            nt.links.new(source,dest)
        else:
            dest.default_value = source

    def scalar(op, a, b, x, y, label=''):
        n = node('ShaderNodeMath',x,y,label)
        n.operation = op
        feed(n.inputs[0],a)
        if b is not None:
            feed(n.inputs[1],b)
        return n.outputs[0]

    def xyz(x,y,z,xpos,ypos):
        n = node('ShaderNodeCombineXYZ',xpos,ypos)
        for i,value in enumerate((x,y,z)):
            feed(n.inputs[i],value)
        return n.outputs[0]

    def attribute(name, values, y):
        a = mesh.attributes.new(name,'FLOAT','POINT')
        a.data.foreach_set('value',[0.]*len(petal.v)+values)
        field = node('GeometryNodeInputNamedAttribute',-1900,y)
        field.data_type = 'FLOAT'
        field.inputs['Name'].default_value = name
        return field.outputs['Attribute']

    index = node('GeometryNodeInputIndex',-750,650)
    select = scalar('GREATER_THAN',index.outputs[0],len(petal.v)-.5,-530,660,'散点')
    source = node('NodeGroupInput',-560,800)
    split = node('GeometryNodeSeparateGeometry',-290,810)
    feed(split.inputs['Geometry'],source.outputs[0])
    feed(split.inputs['Selection'],select)
    clock = node('GeometryNodeInputSceneTime',-1910,320).outputs['Seconds']
    phase = attribute('花期',[rand(0,1) for _ in points],570)
    rate = attribute('沉降',[rand(.47,.91)/height for _ in points],100)
    angle = attribute('初相',[rand(0,tau) for _ in points],-175)
    omega = attribute('旋速',[rand(-5.2,5.2) for _ in points],-440)
    size = attribute('瓣长',[rand(.021,.043) for _ in points],-710)
    advance = scalar('MULTIPLY',clock,rate,-1660,470)
    age = scalar('ADD',phase,advance,-1470,470)
    t = scalar('FRACT',age,None,-1270,470,'降落周期')
    remaining = scalar('SUBTRACT',1,t,-1060,470)
    z = scalar('MULTIPLY',height,remaining,-780,460,'高度')
    # Shared gusts travel along the river. Individual petals tumble out of phase.
    position = node('GeometryNodeInputPosition',-1900,-1040)
    sep = node('ShaderNodeSeparateXYZ',-1680,-1040)
    feed(sep.inputs[0],position.outputs[0])
    delay = scalar('MULTIPLY',sep.outputs['Y'],.255,-1460,-1020)
    wind = scalar('MULTIPLY',clock,1.3,-1660,-755)
    wave = scalar('ADD',wind,delay,-1220,-930)
    gust = scalar('SINE',wave,None,-1010,-930,'溪风')
    spin = scalar('MULTIPLY',clock,omega,-1630,-300)
    tilt = scalar('ADD',angle,spin,-1410,-310)
    flutter = scalar('SINE',tilt,None,-1190,-300,'翻转')
    sway = scalar('MULTIPLY',flutter,.119,-980,-300)
    side = scalar('ADD',gust,sway,-740,-225)
    dx = scalar('MULTIPLY',t,1.42,-980,110)
    x = scalar('ADD',side,dx,-475,110,'顺风')
    y = scalar('MULTIPLY',t,.89,-475,-105)
    offset = xyz(x,y,z,-231,192)
    move = node('GeometryNodeSetPosition',60,744)
    feed(move.inputs['Geometry'],split.outputs['Selection'])
    feed(move.inputs['Offset'],offset)
    # Scale down over the final few centimetres so the loop never teleports.
    edge = scalar('MINIMUM',t,remaining,-750,-540)
    fade = scalar('MULTIPLY',edge,32.,-505,-540,'入水')
    fade.node.use_clamp = True
    scale = scalar('MULTIPLY',size,fade,-255,-540)
    rotation = node('FunctionNodeEulerToRotation',43,-176)
    feed(rotation.inputs[0],xyz(flutter,tilt,wave,-222,-177))
    scatter = node('GeometryNodeInstanceOnPoints',348,553)
    feed(scatter.inputs['Points'],move.outputs[0])
    feed(scatter.inputs['Instance'],split.outputs['Inverted'])
    feed(scatter.inputs['Rotation'],rotation.outputs[0])
    feed(scatter.inputs['Scale'],scale)
    output = node('NodeGroupOutput',640,570)
    feed(output.inputs[0],scatter.outputs[0])
    return obj

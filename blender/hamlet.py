"""桃源的民居、篱笆、井与酒食。Coordinates are metres, Z up and doors face -Y.

Each house is a linked collection of meshes so timber, earthen walls, roofs
and utensils remain editable. All UV textures come from the project's CC0
Poly Haven directory. There are no operators or context changes on import.
"""
from math import sin, cos, pi, ceil, sqrt, tau, exp
from pathlib import Path
from random import Random

import bpy
import numpy as np
from mathutils.noise import noise
from mathutils import Vector, Euler

ASSETS = Path(__file__).resolve().parents[1] / 'assets-src' / 'polyhaven'
# Linear colour. For photographic materials this multiplies the base colour.
PALETTE = {
    '梁木': ((.79,.63,.50), .71, 'weathered_planks'),
    '朽木': ((1.24,1.16,1.0), .76, 'weathered_planks'),
    '榆木': ((.53,.36,.23), .65, 'brown_planks_09'),
    '木胎': ((.92,.68,.47), .72, 'brown_planks_09'),
    '杉皮': ((.68,.66,.56), .84, 'pine_bark'),
    '苔石': ((1.,.94,.9), .78, 'mossy_rock'),
    '苔石井栏': ((1.07,1.24,1.38), .88, 'lichen_rock'),
    '砂石': ((.31,.27,.215), .88),
    '旧石': ((.205,.19,.15), .84),
    '黄泥': ((.56,.363,.192), .95),
    '白灰': ((.75,.662,.492), .95),
    '土坯': ((.39,.218,.115), .96),
    '茅草': ((.83,.72,.59), .88, 'reed_roof_04'),
    '芦秆': ((.34,.215,.10), .84),
    '陈草': ((.162,.095,.053), .86),
    '稻草': ((.49,.312,.135), .82),
    '旧竹': ((.235,.155,.07), .63),
    '箍绳': ((.14,.078,.041), .86),
    '灰瓦': ((.076,.071,.059), .78),
    '青瓦': ((.105,.111,.107), .72),
    '瓦当': ((.062,.058,.053), .75),
    '陶土': ((.246,.077,.029), .64),
    '陶釉': ((.10,.043,.019), .29),
    '黑陶': ((.042,.026,.017), .43),
    '青瓷': ((.154,.213,.151), .21),
    '浅青釉': ((.285,.346,.228), .26),
    '黑灰': ((.031,.022,.013), .92),
    '火泥': ((.226,.105,.048), .96),
    '余烬': ((.39,.052,.009), .64),
    '酒': ((.17,.065,.013), .135),
    '水面': ((.008,.018,.015), .08),
    '漆': ((.074,.012,.005), .31),
    '朱漆': ((.249,.026,.007), .33),
    '铜': ((.143,.076,.027), .38),
    '铁': ((.051,.042,.032), .64),
    '麻布': ((.504,.366,.219), .9),
    '靛蓝': ((.042,.094,.125), .9),
    '黍饭': ((.631,.494,.288), .68),
    '熟肉': ((.49,.218,.083), .36),
    '酱汁': ((.128,.041,.009), .19),
    '冬葵': ((.05,.123,.019), .47),
    '蔬芽': ((.137,.194,.036), .5),
    '青梅': ((.321,.295,.037), .39),
    '春笋': ((.685,.426,.186), .48),
    '灯纱': ((.41,.181,.057), .81),
    '切肉': ((.66,.409,.233), .47),
    '鸡皮': ((.447,.145,.036), .32),
    '鸡皮焦边': ((.237,.064,.014), .39),
    '禽骨': ((.536,.341,.176), .61),
    '姜丝': ((.78,.52,.17), .58),
    '葱白': ((.543,.583,.259), .47),
    '葱叶': ((.054,.147,.021), .42),
    '苔斑': ((.103,.102,.026), .93),
    '谷粒': ((.764,.618,.34), .56),
    '釉斑': ((.062,.046,.013), .38),
    '釉下纹': ((.074,.121,.082), .37),
    '内墙': ((.093,.054,.032), .95),
    '绢帛': ((.587,.424,.202), .86),
    '青墨': ((.043,.142,.108), .88),
    '浅墨': ((.148,.109,.062), .88),
    '墨': ((.024,.014,.009), .74),
    '青铜锈': ((.037,.098,.069), .68),
    '熟铜': ((.439,.247,.09), .29),
}


# A float vertex attribute preserves broad wear, kiln staining and skin
# pigmentation across both the native shader and the external film renderer.
TINTED = {'铜','熟铜','鸡皮','鸡皮焦边','切肉','禽骨','熟肉','灯纱','土坯','黄泥','白灰',
          '芦秆','麻布','绢帛','青墨','墨','漆','朱漆','黑陶','陶土','青瓷','浅青釉','陶釉',
          '茅草','谷粒','黍饭','冬葵','蔬芽','春笋','青梅','酱汁','陈草','灰瓦','青瓦',
          '瓦当','火泥','黑灰','苔石','苔石井栏','旧石','砂石','木胎','杉皮','榆木','朽木',
          '箍绳','旧竹','靛蓝'}


def material(key):
    name = '桃源·' + key
    if existing := bpy.data.materials.get(name):
        return existing
    swatch, rough, *asset = PALETTE[key]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*swatch, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes.get('Principled BSDF')
    shader.location = (70,240)
    shader.inputs['Roughness'].default_value = rough
    base = shader.inputs['Base Color']
    base.default_value = (*swatch,1.)
    if key in ('铜','熟铜','铁'):
        shader.inputs['Metallic'].default_value = .72
    if key == '灯纱':
        shader.inputs['Emission Color'].default_value = (1.,.379,.095,1.)
        shader.inputs['Emission Strength'].default_value = .78
    if key == '余烬':
        shader.inputs['Emission Color'].default_value = (1.,.113,.017,1.)
        energy = shader.inputs['Emission Strength']
        for f in range(1,5960,11):
            energy.default_value = 4.8+1.7*sin(.261*f)+1.1*cos(f*.17)
            energy.keyframe_insert('default_value',frame=f)
    if asset:
        def image(suffix, y):
            tex = nodes.new('ShaderNodeTexImage')
            tex.location = (-620,y)
            path = ASSETS / asset[0] / f'{asset[0]}_{suffix}_1k.jpg'
            tex.image = bpy.data.images.load(str(path), check_existing=True)
            if suffix != 'diff':
                tex.image.colorspace_settings.name = 'Non-Color'
            return tex.outputs['Color']
        diff = image('diff',250)
        normal = nodes.new('ShaderNodeNormalMap')
        normal.location = (-223,-60)
        normal.inputs['Strength'].default_value = .86 if key == '茅草' else .62
        link(image('nor_gl',-55),normal.inputs['Color'])
        link(normal.outputs['Normal'],shader.inputs['Normal'])
        tint = nodes.new('ShaderNodeMixRGB')
        tint.location = (-235,250)
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1.
        tint.inputs[2].default_value = (*swatch,1.)
        link(diff,tint.inputs[1])
        link(tint.outputs[0],base)
    elif key not in ('灯纱','酒','水面'):
        wall = key in ('砂石','旧石','黄泥','土坯','白灰','青瓦','灰瓦','瓦当')
        noise = nodes.new('ShaderNodeTexNoise')
        noise.location = (-645,255)
        noise.inputs['Scale'].default_value = 3.5 if wall else 18.
        noise.inputs['Detail'].default_value = 6.
        noise.inputs['Roughness'].default_value = .78
        coords = nodes.new('ShaderNodeTexCoord')
        coords.location = (-885,265)
        link(coords.outputs['Object'], noise.inputs['Vector'])
        ramp = nodes.new('ShaderNodeValToRGB')
        ramp.location = (-318,255)
        for stop, pos, mul in zip(ramp.color_ramp.elements,(.255,.72),(.35,1.21)):
            stop.position = pos
            stop.color = tuple(v*mul for v in swatch) + (1.,)
        link(noise.outputs['Fac'],ramp.inputs['Fac'])
        link(ramp.outputs[0],base)
        bump = nodes.new('ShaderNodeBump')
        bump.location = (-232,-57)
        bump.inputs['Strength'].default_value = .38 if wall else .27
        bump.inputs['Distance'].default_value = .048 if wall else .0035
        link(noise.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs['Normal'],shader.inputs['Normal'])
    if key in TINTED:
        color = nodes.new('ShaderNodeVertexColor')
        color.layer_name = '火候与磨痕'
        color.location = (-210,517)
        tint = nodes.new('ShaderNodeMixRGB')
        tint.location = (31,388)
        shader.location = (292,240)
        nodes.get('Material Output').location = (659,230)
        tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1.
        if base.links:
            link(base.links[0].from_socket,tint.inputs[1])
        else:
            tint.inputs[1].default_value = base.default_value
        link(color.outputs['Color'],tint.inputs[2])
        link(tint.outputs[0],base)
        if key == '灯纱':
            emission = nodes.new('ShaderNodeMixRGB')
            emission.blend_type = 'MULTIPLY'
            emission.location = (18,724)
            emission.inputs[0].default_value = 1.
            emission.inputs[1].default_value = shader.inputs['Emission Color'].default_value
            link(color.outputs['Color'],emission.inputs[2])
            link(emission.outputs[0],shader.inputs['Emission Color'])
    return mat


def _basis(direction):
    z = Vector(direction).normalized()
    x = Vector((0,0,1) if abs(z.z)<.95 else (0,1,0)).cross(z).normalized()
    return x, z.cross(x), z


class Part:
    """Accumulate many disconnected pieces into one UV-mapped mesh."""
    def __init__(self, seed):
        self.rand = Random(seed)
        self.verts, self.faces, self.uvs = [], [], []
        self.keys, self.slots, self.smooth = {}, [], []
        self.tints = {}

    def dye(self, index, colour):
        if isinstance(colour,(int,float)):
            colour = (colour,)*3
        self.tints[index] = colour

    def stain(self, start, colour):
        for i in range(start,len(self.verts)):
            self.dye(i,colour)

    def loop(self, points):
        start = len(self.verts)
        self.verts.extend(points)
        return tuple(range(start,len(self.verts)))

    def face(self, ids, key, uv=None, smooth=False):
        self.faces.append(ids)
        self.slots.append(self.keys.setdefault(key,len(self.keys)))
        self.smooth.append(smooth)
        if uv is None:
            uv = ((0.,0.),) * len(ids)
        for u, v in uv:
            self.uvs.extend((v, -u) if key in ('榆木','木胎') else (u,v))

    def join(self, a, b, key, v0=0, v1=1, u0=0, step=.1, smooth=False):
        for i in range(len(a)):
            j = (i+1)%len(a)
            l,r = u0+i*step, u0+(i+1)*step
            self.face((a[i],a[j],b[j],b[i]),key,((l,v0),(r,v0),(r,v1),(l,v1)),smooth)

    def beam(self, a, b, w, d, key='梁木', bevel=.009, roll=0):
        """Rectangular spar, chamfered along the grain."""
        x,y,z = _basis(Vector(b)-Vector(a))
        if roll:
            x,y = x*cos(roll)+y*sin(roll), y*cos(roll)-x*sin(roll)
        w,d = w*.5,d*.5
        e = min(w*.33,d*.33,bevel)
        if e:
            contour = [(-w+e,-d),(w-e,-d),(w,-d+e),(w,d-e),(w-e,d),(-w+e,d),(-w,d-e),(-w,-d+e)]
        else:
            contour = [(-w,-d),(w,-d),(w,d),(-w,d)]
        uv = [(s*.5+.5,t*.5+.5) for s,t in contour]
        ends = [self.loop(Vector(pt)+x*s+y*t for s,t in contour) for pt in (a,b)]
        self.face(ends[0][::-1],key,uv[::-1])
        self.face(ends[1],key,uv)
        v = self.rand.random()
        u = self.rand.random()
        for i in range(len(contour)):
            j = (i+1)%len(contour)
            u1 = u+(self.verts[ends[0][i]]-self.verts[ends[0][j]]).length*.5
            v1 = v+(Vector(a)-Vector(b)).length*.5
            self.face((ends[0][i],ends[0][j],ends[1][j],ends[1][i]),key,((u,v),(u1,v),(u1,v1),(u,v1)))
            u = u1

    def box(self, p, dim, key='梁木', bevel=.008):
        x,y,z = p
        w,d,h = dim
        if h >= w and h >= d:
            self.beam((x,y,z-h/2),(x,y,z+h/2),w,d,key,bevel)
        elif w>=d:
            self.beam((x-w/2,y,z),(x+w/2,y,z),d,h,key,bevel)
        else:
            self.beam((x,y-d/2,z),(x,y+d/2,z),w,h,key,bevel)

    def rod(self, a, b, r, key='梁木', top=None, n=9, cap=None, smooth=True):
        x,y,z = _basis(Vector(b)-Vector(a))
        if top is None:
            top = r
        ring = [x*cos(tau*i/n)+y*sin(tau*i/n) for i in range(n)]
        aa = self.loop(Vector(a)+d*r for d in ring)
        bb = self.loop(Vector(b)+d*top for d in ring)
        v = self.rand.random()
        self.join(aa,bb,key,v,v+(Vector(a)-Vector(b)).length*.51,self.rand.random(),r*pi/n,smooth)
        uv = [(.5+r*cos(tau*i/n),.5+r*sin(tau*i/n)) for i in range(n)]
        self.face(aa[::-1],cap or key,uv[::-1])
        self.face(bb,cap or key,uv)

    def lathe(self, p, profile, key, scale=1., n=24, rot=None):
        """Sweep an ordered list of (radius, height) pairs."""
        x,y,z = p
        origin = Vector(p)
        prev = None
        thrown = key in ('铜','陶土','黑陶','青瓷','浅青釉','陶釉','漆','朱漆')
        for r, h in profile:
            ring = [(scale*max(r,.0002)*cos(tau*i/n),scale*max(r,.0002)*sin(tau*i/n),scale*h) for i in range(n)]
            cur = self.loop((origin + rot @ Vector(point) if rot else (point[0]+x,point[1]+y,point[2]+z)) for point in ring)
            if thrown:
                # Fingertip throwing on a wheel leaves a slight wobble, tool
                # lines, and a denser glaze at the bottom of each curve.
                for j,k in enumerate(cur):
                    a = tau*j/n
                    u = self.verts[k]
                    mark = noise(Vector(u)*62)
                    line = sin(h*453+sin(a*3+x)+y)
                    uneven = scale*r*(.004*sin(3*a+y*.41)+.008*mark+.0012*line)
                    self.verts[k] = (u[0]+uneven*cos(a),u[1]+uneven*sin(a),u[2]+.003*r*sin(a*2+55*h))
                    if key=='铜':
                        patina = max(.0,min(1.,(mark+.082)*2.46))
                        bright = .65+.19*line+.57*sin(58*h)**2
                        self.dye(k,(bright*(1-patina*.84),bright*(1-patina*.26),bright*(1+patina*.82)))
                    else:
                        shade = (.97+.24*mark+.05*line) * (.71 if h<=.01 else 1)
                        self.dye(k,(shade*(1-.091*mark),shade,shade*(1+.14*mark)))
            if prev is not None:
                self.join(prev,cur,key,last*scale,h*scale,0,r*tau*scale/n,True)
            prev,last = cur,h

    def oval(self,p,radii,key,rot=(0,0,0),n=10):
        rx,ry,rz = radii
        matrix = Euler(rot).to_matrix()
        origin = Vector(p)
        prev = None
        ns = n//2
        for j in range(ns+1):
            t = (j/ns-.5)*(pi-.02)
            cur = self.loop(origin + matrix @ Vector((rx*cos(t)*cos(tau*i/n),ry*cos(t)*sin(tau*i/n),rz*sin(t))) for i in range(n))
            if prev is not None:
                self.join(prev,cur,key,smooth=True)
            prev = cur

    def mesh(self, name, coll=None, loc=(0,0,0), yaw=0):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        for key in self.keys:
            me.materials.append(material(key))
        me.polygons.foreach_set('material_index', self.slots)
        me.polygons.foreach_set('use_smooth', self.smooth)
        if any(key in self.keys for key,val in PALETTE.items() if len(val)>2):
            me.uv_layers.new(name='木石纹理').data.foreach_set('uv',self.uvs)
        if TINTED.intersection(self.keys):
            attr = me.color_attributes.new(name='火候与磨痕',type='FLOAT_COLOR',domain='POINT')
            rgba = np.ones((len(me.vertices),4),dtype=np.float32)
            if self.tints:
                rgba[list(self.tints),:3] = list(self.tints.values())
            attr.data.foreach_set('color',rgba.ravel())
        me.update()
        ob = bpy.data.objects.new(name, me)
        (coll or bpy.context.collection).objects.link(ob)
        ob.location = loc
        ob.rotation_euler.z = yaw
        return ob


def _instance(name, create, loc, yaw):
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
        create(coll)
    ob = bpy.data.objects.new(name,None)
    ob.instance_type = 'COLLECTION'
    ob.instance_collection = coll
    ob.location = loc
    ob.rotation_euler.z = yaw
    ob.empty_display_size = .32
    bpy.context.collection.objects.link(ob)
    return ob


def _pot(part,p,s,key='陶釉',cover=False):
    x,y,z = p
    part.lathe(p,[(0,.016),(.135,0),(.158,.003),(.162,.027),(.157,.042),(.221,.16),
                  (.25,.27),(.252,.343),(.221,.413),(.153,.465),(.127,.48),(.128,.514),
                  (.148,.526),(.146,.545),(.122,.55),(.108,.522),(.11,.489),(.115,.464),
                  (.21,.393),(.231,.315),(.222,.234),(.142,.053),(0,.049)],key,s,n=32)
    for h,r in [(.344,.25),(.36,.246),(.379,.237)]:
        part.lathe(p,[(r-.01,h-.007),(r+.004,h-.004),(r+.004,h+.003),(r-.008,h+.006)],key,s)
    if cover:
        part.rod((x,y,z+.55*s),(x,y,z+.566*s),.164*s,'木胎',n=20)
        part.box((x,y,z+.583*s),(.215*s,.049*s,.036*s),'榆木')


def _basket(part,p,scale):
    x,y,z = p
    rng = part.rand
    # Narrow raised ribs interrupt the rush coils.
    part.rod((x,y,z),(x,y,z+.22*scale),.132*scale,'旧竹',top=.211*scale,n=20)
    for i in range(19):
        h = i*.0117
        r = .135 + h*.352
        part.lathe(p,[(r-.01,h-.006),(r+.003,h-.004),(r+.003,h+.004),(r-.002,h+.006)], rng.choice(['芦秆','旧竹','稻草']),scale,n=20)
    for i in range(20):
        a = tau*i/20
        part.rod((x+.133*cos(a)*scale,y+.133*sin(a)*scale,z),(x+.216*cos(a)*scale,y+.216*sin(a)*scale,z+.231*scale),.005*scale,'芦秆',n=5)
    part.lathe(p,[(.207,.216),(.226,.223),(.225,.235),(.211,.244),(.199,.229),(.207,.216)],'芦秆',scale)
    part.rod((x,y,z+.22*scale),(x,y,z+.221*scale),.202*scale,'陈草',n=24)
    for _ in range(25):
        t = rng.random()*tau
        d = .142*sqrt(rng.random())*scale
        part.oval((x+d*cos(t),y+d*sin(t),z+.247*scale-d*.21),(.043*scale,.039*scale,.038*scale),rng.choice(('青梅','春笋')),n=8)


def _sash(m,x,y,z,w,h):
    # Two timber casements. Shallow rebates catch light at a grazing angle.
    for s in (-1,1):
        m.box((x+s*(w/2+.039),y,z),(.086,.19,h+.19))
        m.box((x,y-.02,z+s*(h/2+.04)),(w+.27,.21,.088))
        m.box((x,y-.07,z+s*(h/2-.015)),(w+.06,.061,.022),'朽木')
    m.box((x,y-.03,z-h/2-.059),(w+.309,.307,.042),'朽木')
    m.box((x,y-.048,z),(.049,.136,h),'梁木')
    if w<.95 or h<.53:
        k = max(3,round(w/.114))
        for i in range(1,k):
            m.box((x+w*(i/k-.5),y,z),(.025,.053,h),'朽木',.003)
        m.box((x,y-.036,z+h*.233),(w,.067,.039),'榆木')
        return
    # A row of crossed muntins above each straight lower panel.
    top = z+h/2-.04
    transom = top-.214
    sill = z-h/2+.029
    for s in (-1,1):
        half = w/2-.066
        cx = x+s*w*.25
        for a in (-1,1):
            m.box((cx+a*half/2,y,z),(.039,.085,h),'梁木',.003)
        for height in (top,transom,sill,sill+.124):
            m.box((cx,y-.009,height),(half+.033,.086,.036),'朽木',.005)
        subdivisions = max(3,round(half/.156))
        for i in range(subdivisions):
            a = cx+half*(i/subdivisions-.5)
            b = a+half/subdivisions
            if i:
                m.box((a,y+.011,(sill+transom)*.5),(.028,.048,transom-sill),'朽木',.003)
            for j in (-1,1):
                m.beam((a,y-.024*j,top if j==1 else transom),
                       (b,y-.024*j,transom if j==1 else top),.021,.023,'朽木',.002)
        # Dropped reed curtain, lifted to unequal heights.
        n = m.rand.randint(12,24)
        for j in range(n):
            height = top-.019*j
            m.rod((cx-half*.5,y+.119,height),(cx+half*.5,y+.119,height-.013),.0091,
                  m.rand.choice(('芦秆','旧竹','陈草')),n=5)
        for d in (-.37,.37):
            q = cx+half*d
            m.rod((q,y+.11,top),(q,y+.09,top-.019*n),.0052,'箍绳',n=4)


def _lantern(p, x, y, z, size, hanging, court=False):
    """Fine ribs, an inset glowing gauze skin and turned end caps.
    z is the bottom of the basket and hanging is the suspension point."""
    r = size*(.282 if court else .353)
    n = 10 if court else 8
    def pos(u,a,b=1.):
        radius = r*(.862+.146*sin(pi*u))*b
        return x+radius*cos(a),y+radius*sin(a),z+u*size
    prev = None
    for i in range(11):
        t = i/10
        cur = p.loop(pos(t,tau*j/(2*n),.957) for j in range(2*n))
        for j,v in enumerate(cur):
            v0 = .181+1.25*exp(-((t-.422)/.288)**2)
            intensity = v0*(.679 if j%2==0 else 1.)
            p.dye(v,(intensity,intensity*(.71+.28*v0),intensity*.88))
        if prev:
            p.join(prev,cur,'灯纱',smooth=True)
        prev = cur
    for j in range(n):
        a = tau*j/n
        for k in range(5):
            p.rod(pos(k/5,a),pos((k+1)/5,a),size*.016,'漆' if court else '梁木',n=6)
    for t in (.04,.122,.842,.919):
        for j in range(n):
            p.rod(pos(t,tau*j/n,1.05),pos(t,tau*(j+1)/n,1.05),size*.009,'榆木',n=5)
    for sign in (-1,1):
        h = z+(.99 if sign>0 else .006)*size
        p.rod((x,y,h-.036*size),(x,y,h+.036*size),r*.998,'漆' if court else '榆木',n=n)
        p.rod((x,y,h+.026*size),(x,y,h+.041*size),r*.982,'铜',n=n)
        p.rod((x,y,h+.039*size*sign),(x,y,h+.086*size*sign),r*.717,'梁木',n=n)
        p.rod((x+sign*.62*r,y,z+size*1.036),(x,y,z+size*1.279),.0045,'箍绳',n=5)
    p.rod((x,y,z+size*1.262),(x,y,hanging),.006,'箍绳',n=5)
    if court:
        p.oval((x,y,z-.057),(.026,.026,.033),'铜')
        for j in range(12):
            a = tau*j/12
            p.rod((x,y,z-.079),(x+.017*cos(a),y+.017*sin(a),z-.182+.018*sin(7*a)),
                  .0031,'朱漆',.0011,n=4)


def _living_room(coll,w,v):
    m = Part(2068+v)
    # A dark rear partition, mats, a low platform and jars on open shelves
    # continue behind the open door. No daylight shining through an empty box.
    for sign in (-1,1):
        m.box((sign*(w-.499)*.5,.211,1.49),(.098,3.21,2.52),'内墙')
    m.box((0,1.886,1.329),(2*w-.41,.079,2.14),'内墙')
    for z in (.378,.781,1.287,1.718):
        m.box((0,1.628,z),(w+.18,.423,.084),'朽木')
    for i in (-1,0,1):
        m.box(((w*.5-.03)*i,1.607,1.12),(.092,.382,1.651),'梁木')
    for i in (0,2,3,4,7,8,10,11,13,14):
        x,y = -.92+(i%6)*.389+m.rand.uniform(-.05,.051),1.573
        _pot(m,(x,y,(.415,.819,1.328)[i//6]),m.rand.uniform(.384,.664),
             m.rand.choice(('黑陶','陶土','陶釉')),i%3==0)
    for i in range(3):
        m.box((.671,1.581,1.374+i*.079),(.767-i*.059,.339,.076),
              '麻布' if i!=1 else '靛蓝')
    m.box((-.4,.36,.399),(1.472,.646,.101),'朽木')
    for x in (-.972,.187):
        m.box((x,.36,.331),(.103,.578,.158),'梁木')
    for j in range(22):
        m.box((-.404,.068+j*.027,.459),(1.391,.026,.021),'旧竹')
    for side in (-1,1):
        cx = side*((w-.12)+1.035)/2
        m.box((cx,.211,1.494),(1.917,.108,2.482),'内墙')
        m.box((cx,-.108,1.108),(1.841,.617,.06),'朽木')
        _pot(m,(cx-.173,-.19,1.138),1.,'陶釉',True)
        _pot(m,(cx+.387,-.185,1.138),.736,'陶土')
    m.mesh('里间 · 竹榻与陶器架',coll)


def _walls(coll,W,h,variant):
    part = Part(302+variant)
    rng = part.rand
    # Stone footing continued underneath the earth so the house tolerates slopes.
    part.box((0,-.12,-.18),(W*2+.26,5.16,.837),'旧石')
    for i in range(2):
        for side in (-1,1):
            for axis, span in enumerate((2*W+.37,5.31)):
                pos = -span/2
                while pos<span/2:
                    width = min(rng.uniform(.28,.68),span/2-pos)
                    c = pos+width/2
                    a = rng.uniform(-.022,.022)
                    z = -.104+i*.218+rng.uniform(-.011,.011)
                    point = (c,-.12+side*(2.551+a),z) if axis==0 else (side*(W+.05+a),c-.12,z)
                    dims = (width+.009,.243,.237) if axis==0 else (.254,width+.009,.237)
                    part.box(point,dims,rng.choice(('砂石','旧石','苔石')),rng.uniform(.022,.044))
                    pos += width
    for i in range(5):
        part.box((0,-2.704+i*.228,.231),(W*2+.22,.221,.078),'朽木')
    for step in range(2):
        part.box((0,-3.231+step*.293,-.094+step*.079),(1.85-step*.19,.367,.384+step*.036),'砂石',.039)
    # Broken, mossier edges and a scuffed pale strip on each step.
    for j,(x,y,z) in enumerate(part.verts):
        if y < -2.851 or abs(x) > W+.111:
            part.verts[j] = (x+rng.uniform(-.009,.009),y+rng.uniform(-.008,.008),
                             z+rng.uniform(-.006,.006))
    part.mesh('毛石基脚与踏步',coll)

    m = Part(108+variant)
    mud = ('黄泥','白灰','土坯','黄泥')[variant]
    z0 = .27
    edge = W-.12
    win = min(1.64,edge-1.46)
    gap = .773
    # True recessed windows and open door with dark interior.
    m.box((0,.409,.221),(2*W,4.17,.098),'土坯')
    for side in (-1,1):
        m.box((side*(W+.464)/2,2.345,(h+z0)*.5),(W-.464,.275,h-z0),mud)
        m.box((side*1.319,2.46,(h+z0)*.5),(.17,.205,h-z0))
    m.box((0,2.345,1.031),(.934,.275,1.523),mud)
    m.box((0,2.345,(h+2.226)*.5),(.934,.275,h-2.226),mud)
    m.box((0,2.457,.484),(2*W,.133,.121))
    m.box((0,2.457,h-.183),(2*W,.133,.169))
    _sash(m,0,2.467,2.009,.918,.444)
    front = -1.535
    for sign in (-1,1):
        cx = sign*(edge+1.035)/2
        m.box((sign*(W-.131),.375,(h+z0)*.5),(.266,4.128,h-z0),mud)
        m.box((sign*(edge+gap)/2,front,.71),(edge-gap,.236,.887),mud)
        for end in (gap,edge):
            center = (end+abs(cx)+(win/2 if end==edge else -win/2))/2
            m.box((sign*center,front,1.68),(abs(center-end)*2,.236,1.064),mud)
        _sash(m,cx,-1.651,1.68,win,1.073)
        # Door leaf swings inward from its actual hinge.
        angle = (1.16,.96,.0,.4)[variant] * (1. if sign>0 else 1.23)
        dx,dy = -sign*cos(angle),sin(angle)
        def panel(u,v,z):
            return (sign*gap+dx*u+dy*sign*v,-1.616+dy*u+cos(angle)*v,z)
        for i in range(5):
            m.beam(panel((i+.5)*.153,0,.322),panel((i+.5)*.153,0,2.24),.151,.069,'朽木',.005,-sign*angle)
        for z in (.568,1.211,2.03):
            m.beam(panel(.019,-.038,z),panel(.762,-.038,z),.056,.09,'梁木')
            for i in (.101,.676):
                m.oval(panel(i,-.072,z),(.016,.016,.016),'铁',n=8)
        m.oval(panel(.666,-.067,1.205),(.042,.042,.042),'铜')
        for x in (sign*edge,sign*1.069,sign*.789):
            m.box((x,-1.66,(h+z0)*.5),(.125,.144,h-z0))
        m.box((sign*edge,2.397,(h+z0)*.5),(.211,.24,h-z0))
        for y in (.0,1.73):
            m.box((sign*(W-.053),y,(h+z0)*.5),(.144,.156,h-z0))
        for z in (.43,2.252,h-.177):
            m.box((sign*(W-.104),.41,z),(.114,4.19,.112),'朽木')
    m.box((0,front,(2.205+h)/2),(W*2,.235,h-2.205),mud)
    for z in (.345,2.274,h-.203):
        m.box((0,-1.675,z),(W*2+.036,.148,.151))
    m.box((0,-1.68,2.354),(1.996,.215,.108))
    for sign in (-1,1):
        m.box((sign*.82,-1.678,1.298),(.129,.225,2.094))
        m.box((sign*(edge+gap)/2,-1.681,1.11),(edge-gap,.136,.096),'朽木')
    for j,(x,y,z) in enumerate(m.verts):
        # Deep eaves and the wet footing keep the plaster darker near its edges.
        shade = .79 + .204*noise(Vector((x,y,z))*1.49)
        shade *= .61+.39*min(1.,max(0.,(z-.27)*1.91))
        shade *= .58+.42*min(1.,max(0.,(h-z)*1.6))
        m.dye(j,shade)
    m.mesh('夯土、门扇与直棂窗',coll)
    _living_room(coll,W,variant)


def _tile_field(m,w,side,point):
    """Overlap concave pan tiles, then bridge their joints with half rounds."""
    r=Random(383+side)
    count=round(2*w/.204)
    dx=2*w/count
    eaves=[r.uniform(.984,1.014) for _ in range(count+1)]
    channels=[r.uniform(-.016,.016) for _ in range(count+1)]
    def axis(j,t):
        return -w+dx*j+channels[j]*t+.009*sin(5*t+j*.431)
    def section(j,key,start,end,round_tile):
        shade=r.uniform(.56,1.04)
        phase=r.uniform(-.0017,.0017)
        rad=r.uniform(.046,.058)
        # The lower edge of a tile sits on the tile below, leaving a narrow
        # lip that catches the light. Water darkens the troughs and drip line.
        for k,t in enumerate((start,end,end+.0007)):
            pts=[]
            if round_tile:
                for i in range(8):
                    a=i*pi/7
                    x=axis(j,t)-(rad+k*.0016)*cos(a)
                    h=.023+rad*sin(a)+phase+(.0,.009,.001)[k]
                    pts.append(point(side,x,t,h))
            else:
                for i in range(5):
                    u=i*.25
                    x=axis(j,t)*(1-u)+axis(j+1,t)*u
                    h=.002+.022*(2*u-1)**2+phase+(.0,.015,.001)[k]
                    pts.append(point(side,x,t,h))
            row=m.loop(pts)
            for i,(x,y,z) in enumerate(pts):
                stain=noise(Vector((x*.86,y*.91,side*2.3)))
                damp=max(0.,.32*stain+.36*sin(1.8*x+side+t)-.073)
                run=max(.0,t-.72)
                scale=shade*(.94+stain*.28-run*.77+r.uniform(-.076,.076))
                if not round_tile:scale*=.62+.12*abs(i-2)
                if k==2:scale*=.49
                m.dye(row[i],(scale*(1-.23*damp),scale*(1+.21*damp),scale*(1-.43*damp)))
            if k:
                for i in range(len(row)-1):
                    ids=(prev[i],prev[i+1],row[i+1],row[i])
                    m.face(ids if side>0 else ids[::-1],key,smooth=round_tile and k==1)
            prev=row

    for j in range(count+1):
        for typ in (False,True):
            if not typ and j==count:
                continue
            last=0.
            for k in range(12):
                end=eaves[j] if k==11 else (k+1+r.uniform(-.13,.13))/12
                key=r.choice(('青瓦','灰瓦','灰瓦','瓦当'))
                section(j,key,last,end+.003,typ)
                last=end
        t=eaves[j]
        base=len(m.verts)
        x=axis(j,t)
        m.rod(point(side,x,t,.029),point(side,x,t+.015,.029),.061,'瓦当',n=14)
        m.rod(point(side,x,t+.015,.029),point(side,x,t+.018,.029),.043,'灰瓦',n=14)
        m.rod(point(side,x,t+.018,.029),point(side,x,t+.019,.029),.014,'瓦当',n=10)
        m.stain(base,r.uniform(.54,1.09))


def _reed_cap(m,begin,end,radius,seed):
    """Lashed hip and ridge bundles with dry, broken outer reeds."""
    rng=Random(seed)
    right,up,axis=_basis(end-begin)
    n=13
    for i in range(4):
        center=begin.lerp(end,i/3)
        ring=m.loop(center+(right*cos(tau*j/n)+up*sin(tau*j/n))*radius*
                    (rng.uniform(.91,1.13)-.132*(i==1)) for j in range(n))
        for j in ring:m.dye(j,rng.uniform(.53,1.08))
        if i:m.join(prior,ring,'茅草',i*.13,(i+1)*.13,.1,.019,True)
        else:m.face(ring[::-1],'陈草')
        prior=ring
    m.face(ring,'陈草')
    for i in range(31):
        a=rng.uniform(-.2,pi+.23)
        d=right*cos(a)+up*sin(a)
        center=begin.lerp(end,rng.uniform(-.07,.42))
        p=center+d*radius*rng.uniform(.975,1.17)
        w=axis.cross(d)*rng.uniform(.003,.013)
        q=end+axis*rng.uniform(-.086,.112)+d*radius*rng.uniform(.93,1.26)
        m.face(m.loop((p-w,p+w,q)),rng.choice(('芦秆','陈草','陈草')))
    p=begin.lerp(end,.33)
    m.rod(p-axis*.012,p+axis*.012,radius*.978,'箍绳',n=n)


def _roof(coll,w,v):
    tiled = v==1
    eave = (2.74,2.97,2.67,2.77)[v]
    rise = (2.09,1.91,1.93,2.08)[v]
    hip = (1.57,0.,0.,1.17)[v]
    thick = .115 if tiled else .264
    depth = 3.38
    def span(t):
        return w-hip*(1-t)
    def roof(x,t):
        return eave + rise*(1-t)*(.694+.306*(1-t)) + (.183 if tiled else .114)*(abs(x)/span(t))**6 + .018*sin(3*x+v) + (.009 if tiled else .034)*sin(1.6*x-v+2*t)
    def point(side,x,t,h=0):
        return x, side*t*depth, roof(x,t)+h
    m = Part(801+v)
    # Tie beams, purlins and rafters support the roof and its projecting porch.
    postx = [-w+.744,-1.128,1.128,w-.744]
    for x in postx:
        height = roof(x,.742)-thick-.125
        m.lathe((x,-2.509,.27),[(.178,0),(.17,.08),(.131,.117),(.129,.149),(0,.149)],'砂石',n=12)
        m.rod((x,-2.509,.408),(x,-2.509,height),.117,'梁木',.098,n=14)
        m.box((x,-2.509,height-.034),(.32,.31,.119))
        m.box((x,-2.51,height+.043),(.447,.25,.074),'朽木')
        m.box((x,-.012,height-.16),(.197,5.431,.183))
        for sign in (-1,1):
            if abs(x+.537*sign) < w-.5:
                m.beam((x,-2.509,height-.47),(x+.537*sign,-2.509,height-.031),.126,.124,'朽木')
    for sign in (-1,1):
        for t in (.0,.268,.497,.741,.91):
            if t==0 and sign<0:
                continue
            for segment in range(8):
                a,b = ((j/4-1)*(span(t)-.135) for j in (segment,segment+1))
                m.rod(point(sign,a,t,-thick-.123),point(sign,b,t,-thick-.123),.104 if t<.86 else .067,'梁木',n=12,cap='榆木')
        count = round(2*w/.244)
        for j in range(count):
            x = (j+.5)*2*w/count-w
            m.beam(point(sign,x,.708,-thick-.02),point(sign,x,.994,-thick-.02),.069,.085,'朽木',.005)
        for end in (-1,1):
            for j in range(6):
                a,b = j/6,(j+1)/6
                m.beam(point(sign,end*(span(a)-.121),a,-thick-.036),point(sign,end*(span(b)-.121),b,-thick-.036),.119,.16)
    # Transoms beneath the gables. The hip intersections line up with the same roof function.
    for side in (-1,1):
        x = side*(w-.67)
        low = 2.67
        high = roof(x,0)-thick
        if hip:
            high = roof(x,(abs(x)-w+hip)/hip)-thick
        for i in range(28):
            y = -1.717+(i+.5)*.15
            h = min(high,roof(x,abs(y)/depth)-thick+.02)
            if h>low:
                m.box((x,y,(h+low)/2),(.105,.151,h-low),'朽木',.002)
        m.box((x,.31,2.765),(.161,4.57,.172))
        m.box((x,0,(low+high)/2),(.175,.147,high-low))
        for sign in (-1,1):
            m.beam((x,sign*1.605,2.76),(x,0,high-.064),.119,.118)
    m.mesh('檐柱、穿枋与椽',coll)
    m = Part(342+v)
    rng = m.rand
    main = '青瓦' if tiled else '茅草'
    for side in (-1,1):
        for hip_side in ((False,True) if hip else (False,)):
            def pt(u,t,h):
                if hip_side:
                    return side*span(t), u*depth*t, roof(span(t),t)+h
                return point(side,u*span(t),t,h)
            def row(t,h,n,ragged=0.):
                return m.loop(pt(j*2/n-1,t+rng.uniform(-ragged,ragged),h) for j in range(n+1))
            def strip(a,b,v0,v1,n,key):
                rev = (side<0) != hip_side
                for i in range(n):
                    ids = (a[i],a[i+1],b[i+1],b[i])
                    u,u1 = i*scale/n,(i+1)*scale/n
                    uv = ((u,v0),(u1,v0),(u1,v1),(u,v1))
                    m.face(ids[::-1] if rev else ids,key,uv[::-1] if rev else uv)
            scale = (depth if hip_side else w)/1.48
            n = 28 if tiled else 68
            for bottom in (True,False):
                last = None
                rows = 10 if bottom else 15
                for j in range(rows+1):
                    t = j/rows
                    cur = row(t,-thick if bottom else .0,n,.003 if not tiled else 0)
                    if last is not None:
                        if bottom:
                            strip(cur,last,.82-t*.81,.82-(t-1/rows)*.81,n,'朽木')
                        else:
                            strip(last,cur,.851-(t-1/rows)*.81,.851-t*.81,n,main)
                    last = cur
            strip(row(1.,.0,n),row(1.,-thick,n),.21,.01,n,main)
            if not tiled:
                # No continuous horizontal seams. Spread tied overlapping
                # bundles along the pitch, each with its own uneven lip.
                count=(29,31,24,27)[v] if not hip_side else 16
                courses=(6,6,5,7)[v]
                for j in range(courses):
                    for k in range(count):
                        u = -1+2*(k+rng.uniform(.29,.71))/count
                        delta = rng.uniform(1.02,1.76)/count
                        # Adjacent sheaves share a gentle sag, but their ends
                        # break at uneven lengths, particularly over the hips.
                        bend=.248*sin(5.8*u+v+side+.531*j)+.167*sin(14.2*u+j)+.084*cos(21*u-2.73*j)
                        t = (j+rng.uniform(.54,1.34)+bend)/courses
                        if j+1==courses:
                            t = rng.uniform(.994,1.029)+.022*bend
                        length = rng.uniform(1.02,1.62)/courses
                        # Unequal drying, cooler damp straw under the shaded eaves
                        # and an occasional replacement bundle in a paler tone.
                        wet=noise(Vector((2.35*u,1.88*t,v+side*.65)))+.24*sin(7*u+v-2.5*t)
                        shade=rng.uniform(.795,1.051)*(1+.39*wet-.139*t**3)
                        if -.58<u<-.17 and v==0 and .286<t<.51:shade*=1.21
                        off = rng.random()*.775
                        prev = None
                        lean = rng.uniform(-.026,.026)
                        for m0 in range(4):
                            verts = []
                            for a in range(6):
                                q = (a-2.5)/2.5
                                x = min(1,max(-1,u+delta*q+lean*(min(m0,2)-1)))
                                y = max(0,t-length*(1-.5*min(m0,2))+rng.uniform(-.009,.009))
                                h = (-.013,.009,.014,-.017)[m0]+.013*(1-abs(q))+rng.uniform(-.008,.009)
                                verts.append(pt(x,y,h))
                            cur = m.loop(verts)
                            for a,idx in enumerate(cur):
                                dye=shade*(.903+.13*sin(.622*a))*(.9,.99,1.,.72)[m0]
                                m.dye(idx,(dye,dye*(1-.085*wet),dye*(1-.133*wet)))
                            if prev:
                                for a in range(5):
                                    x0 = off+.029*a
                                    y0 = .824-.13*m0
                                    ids = (prev[a],prev[a+1],cur[a+1],cur[a])
                                    uv = ((x0,y0),(x0+.029,y0),(x0+.029,y0-.13),(x0,y0-.13))
                                    reverse = (side<0) != hip_side
                                    m.face(ids[::-1] if reverse else ids,main,uv[::-1] if reverse else uv,True)
                            prev = cur
                        # Straw tips at the overlap, in small coherent groups.
                        for _ in range(27 if side<0 else 13):
                            q = rng.uniform(-.92,.92)
                            x = u+q*delta+lean
                            h = .019+.009*(1-abs(q))
                            length = rng.uniform(.01,.098)
                            edge = rng.uniform(.00053,.00196)
                            m.face(m.loop((pt(x-edge,t-.051,h),pt(x+edge,t-.051,h),
                                           pt(x+lean*.26,t+length,h-.025))),
                                   rng.choice(('陈草','陈草','芦秆','稻草')))
                for j in range(1546 if not hip_side else 740):
                    u = rng.uniform(-1,1)
                    t = rng.uniform(.996,1.037)+.009*sin(25*u)
                    z = rng.uniform(-thick,.03)
                    s = rng.uniform(.0006,.0036)
                    m.face(m.loop([pt(u-s,.976,z+.005),pt(u+s,.976,z+.005),
                                   pt(u+rng.uniform(-.005,.005),t,z-rng.uniform(.03,.134))]),
                           rng.choice(('陈草','芦秆','芦秆','稻草')))
            else:
                _tile_field(m,w,side,point)
            if not hip:
                for end in (-1,1):
                    for k in range(12):
                        a,b = k/12,(k+1)/12
                        m.beam(pt(end,a,-thick/2),pt(end,b,-thick/2),.071,thick+.054,'瓦当' if tiled else '榆木')
            elif not hip_side:
                for end in (-1,1):
                    for k in range(6):
                        a,b = k/6,(k+1)/6
                        _reed_cap(m,Vector(pt(end,a,.015)),Vector(pt(end,b,.015)),.109,211*k+end*43+side)
    n = round((w-hip)*2/.43)
    ridge = '瓦当' if tiled else '陈草'
    for i in range(n):
        a,b = ((2*j/n-1)*(w-hip+.121) for j in (i,i+1))
        m.beam((a,0,roof(a,0)+.06),(b,0,roof(b,0)+.06),.322,.183,ridge,.03)
        if tiled:
            m.rod((a,0,roof(a,0)+.144),(b,0,roof(b,0)+.144),.098,'灰瓦',n=12)
        else:
            _reed_cap(m,Vector((a,0,roof(a,0)+.144)),Vector((b,0,roof(b,0)+.144)),.123,151*i+v)
        if not tiled:
            for s in (-1,1):
                m.rod((a,0,roof(a,0)+.252),point(s,a,.17,.013),.028,'箍绳')
    if not tiled:
        # Reeds compress under each bamboo stay. Weather and later repairs
        # have covered portions of the stay, especially towards the gables.
        ties=((.306,.744),(),(.547,),(.226,.52,.832))[v]
        for side in (-1,1):
            for index,level in enumerate(ties):
                phase=v*3.72+index*1.68+side
                def stake(u):
                    t=level+.014*sin(u*4.2+phase)+.006*cos(u*8.3-phase)
                    sink=.022*cos(u*8.1+phase)+.019*sin(17*u-phase)
                    return Vector(point(side,u*span(t),t,.012+sink))
                strands=round(span(level)*6)
                for j in range(strands):
                    a,b=(stake(2*k/strands-1) for k in (j,j+1))
                    m.rod(a,b,.0218,'旧竹',.024,n=7)
                    if j%3==1:
                        unit=(b-a).normalized()
                        for off in (-.009,0,.009):
                            m.rod(a+unit*off,a+unit*(off+.008),.0257,'箍绳',n=7)
    m.mesh('筒瓦与瓦当' if tiled else '芦苇苫顶与束脊',coll)


def _fuel(p,sign,v):
    """Cordwood lies across the porch, including split billets and dry kindling."""
    r=Random(9831+v)
    stacked=[]

    def limits(outline,x):
        cuts=[]
        for i,(u,z) in enumerate(outline):
            t,h=outline[i-1]
            if min(u,t)<=x<=max(u,t) and abs(t-u)>1e-7:
                cuts.append(z+(h-z)*(x-u)/(t-u))
        return (min(cuts),max(cuts)) if cuts else None

    def billet(x,y,rad,angle,split):
        axis=Vector((r.uniform(-.027,.032),r.uniform(.367,.494),r.uniform(-.017,.028)))
        # Leave a bark arc around full rounds. Cleft pieces expose a rough
        # planar face and the long grain on one side. Ends are cut obliquely.
        count=7 if split else 11
        span=r.uniform(2.55,4.23) if split else tau
        contour=[]
        for i in range(count):
            a=angle+span*i/(count-1 if split else count)
            contour.append(Vector((cos(a),r.uniform(-.107,.128),sin(a)))*r.uniform(.92,1.043))
        if split:
            contour.append((contour[0]+contour[-1])*.5+Vector((0,-.071,.082)))
            count+=1
        # Settle each irregular cross section onto those below. Sampling at
        # the combined corners finds the extremum on each linear edge.
        profile=[(x+q.x*rad,q.z*rad) for q in contour]
        z=.272-min(h for _,h in profile)
        for trail in stacked:
            if abs(trail[0][0]-x)>.246:continue
            for u,_ in trail+profile:
                l=limits(trail,u)
                h=limits(profile,u)
                if l and h:z=max(z,l[1]-h[0]-.004)
        stacked.append([(u,h+z) for u,h in profile])
        base=Vector((x,y,z))
        v0=r.random()
        u0=r.random()
        for j,dist in enumerate((0,.43,1)):
            pos=base+axis*dist
            if j==1:pos.x+=.01*sin(angle)
            cur=p.loop(pos+q*(rad*r.uniform(.991,1.037)) for q in contour)
            if j:
                for k in range(count):
                    t=(k+1)%count
                    material='木胎' if split and k>=count-2 else '杉皮'
                    u=u0+.018*k
                    v1=v0+.16*j
                    p.face((prev[t],prev[k],cur[k],cur[t]),material,
                           ((u+.018,v1-.16),(u,v1-.16),(u,v1),(u+.018,v1)))
            else:
                start=cur
            prev=cur
        p.face(cur[::-1],'木胎')
        # A pale sapwood ring follows each irregular contour. The pith and
        # shrinkage checks are offset, never identical concentric buttons.
        color=r.uniform(.69,1.34)
        pit=base+Vector((r.uniform(-.013,.013),-.001,r.uniform(-.019,.018)))
        ring=p.loop(pit.lerp(p.verts[k],r.uniform(.722,.922)) for k in start)
        for k in start:p.dye(k,color*r.uniform(1.07,1.33))
        for k in ring:p.dye(k,color*r.uniform(.58,.9))
        uv=lambda k:(.62+p.verts[k].x,.61+p.verts[k].z)
        p.face(ring,'木胎',[uv(k) for k in ring])
        for k in range(count):
            t=(k+1)%count
            idx=(start[k],start[t],ring[t],ring[k])
            p.face(idx,'木胎',[uv(c) for c in idx])
        if r.random()<.76:
            for j in range(r.randrange(1,4)):
                k=r.randrange(count)
                end=p.verts[start[k]]
                p.face(p.loop((end+Vector((0,-.001,0)),pit+Vector((.003,-.004,0)),
                               pit+Vector((-.001,-.004,.005)))),'黑灰')
    for k,n in enumerate((8,7,6,5,3,2)):
        for i in range(n):
            x=sign*(1.587+.145*(i+.48*k)+r.uniform(-.008,.009))
            y=-2.172+r.uniform(-.14,.016)
            angle=r.uniform(0,tau) if k<4 else r.uniform(-.48,.35)
            billet(x,y,r.uniform(.062,.072),angle,r.random()<.63)
    for i in range(2):
        # A few light sticks pulled out for the next fire, a loop of fibre
        # still keeping them together.
        center=Vector((sign*(1.878+.411*i),-2.563,.344))
        axis=Vector((.889,.321,.124 if i else -.083)).normalized()
        right,up,_=_basis(axis)
        for j in range(11):
            start=center+right*r.uniform(-.077,.054)+up*r.uniform(-.047,.049)
            p.rod(start-axis*r.uniform(.173,.239),start+axis*r.uniform(.166,.243),
                  r.uniform(.009,.019),r.choice(('杉皮','朽木','木胎')),.012,n=6,cap='木胎')
        for j in range(16):
            def wrap(a):
                return center+.097*cos(a)*right+.069*sin(a)*up
            p.rod(wrap(tau*j/16),wrap(tau*(j+1)/16),.005,'箍绳',n=5)
    for i in range(31):
        x,y=sign*r.uniform(1.384,2.836),r.uniform(-2.697,-2.296)
        p.face(p.loop(((x,y,.275),(x+.014,y-.008,.276),(x+r.uniform(.03,.096),y+r.uniform(.012,.04),.281))),
               r.choice(('杉皮','木胎','朽木')))


def _porch(coll,w,v):
    p = Part(v+934)
    rng = p.rand
    sign = (-1,1,1,-1)[v]
    edge = w-.634
    _fuel(p,sign,v)
    # Dried leaf bundles hanging from a wooden peg.
    for i in range(4 if v!=2 else 2):
        x = sign*(1.501+i*.205)
        y = -2.52+.028*cos(i)
        length = rng.uniform(.14,.238)
        p.rod((x,y,2.612),(x,y,2.095+length),.005,'箍绳',n=5)
        for k in range(18):
            a=rng.uniform(0,tau)
            d=rng.uniform(.039,.133)
            h=2.095+length-rng.uniform(.093,.289)
            tip=(x+d*cos(a),y+d*sin(a),h)
            p.rod((x,y,2.109+length),tip,.0038,'旧竹',.0023,n=4)
            row=p.loop(((x,y,2.094+length),(tip[0]-.023*sin(a),tip[1]+.023*cos(a),h+.069),
                        (tip[0],tip[1],h-.045),(tip[0]+.023*sin(a),tip[1]-.023*cos(a),h+.069)))
            p.face(row,rng.choice(('蔬芽','芦秆','陈草','苔斑')))
    _pot(p,(-sign*1.84,-2.023,.27),1.17,'黑陶',True)
    _pot(p,(-sign*1.501,-2.235,.27),.613,'陶土')
    _basket(p,(-sign*2.343,-2.19,.27),1.26)
    if v!=2:
        p.rod((sign*3.28,-2.497,.27),(sign*3.166,-1.794,2.11),.028,'榆木')
        for i in range(68):
            x = sign*3.28+rng.uniform(-.168,.168)
            p.rod((x,-2.508+rng.uniform(-.049,.049),.27),(sign*3.258+rng.uniform(-.037,.037),-2.371,.672),.011,rng.choice(('稻草','芦秆')),n=4)
        for z in (.548,.596,.618):
            p.box((sign*3.26,-2.398,z),(.188,.119,.019),'箍绳')
    if v in (0,2,3):
        # Pin the folds at the pole and blend two differently timed gusts.
        cloth = Part(18+v)
        x0 = -sign*(edge-.26)
        p.rod((x0,-2.514,2.088),(-sign*1.111,-2.514,2.088),.026,'旧竹')
        for j in range(2 if v!=2 else 1):
            length=((.699,1.033),(),(.69,),(.72,.715))[v][j]
            prev = None
            for k in range(11):
                row = []
                for i in range(24):
                    x = -sign*(1.331+j*.728+i*.026)
                    hang=k/10
                    y=-2.546+.011*sin(i*1.53+k*.18+j)+.048*cos(i*.67+.32*j)*hang
                    row.append((x+.019*hang*sin(i*.23+j),y,2.122-length*hang+
                                .008*cos(i*.76+.33*k)+.019*sin(i*.31+j)*hang))
                cur = cloth.loop(row)
                for i,n in enumerate(cur):
                    fade=.83+.061*sin(1.72*i)+.13*cos(.59*i+.19*k+j)
                    cloth.dye(n,(fade,fade,fade*(1+.086*sin(i*.72))))
                if prev:
                    for i in range(23):
                        cloth.face((prev[i],prev[i+1],cur[i+1],cur[i]),'靛蓝' if (j+k//10)%2 else '麻布',smooth=True)
                prev = cur
        ob = cloth.mesh('风过晾布',coll)
        basis = ob.shape_key_add(name='垂落')
        for gust in (0,1):
            key = ob.shape_key_add(name=('拂动','风浪')[gust])
            for i,pt in enumerate(basis.data):
                x,y,z = pt.co
                u = (i//24 % 11)/10
                wave = .69+.31*sin(x*7-u*4+gust*pi)
                key.data[i].co = (x+.033*u**2*wave, y+(-.21 if gust==0 else .13)*u**1.62*wave, z+.033*u**2*wave**2)
            for f in range(1,5968,12):
                phase = f*(.081 if gust==0 else .117) + gust*2.93 + v*1.7
                key.value = .465+.38*sin(phase)+.093*cos(.385*phase)
                key.keyframe_insert('value',frame=f)
    if v in (0,1):
        for s in (-1,1):
            _lantern(p,s*.869,-2.596,2.097,.296,2.936)
    # A few twists of reed on the porch and a laced basket lid leant against
    # the wall. Its tilted ribs break up the straight outline of the window sill.
    if v!=2:
        x,y=-sign*(edge-.693),-1.978
        def lid(a,r):
            return (x+cos(a)*r,y+sin(a)*r*.279,.721+sin(a)*r*.961)
        for j in range(29):
            r=.018+j*.0156
            p.lathe((x,y,.721),[(r-.009,-.007),(r,.002),(r+.009,-.008)],
                    rng.choice(('芦秆','陈草','旧竹')),n=27,rot=Euler((1.288,0,0)).to_matrix())
        for j in range(11):
            p.rod(lid(j*tau/11,.018),lid(j*tau/11,.451),.005,'旧竹',n=5)
        for j in range(32):
            p.rod(lid(j*tau/32,.463),lid((j+1)*tau/32,.463),.016,'箍绳',n=6)
    for _ in range(39):
        x,y=sign*rng.uniform(1.159,edge),rng.uniform(-2.731,-2.079)
        p.rod((x,y,.273),(x+rng.uniform(-.093,.092),y+rng.uniform(-.089,.098),.272),
              .0029,'陈草',.001,n=3)
    p.mesh('廊下柴薪、酒瓮与晾衣',coll)


def _stove(coll,v):
    """Tapered double-hearth clay stove with rear flue, blackened pots and hot ash."""
    p = Part(597+v)
    rng = p.rand
    # Y=0 at the smoke outlet. Narrow tail, broader open mouth at the front.
    contour = [(-.154,-1.263),(-.154,-.845),(.154,-.845),(.154,-1.263),
               (.288,-1.263),(.368,-1.174),(.401,-.932),(.362,-.598),
               (.255,-.189),(.128,.09),(0,.137),(-.129,.09),(-.255,-.189),
               (-.362,-.598),(-.401,-.932),(-.368,-1.174),(-.288,-1.263)]
    def slab(profile,lo,hi,key,lift=0):
        # Hand-built body, round the hard corners in plan. Smooth the draft
        # around the pots as it rises, with a narrower arch over the fire.
        line=[]
        for i,pt in enumerate(profile):
            a,b,c=map(Vector,(profile[i-1],pt,profile[(i+1)%len(profile)]))
            line.extend((b.lerp(a,.183),b*.909+(a+c)*.0455,b.lerp(c,.183),
                         b.lerp(c,.37),b.lerp(c,.57),b.lerp(c,.712)))
        def stone(x,y,z,scale):
            n=noise(Vector((x*9,y*9,z*11)))
            u=x*(scale+.027*n)
            t=(y+.58)*(scale+.013*n)-.58
            h=z+lift*max(0,1+y*3)**2+.0085*n
            if key=='黄泥' and abs(u)<.171 and t<-1:
                u*=1-.42*max(0,(h-.211)/.134)**2
            return (u,t,h)
        def soot(indices):
            for k in indices:
                x,y,z=p.verts[k]
                scuff=noise(Vector((x*17,y*15,z*23)))
                throat=exp(-(x/.24)**2-((y+1.246)/.217)**2)
                base=exp(-(x/.32)**2-((y+.913)/.321)**2)
                collar=exp(-(x/.187)**2-(y/.24)**2)
                smudge=max(throat,.86*base,collar)
                t=(.89+.29*scuff+.151*noise(Vector((x*7,y*8,z*8))))*(1-.79*smudge)
                if z<.08:t*=.66
                p.dye(k,(t*(1-.21*smudge),t,t*(1+.5*smudge)))
        for k,(f,s) in enumerate(((0,.98),(.088,1.),(.51,1),(.82,.988),(.963,.972),(1.,.951))):
            z=lo+f*(hi-lo)
            cur=p.loop(stone(x,y,z,s) for x,y in line)
            soot(cur)
            if k:p.join(prev,cur,key,smooth=True)
            else:p.face(cur[::-1],key)
            prev=cur
        if key=='火泥':
            for s in (.85,.68,.48,.24,.04):
                cur=p.loop(stone(x*s,(y+.67)*s-.67,z,.951) for x,y in line)
                soot(cur)
                p.join(prev,cur,key,smooth=True)
                prev=cur
        p.face(cur,key)
    slab(contour,-.036,.337,'黄泥')
    slab(contour[4:],.316,.465,'火泥',.095)
    # Soot follows a rounded opening, leaving blackened reveals behind it.
    prev=None
    for i in range(17):
        a=pi*i/16
        x=.153*cos(a)
        z=.175+.145*sin(a)
        cur=p.loop(((x,-1.237,z),(x*.932,-.939,z+.002),
                    (x*.932,-.939,z+.036),(x,-1.234,z+.037)))
        if prev:p.join(prev,cur,'黑灰',smooth=True)
        prev=cur
    for s in (-1,1):
        p.box((s*.151,-1.075,.092),(.022,.33,.19),'黑灰',.007)
    p.box((0,-.934,.156),(.318,.174,.325),'黑灰')
    neck=len(p.verts)
    p.lathe((0,0,.456),[(.147,0),(.149,.143),(.139,.186),(.106,.342),(.096,.408),
                         (.103,.42),(.114,.458),(.105,.49),(.066,.491),(.055,.445),(.066,.077)],'火泥')
    p.lathe((0,0,.456),[(.114,.412),(.116,.463),(.105,.501),(.054,.493),(.052,.396),(0,.39)],'黑灰')
    for k in range(neck,len(p.verts)):
        x,y,z=p.verts[k]
        n=noise(Vector((x*16,y*16,z*7)))
        p.verts[k]=(x+.012*n,y-.005*n,z+.006*n)
        p.dye(k,max(.13,1.16-1.937*(z-.53)+.41*n))
    # Front two-eared pot, darkening towards the fire.
    p.lathe((0,-.916,.44),[(.227,0),(.274,.039),(.248,.083),(.15,.071)],'黑灰')
    pot=len(p.verts)
    p.lathe((0,-.916,.453),[(.115,0),(.204,.081),(.235,.164),(.237,.201),
                                     (.252,.212),(.251,.225),(.229,.226),(.214,.187),(.2,.161),(0,.037)],'黑陶')
    for i in range(pot,len(p.verts)):
        x,y,z=p.verts[i]
        heat=noise(Vector((17*x,16*y,z*25)))
        tint=.52+3.73*(z-.44)+.54*heat
        p.dye(i,(tint*.96,tint,tint*1.11))
    p.rod((0,-.916,.596),(0,-.916,.618),.201,'水面',n=30)
    for s in (-1,1):
        for k in range(9):
            def ear(a):
                return (s*(.217+.069*sin(a)),.071*cos(a)-.916,.648+.051*sin(a))
            p.rod(ear(k*pi/9),ear((k+1)*pi/9),.013,'黑陶')
    # Back pot and clay steamer, resting under a woven lid.
    p.lathe((0,-.436,.46),[(.146,0),(.171,.054),(.152,.147),(.138,.159)],'黑灰')
    p.lathe((0,-.436,.6),[(.117,0),(.145,.026),(.177,.181),(.192,.191),(.189,.204),(.149,.208)],'火泥')
    for h in (.71,.739,.762):
        r = .156+(h-.71)*.222
        p.lathe((0,-.436,h),[(r-.008,-.009),(r+.013,0),(r-.008,.005)],'陶土')
    p.lathe((0,-.436,.801),[(.176,0),(.187,.016),(.104,.057),(.056,.064),(0,.066)],'芦秆')
    # Coiled cane lid and two crossing bindings around its grip.
    for i in range(13):
        rad=.173-i*.011
        h=.821+.045*(1-(rad/.174)**1.85)
        p.lathe((0,-.436,h),[(rad-.009,-.006),(rad,.004),(rad+.007,-.006)],
                ('旧竹','芦秆','芦秆','陈草')[i%4],n=27)
    for i in range(10):
        a=tau*i/10
        def strip(r):
            return (r*cos(a),-.436+r*sin(a),.825+.045*(1-(r/.174)**1.85))
        for k in range(5):
            p.rod(strip(.022+k*.031),strip(.053+k*.031),.0034,'箍绳',n=5)
    for i in range(8):
        def handle(a):
            return (.048*cos(a),-.436+.008*cos(a),.861+.038*sin(a))
        p.rod(handle(i*pi/8),handle((i+1)*pi/8),.009,'旧竹',n=8)
    # Pale ash gathers beneath the fuel, darkening to the back of the fire.
    p.oval((0,-1.304,.026),(.191,.279,.025),'黑灰',n=12)
    for _ in range(36):
        x,y=rng.uniform(-.184,.187),rng.uniform(-1.575,-1.28)
        p.oval((x,y,.043),(.021,.039,.005),rng.choice(('黑灰','旧石','砂石')),n=6)
    # Cinders, charred ends, warm flecks of live ember.
    for _ in range(49):
        pos = (rng.uniform(-.132,.132),rng.uniform(-1.33,-1.019),rng.uniform(.051,.118))
        p.oval(pos,(.029,.033,.017),rng.choice(('黑灰','余烬','旧石','黑灰','余烬')),n=6)
    for i in range(4):
        x=i*.063-.096
        end=Vector((x*1.72+rng.uniform(-.024,.021),rng.uniform(-1.699,-1.433),rng.uniform(.073,.086)))
        p.rod(end,(x,-1.178,.119),rng.uniform(.016,.039),'杉皮',.034,n=7,cap='木胎')
        p.rod((x,-1.271,.118),(x,-1.079,.113),.033,'黑灰',.031,n=7)
    for _ in range(54):
        x,y = rng.uniform(-.405,.438),rng.uniform(-1.722,-1.251)
        a = rng.random()*.3
        p.rod((x,y,.041),(x+.024,y+a,.047),.005,rng.choice(('陈草','稻草','黑灰')),.003,n=3)
    _pot(p,(.627,-.784,.03),.841,'陶土')
    p.rod((.63,-.867,.363),(.762,-.58,.753),.014,'木胎')
    p.mesh('船形灶、陶甑与余烬',coll,(-3.15,-3.78,0))


def house(loc, yaw=0, variant=0):
    """Four linked designs. The eave half-widths are 4.65, 5.15, 3.55 and 4.25 m."""
    v = variant%4
    w = (4.65,5.15,3.55,4.25)[v]
    def create(coll):
        _walls(coll,w-.634,(2.828,3.092,2.758,2.868)[v],v)
        _roof(coll,w,v)
        _porch(coll,w,v)
        if v in (0,3):
            _stove(coll,v)
    return _instance(('三间茅庐','青瓦堂屋','山边小舍','桑下农家')[v],create,loc,yaw)


def fence(a,b):
    """A sloping run of split bamboo woven against rough posts."""
    axis = Vector(b)-Vector(a)
    length = axis.xy.length
    if length<.01:
        raise ValueError('Fence endpoints must differ in XY')
    p = Part(round(1024*(sum(a)+sum(b))))
    rng = p.rand
    side = Vector((-axis.y,axis.x,0.)).normalized()
    z = Vector((0,0,1))
    posts = max(1,ceil(length/1.458))
    for i in range(posts+1):
        pos = axis*(i/posts)
        top = pos+z*rng.uniform(.888,1.05)+side*rng.uniform(-.024,.024)
        p.rod(pos-z*.175,top,.049,'杉皮',.04,n=7,cap='木胎')
        for h in (.25,.672):
            p.rod(pos+z*(h-.024),pos+z*(h+.021),.061,'箍绳',n=8)
    for h in (.241,.671):
        for i in range(posts):
            a0 = axis*(i/posts)+z*h-side*.043
            p.rod(a0,a0+axis/posts,.031,'旧竹',n=7)
    count = max(1,round(length/.118))
    for i in range(count):
        pos = axis*((i+.5+rng.uniform(-.13,.13))/count)+side*rng.uniform(-.018,.018)
        direction = axis.normalized()*rng.uniform(-.125,.125)
        p.rod(pos-z*.084,pos+z*rng.uniform(.709,.952)+direction,.021,rng.choice(('朽木','芦秆','旧竹','榆木')),.016,n=5)
    return p.mesh('竹篱',loc=a)


def _coping(p):
    """Radial courses of rough dressed stone. Keep a seat under the bucket."""
    rng=Random(472)
    for j,n in enumerate((15,13,14,11)):
        R=(.716,.666,.662,.704)[j]
        dr=.165 if j==3 else .146
        # Earth packing stops daylight showing through the joints.
        p.lathe((0,0,j*.18-.034),[(R-.082,-.091),(R+.082,-.091),(R+.082,.071),
                                  (R-.082,.071),(R-.082,-.091)],'黑灰',n=36)
        off=(-.35+j*.39)*tau/n
        cuts=[off+tau*(i+rng.uniform(-.141,.141))/n for i in range(n)]
        cuts.append(cuts[0]+tau)
        # One single slab bears the pail on the south side.
        if j==3:
            i=min(range(n),key=lambda i:sin((cuts[i]+cuts[i+1])*.5))
            shift=1.5*pi-(cuts[i]+cuts[i+1])*.5
            cuts=[a+shift for a in cuts]
        for i in range(n):
            a,b=cuts[i]+.003,cuts[i+1]-.003
            center=(a+b)/2
            reach=R+rng.uniform(-.016,.021)
            key='苔石井栏' if j==3 or rng.random()<.79 else '苔石'
            pale=rng.uniform(.61,1.11)*(.64+.119*j)
            # A worn top, chipped arrises and a darker bed into each joint.
            ring=[(.03,-.96),(.93,-.98),(.998,-.78),(.999,.68),
                  (.954,.94),(.76,1.0),(.43,1),(.17,1),(.052,.97),(.0,.71),(.001,-.64)]
            # Go counterclockwise as seen from above.
            ring=ring[::-1]
            prev=None
            height=j*.18-.034
            face_h=rng.uniform(-.005,.006)
            seat=j==3 and sin(center)<-.992
            u0,v0=rng.random(),rng.random()
            for k,(z,bevel) in enumerate(((-.095,.019),(-.066,.002),(.007,0),(.068,.003),(.093,.023))):
                verts=[]
                for u,v in ring:
                    chip=rng.uniform(-.004,.006)+(.016 if k in (0,4) and rng.random()<.137 else 0.)
                    t=a+(b-a)*u+(.5-u)*2*(bevel+chip)/R
                    rr=reach+v*(dr-bevel-chip)+rng.uniform(-.006,.006)
                    h=height+z+face_h+rng.uniform(-.006,.006)
                    if seat and k==4:h=.597+.0009*sin(13*t)
                    verts.append((rr*cos(t),rr*sin(t),h))
                cur=p.loop(verts)
                for c,(x,y,h),(u,v) in zip(cur,verts,ring):
                    # Damp apron around the bucket, side below the crank
                    # and the inner face that is constantly splashed.
                    drop=exp(-((x+.036)**2/.061+(y+.739)**2/.033))
                    shade=pale*(.487,.84,1.,.99,.872)[k]*(1-.45*drop)*(.75 if v<0 else 1.)
                    p.dye(c,(shade,shade*(1-.047*drop),shade*(1+.123*drop)))
                uv=[(u0+x*1.2,v0+y*1.2) for x,y,h in verts]
                if prev is None:p.face(cur[::-1],key,uv[::-1])
                else:
                    for l in range(len(ring)):
                        ix=(l+1)%len(ring)
                        c=(prev[l],prev[ix],cur[ix],cur[l])
                        axis=0 if abs(verts[ix][0]-verts[l][0])>abs(verts[ix][1]-verts[l][1]) else 1
                        projected=[(u0+p.verts[z][axis]*1.21,v0+p.verts[z][2]*1.21) for z in c]
                        p.face(c,key,projected,True)
                prev=cur
            p.face(cur,key,uv)


def _windlass(p):
    """Weathered wood, ferrules round the axle and a rope laid on a helix."""
    r=Random(8703)
    for s in (-1,1):
        x=.695*s
        base=len(p.verts)
        p.beam((x,0,.58),(x,0,1.589),.156,.156,'朽木',.018)
        p.beam((x,-.312,.575),(x,0,1.054),.088,.09,'朽木')
        for i in range(base,len(p.verts)):
            u,y,z=p.verts[i]
            p.verts[i]=(u+r.uniform(-.003,.003),y+r.uniform(-.004,.004),z+r.uniform(-.007,.007))
            p.dye(i,r.uniform(.49,.77) if z<.623 else r.uniform(.868,1.36))
        # Pegged brace, shrinkage checks and dark tie marks under the axle.
        p.rod((x-.092,-.05,1.021),(x+.092,-.05,1.021),.018,'木胎',n=10)
        for side in (-1,1):
            for i in range(5):
                a=x+side*r.uniform(.018,.056)
                z=r.uniform(.61,1.18)
                p.face(p.loop(((a,-.081,z),(a+.003,-.081,z-.011),
                               (a+r.uniform(-.006,.006),-.081,z+r.uniform(.057,.211)))),'黑灰')
        for i in range(4):
            p.box((x,0,1.292+i*.011),(.167,.168,.0097),'箍绳',.011)
        p.rod((x-.084,0,1.426),(x+.084,0,1.426),.094,'朽木',n=12)
    p.rod((-.915,0,1.427),(.929,0,1.427),.05,'木胎',n=14)
    p.rod((-.535,0,1.427),(.535,0,1.427),.111,'榆木',n=18)
    for side in (-1,1):
        pin=.527*side
        p.rod((pin-.018,0,1.427),(pin+.018,0,1.427),.124,'朽木',n=16)
    last=None
    for i in range(24*18+1):
        t=i/18
        x=-.412+.01745*t+.009*sin(1.253*t)
        a=tau*t
        span=.122+.0037*sin(.67*t)
        c=Vector((x,-span*cos(a),1.427+span*sin(a)))
        normal=Vector((0,-cos(a),sin(a)))
        ring=p.loop(c+normal*(.0093*cos(j*tau/7))+Vector((.0093*sin(j*tau/7),0,0)) for j in range(7))
        for z in ring:p.dye(z,r.uniform(.96,1.52))
        if last:p.join(last,ring,'箍绳',smooth=True)
        last=ring
    p.rod(c,(c.x-.006,c.y+.012,.033),.009,'箍绳')
    p.beam((.893,.05,1.474),(.893,-.183,1.174),.062,.069,'榆木')
    p.rod((.864,-.171,1.186),(1.17,-.171,1.186),.027,'朽木')
    p.rod((1.16,-.171,1.186),(1.18,-.171,1.186),.034,'榆木')


def well(loc):
    """Corbelled stone well with an oak windlass, rope and stave bucket."""
    def create(coll):
        p = Part(702)
        _coping(p)
        p.rod((0,0,-.072),(0,0,.051),.566,'水面',n=40)
        _windlass(p)
        # The bucket rests on the broad front coping stone.
        for i in range(14):
            t=i*tau/14
            for j,(z,R) in enumerate(((.597,.107),(.854+.004*sin(5*i),.14))):
                cur=p.loop((rad*cos(t+a),rad*sin(t+a)-.689,z) for rad,a in
                           ((R-.009,-.223),(R+.009,-.223),(R+.009,.223),(R-.009,.223)))
                for k in cur:p.dye(k,(.73 if not j else 1.21)+.14*cos(i*3.7))
                if j:
                    p.join(prev,cur,'榆木',.055*i,.055*i+.35,.071*i,.063)
                    p.face(cur,'木胎')
                prev=cur
        p.rod((0,-.689,.594),(0,-.689,.619),.117,'朽木',n=14)
        for z,radius in ((.643,.124),(.815,.145)):
            p.lathe((0,-.689,z),[(radius-.014,-.013),(radius+.011,-.012),(radius+.011,.01),(radius-.01,.011)],'铁',n=14)
        for i in range(12):
            a,b = (j*pi/12 for j in (i,i+1))
            p.rod((.152*cos(a),-.689,.826+.19*sin(a)),(.152*cos(b),-.689,.826+.19*sin(b)),.009,'箍绳',n=6)
        p.mesh('石井与木辘轳',coll)
    return _instance('村井',create,loc,0)


def _wine(p,x,y,z):
    # Form and dimensions after the Palace Museum's Eastern Jin 青釉鸡头壶.
    clay = '青瓷'
    p.lathe((x,y,z),[(0,.005),(.057,.001),(.0635,.001),(.069,.012),(.086,.057),
                     (.088,.087),(.082,.114),(.069,.132),(.038,.149),(.027,.158),
                     (.023,.177),(.033,.184),(.035,.188),(.035,.205),(.03,.205),
                     (.029,.191),(.018,.182),(.02,.156),(.055,.112),(0,.025)],clay,n=40)
    p.lathe((x,y,z),[(.069,.126),(.073,.129),(.069,.133),(.061,.134)],clay,n=40)
    def arc(points,radius,normal):
        prev = None
        pts = [Vector(pt) for pt in points]
        for i,pt in enumerate(pts):
            tangent = (pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            transverse = tangent.cross(normal).normalized()
            cur = p.loop(pt+radius*(normal*cos(tau*j/12)+transverse*sin(tau*j/12)) for j in range(12))
            if prev:
                p.join(prev,cur,clay,smooth=True)
            prev = cur
    arc(((x-.053+.022*sin(t)-.064*cos(t),y,z+.147+.048*sin(t))
         for t in ((i/32-.5)*pi for i in range(33))),.008,Vector((0,1,0)))
    for side in (-1,1):
        arc(((x+.019*cos(t),y+.069*side,z+.129+.016*sin(t))
             for t in (i*pi/16 for i in range(17))),.005,Vector((0,1,0)))
    # Raised neck, small comb, round pierced spout and dark glaze spots for eyes.
    p.rod((x+.054,y,z+.119),(x+.076,y,z+.172),.019,clay,.014,n=14)
    p.oval((x+.079,y,z+.17),(.02,.016,.016),clay,n=16)
    for i in range(3):
        p.oval((x+.066+.008*i,y,z+.185),(.008,.006,.009),clay,n=10)
    for side in (-1,1):
        p.oval((x+.085,y+side*.015,z+.173),(.003,.002,.003),'陶釉')
    p.rod((x+.089,y,z+.168),(x+.108,y,z+.171),.011,clay,.008,n=14)
    p.rod((x+.107,y,z+.171),(x+.1085,y,z+.1712),.005,'黑陶',n=14)


def _cup(p,x,y,z,fill):
    # A shallow oval ear cup, based on the example from Mawangdui.
    prev = None
    for a,b,h,key in [(.029,.019,0,'漆'),(.044,.028,.006,'漆'),(.057,.036,.025,'漆'),
                      (.056,.035,.027,'朱漆'),(.052,.032,.026,'朱漆'),(.042,.026,.009,'朱漆'),
                      (.024,.016,.005,'朱漆')]:
        cur = p.loop((x+a*cos(tau*i/24),y+b*sin(tau*i/24),z+h) for i in range(24))
        if prev is not None:
            p.join(prev,cur,key,smooth=True)
        prev = cur
    p.face(cur,'朱漆')
    for side in (-1,1):
        p.oval((x,y+.034*side,z+.024),(.031,.013,.0039),'漆',(side*.28,0,0),n=12)
    p.face(p.loop((x+.05*cos(tau*i/24),y+.031*sin(tau*i/24),z+fill) for i in range(24)),'酒')


def _bowl(p,x,y,z,s,clay):
    profile = [(0,.009),(.034,.001),(.047,.001),(.048,.009),(.045,.014),(.06,.021),
               (.081,.036),(.093,.056),(.098,.082),(.097,.088),(.091,.088),
               (.086,.063),(.075,.047),(.054,.032),(.026,.024),(0,.023)]
    p.lathe((x,y,z),profile,clay,s,n=48)
    for r,h in ((.079,.034),(.095,.073)):
        p.lathe((x,y,z),[(r-.002,h-.001),(r+.0019,h+.0002),(r-.0007,h+.0021)],'釉下纹',s,n=48)
    p.lathe((x,y,z),[(.096,.082),(.099,.082),(.099,.086),(.096,.088)],'陶釉',s,n=48)


def _plate(p,x,y,z,s):
    profile = [(0,.008),(.067,0),(.083,0),(.091,.013),(.132,.018),(.182,.034),(.195,.039),
               (.197,.047),(.189,.047),(.131,.028),(.102,.024),(0,.024)]
    p.lathe((x,y,z),profile,'漆',s,n=42)
    p.lathe((x,y,z),[(.196,.038),(.199,.038),(.199,.047),(.192,.048),(.182,.046),(.186,.044)],'朱漆',s,n=42)
    p.lathe((x,y,z),[(0,.024),(.093,.026),(.131,.029),(.143,.032)],'朱漆',s,n=42)


def _leaf(p, origin, a, L, w, bend, mat):
    """A folded, gently wilted leaf, with its vein following the crease."""
    start = Vector(origin)
    along = Vector((cos(a),sin(a),0))
    across = Vector((-sin(a),cos(a),0))
    x = p.rand.uniform(-.46,.46)
    prev = None
    midrib = []
    for j in range(8):
        t = j/7
        edge = w*(.017+sin(pi*t)**.66)*(.71+.624*t)
        centre = start+along*(L*t)+across*(w*x*sin(t*pi))+Vector((0,0,t*bend+.008*sin(t*pi)))
        vecs = []
        for k in range(5):
            s = k*.5-1
            crease = edge*(.344*abs(s)+x*s+.18*cos(27*t+a+s)*s*s)
            vecs.append(centre+across*(edge*s)+Vector((0,0,crease)))
        cur = p.loop(vecs)
        for k,idx in enumerate(cur):
            tone = .71+.53*t+.15*cos(7*t+k)
            p.dye(idx,tone*(1.39 if k==2 else 1.))
        if prev:
            for k in range(4):
                p.face((prev[k],cur[k],cur[k+1],prev[k+1]),mat,smooth=True)
        prev = cur
        midrib.append(centre)
    for i in range(3):
        p.rod(midrib[i],midrib[i+1],.00165-i*.0004,'蔬芽',.0013-i*.0004,n=4)


def _torn_slices(p,z):
    """Pale torn fibres, three slices with a narrow toasted edge, and juices."""
    for i in range(3):
        origin=Vector((.081-i*.033,-.066-i*.014,z+.054+i*.0055))
        a=-.25+i*.14
        d=Vector((cos(a),sin(a),.079))
        w=Vector((-sin(a),cos(a),.287))
        up=Vector((0,0,1.))
        bottom=top=None
        for j in range(16):
            t=j/15
            half=.020*(sin(pi*t)+.017)**.61
            c=origin+d*(t-.5)*.072
            row=[]
            for k in range(7):
                s=k/3-1
                height=.006-.004*s*s+p.rand.uniform(-.0016,.0018)
                row.append(c+w*(s*half)+up*height)
            cur=p.loop(row)
            low=p.loop(v-up*.011 for v in row)
            for k,v in enumerate(cur):
                p.dye(v,p.rand.uniform(.721,1.272))
            if top:
                for k in range(6):
                    p.face((top[k],cur[k],cur[k+1],top[k+1]),'鸡皮' if k==0 else '切肉',smooth=True)
                    p.face((bottom[k],bottom[k+1],low[k+1],low[k]),'熟肉')
                for k in (0,6):
                    p.face((top[k],bottom[k],low[k],cur[k]),'鸡皮焦边' if k==0 else '熟肉')
            top,bottom=cur,low
    for i in range(43):
        x=p.rand.uniform(-.048,.091)
        y=p.rand.uniform(-.116,-.045)
        h=z+p.rand.uniform(.042,.061)
        p.beam((x,y,h),(x+.011,y+.005,h+.001),.002,.0015,
               p.rand.choice(('切肉','葱叶','熟肉')),.00032)


def _chicken(p, z, carved=False):
    """A bird with tucked wings. The contours are lofted in longitudinal
    sections to follow the keel, thigh and hock folds."""
    # Braising liquor, a broken bed of greens and short spring onions.
    p.lathe((0,0,z),[(0,.026),(.108,.027),(.143,.031)],'酱汁',n=48)
    for i in range(67):
        t = i*2.39996
        r = .038+.088*sqrt(i/67)
        _leaf(p,(r*cos(t),r*sin(t),z+.036),t+1.686,p.rand.uniform(.041,.064),
              p.rand.uniform(.014,.026),p.rand.uniform(-.006,.012),p.rand.choice(('冬葵','蔬芽')))
    for i in range(22):
        t = i*tau/22+p.rand.uniform(-.09,.09)
        r = p.rand.uniform(.081,.114)
        _leaf(p,(r*cos(t),r*sin(t),z+.031),t+p.rand.uniform(.48,1.15),p.rand.uniform(.063,.078),
              p.rand.uniform(.019,.031),p.rand.uniform(.009,.022),p.rand.choice(('冬葵','冬葵','蔬芽')))
    def roast(points, steps, n, mat, breast=False):
        rows = []
        for i in range((len(points)-1)*steps+1):
            j = min(i//steps,len(points)-2)
            t = i/steps-j
            knots = [points[max(0,min(len(points)-1,j+k))] for k in (-1,0,1,2)]
            rows.append([.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)
                         for a,b,c,d in zip(*knots)])
        prev = None
        samples = []
        twist = p.rand.random()
        if breast:
            # Offset a handful of baked spots along the skin, avoiding
            # uniformly spaced dots and floating garnish above the meat.
            char = set(p.rand.randrange(0,len(rows)*n) for _ in range(411))
        for j,(x,y,h,w,d) in enumerate(rows):
            pts, tones, cuts = [], [], []
            for i in range(n):
                a = tau*i/n
                yy,hh = w*cos(a),d*sin(a)
                # Two lobes around the breastbone and compressed skin at the joints.
                if breast and hh>0:
                    hh -= d*.113*exp(-((yy/.012)**2+(x/.095)**2))
                    hh += .03*d*sin(3.1*a-.26)
                trimmed=False
                if carved and breast and -.107<x<.097:
                    # A carving knife has taken part of the near breast away.
                    # Keep the original skin on the far side of the bird.
                    cut=-.037+.263*x+.0033*sin(94*x+14*hh)
                    cut-=.038*min(1.,max(0.,(.014-x)/.081))
                    cut+=.0027*cos(hh*257+13*x)+.0047*sin(81*hh+11*x)
                    if yy<cut:
                        yy=cut
                        trimmed=True
                pos = Vector((x,y+yy,h+hh))
                brown = noise(pos*39)
                pores = noise(pos*337)
                blister = noise(pos*127)
                relief = (.0031*brown+.00204*blister+.00115*pores+.00081*sin(8*a-j)) * min(1.,abs(w)*116)
                pos.x += .29*relief
                pos.y += relief*cos(a)
                pos.z += z+relief*sin(a)
                pts.append(pos)
                cuts.append(trimmed)
                toast = min(1.,max(0.,.42+.61*brown+.358*blister+.169*pores+.16*(pos.z-z-.12)*12))
                light = (.72+.27*sin(a)+.08*sin(4*a+twist))*(1+.16*pores)
                if breast and i+j*n in char:
                    light *= .43
                    pos.z -= .00054
                tones.append(((1.53-1.10*toast)*light, (1.56-1.41*toast)*light, (1.72-1.48*toast)*light))
                if trimmed:
                    strand=.914+.192*cos(847*(pos.z+.281*pos.x))+.211*blister+.205*pores
                    tones[-1]=(strand,strand*.974,strand*.943)
                if not trimmed and breast and hh>.045 and -.082<x<.049 and abs(yy)<.058:
                    samples.append(pos)
            cur = p.loop(pts)
            for k,c in zip(cur,tones):
                p.dye(k,c)
            if prev:
                if carved and breast:
                    for i in range(n):
                        k=(i+1)%n
                        exposed=cuts[i] and cuts[k] and prior_cuts[i] and prior_cuts[k]
                        p.face((prev[i],prev[k],cur[k],cur[i]),'切肉' if exposed else mat,smooth=True)
                else:
                    p.join(prev,cur,mat,smooth=True)
            prev,prior_cuts=cur,cuts
        return samples
    meat = roast([(-.126,0,.092,.001,.002),(-.117,0,.092,.035,.031),
                  (-.099,-.001,.103,.058,.057),(-.066,-.002,.115,.071,.069),
                  (-.036,-.001,.121,.076,.074),(.006,.002,.117,.073,.072),
                  (.047,.004,.102,.06,.059),(.077,.004,.092,.048,.045),
                  (.104,.002,.083,.026,.027),(.109,0,.085,.002,.002)],9,74,'鸡皮',True)
    for side in (-1,1):
        d = (side+1)*.004-.007
        def mirror(rows):
            return [(x,y*side,h+d,w,r) for x,y,h,w,r in rows]
        if not (carved and side<0):
            # Thigh, knee, and a shank narrowing towards the end of the bone.
            roast(mirror([(.003,.063,.091,.002,.004),(.022,.069,.087,.028,.037),
                  (.045,.071,.089,.039,.047),(.073,.068,.097,.035,.043),
                  (.093,.059,.112,.024,.029),(.11,.051,.123,.017,.021),
                  (.127,.036,.134,.013,.016),(.141,.028,.139,.011,.01),
                  (.147,.025,.141,.003,.005)]),7,34,'鸡皮')
            # The folded end of the joint is much darker than the new cut.
            roast(mirror([(.128,.036,.132,.002,.008),(.137,.031,.138,.013,.014),
                  (.144,.027,.14,.009,.009),(.15,.023,.144,.003,.005)]),4,16,'鸡皮焦边')
            for j in (-1,1):
                p.oval((.149+j*.003,side*.024+j*.003,z+.142+d),(.0063,.0053,.0065),
                       '禽骨',(0,-.344,side*-.639),n=10)
        # Fold the wing back under the shoulder, with visible dark wingtip.
        roast(mirror([(-.114,.017,.103,.005,.003),(-.098,.052,.103,.018,.023),
              (-.081,.067,.099,.022,.029),(-.058,.074,.084,.019,.022),
              (-.039,.079,.079,.011,.016),(-.027,.076,.082,.002,.003)]),6,24,'鸡皮')
        roast(mirror([(-.096,.064,.121,.002,.003),(-.081,.077,.112,.009,.012),
              (-.056,.088,.093,.011,.009),(-.036,.086,.087,.009,.013),
              (-.028,.079,.082,.002,.001)]),6,18,'鸡皮焦边')
    if carved:
        _torn_slices(p,z)
    # Short split scallions and slivers of ginger follow the skin.
    for i in range(31):
        t,r = p.rand.uniform(0,tau),p.rand.uniform(.112,.154)
        a,b = r*cos(t),r*sin(t)
        h=z+p.rand.uniform(.041,.049)
        p.beam((a,b,h),(a+.024*sin(t),b-.022*cos(t),h+.003),.0048,.003,
               p.rand.choice(('姜丝','葱白','葱叶')),.001)
    for pt in p.rand.sample(meat,66):
        k = p.rand.choice(('姜丝','葱叶','葱白','葱叶'))
        b = pt+Vector((p.rand.uniform(.003,.009),p.rand.uniform(-.004,.005),-.0003))
        p.beam(pt,b,.0027,.0018,k,.0004)


def _rice(p,x,y,z,r,mound,remaining=False):
    """A shallow irregular bed covered in individual cooked grains."""
    if remaining:
        r*=.868
    def bed(a,b):
        h = max(0.,1-a*a-b*b)
        if remaining:
            scoop=.29*exp(-((a-.22)**2+(b+.24)**2)*3.)
            return z+r*(.67+.138*mound+.154*b-scoop+.027*sin(12*a+13*b))
        return z+r*(.872+.266*mound*h**.74+.035*sin(a*3+b*6)+.023*cos(b*11-a*14))
    prev = None
    for i in range(13):
        rr = i/12
        pts = []
        for k in range(32):
            a,b = rr*cos(k*pi/16),rr*sin(k*pi/16)
            pts.append((x+a*r,y+b*r,bed(a,b)+p.rand.uniform(-.002,.002)))
        cur = p.loop(pts)
        if prev:
            p.join(prev,cur,'黍饭',smooth=True)
        prev = cur
    grains=390 if remaining else 610
    for i in range(grains):
        t = i*2.399963+p.rand.uniform(-.018,.018)
        dist = .981*sqrt(i/grains)
        a,b = dist*cos(t),dist*sin(t)
        pos = Vector((x+a*r,y+b*r,bed(a,b)+p.rand.uniform(.0002,.0022)))
        angle = p.rand.uniform(0,tau)
        v = Vector((cos(angle),sin(angle),p.rand.uniform(-.28,.28)))*p.rand.uniform(.0031,.0048)
        d = Vector((-sin(angle),cos(angle),0.))*.00191
        up = Vector((0,0,.00228))
        end = p.loop((pos-v,pos+v))
        ring = p.loop((pos+d,pos+up,pos-d,pos-up))
        for k in range(4):
            p.face((end[0],ring[(k+1)%4],ring[k]),'谷粒',smooth=True)
            p.face((end[1],ring[k],ring[(k+1)%4]),'谷粒',smooth=True)
        p.stain(end[0],p.rand.uniform(.81,1.27))


def _soup(p,x,y,z,remaining=False):
    # Submerged sliced shoots. A recessed broth surface leaves a visible meniscus.
    p.lathe((x,y,z),[(0,.089),(.101,.089),(.108,.091)],'酱汁',n=48)
    for i in range(12 if remaining else 36):
        t,d = p.rand.uniform(0,tau),p.rand.uniform(.02,.089)
        a,b = x+d*cos(t),y+d*sin(t)
        h = z+.096-.134*d
        if i%3==0:
            _leaf(p,(a,b,h-.004),t+2.21,.036,.011,.009,'冬葵')
        elif i%3==1:
            p.oval((a,b,h),(.017,.013,.012),'熟肉',(0,.42,t),n=10)
        else:
            p.beam((a,b,h+.012),(a+.036*cos(t+2),b+.036*sin(t+2),h-.008),
                   .011,.007,'春笋',.0011)
    for _ in range(58):
        t,d = p.rand.uniform(0,tau),p.rand.uniform(.012,.097)
        r = p.rand.uniform(.001,.004)
        p.oval((x+d*cos(t),y+d*sin(t),z+.0894),(r,r,.00066),'酒',n=6)


def _pickles(p,x,y,z,remaining=False):
    for i in range(21 if remaining else 41):
        t = i*2.39996
        d = .087*sqrt(i/41)
        start = (x+d*cos(t),y+d*sin(t),z+.124-.47*d)
        _leaf(p,start,t+2.245,p.rand.uniform(.032,.068),p.rand.uniform(.012,.021),
              p.rand.uniform(.003,.019),'冬葵' if i%3 else '蔬芽')
    for i in range(12 if remaining else 28):
        t = i*2.39996
        d = .071*sqrt(i/28)
        a,b,h = x+d*cos(t), y+d*sin(t), z+.147-.472*d
        p.beam((a,b,h),(a-.022*cos(t+.6),b-.022*sin(t+.6),h-.017),.004,.004,
               p.rand.choice(('姜丝','葱白','葱叶')),.001)


def _plums(p,x,y,z,remaining=False):
    for i in range(6 if remaining else 0,11):
        t = 2.39996*(i-1)
        d = .081*sqrt(i/11)
        a,b,h = x+d*cos(t),y+d*sin(t),z+.082-.50*d
        r = p.rand.uniform(.024,.031)
        start = len(p.verts)
        p.oval((a,b,h),(r,.95*r,1.05*r),'青梅',n=12)
        blush = p.rand.uniform(.03,.54)
        for j in range(start,len(p.verts)):
            pt = p.verts[j]
            t = (pt.z-h)/r
            pt.z -= max(0,t-.79)**2*.168
            red = max(.0,blush+.36*t)
            p.dye(j,(.71+.54*red,1.14-.83*red,.66-.54*red))
        p.rod((a,b,h+.021),(a-.004,b+.001,h+.032),.0013,'陈草',.00076,n=5)
    _leaf(p,(x+.018,y+.016,z+(.03 if remaining else .089)),-.53,.045,.013,.003,'蔬芽')


def _flame(at,tag):
    """Inset violet base and a tapering amber tip, pivoted at the wick."""
    flame = Part(63)
    prev = None
    for r,h,rgb in ((.0002,0,(.09,.14,.43)),(.0043,.002,(.23,.18,.57)),
                    (.0071,.006,(.64,.297,.16)),(.008,.011,(1.22,.82,.71)),
                    (.0075,.016,(1.09,.81,.54)),(.006,.023,(1.,.71,.46)),
                    (.0043,.031,(.94,.51,.291)),(.0026,.04,(.84,.41,.192)),
                    (.0017,.046,(.479,.237,.091)),(.00008,.051,(.362,.148,.073))):
        dx = -.0029*sin(124*h)*h/.037
        cur = flame.loop((dx+r*cos(i*tau/20),r*.73*sin(i*tau/20),h) for i in range(20))
        for k in cur:
            flame.dye(k,rgb)
        if prev:
            flame.join(prev,cur,'灯纱',smooth=True)
        prev = cur
    wick = flame.mesh('灯焰 · '+tag,loc=at)
    mat = material('灯纱').copy()
    mat.name='灯芯 · '+tag
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Emission Color'].default_value=(1.,.514,.139,1.)
    bs.inputs['Emission Color'].links[0].from_node.inputs[1].default_value=(1.,.514,.139,1.)
    bs.inputs['Emission Strength'].default_value=6.2
    wick.data.materials[0]=mat
    return wick


def _supper_lamp(x,y,z,parent):
    """A small glazed oil lamp set between the two far cups.
    The flame is outside the instanced collection to preserve its animation."""
    p = Part(686)
    p.lathe((x,y,z),[(0,.004),(.039,.001),(.051,.001),(.054,.008),(.048,.014),
                      (.037,.017),(.024,.021),(.018,.031),(.016,.046),(.019,.053),
                      (.021,.063),(.014,.071),(.013,.092),(.022,.101),(.026,.108),
                      (.052,.115),(.065,.129),(.078,.147),(.081,.155),(.08,.162),
                      (.074,.162),(.068,.154),(.058,.139),(.046,.132),(0,.122)],'陶釉',n=40)
    p.lathe((x,y,z),[(.075,.155),(.081,.156),(.081,.16),(.079,.162)],'黑陶',n=36)
    p.lathe((x,y,z),[(0,.151),(.065,.151),(.069,.153)],'酒',n=36)
    p.rod((x+.023,y-.012,z+.139),(x,y,z+.164),.0027,'陈草',n=8)
    p.rod((x+.005,y-.003,z+.159),(x,y,z+.166),.0029,'黑灰',n=8)
    # Set out the lamp when the shot cuts from the afternoon to supper.
    body=p.mesh('设酒 · 褐釉油灯')
    body.parent=parent
    _on_cut(body,True)

    wick=_flame((x,y,z+.165),'夜宴')
    wick.parent=parent
    light=bpy.data.lights.new('夜宴 · 烛光',type='POINT')
    light.color=(1.,.381,.106)
    light.shadow_soft_size=.055
    ob=bpy.data.objects.new('夜宴 · 案头光',light)
    bpy.context.collection.objects.link(ob)
    ob.parent=parent
    ob.location=(x,y,z+.193)
    for f in (4208,*range(4209,4376,3),4376,4377):
        t=1. if 4209<=f<=4376 else .001
        h=1.+.147*cos(.43*f)+.061*sin(.651*f)
        wick.location.z=z+.165+(-3. if t<.1 else 0.)
        wick.keyframe_insert('location',frame=f)
        wick.scale=(t,t,t*h)
        wick.rotation_euler.y=.197*sin(f*.533)
        wick.keyframe_insert('scale',frame=f)
        wick.keyframe_insert('rotation_euler',frame=f)
        light.energy=2.43*h*t
        light.keyframe_insert('energy',frame=f)


def _late_servings(p,z):
    """Dinner has been under way for a while when the lamp is brought out."""
    _wine(p,-.624,.041,z)
    for x,y,r in ((-.606,.019,.062),(-.176,.303,.035),(.205,.292,.032),(.136,-.251,.029)):
        p.lathe((x,y,z+.00024),[(r-.003,0),(r,.00036),(r+.0025,0)],'酒',n=29)
    _plate(p,0,0,z,.976)
    # The platter has turned, bringing the untouched shoulder to the near end.
    start=len(p.verts)
    _chicken(p,z,carved=True)
    rotation=Euler((0,0,1.207)).to_matrix()
    for k in range(start,len(p.verts)):
        p.verts[k]=rotation@Vector(p.verts[k])
    _plate(p,.607,-.016,z,.609)
    _plums(p,.607,-.016,z,remaining=True)
    _bowl(p,.334,.038,z,1.19,'浅青釉')
    _pickles(p,.334,.038,z-.021,remaining=True)
    _bowl(p,-.334,-.029,z,1.23,'青瓷')
    _soup(p,-.334,-.029,z-.023,remaining=True)
    # The ladle has been set down against a different side of the bowl.
    _ladle(p,z-.022,.318,used=True)
    seats = [(-.431,-.273,.884,'青瓷',-.192,-.309,-.591,-.249),
             (-.365,.229,.924,'浅青釉',-.154,.25,-.539,.052),
             (.408,-.273,.868,'浅青釉',.103,-.308,.584,.356),
             (.432,.254,.907,'青瓷',.251,.323,.624,-.186)]
    for i,(x,y,scale,clay,u,v,tx,a) in enumerate(seats):
        _bowl(p,x,y,z,scale,clay)
        _rice(p,x,y,z,.088*scale,(.62,1.07,.731,.546)[i],remaining=True)
        _cup(p,u,v,z,(.011,.006,.014,.009)[i])
        if i!=1:
            _sticks(p,z,tx,a,1 if y>0 else -1)
        else:
            # Tips resting across the far rim. The thicker ends touch first.
            d=Vector((.913,.406,0))
            for j in (-1,1):
                a=Vector((x,y+j*.009,z+.088*scale+.0042))
                start=a-d*.112+Vector((0,0,.0015))
                end=a+d*.121-Vector((0,0,.0015))
                p.rod(start,end,.0053,'榆木',.0029,n=10)
                p.rod(start,start.lerp(end,.061),.00542,'漆',.00526,n=10)
            p.box((tx,.211,z+.007),(.065,.023,.014),'木胎',.004)
        for k in range(7):
            x0=x+p.rand.uniform(-.077,.081)
            y0=y+(.094 if y>0 else -.094)+p.rand.uniform(-.008,.009)
            p.oval((x0,y0,z+.002),(.004,.002,.002),'黍饭',(0,0,p.rand.random()*tau),n=6)
    # Drops from the spoon and a scatter of herbs beside the platter.
    for _ in range(18):
        x,y=p.rand.uniform(-.291,-.146),p.rand.uniform(-.202,-.173)
        p.oval((x,y,z+.00042),(.0042,.0026,.00057),'酱汁',(0,0,p.rand.random()*pi),n=7)
    for _ in range(8):
        x,y=p.rand.uniform(-.116,.069),p.rand.uniform(-.237,-.202)
        p.beam((x,y,z+.0016),(x+.011,y+p.rand.uniform(-.007,.007),z+.0016),.0031,.0029,
               p.rand.choice(('葱叶','姜丝')),.0006)


def _ladle(p,z,turn,used=False):
    v=Vector((cos(turn),sin(turn),0))
    c=Vector((-.334,-.029,z+.093))+v*(.028 if used else .063)
    tip=c+v*.165+Vector((0,0,.079 if used else .059))
    p.oval(c,(.033,.022,.006),'漆',(0,-.16,turn),n=16)
    p.oval(c+Vector((0,0,.0041)),(.027,.017,.0026),'酱汁',(0,-.16,turn),n=12)
    p.beam(c+v*.025+Vector((0,0,.002)),tip,.013,.007,'漆',.0028)
    p.beam(tip-v*.033-Vector((0,0,.012)),tip,.0138,.0074,'朱漆',.002)


def _sticks(p,z,table_x,angle,side):
    p.box((table_x,.211*side,z+.007),(.065,.023,.014),'木胎',.004)
    for j in (-1,1):
        x0 = table_x+angle*.174+.014*j
        x1 = table_x-angle*.057+.008*j
        p.rod((x0,.369*side,z+.00534),(x1,.138*side,z+.02242),.0053,'榆木',.0029,n=10)
        p.rod((x0,.369*side,z+.00534),(x0-(x0-x1)*.042,.3593*side,z+.00606),
              .0054,'漆',.0052,n=10)


def _on_cut(obj,night):
    """Swap independent mesh transforms at the edit, also in the Metal cache."""
    # The table is already visible across the pond before the villagers meet
    # the visitor. Lay it only on the cut to 设酒, and clear it at first light.
    first,last=(4209,4376) if night else (3228,4208)
    for f,shown in ((first-1,False),(first,True),(last,True),(last+1,False)):
        obj.location.z=0. if shown else -3.
        obj.keyframe_insert('location',frame=f)
    action=obj.animation_data.action
    for curve in action.layers[0].strips[0].channelbag(obj.animation_data.action_slot).fcurves:
        for key in curve.keyframe_points:
            key.interpolation='CONSTANT'


def _first_servings(p,z):
    rand = p.rand.uniform
    _wine(p,-.606,.019,z)
    for x,y in ((-.591,-.006),(-.185,.274),(.151,-.284)):
        r = .056 if x<-.4 else .029
        p.lathe((x,y,z+.00014),[(r-.002,0),(r,.00035),(r+.004,0)],'酒',n=24)
    _ladle(p,z,2.26)
    for i in range(15):
        x = (-.39 if i<11 else -.326)+p.rand.gauss(0,.028)
        y = min(-.324,max(-.39,p.rand.gauss(-.357,.015)))
        p.oval((x,y,z+.002),(.004,.002,.002),'黍饭',(0,0,rand(0,tau)),n=6)
    _plate(p,0,0,z,.976)
    _chicken(p,z)
    _plate(p,.607,-.016,z,.609)
    _plums(p,.607,-.016,z)
    _bowl(p,.329,.036,z,1.19,'浅青釉')
    _pickles(p,.329,.036,z)
    _bowl(p,-.334,-.029,z,1.23,'青瓷')
    _soup(p,-.334,-.029,z)
    seats = [(-.445,-.268,.884,'青瓷',-.207,-.281,-.618,-.112),
             (-.359,.246,.924,'浅青釉',-.176,.303,-.535,.158),
             (.392,-.291,.868,'浅青釉',.136,-.251,.559,.248),
             (.445,.256,.907,'青瓷',.205,.292,.657,-.091)]
    for index,(x,y,scale,clay,u,v,table_x,angle) in enumerate(seats):
        side = 1 if y>0 else -1
        _bowl(p,x,y,z,scale,clay)
        _rice(p,x,y,z,.088*scale,(.683,1.14,.781,.946)[index])
        _cup(p,u,v,z,(.021,.016,.015,.02)[index])
        _sticks(p,z,table_x,angle,side)


def feast(loc, yaw=0):
    """酒食案。The 1.58 × .82 m top is .38 m off the ground."""
    def create(coll):
        table = Part(7526)
        for i in range(4):
            table.box((0,(i-1.5)*.205,.356),(1.58,.204,.048),'榆木',.004)
        # Hairline marks left by repeated scrubbing along the grain.
        for i in range(72):
            x,y=table.rand.uniform(-.757,.743),table.rand.uniform(-.395,.392)
            if min(abs(y-j*.205) for j in (-1,0,1))<.011:
                continue
            length=table.rand.uniform(.015,.084)
            tip=min(.784,x+length)
            table.face(table.loop([(x,y,.38014),(tip,y+table.rand.uniform(-.004,.004),.38014),
                                  (x+.005,y+.00074,.38014)]),table.rand.choice(('浅墨','陈草','旧竹')))
        for s in (-1,1):
            table.box((0,s*.374,.298),(1.49,.036,.072),'梁木')
            table.box((s*.677,0,.303),(.059,.734,.078),'梁木')
            table.box((s*.694,0,.024),(.083,.78,.048),'朽木',.011)
            for t in (-1,1):
                table.beam((s*.694,t*.335,.04),(s*.669,t*.317,.348),.069,.062,'朽木')
                table.beam((s*.689,t*.325,.158),(s*.481,t*.325,.32),.044,.043,'榆木')
                table.rod((s*.689,t*.352,.286),(s*.689,t*.365,.286),.011,'木胎')
        table.mesh('榆木矮案',coll)
    scene = _instance('设酒杀鸡作食',create,loc,yaw)
    # The static tabletop is instanced. These two mesh children must remain
    # outside the collection so the exporter samples their transform tracks.
    for night in (False,True):
        p=Part(3197 if night else 1218)
        (_late_servings if night else _first_servings)(p,.38)
        dish=p.mesh('灯下余馔' if night else '青釉鸡头壶、双耳杯和四人饭食')
        dish.parent=scene
        _on_cut(dish,night)
    _supper_lamp(.079,.292,.38,scene)
    return scene

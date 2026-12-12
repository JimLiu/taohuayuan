"""武陵渔舟与桃源居民。Coordinates are metres, Z up. All actors face -Y except the boat (+Y).

The .npz archives contain fitted head, eye and hand meshes and facial motion deltas. See faces/SOURCES.md for credits.
Mesh parts are batched by role to keep large scenes responsive.
"""
from functools import lru_cache
from math import sin, cos, pi, sqrt, exp
from pathlib import Path
from random import Random
import bpy
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent
TAU = 2 * pi
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
NAMES = dict(fisher="武陵渔人", elder="村老", man="乡人", woman="村妇", child="垂髫", official="郡吏")
HEIGHTS = dict(fisher=1.72, elder=1.65, man=1.72, woman=1.62, child=1.18, official=1.74)


def attach(name, parent=None, data=None):
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    if data is None:
        obj.empty_display_size = .12
    return obj


def material(name, rgb, texture=None, surface='linen', rough=.75):
    label = '武陵 · ' + name
    if label in bpy.data.materials:
        return bpy.data.materials[label]
    m = bpy.data.materials.new(label)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    tree = m.node_tree
    link = tree.links.new
    bs = tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Base Color'].default_value = (*rgb, 1)

    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode' + kind)
        n.location = x, y
        return n

    def multiply(socket, amount, x=0):
        v = node('MixRGB', x-480, 280)
        v.blend_type = 'MULTIPLY'
        v.inputs[0].default_value = 1
        link(socket, v.inputs[1])
        if isinstance(amount, tuple):
            v.inputs[2].default_value = (*amount, 1)
        else:
            v.inputs[2].default_value=(1,1,1,1)
            link(amount, v.inputs[2])
        return v.outputs[0]

    if surface == 'hull':
        # UV plank strips follow the sheer curve. The lowest 12 cm are wet.
        model = 'weathered_planks'
        def maps(suffix,y):
            tex = node('TexImage',-1210,y)
            path = ROOT.parent/'assets-src'/'polyhaven'/model/(model+'_'+suffix+'_1k.jpg')
            tex.image = bpy.data.images.load(str(path),check_existing=True)
            if suffix != 'diff':
                tex.image.colorspace_settings.name='Non-Color'
            return tex.outputs['Color']
        sep=node('SeparateXYZ',-1000,-690)
        link(node('TexCoord',-1210,-660).outputs['Object'],sep.inputs[0])
        film=node('MapRange',-785,-620)
        link(sep.outputs['Z'],film.inputs[0])
        for i,val in enumerate((.03,.125,.43,1)):
            film.inputs[i+1].default_value=val
        film.interpolation_type='SMOOTHSTEP'
        col=multiply(maps('diff',380),rgb,-325)
        link(multiply(col,film.outputs[0]),bs.inputs['Base Color'])
        gloss=node('Math',-371,-151)
        gloss.operation='MULTIPLY'
        link(maps('rough',92),gloss.inputs[0])
        link(film.outputs[0],gloss.inputs[1])
        link(gloss.outputs[0],bs.inputs['Roughness'])
        normal=node('NormalMap',-340,-398)
        normal.inputs['Strength'].default_value=.59
        link(maps('nor_gl',-205),normal.inputs['Color'])
        link(normal.outputs[0],bs.inputs['Normal'])
        return m
    if texture:
        tex = node('TexImage', -1040, 320)
        tex.image = bpy.data.images.load(str(ROOT / 'faces' / texture), check_existing=True)
        link(multiply(tex.outputs[0], rgb), bs.inputs['Base Color'])
        if surface in ('eyes', 'brow'):
            link(tex.outputs['Alpha'], bs.inputs['Alpha'])
            return m
    if surface == 'skin':
        bs.inputs['Subsurface Weight'].default_value = .09
        bs.inputs['Subsurface Scale'].default_value = .002
    if surface in ('linen', 'hair'):
        bs.inputs['Sheen Weight'].default_value = .18 if surface == 'linen' else .065
        bs.inputs['Sheen Roughness'].default_value = .45
    texcoords = node('TexCoord', -1580, -110)
    coord = texcoords.outputs['Object']
    if surface == 'linen':
        coord = texcoords.outputs['Generated']
    if surface == 'wood':
        stretch = node('VectorMath', -1330, 0)
        stretch.operation = 'MULTIPLY'
        stretch.inputs[1].default_value = (2.0, .09, 4.0)
        link(coord, stretch.inputs[0])
        coord = stretch.outputs[0]
    grain = node('TexNoise', -810, -150)
    link(coord, grain.inputs[0])
    grain.inputs['Scale'].default_value = {'wood': 36, 'linen': 410, 'skin': 920, 'hair': 370}.get(surface, 175)
    grain.inputs['Detail'].default_value = 2.5
    bump = node('Bump', -370, -120)
    bump.inputs['Strength'].default_value = .32 if surface != 'skin' else .19
    bump.inputs['Distance'].default_value = {'wood': .002, 'skin': .00027}.get(surface, .0006)
    if surface=='linen':
        # Two slightly distorted threads at right angles. Rest coordinates
        # keep the weave attached to the costume during bending.
        threads=[]
        for axis,y in [('X',-475),('Z',-830)]:
            wave=node('TexWave',-1240,y)
            wave.bands_direction=axis
            wave.inputs['Scale'].default_value=375
            wave.inputs['Distortion'].default_value=1.38
            wave.inputs['Detail Scale'].default_value=.42
            link(coord,wave.inputs[0])
            threads.append(wave.outputs[0])
        height=node('Math',-861,-545)
        height.operation='MULTIPLY_ADD'
        for i,source in enumerate(threads+[grain.outputs[0]]):
            link(source,height.inputs[i])
        link(height.outputs[0],bump.inputs['Height'])
        bump.inputs['Distance'].default_value=.00022
    else:
        link(grain.outputs[0], bump.inputs['Height'])
    link(bump.outputs[0], bs.inputs['Normal'])
    if not texture:
        dye = node('TexNoise', -1170, 300)
        link(coord, dye.inputs[0])
        dye.inputs['Scale'].default_value = 15 if surface != 'wood' else 6
        dye.inputs['Detail'].default_value = 5
        ramp = node('ValToRGB', -835, 305)
        a, b = ramp.color_ramp.elements
        a.position, b.position = .15, .84
        a.color = (*[c * (.32 if surface == 'wood' else .64) for c in rgb], 1)
        b.color = (*[c * 1.5 for c in rgb], 1)
        link(dye.outputs[0], ramp.inputs[0])
        link(ramp.outputs[0], bs.inputs['Base Color'])
    return m


class Parts:
    """One Blender mesh for a collection of lofted rings, ribbons and cordage."""
    def __init__(self):
        self.v, self.f, self.m, self.idx = [], [], [], []

    def patch(self, mat, rows, loop=False, caps=False):
        start = len(self.v)
        n = len(rows[0])
        off = len(self.f)
        for j, points in enumerate(rows):
            self.v.extend(points)
            if j:
                base = start + (j - 1) * n
                for k in range(n if loop else n - 1):
                    i = base + k
                    b = base + (k+1) % n
                    self.f.append((i, b, b+n, i+n))
        if caps:
            self.f.append(tuple(reversed(range(start, start+n))))
            if caps!='bottom':
                self.f.append(tuple(range(len(self.v)-n, len(self.v))))
        if mat not in self.m:
            self.m.append(mat)
        self.idx.extend([self.m.index(mat)] * (len(self.f)-off))

    def tube(self, mat, points, radii, n=8):
        points = [V(p) for p in points]
        rows = []
        side = None
        for j, p in enumerate(points):
            axis = (points[min(j+1,len(points)-1)] - points[max(0,j-1)]).normalized()
            if side is None or abs(axis.dot(side)) > .99:
                side = X if abs(axis.x) < .85 else Y
            side = (side - axis*side.dot(axis)).normalized()
            cross = axis.cross(side)
            r = radii[j] if isinstance(radii, (tuple, list)) else radii
            rows.append([p + r * (cos(t)*side + sin(t)*cross) for t in angles(n)])
        self.patch(mat, rows, True, True)

    def ball(self, mat, centre, radii, n=16, rot=None):
        rx, ry, rz = radii
        centre = V(centre)
        rows = []
        for j in range(n//2+1):
            a = pi * (j/(n//2)-.5) * .99
            vs = [V((rx*cos(t)*cos(a), ry*sin(t)*cos(a), rz*sin(a))) for t in angles(n)]
            rows.append([centre + (rot @ v if rot else v) for v in vs])
        self.patch(mat, rows, True, True)

    def finish(self, name, parent, smooth=True, sub=0):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.v, [], self.f)
        for m in self.m:
            data.materials.append(m)
        data.polygons.foreach_set('material_index', np.asarray(self.idx, dtype=np.int32))
        if smooth:
            data.polygons.foreach_set('use_smooth', np.ones(len(self.f), dtype=bool))
        obj = attach(name, parent, data)
        if sub:
            mod = obj.modifiers.new('细分', 'SUBSURF')
            mod.levels = mod.render_levels = sub
        return obj


@lru_cache(None)
def angles(n):
    return tuple(i*TAU/n for i in range(n))


@lru_cache(None)
def portraits():
    with np.load(ROOT / 'faces' / 'portraits.npz') as archive:
        return dict(archive)


@lru_cache(None)
def expressions():
    """CC0 faceunits fitted to the cropped skin and the weighted eye meshes."""
    with np.load(ROOT / 'faces' / 'expressions.npz') as archive:
        return dict(archive)


def loop_keys(obj, samples, period, name):
    """Absolute, editable poses. Metal uses the same order, including UV seams."""
    for i, xyz in enumerate(samples):
        key = obj.shape_key_add(name=f'{name} · {i:03}', from_mix=False)
        key.data.foreach_set('co', np.asarray(xyz, dtype=np.float32).ravel())
        key.interpolation = 'KEY_LINEAR'
        if i == 0:
            keys = obj.data.shape_keys
            keys.use_relative = False
    for frame, value in ((1, 0), (period+1, key.frame)):
        keys.eval_time = value
        keys.keyframe_insert('eval_time', frame=frame)
    repeat(keys, True)


# A question and an answer share the same time base to avoid talking over
# each other. These gestures accompany the narrator, with a pause for breath.
EXCHANGE = 392


def exchange_look(frame):
    """Brief looks at one another, between addresses to the whole table."""
    def pulse(cue, rise, fall):
        dt=(frame-cue+.5*EXCHANGE)%EXCHANGE-.5*EXCHANGE
        return exp(-(dt/(rise if dt<0 else fall))**2)
    return pulse(3437,15,15)+pulse(3628,19,16)+pulse(3709,18,11)


def expression(kind, frame):
    elder = kind == 'elder'
    frame = frame % EXCHANGE

    def pulse(cue, width, decay=None):
        dt = (frame - cue + EXCHANGE*.5) % EXCHANGE - EXCHANGE*.5
        return exp(-(dt/(decay if dt > 0 and decay else width))**2)

    def hold(begin, end, ramp):
        dt = (frame-begin+EXCHANGE*.5) % EXCHANGE-EXCHANGE*.5
        return exp(-(max(0, -dt, dt-(end-begin))/ramp)**2)

    # A fast downstroke, longer reopening, and an offbeat micro-saccade.
    if elder:
        blink = pulse(3424,1.45,2.5)+pulse(3496,1.7,2.9)+pulse(3596,1.9,3.2)+pulse(3738,1.9,3.5)
        down = hold(3738,3755,8) + .45*hold(3494,3501,3)
        look = -.41 + .34*down + .26*hold(3449,3461,2.3)
        speak = hold(3420,3452,6) + hold(3468,3506,5)
        t = TAU * (frame-3406)/EXCHANGE
        interest = pulse(3421,13,17)+pulse(3475,8)+.48*pulse(3563,17)
        smile = .068*pulse(3411,13,25)
        grief = pulse(3750,22,24)
    else:
        blink = pulse(3786,1.55,2.4)+pulse(3856,1.5,2.4)+pulse(3972,1.8,2.7)+pulse(4078,1.45,3.2)
        down = hold(3780,3788,5) + .7*hold(3884,3897,4)
        look = .40 - .32*down - .29*hold(3830,3846,2.5)
        speak = hold(3999,4041,5) + hold(4051,4086,4)
        t = TAU * (frame-3998)/EXCHANGE
        interest = pulse(3795,11,21)+pulse(3867,10)+.6*pulse(3988,9)
        smile = .096*pulse(3831,23)
        grief = .6*pulse(4120,27)
    attention=exchange_look(frame+(4 if elder else 1))*(1-min(1.,down))
    look+=((-.758 if elder else .78)-look)*attention
    jaw = (.078 + .051*sin(t*47) + .031*sin(t*28+.41)+.018*cos(t*69))*speak
    jaw = max(0, jaw) + .038*grief
    weights = {'jawOpen':jaw, 'mouthPucker':.071*speak*(1+cos(34*t)),
               'mouthFunnel':jaw*.54, 'browInnerUp':.055+.34*grief+.19*interest}
    for side in ('Left','Right'):
        near = side == 'Left'
        weights.update({
            'eyeBlink'+side: (.618 if elder else .692)*blink,
            'eyeWide'+side: (.245*interest+(.092+.177*grief if elder else .046))*(1-blink),
            'eyeSquint'+side: .066*grief+.025+.025*sin(t*5),
            'eyeLookDown'+side: .55*down*(1-blink),
            'eyeLookUp'+side: (.14*interest+(.103*grief if elder else 0))*(1-blink),
            ('eyeLookIn' if (look < 0) == near else 'eyeLookOut')+side: abs(look)*(1-blink),
            'browOuterUp'+side: (.22 if near else .14)*interest,
            'browDown'+side: .025+.12*grief+.068*speak*(1+sin(8*t)),
            'mouthSmile'+side: smile*(1 if near else .83),
            'mouthFrown'+side: .16*grief,
            'cheekSquint'+side: smile+.038*speak,
        })
    return weights


def age_lines(part, scalp, uvs, tint, tex):
    """Submillimetre forehead and eye creases, following each expression.
    Barycentric weights keep the UV and motion registered to the same skin.
    """
    skin = material('面容 · 皱纹',tuple(.64*c for c in tint),tex+'.jpg','skin',.63)
    d=portraits()
    ids,weights=[],[]
    def crease(path,width):
        rows,line_uv=[],[]
        winding=(1,-1) if path[0][0]<path[-1][0] else (-1,1)
        for j, (x,z) in enumerate(path):
            row=[]
            for s in winding:
                t=j/(len(path)-1)
                v=z+s*width*(.08+.92*sin(pi*t))
                pt,_,idx,_=scalp.ray_cast((x,-.24,v),Y,.18)
                if pt is None:
                    raise ValueError('Missing skin beneath a crease')
                face=d['faces'][idx]
                p=np.array([part.v[i] for i in face])[:,[0,2]]
                # Work in the tangent projection of the forehead, not its UV.
                for corners in ([0,1,2],[2,3,0]):
                    bary=np.linalg.solve(np.vstack((p[corners].T,[1,1,1])),[x,v,1])
                    if min(bary)>-.001:
                        break
                ids.append(face[corners])
                weights.append(bary)
                uv=bary @ d['uv'][idx][corners]
                line_uv.append(uv)
                row.append(pt-Y*.00016)
            rows.append(row)
        start=len(part.v)
        nf=len(part.f)
        part.patch(skin,rows)
        quads=np.asarray(part.f[nf:])-start
        uvs.append(np.asarray(line_uv,dtype=np.float32)[quads])
    for j in range(3):
        path=[]
        for t in np.linspace(-1,1,30):
            x=t*(.029+.004*j)
            z=-.062-.0073*j-.0037*t*t+.00047*cos(12*t+j)+.0009*sin(7*t+.35)
            path.append((x,z))
        crease(path,.00022+.00004*j)
    for side in (-1,1):
        for j in range(3):
            crease([(side*(.043+.012*t),-.114-j*.0017+(.0054-.004*j)*t+.00028*sin(t*8+j))
                    for t in np.linspace(0,1,10)],.00021)
    return np.array(ids),np.asarray(weights,dtype=np.float32)


def watch_mood(frame):
    """Reorient the eyes before the chin rises and follow a blossom upriver."""
    def pulse(cue, rise, fall):
        dt=(frame-cue+48)%96-48
        return exp(-(dt/(rise if dt<0 else fall))**2)
    look=pulse(800,24,22)
    turn=pulse(784,5,24)
    blink=pulse(778,1.42,2.38)
    sweep=.13+.42*look+.17*turn-.27*pulse(816,2.5,9)
    lift=.08+.4*look-.19*pulse(794,2.7,5.6)
    smile=pulse(814,15,20)
    return {'jawOpen':.069*look,'eyeBlinkLeft':blink*.691,'eyeBlinkRight':blink*.683,
            'eyeLookOutLeft':sweep*(1-blink),'eyeLookInRight':sweep*(1-blink),
            'eyeLookUpLeft':lift*(1-blink),'eyeLookUpRight':lift*(1-blink),
            'browInnerUp':.37*turn+.116*look,
            'browOuterUpLeft':.39*look,'browOuterUpRight':.21*look,
            'eyeWideLeft':(.26*look+.14*turn)*(1-blink),'eyeWideRight':.248*look*(1-blink),
            'mouthSmileLeft':.15*smile,'mouthSmileRight':.103*smile,
            'cheekSquintLeft':.22*smile,'cheekSquintRight':.16*smile}


def reply_mood(frame):
    """Catch the villager's eye, speak a short answer, then bow again."""
    def pulse(cue, rise, fall):
        dt=(frame-cue+64)%128-64
        return exp(-(dt/(rise if dt<0 else fall))**2)
    blink=pulse(3116,1.48,2.3)+pulse(3160,1.7,3.12)
    down=pulse(3162,8.7,17)
    look=.32-.53*pulse(3112,5,7)-.25*down
    friendly=pulse(3142,21,18)
    emphasis=pulse(3127,6,11)
    jaw=.147*pulse(3128,4,3.7)+.109*pulse(3139,3,4)+.097*pulse(3150,2.8,3.7)
    mood={'jawOpen':jaw,'mouthFunnel':.38*jaw,'mouthPucker':.072*pulse(3135,5,4),
          'browInnerUp':.176*friendly+.16*emphasis}
    for side in ('Left','Right'):
        near=side=='Left'
        mood.update({
            'eyeBlink'+side: (.68 if near else .692)*blink,
            'eyeWide'+side: (.18*friendly+.19*emphasis)*(1-blink),
            'eyeSquint'+side:.043+.16*down,
            'eyeLookDown'+side:.53*down*(1-blink),
            'eyeLookUp'+side:(.162*friendly+.095*emphasis)*(1-blink),
            ('eyeLookIn' if (look<0)==near else 'eyeLookOut')+side: abs(look)*(1-blink),
            'browOuterUp'+side: ((.24 if near else .34)*emphasis+.103*friendly),
            'mouthSmile'+side:(.14 if near else .112)*friendly,
            'cheekSquint'+side:.127*friendly,
        })
    return mood


def act_face(kind,obj,beard,creases,reaction):
    if reaction=='punt':
        cycle,mood_at,label=96,watch_mood,'远望'
    elif reaction=='greet':
        cycle,mood_at,label=128,reply_mood,'回礼'
    else:
        cycle,mood_at,label=EXCHANGE,lambda frame:expression(kind,frame),'辞答'
    def poses():
        units=expressions()
        vs=np.asarray([v.co[:] for v in obj.data.vertices],dtype=np.float32)
        n=len(vs)-len(creases[0])
        indices,weights=creases
        for i in range(0,cycle+1,2):
            mood=mood_at(i)
            delta=np.zeros_like(vs[:n])
            for channel,gain in mood.items():
                if gain>.0001:
                    delta+=units[channel]*gain
            acted=vs.copy()
            acted[:n]+=delta
            acted[n:]+=(delta[indices]*weights[:,:,None]).sum(1)
            yield acted
    if not obj.data.shape_keys:
        loop_keys(obj,poses(),cycle,'眉眼 · '+label)
    # Meshes are shared between actors. Each lower beard has its own pivot.
    for i in range(0,cycle+1,2):
        jaw=mood_at(i)['jawOpen']
        beard.location=(0,.021*jaw,-.029*jaw)
        beard.keyframe_insert('location',frame=i+1)
    repeat(beard,True)


def fine_hair(part, scalp, uvs, kind, lash_index, brow_index):
    """Replace cutout eyebrow and eyelash cards in close-ups with individual
    tapered hairs, following the same fitted skin and blinking eyelids.
    """
    elder=kind=='elder'
    soft=kind in ('child','woman')
    rng=Random(1901 if elder else 477)
    ids,weights=[],[]
    nf=len(part.f)
    dark=material('鬓丝 · 细绒',(.026,.013,.007),surface='hair',rough=.76)
    pale=material('银丝 · 细绒',(.142,.115,.094),surface='hair',rough=.68)
    tint=material('鬓丝 · 薄绒',(.067,.032,.014),surface='hair',rough=.73)
    light=material('鬓丝 · 松褐',(.118,.066,.033),surface='hair',rough=.76) if soft else tint
    brows=np.asarray(part.v[brow_index:])
    lashes=np.asarray(part.v[lash_index:brow_index])
    def grow(p0,p1,anchor,weight,axis,thickness,hair):
        # Each pair of vertices travels with one anchor. The ends stay
        # attached to the skin even at the fastest part of a blink.
        ids.extend([anchor]*4)
        weights.extend([weight]*4)
        delta=axis*thickness
        part.patch(hair,[[p0-delta,p0+delta],[p1-.14*delta,p1+.14*delta]])
    for sign in (-1,1):
        for j in range(198):
            t=(j+rng.random())/198
            x=sign*(.011+t*(.034 if soft else .039))
            u=np.exp(-np.square((brows[:,0]-x)/.004))
            z=(brows[:,2]*u).sum()/u.sum()
            z+=.00235+.00213*sin(t*pi)+(.00044*sign+.00016)*cos(8*t)
            z+=rng.uniform(-.0031,.00226)*(1-.33*t)*(.75 if soft else 1.)
            length=rng.uniform(.00289,.00695)
            dx=length*(.51+.47*t)*sign
            dz=length*(.56-.801*t)+rng.uniform(-.00127,.00135)
            p0,_,idx,_=scalp.ray_cast((x,-.24,z),Y,.18)
            p1=scalp.ray_cast((x+dx,-.24,z+dz),Y,.18)[0]
            if p0 is None or p1 is None:
                continue
            face=portraits()['faces'][idx]
            dv=np.linalg.norm(np.array([part.v[i] for i in face])-p0[:],axis=1)
            ii=np.argsort(dv)[:3]
            w=1/np.maximum(dv[ii],.0001)
            tone=rng.choice((dark,tint,tint,tint,pale,pale) if elder else (dark,dark,dark,tint))
            if soft:tone=rng.choice((dark,tint,tint,light,light))
            grow(p0-Y*.00023,p1-Y*rng.uniform(.0005,.0011),face[ii],w/w.sum(),
                 V((-dz,0,dx)).normalized(),rng.uniform(.00016,.00033)*(1-.17*t)*(.77 if soft else 1),tone)
        # Follow two open arcs from the lacrimal duct to the outer canthus.
        for upper,chain,n in ((True,[31,32,33,52,53,49,48,47,46],59),
                              (False,[25,35,36,37,38,39,40,41],24)):
            for j in range(n):
                t=(j+rng.random())/n
                s=t*(len(chain)-1)
                ix=int(s)
                u=s-ix
                a,b=chain[ix],chain[ix+1]
                if sign<0:
                    a+=len(lashes)//2
                    b+=len(lashes)//2
                p=V(lashes[a]).lerp(V(lashes[b]),u)
                extent=rng.uniform(.0016,.0043)*(.68+.42*t)
                if upper:
                    tip=p+extent*V((sign*(.14+.43*t),-.94,.28+.11*sin(52*t)))
                else:
                    tip=p+extent*V((sign*.17,-.39,-.39))
                grow(p,tip,[lash_index+a,lash_index+b,lash_index+b],[1-u,u,0],
                     X,rng.uniform(.00009,.00018) if upper else .000097,dark if upper else tint)
    uvs.append(np.zeros((len(part.f)-nf,4,2),dtype=np.float32))
    return np.asarray(ids),np.asarray(weights,dtype=np.float32)


def face(kind, parent, speaking=False, scholar=False, reaction=None):
    animated=speaking or reaction
    identity = NAMES[kind] if not scholar else '寻访者'
    label = '面容 · ' + identity + (' · 对坐' if speaking else {'punt':' · 远望','greet':' · 回礼'}.get(reaction,''))
    if label in bpy.data.meshes and not speaking:
        obj=attach(label,parent,bpy.data.meshes[label])
        beard=groom(kind,parent,None,identity,scholar)
        if reaction=='greet':
            teeth='上齿 · '+label
            attach(teeth,parent,bpy.data.meshes[teeth])
        if reaction:
            act_face(kind,obj,beard,None,reaction)
        return
    key = {'woman':'female-young', 'elder':'male-old', 'child':'male-child'}.get(kind, 'male-young')
    tex = {'elder':'old_lightskinned_male_diffuse2', 'fisher':'middleage_lightskinned_male_diffuse2',
           'woman':'young_lightskinned_female_diffuse3'}.get(kind, 'young_lightskinned_male_diffuse3')
    tint = {'elder':(.66,.83,.93), 'woman':(.89,.825,.78), 'child':(.91,.82,.74),
            'fisher':(.566,.476,.418)}.get(kind, (.81,.708,.596))
    skull = material('面容 · ' + identity, tint, tex+'.jpg', 'skin', .58)
    eyes = material("瞳", (.86,.83,.78), 'brown_eye.png', 'eyes', .22)
    part, d, uv = Parts(), portraits(), []
    for group, mat in [('',skull), ('eye',eyes), ('lash',None), ('brow',None)]:
        suffix = '-'+group if group else ''
        prefix = group+'-' if group else ''
        vs = d[key+suffix].copy()
        if kind in ('official','fisher'):
            amt = .19 if kind == 'official' else .497
            vs = vs*(1-amt) + d['male-old'+suffix]*amt
        if scholar:
            vs = .62*vs + .38*d['male-young'+suffix]
        vs = vs[:,[0,2,1]] * [.1,-.1,.1]
        vs[:,0] *= 1.048 if scholar else (.977 if kind=='elder' else 1)
        # Roll the cut edge of the clavicles into the collar. Retain the
        # neck's diameter where it emerges from the robe during a head turn.
        if not group:
            x,y,z=vs.T
            radius=np.maximum(np.hypot(x,y),.0001)
            blend=np.clip((-z-.203)/.027,0,1)
            blend=blend**2*(3-2*blend)
            size=.0525-.022*np.clip((-z-.248)/.038,0,1)
            size+=.0024*np.sin(4*np.arctan2(x,-y)+.5)*(1-blend)
            vs[:,:2]*=((1-blend)+blend*size/radius)[:,None]
            # Sculpt the nasolabial fold and cheek planes on the adult base.
            front=np.clip((-y-.088)/.017,0,1)
            if kind in ('elder','fisher'):
                v=(-z-.135)/.058
                nasolabial=(.0172+.017*v+.0018*np.sin(pi*v))
                valley=np.exp(-np.square((abs(x)-nasolabial)/.0031))
                cheek=np.exp(-np.square((abs(x)-nasolabial-.008)/.009))
                y+=front*(.00126 if kind=='elder' else .00081)*(valley-.7*cheek)*np.exp(-np.square((v-.54)/.42))
                bag=np.exp(-np.square((abs(x)-.031)/.014))
                y+=front*bag*.00083*np.sin((z+.124)*445)*np.exp(-np.square((z+.126)/.006))
            if kind in ('fisher','elder','official','man'):
                h=z+(.099 if kind=='elder' else .096)
                ridge=np.exp(-np.square((abs(x)-.031)/.018))
                y-=front*ridge*.00172*np.exp(-np.square(h/.007))
                y+=front*ridge*.00077*np.exp(-np.square((h-.009)/.004))
            scalp = BVHTree.FromPolygons(vs.tolist(), d['faces'].tolist())
        if group in ('lash','brow'):
            if group=='lash':
                lash_index=len(part.v)
            else:
                brow_index=len(part.v)
            part.v.extend(vs.tolist())
            continue
        part.f.extend((d[prefix+'faces']+len(part.v)).tolist())
        part.idx.extend([len(part.m)] * len(d[prefix+'faces']))
        part.v.extend(vs.tolist())
        part.m.append(mat)
        uv.append(d[prefix+'uv'])
    creases=fine_hair(part,scalp,uv,kind,lash_index,brow_index)
    if kind=='elder':
        detail=age_lines(part,scalp,uv,tint,tex)
        creases=tuple(np.concatenate(pair) for pair in zip(creases,detail))
    from portraits import refine
    creases=refine(part,uv,d,creases)
    obj = part.finish(label, parent)
    obj.data.uv_layers.new(name="面部 UV").data.foreach_set('uv', np.concatenate(uv).ravel())
    skin_tones(obj,kind,skull,scholar)
    beard = groom(kind, parent, scalp, identity, scholar)
    if speaking or reaction=='greet':
        # Only a narrow sliver of the upper incisors catches light during speech.
        enamel=material('釉质 · 牙',(.314,.255,.18),surface='skin',rough=.49)
        teeth=Parts()
        lip=V(part.v[537])
        for side in (-1,1):
            for i in range(3):
                x=.0039+i*.0073
                q=lip+V((side*x,.0056+17*x*x,.00302+.00053*i))
                teeth.ball(enamel,q,(.0042,.0028,.005),10)
        teeth.finish('上齿 · '+label,parent)
    if animated:
        act_face(kind,obj,beard,creases,reaction)


def scalp_layout(kind, scholar):
    """Forehead, receding temples, sideburns, ear notch and lower nape."""
    old=kind=='elder'
    origin=V((0,-.029 if old else -.042,-.095))
    # Control rings are in head space. The width of the temple notch narrows
    # towards the ear. A slightly offset peak breaks the centre symmetry.
    knots=[(0,1.119),(.154,1.066),(.368,1.014),(.49,1.049),(.69,1.196),
           (.862,1.307),(1.045,1.412),(1.17,1.457),(1.252,1.597),(1.37,1.482),
           (1.515,1.492),(1.641,1.555),(1.775,1.708),(1.954,2.061),(2.27,2.314),
           (2.687,2.474),(pi,2.523)]
    def hairline(t):
        a=abs((t+pi)%TAU-pi)
        for k in range(len(knots)-1):
            x,left=knots[k]
            y,right=knots[k+1]
            if a<=y:break
        u=(a-x)/(y-x)
        m=.41*(right-knots[max(0,k-1)][1])
        n=.41*(knots[min(len(knots)-1,k+2)][1]-left)
        v=left+(right-left)*u*u*(3-2*u)+u*(1-u)*(m*(1-u)-n*u)
        if old:
            v-=(.091 if scholar else .122)*max(0,cos(t))
            v-=.069*exp(-((a-.55)/.23)**2)
        elif kind in ('woman','child'):
            # Rounder juvenile hairline, and a side part above the temple
            # for the woman wearing a low, pinned coil.
            blend=max(0,cos(t))**3
            shape=1.164+.264*a*a if kind=='child' else 1.097+.224*a*a+.072*sin(4*t-.6)
            v+=(shape-v)*blend
        elif kind=='official':
            v-=.077*max(0.,cos(t))**2
        elif kind=='man':
            v+=.038*sin(t*5.3)*max(0,cos(t))
        return v+.023*sin(t*8+.13)+.009*sin(t*21-.42)+.007*cos(t*38)
    return origin,hairline


def skin_tones(obj,kind,skull,scholar):
    """Under-colour at the roots, including whiskers moving with the jaw."""
    origin,hairline=scalp_layout(kind,scholar)
    points=np.array([v.co[:] for v in obj.data.vertices],dtype='f')
    def ramp(x):
        x=np.clip(x,0.,1.)
        return x*x*(3-2*x)
    x,y,z=points.T
    a,b,c=(points-np.array(origin)).T
    edges=np.array([hairline(q) for q in np.arctan2(a,-b)])
    gap=np.arctan2(np.hypot(a,b),c)-edges
    regrowth=ramp((.131-gap)/.197)*ramp((z+.153)/.035)
    old=kind=='elder'
    tone=np.ones((*x.shape,4),dtype='f')
    tone[:,:3]-=regrowth[:,None]*((.395,.383,.323) if old else (.523,.509,.477))
    if kind in ('fisher','elder','official'):
        # A diffuse transition under the short first rows of facial hair.
        f=ramp((-y-.061)/.037)
        u=abs(x)/.061
        chin=f*ramp((-.189-z+.022*u*u)/.014)*ramp((.97-u)/.37)
        upper=f*ramp((z+.178+.011*u)/.008)*ramp((-.157-z+.008*u)/.013)*ramp((.61-u)/.23)
        jaw=f*ramp((u-.56)/.221)*ramp((-.17-z+.027*u**2)/.028)*ramp((z+.209)/.026)
        shade=np.clip(chin*.53+upper*.53+jaw*.24,0,.62)
        tone[:,:3]-=shade[:,None]*((.585,.565,.504) if old else (.796,.683,.584))
    if kind in ('fisher','elder','man','official','woman'):
        h=z+(.101 if old else .097)-.0031*np.sin(pi*(abs(x)-.011)/.041)
        brow=np.exp(-(h/.0056)**2)*ramp((-y-.083)/.019)*ramp((abs(x)-.008)/.01)*ramp((.058-abs(x))/.015)
        tone[:,:3]-=brow[:,None]*(.277,.295,.31)
    layer=obj.data.color_attributes.new(name='毛根',type='FLOAT_COLOR',domain='POINT')
    layer.data.foreach_set('color',np.clip(tone,.14,1.).ravel())
    tree=skull.node_tree
    if not tree.nodes.get('发根底色'):
        bs=tree.nodes['Principled BSDF']
        src=bs.inputs['Base Color'].links[0].from_socket
        tint=tree.nodes.new('ShaderNodeVertexColor')
        tint.location=(-573,581)
        tint.layer_name='毛根'
        node=tree.nodes.new('ShaderNodeMixRGB')
        node.name='发根底色'
        node.blend_type='MULTIPLY'
        node.location=(-247,441)
        node.inputs[0].default_value=1.
        tree.links.new(src,node.inputs[1])
        tree.links.new(tint.outputs['Color'],node.inputs[2])
        tree.links.new(node.outputs[0],bs.inputs['Base Color'])


def tied_hair(kind,scholar,obj,palette,rng):
    tie=material('束发带',(.089,.022,.013))
    for side in ([-1,1] if kind=='child' else [0]):
        loc=V((side*.061,-.018,.029 if not side else -.014))
        if kind=='woman':loc+=V((0,.073,-.066))
        elif kind=='fisher':loc+=V((0,.019,-.006))
        size=.042 if kind=='woman' else .022 if side else .0245 if kind=='fisher' else .031
        tilt=Matrix.Rotation(.138,3,'Y') @ Matrix.Rotation(-.197,3,'X')
        def transform(v):return loc+size*(tilt @ V(v))
        # A gathered stalk, then a broad twisted lock coiled into itself.
        base=transform((0,0,-.917))
        obj.tube(palette[1],[base,loc],(.67*size,.74*size),21)
        obj.ball(palette[2],loc,(.634*size,.737*size,.623*size),18,tilt)
        def centre(t):
            a=TAU*2.08*t+.85
            h=-.619+1.336*t+.149*sin(2*a-.87)
            w=.441+.219*sin(t*pi)-.293*max(0.,(t-.813)/.187)
            return transform((w*cos(a),1.216*w*sin(a),h))
        stations=62 if kind in ("elder","fisher") else 43
        path=[centre(i/stations) for i in range(stations+1)]
        thickness=[size*(.358+.083*sin(i*.283)+.116*sin(pi*i/stations)) for i in range(stations+1)]
        thickness[-6:]=[size*r for r in (.336,.312,.262,.186,.136,.072)]
        obj.tube(palette[2],path,thickness,16)
        # Follow the torsion of the lock. Adjacent filaments separate and
        # regroup before they disappear into the next coil.
        for j,a in enumerate(angles(64 if kind in ("elder","fisher") else 37)):
            pts=[]
            radius=rng.uniform(.00014,.00043)
            phase=rng.uniform(-.047,.047)
            for i,pos in enumerate(path):
                t=i/stations
                d=(path[min(i+1,stations)]-path[max(0,i-1)]).normalized()
                n=d.cross(Z).normalized()
                b=d.cross(n)
                v=a+4.82*t+.142*sin(t*14.+j*.23)+phase
                offset=thickness[i]*(1.009+.034*sin(a*7+i*.234))
                pts.append(pos+offset*(n*cos(v)+b*sin(v)))
            obj.tube(rng.choice(palette[1:5]),pts,radius,3)
        for i in range(4):
            path=[transform((.702*cos(a),.727*sin(a),-.89+i*.066+.044*sin(a+1))) for a in (*angles(25),0)]
            obj.tube(tie,path,size*.056,7)
        if kind=='woman' or scholar or kind=='elder':
            pin=material('木簪',(.143,.062,.024),surface='wood')
            start=transform((-1.65,-.06,-.299))
            tip=transform((1.57,.036,.143))
            obj.tube(pin,[start,tip],[.0013,.0035],8)
            obj.ball(pin,tip,(.0057,.005,.0055),12)


def groom(kind, parent, scalp, identity, scholar):
    label = '束发 · ' + identity
    chin = '胡须 · ' + identity
    if label in bpy.data.meshes:
        attach(label, parent, bpy.data.meshes[label])
        return attach(chin,parent,bpy.data.meshes[chin]) if chin in bpy.data.meshes else None

    rng = Random(identity)
    grey = kind == 'elder'
    base = (.073,.066,.057) if grey and not scholar else (.042,.037,.032) if scholar else (.016,.010,.007)
    tag = '霜鬓' if grey else '乌发'
    palette = [material(tag+(' · 访客' if scholar else '')+str(i),tuple(c*a for c in base),
                        surface='hair',rough=.71-.035*i)
               for i,a in enumerate((.41,.63,.87,1.24,1.69,2.56))]
    hair=palette[2]
    obj,beard=Parts(),Parts()
    origin,hairline=scalp_layout(kind,scholar)
    def point(t,polar,thick):
        radial=V((sin(t)*sin(polar),-cos(t)*sin(polar),cos(polar)))
        loc=scalp.ray_cast(origin,radial,.19)[0]
        if loc is None:loc=origin+.088*radial
        return loc+radial*thick
    count=142 if kind in ("elder","fisher") else 115
    noise=[rng.uniform(-.009,.009) for i in range(count)]
    def lock(a,u,variation=0):
        part=.045*sin(3*a+1.3)
        twist=.285*u+.057*sin(3.3*u)*sin(5*a)+part*sin(u*pi)
        t=a+twist
        angle=.006+(1-u)*(hairline(a)+variation)
        wave=.00196*sin(a*17+u*2)+.00116*sin(a*39-u*4)+.0009*sin(a*27+u*2.7)
        thick=.00047+.0125*sin(min(1,u)*2.394)**1.2+wave*min(1,u*8)
        if u==0:thick=-.00067
        return point(t,angle,thick)
    rows=[]
    for u in (0,.013,.026,.051,*[i/22 for i in range(2,23)]):
        rows.append([lock(a,u,noise[i]) for i,a in enumerate(angles(count))])
    edge=material(tag+' · 过渡'+identity,base,surface='hair',rough=.699)
    tree=edge.node_tree
    layer=tree.nodes.new('ShaderNodeVertexColor')
    layer.layer_name='毛晕'
    layer.location=(-280,380)
    tree.links.new(layer.outputs['Color'],tree.nodes['Principled BSDF'].inputs['Base Color'])
    obj.patch(edge,rows,True)
    # Fade the first few millimetres from scalp tone to dense coverage.
    skin=(.153,.108,.075) if grey else (.171,.093,.062)
    tints=[]
    dye=Random(identity+' · roots')
    for j,row in enumerate(rows):
        for k,v in enumerate(row):
            f=(1,.749,.472,.18,.046)[j] if j<5 else 0.
            f=min(1.,f*dye.uniform(.58,1.18))
            value=dye.uniform(.887,1.14)
            tints.append([f*a+(1-f)*b*value for a,b in zip(skin,base)])
    # Comb coherent bundles toward the knot. The roots part asymmetrically.
    for j,a in enumerate(angles(count)):
        light=rng.choice((1,2,2,2,3,3,4,5) if grey else (1,2,2,2,3,4))
        for f in ((.05,.51,.79) if kind in ("elder","fisher") else (.078,.68)):
            lift=rng.uniform(.00031,.00129)
            thickness=rng.uniform(.000154,.000474)
            shade=light if rng.random()<.61 else rng.choice((1,2,3,4))
            pts=[]
            radii=[]
            for k,row in enumerate(rows[::2]):
                w=f+.71*sin(.43*k+j*.54)*sin(k*pi/12)
                x=(j+int(w//1))%count
                q=row[x].lerp(row[(x+1)%count],w%1)
                pts.append(q+(q-origin).normalized()*lift*sin(k*pi/12))
                radii.append(thickness*(.164+.92*sin(k*pi/12)**.56))
            obj.tube(palette[shade],pts,radii,3)
        # Sparse, tapered baby hairs straddle the surface. Every root and
        # bend is projected onto the actual forehead, never an ideal ellipsoid.
        for i in range(10 if cos(a)>.05 else 2):
            t=a+rng.uniform(-.024,.026)
            start=hairline(t)+rng.triangular(-.012,.108,.023)
            if i in (2,3):start+=rng.uniform(.012,.047)
            run=rng.uniform(.14,.297)
            dx=rng.uniform(-.078,.064)-.061*sin(t*3)
            sweep=rng.uniform(-.019,.023)
            radius=rng.uniform(.000102,.000241)
            if i==0:radius*=1.51
            strand=[]
            for u in (0,.23,.53,.78,1.):
                phi=t+dx*u+sweep*sin(pi*u)
                polar=start-run*u
                h=-.00013+.00068*sin(pi*u)+.00138*u*u
                strand.append(point(phi,polar,h))
            obj.tube(palette[rng.choice((1,2,2,3,3,4,5))],strand,
                     [radius*.314,radius*.65,radius,radius*.88,radius*.14],3)
    # Sparse temple wisps originate beneath the dense cap. They curve
    # around the preauricular notch and taper out over the cheek.
    for side in (-1,1):
        for i in range(93 if kind in ("woman","child") else 122):
            a=rng.triangular(.945,1.41,1.204)
            depth=rng.uniform(.137,.34)
            top=hairline(a*side)-depth
            end=(1.752 if kind in ("woman","child") else 1.901)-.81*abs(a-1.22)+rng.uniform(-.224,.113)
            sweep=rng.uniform(-.007,.092)
            bend=rng.uniform(-.062,.061)
            points=[]
            for u in (0,.196,.41,.674,.856,1.):
                t=(a+sweep*u+bend*sin(pi*u))*side
                z=top+(end-top)*u
                points.append(point(t,z,.0031*(1-u)**1.06+.00018))
            r=rng.uniform(.000104,.00038)
            obj.tube(rng.choice(palette[1:5]),points,[r*.61,r,r*.91,r*.7,r*.44,.000037],3)
    if kind!='official':
        tied_hair(kind,scholar,obj,palette,rng)
    if kind in ('fisher','elder','official'):
        rng=Random(identity+' · 须')
        whiskers=palette
        if kind=='fisher':
            brown=(.052,.027,.014)
            whiskers=[material('须发 · 棕'+str(i),tuple(k*q for q in brown),surface='hair',rough=.68)
                      for i,k in enumerate((.33,.49,.72,1.02,1.42,2.31))]
        lip_z=-.185 if grey and not scholar else -.179
        def follicle(x,z):
            p=scalp.ray_cast((x,-.24,z),Y,.18)[0]
            if p is None or p.y>-.069:return None
            return p
        # Sparse hairs at the philtrum curl away from the lips. Shorten the
        # ends on the younger fisherman so they do not hang over the jaw.
        for i in range(363):
            sign=rng.choice((-1,1))
            x=sign*rng.uniform(.0008,.027)
            t=abs(x)/.026
            z=lip_z+.0118-.0079*t*t+rng.uniform(-.0031,.0037)
            root=follicle(x,z)
            if root is None:continue
            dx=sign*rng.uniform(.0028,.0075)+x*.093
            length=(.0052+(.022 if grey else .0093)*t*t)*rng.uniform(.51,1.19)
            sweep=rng.uniform(-.0012,.0012)
            lift=rng.uniform(.0031,.0057)
            pts=[]
            for u in (0,.26,.51,.78,1):
                v=V((dx*u+sweep*sin(u*pi),.00064-lift*u-.0017*sin(pi*u),-length*u**1.19))
                p=root+v
                if u>.1 and u<.92:
                    skin=follicle(p.x,p.z)
                    if skin is not None:p.y=min(p.y,skin.y-.00077)
                pts.append(p)
            r=rng.uniform(.000128,.000334) if grey else rng.uniform(.000134,.000254)
            obj.tube(rng.choice(whiskers[:5]),pts,[r*.49,r,r*.89,r*.62,.000028],3)
        for i in range(136):
            x0=rng.uniform(-.038,.038)
            t=abs(x0)/.039
            z0=lip_z-.021+.011*t**1.86+rng.uniform(-.009,.004)
            wave=rng.uniform(-.00194,.00194)
            length=rng.uniform(.062,.097)*(1-.846*t**1.78)
            if scholar:length*=.62
            if not grey:length*=.259
            shade=rng.choice((0,1,1,1,2,2,3,3,4))
            for j in range(6):
                x=x0+rng.uniform(-.003,.003)
                root=follicle(x,z0+rng.uniform(-.005,.004))
                if root is None:continue
                run=length*rng.uniform(.647,1.178)
                dx=-x*(.384 if grey else .118)+wave+rng.uniform(-.0029,.0029)
                dy=(-.013 if grey else .00064)+rng.uniform(-.004,.003)
                curl=rng.uniform(-.0017,.0017)
                pts=[]
                for u in (0,.136,.314,.533,.789,1.):
                    p=root+V((dx*u+wave*sin(5*u)+curl*sin(7*u),
                           .00071+dy*u-.00477*sin(u*pi)+curl*sin(u*7),-run*(.81*u+.19*u*u)))
                    if 0<u<.48:
                        hit=follicle(p.x,p.z)
                        if hit:p.y=min(p.y,hit.y-.000516)
                    pts.append(p)
                r=rng.uniform(.000215,.000446) if grey else rng.uniform(.000125,.000314)
                tone=whiskers[shade if j<4 else rng.randrange(6)]
                beard.tube(tone,pts,[r*.48,r,r*.88,r*.73,r*.45,.000039],3)
        # Fine stubble over the jaw and beneath the lower lip. The roots
        # remain embedded even as the mouth opens on a strong vowel.
        for i in range(1230):
            x=rng.uniform(-.052,.052)
            u=abs(x)/.052
            z=lip_z-.015+.016*u**1.75+rng.uniform(-.013,.0021+.011*u**3)
            if u>.53 and rng.random()<u*.48:continue
            if u<.4 and z>lip_z-.011:continue
            root=follicle(x,z)
            if root is None:continue
            length=rng.uniform(.0022,.008)*(1-.614*u)
            dx=-.025*x+rng.uniform(-.00092,.001)
            v=V((dx,-.0017,-length))
            r=rng.uniform(.000107,.000235)
            beard.tube(rng.choice(whiskers[1:]),[root+Y*.00037,root+v*.61,root+v],[.55*r,r,.000023],3)
    style=obj.finish(label,parent).data
    attr=style.color_attributes.new(name='毛晕',type='FLOAT_COLOR',domain='POINT')
    hues=np.ones((len(style.vertices),4),dtype='f')
    hues[:len(tints),:3]=tints
    attr.data.foreach_set('color',hues.ravel())
    if beard.v:
        return beard.finish(chin,parent)


def straw():
    return [material('稻草'+str(i),(.36*s,.212*s,.080*s),surface='straw') for i,s in enumerate((.42,.74,1.,1.31))]


def hat(parent):
    name = '箬笠 · 竹篾'
    if name in bpy.data.meshes:
        return attach(name,parent,bpy.data.meshes[name])
    mats, p, rng = straw(), Parts(), Random(27)

    def cone(t, r, h=0):
        return V((.91*r*cos(t),.91*r*sin(t)-.035,.102-.53*r+.004*sin(t*6)*r/.3+h))
    p.patch(mats[1], [[cone(t, r) for t in angles(96)] for r in [.31,.15,.027,.003]],True)
    for t in angles(180):
        r = .31+rng.uniform(-.004,.003)
        p.tube(rng.choice(mats[1:]),[cone(t,i,.001) for i in (r,.22,.11,.022)],[.004,.004,.002,.0008],4)
    for r in [.308,.306,.274,.22,.18,.12,.06,.024]:
        p.tube(mats[0 if r<.3 else 2],[cone(t,r,.0045) for t in (*angles(80),0)], .002 if r<.3 else .004,6)
    # Wind a two-strand cord past each ear, along the jaw and under the chin.
    # The central bend follows the underside of the mandible behind the beard.
    arch=[(.099,-.036,.032),(.093,-.052,-.028),(.083,-.063,-.082),
          (.073,-.069,-.123),(.068,-.075,-.151),(.062,-.082,-.176),
          (.056,-.088,-.191),(.045,-.091,-.203),(.031,-.093,-.213),
          (.016,-.093,-.219),(0,-.093,-.221)]
    path=[V(q) for q in arch]+[V((-x,y,z)) for x,y,z in reversed(arch[:-1])]
    for _ in range(2):
        path=[path[0]]+[a.lerp(b,f) for a,b in zip(path,path[1:]) for f in (.25,.75)]+[path[-1]]
    for sign in (-1,1):
        strand=[]
        twist=0.
        for i,c in enumerate(path):
            line=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
            cross=line.cross(Y).normalized()
            twist+=(c-path[max(i-1,0)]).length*407.
            strand.append(c+.00068*sign*(cross*cos(twist)+line.cross(cross)*sin(twist)))
        p.tube(mats[0 if sign>0 else 1],strand,.00143,6)
    p.ball(mats[0],(0,-.035,.094),(.024,.024,.009))
    return p.finish(name,parent)


def cape(parent):
    """Split reeds over a woven shoulder cape, gathered on a bound neckline."""
    name='蓑衣 · 草缕'
    edge='蓑衣 · 掩臂'
    if name in bpy.data.meshes:
        attach(name,parent,bpy.data.meshes[name])
        return attach(edge,parent,bpy.data.meshes[edge])
    p,front,rng=Parts(),Parts(),Random(271)
    reeds=[material('陈草 · 蓑丝'+str(i),c,surface='straw',rough=.85) for i,c in enumerate((
           (.086,.049,.021),(.114,.063,.024),(.146,.082,.038),(.19,.111,.049),
           (.212,.145,.069),(.239,.162,.083),(.282,.191,.083),(.319,.219,.12)))]
    gap=.57
    def drape(t,u,lift=0):
        # Slope continuously outwards over the clavicle and drop more steeply
        # down the back. Higher rows overhang the knots of each row below.
        rear=.5-.5*cos(t)
        q=1-exp(-9*u)
        length=.118+.435*rear**1.47+.019*sin(5*t-.37)+.036*sin(3*t+.65)
        r=.088+.165*q+.036*u+.009*cos(6*t)*u
        d=.081+.081*q+.046*u
        z=.551-.078*(1-exp(-7*u))-length*max(0,u-.081)**1.35
        z+=.006*sin(3*t)+.004*sin(9*t+u*2)
        normal=V((sin(t)*q,-cos(t)*q,1-.87*q)).normalized()
        offset=.006*(.74*cos(t*12+u*3)+.41*sin(t*22-u))*q+lift
        return V((r*sin(t),-d*cos(t),z))+normal*offset
    def angle(t,u):
        return t+(.5-.5*cos(t))*.043*sin(u*6+2.1*t)
    ts=[gap+(TAU-2*gap)*i/114 for i in range(115)]
    # End the woven backing short of the loose reeds at the upper arm.
    rows=[]
    def backing(t,fraction):
        length=.824-.366*exp(-((t-1.25)/.67)**2)
        u=fraction*length
        return drape(angle(t,u),u)
    for j in range(20):
        rows.append([backing(t,j/19) for t in reversed(ts)])
    p.patch(reeds[1],rows)
    for k,(lo,hi,count) in enumerate(((0,.27,163),(.076,.401,215),(.18,.563,236),
                                       (.33,.715,248),(.497,.869,269),(.674,1.,270))):
        for j in range(count):
            t=gap+(j+rng.random())*(TAU-2*gap)/count
            t+=rng.uniform(-.026,.026)
            start=lo+rng.uniform(-.014,.016) if k else rng.uniform(0,.02)
            stop=hi+rng.uniform(-.072,.083)+.048*sin(t*7+2*k)+.03*cos(t*13-4*k)
            if j%11==0:
                stop+=rng.uniform(.02,.146)
            stop=max(stop,start+.171)
            skew=rng.uniform(-.058,.054)+.044*sin(12*t+2*k)
            amount=rng.uniform(.0022,.0046)
            value=rng.choice((1,2,2,3,3,4,4,5,6,7))
            roll=rng.uniform(-.61,.62)
            flare=rng.uniform(.003,.024)
            h=rng.uniform(-.002,.003)
            sections=[]
            for jx in range(7):
                v=jx/6
                u=start+(stop-start)*v
                a=angle(t,u)+skew*v+.009*sin(8*v+7*t)
                elevation=.004+.0038*(5-k)+h+v**2*flare
                elevation*=.33+.67*(1-exp(-16*u))
                c=drape(a,u,elevation)
                tangent=V((cos(a),sin(a),0))
                normal=V((sin(a),-cos(a),.16+1.32*exp(-12*u))).normalized()
                spin=roll+.28*sin(6*v+t*7)
                width=amount*(1-.78*v**3)
                w=(tangent*cos(spin)+normal*sin(spin))*width
                sections.append([c-w,c+normal*width*.48,c+w])
            piece=front if t<1.78 else p
            piece.patch(reeds[value],sections)
            # Fine free ends between the broader, faceted reeds.
            if j%4==0:
                points=[row[1]+V((.003*cos(t),.003*sin(t),.002)) for row in sections[1:]]
                points[-1]+=V((.007*sin(t),-.008*cos(t),-.027*rng.random()))
                piece.tube(reeds[rng.randrange(2,8)],points,[.0008,.0012,.001,.00084,.00065,.00009],3)
    # Bundles along the shoulder yoke are held under two braided cords.
    for k,u in enumerate((.021,.134)):
        for q in range(3):
            pts=[]
            for i in range(256):
                t=gap+.015+(TAU-2*gap-.03)*i/255
                a=TAU*q/3+.99*i
                pts.append(drape(angle(t,u),u+.008*cos(a),(.019,.027)[k]+.0026*sin(a)))
            p.tube(reeds[(1,3,4)[q]],pts,.0029,4)
    for i in range(47):
        t=gap+.013+(TAU-2*gap-.026)*i/46
        pts=[drape(t+.012*sin(a),.114+.057*cos(a),.021+.012*sin(a))
             for a in (*angles(12),0)]
        p.tube(reeds[1],pts,.0016,4)
    for side in (-1,1):
        t=gap if side>0 else TAU-gap
        for j in range(2):
            p.tube(reeds[j+1],[drape(t,.098,.024),(.079*side,-.15,.459),
                    (.044*side,-.159,.424),(.006*side,-.171,.395-.006*j)],.0031,5)
    p.ball(reeds[2],(.003,-.167,.393),(.014,.009,.015),10)
    for side in (-1,1):
        p.tube(reeds[1],[(0,-.174,.39),(.013*side,-.172,.364),(.017*side,-.157,.314+.018*side)],
               [.0039,.0031,.0012],5)
    p.finish(name,parent)
    return front.finish(edge,parent)


def drape_shoulder(obj, count, period, offset):
    """Lift only the reeds which are draped over the high poling arm."""
    obj.data=obj.data.copy()
    base=np.array([v.co[:] for v in obj.data.vertices],dtype=np.float32)
    upper=np.array([.182,0,.402])
    def smooth(x):
        x=np.clip(x,0,1)
        return x*x*(3-2*x)
    x,y,z=base.T
    # Leave the neck binding fixed, easing the reeds outward over the elbow.
    free=smooth((.553-z)/.092)*smooth((.061-y)/.138)
    def poses():
        for j in range(count+1):
            phase=TAU*j/count+offset
            hip,lean,twist=body_pose('punt',phase)
            rot=spine(lean,twist)
            pivot,axis,_=punt_axis(phase)
            grip=pivot+axis*(.432-.048*cos(phase))
            shoulder=hip+rot @ V(upper)
            elbow=arm_elbow(shoulder,grip,1)
            high=smooth(((rot.transposed() @ (elbow-hip)).z-.31)/.22)
            motion=np.array([.024+.019*high,.009*high,.008+.067*high])
            yield base+free[:,None]*motion
    loop_keys(obj,poses(),period,'肩头 · 提篙')


def profile(p, mat, rings, fold=.008, n=48, *, drape=None):
    """Each section gives height, width, depth, and optional longitudinal offset."""
    rows = []
    for z,w,d,*cy in rings:
        row = []
        for t in angles(n):
            if drape is not None:
                row.append(drape(t,z,w,d,cy[0] if cy else 0))
                continue
            f = fold * (sin(10*t+z*4.7)+.54*sin(17*t+z*7)+.4*sin(23*t+z*5.2))
            row.append(V(((w+f)*sin(t), (cy[0] if cy else 0)-(d+f)*cos(t),z+.61*f)))
        rows.append(row)
    p.patch(mat, rows,True,True)


def _drape(kind,pose,variation):
    """A cut shared by both layers of the hem, fixed in the wearer's hips."""
    loose=pose in ('walk','punt','work')
    seated=pose in ('kneel','sit')
    long=kind in ('woman','elder','official') and not loose and not seated
    phase={'woman':.45,'man':2.34,'child':1.26}.get(kind)
    phase=.83+phase+.96*(variation or 0) if phase is not None else .47
    def point(t,z,w,d,y):
        x,c=sin(t),cos(t)
        front=max(0,c)
        fall=min(1,max(0,(.022-z)/(.65 if long else .208)))
        # Broad unequal valleys, with secondary pleats drifting off bias.
        a=t+.054*sin(3*t+phase)+.083*sin(2*t-.4)+.26*z
        f=(.008*sin(5*a+phase)+.006*cos(8*a-.46*phase)
           +.0036*sin(12*a-3*z+.35*phase)+.0019*cos(16*t-4*z))
        f*=.31+(.88 if loose else 1.56)*min(1,fall*1.75)
        # Diagonal lay of the overlapping front, eased out at the waist.
        edge=x+.52+.48*z
        f+=.011*front**2*min(1,fall*3)*(
              exp(-((edge-.14)/.17)**2)-exp(-((edge+.034)/.104)**2))
        dip=.009*sin(2*t+phase)+.005*cos(3*t-.21*phase)+.28*f
        if seated:
            # Span the knees, drop between the thighs, lift the corners
            # just off the mat. No changes to the seated hip animation.
            fold=front**4
            f*=.68
            d-=.031*fold+.021*fall
            w-=.019*fall
            z+=fall*(.016+.46*dip)-.032*fold*(1.-fall)
            if pose=='kneel':
                z-=.081*max(0,1-abs(z+.032)/.128)
        else:
            # Keep the upper edge under the sash when the torso twists.
            tuck=max(0,1-abs(z-.008)/.072)
            w+=.015*tuck
            d+=.023*tuck
            if pose=='work':
                # The forward knee supports a working coat. Pull the
                # leading panel up and over it, leaving the rear free.
                knee=max(0,cos(t-.51))**3
                pull=min(1,max(0,(.041-z)/.103))
                y-=pull*(.093*knee+.025*front**2)
                w+=.016*pull
                y-=.046*fall*max(0,-c)
                z+=fall*(.114*knee-.038*(1.-front)+dip)
            elif loose:
                # Clearance for the full stride and split boat stance.
                pull=min(1,max(0,(.015-z)/.084))
                y-=.020*front*pull+.034*fall*max(0,-c)
                w+=pull*(.014-.021*fall*x*x)
                if pose=='punt':
                    w+=.021*max(0,cos(t-.94))**5*pull
                else:
                    f*=1-.83*x*x
                    w+=pull*(.038*front**2-.026*abs(x)**5)
                    y+=pull*(.038*front**22-.015*front**2)
                z+=fall*(dip-.027+.029*front**2)
            else:
                w-=fall*(.032 if long else .029)
                d-=fall*(.018 if long else .025)
                length=.023 if kind=='woman' else .053 if long else .036
                z+=fall*(dip-length+.017*x**4)
                # Close fit where the relaxed hands brush the side seams.
                hip=min(1,max(0,(.036-z)/.106))*min(1,max(0,(.60+z)/.21))
                f*=1.-.89*hip*x*x
                w-=hip*x*x*(.054 if long else .020)
                if -.082<z<.022:
                    w=max(w,min(.211,.204-.16*z))
                if not long:
                    d+=.016*hip*front
        return V(((w+f)*x,y-(d+f)*c,z))
    return point


def costume(kind, pose, torso, skirt, variation, scholar=False):
    p = Parts()
    mat = material
    pal = dict(fisher=(.142,.126,.096), woman=(.245,.089,.059), elder=(.27,.239,.177),
               child=(.25,.145,.064), man=(.125,.166,.15), official=(.04,.062,.091))
    dye = {'man':[(.206,.175,.123),(.047,.079,.108)], 'woman':[(.187,.253,.204),(.294,.166,.108)],
           'child':[(.082,.154,.159),(.285,.092,.052)]}
    cloth = dye[kind][variation-1] if variation and kind in dye else pal[kind]
    label = NAMES[kind]+(str(variation) if variation and kind in dye else '')
    if scholar:
        label,cloth = '访客',(.092,.125,.149)
    robe = mat('衣 · '+label,cloth)
    trim = mat('领 · '+label,tuple(c*.45 for c in cloth))
    silk = mat('素绢',(.464,.394,.297))
    sash = mat('缁带',(.068,.041,.022))
    lower = mat('靛染',(.042,.078,.091)) if kind in ('fisher','elder','woman') else trim
    female = kind=='woman'
    width = .163 if female else .181
    # Sample both sides of each lapel on the same tailored chest surface.
    # A small normal offset separates the piping, lining and folded outer cloth.
    sections = [(-.042,.202,.132),(.033,width+.008,.132),(.081,width,.121),
                (.144,width,.13),(.164,width+.008,.136),(.177,width+.013,.140),
                (.192,width+.012,.141),(.212,width+.007,.141),(.246,width+.013,.143),
                (.297,.201,.147),(.36,.211,.144),(.405,.221,.135),
                (.438,.228,.125),(.461,.226,.118),(.478,.208,.107),
                (.496,.174,.098),(.512,.139,.091),(.534,.102,.077),
                (.549,.077,.067),(.554,.054,.047)]
    # Ease the shoulder curve before lofting it. Hard changes in the slope
    # of individual rings otherwise leave a band across the clavicle.
    knots,ww,dd = np.asarray(sections).T
    levels=np.linspace(-.106,.640,747)
    kernel=np.exp(-np.square(np.arange(-40,41)/19.5))
    kernel/=kernel.sum()
    widths,depths=(np.convolve(np.interp(levels,knots,a),kernel,mode='same').tolist()
                  for a in (ww,dd))
    def radius(z):
        r=z*1000+106
        i=int(r)
        f=r-i
        return (widths[i]+f*(widths[i+1]-widths[i]),depths[i]+f*(depths[i+1]-depths[i]))
    def tailor(t,z,lift=0):
        a,b = radius(z)
        peak = exp(-((z-.185)/.054)**2)
        f = (.0018+.0023*peak)*(sin(9*t-z*3.8)+.6*sin(17*t-z*5.2)+.47*cos(23*t+z*2.7))
        f += (.002+.002*peak)*sin(85*z+5*sin(3*t)+2*cos(7*t))*exp(-((z-.25)/.128)**2)
        # Folds below the armpits radiate towards the sash.
        f += .0037*sin(12*t+z*22.4)*sin(t)**2*exp(-((z-.322)/.114)**2)
        loosen=min(1,max(0,(z-.452)/.096))
        z-=.024*max(0,cos(t))**5*loosen*loosen
        return V(((a+f+lift)*sin(t),-(b+f+lift)*cos(t),z))
    zs = [-.042,.023,.087]+[.114+.011*i for i in range(41)]
    p.patch(robe,[[tailor(t,z) for t in angles(60)] for z in zs],True,'bottom')
    # A rolled, closed undercollar follows the shoulder pitch. Its inner return
    # disappears beneath the neck even when the head turns to the other guest.
    neck=[]
    for r,h in ((.022,.530),(.039,.557),(.052,.566),(.059,.568),(.062,.566),
                (.066,.562),(.073,.554),(.078,.541),(.074,.513)):
        neck.append([V((r*sin(t),-.96*r*cos(t),h-.007*cos(t)-.025*max(0,cos(t))**3))
                     for t in reversed(angles(68))])
    inner=mat("衣襟 · "+label,tuple(min(.49,c*1.38) for c in cloth))
    p.patch(inner,neck,True)
    p.tube(silk,neck[3]+[neck[3][0]],.0015,5)
    inset=[]
    for j in range(25):
        u=j/24
        z=.37+.183*u
        span=.009+.573*u**1.28
        inset.append([tailor(span*i/8,z,.0023) for i in range(-8,9)])
    p.patch(inner,inset)
    for side in (-1,1):
        line=[(.541,pi),(.543,2.52),(.545,1.94),(.545,1.51),(.54,1.19),
              (.533,.871),(.517,.584),(.497,.404),(.462,.273),(.417,.147),(.372,0)]
        if side>0:
            line.extend([(.307,-.249),(.243,-.52),(.189,-.816),(.141,-1.078)])

        seam = []
        for (z0,a0),(z1,a1) in zip(line,line[1:]):
            for j in range(5):
                t=j/5
                seam.append((z0+(z1-z0)*t,a0+(a1-a0)*t))
        seam.append(line[-1])
        for i in range(4):
            seam = seam[:1]+[(.25*(a[0]+b[0])+.5*c[0],.25*(a[1]+b[1])+.5*c[1])
                    for a,c,b in zip(seam,seam[1:],seam[2:])]+seam[-1:]
        def ribbon(point,w,extra=0):
            z,a=point
            u=min(1,max(0,(a-.46)*1.13))
            angle = (a-(1-u)*w*.80/radius(z)[0])*side
            z+=w*(.573+.324*u)
            elevation=.0055+.0022*cos((w+.002)*59)+extra
            if side==1:
                elevation += .008*exp(-((z-.358)/.061)**2)
            # Turn the exposed edge back into the robe at the shoulder.
            if w<-.024 or w>.029:
                elevation-=.016
            return tailor(angle,z,elevation+.005*u)
        for mat,ws in ((trim,(-.026,-.023,-.021,-.017,-.01,0,.009,.017,.019)),
                       (silk,(.019,.023,.026,.028,.0286,.030))):
            p.patch(mat,[[ribbon(pt,w)
                          for w in ws[::side]] for pt in seam])
        p.tube(trim,[ribbon(pt,-.022) for pt in seam],.0017,5)
        p.tube(robe,[ribbon(pt,-.018,.001) for pt in seam],.00074,4)
        p.tube(silk,[ribbon(pt,.027) for pt in seam],.0012,5)
    for a,b,m,w in [(.022,.146,sash,.037),(.061,.075,trim,.04),(.115,.131,trim,.04)]:
        profile(p,m,[(a,width+w,.146+w*.3),((a+b)/2,width+w-.002,.146+w*.3),(b,width+w,.146+w*.3)],.002)
    p.ball(sash,(.082,-.151,.115),(.041,.026,.029))
    for j in range(5):
        xx=.06+j*.011
        p.tube(trim,[(xx-.009,-.152,.144),(xx,-.178,.122),(xx+.004,-.176,.106),(xx+.008,-.155,.087)],.0055,6)
    for i in [0,1]:
        p.patch(sash, [[(.076+w+.04*sin(t*3+i),-.156-.025*t+.005*cos(74*w),.116-t*(.23+i*.105))
                       for w in (-.017,0,.017)] for t in (0,.2,.4,.6,.8,1)])
    # The tailoring is rigid in torso space. Reuse it across actors.
    name='交领 · 束带 · '+label
    if name in bpy.data.meshes:
        attach(name,torso,bpy.data.meshes[name])
    else:
        p.finish(name,torso)
    p=Parts()
    drape=_drape(kind,pose,variation) if pose!='sit' and bpy.context.scene.get('willow_landing') else None
    def binding(rings,fold,n=48):
        if drape is None:
            profile(p,trim,rings,fold,n)
            return
        # The binding follows the very same folds and pulls as the
        # outer layer, including at the scooped working hem.
        rim=[V((sin(t),-cos(t),0))*.0027 for t in angles(n)]
        p.patch(trim,[[p.v[i].lerp(p.v[n+i],u)+rim[i] for i in range(n)]
                      for u in (-.04,.61)],True,True)
    if pose not in ('sit','kneel'):
        if kind in ('woman','official','elder') and pose not in ('work','punt','walk'):
            hem = -.801 if female else -.692
            profile(p,lower if female else robe,
                    [(hem,.337,.284,-.047),(hem+.045,.331,.285,-.041),(-.475,.308,.246,-.031),
                     (-.217,.269,.203),(-.06,.231,.165),(-.013,width+.023,.139),
                     (.018,width+.002,.117),(.081,width-.026,.093)],.012,72,drape=drape)
            binding([(hem-.004,.343,.291,-.047),(hem+.036,.34,.292,-.041)],.012,72)
        else:
            reach=.084 if pose=='work' else .072 if pose in ('punt','walk') else .018
            profile(p,robe,[(-.204,.277,.212+reach,-reach*.66),(-.154,.265,.204+reach,-reach*.53),
                            (-.045,.217,.161),(-.009,width+.019,.129),
                            (.019,width+.001,.108),(.107,width-.027,.096)],.011,drape=drape)
            binding([(-.207,.282,.22+reach,-reach*.66),(-.175,.276,.214+reach,-reach*.595)],.011)
    else:
        # The skirt gathers over the folded knees, almost touching the mat.
        hem=-.281 if pose=='kneel' else -.315
        lift=0 if pose=='kneel' else .1
        profile(p,robe,[(hem,.306,.383,-.21),(hem+.041,.301,.379,-.21),
                        (-.11+lift,.317,.382,-.204),(-.024+lift,.26,.31,-.165),
                        (.081+lift,width-.007,.134,-.021)],.008,drape=drape)
        binding([(hem-.004,.312,.391,-.21),(hem+.022,.31,.389,-.21)],.008)
    name='袍裾 · '+label+' · '+pose
    if name in bpy.data.meshes:
        attach(name,skirt,bpy.data.meshes[name])
    else:
        hem=p.finish(name,skirt)
        if drape:
            # The underside does not round into a padded hem.
            for poly in hem.data.polygons:
                if len(poly.vertices)>4:
                    poly.use_smooth=False
    return robe,trim,lower,tailor


def limb(p, m, start, mid, end, radii, n=28, fold=.008):
    """A continuous bent piece of cloth; twist-free basis follows the two limb segments."""
    rows=[]
    side = X
    for u,r in radii:
        a = (mid-start).normalized()
        b = (end-mid).normalized()
        axis = a.lerp(b,max(0,min(1,(u-.6)/.8))).normalized()
        c = start.lerp(mid,u) if u<1 else mid.lerp(end,u-1)
        side = (side-axis*axis.dot(side)).normalized()
        cross = axis.cross(side)
        row=[]
        for t in angles(n):
            f = fold*(sin(8*t+u*3)+.5*sin(12*t-u*4)+.43*sin(t*3+u*13))
            row.append(c+(r+f)*(side*cos(t)+cross*sin(t))+axis*(f*.74))
        rows.append(row)
    p.patch(m,rows,True,True)
    return rows


def sleeve(p, robe, trim, shoulder, elbow, wrist, n=32, yoke=None, *, pose=None):
    """Sweep cloth along a circular fillet tangent to both arm segments.

    Squeeze the inside of a sharp elbow before adding the bias folds. With a
    straight loft through a bent joint, the inner rings can reverse direction.
    """
    upper,lower = elbow-shoulder,wrist-elbow
    a,b = upper.normalized(),lower.normalized()
    turn = a.angle(b)
    tangent = sin(.5*turn)/max(.01,cos(.5*turn))
    inset = min(.126*tangent,.61*upper.length,.56*lower.length)
    radius = inset/max(.0001,tangent)
    cross = a.cross(b).normalized()
    inward = cross.cross(a)
    entry,exit = elbow-a*inset,elbow+b*inset
    # Height along the curved centreline, from the elbow's near tangent.
    arc = turn*radius
    start,stop = -upper.length+inset,arc+lower.length-inset
    natural=pose!='sit' and bpy.context.scene.get('willow_landing')
    near,far=0.,arc
    if natural:
        # Distribute the same fourteen elbow stations over a hand's width
        # when the arm opens. Bunching them onto a short arc pinches a hoop.
        extra=max(0,.162-arc)
        near=-min(-.42*start,.52*extra)
        far+=min(.38*(stop-.046-arc),.48*extra)
        flex=min(1,turn/1.54)**1.53
        if pose=='work':
            # The tool turns the palm through nearly 70 degrees at the
            # end of the stroke. Bias the opening towards the hand.
            palm=p.wrists[-1][-1] @ X
            tilt=b.angle(palm)*.65
            hinge=b.cross(palm)
    def ring(s,r,fade=1):
        if s<=0:
            mid,along = entry+a*s,a
        elif s>=arc:
            mid,along = exit+b*(s-arc),b
        else:
            t = s/radius
            mid = entry+radius*(a*sin(t)+inward*(1-cos(t)))
            along = a*cos(t)+inward*sin(t)
        towards = cross.cross(along)
        side = cross
        if natural and pose=='work' and s>arc:
            u=min(1,(s-arc)/(stop-.046-arc))
            roll=Matrix.Rotation(tilt*u*u*(3-2*u),3,hinge)
            along,towards,side=roll @ along,roll @ towards,roll @ side
        gravity = along*along.z-Z
        amount = (s-start)/(stop-start)
        weight = exp(-((s-arc*.47)/(.061+.35*arc))**2)
        span=sin(pi*max(0,min(1,amount)))
        sag=(.005+.014*amount+.013*span) if natural else (.008+.019*span)
        if natural:
            forearm=exp(-((amount-.747)/.157)**2)
            sag+=.010*forearm
            if pose=='kneel':
                sag*=.58
            gather=min(1,max(0,(stop-s)/.119))
            # Compression against the flank while passing a relaxed hand
            # close by the body. Keep the wrist and finger bones fixed.
            pressure=0.
            if pose in ('walk','stand','talk') and yoke:
                sgn=yoke[-1]
                close=max(0,1-abs((mid-yoke[2]).y+.065)/.21)
                pressure=.025*close*min(1,max(0,4*amount-1.5))
                mid+=X*(sgn*.016*span*max(0,-along.z)*min(1,close*2.2))
        pts=[]
        for t in angles(n):
            radial = towards*cos(t)+side*sin(t)
            # Cloth bunches under the arm and along the sleeve near the cuff.
            if natural:
                # Long slack channels hang below the arm. Folds cross the
                # compressed inner elbow diagonally and die on the outside.
                f=(.43+1.19*gather)*(.0057*sin(4*t-amount*3.4+.41*sin(3*t))+.0027*cos(7*t+amount*4.3))
                f+=.0064*sin(48*amount+3.4*cos(t+.56))*exp(-((amount-.32)/.14)**2)
                f+=span*(.0048*cos(3*t+amount*5.1)+.009*max(0,-radial.z)**2)
                inside=.11+.89*(.5+.5*cos(t))**1.5
                crease=79*(s-arc*.47)+3.2*sin(t+.37)+.84*cos(2*t)
                f+=weight*flex*inside*(.011*sin(crease)+.0047*cos(1.38*crease))
                f+=.0045*sin(82*(s-stop)+3.5*cos(t-.2))*exp(-((s-stop+.083)/.05)**2)
                f-=.085*r*(1-radial.z**2)*min(1,max(0,amount*3))
                if pose=='kneel':
                    f-=.020*max(0,-radial.z)**2*forearm
                if pressure:
                    f-=pressure*max(0,-sgn*radial.x)**2
            else:
                f = .0029*sin(5*t-amount*2.7)+.0017*cos(9*t+amount*5.8)
                f += weight*(.0058*sin(99*s+2.8*cos(t))+.0046*cos(51*s-2*sin(2*t)))
                f += .0037*max(0,sin(126*s+2.1*sin(t)))**3*weight
                f += .013*max(0,-radial.z)**2*sin(pi*amount)
                f += .0038*sin(114*s+2.7*cos(t+.76))*exp(-((s-stop+.081)/.054)**2)
                f += .0038*sin(3*t+amount*7.2)*sin(pi*amount)
            size = r+fade*f
            pinch = max(0,size-.69*radius)
            pinch *= exp(-(min(s,0)**2+max(0,s-arc)**2)/.0058)
            point=mid+radial*size+gravity*(sag*fade)-towards*(max(0,cos(t))*pinch)
            if natural and pose=='walk' and yoke and amount>.57:
                # On a stride the hem briefly lifts into the passing
                # forearm. Lay the inside of the cuff over that fold.
                delta=point-yoke[2]
                edge=.255-.012*((delta.y+.112)/.13)**2-sgn*delta.x
                point.x+=sgn*.5*(edge+sqrt(edge*edge+.000036))*min(1,max(0,(-delta.z-.074)/.063))
            pts.append(point)
        return pts
    rows=[]
    for u,r in [(-.235,.044),(-.105,.068),(0,.082),(.16,.089),(.35,.089),
                (.55,.084),(.69,.082),(.83,.081),(.92,.082),(1,.082)]:
        rows.append(ring(start*(1-u)+max(0,u)*near,r))
    for j in range(1,15):
        t=j/14
        rows.append(ring(near+(far-near)*t,.082+.005*sin(pi*t)-.003*t))
    for j in range(1,9):
        t=j/8
        rows.append(ring(far+(stop-.046-far)*t,.079-.009*t))
    if yoke is not None:
        # Trace the armhole on the actual garment. A
        # short Bezier transition carries its slope onto the upper sleeve.
        tailor,rot,hip,side=yoke
        level=(rot.transposed() @ a).rotation_difference(-Z) @ rot.transposed().to_quaternion()
        if natural:
            level=(rot.transposed() @ a).rotation_difference(side*X) @ rot.transposed().to_quaternion()
        arcs=[]
        for j,t in enumerate(angles(n)):
            radial=level @ (inward*cos(t)+cross*sin(t))
            q=radial.z if natural else radial.x*side
            angle=side*(pi*.5+.80*radial.y)
            height=.430+.065*q-.081*max(0,-q)**2
            depth=.0024-.063*max(0,.206-q)**1.36
            if natural:
                height=.438+.059*max(0,q)+.030*min(0,q)
                depth=.002-.075*max(0,.36-q)**1.23
            anchor=tailor(angle,height,depth)
            tangent=tailor(angle-side*radial.y*.18,height-.017-.005*q,depth+.0053)
            v0=hip+rot @ anchor
            v1=hip+rot @ anchor.lerp(tangent,1.12)
            v3=rows[3][j]
            v2=v3.lerp(rows[4][j],-.69)
            overlap=hip+rot @ tailor(angle+side*radial.y*.036,height+.003*q,depth-.0042)
            def curve(f):
                return v0*(1-f)**3+v1*(3*f*(1-f)**2)+v2*(3*f*f*(1-f))+v3*f**3
            if natural and pose not in (None,'kneel','sit'):
                arcs.append([overlap,curve(.19),curve(.62)])
            else:
                arcs.append([overlap]+[curve(f/7) for f in range(7)])
        rows=list(zip(*arcs))+rows[3:]
    p.patch(robe,rows,True)
    # The turned-back cuff has an outer band, a narrow sewn edge and a
    # dark lining returning into the sleeve. No cap polygon spans the wrist.
    cuff=[rows[-1]]+[ring(stop+s,r,f) for s,r,f in (
          (-.042,.071,1),(-.038,.072,.96),(-.028,.068,.8),(-.007,.064,.73),
          (.001,.063,.7),(.004,.062,.7),(.005,.059,.68),(.003,.057,.69),
          (-.003,.056,.69),(-.026,.052,.6),(-.043,.041,.42),(-.055,.017,.11))]
    p.patch(trim,cuff,True)
    p.tube(robe,cuff[2]+[cuff[2][0]],.00125,4)


@lru_cache(None)
def hand_meshes():
    with np.load(ROOT / 'faces' / 'hands.npz') as source:
        return dict(source)


def hand_frame(p, skin, side, pose, elbow, grip, arm_rot, hip, phase, shaft=None):
    """Locate a fully modelled hand. Its local Y points towards the thumb."""
    along=(grip-elbow).normalized()
    wrist=grip-along*.081
    if pose=='greet':
        # A right fist tucked against the cupped left palm. All distances
        # are specified in the same moving frame so the two hands stay joined.
        gesture=V((0,-.335-.057*bow(phase+.42),.234+.119*bow(phase+.61)))
        tilt=arm_rot @ Matrix.Rotation(-.128,3,'Y')
        centre=hip+arm_rot @ gesture
        if side<0:
            shape='fist'
            along=tilt @ V((.87,-.46,.178)).normalized()
            wrist=centre+tilt @ V((-.092,.022,-.016))
        else:
            shape='cup'
            along=tilt @ V((-.879,-.422,.19)).normalized()
            wrist=centre+tilt @ V((.085,-.020,-.012))
        thumb=tilt @ Z
    elif shaft is not None:
        shape='grip'
        thumb=shaft.normalized()
        direction=(along-thumb*thumb.dot(along)).normalized()
        across=direction.cross(thumb)*side
        along=(direction*.078-across*.031).normalized()
        wrist=grip-direction*sqrt(.078**2+.031**2)
    else:
        active=pose in ('kneel','sit') or pose=='talk' and side<0
        shape='open' if active else 'rest'
        thumb=along.cross(X).normalized()
        if active:
            tilt=-.69 if pose in ('kneel','sit') else -.27
            thumb=Matrix.Rotation(side*(tilt+.067*sin(phase)),3,along) @ thumb
    normal=along.cross(thumb).normalized()
    thumb=normal.cross(along)
    q=Matrix((along,thumb,normal)).transposed().to_quaternion()
    p.wrists.append((shape,side,skin,wrist,q))
    return wrist


def hand_skin():
    return material('掌心 · 武陵手背',(.597,.528,.477),
                    'middleage_lightskinned_male_diffuse2.png','skin',.57)


def animate_hands(root, kind, tracks, period):
    """Share each pose mesh across the cast and key only the wrist transforms."""
    data=hand_meshes()
    for track in zip(*tracks):
        shape,side,skin,_,_=track[0]
        label='掌指 · '+NAMES[kind]+('左' if side>0 else '右')+' · '+shape
        if label in bpy.data.meshes:
            obj=attach(label,root,bpy.data.meshes[label])
        else:
            p=Parts()
            xyz=data[shape].copy()
            xyz[:,2]*=side
            xyz[:,0]=np.maximum(-.043,xyz[:,0])
            p.v=xyz.tolist()
            p.f=data['quads'][:,::side].tolist()
            p.m=[hand_skin() if kind=='fisher' else skin]
            p.idx=[0]*len(p.f)
            obj=p.finish(label,root)
            obj.data.uv_layers.new(name='掌纹').data.foreach_set('uv',data['uv'][:,::side,:].ravel())
        obj.rotation_mode='QUATERNION'
        prev=None
        for j,(_,_,_,co,q) in enumerate((*track,track[0])):
            if prev is not None and q.dot(prev)<0:
                q=-q
            prev=q
            frame=1+period*j/len(track)
            obj.location=co
            obj.rotation_quaternion=q
            obj.keyframe_insert('location',frame=frame)
            obj.keyframe_insert('rotation_quaternion',frame=frame)
        repeat(obj,True)


WALK_PERIOD = 28
WALK_STRIDE = WALK_PERIOD / 24


def bow(phase):
    return (.5-.5*cos(phase))**3


def body_pose(pose, phase):
    """Hip, spine and axial twist, shared by prop, limb and garment samples."""
    hip=V((0,.07 if pose=='work' else 0,{'kneel':.282,'sit':.522,'work':.841,
          'punt':.875,'walk':.887}.get(pose,.929)))
    lean={'work':.89,'greet':.095,'punt':.196,'sit':.071,'kneel':.061,'walk':.076}.get(pose,.036)
    hip.z += .003*sin(phase)
    lean += .01*cos(phase)
    twist = .017*sin(phase)+.014*cos(phase*2)
    if pose=='punt':
        hip.z += .027*cos(phase-.55)
        hip.x -= .039+.012*sin(phase)
        hip.y += .064*sin(phase)
        lean += .086*sin(phase+.86)
        twist = -.182+.125*sin(phase)
    elif pose=='work':
        lean += .129*sin(phase)
        hip.z += .041*cos(phase)
        twist += .056*sin(phase-.5)
    elif pose=='greet':
        lean += .296*bow(phase)
    elif pose=='walk':
        hip.x = -.029*sin(phase)
        hip.z += .017*(1-cos(phase*2-.49))
        lean += .013*cos(2*phase)
        twist = -.104*cos(phase+.23)
    elif pose=='kneel':
        hip.x += .009*sin(phase+.52)
        lean += .022*cos(2*phase-1.6)
        twist += .036*sin(phase+.7)
    elif pose=='talk':
        twist += .057*sin(phase+.18)
        hip.x += .017*sin(phase+.31)
    else:
        hip.x += .018*sin(phase+.42)
    return hip,lean,twist


def spine(lean,twist):
    return Matrix.Rotation(twist,3,'Z') @ Matrix.Rotation(lean,3,'X')


def step(side,phase):
    u = (phase/TAU+(.5 if side>0 else 0)) % 1
    foot = V((side*.097,(u-.25)*WALK_STRIDE,.096))
    pitch = 0
    if u>.5:
        # A cubic swing matches the speed of both planted endpoints.
        v = (u-.5)*2
        foot.y -= WALK_STRIDE*(v*v*(3-2*v))
        foot.z += .084*sin(pi*v)**1.42*(1+.24*cos(pi*v))
        foot.x += .017*sin(pi*v)*side
        pitch = .24*sin(2*pi*v)*sin(pi*v)
    return foot,pitch


def punt_axis(phase):
    # The tip moves aft during the power stroke, then lifts out of the
    # water on recovery. Sliding hand positions free the shaft to rise.
    drag=sin(phase)
    lift=(.5-.5*cos(phase))**1.89
    pivot=V((-.431-.014*cos(phase),-.38+.089*drag,1.018+.104*lift+.039*drag))
    axis=V((.342+.018*drag,-.258-.215*drag,.91)).normalized()
    base=pivot-axis*(1.85-.835*lift)
    return pivot,axis,base


def arm_elbow(shoulder,grip,side):
    direct=(grip-shoulder).normalized()
    bend=V((side*.48,.28,-.65))
    bend=(bend-direct*bend.dot(direct)).normalized()
    elbow=shoulder.lerp(grip,.456)+bend*sqrt(max(.003,.311**2-((grip-shoulder).length*.47)**2))
    return elbow


def _lap_basis(side, inward, pitch, roll):
    """Inward-pointing fingers, thumb toward the midline, palm on the cloth."""
    basis=(Matrix.Rotation(-side*inward,3,'Z') @ Matrix.Rotation(pitch,3,'X') @
           Matrix.Rotation(side*roll,3,'Y') @ Matrix.Rotation(-pi/2,3,'Z'))
    if side>0:
        basis=basis @ Matrix.Rotation(pi,3,'X')
    return basis.to_quaternion()


def _supper_hands(kind, skirt):
    """Fit the undersides of the fingers to this particular gathered hem.

    Wrist placements are in skirt space. Only the height is solved, once,
    on the folds over the knees. The host rests one hand on its little-
    finger edge. Keep the woman's left fingers extended for the later cup
    handoff, which reuses that mesh with a different wrist animation.
    """
    # Right, left. Wrist x and reach, inward angle, pitch, roll, hand shape.
    poses={
        'woman': ((.163,.237,.43,.565,.188,'rest'),(.171,.219,.354,.558,.322,'open')),
        'man':   ((.173,.201,.55,.428,1.04,'rest'),(.170,.232,.39,.507,.213,'rest')),
        'fisher':((.160,.216,.36,.568,.148,'rest'),(.168,.228,.32,.552,.325,'open')),
        'elder': ((.155,.228,.40,.576,.320,'open'),(.183,.227,.33,.573,.190,'rest')),
    }
    mesh=next(c.data for c in skirt.children if c.name.startswith('袍裾 · '))
    mesh.calc_loop_triangles()
    lap=BVHTree.FromPolygons([v.co for v in mesh.vertices],
                             [p.vertices[:] for p in mesh.loop_triangles],all_triangles=True)
    hands={}
    for side,(x,y,angle,pitch,roll,shape) in zip((-1,1),poses[kind]):
        q=_lap_basis(side,angle,pitch,roll)
        points=hand_meshes()[shape]*np.array((1.,1.,side))
        points=points @ np.asarray(q.to_matrix()).T
        wrist=V((side*x,-y,0.))
        offsets=[]
        for u,v,z in points:
            hit=lap.ray_cast((wrist.x+u,wrist.y+v,.18),-Z)[0]
            if hit is not None:
                offsets.append(hit.z-z)
        wrist.z=max(offsets)-.00037
        hands[side]=(shape,wrist,q)
    return hands,lap


def _supper_cuff(p, first, lap, hip, rot, twist, kind):
    """Let the tucked forearms bear against the belt and the folded skirt."""
    points=np.asarray(p.v[first:])-np.asarray(hip)
    # Flatten the inner sleeve at the sash. Use the same smooth displacement
    # for the lining, its small piping and the heavier cloth around the arm.
    body=points @ np.asarray(rot)
    axes=np.array((.208 if kind=='woman' else .226,.164))
    radius=np.linalg.norm(body[:,:2]/axes,axis=1)
    near=np.clip((.239-body[:,2])/.08,0.,1.)
    overlap=1.-radius
    push=.5*(overlap+np.sqrt(overlap*overlap+.0016))
    body[:,:2]*=(1.+push*near*near*(3.-2.*near)/np.maximum(.01,radius))[:,None]
    spin=np.asarray(Matrix.Rotation(.54*twist,3,'Z'))
    points=body @ np.asarray(rot).T @ spin
    # The lap rotates less than the chest. Ease the underside of the cuff
    # onto the local fabric surface without moving the wrist inside it.
    for i in np.flatnonzero(points[:,2]<.104):
        x,y,z=points[i]
        hit=lap.ray_cast((x,y,.18),-Z)[0]
        if hit is not None:
            depth=hit.z+.0013-z
            points[i,2]+=.5*(depth+sqrt(depth*depth+.000025))
    p.v[first:]=(points @ spin.T+np.asarray(hip)).tolist()


def _supper_arm(p, skin, side, shoulder, hip, twist, hands, uplift, kind):
    """Keep the quiet hands in the skirt frame; turn one palm on a phrase."""
    shape,rest,q=hands[side]
    spin=Matrix.Rotation(.54*twist,3,'Z').to_quaternion()
    wrist=hip+spin @ rest
    q=spin @ q
    if uplift>0:
        t=min(1.,uplift)
        reach=V((side*(.186 if kind=='fisher' else .154),-.362,.247))
        wrist=wrist.lerp(hip+reach,t)
        wrist.z+=.033*sin(t*pi)
        # Let the hand come away from the lap before turning it over.
        q=q.slerp(_lap_basis(side,.245,-.238,2.12),t*(.51+.49*t))
    span=wrist-shoulder
    d=span.length
    direction=span/d
    bend=V((side*.604,.362,-.45))
    bend=(bend-direction*bend.dot(direction)).normalized()
    reach=(d*d+.311**2-.259**2)/(2*d)
    elbow=shoulder+direction*reach+bend*sqrt(max(.0001,.311**2-reach**2))
    p.wrists.append((shape,side,skin,wrist,q))
    return elbow,wrist


def gesture(p, pose, phase, cloth, kind, hero=False, supper=None):
    """Model a single pose, preserving vertex ordering across the animation."""
    hip,lean,twist=body_pose(pose,phase)
    rot=spine(lean,twist)
    work, punt, walk = pose=='work',pose=='punt',pose=='walk'
    seated=pose in ('kneel','sit')
    robe,trim,lower,tailor=cloth
    linen=material('行縢',(.32,.251,.177))
    bark=material('鞋底',(.047,.026,.015),surface='wood')
    bamboo=material('竹篙',(.198,.128,.054),surface='wood')
    ring=material('竹节',(.104,.062,.032),surface='wood')
    colour={'elder':(.352,.162,.081),'fisher':(.383,.186,.092),'child':(.532,.303,.185),
            'woman':(.518,.276,.157)}.get(kind,(.418,.217,.126))
    skin=material('掌心 · '+NAMES[kind],colour,surface='skin',rough=.56)
    if punt or work:
        # Both hands are solved from one moving pole, never animated separately.
        if punt:
            pivot,axis,base=punt_axis(phase)
        else:
            base=V((.085,-1.114+.106*sin(phase),.157+.132*(1-cos(phase))))
            axis=V((-.412,.772,.527+.106*cos(phase))).normalized()
        end=base+axis*(3.56 if punt else .976)
        p.tube(bamboo,[base,end],[.022,.016],14)
        count=12 if punt else 6
        for j in range(1,count):
            t=j/count
            q=base.lerp(end,t)
            p.tube(ring,[q-axis*.009,q,q+axis*.008],[.022-.006*t,.025-.006*t,.022-.006*t])
        if work:
            p.tube(bark,[base,base-Z*.143+Y*.053],[.036,.044],8)
    long_skirt=kind in ('elder','official','woman') and pose not in ('work','punt','walk','sit','kneel')
    for side in (-1,1):
        top=hip+X*(side*.094)
        stride=.192 if punt else (.166 if work else .032)
        foot=V((side*(.143 if not seated else .125),-stride*side,.096))
        pitch=0
        if walk:
            foot,pitch=step(side,phase)
        length=.433 if walk else .424
        axis_leg=(foot-top).normalized()
        bend=(axis_leg*axis_leg.y-Y+X*.082*side).normalized()
        knee=top.lerp(foot,.5)+bend*sqrt(max(.00075,length**2-((foot-top).length*.5)**2))
        if seated:
            knee=V((side*.122,-.417,.109 if pose=='kneel' else .503))
            foot=V((side*.123,.044 if pose=='kneel' else -.393,.085))
        if not long_skirt and not seated:
            limb(p,lower,top,knee,foot,
             [(.184,.046),(.334,.066),(.52,.089),(.82,.092),(.91,.095),(1,.096),
              (1.15,.099),(1.23,.092),(1.28,.093),(1.32,.078),(1.98,.046)],n=22,fold=.0058)
        wraps=[(1.295,.094),(1.382,.091),(1.57,.083),(1.725,.065),(1.92,.054),(2.02,.048)]
        if long_skirt:
            wraps=[(1.439,.063),(1.66,.063),(1.92,.055),(2.02,.048)]
        bands=limb(p,linen,top,knee,foot,wraps,n=20,fold=.0036)
        if pose!='kneel':
            # Bind the leg over the actual creases of its linen wrapping.
            points=[]
            for j in range(97):
                f=j/96
                t=(.088+.827*f)*(len(bands)-1)
                a=int(t)
                b=j%20
                c=knee.lerp(foot,wraps[a][0]-1+(wraps[a+1][0]-wraps[a][0])*(t-a))
                point=bands[a][b].lerp(bands[a+1][b],t-a)
                points.append(point+(point-c).normalized()*.0019)
            p.tube(trim,points,.0027,4)
        shoe=Matrix.Rotation(side*.095,3,'Z') @ Matrix.Rotation(pitch,3,'X')
        q=foot+shoe @ (-Z*.049-Y*(.057 if pose!='kneel' else -.063))
        p.ball(bark,q-shoe @ Z*.024,(.054,.136,.022),12,shoe)
        p.ball(trim,q+shoe @ Z*.012,(.055,.133,.045),12,shoe)
        p.tube(trim,[q+shoe @ V((.047*cos(t),.123*sin(t),-.008)) for t in (*angles(22),0)],.0033,4)

        shoulder=hip+rot @ V((side*(.164 if kind=='woman' else .182),0,.402))
        if punt:
            grip=pivot if side==-1 else pivot+axis*(.432-.048*cos(phase))
        elif work:
            grip=base+axis*(.887 if side==-1 else .477)
        elif pose=='greet':
            grip=hip+rot @ V((side*.031,-.329+.029*side-.063*bow(phase+.42),
                               .238-.019*side+.103*bow(phase+.61)))
        elif pose=='talk' and side==-1:
            grip=hip+rot @ V((side*(.217+.072*sin(phase)),-.431-.065*cos(phase),
                              .178+.121*sin(phase)+.031*cos(2*phase)))
        elif seated:
            # Hands rest on the knees. A single open palm lifts on a phrase.
            uplift = 0
            if hero and side == (-1 if kind=='elder' else 1):
                time = phase/TAU*EXCHANGE
                cue = 3435 if kind=='elder' else 4010
                dt = (time-cue+EXCHANGE*.5)%EXCHANGE-EXCHANGE*.5
                uplift = exp(-(dt/24)**2) + .54*exp(-((dt-51)/15)**2)
                if kind=='fisher':
                    reply = (time-3824+EXCHANGE*.5)%EXCHANGE-EXCHANGE*.5
                    uplift += .29*exp(-((reply-22)/15)**2)
            if supper is not None:
                hands,lap=supper
                elbow,wrist=_supper_arm(p,skin,side,shoulder,hip,twist,hands,uplift,kind)
                first=len(p.v)
                sleeve(p,robe,trim,shoulder,elbow,wrist,yoke=(tailor,rot,hip,side),pose=pose)
                _supper_cuff(p,first,lap,hip,rot,twist,kind)
                continue
            grip=hip+V((side*(.136+(.009 if kind=='elder' else .067)*uplift),-.356-.094*uplift+.017*side,
                       (.147 if pose=='sit' else .044)+.214*uplift+.011*side+.008*sin(phase+side)))
        elif walk:
            grip=hip+V((side*.298,-.108-side*.208*cos(phase-.12),
                       -.223+.027*cos(2*phase)+.017*side*cos(phase-.12)))
        else:
            grip=hip+V((side*.262,-.124+side*.028*sin(phase),-.222+.01*side*cos(phase)))
        elbow=arm_elbow(shoulder,grip,side)
        if work and side<0:
            # Leave room between handle and the forearm on the return stroke.
            away=V((-.82,.39,.23))
            away=(away-axis*axis.dot(away)).normalized()
            elbow+=away*max(0,.215-away.dot(elbow-grip))
        wrist=hand_frame(p,skin,side,pose,elbow,grip,rot,hip,phase,axis if punt or work else None)
        yoke=(tailor,rot,hip,side) if seated or bpy.context.scene.get('willow_landing') else None
        sleeve(p,robe,trim,shoulder,elbow,wrist,yoke=yoke,pose=pose)


def repeat(obj, linear=False):
    ad=obj.animation_data
    strip=ad.action.layers[0].strips[0]
    for curve in strip.channelbag(ad.action_slot).fcurves:
        curve.modifiers.new('CYCLES')
        if linear:
            for key in curve.keyframe_points:
                key.interpolation='LINEAR'


def head_angles(kind, pose, phase, lean, twist, hero, scholar, seed):
    """Keep the head steady against the spine. Looks and nods lead hand cues."""
    yaw = .078*sin(phase+seed)+.036*cos(phase*2.0+seed)+twist*.47
    pitch = lean*.59-.027+.027*cos(phase+seed)
    roll = .024*sin(phase+.52+seed)
    if hero:
        t = phase*EXCHANGE/TAU
        def cue(frame, width, ease=None):
            dt=(t-frame+.5*EXCHANGE)%EXCHANGE-.5*EXCHANGE
            return exp(-(dt/(ease if ease and dt>0 else width))**2)
        if kind=='elder':
            yaw = -.659+.185*cue(3458,9,23)+.175*cue(3740,11,18)-.172*cue(3510,25)
            pitch = .009+.076*cue(3426,6,11)-.046*cue(3462,11)+.086*cue(3499,8,16)
            # The second look drops with the narrator's “叹惋”.
            pitch += .066*cue(3623,7,9)+.204*cue(3748,18,25)
            roll = -.059*cue(3424,17,28)+.043*cue(3750,13,22)
        else:
            yaw = .669-.153*cue(3785,14,9)-.251*cue(3836,8,17)+.179*cue(3921,19)-.183*cue(4032,11,19)
            pitch = .041+.15*cue(3789,7,12)-.055*cue(3812,13)+.091*cue(3860,8,18)
            pitch += .151*cue(3891,8,16)+.085*cue(3954,8,12)+.101*cue(4042,8,10)
            roll = .058*cue(3801,14,22)-.048*cue(3892,14,22)
        attention=exchange_look(t+(1 if kind=='elder' else -3))
        yaw+=((-1.048 if kind=='elder' else 1.082)-yaw)*attention
        pitch+=(-.018 if kind=='elder' else .044)*attention
    elif scholar:
        # The study set adds its own map-reading inclination at this pivot.
        yaw += .14+.074*sin(phase*2)
        pitch += .036
    elif pose=='kneel':
        yaw += .205 if kind=='woman' else -.219
        pitch += .098+.086*cos(2*phase+.71)
    elif pose=='work':
        pitch += .242
    elif pose=='greet':
        pitch += .182*bow(phase+.34)
    elif pose=='talk':
        yaw += .128*sin(phase-.73)
        pitch += .117*max(0,cos(phase*2+.341))**4
    elif pose=='walk':
        yaw *= .36
        pitch = .019+.017*sin(2*phase)
    elif pose=='punt':
        yaw += -.193+.163*cos(phase-.47)
        pitch = .039+.078*sin(phase-1.28)
    if kind=='child':
        pitch -= .185
    return pitch,roll,yaw


def person(kind, loc, yaw=0, pose='stand', scale=1, *, variation=None):
    """A movable root, facing -Y. For walk, move it root.scale.x metres/second."""
    root=attach(NAMES[kind]+' · '+pose)
    root.location=loc
    root.rotation_euler.z=yaw
    root.scale=(HEIGHTS[kind]/1.72*scale,)*3
    torso=attach("上身",root)
    skirt=attach('下裳',root)
    if variation is None:
        variation=int(abs(loc[0]*1.46+loc[1]*.73))%3
    # The study is staged west of the village in annex.py. Use a different
    # portrait, robe and performance for its reader than for the village host.
    scholar = kind=='elder' and pose=='kneel' and loc[0] < -140
    hero = pose=='kneel' and kind in ('elder','fisher') and not scholar
    if pose=='kneel' and not scholar:
        matting(root)
    cloth=costume(kind,pose,torso,skirt,variation,scholar)
    neck=attach("首 · 回顾",root)
    head=attach("面颊与髻",neck)
    factor={'child':1.235,'woman':1.04,'elder':1.04}.get(kind,1)
    head.scale=(factor,)*3
    head.location.z=.244*factor-(.032 if kind=='child' else 0)
    face(kind,head,hero,scholar,pose if kind=='fisher' and pose in ('punt','greet') else None)
    if kind=='fisher' and pose not in ('sit','kneel'):
        hat(head)
        shoulder_panel=cape(torso)
    elif kind=='official':
        cap=Parts()
        profile(cap,cloth[1],[(-.086,.09,.118,-.036),(-.043,.085,.105,-.032),
                    (.012,.078,.078,-.024),(.071,.067,.052,-.01)],.002)
        cap.finish("帻",head)

    rng=Random(tuple(loc).__repr__()+kind)
    offset=0 if hero or pose=='walk' else rng.uniform(0,TAU)
    seed=rng.uniform(0,TAU)
    if pose=='greet':
        # Leave a calm beat between acknowledging the villagers and bowing.
        offset=pi-TAU*(24*126.41/129)
    period=EXCHANGE if hero else {'work':48,'punt':84,'talk':104,'greet':129,'walk':WALK_PERIOD}.get(pose,rng.randint(105,183))
    count=33 if hero else {'greet':16,'talk':12,'punt':18,'work':10,'walk':14}.get(pose,10)
    if pose=='walk':
        root['walk_period']=WALK_PERIOD
        root['walk_stride']=WALK_STRIDE * root.scale.x

    # Neck motion is sampled more frequently than the cloth. This keeps
    # listening beats precise without storing more full-body shapes.
    n=84 if hero else max(16,count)
    for j in range(n+1):
        phase=TAU*j/n+offset
        frame=1+period*j/n
        hip,lean,twist=body_pose(pose,phase)
        rot=spine(lean,twist)
        skirt.location=hip
        skirt.rotation_euler.x=lean*.25 if pose=='work' else 0
        if pose=='walk':
            skirt.rotation_euler.x=.039*cos(phase*2-.24)
            skirt.rotation_euler.y=.046*sin(phase+.16)
        skirt.rotation_euler.z=-twist*.56 if pose=='walk' else twist*.54
        torso.location=hip
        torso.rotation_euler=rot.to_euler()
        neck.rotation_euler=head_angles(kind,pose,phase,lean,twist,hero,scholar,seed)
        neck.location=hip+rot @ (Z*.553)
        for ob in (torso,neck,skirt):
            ob.keyframe_insert(data_path='rotation_euler',frame=frame)
            ob.keyframe_insert(data_path='location',frame=frame)
    for ob in (torso,neck,skirt):
        repeat(ob)
    if pose=='punt':
        if kind=='fisher':
            drape_shoulder(shoulder_panel,count,period,offset)
        # An isolated head turn for the left bank, independent of the hands.
        for frame,turn,pitch in ((739,0.,0.),(760,.27,-.058),(777,.48,-.109),
                                 (801,.81,-.158),(827,.72,-.103),(855,.32,-.041),(872,0.,0.)):
            neck.delta_rotation_euler=(pitch,0,turn)
            neck.keyframe_insert('delta_rotation_euler',frame=frame)
    # Keep the scholar at his desk and the spring edition on their own poses.
    supper=None
    if (pose=='kneel' and kind in ('fisher','elder','woman','man')
            and -9.1<loc[0]<-6. and 120.4<loc[1]<122.
            and bpy.context.scene.get('willow_landing') and not bpy.context.scene.get('petal_style')):
        supper=_supper_hands(kind,skirt)
    tracks=[]
    def sample(j):
        part=Parts()
        part.wrists=[]
        tracks.append(part.wrists)
        gesture(part,pose,TAU*j/count+offset,cloth,kind,hero,supper)
        return part
    opening=sample(0)
    body=opening.finish('衣袖 · 裤褶 · 布履',root)
    def poses():
        yield opening.v
        for i in range(1,count):
            yield sample(i).v
        yield opening.v
    loop_keys(body,poses(),period,pose)
    animate_hands(root,kind,tracks,period)
    return root


def matting(root):
    """A kneeling mat of split reeds, edged and held with cross ties."""
    label='蒲席 · 桃源'
    if label in bpy.data.meshes:
        return attach(label,root,bpy.data.meshes[label])
    p=Parts()
    mats=[material('陈草 · 蒲席'+str(i),(.25*g,.154*g,.061*g),surface='straw')
          for i,g in enumerate((.65,.91,1.1,1.22))]
    binding=material('麻布 · 席缘',(.128,.084,.039))
    rng=Random(1647)
    for i in range(78):
        y=-.557+i*.0107
        z=-.012+rng.uniform(-.001,.001)
        p.patch(rng.choice(mats),[[(x,y+v,z+k) for v,k in
                ((-.0054,-.023),(.0054,-.023),(.0054,0),(0,.002),(-.0054,0))]
                for x in (-.346,.346)],True,True)
    for s in (-1,1):
        for x in (.338,.317,.132):
            p.tube(binding,[(x*s,-.561,-.012),(x*s,.273,-.012)],
                   .006 if x>.33 else .003,6)
        y=-.144+.414*s
        p.tube(binding,[(-.346,y,-.012),(.346,y,-.012)],.0065,6)
    return p.finish(label,root)


@lru_cache(None)
def stone_topology():
    """Subdivide only the hand in the insert, in the same order for all poses.

    Smooth across adjacent thumb and wrist quads but preserve UV seams. The
    open end of the arm stays inside the cuff and keeps its boundary.
    """
    source=hand_meshes()
    faces=source['quads'].astype('i')
    vertex_count=len(source['pebble'])
    pairs=np.stack((faces,np.roll(faces,-1,axis=1)),axis=2)
    edges,index,count=np.unique(np.sort(pairs.reshape(-1,2),axis=1),
                                axis=0,return_counts=True,return_inverse=True)
    index=index.reshape(faces.shape)
    m=vertex_count+index
    centres=np.repeat((vertex_count+len(edges)+np.arange(len(faces)))[:,None],4,axis=1)
    squares=np.stack((faces,m,centres,np.roll(m,1,axis=1)),axis=2)
    uv=source['uv']
    side=.5*(uv+np.roll(uv,-1,axis=1))
    uv_centres=np.repeat(uv.mean(axis=1,keepdims=True),4,axis=1)
    tiles=np.stack((uv,side,uv_centres,np.roll(side,1,axis=1)),axis=2)
    result={'quads':squares.reshape(-1,4),'uv':tiles.reshape(-1,4,2)}
    boundary=np.unique(edges[count==1])
    degree=np.bincount(edges.ravel(),minlength=vertex_count)[:,None]
    for pose in ('pebble','float','open'):
        v=source[pose]
        c=v[faces].mean(axis=1)
        h=v[edges].mean(axis=1)
        edge=2*h
        np.add.at(edge,index.ravel(),np.repeat(c,4,axis=0))
        edge*=.25
        edge[count==1]=h[count==1]
        mean=np.zeros_like(v)
        np.add.at(mean,edges.ravel(),2*np.repeat(h,2,axis=0))
        np.add.at(mean,faces.ravel(),np.repeat(c,4,axis=0))
        smooth=(mean/degree+(degree-3)*v)/degree
        smooth[boundary]=v[boundary]
        result[pose]=np.vstack((smooth,edge,c))
    return result


def stone_hand(parent=None, release=4940):
    """Right hand placing a pebble. The origin is at the sphere's centre.

    The palm faces -Z, the forearm extends towards -Y and the thumb is on
    the -X side. Hold a 40 mm radius pebble until release, then unroll the
    fingers over 12 frames. Move the root and pebble together until contact.
    """
    root=attach('武陵渔人 · 留记',parent)
    root['release']=int(release)
    root['pebble_radius']=.04
    data=stone_topology()
    def orient(v):
        out=v[:,[1,0,2]]*np.array([-1,1,-1])
        return out+np.array([.006,-.094,.060])
    skin=hand_skin()
    cloth=material('衣 · 武陵渔人',(.142,.126,.096))
    trim=material('领 · 武陵渔人',(.0639,.0567,.0432))
    arm=Parts()
    sleeve(arm,cloth,trim,V((.126,-.809,.269)),V((.031,-.383,.097)),V((.006,-.094,.060)))
    arm.finish('留记 · 袖',root)
    hand=Parts()
    hand.v=orient(data['pebble']).tolist()
    hand.f=data['quads'][:,::-1].tolist()
    hand.m=[skin]
    hand.idx=[0]*len(hand.f)
    obj=hand.finish('留记 · 松手',root)
    obj.data.uv_layers.new(name='掌纹').data.foreach_set('uv',data['uv'][:,::-1,:].ravel())
    def poses():
        palm=data['pebble']
        # Relax the thumb before the little finger. The two contact pads
        # at the front of the pebble slide away before the wrist rises.
        delay=np.clip(1.-palm[:,1:2]*37,0,2)
        for i in range(65):
            dt=((i+1-release+23)%64)-23
            if dt>33:
                dt=(41-dt)*1.5
            u=np.clip((dt-delay)*.1,0,1)
            u=u*u*(3-2*u)
            xyz=(1-u)**2*palm+2*u*(1-u)*data['float']+u*u*data['open']
            yield orient(xyz)
    loop_keys(obj,poses(),64,'安放 · 展指')
    return root


def basket(p, centre, scale=1):
    mats=straw()
    rng=Random(737)
    c=V(centre)
    def weave(t,u):
        r=.112+.056*sin(1.53*pi*u)
        return c+scale*V((r*cos(t),r*sin(t),.346*u))
    for i in range(18):
        u=i/18
        p.tube(rng.choice(mats), [weave(t,u) for t in (*angles(24),0)], .0097*scale,5)
    for t in angles(22):
        p.tube(mats[1],[weave(t,j/10) for j in range(11)],.0045*scale,5)
    p.tube(mats[2],[weave(t,1) for t in (*angles(24),0)],.011*scale)
    p.tube(mats[0],[weave(0,.96),c+scale*V((.091,.01,.412)), c+scale*V((-.078,.02,.437)),weave(pi,.96)],.006*scale)


def hull(root):
    timbers = [material('杉木'+str(i),(.158*s,.075*s,.034*s),surface='wood',rough=.61)
               for i,s in enumerate((.35,.61,.84,1,1.28,1.61))]
    planks = [material('浸水杉木'+str(i),(1.24*s,1.04*s,.82*s),surface='hull')
              for i,s in enumerate((.52,.81,.93,1.14,1.32))]
    mats=straw()
    rng=Random(219)
    p=Parts()

    def section(y):
        f=abs(y/2.6)
        return .705-.527*f**2.63, -.23+.458*f**3.15, .349+.276*f**2.35

    def plank(y, side, u, inset=0):
        w,b,t=section(y)
        return V((side*(w*(.66+.34*sqrt(max(0,u)))-inset),y,b+(t-b)*u))
    ends=[2.6*j/26 for j in range(-26,27)]
    uvs={}
    # Curved strakes built as solids with narrow caulk seams and a separate gunwale.
    for side in (-1,1):
        for i,m in enumerate([0,1,1,2,3,2,4]):
            lo=i/7
            hi=(i+1)/7-.002
            start=len(p.v)
            p.patch(planks[m],[[plank(y,side,u,r) for u,r in
                   [(lo,.002),(lo+.016,-.003),(hi-.016,-.003),(hi,.002),(hi,.038),(lo,.038)]]
                   for y in ends],True,True)
            # Each strake gets a continuous strip from one photographed board.
            for j in range(start,len(p.v)):
                u=(.014,.017,.091,.095,.098,.099)[(j-start)%6]+i*.111
                uvs[j]=(u,p.v[j][1]*.41+.385*i+.18*side)
        for u,r,m,w in [(1,.01,4,.046),(.9,-.003,0,.014),(.68,-.006,1,.012)]:
            p.tube(timbers[m],[plank(y,side,u,r) for y in ends], w,10)
    for sign in (-1,1):
        y=2.6*sign
        p.patch(timbers[2],[[plank(y+d,side,u) for side,u in [(-1,0),(1,0),(1,1),(-1,1)]]
                            for d in (0,-.041*sign)], True, True)
        for u in [1.,.61]:
            p.tube(timbers[4],[plank(y,s,u) for s in (-1,1)],.048,8)
    p.patch(timbers[0],[[plank(y,s,0) for s in (-1,1)] for y in ends])
    for y in [-2,-1.05,-.55,.05,.6,1.,1.94]:
        p.tube(timbers[3],[plank(y,s,u,.054) for s,u in [(-1,1),(-1,.7),(-1,.2),(-1,.04),(1,.04),(1,.2),(1,.7),(1,1)]],.035)
    for j in range(32):
        y=(j-15.5)*.155
        w,b,t=section(y)
        level=.20 if abs(y)>.87 else .104
        if abs(y)>1.99:
            level=t-.06
        width=w*(.84 if abs(y)<2 else .92)
        start=len(p.v)
        p.patch(rng.choice(planks[2:]), [[(x,y+dy,level+z) for dy,z in [(-.075,-.04),(.075,-.04),(.075,0),(-.075,0)]]
                    for x in (-width,width)],True,True)
        for k in range(start,len(p.v)):
            x,dy,z=p.v[k]
            uvs[k]=(.055+(j%8)*.111+.53*(dy-y),x*.48+.395*j)
    # Mooring ring, pegs and coiled line.
    for y in [-2.23,2.22]:
        z=section(y)[2]
        p.tube(timbers[1],[(0,y,z-.09),(0,y,z+.158)],.042)
        p.tube(timbers[2],[(-.086,y,z+.106),(.086,y,z+.106)],.025)
        for k in range(4):
            p.tube(mats[1],[(.044*cos(t),y+.044*sin(t),z+.014*k) for t in (*angles(24),0)],.008,5)
    p.tube(mats[2],[(.185+(.039+.00105*t)*cos(t),1.497+(.063+.00158*t)*sin(t),.22+.007*sin(2*t)) for t in [j*.25 for j in range(345)]],.009,5)
    deck=p.finish('舟 · 杉板船壳与甲板',root,False).data
    uv=deck.uv_layers.new(name='杉木纹理')
    uv.data.foreach_set('uv',np.asarray([uvs.get(v,(0,0)) for f in p.f for v in f],dtype=np.float32).ravel())

    p=Parts()
    # Split bamboo slats laid lengthwise, over steamed hoops and lashings.
    def arch(t,y,r=0):
        return V(((.692+r)*cos(t),y,.349+(.804+r)*sin(t)))
    for i in range(106):
        t=pi*(i+.5)/106
        p.tube(rng.choice(mats[1:]),[arch(t,y,rng.uniform(-.004,.004)) for y in (-.773,-.37,0,.361,.695)],.0125,6)
    for j in range(15):
        y=-.759+j*.103
        thick=j%7==0
        p.tube(timbers[1 if thick else 2],[arch(pi*i/48,y,.014) for i in range(49)],.025 if thick else .006,8)
        if thick:
            p.tube(timbers[2],[arch(pi*i/48,y,-.017) for i in range(49)],.025)
            for a in range(1,32):
                t=pi*a/32
                p.tube(mats[1],[arch(t-.016,y-.025),arch(t,y,.039),arch(t+.016,y+.025)],.005,4)
    for side in (-1,1):
        p.tube(timbers[2],[(side*.694,-.807,.39),(side*.694,.73,.39)],.031)
    basket(p,(-.26,1.117,.204))
    basket(p,(.11,.856,.121),.76)
    basket(p,(-.24,-.83,.112),.62)
    p.finish('舟 · 竹篷与鱼篓',root)


def boat(loc, yaw=0, crew=True):
    """A 5.2 m sampan. Local origin at waterline, prow +Y. Optional punting fisherman."""
    root=attach('武陵 · 渔舟')
    root.location=loc
    root.rotation_euler.z=yaw
    if '舟 · 杉板船壳与甲板' in bpy.data.meshes:
        for name in ('舟 · 杉板船壳与甲板','舟 · 竹篷与鱼篓'):
            attach(name,root,bpy.data.meshes[name])
    else:
        hull(root)
    if crew:
        person('fisher',(0,-1.43,.20),pi,'punt').parent=root
    else:
        p=Parts()
        p.tube(material('竹篙',(.245,.141,.052),surface='wood'),
               [(.29,-2.09,.49),(.31,-.73,.39),(.29,1.82,.42)],.018)
        p.finish('舟 · 竹篙',root)
    return root

"""绮春 · Sculpted foliage for the optional animated-film edition.

Call install() before building the set in a fresh Blender session. The orchard
still generates its seeded skeleton, wind hinges, petal tracks and collection
instances. Only their visible surfaces change. No billboards or alpha masks.
"""
from math import atan2, cos, pi, sin, sqrt, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

import landscape
import boughs
import orchard

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
Mesh = orchard._ColorMesh
_wood_recipe = landscape._leaf_cloud
_skeleton = orchard._tree
_spray_recipe = orchard._spray
_leaf_recipe = orchard._leaf
_twist = orchard._radial
_HONEY = V((1., .531, .049))
_ROSE = V((.612, .077, .167))
_ROUGE = V((.876, .18, .273))
_CREAM = V((1., .627, .574))


def _material(name, base, rough, vertex=True):
    name = '绮春 · ' + name
    if m := bpy.data.materials.get(name):
        return m
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*base, 1.)
    m.use_nodes = True
    m.roughness = rough
    shader = m.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*base, 1.)
    shader.inputs['Roughness'].default_value = rough
    shader.inputs['Specular IOR Level'].default_value = .29
    if vertex:
        rgb = m.node_tree.nodes.new('ShaderNodeVertexColor')
        rgb.layer_name = '春色'
        rgb.location = -330, 235
        m.node_tree.links.new(rgb.outputs[0], shader.inputs['Base Color'])
    return m


def _silk(macro=False):
    # k1, without the '桃源' prefix reserved for the realistic UV cutouts.
    return _material('透光花叶' + (' · 花蕊' if macro else ''), (.99,.303,.429), .56)


def _bark():
    return _material('老干', (.215,.084,.048), .64, False)


def _object(name, col, wood, bloom=None, origin=(0,0,0), painted=False):
    parts = [wood] if bloom is None else [wood, bloom]
    mesh = bpy.data.meshes.new(name)
    points = np.concatenate([np.asarray(part.v, dtype='f') for part in parts])
    points -= np.asarray(origin, dtype='f')
    f = np.asarray(wood.f, dtype='i')
    mesh.materials.append(_material('桃木细枝',(.251,.094,.066),.613) if painted else _bark())
    if bloom is not None:
        f = np.concatenate((f, np.asarray(bloom.f, dtype='i') + len(wood.v)))
        mesh.materials.append(_silk())
    mesh.vertices.add(len(points))
    mesh.vertices.foreach_set('co', points.ravel())
    mesh.loops.add(f.size)
    mesh.loops.foreach_set('vertex_index', f.ravel())
    mesh.polygons.add(len(f))
    mesh.polygons.foreach_set('loop_start', np.arange(0,f.size,3,dtype='i'))
    mesh.polygons.foreach_set('use_smooth', np.ones(len(f),dtype=bool))
    if bloom is not None:
        mesh.polygons.foreach_set('material_index', (np.arange(len(f)) >= len(wood.f)).astype('i'))
    mesh.update()
    if bloom is not None or painted:
        rgba = np.ones((len(points),4),dtype='f')
        if painted:
            rgba[:len(wood.v),:3] = wood.rgb
        if bloom is not None:
            rgba[len(wood.v):,:3] = bloom.rgb
        attr = mesh.color_attributes.new('春色','BYTE_COLOR','POINT')
        attr.data.foreach_set('color', rgba.ravel())
    obj = bpy.data.objects.new(name,mesh)
    col.objects.link(obj)
    obj.location = origin
    return obj


def _join(mesh, a, b, n):
    for k in range(n):
        j = (k+1)%n
        mesh.quad(a+k, a+j, b+j, b+k)


def _cap(mesh, a, start, n, flip=False):
    for k in range(n):
        p,q = start+k,start+(k+1)%n
        mesh.f.append((a,q,p) if flip else (a,p,q))


def _sweep(mesh, path, radii, sides, soften=.52):
    """Closed rounded taper with a continuous frame through the fork."""
    pts = [path[0]]
    for a,b,c in zip(path,path[1:],path[2:]):
        pts.append(b.lerp((a+c)*.5,soften))
    pts.append(path[-1])
    right = (pts[1]-pts[0]).orthogonal().normalized()
    first = len(mesh.v)
    for j,(p,r) in enumerate(zip(pts,radii)):
        axis = (pts[min(j+1,len(pts)-1)] - pts[max(j-1,0)]).normalized()
        around = axis.cross(right).normalized()
        right = around.cross(axis).normalized()
        start = len(mesh.v)
        for i in range(sides):
            a = i*tau/sides
            mesh.part(p+r*(right*cos(a)+around*sin(a)),(1,1,1))
        if j:
            _join(mesh,start-sides,start,sides)
    _cap(mesh,mesh.part(pts[0], (1,1,1)),first,sides,True)
    _cap(mesh,mesh.part(pts[-1]+axis*radii[-1]*.61, (1,1,1)),start,sides)


def _bead(mesh, center, a,b,c, color, sides=7, rows=3, curve=0.):
    """A soft oval, optionally curved up along its long axis."""
    start = mesh.part(center-c,color*.81)
    for j in range(1,rows):
        th = pi*j/rows
        ring = len(mesh.v)
        for i in range(sides):
            u,v = cos(i*tau/sides)*sin(th),sin(i*tau/sides)*sin(th)
            off = a*u+b*v+c*(curve*u*u-cos(th))
            mesh.part(center+off,color*(.95+.075*u+.087*v-.15*cos(th)))
        if j==1:
            _cap(mesh,start,ring,sides,True)
        else:
            _join(mesh,ring-sides,ring,sides)
    _cap(mesh,mesh.part(center+c,color*1.12),ring,sides)


def _oval(mesh, center, axis, r, h, color, sides=7, rows=3):
    u = axis.orthogonal().normalized()
    _bead(mesh,center,u*r,axis.cross(u)*r,axis*h,color,sides,rows)


def _blade(mesh, p, tip, normal, length, width, tint, detail=False):
    """A folded, plump leaf with a soft crest and a narrow petiole."""
    side = normal.cross(tip).normalized()
    up = tip.cross(side).normalized()
    scale = length*width
    seg = 9 if detail else 3
    sides = 8 if detail else 4
    root = mesh.part(p, tint*.73)
    for j in range(1,seg+1):
        t = j/(seg+1)
        bend = .126*sin(t*pi)-.043*t*t
        ctr = p+length*(t*tip+bend*up)
        w = scale * sin(pi*t)**.62*(1.18-.42*t)
        start = len(mesh.v)
        for k in range(sides):
            ang = k*tau/sides
            v = cos(ang)
            h = sin(ang)*.34-.14*abs(v)
            c = tint*(.8+.34*t+.125*sin(ang)+.093*v)
            if k==sides//4:
                c = c.lerp(V((.76,.852,.241)),.109)
            mesh.part(ctr+w*(side*v+up*h),c)
        if j==1:
            _cap(mesh,root,start,sides,True)
        else:
            _join(mesh,start-sides,start,sides)
    _cap(mesh,mesh.part(p+length*(tip-.043*up),tint*1.25),start,sides)


def _leaf(lush,detail=False):
    m = Mesh()
    tint = V((.132,.336,.123)) if lush else V((.286,.495,.108))
    _blade(m,V(),X,Z,1.,.278 if lush else .225,tint,detail)
    return m


def _flower(m,p,n,r,tone,spin,near):
    """Five spoon petals overlap around a raised yolk-coloured button."""
    u = _twist(n,spin)
    v = n.cross(u)
    for i in range(5):
        a = i*tau/5.
        radial = u*cos(a)+v*sin(a)
        across = n.cross(radial)
        slope = .29+.122*sin(spin+2*i)
        x = (radial+n*slope).normalized()
        z = x.cross(across)
        center = p+r*(x*.517+n*(.061+.041*sin(4*i+spin)))
        hue = tone*(1.+.085*cos(spin+i*1.42))
        count = 23 if near==2 else 11 if near else 9
        top = m.part(center+z*(.206*r),hue)
        start = len(m.v)
        for j in range(count):
            a = j*tau/count
            t,w = cos(a),sin(a)
            off = x*(.545*t)+across*(.388*w*(1.+.185*t))
            edge = center+r*(off+z*(.106*t*t+.058*w*w))
            pink = _ROUGE.lerp(hue, min(1.,.94+.61*t))
            m.part(edge, pink*(.99+.1*t))
        _cap(m,top,start,count)
        _cap(m,m.part(center-z*(.192*r),hue*.814),start,count,True)
    if near:
        _oval(m,p+n*(.17*r),n,r*.289,r*.137,_ROSE,7,3)
    _oval(m,p+n*(.293*r),n,r*.187,r*.152,_HONEY,15 if near==2 else 8 if near else 6,5 if near==2 else 3)


def _cloud(m,center,axis,extent,low,high,rng,detail):
    """A single continuous crown pad, swollen where its shoots diverge."""
    major,minor,up = axis
    sx,sy,sz = extent
    a,b = rng.uniform(0,tau),rng.uniform(0,tau)
    v0,f0 = len(m.v),len(m.f)
    def point(phi,z):
        rad = sqrt(max(0.,1.-z*z))
        x,y = rad*cos(phi),rad*sin(phi)
        f = .121*sin(3*phi+a)+.059*cos(5*phi+b)
        dr = 1.+rad*f+.099*z*sin(phi+a)+.146*z
        dz = .18*x+.066*y+.119*rad*cos(2*phi+b)+.088*rad*z*sin(4*phi+a)
        # Bias the growth towards one side: a taper at one end and a
        # lifted shoulder at the other. No two adjacent pads share a seam.
        drift = .212*x-.216*x*x+.093*y
        pos = center + major*(x*dr*sx) + minor*((y-.296*x*y)*dr*sy) + up*((z+dz+drift)*sz)
        norm = (major*(x/sx)+minor*(y/sy)+up*(z/sz)).normalized()
        return pos,norm
    sides,rows = ((48,25) if detail==2 else (30,15) if detail else (18,9))
    root = m.part(center-up*sz,low)
    for j in range(1,rows):
        z = -cos(j*pi/rows)
        start = len(m.v)
        for i in range(sides):
            phi = tau*(i+.32*(j%2))/sides
            p,n = point(phi,z)
            light = min(1.,max(.0,.47+.495*z+.084*cos(2*phi+b)))
            color = low.lerp(high,light)
            m.part(p,color*(1.+.058*sin(phi*3-a)))
        if j==1:
            _cap(m,root,start,sides,True)
        else:
            _join(m,start-sides,start,sides)
    _cap(m,m.part(center+up*sz,high),start,sides)
    if not detail:
        return None
    # A blossom is embedded in the actual surface of the mesh. Sampling
    # the continuous analytic equation alone would float it above a chord.
    surface = BVHTree.FromPolygons(m.v[v0:],[[k-v0 for k in f] for f in m.f[f0:]],
                                   all_triangles=True)
    def attach(phi,z):
        p,n = point(phi,z)
        q,normal,_,_ = surface.find_nearest(p)
        return q,(n+normal).normalized()
    return attach


def _foliage(wood, leaves, records, rng, near, green, palette):
    """Fit a low pad to actual bearing shoots in their horizontal frame."""
    branch = next((r[0] for r in records if r[2]==7),None)
    twigs = [p for p,r,n in records if n==4]
    shoots = [p for p,r,n in records if n==3]
    tip = branch is None
    if tip:
        branch = twigs[0]
    path = [branch[i] for i in (0,2,len(branch)-1)] if tip else [branch[i] for i in (0,2,4,6,7)]
    thickness = .027 if tip else rng.uniform(.053,.081)
    ends = np.asarray([p[-1] for p in shoots]+[p[-1] for p in twigs])
    mean = ends.mean(0)
    centre = V(mean).lerp(branch[-1],.155)
    if green:
        centre.z += .067+.133*min(1.,max(0.,3.35-centre.z))
    # The lower arm is still the old branch, including the last hinge.
    # Turn its taper into the raised centre of the thick crown, rather
    # than letting spindly cut ends poke out of the silhouette.
    path.append(centre)
    _sweep(wood,path,orchard._taper(path,thickness,.016),5 if tip else 6)
    spread = ends - np.asarray(centre)
    direction = atan2(2*(spread[:,0]*spread[:,1]).sum(),
                      (spread[:,0]**2-spread[:,1]**2).sum())*.5
    u = V((cos(direction),sin(direction),rng.uniform(-.27,.27))).normalized()
    v = Z.cross(u).normalized()
    w = u.cross(v)
    q = spread @ np.asarray([u,v,w]).T
    radius = np.percentile(abs(q),86,axis=0)
    radii = np.maximum(radius + ([.191,.169,.135] if green else [.132,.122,.118]),
                       [.34,.26,.243])
    radii *= [1.07,.914,.716 if green else .762]
    if tip:
        radii *= .79
    low,high = palette
    tone = rng.uniform(.83,1.12)*min(1.04,.723+.073*centre.z)
    low,high = low*tone,high*tone
    point = _cloud(leaves,centre,(u,v,w),radii,low,high,rng,2 if near==2 else 1)
    spin = rng.uniform(0,tau)
    if rng.random() < .38 and not tip:
        # Offset one smaller lobe towards an actual outlying shoot.
        end = int(np.argmax((q[:,:2]**2).sum(1)))
        c = centre.lerp(V(ends[end]),.641)
        _cloud(leaves,c,(u,v,w),radii*rng.uniform(.53,.72),
               low*1.09,high*1.05,rng,1 if near==2 else 0)
        side = c-path[2]
        _sweep(wood,[path[1],path[2]+side*.32-Z*.04,c],[.039,.027,.013],5)
    if green:
        for j in range(rng.randint(1,3)):
            angle = spin+j*2.4
            p,n = point(angle,rng.uniform(-.71,.68))
            side = n.cross(Z).normalized()
            for k in (-1,1):
                size = rng.uniform(.23,.411)
                d = (n*.43+Z*rng.uniform(.135,.33)+side*(k*.65)).normalized()
                tint = high.lerp(V((.524,.704,.138)),rng.uniform(.21,.74))
                _blade(leaves,p-.041*n,d,Z,size,.31,tint)
        # Curl a few larger leaves down around the dim lower rim.
        p,n = point(spin+1.271,-.832)
        side = n.cross(Z).normalized()
        for k in (-1,1):
            d = (n*.456+side*(k*.706)).normalized()
            _blade(leaves,p-.035*n,d,Z,.316+.033*k,.339,
                   high.lerp(V((.38,.53,.211)),.52))
        return
    count = (2 if tip else rng.randint(4,6)) if near else rng.randint(2,4)
    for j in range(count):
        angle = spin+j*2.4
        coast = rng.uniform(-.67,.63)
        # On the three pads surrounding the close-up twig the large
        # blossoms favour the sunlit top. Keep their bellies quiet, with
        # little ruby buds instead of another giant flower in silhouette.
        if near==2:
            coast = .57+.56*coast
        p,n = point(angle,coast)
        r = rng.uniform(.143,.253)*(.613 if near==2 else .78 if tip else 1.)
        petal = V((1.,.401,.511)).lerp(_CREAM,rng.uniform(.14,1.))
        _flower(leaves,p-n*.014,n,r,petal,angle,near)
        if rng.random()<.41:
            tipdir = (n*.293+n.cross(Z).normalized()*.94+Z*.312).normalized()
            _blade(leaves,p-.012*n,tipdir,n,r*1.39,.28,V((.245,.476,.115)))
        if j==0 and not tip:
            # Two or three neighbouring blossoms grow as a little bouquet.
            delta = min(1.31,r*1.9/max(.18,.77*radii[1]+.23*radii[0]))
            q,s = point(angle+delta,coast*.83+.054)
            _flower(leaves,q-s*.01,s,r*.631,_CREAM,angle+.61,False)
            q,s = point(angle+delta*.85,coast*.6-.31)
            _oval(leaves,q+s*.013,s,r*.29,r*.374,_ROUGE,7,3)
    if not tip:
        p,n = point(spin+2.618,rng.uniform(-.58,.77))
        r = rng.uniform(.057,.099)
        _oval(leaves,p+.21*r*n,n,r,r*1.185,_ROUGE.lerp(_CREAM,.134),
              13 if near==2 else 7,6 if near==2 else 3)


class _Skeleton:
    """Record the original fork locations without generating textured tubes."""
    def __init__(self,rng):
        self.rng = rng
        self.records = []

    def stem(self,path,radii,sides):
        self.records.append((path,radii,sides))
        # Match the three UV/phase draws, one bark variation per side, and
        # the original vertex jitter. This keeps all subsequent forks fixed.
        for _ in range(3+sides*(1+len(path))):
            self.rng.random()

    def build(self,collection,graft=False):
        if not graft:
            return None
        wood = Mesh()
        roots = 0
        for path,radii,n in self.records:
            if n==22:
                _sweep(wood,[path[0]-Z*.233,*path[1:]],[r*1.18 for r in radii],16)
            elif n==11:
                _sweep(wood,path,[r*1.39 for r in radii],9)
            elif n==9:
                roots += 1
                if roots%3==1:
                    continue
                toe = path[3]*.848
                _sweep(wood,[path[0],path[1],path[2],toe-Z*.13,toe-Z*.394],
                       [.114,.133,.127,.099,.062],8)
        return _object('绮春 · 盘根与主干',collection,wood)


def _tree(col,seed,green,near):
    rng = Random(1913*seed+213)
    if green:
        palette = rng.choice(((V((.052,.192,.097)),V((.291,.528,.16))),
                              (V((.055,.196,.143)),V((.215,.471,.209))),
                              (V((.102,.214,.086)),V((.39,.59,.112)))))
    else:
        palette = (_ROSE.lerp(_ROUGE,rng.uniform(.1,.84)),
                   V((1.,rng.uniform(.367,.539),rng.uniform(.445,.591))))
    def draw(records,wood,color,hero=False):
        starts = [i for i,r in enumerate(records) if r[2]==7] or [0]
        for start,end in zip(starts,starts[1:]+[len(records)]):
            _foliage(wood,color,records[start:end],rng,2 if hero else near,green,palette)

    class Carrier(_Skeleton):
        def build(self,collection,graft=False):
            if graft:
                return super().build(collection,True)
            wood,color = Mesh(),Mesh()
            draw(self.records,wood,color)
            return _object('绮春 · 春木' if green else '绮春 · 桃花',collection,wood,color)
    class Recipe(Mesh):
        def build(self,name,collection):
            # The crown and branches already share a coloured mesh.
            return None

    def fork(collection,origin,recipe,scaffold,rank,pivot,bark,silk):
        wood,color = Mesh(),Mesh()
        # The two large silhouettes behind the macro spray, and the
        # adjacent bough entering frame as the camera moves. Extra rings
        # here cost much less than subdividing every tree on the banks.
        hero = (seed,scaffold,rank) in {(853,5,1),(931,4,2),(853,3,5)}
        draw(origin.records,wood,color,hero)
        ob = _object(f'春风枝组 · {scaffold+1} · {rank+1}',collection,wood,color,pivot)
        ob['scaffold'],ob['rank'] = scaffold,rank
        # Preserve the wind rig's lever, which is the original centroid of
        # all flower and leaf vertices before the surface simplification.
        centers = []
        for proto,items in recipe.groups.items():
            transforms = np.asarray(items,dtype='f')
            p = np.asarray(proto.v,dtype='f')
            centers.append((p@transforms[:,1:4]+transforms[:,:1]).reshape(-1,3))
        ob['lever'] = (np.concatenate(centers)-np.asarray(pivot,dtype='f')).mean(0).tolist()
    saved = orchard._Wood, orchard._ColorMesh, boughs.group
    try:
        orchard._Wood, orchard._ColorMesh, boughs.group = Carrier, Recipe, fork
        orchard._leaf = _leaf_recipe
        _skeleton(col,seed,green,near)
    finally:
        orchard._Wood, orchard._ColorMesh, boughs.group = saved
        orchard._leaf = _leaf



def _spoon(m, angle, spread, curl, length, phase, rings, sides):
    """Closed clay petal. Its heel is the pivot of the last shot."""
    radial = V((cos(angle),sin(angle),0))
    side = Z.cross(radial)
    def sample(t,u,v):
        area = max(0.,sin(t*pi))**.56
        width = area*(.319+.322*t)
        # Dip the lip slightly at the centre; turn up the thinner edges.
        y = u*width
        x = t*spread+.047 - .05*t**6/(1.+78*y*y)
        roll = .106+.085*sin(phase)
        h = curl*t+.033*sin(t*pi)+roll*y+.263*y*y
        h += .045*sin(phase-.24)*t*t + area*v*(.108-.042*t)
        p = (radial*x+side*(y+.029*t*t*cos(phase))+Z*h)*length
        fade = t*t*(3.-2.*t)
        c = _ROUGE.lerp(V((1.,.671,.697)),min(1.,fade*1.26))
        c += V((.066,.042,.026))*(y+.42*v)
        return m.part(p,c)
    first = sample(0.,0.,0.)
    for j in range(1,rings+1):
        t = .5-.5*cos(pi*j/(rings+1))
        ring = len(m.v)
        for k in range(sides):
            a = tau*k/sides
            sample(t,cos(a),sin(a))
        if j==1:
            _cap(m,first,ring,sides,True)
        else:
            _join(m,ring-sides,ring,sides)
    _cap(m,sample(1.,0.,0.),ring,sides)


def _petal(m,angle,spread,curl,length,phase,fine):
    # The independently animated foreground and Geometry Nodes drifts
    # share this inexpensive, fully volumetric prototype.
    _spoon(m,angle,spread,curl,length,phase,4 if fine else 3,6 if fine else 4)


def _macro(rng,cup,loose=None):
    m = Mesh()
    _oval(m,-Z*.076,Z,.192,.151,V((.393,.219,.076)),10,5)
    _oval(m,Z*.098,Z,.282,.124,_ROSE,13,5)
    rand = rng.uniform
    for i in range(5):
        angle = i*tau/5 + rand(-.095,.095)
        blade = loose if i==0 and loose is not None else m
        curl = cup+rand(-.071,.089)
        length,phase = rand(.91,1.04),rand(0,tau)
        _spoon(blade,angle,1.-cup*.33,curl,length,phase,11,12)
        if blade is loose:
            # orchard._release reads the central heel by its original index.
            heel = orchard._MACRO_GRID[1]//2
            for seq in (blade.v,blade.rgb):
                seq[heel],seq[0] = seq[0],seq[heel]
            blade.f = [tuple(heel if q==0 else 0 if q==heel else q for q in f) for f in blade.f]
        a = angle+pi/5
        u = V((cos(a),sin(a),.169)).normalized()
        _oval(m,u*.245-Z*.091,u,.085,.229,V((.387,.243,.064)),6,3)
    for i in range(27):
        # Still consume the original five draws per filament; reducing the
        # count must not move the smaller blossoms distributed on the branch.
        root,reach,height = rand(.05,.114),rand(.112,.397),rand(.326,.513)
        thickness,honey = rand(.005,.009),rand(.24,.65)
        if i>=7:
            continue
        a = i*tau/7+.14*cup
        u = V((cos(a),sin(a),0))
        end = u*(.199+.16*reach)+Z*(.218+.39*height+.156*cup)
        start = Z*.135+u*root
        _oval(m,(start+end)*.5,(end-start).normalized(),.016+thickness,
              (end-start).length*.566,V((.99,.413,.162)),6,3)
        _oval(m,end,(u*.62+Z).normalized(),.052,.067,
              V((1.,.471+.36*honey,.069)),8,4)
    _oval(m,Z*.209,Z,.075,.24,V((1.,.629,.163)),8,4)
    _oval(m,Z*.46,Z,.069,.057,V((1.,.795,.266)),9,4)
    return m


def _bud():
    m = Mesh()
    _oval(m,Z*.158,Z,.429,.392,V((.313,.306,.062)),9,5)
    for i in range(5):
        a = tau*i/5
        u = V((cos(a),sin(a),0))
        _oval(m,Z*(.624+.054*sin(i*11.7))+u*.204,(Z-u*.219).normalized(),
              .254,.512,_ROUGE.lerp(_CREAM,i*.067),8,6)
    return m




class _FlowerWood(_Skeleton):
    """Cubic sweeps through the existing bud sockets of the macro twig."""
    def build(self,collection,graft=False):
        wood = Mesh()
        for path,radii,sides in self.records:
            smooth,profile = [],[]
            steps = 5 if sides==10 else (3 if sides==7 else 1)
            for i,(a,b) in enumerate(zip(path,path[1:])):
                d0 = (b-path[max(0,i-1)])*.5
                d1 = (path[min(i+2,len(path)-1)]-a)*.5
                for j in range(steps):
                    t = j/steps
                    u = 1.-t
                    smooth.append(a*(u*u*(1.+2*t))+d0*(t*u*u)
                                  +b*(t*t*(1.+2*u))-d1*(t*t*u))
                    r = u*radii[i]+t*radii[i+1]
                    profile.append(r*(1.-.056*sin(t*pi)))
            smooth.append(path[-1])
            profile.append(radii[-1])
            n = 19 if sides==10 else (10 if sides==7 else 7)
            first = len(wood.v)
            _sweep(wood,smooth,profile,n,0.)
            # A russet underside, sun-warmed top and small elongated
            # lenticels follow the cylindrical surface in all views.
            for j,(p,r) in enumerate(zip(smooth,profile)):
                for k in range(n):
                    i = first+j*n+k
                    normal = (wood.v[i]-p).normalized()
                    h = .461+.401*normal.z+.077*cos(k*4*tau/n+.18*j)
                    wood.rgb[i] = V((.097,.035,.027)).lerp(V((.353,.134,.058)),h)
            wood.rgb[-2:] = [V((.233,.082,.035))]*2
            if sides!=10:
                continue
            for j in range(2,len(smooth)-2,4):
                r = profile[j]
                nrm = (wood.v[first+j*n+(j*3+4)%n]-smooth[j]).normalized()
                tangent = (smooth[j+1]-smooth[j-1]).normalized()
                side = tangent.cross(nrm)
                p = smooth[j]+nrm*(.984*r)
                _bead(wood,p,(side+tangent*.24)*(.381*r),tangent*(.091*r),
                      nrm*(.056*r),V((.415,.198,.089)),7,3)
        return _object('绮春 · 桃木细枝',collection,wood,painted=True)


def _spray(col,seed):
    previous = orchard._Wood
    try:
        orchard._Wood = _FlowerWood
        _spray_recipe(col,seed)
    finally:
        orchard._Wood = previous


def _hillside(proto, materials, rng, detail):
    """Silhouette trees. Keep the hillside's original scatter random stream.

    The procedural trunk already encodes the height and lean of each species.
    Reuse that object as the Geometry Nodes prototype for all its instances.
    """
    obj = _wood_recipe(proto,materials,rng,detail)
    mesh = obj.data
    sides = 6 if detail else 4
    tip = sum((v.co for v in mesh.vertices[sides:2*sides]),V())/sides
    needle = proto%4 == 0
    # Broad, low profiles in the high country let the skyline follow the
    # actual terrain. Taper the pine variants gently, with no pointed ends.
    height = tip.z*(.814 if needle else .982)*(1. if detail else .77)
    width = height*(.39 if needle else .529)
    palette = ((.124,.304,.177),(.217,.383,.145),(.091,.267,.173),
               (.199,.336,.139),(.151,.311,.137),(.138,.327,.193))
    tone = V(palette[proto%len(palette)])*(1. if detail else .836)
    phase = proto*orchard.GOLDEN
    crown = Mesh()
    count = 5
    axis = V((tip.x*.68,0.,height*.57))
    start = crown.part(-Z*1.15,V((.128,.061,.034)))
    for offset,r in ((-Z*1.15,.169),(axis,.091)):
        for i in range(count):
            a = i*tau/count
            color = V((.151,.08,.044))*(.86+.25*cos(a))
            crown.part(offset+V((r*cos(a),r*sin(a),0)),color)
    _cap(crown,start,start+1,count,True)
    _join(crown,start+1,start+1+count,count)
    _cap(crown,crown.part(axis,tone*.581),start+1+count,count)
    def pad(center,w,d,h,sides,rows,shade):
        base = crown.part(center-Z*h,tone*(.51*shade))
        for j in range(1,rows):
            angle = pi*j/rows
            z = -cos(angle)
            ring = len(crown.v)
            for i in range(sides):
                a = (i+.31*(j%2))*tau/sides
                bend = .096*cos(3*a+phase)+.056*cos(2*a-phase)
                radius = sin(angle)*(1.+bend-z*(.201 if needle else .054))
                x,y = radius*cos(a),radius*sin(a)
                crest = z+.173*x-.069*y+.089*sin(angle)*cos(3*a-phase)
                loc = center+V((w*x,d*y,h*crest))
                color = tone*((.916+.317*z+.043*sin(a+phase))*shade)
                crown.part(loc,color)
            if j==1:
                _cap(crown,base,ring,sides,True)
            else:
                _join(crown,ring-sides,ring,sides)
        _cap(crown,crown.part(center+Z*h,tone*(1.231*shade)),ring,sides)

    pad(axis,width,width*.856,height*.473,11,6,1.)
    if detail:
        off = V((cos(phase),sin(phase),-.097))*width*.726
        pad(axis+off,width*.615,width*.53,height*.285,8,4,.85)
    mesh.clear_geometry()
    mesh.materials.clear()
    mesh.materials.append(_material('山林',(.166,.324,.142),.73))
    mesh.from_pydata(crown.v,[],crown.f)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(crown.f),dtype=bool))
    mesh.update()
    attr = mesh.color_attributes.new('春色','BYTE_COLOR','POINT')
    rgba = np.ones((len(crown.v),4),dtype='f')
    rgba[:,:3] = crown.rgb
    attr.data.foreach_set('color',rgba.ravel())
    return obj


def install():
    """Opt in for this Blender build. Merely importing the module has no effect."""
    orchard._bark, orchard._silk, orchard._tree = _bark, _silk, _tree
    orchard._leaf, orchard._petal, orchard._macro, orchard._bud = _leaf, _petal, _macro, _bud
    landscape._leaf_cloud = _hillside
    orchard._spray = _spray

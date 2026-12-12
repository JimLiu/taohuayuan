"""鸡犬相闻 — hand-shaped farm animals. Local -Y is the nose, z=0 the ground."""

from math import asin, atan2, hypot, sin, cos, pi, tau
from random import Random

import bpy
import numpy as np
from mathutils import Matrix, Vector

BLACK = (.012, .008, .006)
WHITE = (.854, .77, .614)


def _tint(c, f):
    return tuple(min(1, x*f) for x in c)


def _coat():
    name = '桃源 · 羽毛与短绒'
    if mat := bpy.data.materials.get(name):
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    n = mat.node_tree.nodes
    link = mat.node_tree.links.new
    bsdf = n.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = .64
    bsdf.inputs['Sheen Weight'].default_value = .083
    rgb = n.new('ShaderNodeVertexColor')
    rgb.layer_name = '毛色'
    rgb.location = (-720, 200)
    noise = n.new('ShaderNodeTexNoise')
    noise.location = (-940,-50)
    noise.inputs['Scale'].default_value = 87
    noise.inputs['Detail'].default_value = 3.
    mix = n.new('ShaderNodeMixRGB')
    mix.location = (-375, 200)
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = .59
    link(rgb.outputs[0], mix.inputs[1])
    link(noise.outputs[0], mix.inputs[2])
    link(mix.outputs[0], bsdf.inputs['Base Color'])
    bump = n.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .18
    bump.inputs['Distance'].default_value = .0022
    bump.location = (-375, -120)
    link(noise.outputs[0], bump.inputs['Height'])
    link(bump.outputs[0], bsdf.inputs['Normal'])
    return mat


class _Model:
    def __init__(self):
        self.v, self.c, self.f = [], [], []
        self.rng = Random(85)

    def loft(self, profile, coat, sides=14, bottom=None, stride=2):
        """A sequence of ellipses, tangent to a Catmull-Rom spine."""
        line = [Vector(row) for row in profile]
        rings = []
        for i in range(len(line)-1):
            a,b,c,d = line[max(0,i-1)],line[i],line[i+1],line[min(i+2,len(line)-1)]
            for j in range(stride):
                t = j/stride
                rings.append(b + .5*t*((c-a) + t*(2*a-5*b+4*c-d + t*(-a+3*b-3*c+d))))
        rings.append(line[-1])
        path = [Vector(row[:3]) for row in rings]
        right = Vector((1,0,0))
        start = len(self.v)
        for i, (p, row) in enumerate(zip(path, rings)):
            axis = (path[min(i+1,len(path)-1)] - path[max(i-1,0)]).normalized()
            if abs(right.dot(axis)) > .96:
                right = axis.orthogonal().normalized()
            top = axis.cross(right).normalized()
            right = top.cross(axis).normalized()
            f = i/(len(path)-1)
            for j in range(sides):
                a = tau*j/sides
                q = p + right*(cos(a)*row[3]) + top*(sin(a)*row[4])
                self.v.append(q)
                color = coat(f,a,q) if callable(coat) else coat
                if bottom and sin(a)<0:
                    color = tuple(c - sin(a)**3*(b-c) for c,b in zip(color,bottom))
                self.c.extend((*_tint(color,self.rng.uniform(.93,1.06)),1))
                if i:
                    k = start + i*sides+j
                    l = start + i*sides+(j+1)%sides
                    self.f.append((k-sides,l-sides,l,k))
        self.f.append(tuple(reversed(range(start,start+sides))))
        self.f.append(tuple(range(len(self.v)-sides,len(self.v))))

    def oval(self, pos, sizes, coat, angle=0, sides=12, bottom=None):
        x,y,z = pos
        rx,ry,rz = sizes
        rows = []
        for i in range(10):
            a = .067+(pi-.134)*i/9
            rows.append((x,y+cos(a)*ry*cos(angle),z+cos(a)*ry*sin(angle),
                         rx*sin(a),rz*sin(a)))
        self.loft(rows,coat,sides,bottom,1)

    def build(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        mesh.polygons.foreach_set('use_smooth',[True]*len(self.f))
        colors = mesh.color_attributes.new('毛色','BYTE_COLOR','POINT')
        colors.data.foreach_set('color',self.c)
        mesh.materials.append(_coat())
        mesh.update()
        return mesh


def _join_coat(animal):
    """Voxel-union the haunches, shoulder and neck, retaining coat markings."""
    import bmesh
    mesh = animal.data
    mesh.remesh_voxel_size = .0055
    mesh.use_remesh_fix_poles = False
    mesh.use_remesh_preserve_volume = False
    mesh.use_remesh_preserve_attributes = True
    with bpy.context.temp_override(object=animal, active_object=animal):
        bpy.ops.object.voxel_remesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for _ in range(6):
        bmesh.ops.smooth_vert(bm,verts=bm.verts[:],factor=.74,use_axis_x=True,
                              use_axis_y=True,use_axis_z=True)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()



def _empty(label,loc,yaw=0):
    root = bpy.data.objects.new(label,None)
    root.empty_display_size = .052
    root.location = loc
    root.rotation_euler.z = yaw
    bpy.context.scene.collection.objects.link(root)
    return root


def _part(root, label, model, pivot, parent_pivot=(0,0,0), merge=False):
    """All sculpting is done in bind-pose coordinates, rotations in joint space."""
    obj = bpy.data.objects.new(label,model.build(label))
    bpy.context.scene.collection.objects.link(obj)
    if merge:
        _join_coat(obj)
    obj.parent = root
    obj.location = Vector(pivot)-Vector(parent_pivot)
    obj.data.transform(Matrix.Translation(-Vector(pivot)))
    return obj


def _loop(period,pose,*parts):
    """Keep separate joint transforms so both Cycles and Metal see the motion."""
    for f in range(period+1):
        pose(f%period)
        for obj in parts:
            for prop in ('location','rotation_euler'):
                obj.keyframe_insert(prop,frame=f+1)
    for obj in parts:
        ad = obj.animation_data
        for curve in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
            curve.modifiers.new('CYCLES')
            for k in curve.keyframe_points:
                k.interpolation = 'LINEAR'


def _fur(base,seed,count,length,region):
    """Sample the fused hide by area. Comb tapered guard hairs along the limbs."""
    rng = np.random.default_rng(seed)
    mesh = base.data
    mesh.calc_loop_triangles()
    def read(data,attr,n,kind='f'):
        buf = np.empty((len(data),n),dtype=kind)
        data.foreach_get(attr,buf.ravel())
        return buf
    xyz = read(mesh.vertices,'co',3)
    normals = read(mesh.vertices,'normal',3)
    color = read(mesh.color_attributes['毛色'].data,'color',4)
    tri = read(mesh.loop_triangles,'vertices',3,'i')
    area = read(mesh.loop_triangles,'area',1).ravel().astype(float)
    area /= area.sum()
    ids = tri[rng.choice(len(area),count,p=area)]
    uvw = rng.dirichlet([1,1,1],size=count).astype('f')
    def sample(v):
        return (uvw[:,:,None]*v[ids]).sum(axis=1)
    def unit(v):
        return v/np.maximum(1e-6,np.linalg.norm(v,axis=1,keepdims=True))
    points = sample(xyz)
    normal = unit(sample(normals))
    colors = sample(color)
    x,y,z = (points+np.array(base.location)).T
    guide = np.zeros_like(points)
    guide[:,1] = .78
    guide[:,2] = -.63
    # Short hairs around the muzzle and feet, longer ones at the ruff and brush.
    amount = np.ones(count,dtype='f')
    if region=='body':
        amount *= np.clip((z-.04)*3.7,.28,1.18)
        guide[:,1] = np.clip((z-.19)*4,0,1)
    elif region=='head':
        amount *= np.where((y<-.411)|(z>.71),.32,1.27)
        guide[:,2] = np.where(z>.69,.71,-.64)
    elif region=='leg':
        guide[:,1] = .12+.12*np.sin(x*90.+14.*z)
        guide[:,2] = -1.
        amount *= np.clip(1.12+2.34*points[:,2]+.13*np.cos(x*61.),.59,1.32)
    elif region=='ruff':
        # Parting down the sternum. Keep the tips at the withers short and
        # let the lower tufts overhang the moving shoulder.
        guide[:,0] = .34*np.tanh(31*x) + .078*np.sin(z*95.)
        guide[:,1] = np.clip(4.2*(z-.389),-.1,.73)
        guide[:,2] = -1.
        amount *= np.clip(.67+2.65*(.57-z)+.14*np.sin(x*123.+y*49.),.52,1.27)
    else:
        guide[:,1] = -.4
        guide[:,2] = np.where(y>.35,.82,-.57)
        amount *= np.clip((z-.455)*5,.43,1.42)
    keep = (colors[:,0] > (.055 if region in ('leg','ruff') else .08)) & (z>.025)
    if region=='head':
        keep &= (y>-.512) & ((z<.704)|(y>-.337))
        keep &= (y>-.41) | (((np.abs(x)-.058)/.014)**2+((z-.64)/.0105)**2>1.)
    guide += rng.normal(0,.215,guide.shape)
    tip = guide-normal*(guide*normal).sum(axis=1,keepdims=True)
    right = unit(np.cross(tip,normal))
    tip = unit(tip+normal*rng.uniform(.09,.52,(count,1)))
    tip *= (amount*length*rng.uniform(.56,1.26,count))[:,None]
    width = (.00015,.00064) if region=='leg' else (.00033,.0011)
    right *= rng.uniform(*width,(count,1))
    inner = points-normal*(.00034 if region=='leg' else .00078)
    verts = np.stack([inner-right,inner+right,
                      points+tip*.52-right*.66,points+tip*.52+right*.66,
                      points+tip],axis=1)[keep]
    colors = (colors*rng.uniform(.75,1.23,(count,1)))[keep]
    colors = colors[:,None,:]*np.array([.69,.69,1.,1.,1.24])[None,:,None]
    colors[:,:,3] = 1
    n = len(verts)
    tris = np.array([[0,1,3],[3,2,0],[2,3,4]],dtype='i')+np.arange(n,dtype='i')[:,None,None]*5
    coat = bpy.data.meshes.new('短绒 · '+region)
    coat.vertices.add(n*5)
    coat.vertices.foreach_set('co',verts.astype('f').ravel())
    coat.loops.add(tris.size)
    coat.loops.foreach_set('vertex_index',tris.ravel())
    coat.polygons.add(n*3)
    coat.polygons.foreach_set('loop_start',np.arange(0,tris.size,3,dtype='i'))
    coat.polygons.foreach_set('use_smooth',np.ones(n*3,dtype=bool))
    coat.update()
    coat.color_attributes.new('毛色','BYTE_COLOR','POINT').data.foreach_set(
        'color',colors.astype('f').ravel())
    coat.materials.append(_coat())
    obj = bpy.data.objects.new(coat.name,coat)
    obj.parent = base
    bpy.context.scene.collection.objects.link(obj)


def dog(loc,yaw=0):
    """A tawny village dog. Tail wags and ear turns follow the people nearby."""
    root = _empty('黄犬',loc,yaw)
    m = _Model()
    tan = (.547,.242,.073)
    dark = (.231,.078,.022)
    beige = (.783,.525,.25)
    def coat(f,a,p):
        return _tint(tan,1.22-.57*max(0,sin(a)))
    m.loft([(0,.389,.398,.017,.026),(0,.347,.418,.078,.085),
            (0,.261,.426,.107,.111),(0,.147,.432,.087,.089),
            (0,.055,.417,.094,.102),(0,-.087,.407,.115,.129),
            (0,-.174,.402,.112,.149),(0,-.24,.414,.093,.11),
            (0,-.286,.428,.042,.037)],coat,22,beige)
    for s in (-1,1):
        for front in (True,False):
            x = s*(.077 if front else .081)
            y = (-.176 - s*.037) if front else (.307 + s*.058)
            if front:
                rows = [(x,-.154,.476,.046,.069),(x,-.183,.392,.052,.071),
                        (x,-.151,.287,.042,.045),(x,-.16,.232,.032,.033),
                        (x,y,.119,.022,.023),(x,y,.084,.025,.026)]
            else:
                rows = [(x,.265,.506,.017,.026),(x,.267,.46,.043,.066),
                        (x,.255,.383,.06,.081),
                        (x,.196,.283,.046,.059),(x,.221,.236,.035,.038),
                        (x,y,.146,.023,.029),(x,y+.004,.127,.024,.026)]
            rows += [(x,y-.015,.051,.023,.025),(x,y-.024,.028,.024,.023)]
            m.loft(rows,lambda t,a,p: beige if p.z<.16 else tan)
            m.oval((x,y-.038,.031),(.034,.049,.029),beige)
            for k in (-1,0,1):
                m.oval((x+k*.021,y-.066+.005*abs(k),.018),(.014,.025,.0175),WHITE,sides=8)

    body = _part(root,'黄犬 · 身躯',m,(0,0,0),merge=True)
    _fur(body,10,29200,.022,'body')
    foot = min(p.co.z for p in body.data.vertices)
    body.location.z -= foot
    # An upper-neck joint inside the shoulders carries the head and ruff.
    neck = (0,-.185,.442)
    m = _Model()
    m.loft([(0,-.142,.427,.076,.097),(0,-.229,.463,.104,.116),
            (0,-.278,.535,.102,.104),(0,-.309,.594,.087,.086),
            (0,-.335,.631,.059,.059)],coat,22,WHITE)
    m.loft([(0,-.249,.629,.049,.046),(0,-.291,.636,.085,.087),
            (0,-.342,.635,.098,.095),(0,-.384,.631,.09,.086),
            (0,-.423,.62,.073,.063),(0,-.461,.598,.046,.037)],tan,24,beige)
    m.loft([(0,-.371,.603,.076,.064),(0,-.434,.598,.06,.051),
            (0,-.483,.593,.049,.039),(0,-.537,.593,.036,.032),
            (0,-.547,.597,.02,.021)],_tint(beige,.8),18,WHITE)
    m.oval((0,-.454,.547),(.043,.09,.021),_tint(WHITE,.82),.043)
    for s in (-1,1):
        m.loft([(.049*s,-.325,.663,.054,.042),(.072*s,-.321,.727,.043,.026),
                (.089*s,-.316,.775,.024,.017),(.101*s,-.327,.817,.004,.004)],dark,16)
        m.loft([(.065*s,-.347,.711,.029,.01),(.077*s,-.344,.744,.022,.008),
                (.097*s,-.333,.8,.003,.003)],(.385,.151,.087),12)
        m.oval((.057*s,-.419,.643),(.023,.021,.024),dark,.29)
        m.oval((.05*s,-.417,.662),(.021,.019,.011),beige,.24)
        m.oval((.058*s,-.408,.607),(.027,.023,.023),beige)
    head = _part(body,'黄犬 · 顾盼',m,neck,merge=True)
    _fur(head,55,13600,.018,'head')
    m = _Model()
    m.oval((0,-.551,.605),(.032,.025,.022),BLACK)
    m.oval((0,-.476,.558),(.044,.067,.011),BLACK,.004)
    m.oval((0,-.529,.549),(.021,.033,.007),(.523,.113,.088),.18)
    for s in (-1,1):
        m.oval((.059*s,-.429,.641),(.015,.014,.013),BLACK)
        m.oval((.059*s,-.44,.641),(.009,.004,.009),(.153,.062,.016))
        m.oval((.059*s,-.444,.642),(.006,.002,.007),BLACK)
        m.oval((.056*s,-.446,.646),(.0021,.0017,.0021),WHITE)
        for k in range(4):
            x = .044*s
            z = .588-.006*k
            m.loft([(x,-.492,z,.00052,.00052),
                    (x*1.83,-.5,z-.007,.00036,.00036),
                    (x*2.32,-.48,z-.014*k,.00012,.00012)],WHITE,4)
    _part(head,'黄犬 · 眼鼻与须',m,neck,neck)
    m = _Model()
    tail_base = (0,.312,.464)
    m.loft([(0,.306,.454,.036,.04),(0,.389,.501,.034,.035),
            (.014,.441,.601,.038,.04),(.042,.42,.676,.044,.041),
            (.063,.331,.717,.04,.043),(.076,.245,.683,.033,.036),
            (.079,.196,.611,.021,.025),(.074,.185,.558,.008,.006)],
           lambda t,a,p: dark if t<.12 else (tan if t<.74 else WHITE),16,beige)
    tail = _part(body,'黄犬 · 卷尾',m,tail_base)
    _fur(tail,119,7100,.036,'brush')

    period = 149
    def respond(frame):
        t = tau*frame/period
        sniff = (.5+.5*sin(2*t-1.18))**3
        head.rotation_euler = (.039+.408*sniff+.023*cos(7*t),.065*sin(3*t),
                               .327*sin(t-.4)+.136*sin(3*t+.21))
        wag = .59+.35*sin(2*t-.33)
        tail.rotation_euler = (.108*sin(6*t),.46*wag*sin(9*t),.26*wag*cos(9*t))
    _loop(period,respond,head,tail)
    return root


def _plume(m, base, mid, tip, span, width, pigment, pointed=False, soft=False):
    """Bowed, two-web feather. The quill runs between darker vane margins."""
    a,b,c = map(Vector,(base,mid,tip))
    across = Vector(span).normalized()
    tone = m.rng.uniform(.79,1.16)
    for i in range(9):
        t = i/8
        p = (1-t)**2*a + 2*t*(1-t)*b + t*t*c
        tangent = (b-a).lerp(c-b,t).normalized()
        normal = tangent.cross(across).normalized()
        profile = .77 if pointed else (.57 if soft else .44)
        w = width*(.007+sin(pi*t)**profile)*(.83+.37*t)
        for j in (-1,0,1):
            # Offset alternate vanes to keep the edge of each quill distinct.
            q = p + j*across*w + normal*w*(j*.093-.11*abs(j))
            m.v.append(q)
            shade = (.64+.5*t) * (1.12 if j==0 else .77 if j>0 else .95)
            if soft:
                shade = .71 + shade*.32
            elif t>.8 and not pointed:
                shade *= .78
            m.c.extend((*_tint(pigment,tone*shade),1))
        if i:
            k = len(m.v)-3
            m.f.extend(((k-3,k,k+1,k-2),(k-2,k+1,k+2,k-1)))


def _bird_body(m,rooster,breast,plumage,wings=True):
    body,copper,_,ink = plumage
    m.oval((0,0,breast),(.112,.18,.125),body,.19,20,_tint(body,.64))
    # Small downy coverts at the throat, ribs and abdomen.
    count=360 if wings else 860
    for i in range(count):
        a = 2.39996*i+m.rng.uniform(-.033,.033)
        h = .93-1.87*i/count
        r = (1-h*h)**.5
        x,y = r*cos(a),r*sin(a)
        point = Vector((.112*x,.18*y,breast+.125*h+.031*y))
        n = Vector((x,y*.69,h)).normalized()
        axis = Vector((m.rng.uniform(-.17,.17),.73,-.78))
        tangent = (axis-n*axis.dot(n)).normalized()
        shade = _tint(body,m.rng.uniform(.82,1.11))
        width=.012 if wings else m.rng.uniform(.0043,.009)
        _plume(m,point-n*.005,point+n*(.008 if wings else .005)+tangent*.012,
               point+tangent*m.rng.uniform(.021,.043)-n*.001,
               n.cross(tangent),width,shade,soft=True)
    if not wings:
        return
    for sign in (-1,1):
        s = sign
        m.oval((.082*s,.008,breast+.024),(.034,.137,.083),copper,.225,16)
        for i in range(13):
            t = i/12
            x = s*(.093+.022*sin(pi*t))
            q = breast-.022+.081*t
            color = _tint(ink if i<8 else copper,m.rng.uniform(.69,1.46))
            _plume(m,(.077*s,-.06,q+.015),(x*1.44,.067,q-.041+.072*t),
                   (.072*s,.156+.039*t,q+.018+.051*t),(.42*s,-.3,1),.022,color)
        for i in range(6):
            for j in range(11):
                y = -.103+i*.028+.009*sin(j*2.39)
                z = -.029+j*.012
                x = (.096+.027*sin(j*pi/10)-.012*abs(i-3)/3)*s
                p = (x*.81,y,breast+z)
                q = (x*1.14,y+.029,breast+z-.012)
                r = (x,y+.064,breast+z-.018)
                _plume(m,p,q,r,(.11*s,.35,.83),.015,copper)


def _bird_head(m,rooster,breast,height,yy,plumage):
    body,_,hackle,_ = plumage
    red = (.653,.017,.013) if rooster else (.59,.043,.031)
    gold = (.731,.339,.043)
    comb = 1. if rooster else .49
    lower = .071 if rooster else .061
    m.loft([(0,-.063,breast+.017,.082,.092),(0,-.114,breast+.057,.078,lower),
            (0,yy+.033,height-.089,.054,.053),(0,yy,height-.032,.039,.044),
            (0,yy,height,.028,.023)],hackle,20,body)
    # Hackles overlap at the shoulder and have a darker lance-shaped midline.
    for i in range(75):
        a = tau*i/75
        x,y = cos(a),sin(a)
        k = m.rng.uniform(.86,1.19)
        end = breast+.087 if rooster else breast+.084
        _plume(m,(.033*x,yy+.021+.039*y,height-.056),
               (.078*x,yy+.047+.074*y,(end+height)*.5-.058),
               (.091*x,yy*.58+.082*y,end-.066*k),
               (-y,x,.055),.010,hackle,True,True)
        if rooster:
            _plume(m,(.035*x,yy+.019+.039*y,height-.037),
                   (.072*x,yy+.008+.059*y,height-.087),
                   (.084*x,yy+.021+.072*y,height-.126*k),
                   (-y,x,.18),.011,hackle,True)
    m.oval((0,yy,height),(.041,.049,.043),hackle,sides=16)
    # Small overlapping feathers behind the ear and across the nape.
    for i in range(88):
        a = 2.39996*i
        x,y = cos(a),sin(a)
        t = .19+.82*i/88
        h = height-.037-(height-breast-.072)*t
        x0,y0 = x*(.038+.038*t), yy+.031*t+y*(.044+.016*t)
        _plume(m,(x0*.79,y0-.009,h+.022),(x0*1.19,y0+.007,h+.003),
               (x0*1.14,y0+.027,h-.022),(-y,x,.12),.008,hackle,True,True)
    m.loft([(0,yy-.026,height+.001,.024,.014),(0,yy-.057,height-.005,.016,.012),
            (0,yy-.079,height-.014,.009,.007),(0,yy-.09,height-.027,.001,.001)],gold,12)
    m.loft([(0,yy-.028,height-.011,.018,.011),(0,yy-.06,height-.018,.011,.005),
            (0,yy-.081,height-.021,.001,.001)],_tint(gold,.63),10)
    m.oval((0,yy,height+.039),(.012*comb,.056*comb,.022*comb),red)
    for i in range(6):
        y = yy + (i-2.2)*.017*comb
        z = height+.033+.017*comb
        h = (.043-.006*abs(i-2))*comb*m.rng.uniform(.83,1.22)
        m.loft([(0,y,z-.014*comb,.012*comb,.019*comb),
                (.004*sin(i),y+.003*comb,z,.009*comb,.014*comb),
                (.009*cos(i),y+.022*comb,z+h,.002,.002)],red,8)
    for s in (-1,1):
        m.oval((s*.033,yy-.012,height-.002),(.011,.033,.023),red,-.11)
        m.oval((s*.043,yy-.017,height+.009),(.004,.007,.007),gold)
        m.oval((s*.046,yy-.018,height+.009),(.002,.0047,.0047),BLACK)
        m.oval((s*.048,yy-.019,height+.011),(.0012,.001,.0011),WHITE)
        m.oval((s*.012,yy-.038,height-.024-.018*comb),
               (.011*comb,.018*comb,.039*comb),red,.2)
        m.oval((s*.037,yy+.006,height-.018),(.007,.012,.012),
               (.497,.34,.16) if not rooster else (.477,.034,.013))


def _bird_tail(m,rooster,breast,plumage):
    body,copper,_,ink = plumage
    for s in (-1,1):
        for i in range(10):
            x = s*(.068-.006*i)
            z = breast+.061
            p = (x*.61,.095,z)
            q = (x,.182,z+.092+i*.008)
            r = (x*1.21,.228+.009*i,z+.079+.012*i+m.rng.uniform(-.01,.01))
            _plume(m,p,q,r,(.96*s,-.43,.41),.028,ink)
            if rooster:
                # Longer sickles arch past the shorter upright tail fan.
                _plume(m,(x*.59,.117,z),(x*1.07,.245,z+.31+i*.018),
                       (x*1.49,.344+.009*i,z-.125+i*.022+m.rng.uniform(-.018,.018)),
                       (.69*s,-.51,.59),.025,
                       _tint(ink,.59+.77*i/10),True)
        for i in range(26):
            x = (.018+.0027*i)*s
            _plume(m,(x*.67,.047,breast+.083),(x,.132,breast+.156-.0024*i),
                   (1.06*x,.223,breast+.06-.002*i),
                   (.68*s,0,.74),.011,copper if rooster else body,True)


def _leg(m,s,breast,coat):
    x,y = s*.046,-.028*s
    gold = (.659,.328,.067)
    m.loft([(x,.004,breast-.031,.038,.038),(x,.019,.119,.025,.025),
            (x,.029,.081,.014,.017)],coat,12)
    m.loft([(x,.028,.101,.009,.009),(x,.024,.082,.008,.009),
            (x,y,.017,.006,.007),(x,y-.004,.01,.01,.008)],gold,9)
    for i in (-1,0,1):
        m.loft([(x,y,.012,.005,.005),(x+i*.015,y-.027,.007,.004,.005),
                (x+i*.03,y-.059+.017*abs(i),.003,.002,.003)],gold,6)
    m.loft([(x,y,.013,.005,.005),(x,y+.033,.003,.002,.003)],gold,6)


def hen(loc,yaw=0,rooster=False):
    """Independent peck, glance and scratch cycles with stationary planted feet."""
    seed = round(loc[0]*100)
    variant = seed%5
    name = '雄鸡' if rooster else '母鸡'
    root = _empty(name,loc,yaw)
    palette = [
        ((.53,.33,.189),(.383,.205,.084),(.785,.537,.29),(.139,.093,.061)),
        ((.192,.089,.038),(.347,.102,.04),(.59,.217,.077),(.066,.045,.038)),
        ((.708,.599,.447),(.591,.44,.267),(.757,.623,.483),(.347,.211,.139)),
        ((.157,.089,.064),(.263,.106,.054),(.536,.201,.051),(.044,.029,.022)),
        ((.32,.116,.057),(.47,.176,.043),(.66,.304,.102),(.109,.054,.04)),
    ]
    plumage = ((.026,.042,.039),(.389,.097,.026),(.81,.235,.029),(.012,.073,.069)) if rooster else palette[variant]
    root.scale = ((1 if rooster else (.96,1.04,.89,1.06,.92)[variant]),)*3
    breast = .246 if rooster else .206
    height = .482 if rooster else .37
    yy = -.166 if rooster else -.204
    hip = (0,0,breast-.019)
    neck = (0,-.074,breast+.029)
    tail_root = (0,.117,breast+.056)
    m = _Model()
    m.rng.seed(seed)
    _bird_body(m,rooster,breast,plumage)
    body = _part(root,name+' · 翅背',m,hip)
    m = _Model()
    m.rng.seed(seed)
    _bird_head(m,rooster,breast,height,yy,plumage)
    head = _part(body,name+' · 颈羽',m,neck,hip)
    m = _Model()
    m.rng.seed(seed)
    _bird_tail(m,rooster,breast,plumage)
    tail = _part(body,name+' · 尾羽',m,tail_root,hip)
    legs = []
    for sign in (-1,1):
        m = _Model()
        _leg(m,sign,breast,plumage[0])
        legs.append(_part(root,name+' · 爪',m,(.046*sign,0,.152)))

    # Solve pitch at the moment the tip of the beak contacts the soil. The
    # body pivots above the hips; the neck finishes the reach on a shorter arc.
    tip_y = yy-.09-neck[1]
    tip_z = height-.027-neck[2]
    reach = hypot(tip_y,tip_z)
    period = 143 if rooster else 81+variant*9
    phase = (seed*3+17)%period
    def pulse(t,center,width):
        delta = ((t-center+.5)%1)-.5
        return .5+.5*cos(pi*min(1.,abs(delta/width)))
    def forage(frame):
        u = ((frame+phase)%period)/period
        t = tau*u
        peck = pulse(u,.24,.118) if rooster else max(
            pulse(u,.23,.109),pulse(u,.395,.112),pulse(u,.813,.104))
        scratch = pulse(u,.61,.118)
        angle = .031*sin(3*t)+(.398 if rooster else .361)*peck
        body.rotation_euler = (angle,.049*scratch,.065*sin(t))
        body.location.z = hip[2]-.009*peck+.0042*sin(2*t)
        body.location.x = -.009*scratch
        neck_z = body.location.z + neck[1]*sin(angle) + (neck[2]-hip[2])*cos(angle)
        contact = atan2(tip_z,-tip_y) + asin(min(.996,(neck_z-.008)/reach))
        glance = (.31*sin(2*t)-.216*cos(3*t))*(1-peck)
        head.rotation_euler = (.062*sin(3*t)*(1-peck) + (contact-angle)*peck,
                               .062*cos(3*t)*(1-peck),glance)
        tail.rotation_euler = (.057*sin(4*t)-.109*peck,.092*sin(2*t),.124*cos(3*t))
        # One foot sweeps backward then returns under the hip. The other stays planted.
        legs[1].location.y = .045*scratch*sin((u-.61)*tau*4.1)
        legs[1].location.z = .152+.026*scratch
    _loop(period,forage,body,head,tail,legs[1])
    return root


def flock(ground):
    """Two roosters and three hens on the evaluated village path."""
    from poultry import flock as choreograph
    return choreograph(ground)

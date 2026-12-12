"""春耕 · A water buffalo pulling a weighted tooth harrow.

All distances are in metres. Local -Y follows the furrow, Z is world height.
The event is visible from frame 2693 to 2869, with one shutter guard at each
cut. Deformations are authored in a 192-frame absolute loop starting at 2689,
so the 24 fps film exporter and Blender evaluate the same phase.
"""
from math import atan2, cos, exp, floor, pi, sin, sqrt, tanh, tau
from random import Random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector as V

from cast import loop_keys


ORIGIN = V((18.32, 107.52, 0.))
ANGLE = atan2(-.954, .30)
TURN = Matrix.Rotation(ANGLE, 3, 'Z')
FIRST, LAST = 2693, 2869
PERIOD, START = 192, 2689
WATER = .119
X, Y, Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
ZERO = V((0,0,0))
STEP = 44
PLANT = 28.
LEGS = ((1, True), (-1, True), (1, False), (-1, False))
LABEL = '春耕 · '
FIELD = '水田青牛'


def _ease(x):
    t = max(0.,min(1.,x))
    return t*t*(3.-2.*t)


def _pulse(f, t, w):
    return exp(-((f-t)/w)**2)


def _travel(f):
    # Integrate a smooth deceleration: never multiply a moving path by a
    # stop weight, which would briefly make the feet walk backwards.
    t = max(0.,min(1.,(f-2801.)/42.))
    return .02645*(min(f,2843.)-2694.-42.*(t**3-.5*t**4))


def pose(frame):
    """World XY planting origin with Z=0 and body yaw, in radians."""
    return ORIGIN - TURN @ (Y*_travel(frame)), ANGLE


def shot():
    """Dolly past the animal's right shoulder, with room for the harrow."""
    start, end = pose(2694)[0], pose(2759)[0]
    return (tuple(start + TURN @ V((4.289,-4.24,1.129))),
            tuple(end + TURN @ V((4.35,-3.84,.917))),
            tuple(start + TURN @ V((0.,.061,.844))),
            tuple(end + TURN @ V((0.,.066,.838))), 48.5, 5.8)


def _mix(a,b,t):
    t = max(0.,min(1.,t))
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def _tint(c,t):
    return tuple(max(.0001,min(1.,v*t)) for v in c)


def _object(name, data=None, parent=None):
    ob = bpy.data.objects.new(LABEL+name,data)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    if data is None:
        ob.empty_display_size = .082
    return ob


def _key(ob,f,p=None,q=None,scale=None):
    if p is not None:
        ob.location = p
        ob.keyframe_insert('location',frame=f)
    if q is not None:
        q = q if isinstance(q,Quaternion) else Euler(q).to_quaternion()
        if ob.rotation_quaternion.dot(q)<0:
            q = -q
        ob.rotation_mode = 'QUATERNION'
        ob.rotation_quaternion = q
        ob.keyframe_insert('rotation_quaternion',frame=f)
    if scale is not None:
        ob.scale = scale
        ob.keyframe_insert('scale',frame=f)


def _linear(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    for curve in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
        for k in curve.keyframe_points:
            k.interpolation = 'LINEAR'


def _pigment(name, rough, petal, grain=0):
    label = ('绮春 · ' if petal else '')+LABEL+name
    if m := bpy.data.materials.get(label):
        return m
    mat = bpy.data.materials.new(label)
    mat.use_nodes = True
    n, link = mat.node_tree.nodes, mat.node_tree.links.new
    shader = n.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = rough
    rgb = n.new('ShaderNodeVertexColor')
    rgb.layer_name = FIELD
    rgb.location = (-632,135)
    link(rgb.outputs['Color'],shader.inputs['Base Color'])
    if grain and not petal:
        tex = n.new('ShaderNodeTexNoise')
        tex.location = (-708,-168)
        tex.inputs['Scale'].default_value = grain
        tex.inputs['Detail'].default_value = 3.
        bump = n.new('ShaderNodeBump')
        bump.location = (-314,-98)
        bump.inputs['Strength'].default_value = .25
        bump.inputs['Distance'].default_value = .00165
        link(tex.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs['Normal'],shader.inputs['Normal'])
    if '短绒' in name:
        shader.inputs['Sheen Weight'].default_value = .132 if petal else .067
    return mat


def _gradient(mesh,cols,points):
    layer = mesh.color_attributes.new(FIELD,'BYTE_COLOR','POINT')
    rgba = np.ones((len(cols),4),dtype='f')
    rgba[:,:3] = cols
    layer.data.foreach_set('color',rgba.ravel())
    uv = mesh.uv_layers.new()
    idx = np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get('vertex_index',idx)
    a = np.asarray(points,dtype='f')
    pair = np.stack((a[:,0]+a[:,1]*.831,a[:,2]+.419*a[:,1]),axis=1)
    uv.data.foreach_set('uv',pair[idx].ravel())
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    mesh.update()


class _Clay:
    def __init__(self):
        self.v, self.c, self.f, self.m = [],[],[],[]

    def point(self,xyz,c):
        self.v.append(V(xyz))
        self.c.append(c)
        return len(self.v)-1

    def face(self,indices,m=0):
        self.f.append(indices)
        self.m.append(m)

    def join(self,r,s,m=0,closed=True,flip=False):
        for i in range(len(r) if closed else len(r)-1):
            j = (i+1)%len(r)
            q = (r[i],r[j],s[j],s[i])
            self.face(q[::-1] if flip else q,m)

    def tube(self,points,radius,shade,n=10,m=0,across=X,profile=None,cap=True):
        """Generalised conic loft with a transported frame around the spine."""
        p = [V(v) for v in points]
        h = V(across)
        first = last = None
        for i,centre in enumerate(p):
            tangent = (p[min(i+1,len(p)-1)]-p[max(0,i-1)]).normalized()
            if abs(tangent.dot(h))>.992:
                h = tangent.orthogonal().normalized()
            b = tangent.cross(h).normalized()
            h = b.cross(tangent).normalized()
            size = radius[i] if isinstance(radius,list) else radius
            x,y = size if isinstance(size,tuple) else (size,size)
            row = []
            for j in range(n):
                a = tau*j/n
                u,v = x*cos(a),y*sin(a)
                if profile:
                    u,v = profile(i,a,u,v)
                c = shade(i,a) if callable(shade) else shade
                row.append(self.point(centre+h*u+b*v,c))
            if last:
                self.join(last,row,m)
            else:
                first = row
            last = row
        if cap:
            self.face(first[::-1],m)
            self.face(last,m)

    def oval(self,p,r,c,n=14,m=0,orient=None):
        p = V(p)
        basis = orient or Matrix.Identity(3)
        last = None
        count = max(n//2,5)
        for i in range(count+1):
            a = .03+(pi-.06)*i/count
            row = []
            for j in range(n):
                b = tau*j/n
                v = V((r[0]*sin(a)*cos(b),r[1]*sin(a)*sin(b),-r[2]*cos(a)))
                row.append(self.point(p+basis@v,c))
            if last:
                self.join(last,row,m)
            else:
                self.face(row[::-1],m)
            last = row
        self.face(row,m)

    def build(self,name,materials,parent,raw=False):
        mesh = bpy.data.meshes.new(LABEL+name)
        mesh.from_pydata(self.v,[],self.f)
        if not raw:
            for material in materials:
                mesh.materials.append(material)
            mesh.polygons.foreach_set('material_index',np.array(self.m,dtype=np.int32))
            _gradient(mesh,self.c,self.v)
        mesh.update()
        return _object(name,mesh,parent)


def _interp(rows,sub=3):
    """Cubic samples of compact anatomical sections."""
    p = [V(r) for r in rows]
    for i,(b,c) in enumerate(zip(p,p[1:])):
        a,d = p[max(0,i-1)],p[min(i+2,len(p)-1)]
        for j in range(sub):
            t = j/sub
            yield b+.5*t*((c-a)+t*(2*a-5*b+4*c-d+t*(-a+3*b-3*c+d)))
    yield p[-1]


def _body_form(petal):
    # The broad croup, dip of the spine, higher withers and low throat are
    # distinct landmarks. The leg volumes are fused before skinning.
    clay = _Clay()
    def stack(sections,leg=False,side=1):
        last = None
        for x,y,z,w,h in _interp(sections):
            row = []
            for i in range(32):
                a = tau*i/32
                if leg:
                    p = (side*x+w*cos(a),y-h*sin(a),z)
                else:
                    body = _pulse(y,.006,.655)
                    p = (x+w*cos(a)*(1.-.052*sin(a)+(.054*body if petal else 0)),
                         y,z+h*sin(a)-(.012 if not petal else .006)*cos(4*a)*body)
                row.append(clay.point(p,None))
            if last:
                clay.join(last,row)
            else:
                clay.face(row[::-1])
            last = row
        clay.face(row)

    stack([(0,.949,1.055,.032,.063),(0,.916,1.045,.15,.218),
           (0,.836,1.029,.254,.304),(0,.671,1.008,.316,.384),
           (0,.509,.987,.322,.386),(0,.327,.964,.312,.373),
           (0,.113,.93,.373,.417),(0,-.144,.942,.376,.443),
           (0,-.365,.975,.35,.449),(0,-.531,1.003,.327,.437),
           (0,-.675,1.012,.289,.391),(0,-.784,1.03,.243,.315),
           (0,-.895,1.073,.217,.257),(0,-1.016,1.109,.177,.208),
           (0,-1.145,1.11,.142,.177),(0,-1.218,1.106,.09,.129),
           (0,-1.244,1.105,.01,.023)])
    for sign in (-1,1):
        stack([(.204,-.505,1.338,.054,.066),(.204,-.494,1.23,.119,.169),
               (.213,-.535,1.081,.153,.215),(.209,-.562,.935,.157,.232),
               (.196,-.512,.821,.138,.199),(.184,-.475,.70,.107,.148),
               (.176,-.512,.572,.078,.097),(.183,-.568,.456,.066,.069),
               (.189,-.579,.412,.072,.074),(.192,-.571,.365,.063,.067),
               (.191,-.565,.323,.052,.054),(.193,-.562,.209,.049,.054),
               (.194,-.557,.173,.06,.063),(.194,-.58,.135,.063,.062),
               (.194,-.597,.111,.052,.049),(.194,-.601,.094,.035,.036)],True,sign)
        stack([(.207,.596,1.335,.09,.108),(.211,.627,1.243,.144,.225),
               (.201,.636,1.09,.171,.276),(.192,.595,.899,.173,.297),
               (.192,.523,.769,.159,.214),(.187,.55,.671,.134,.171),
               (.194,.629,.565,.093,.122),(.201,.702,.495,.082,.102),
               (.206,.736,.454,.077,.091),(.21,.727,.404,.061,.07),
               (.21,.706,.303,.051,.058),(.211,.675,.213,.054,.061),
               (.212,.671,.177,.059,.064),(.212,.65,.137,.062,.059),
               (.212,.635,.11,.052,.05),(.212,.637,.094,.037,.041)],True,sign)
    # Fold of loose skin in front of the brisket.
    stack([(0,-.589,.773,.064,.135),(0,-.709,.804,.087,.202),
           (0,-.802,.886,.062,.192),(0,-.94,.979,.037,.157),
           (0,-1.049,1.009,.021,.118)])
    return clay


def _fused(clay,name,parent,size,iterations=4):
    import bmesh
    obj = clay.build(name,(),parent,True)
    mesh = obj.data
    mesh.remesh_voxel_size = size
    mesh.use_remesh_fix_poles = True
    with bpy.context.temp_override(object=obj,active_object=obj):
        bpy.ops.object.voxel_remesh()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for _ in range(iterations):
        bmesh.ops.smooth_vert(bm,verts=bm.verts[:],factor=.62,use_axis_x=True,
                              use_axis_y=True,use_axis_z=True)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    p = np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get('co',p.ravel())
    return obj,p


def _easev(t):
    u = np.clip(t,0.,1.)
    return u*u*(3.-2.*u)


def _vellum(mesh,p,petal):
    # Small changes to the rib cage, the fold aft of the scapula, the iliac
    # crest and the flanks keep the fused surfaces from reading as a tube.
    x,y,z = p.T
    u = np.abs(x)
    def pad(cy,cz,w,h):
        return np.exp(-((y-cy)/w)**2-((z-cz)/h)**2)
    lateral = _easev((u-.136)/.164)
    rib = pad(.007,.979,.376,.258)*np.sin(52*(y+.16*(1-z)+.83*(z-.95)**2))
    flank = pad(.318,1.083,.149,.172)
    blade = np.exp(-((y+.303-.427*(z-1.))/.077)**2-((z-1.075)/.323)**2)
    bone = pad(.535,1.224,.112,.095)+.62*pad(.761,1.155,.16,.21)
    chin = np.exp(-((y+1.007)/.236)**2-((z-.969)/.143)**2)
    chest = np.exp(-((y+.893)/.098)**2)
    if not petal:
        crease = np.sin(y*89.-z*23.+2.1*np.sin(x*14))
        x += np.sign(x)*(.0051*chin*crease+lateral*(.015*bone-.016*flank-.01*blade+.0027*rib))
        z += .0145*np.exp(-(x/.044)**2)*_easev((z-1.18)/.197)
        x += .005*np.sin(z*57.+.52)*np.sign(x)*chest
        x += lateral*.00086*np.sin(73*z-4.*np.sin(13*y))*np.cos(57*y)
        folds = (pad(-.697,1.157,.14,.252)+pad(-.821,.891,.182,.123))
        x += .00385*np.sin(83*y-36*z-1.34*np.sin(11*z))*np.sign(x)*folds
    mesh.vertices.foreach_set('co',p.ravel())
    if petal:
        base = np.array((.163,.149,.141))
        tone = .82+.214*_easev((z-.571)/.771)
    else:
        base = np.array((.078,.076,.073))
        waves = (.12*np.sin(7.*y+2.3*x+5.24*z)*np.cos(6.3*z-2.5*x)+
                 .092*np.sin(28.*y+24.*x)*np.cos(19.7*z)+
                 .074*np.sin(67.2*y+87.2*z)*np.sin(53*x+56*z))
        tone = (.716+.296*_easev((z-.69)/.586)+waves+
                lateral*(.12*bone-.179*flank-.165*blade+.043*rib))
        tone -= .18*np.exp(-((x/.1)**2))*_easev((z-1.18)/.117)
    c = tone[:,None]*base
    # Pale cervical chevron and washed pasterns of a grey swamp buffalo.
    collar = np.exp(-((z-.754-.77*(y+.812)-1.24*x*x)/.041)**2)*np.exp(-((y+.791)/.153)**2)
    c += collar[:,None]*np.array((.141,.126,.102))
    sock = _easev((.47-z+.026*np.sin(19*y))/.192)
    c += sock[:,None]*np.array((.12,.103,.087))
    wet = _easev((.21-z+.021*np.sin(53.*x-14.*y))/.059)[:,None]
    c = c*(1-wet)+np.array((.068,.043,.028))*wet
    if not petal:
        mottles = (np.sin(31*x+42*y-16*z)+np.cos(53*y-71*z+15*x)+
                   np.sin(112*x+152*z)+np.cos(84*z+73*y-.12))
        powder = _easev((mottles-.31)*.47)*np.exp(-((z-.627-.073*np.sin(7*y))/.23)**2)
        c += powder[:,None]*np.array((.031,.019,.012))
        c *= (1.+.127*np.sin(186.6*x+107.19*z)*np.cos(178.84*y))[:,None]
    _gradient(mesh,c,p)
    return p


def _bed():
    """Use the real 46x46 bed mesh when available, including its local mud relief."""
    from mathutils.bvhtree import BVHTree
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or not obj.name.startswith('田埂'):
            continue
        box = [obj.matrix_world@V(p) for p in obj.bound_box]
        if not all(min(p[i] for p in box)<ORIGIN[i]<max(p[i] for p in box) for i in (0,1)):
            continue
        data = obj.data
        bvh = BVHTree.FromPolygons([obj.matrix_world@v.co for v in data.vertices],
                                    [f.vertices[:] for f in data.polygons])
        def sample(x,y):
            hit = bvh.ray_cast(ORIGIN+TURN@V((x,y,1.)), -Z)[0]
            return hit.z if hit else .046
        return sample
    return lambda x,y:.046


def _phase(f,side,fore):
    contact = 2699-(0 if fore else 11)+(0 if side>0 else 22)
    a = contact+STEP*floor((f-contact)/STEP)
    return a,max(0.,(f-a-PLANT)/(STEP-PLANT))


class _Walk:
    def __init__(self):
        self.bed = _bed()
        self.plants = {}

    def anchor(self,k,side,fore):
        key = (k,side,fore)
        if key not in self.plants:
            x = side*(.194 if fore else .212)
            y = (-.597 if fore else .638)-_travel(k+.5*PLANT)
            # Small sinking allowance for the two toes.
            z = min(self.bed(x,y),self.bed(x,y-.045))-.013
            self.plants[key] = V((x,y,z))
        return self.plants[key]

    def foot(self,f,side,fore):
        a,t = _phase(f,side,fore)
        p = self.anchor(a,side,fore)
        q = self.anchor(a+STEP,side,fore)
        stride = min(1.,(p.y-q.y)/.536)
        lift = sin(t*pi)**1.33*stride
        toe = p.lerp(q,t*t*t*(10.+t*(-15.+6.*t)))
        toe.z += lift*(.19 if fore else .178)
        toe.y += _travel(f)
        toe.x += side*lift*(.036 if fore else .051)
        angle = lift*((.54 if fore else .439)+.58*sin(t*tau+.27))
        return toe, angle, lift

    def joints(self,f,side,fore):
        toe, angle, flex = self.foot(f,side,fore)
        fet = toe+Quaternion(X,angle)@V((0,.04 if fore else .033,.141))
        yref = -.557 if fore else .671
        excursion = fet.y-yref
        # Elbow and stifle are free to pivot below the scapula and pelvis.
        # The carpus folds forwards, the hind hock unfolds in the other sense.
        a = V((side*(.182 if fore else .192),-.475 if fore else .517,.703 if fore else .782))
        a.y += (.56 if fore else .44)*excursion-.078*flex
        a.z += (.047 if fore else .034)*flex-.127*abs(excursion)
        lower,upper = (.248,.314) if fore else (.289,.398)
        axis = V((0,fet.y-a.y,fet.z-a.z))
        d = max(axis.length,.1)
        axis.normalize()
        k = min(upper, (upper**2-lower**2+d*d)/(.00001+2.*d))
        offset = sqrt(max(0.,upper**2-k**2))
        knee = a+axis*k+V((0,axis.z,-axis.y))*offset*(1 if fore else -1)
        knee.x = (a.x+fet.x)*.5+side*flex*.019
        return a,knee,fet,toe,angle


def _bearing(f):
    t = tau*(f-2699)/STEP
    push = 1.-_ease((f-2802.)/42.)
    return t,push


def _spine(f):
    t,push = _bearing(f)
    # The impulse of each planted foot advances from shoulder to hip.
    fore = V((.027*sin(t+.182), .016*cos(t*2+.72), -.0155*sin(t*2+.218)))*push
    hind = V((.026*cos(t+.472), .012*cos(t*2-.16), .014*sin(t*2+.418)))*push
    return fore,hind


def _head_pose(f):
    t,push = _bearing(f)
    lift = _ease((f-2800)/34.)
    turn = .159*_pulse(f,2714,17)+.091*_pulse(f,2743,11)
    curious = _pulse(f,2831,18)
    move = _spine(f)[0]
    p = V((move.x-turn*.042, -1.088-.019*lift, 1.122+.076*lift))
    p.z += move.z+.017*push*sin(t*2-.46)+.004*sin(f*.239)
    # A brief near-eye glance, then look towards the child on the bund.
    yaw = .058+.046*sin(t+.09)*push+turn-.184*lift
    tilt = .578+.039*cos(t*2-.53)*push-.278*lift-.059*curious+.025*sin(f*.132)
    q = Euler((tilt,.051*sin(t+.071)*push-.08*curious,yaw)).to_quaternion()
    return p,q


def _skin_body(p,walk,f):
    x,y,z = p.T
    fore,hind = _spine(f)
    t,push = _bearing(f)
    upper = _easev((y+.68)/1.25)[:,None]
    result = p+(1.-upper)*np.asarray(fore,dtype='f')+upper*np.asarray(hind,dtype='f')
    # Counter-rotation about the spine and expansion of the ribs.
    result[:,2] += (.077*push*sin(t-.22)*x*(.5-upper[:,0]))
    result[:,0] += x*.022*sin(.143*(f-2688))*np.exp(-((y-.08)/.43)**2)
    # Blend the throat to the skull, leaving the shoulder yoke on the withers.
    hc,hq = _head_pose(f)
    bind = V((0.,-1.088,1.122))
    R = np.asarray((hq@Quaternion(X,-.578)).to_matrix(),dtype='f')
    follow = (p-np.array(bind,dtype='f'))@R.T+np.array(hc,dtype='f')
    neck = _easev((-y-.669)/.542)[:,None]
    result += neck*(follow-result)
    for side,front in LEGS:
        sel = (x*side>0)&((y<-.12) if front else (y>.153))&(z<1.235)
        u,v,w = p[sel].T
        a,k,b,toe,pitch = walk.joints(f,side,front)
        if front:
            A,K,B = (-.475,.703),(-.577,.419),(-.557,.174)
        else:
            A,K,B = (.517,.782),(.736,.454),(.671,.174)
        # Transform about each joint in the sagittal plane. The smooth
        # overlap around the hock keeps the tendons continuous.
        def bone(T,S,m,n):
            angle = atan2(n.z-m.z,n.y-m.y)-atan2(S[1]-T[1],S[0]-T[0])
            ratio = sqrt(((n.z-m.z)**2+(n.y-m.y)**2)/((S[1]-T[1])**2+(S[0]-T[0])**2))
            size = max(.91,min(1.086,ratio))
            h,d = cos(angle)*size,sin(angle)*size
            return np.column_stack((u+m.x-side*(.19 if front else .201),
                m.y+h*(v-T[0])-d*(w-T[1]), m.z+d*(v-T[0])+h*(w-T[1])))
        arm = bone(A,K,a,k)
        cannon = bone(B,K,b,k)
        limb = cannon+_easev((w-K[1]+.09)/.18)[:,None]*(arm-cannon)
        base = np.array((side*(.194 if front else .212),-.597 if front else .638,.033))
        foot = (p[sel]-base)@np.array(Quaternion(X,pitch).to_matrix()).T+np.asarray(toe)
        limb += _easev((.231-w)/.075)[:,None]*(foot-limb)
        # Gradually bind the round upper limb into the flank. Do not carry
        # the bent elbow transform into the shoulder blade.
        width = _easev((np.abs(v)-.146)/.261)
        if front:width *= _easev((v+.968)/.312)
        mass = _easev((np.abs(u)-.036)/.14)
        shoulder = result[sel].copy()
        excursion = b.y-B[0]
        shoulder[:,1] += .241*excursion*width
        shoulder[:,2] += (.015*cos(t+side*1.29)*push-.042*abs(excursion))*width
        shoulder[:,0] += side*.011*abs(excursion)*width
        limb += _easev((w-A[1]+.027)/.274)[:,None]*(shoulder-limb)
        weight = _easev((1.21-w)/.294)*width*(1.-(1.-mass)*_easev((w-.512)/.268))
        # At the belly's low point, vertices near the midline belong to the
        # abdomen, not the elbow. Only make the distal legs fully rigid.
        weight += _easev((.478-w)/.09)*(1.-weight)
        weight *= _easev((np.abs(u)-.017)/.058)
        result[sel] += weight[:,None]*(limb-result[sel])
    return result


def _morph(obj,fn,label,stride=2):
    samples = [fn(START+i) for i in range(0,PERIOD,stride)]
    loop_keys(obj,samples+[samples[0]],PERIOD,label)




def _bristles(body,rest,skin):
    """Transfer sparse guard hairs and dried flecks to the animated hide."""
    mesh = body.data
    n = np.empty_like(rest)
    mesh.vertices.foreach_get('normal',n.ravel())
    colors = np.empty((len(rest),4),dtype='f')
    mesh.color_attributes[FIELD].data.foreach_get('color',colors.ravel())
    rng = np.random.default_rng(4774)
    m = _Clay()
    roots,offsets = [],[]
    def point(uv,c):
        roots.append(i)
        offsets.append(tuple(uv))
        return m.point(p+uv,c)
    for i in range(len(rest)):
        x,y,z = rest[i]
        if z<.269 or y< -1.09:
            continue
        norm = V(n[i])
        p = V(rest[i])
        c = colors[i,:3]
        # A few oblique bits of dry mud along the legs and belly.
        if z<.718 and rng.random()<.112:
            axis = norm.orthogonal().normalized()
            down = axis.cross(norm)
            r = rng.uniform(.0019,.0096)
            fleck = _tint((.137,.096,.061),rng.uniform(.61,1.27))
            row = [point(norm*.0012 + axis*(r*cos(j*1.257))+down*(r*.74*sin(j*1.257)),fleck)
                   for j in range(5)]
            m.face(row[::-1])
        dorsal = z>1.228 and abs(x)<.201
        if rng.random()>(.584 if dorsal else .149):
            continue
        direction = V((rng.uniform(-.38,.38),.83,rng.uniform(-1.17,-.304)))
        if dorsal:
            direction.z += 1.31
        tangent = (direction-norm*direction.dot(norm)).normalized()
        side = norm.cross(tangent).normalized()
        pigment = _tint(c,rng.uniform(.48,1.42))
        length = rng.uniform(.015,.046) if dorsal else rng.uniform(.009,.029)
        w = rng.uniform(.00054,.00138)
        tip = point(length*(tangent+norm*(.549 if dorsal else .413)),pigment)
        left = point(-.0011*norm+w*side,pigment)
        right = point(-.0011*norm-w*side,pigment)
        m.face((left,right,tip))
    obj = m.build('背脊疏毛',[skin],body.parent)
    ids = np.asarray(roots,dtype='i')
    shift = np.array(offsets,dtype='f')
    def samples():
        xyz = np.empty_like(rest)
        for key in mesh.shape_keys.key_blocks:
            key.data.foreach_get('co',xyz.ravel())
            yield xyz[ids]+shift
    loop_keys(obj,samples(),PERIOD,'随身')


def _toes(petal):
    clay = _Clay()
    for s in (-1,1):
        last = None
        for i,(z,w,h,y) in enumerate(((.002,.028,.075,-.022),(.009,.032,.079,-.022),
                    (.025,.032,.077,-.018),(.062,.028,.062,-.004),
                    (.086,.025,.054,.011),(.097,.023,.043,.016))):
            row = []
            for j in range(20):
                a = tau*j/20
                color = _mix((.046,.029,.019),(.123,.101,.081),z*8)
                x = s*(.034-.004*sin(a)) + cos(a)*w
                row.append(clay.point((x,y+sin(a)*h,z),color))
            if last:clay.join(last,row)
            else:clay.face(row[::-1])
            last = row
        clay.face(last)
        clay.oval((.029*s,.086,.131),(.014,.018,.025),(.107,.088,.068),10)
    return clay


def _face(petal):
    """Broad poll, orbital boss, narrow bridge and a mobile, moist muzzle."""
    m = _Clay()
    grey = (.163,.138,.119) if petal else (.074,.065,.056)
    buff = (.296,.21,.153) if petal else (.167,.126,.088)
    # Horizontal sections from nape to upper lip. The bone above the eye
    # bulges out toward the ear, leaving a shallow dished bridge.
    rows = [(.155,.009,.016,.023),(.113,.018,.103,.116),(.057,.005,.142,.159),
            (-.047,.006,.167,.189),(-.116,.008,.171,.177),
            (-.171,.017,.157,.162),(-.236,.023,.132,.139),(-.277,.022,.119,.12),
            (-.347,.021,.101,.103),(-.416,.016,.092,.089),(-.467,.012,.109,.081),
            (-.514,.009,.113,.073),(-.548,.009,.09,.053),
            (-.559,.006,.061,.036),(-.563,.004,.013,.017)]
    last = None
    for y,zc,width,h in _interp(rows,5):
        row = []
        for k in range(64):
            a = tau*k/64
            x,z = width*cos(a),zc+h*sin(a)
            slope = _pulse(y,-.169,.088)
            brow = _pulse(z,.095-.272*(y+.153),.051)*slope
            cheek = _pulse(y,-.089,.114)*_pulse(z,-.058,.07)
            x *= 1.+.118*brow+.056*cheek
            if not petal:
                x *= 1.102+.052*_pulse(y,-.452,.13)
                z += .011*_pulse(y,-.102,.163)*max(0.,sin(a))
                z -= .012*_pulse(y,-.13,.132)*max(0.,-sin(a))
                x += .0031*_pulse(y,-.15,.13)*sin(y*131.+z*24.)*cos(a)
            if petal:
                x *= 1.+.147*_pulse(y,-.1,.235)
                z += .031*_pulse(y,-.126,.141)*max(0.,sin(a))
            c = _mix(grey,buff, .43*brow + .64*_pulse(y,-.473,.106)+.33*cheek)
            c = _tint(c, .89 + .142*sin(a)+.096*sin(11*a+7*y)*cos(y*54+z*64))
            if not petal:
                hair = .12*sin(29*a+143*y+104*z)+.049*sin(23*a-99*y)
                patches = .093*sin(21*a+13*x)*sin(82*z+111*y)
                c = _tint(c,1.+hair+patches)
                z += .0023*_pulse(y,-.096,.132)*sin(107*y+22*abs(x))*max(0.,sin(a))
            inset = .037*_ease((-y-.424)/.099)*_ease((z+.025)/.05)
            row.append(m.point((x,y+inset,z),c))
        if last:
            m.join(last,row)
        else:
            m.face(row[::-1])
        last = row
    m.face(row)

    chin = _mix(grey,buff,.72)
    m.tube([(0,-.071,-.051),(0,-.149,-.085),(0,-.222,-.081),(0,-.291,-.077),
            (0,-.387,-.064),(0,-.461,-.068),(0,-.506,-.067),(0,-.531,-.054)],
           [(.145,.108),(.148,.098),(.123,.082),(.112,.072),(.1,.062),(.099,.053),
            (.091,.045),(.059,.031)],lambda i,a:_mix(grey,chin,i*.11),32)
    lip = []
    for i in range(38):
        a = -1.43+2.86*i/37
        lip.append((.121*sin(a),-.445-.108*cos(a),-.065+.007*cos(a)))
    m.tube(lip,.0042,(.017,.008,.007),8,1,Z)

    # Both dimples are part of one continuous nose pad. A darker interior
    # lies under the curled edge instead of a stuck-on ring over the nose.
    nose = (.097,.051,.044) if petal else (.043,.035,.032)
    rng = Random(246)
    last = None
    for j in range(55):
        lat = -1.536+3.072*j/54
        row = []
        for k in range(114):
            lon = -pi+tau*k/114
            x = .134*sin(lon)*cos(lat)
            y = -.498-.077*cos(lon)*cos(lat)
            z = .029+.077*sin(lat)
            n = V((x/.134**2,(y+.498)/.077**2,(z-.029)/.077**2)).normalized()
            a,b = .104*(abs(lon)-.764),.079*(lat-.306)
            d = sqrt((a/.031)**2+((b-.48*a)/.0165)**2)
            rim = _pulse(d,1.15,.31)
            pore = _ease((.937-d)/.357)
            p = V((x,y,z))+n*(.0064*rim-.017*pore)
            value = 1.09+.093*rim
            if not petal:
                value *= rng.uniform(.82,1.18)
                p += n*rng.uniform(-.00037,.00037)
            c = _mix(_tint(nose,value),(.002,.001,.0009),pore**.641)
            row.append(m.point(p,c))
        if last:m.join(last,row,1)
        else:m.face(row[::-1],1)
        last = row
    m.face(last,1)

    # Horn growth rings follow the changing section of each individual horn.
    # Keep a broad triangular base, turning in above the shoulder near the tip.
    rng = Random(816)
    for s in (-1,1):
        stem = [(.109,-.017,.098,.062),(.159,.001,.137,.08),
                (.238,.019,.164,.074),(.341,.068,.163,.065),
                (.462,.147,.158,.052),(.546,.261,.162,.04),
                (.571,.341,.189,.029),(.551,.414,.242,.018),
                (.516,.441,.291,.008),(.496,.449,.323,.0019)]
        if not petal:
            stem = [(.106,-.046,.094,.076),(.167,-.026,.131,.085),
                    (.269,.004,.138,.077),(.379,.078,.123,.07),
                    (.487,.192,.091,.059),(.555,.327,.072,.05),
                    (.569,.436,.081,.034),(.546,.515,.108,.025),
                    (.507,.561,.152,.009),(.474,.58,.193,.0019)]
        points, rad, tones = [],[],[]
        rings = list(_interp(stem,7 if petal else 18))
        for i,(x,y,z,r) in enumerate(rings):
            t = i/(len(rings)-1)
            tone = (.442,.304,.175) if petal else (.132,.108,.085)
            c = _mix((.047,.044,.04),tone,_ease((t-.077)/.49))
            c = _mix(c,(.038,.031,.026),_ease((t-.61)/.37))
            phase = 114*t+2.21*sin(18*t)+.251*sin(99*t)+s*1.008
            groove = (sin(phase)*.5+.5)**5*(1.-_ease((t-.412)/.28))
            if not petal:
                r *= 1-.051*groove+.012*sin(i*.828)
                c = _tint(c,rng.uniform(.943,1.055)-.169*groove)
            x *= .919 if petal else 1.
            z += .014*s*t*t+.019*sin(6*t)*t
            points.append((s*x,y,z))
            rad.append((r*(1.07 if petal else 1.),r*.883))
            tones.append(c)
        def profile(i,a,u,v):
            f = 1.+(.023 if petal else .068)*cos(3*a+.87*i/len(rings))
            return f*u,f*v
        m.tube(points,rad,lambda i,a:_tint(tones[i],.899+.092*cos(a*3)+.027*sin(a*14)),
               18 if petal else 24,2,Z,profile)
    if petal:
        # The tousled crest shares the same head motion as the horn roots.
        for i,(side,w,length) in enumerate(((-.064,.043,.201),(.069,.042,.209),
                                            (-.027,.054,.271),(.023,.038,.237))):
            tip = side+.054-.033*(i%2)
            spine = list(_interp([(side,.043,.178),(side-.027,-.073,.231),
                                  (side+.004,-length*.774,.219),
                                  (tip,-length,.114+.024*abs(side)/.069)],5))
            sizes = [(w*(.12+sin(pi*k/15)**.714)*(.99-.171*k/15),
                      .029*(1.-_ease((k-9)/6))+.001)
                     for k in range(len(spine))]
            m.tube(spine,sizes,_tint((.092,.059,.041),1.+i*.064),14)
    else:
        for k in range(495):
            s = rng.uniform(-.91,.91)
            y = rng.uniform(-.12,.031)
            z = .193-.073*s*s-.223*abs(y+.04)
            root = V((.114*s,y,z))
            strand = V((rng.uniform(-.006,.006)+s*.013,-.026,rng.uniform(.016,.028)))
            m.tube([root,root+strand,root+2.2*strand-.031*Z],
                   [.0016,.00091,.00026],_tint(grey,rng.uniform(.53,1.49)),3)
        for s in (-1,1):
            for i in range(45):
                p = V((s*rng.uniform(.103,.122),rng.uniform(-.512,-.453),rng.uniform(-.063,.023)))
                d = V((s*rng.uniform(.011,.029),-.016,rng.uniform(-.015,.017)))
                m.tube([p,p+d,p+d*1.43-.01*Z],[.0012,.0008,.00021],
                       _tint(buff,rng.uniform(.49,1.63)),3)
    return m


def _ear(s,petal):
    """Cupped pinna with a rolled light rim and a warm inner fold."""
    m = _Clay()
    hair = (.216,.157,.101) if petal else (.101,.079,.056)
    inside = (.316,.167,.109) if petal else (.167,.084,.061)
    def point(t,a):
        bulk = sin(t*pi)**.643
        w = .064*bulk+.009
        x = .277*t if petal else .238*t
        y = -.044*t+.033*bulk*cos(a)**2-(.007+.005*bulk)*cos(a)
        z = -t*.084+.023*sin(t*pi)+w*sin(a)
        return V((s*x,y,z))
    last = None
    for i in range(19):
        t = i/18
        row = []
        for j in range(24):
            a = tau*j/24
            p = point(t,a)
            rim = abs(sin(a))**8
            c = _mix(hair,inside, .77*_ease(3.*cos(a))*sin(pi*t))
            row.append(m.point(p,_tint(c,.742+.56*rim+.242*t)))
        if last:m.join(last,row,flip=s>0)
        else:m.face(row[::-1] if s<0 else row)
        last = row
    m.face(row if s<0 else row[::-1])
    for k in (-1,1):
        path = [point(j/20,k*1.31)-.004*Y-.002*k*Z for j in range(21)]
        m.tube(path,[.0052+.0035*sin(pi*j/20) for j in range(21)],_tint(hair,1.32),8,across=Z)
    if not petal:
        rng = Random(830+s)
        for i in range(44):
            t = rng.random()
            q = point(t,rng.uniform(-1.33,1.273))
            d = V((s*.021,-.014,rng.uniform(-.012,.013)))
            m.tube([q,q+d,q+d*1.42-.006*Z],[.0014,.00081,.00031],
                   _tint(hair,rng.uniform(.68,2.19)),4,across=Z)
    return m


def _blink(f):
    return max(_pulse(f,k,1.26) for k in (2705,2748,2817,2852))


def _eye(s,petal):
    eye, lid = _Clay(),_Clay()
    normal = V((.832*s,-.508,.273)).normalized()
    across = V((0,.56,.83)).cross(normal).normalized()
    up = normal.cross(across)
    center = V((s*(.181 if petal else .168),-.175,.069))
    w,h = (.053,.043) if petal else (.039,.021)
    def surface(u,v,offset=0):
        return center+w*u*across+h*v*up+normal*(.021-.014*(u*u+v*v)+offset)
    # Horizontal pupil, honey-coloured iris, and a charcoal limbal ring.
    amber = (.255,.085,.014) if petal else (.079,.032,.008)
    pupil = (.003,.0019,.0017)
    coords = []
    last = None
    for x,y,c in ((.006,.008,pupil),(.19,.127,pupil),(.355,.235,pupil),(.494,.31,pupil),(.57,.42,_tint(amber,.41)),
                  (.662,.694,amber),(.821,.861,_tint(amber,.556)),
                  (.884,.945,pupil),(1.035,1.052,(.023,.012,.009))):
        row = []
        for j in range(48):
            a = tau*j/48
            tint = 1.-.46*sin(a)+.118*sin(19*a)
            coords.append((cos(a)*x,sin(a)*y,0.,1.-_ease((x-.494)/.531)))
            row.append(eye.point(ZERO,_tint(c,tint)))
        if last:eye.join(last,row,flip=True)
        else:eye.face(row)
        last = row
    # Two coloured sky flecks lying on the corneal arc. They receive the
    # scene lighting, and are occluded naturally when the lids cross.
    size = .00633 if petal else .00312
    for u,v,r,glint in ((-.208,.274,size,(1.,.936,.851)),
                        (.354,.029,size*.427,(.43,.642,.783))):
        last = None
        for t,scale in ((.07,1.),(.617,.817),(1.,.108)):
            row = []
            for j in range(16):
                a = tau*j/16
                du,dv = t*r*cos(a), t*r*sin(a)*.673
                coords.append((u+du/w,v+(dv+.269*du)/h,.00016,0.))
                row.append(eye.point(ZERO,_tint(glint,scale)))
            if last:eye.join(last,row,flip=True)
            else:eye.face(row)
            last = row
    def gaze(f):
        # The eye turns a few frames before the skull, then settles.
        look = _pulse(f,2709.,8.)+.48*_pulse(f,2737.,7.)-.91*_ease((f-2794.)/19.)
        dx = .098*look-.041*s
        dy = -.036+.104*_ease((f-2800.)/17.)+.034*sin(f*.212)
        return [surface(u+dx*(t-.176),v+dy*(t-.158),d) for u,v,d,t in coords]
    eye.v = gaze(2693)
    # Sliding lids cover the actual cornea, including the glints.
    params = []
    for sign in (-1,1):
        last = None
        for i,(scale,z,c) in enumerate(((1.015,.843,(.018,.009,.006)),
                (1.055,.974,(.074,.047,.033)),(1.184,1.26,(.093,.067,.051)),
                (1.38,1.714,(.082,.059,.048)),(1.559,1.966,(.068,.046,.032)))):
            row = []
            for j in range(27):
                a = j*pi/26
                row.append(lid.point(ZERO,_tint(c,1.44 if petal else 1.)))
                params.append((sign,i,cos(a)*scale,sin(a)*z))
            if last:lid.join(last,row,closed=False,flip=sign>0)
            last = row
    def lids(f):
        out = []
        b = _blink(f)
        for sign,i,u,v in params:
            t = (1.,.894,.451,.128,0.)[i]*(1. if sign>0 else .83)*b
            y = sign*v*(1.-1.09*t)-.082*v*b
            if not petal:
                y *= 1.-.073*sign
                y += .133*u*s
            d = (.0046,.006,.009,.011,.003)[i]
            out.append(surface(u,y,d))
        return out
    lid.v = lids(2693)
    return eye,gaze,lid,lids


def _head(root,petal,skin,horn,wet,iris):
    head = _face(petal).build('眉骨与双角',[skin,wet,horn],root)
    for s in (-1,1):
        ear = _ear(s,petal).build('听声',[skin],head)
        eye,gaze,lid,lids = _eye(s,petal)
        eye_obj = eye.build('知人',[iris],head)
        _morph(eye_obj,gaze,'顾盼',3)
        lid_obj = lid.build('瞬目',[skin],head)
        _morph(lid_obj,lids,'开合',1)
        for f in range(FIRST-1,LAST+2):
            twitch = sum(_pulse(f,k,1.96)-.49*_pulse(f,k+3.1,1.58) for k in
                         ((2698,2729,2775,2819,2854) if s==1 else (2712,2751,2791,2846)))
            a = .15*sin(f*.169+s)-.38*twitch
            tilt = .032*sin(f*.513+s)+.323*twitch+.061*_pulse(f,2829,12)
            _key(ear,f,(s*.139,-.081,-.003),(a,s*tilt,s*(-.142+.198*twitch)))
    for f in range(FIRST-1,LAST+2):
        _key(head,f,*_head_pose(f))
    return head



def _tail(root,skin,petal):
    """A delayed wave runs down the tail and fans the brush across the rump."""
    m = _Clay()
    pigment = (.109,.082,.058) if petal else (.06,.047,.039)
    tuft = (.035,.022,.016)
    def path(f):
        anchor = _spine(f)[1]+V((0,.83,1.283))
        points = [anchor]
        for i in range(1,25):
            t = i/24
            tm = f-6.*t
            swing = (.186*sin(.146*tm+.2)+.126*sin(.323*tm)+
                     .845*_pulse(tm,2707,4.7)-.624*_pulse(tm,2716,4.3)+
                     .98*_pulse(tm,2753,5.1)-.677*_pulse(tm,2773,6.7)+
                     .772*_pulse(tm,2811,4.12)-.529*_pulse(tm,2846,5.49))
            azimuth = (.38+1.08*t)*swing
            trailing = 1.159*exp(-10*t)+.079+.377*swing*swing+.1*sin(8*t)
            q = V((sin(azimuth)*cos(trailing),sin(trailing),-cos(azimuth)*cos(trailing)))
            # The traces constrain a full swish close to the ground. Sweep
            # the tuft aft as it nears them, without shortening the tail.
            advance = q*.043
            trial = anchor.x+advance.x
            if abs(trial)>.356 and anchor.z<.865:
                limit = .356+.062*tanh((abs(trial)-.356)/.062)
                dx = (limit if trial>0 else -limit)-anchor.x
                advance.y = sqrt(max(0.,advance.x**2+advance.y**2-dx**2))
                advance.x = dx
            anchor = anchor+advance
            anchor.y = max(anchor.y,.941-.16*exp(-18*t)+.057*t)
            points.append(anchor)
        return points
    def tail_frames(f):
        p = path(f)
        frames = []
        axis = X
        for i,c in enumerate(p):
            d = (p[min(i+1,24)]-p[max(i-1,0)]).normalized()
            normal = d.cross(axis).normalized()
            axis = normal.cross(d).normalized()
            frames.append((c,axis,normal,d))
        return frames
    refs = []
    def point(i,u,v,w,shade):
        refs.append((i,u,v,w))
        return m.point(ZERO,shade)
    last = None
    for i in range(25):
        t = i/24
        radius = .041*exp(-9*t)+.012+.021*_pulse(t,.806,.116)
        radius *= 1.-.882*_ease((t-.845)/.18)
        shade = _mix(pigment,tuft,_ease((t-.602)/.108))
        row = [point(i,cos(a*tau/10)*radius,sin(a*tau/10)*radius,0.,shade) for a in range(10)]
        if last:m.join(last,row)
        last = row
    m.face(last)
    rng = Random(2867)
    for j in range(8 if petal else 31):
        a = j*2.3999
        size = rng.uniform(.016,.032)
        d = rng.uniform(-.036,.068)
        for i in (16,19,22,24):
            row = []
            r = {16:.016,19:size,22:size*1.052,24:size*.653}[i]
            for k in range(4):
                t = tau*k/4
                w = (.0093 if petal else .0043)*(.15 if i==24 else 1.)
                row.append(point(i,r*cos(a)+w*cos(t),r*sin(a)+w*sin(t),
                                 d*((i-16)/8)**2,_tint(tuft,rng.uniform(.56,1.19))))
            if i!=16:m.join(last,row)
            last = row
    def build_tail(f):
        bones = tail_frames(f)
        return [bones[i][0]+bones[i][1]*u+bones[i][2]*v+bones[i][3]*w for i,u,v,w in refs]
    m.v = build_tail(2693)
    ob = m.build('拂蝇',[skin],root)
    _morph(ob,build_tail,'甩尾')


def _shaft(c,a,b,depth,breadth,tone,m=0):
    points = [V(a).lerp(V(b),i/12) for i in range(13)]
    def section(i,a,x,y):
        t = .926 if i in (0,12) else 1.
        return t*x/abs(cos(a)+1e-6)**.58,t*y/abs(sin(a)+1e-6)**.58
    def grain(i,a):
        return _tint(tone,.89+.17*cos(7.*a+.324*sin(i*.45))+.045*sin(i*.82))
    c.tube(points,(depth/2,breadth/2),grain,16,m,Z,section)


def _bind_cord(m,c,axis,rad,pitch,turns,rope,thickness=.005):
    core = V(c)
    d = V(axis).normalized()
    e = d.orthogonal().normalized()
    v = d.cross(e)
    path = []
    for i in range(14*turns+1):
        a = i/14
        path.append(core+(a-.5*turns)*pitch*d+rad*(e*cos(tau*a)+v*sin(tau*a)))
    m.tube(path,thickness,lambda i,a:_tint(rope,.939+.097*cos(a*3.+i*2.)),6,1,d)


def _bow_pose(f):
    p = _spine(f)[0]
    t,push = _bearing(f)
    p.y = -.852+p.y*.44
    p.z += 1.407-.002*_ease((f-2800)/34.)
    q = Euler((-.025+.007*sin(t)*push,.028*push*sin(t-.227),
               .019*push*cos(t+.79))).to_quaternion()
    return p,q


def _drag_pose(f):
    t,push = _bearing(f)
    q = Euler((.008+.018*sin(t*2+.51)*push,.012*cos(t*.9)*push,
               -.027*sin(t*.731)*push)).to_quaternion()
    p = V((.022*sin(t*.51)*push,2.112,.164+.008*cos(2*t)*push))
    return p,q


def _rigging(root,petal):
    oak = (.314,.153,.057) if petal else (.148,.068,.027)
    rope = (.486,.281,.124) if petal else (.277,.166,.071)
    mats = [_pigment('榉木',.676,petal,112),_pigment('箍绳',.84,petal,166),
            _pigment('润石',.465,petal,68)]
    # The saddle is high on the neck immediately forward of the withers.
    # A loose bow of braided fibre below the throat keeps it from rolling.
    m = _Clay()
    bow = [(-.593,.029,-.337),(-.457,.018,-.302),(-.314,.008,-.203),
           (-.232,-.002,-.108),(-.139,0.,-.029),(0.,.002,0.),
           (.139,0.,-.029),(.232,-.002,-.108),(.314,.008,-.203),
           (.457,.018,-.302),(.593,.029,-.337)]
    curve = list(_interp(bow,5))
    def grain(i,a):
        return _tint(oak,.948+.127*sin(11.*a+.79*sin(i*.27))+.035*sin(i*1.87))
    m.tube(curve,[(.042+.019*_pulse(c.x,0,.314),.046+.009*cos(c.x*4)) for c in curve],
           grain,24,0,Z)
    pad = [V((p.x,p.y,p.z-.029)) for p in curve if abs(p.x)<.213]
    m.tube(pad,(.051,.066),_tint(rope,.52),16,1,Z)
    for s in (-1,1):
        _bind_cord(m,(s*.489,.021,-.312),(s*.91,.073,-.297),.044,.012,6,rope,.0077)
        _bind_cord(m,(s*.147,0.,-.034),(s*.823,0,-.579),.059,.011,3,_tint(rope,.803),.0081)
        m.oval((s*.554,.016,-.317),(.016,.057,.051),_tint(oak,.569),12)
    band = [(-.279,.002,-.151),(-.269,-.051,-.26),(-.261,-.066,-.38),
            (-.187,-.064,-.556),(-.084,-.039,-.659),(.0,-.034,-.676),
            (.084,-.039,-.659),(.187,-.064,-.556),(.261,-.066,-.38),
            (.269,-.051,-.26),(.279,.002,-.151)]
    m.tube(list(_interp(band,4)),(.021,.016),_tint(rope,.674),10,1,Y)
    yoke = m.build('曲肩轭',mats,root)

    # A short two-bar drag. Its tied stones provide ballast, allowing the
    # animal to level puddled soil without a plough handle hanging in space.
    m = _Clay()
    patina = _tint(oak,.619)
    for j in (-1,1):
        _shaft(m,(-.672,.199*j,.011),(.672,.199*j,.011),.111,.089,patina)
        _shaft(m,(.478*j,-.336,.054),(.478*j,.293,.054),.071,.095,oak)
        for s in (-1,1):
            _bind_cord(m,(.476*s,.189*j,.017),X,.085,.011,4,rope,.0068)
        for k in range(9):
            x = (k-4)*.144+.029*j
            m.tube([(x,.21*j+.027,-.139),(x,.20*j,-.026),(x,.19*j,.08)],
                   [.017,.029,.022],_tint(patina,.627),9,0)
        _shaft(m,(.184*j,-.242,.046),(.184*j,.242,.046),.067,.103,_tint(oak,.847))
        stone = (.083,.074,.063) if j<0 else (.101,.081,.056)
        start = len(m.v)
        m.oval((.204*j,.013,.139),(.151,.204,.094),stone,18,2)
        for k in range(start,len(m.v)):
            v = m.v[k]
            x,y,z = v
            v.z += .008*sin(x*41+y*18)+.004*cos(y*28-z*37)
            v.x += .012*sin(12*y-15*z)+.007*cos(j*18-y*37)
            m.c[k] = _tint(stone,.871+.178*cos(x*91+y*39)+.063*sin(81*z-19*x))
        for k in (-1,1):
            x = .204*j+k*.061
            cord = [(x,-.252,.026),(x,-.196,.104),(x,-.131,.193),
                    (x,0,.231),(x,.151,.19),(x,.236,.072),(x,.244,-.005)]
            m.tube(list(_interp(cord,3)),.009,_tint(rope,.77),8,1)
        _bind_cord(m,(.484*j,-.275,.05),Y,.055,.011,4,rope,.006)
    harrow = m.build('平田齿耙',mats,root)

    line = _Clay()
    line.tube([ZERO,Z],.0111,_tint(rope,.728),8,1)
    for j in range(3):
        n = 168 if petal else 287
        train = []
        for k in range(n):
            t = k/(n-1)
            angle = tau*(t*(24 if petal else 40)+j/3)
            train.append(V((.0087*cos(angle),.0087*sin(angle),t)))
        line.tube(train,.00647,_tint(rope,.91+.085*j),5,1)
    ropes = [line.build('牵索',mats,root) for _ in range(2)]
    for f in range(FIRST-1,LAST+2):
        center,b = _bow_pose(f)
        p,r = _drag_pose(f)
        _key(yoke,f,center,b)
        _key(harrow,f,p,r)
        for s,o in zip((-1,1),ropes):
            start = center+b@V((.489*s,.04,-.307))
            end = p+r@V((.478*s,-.276,.061))
            d = end-start
            _key(o,f,start,Z.rotation_difference(d.normalized()),(1.,1.,d.length))



# Impacts precede full sole contact by three frames. The current Metal
# renderer can carry eight packets in any 1.65 s, so use a separate, slower
# rhythm for the teeth skimming the surface.
HOOF_BEATS = tuple(zip(range(2696,2829,11),
                       (.89,.68,.78,.76,.93,.66,.78,.73,.85,.64,.68,.53,.38)))
HARROW_BEATS = tuple(zip(range(2694,2814,17),(.24,.21,.29,.25,.24,.26,.21,.17)))


def _wakes(stage,walk,petal):
    markers = []
    def contact(name,f,location,amount):
        mark = _object(name,parent=stage)
        mark.empty_display_size = .031
        mark.location = (location.x,location.y,WATER)
        mark['water_contact_frame'] = f
        mark['water_contact_strength'] = amount
        markers.append(mark)
        return mark.location.copy()
    water = _pigment('飞沫',.101,petal)
    bs = water.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Transmission Weight'].default_value = .74
    bs.inputs['IOR'].default_value = 1.333
    drop = _Clay()
    drop.oval(ZERO,(1.,1.,1.),(.789,.678,.491),8)
    seed = drop.build('溅泥',[water],stage)
    drops = [seed]+[_object('溅泥',seed.data,stage) for _ in range(11)]
    rng = Random(164)
    for f,amount in HOOF_BEATS:
        s,front = next((s,k) for s,k in LEGS if _phase(f+3,s,k)[0]==f+3)
        toe = walk.anchor(f+3,s,front)
        strike = contact('踏水',f,ORIGIN+TURN@(toe-.009*Y),amount)
        for i,ob in enumerate(drops):
            a = i*2.4+rng.uniform(-.31,.31)
            outward = TURN@V((cos(a),sin(a),0.))
            velocity = outward*rng.uniform(.24,.69)-TURN@Y*.151
            up = rng.uniform(.68,1.39)*sqrt(amount)
            launch = strike+rng.uniform(.056,.086)*outward
            radius = rng.uniform(.0025,.0081)*amount**.6
            shift = rng.uniform(-.42,1.47)
            for j in range(-1,10):
                t = (j-shift)/24
                p = launch+velocity*t+Z*(t*up-4.905*t*t)
                q = Z.rotation_difference((velocity+Z*(up-9.81*t)).normalized())
                r = radius*max(.005,_ease((p.z-WATER+.008)/.016))
                if j in (-1,9):
                    r = .00005
                    p.z = -.081
                _key(ob,f+j,p,q,(r,r*.864,r*(1.29+.87*abs(up-9.81*t))))
    for i,(f,amount) in enumerate(HARROW_BEATS):
        p,r = _drag_pose(f)
        point = pose(f)[0]+TURN@(p+r@V(((-1)**i*.541,.224,0)))
        contact('拖耙',f,point,amount)

    # Restrict Cycles' extra ripple graph to this single bed. Preserve the
    # source water node group and the other beds' shader links.
    for o in bpy.context.scene.objects:
        if not o.name.startswith('水田') or o.type!='MESH':
            continue
        box = [o.matrix_world@V(p) for p in o.bound_box]
        if not all(min(p[i] for p in box)<ORIGIN[i]<max(p[i] for p in box) for i in (0,1)):
            continue
        if len(o.data.materials) and '清溪' in o.data.materials[0].name:
            from splash import nodes
            mat = o.data.materials[0].copy()
            mat.name = '清溪 · 春耕细浪'
            o.data.materials[0] = mat
            nodes(mat,markers)
        break


def _furrows(stage,walk,petal):
    """Thin rows of broken silt rise behind the teeth, then settle underwater."""
    m = _Clay()
    rng = Random(143)
    where = []
    for col in range(9):
        last = None
        for j in range(47):
            row = []
            y = 2.879-j*.087
            x = (col-4)*.144+.026*sin(3.218*y+.7)+rng.uniform(-.019,.019)
            z = walk.bed(x,y)
            radius = rng.uniform(.023,.065)
            size = rng.uniform(.011,.064)
            if col in (0,8):
                size += .022
            for k in range(5):
                t = k/2-1.
                p = (x+t*radius,y+rng.uniform(-.016,.016),z-.007+size*(1.-t*t))
                c = _tint((.122,.076,.031),rng.uniform(.56,1.05))
                row.append(m.point(p,c))
                where.append(y-2.285)
            if last:m.join(last,row,closed=False,flip=True)
            last = row
    soil = _pigment('润泥',.396,petal,83)
    ridges = m.build('耙痕',[soil],stage)
    ridges.location = ORIGIN
    ridges.rotation_euler.z = ANGLE
    delta = np.array(where)
    xyz = np.asarray(m.v,dtype='f')
    def raised(f):
        p = xyz.copy()
        distance = delta+_travel(f)
        p[:,2] -= .162*(1.-_easev((distance+.112)/.177))+.021*_easev((distance-.337)/1.65)
        return p
    _morph(ridges,raised,'翻泥',4)


def snout(frame):
    """World position of the middle of the nose pad, for partner eyelines."""
    p,q = _head_pose(frame)
    return pose(frame)[0]+TURN@(p+q@V((0,-.568,.041)))


def build(petal=False):
    """Build the animated ox and return the root visible over the three shots."""
    walk = _Walk()
    stage = _object('秧田')
    root = _object('水牛',parent=stage)
    root.rotation_euler.z = ANGLE
    for f,h in ((1,-80.),(FIRST-1,-80.),(FIRST,0.),(LAST,0.),(LAST+1,-80.)):
        _key(stage,f,(0.,0.,h))
    skin = _pigment('青灰短绒',.677,petal,118)
    wet = _pigment('鼻镜',.419,petal,157)
    horn = _pigment('弯角',.579,petal,78)
    iris = _pigment('琥珀眼',.136,petal)
    keratin = _pigment('分蹄',.322,petal,73)

    ob,p = _fused(_body_form(petal),'牛身',root,.032 if petal else .029,6 if petal else 4)
    ob.data.materials.append(skin)
    _vellum(ob.data,p,petal)
    _morph(ob,lambda f:_skin_body(p,walk,f),'耕步')
    if not petal:
        _bristles(ob,p,skin)
    toes = [_toes(petal).build('蹄瓣',[keratin],root) for _ in LEGS]
    for f in range(FIRST-1,LAST+2):
        _key(root,f,pose(f)[0])
        for o,(side,fore) in zip(toes,LEGS):
            point,pitch,amount = walk.foot(f,side,fore)
            _key(o,f,point,(pitch,0,0))
    _head(root,petal,skin,horn,wet,iris)
    _tail(root,skin,petal)
    _rigging(root,petal)
    _wakes(stage,walk,petal)
    _furrows(stage,walk,petal)
    for o in [stage,*stage.children_recursive]:
        _linear(o)
    return stage

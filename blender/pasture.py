"""桃花源记 · 归牧。An unyoked buffalo carrying a child back along the lane.

World +Y is up the valley. The animal faces its local -Y, so the child
looks down the lane towards +Y in the animal's frame. Dimensions in metres.
The hidden stage is separate from the rig. None of the travel, bearing or
contact curves need to jump on the two cuts.
"""
from math import atan2, cos, exp, floor, pi, sin, tau
from random import Random

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector as V
from mathutils.bvhtree import BVHTree

import basin
import buffalo as b
from cast import loop_keys

FIRST, LAST = 1591, 2016
START, PERIOD = 1537, 512
STEP, STANCE, LEAD = 44, 28, 1825
X, Z = b.X, b.Z
SCALE = np.array((.912,.938,.956),dtype='f')
SPEED = (88.5-83.2)/(LAST-LEAD)
LABEL = '牧归 · '
KNOT = .09

# A lateral sequence, with the same hind foot arriving just before its
# corresponding front foot. The rear feet step onto slightly wider tracks.
ORDER = ((1, True),(-1, False),(-1, True),(1, False))
BEAT = STEP//4
# Omit the initial shuffling weight shift from the audible footfalls.
CONTACTS = tuple(range(LEAD-6*BEAT,LAST+1,BEAT))


def _origin(f):
    # Integral of a smooth start. Ease in from a stationary animal looking
    # up the path, then walk at about 66 cm/s while the camera draws level.
    u = min(1.,max(0.,(1798.-f)/56.))
    y = 83.2 + SPEED*(max(f,1742.)-LEAD+56.*(u**3-.5*u**4))
    return y


def pose(f):
    """Centre on the lane with a continuous northward bearing."""
    y = _origin(f)
    dx = (basin.lane(y+.04)-basin.lane(y-.04))/.08
    return V((basin.lane(y),y,0.)), pi-atan2(dx,1.)


def seat(root):
    """Parent the rider here, facing the tail (+Y). Z=0 is the bare hide."""
    return root['rider_anchor']


def _empty(name,parent=None):
    o = bpy.data.objects.new(LABEL+name,None)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.empty_display_size = .08
    return o


def _named(o,name):
    o.name = LABEL+name
    o.data.name = o.name
    return o


def _morph(o,fn,name,stride):
    # Frame 1537 is frame 1 of a 512-frame cycle. Guard samples surround
    # both cuts. Interpolation back to the first key happens off camera.
    def poses():
        first = fn(FIRST-2)
        for i in range(0,PERIOD,stride):
            f = START+i
            yield first if f<FIRST-2 else fn(min(f,LAST+2))
        yield first
    loop_keys(o,poses(),PERIOD,name)


def _phase(f):
    return tau*(f-LEAD)/STEP, b._ease((f-1742.)/56.)


def _plant(f,s,fore):
    mark = LEAD + BEAT*ORDER.index((s,fore))
    return mark + STEP*floor((f-mark)/STEP)


class _Steps:
    """The toes land on the measured triangles, independent of body sway."""
    joints = b._Walk.joints

    def __init__(self,ground):
        self.sample = ground.ground if ground else basin.roadheight
        self.cache = {}

    def anchor(self,k,s,front):
        key = k,s,front
        if key in self.cache:
            return self.cache[key]
        p,yaw = pose(k+.5*STANCE)
        tangent = Quaternion(Z,yaw)
        toe = p+tangent@V((s*(.181 if front else .212),
                           (-.597 if front else .638)*SCALE[1],0.))
        def floor_at(x,y):
            u = toe+tangent@V((x,y,0.))
            return self.sample(u.x,u.y)
        # Fit a plane at the two toe tips and the heel. The sole is slightly
        # embedded in soil. Toe heights in buffalo._toes begin at +2 mm.
        a,b1,c,d = (floor_at(x,y) for y in (-.076,.045) for x in (-.038,.038))
        pitch = atan2((c+d-a-b1)*.5,.121)
        roll = atan2((a+c-b1-d)*.5,.076)
        toe.z = .25*(a+b1+c+d) + pitch*.0155 - .0045
        self.cache[key] = (toe,yaw,pitch,roll)
        return self.cache[key]

    def step(self,f,s,front):
        k = _plant(f,s,front)
        p,yaw,pitch,roll = self.anchor(k,s,front)
        q,yaw2,pitch2,roll2 = self.anchor(k+STEP,s,front)
        t = max(0.,(f-k-STANCE)/(STEP-STANCE))
        alpha = t**3*(10.+t*(-15.+6.*t))
        stride = min(1.,(q-p).length/.91)
        lift = sin(pi*t)**1.35*stride
        centre,yaw0 = pose(f)
        local = Quaternion(Z,-yaw0)@(p.lerp(q,alpha)-centre)
        local.z += (.166 if front else .142)*lift
        local.x += s*(.033 if front else .052)*lift
        pitch += (pitch2-pitch)*alpha
        pitch += lift*((.489 if front else .416)+.56*sin(t*tau+.36))
        roll += (roll2-roll)*alpha+s*.039*lift
        yaw += (yaw2-yaw)*alpha-yaw0
        return local, Euler((pitch,roll,yaw)), lift

    def foot(self,f,s,front):
        p,rot,amount = self.step(f,s,front)
        return V(tuple(np.asarray(p)/SCALE)),rot.x,amount


def _back(f,height):
    phase,walk = _phase(f)
    breath = sin(.136*f+.36*sin(.059*f))
    roll = walk*(.032*sin(phase-.42))+.004*sin(f*.11)
    pitch = .015*walk*cos(2*phase+.298)+.0031*breath
    drift = .018*sin(phase+1.09)*walk+.005*sin(f*.109)
    z = height+.018+.0108*walk*sin(2*phase+.374)+.0031*breath
    q = Euler((pitch,roll,.008*walk*cos(phase+.15))).to_quaternion()
    return V((drift,KNOT+.009*walk*cos(2*phase+.483),z)),q


def _look(f):
    t,push = _phase(f)
    nod = b._pulse(f,1658.,58.)+.47*b._pulse(f,1731.,28.)
    tilt = -.121*b._pulse(f,1838.,17.)-.083*b._pulse(f,1934.,18.)
    tilt -= .098*b._pulse(f,1902.,63.)+.036*b._pulse(f,1982.,21.)
    turn = .16*b._pulse(f,1669.,34.)-.122*b._pulse(f,1852.,17.)
    turn += .079*b._pulse(f,1950.,13.)-.116*b._pulse(f,1984.,17.)
    angle = .468+.318*nod+tilt+.027*sin(f*.134)+.033*push*cos(2*t-.59)
    bearing = .0204+turn+.041*push*sin(t+.107)
    h = 1.134-.165*nod-.21*tilt+.004*sin(f*.308)
    p = V((.023*push*sin(t+.33)+.081*turn,-1.029-.015*nod,
           h+.017*push*sin(2.*t-.73)))
    return p,Euler((angle,.031*sin(t+.58)*push-.083*turn,bearing)).to_quaternion()


def _tint(o,petal,head=False):
    mesh = o.data
    data = mesh.color_attributes[b.FIELD].data
    a = np.empty((len(data),4),dtype='f')
    data.foreach_get('color',a.ravel())
    c = a[:,:3]
    clay = np.array((1.79,1.28,.91) if petal else (1.49,1.23,1.02))
    if head:
        # Only the hide. The nose and horn surfaces have independent pigments.
        target = set()
        for face in mesh.polygons:
            if face.material_index==0:
                target.update(face.vertices)
        ids = np.asarray(sorted(target),dtype='i')
        c[ids] *= clay
        # A narrow streak of sun-bleached hair, fading out above the nose.
        p = np.empty((len(data),3),dtype='f')
        mesh.vertices.foreach_get('co',p.ravel())
        x,y,z = p[ids].T
        blaze = np.exp(-((x-.009*np.sin(y*24))/.042)**2-((y+.276)/.131)**2)
        c[ids] += (blaze*b._easev(z/.12))[:,None]*np.array((.086,.061,.036))
    else:
        c *= clay
    data.foreach_set('color',a.ravel())


def _coat_bind(mesh,p,walk):
    """Blend the motion on the skin itself, following the topology around
    the axilla. The hanging belly and upper leg approach each other in a
    stride but are far apart when measured along the surface.
    """
    pairs = np.empty((len(mesh.edges),2),dtype='i')
    mesh.edges.foreach_get('vertices',pairs.ravel())
    edges = np.vstack((pairs,pairs[:,::-1]))
    a,d = edges.T
    order = np.bincount(a)
    def diffuse(values):
        return np.bincount(a,weights=values[d])/order
    x,y,z = p.T
    # Pairs of rings used as anatomical pivots. Heel and toe move with
    # the keratin, then motion passes to the cannon and the hock.
    def smooth(lo,hi,u):
        return b._easev((u-lo)/(hi-lo))
    legs = []
    for sign,front in ORDER:
        ys = -1 if front else 1
        end = .921 if front else .973
        mask = smooth(-.027,.126,x*sign)*smooth(.063,.393,y*ys)
        if front:mask *= smooth(-.999,-.597,y)
        w = mask*smooth(end,.311,z)
        hold = (z<.37) | (z>end)
        for _ in range(21):
            w = np.where(hold,w,.25*w+.75*diffuse(w))
        w = smooth(.015,.965,w)
        sel = np.where(w>0.)[0]
        w = w[sel,None]
        elbow = np.array((sign*(.184 if front else .192),
                          -.475 if front else .517,.703 if front else .782))
        knee = np.array((sign*(.19 if front else .206),
                         -.577 if front else .736,.419 if front else .454))
        fetlock = np.array((sign*(.194 if front else .212),
                            -.557 if front else .671,.174))
        base = np.array((sign*(.194 if front else .212),
                         -.597 if front else .638,.033))
        legs.append((sign,front,sel,w,elbow,knee,fetlock,base))
    def skin(out,f):
        for side,front,sel,w,A,K,B,T in legs:
            upper,joint,fet,_,_ = walk.joints(f,side,front)
            toe,q,lift = walk.step(f,side,front)
            rest = p[sel]
            def joint_pose(i,j,u,v):
                a = atan2(v.z-u.z,v.y-u.y)-atan2(j[2]-i[2],j[1]-i[1])
                delta = (rest-i)@np.asarray(Quaternion(X,a).to_matrix()).T
                # Distribute the small sideways motion of the heel and knee.
                fraction = np.clip((rest[:,2]-i[2])/(j[2]-i[2]),0.,1.)
                delta[:,0] += fraction*(v.x-u.x-(j[0]-i[0]))
                return (delta+np.asarray(u))*SCALE
            # Pivot the proximal section about the raised knee. Fade rotation
            # above the elbow, where a mass of muscle slides along the ribs.
            arm = joint_pose(K,A,joint,upper)
            cannon = joint_pose(B,K,fet,joint)
            upper_mix = smooth(K[2]-.095,K[2]+.119,rest[:,2])[:,None]
            leg = cannon+upper_mix*(arm-cannon)
            feet = ((rest-T)*SCALE)@np.asarray(q.to_matrix()).T+np.asarray(toe)
            leg += smooth(.232,.154,rest[:,2])[:,None]*(feet-leg)
            prop = out[sel]
            # Keep a full triceps and thigh as the knee folds. The bulge is
            # small on a weight-bearing leg, greatest just after toe-off.
            lateral = b._easev((side*rest[:,0]-.16)/.15)
            leg[:,0] += side*(.016+.013*lift)*lateral
            out[sel] += w*(leg-prop)
        return out
    return skin


def _fur(body,rest,skin):
    """Fine hairs, rooted on a random subset of triangles on the hide.

    Work in a local frame on each triangle. Both the bases and normals bend
    with the skin, so no floating tufts at the throat or sliding on the leg.
    """
    mesh = body.data
    mesh.calc_loop_triangles()
    tri = np.empty((len(mesh.loop_triangles),3),dtype='i')
    mesh.loop_triangles.foreach_get('vertices',tri.ravel())
    x,y,z = rest[tri].mean(axis=1).T
    dorsal = (z>1.169)&(np.abs(x)<.186)
    clear = (z>.246)&(y> -1.02)&((z<.784)|(np.abs(y-KNOT)>.32))
    rng = np.random.default_rng(477)
    ids = np.flatnonzero(clear & (rng.random(len(z))<np.where(dorsal,.34,.063)))
    indices = tri[ids]
    count = len(indices)
    def unit(x):
        return x/np.maximum(1.e-8,np.linalg.norm(x,axis=1,keepdims=True))
    def frame(xyz):
        a,p,q = xyz[indices].transpose(1,0,2)
        v = unit(p-a)
        n = unit(np.cross(v,q-a))
        return (p+a+q)/3,np.stack((v,np.cross(n,v),n),axis=1)
    _,axes = frame(rest)
    n = axes[:,2]
    flow = rng.uniform((-.328,.44,-1.21),(.328,1.01,-.52),(count,3))
    flow[dorsal[ids],2] += .803
    side = unit(np.cross(n,flow))
    length = rng.uniform(.013,.029,(count,1))*(1.+.414*dorsal[ids,None])
    ridge = rng.uniform(.287,.518,(count,1))
    tip = length*(np.cross(side,n)+ridge*n)
    edge = side*rng.uniform(.00054,.00124,(count,1))
    base = -.0015*n
    shifts = np.stack((base+edge,base-edge,tip),axis=1)
    offsets = (shifts@axes.transpose(0,2,1)).astype('f')
    def pose_at(xyz):
        center,axes = frame(xyz)
        return (center[:,None,:]+offsets@axes).reshape((-1,3))
    colors = np.empty((len(rest),4),dtype='f')
    mesh.color_attributes[b.FIELD].data.foreach_get('color',colors.ravel())
    c = colors[indices,:3].mean(axis=1)*rng.uniform(.53,1.37,(count,1))
    clay = b._Clay()
    clay.v = pose_at(rest).tolist()
    clay.c = np.repeat(c,3,axis=0)
    clay.f = np.arange(3*count).reshape((-1,3)).tolist()
    clay.m = [0]*count
    fur = _named(clay.build('放牧',[skin],body.parent),'脊背疏毛')
    def samples():
        xyz = np.empty_like(rest)
        for key in mesh.shape_keys.key_blocks:
            key.data.foreach_get('co',xyz.ravel())
            yield pose_at(xyz)
    loop_keys(fur,samples(),PERIOD,'牧归 · 贴肤')


def _hoof(petal):
    clay = b._toes(petal)
    for i,v in enumerate(clay.v):
        # Flattened, tapered dewclaws, with the upper end under the hair.
        if v.z>.1:
            f = b._ease((v.z-.104)/.052)
            v.x *= .781+.19*f
            v.y += .005-.025*f
            v.z -= .007
            clay.c[i] = b._mix((.049,.033,.025),(.107,.084,.065),f)
        elif not petal:
            grain = .037*sin(194*v.z+.16*sin(16*v.y))+.054*sin(152*v.x+15*v.z)
            clay.c[i] = b._tint(clay.c[i],.903+grain)
    return clay


def _body(root,walk,skin,petal):
    body,p = b._fused(b._body_form(petal),'牧牛',root,.034,6 if petal else 4)
    _named(body,'牛身')
    body.data.materials.append(skin)
    b._vellum(body.data,p,petal)
    _tint(body,petal)
    rest = p*SCALE
    surface = BVHTree.FromPolygons(rest.tolist(),[f.vertices[:] for f in body.data.polygons])
    h = surface.ray_cast(V((0.,KNOT,1.58)),-Z)[0].z
    bind = np.array((0.,KNOT,h),dtype='f')
    neck = np.array((0.,-1.023,1.071),dtype='f')
    x,y,z = rest.T
    # A saddle-free, gently breathing barrel. Keep a rigid patch under the
    # pelvis so the cloth can be fitted directly to this curved surface.
    width = np.exp(-((y-.082)/.314)**2)*b._easev((1.213-z)/.37)
    front = b._easev((-y-.182)/.406)
    rear = b._easev((y-.169)/.421)
    cover = _coat_bind(body.data,p,walk)
    throat = b._easev((-y-.563)/.569)[:,None]
    def surface_at(f):
        t,push = _phase(f)
        p0,r0 = _back(f,h)
        out = (rest-bind)@np.asarray(r0.to_matrix(),dtype='f').T+np.asarray(p0,dtype='f')
        out[:,0] += x*width*.015*sin(.136*f+.36*sin(.059*f))
        out[:,0] += push*(front*.013*sin(t+.16)+rear*.011*cos(t+.33))
        out[:,1] += push*(front*.017*cos(t)+rear*.014*sin(t))*np.sign(x)
        out[:,2] += push*(front*.019-rear*.011)*sin(2*t-.39)
        cover(out,f)
        hp,hq = _look(f)
        turn = np.asarray((hq@Quaternion(X,-.469)).to_matrix(),dtype='f')
        graft = (rest-neck)@turn.T+np.asarray(hp,dtype='f')
        out += throat*(graft-out)
        return out
    _morph(body,surface_at,'牧归 · 缓步',2)
    if not petal:
        _fur(body,rest,skin)
    anchor = _empty('骑座',root)
    root['rider_anchor'] = anchor
    for f in range(FIRST-1,LAST+2):
        b._key(anchor,f,*_back(f,h))
    return h


def _head(root,petal,skin,horn,wet,iris):
    clay = b._face(petal)
    # Shorter, wider-rooted horns, recurve upwards before the ends turn
    # towards the body. Shift both tips forward, clear of the rider.
    horns = {k for j,face in enumerate(clay.f) if clay.m[j]==2 for k in face}
    for k in horns:
        x,y,z = clay.v[k]
        amount = b._ease((abs(x)-.132)/.31+.16*max(0.,y))
        clay.v[k] = (x*(1.-.144*amount),y*(1.-.235*amount),
                     z+amount*(.026+.122*max(0.,y)))
    if not petal:
        # Tuck the whisker roots into the cheek. These are the final
        # three-ring strands on buffalo._face, 45 per side.
        for i,v in enumerate(clay.v[-90*9:]):
            v.x *= (.804,.899,.965)[(i//3)%3]
    # Sink the mouth crease into a soft roll between jaw and nose pad.
    # The darker line narrows and disappears in the corners of the cheek.
    for i,colour in enumerate(clay.c):
        if colour==(.017,.008,.007):
            p = clay.v[i]
            corner = b._ease((abs(p.x)-.083)/.036)
            p.x *= .937-.182*corner
            p.y += .008+.0018*corner
            p.z += .005*corner
            clay.c[i] = (.031,.014,.008)
    clay.oval((0.,-.473,-.053),(.112,.073,.029),
              (.197,.121,.074) if petal else (.089,.065,.044),36)
    head = _named(clay.build('牧牛面',[skin,wet,horn],root),'眉骨与回角')
    _tint(head,petal,True)
    head.scale = (.971 if petal else .94,)*3
    for s in (-1,1):
        side = '左' if s>0 else '右'
        ear = _named(b._ear(s,petal).build('竖耳',[skin],head),side+'耳')
        _tint(ear,petal)
        eye,gaze,lids,blink = b._eye(s,petal)
        globe = _named(eye.build('水眸',[iris],head),side+'眼')
        lid = _named(lids.build('眼睑',[skin],head),side+'睑')
        _tint(lid,petal)
        # Embed each of the five concentric rims in the socket. The larger
        # eye in the painted edition needs a broader transition at the brow.
        axis = V((.832*s,-.508,.273)).normalized()
        center = V((s*(.181 if petal else .168),-.175,.069))
        globe.location = lid.location = -axis*(.004 if petal else 0.)
        inset = (0.,0.,.0017,.009,.025) if petal else (0.,0.,0.,.001,.004)
        spread = (0.,0.,.015,.088,.175) if petal else (0.,0.,0.,.023,.051)
        offset = []
        for j,point in enumerate(lids.v):
            ring = (j//27)%5
            radial = point-center
            radial -= axis*radial.dot(axis)
            offset.append(spread[ring]*radial-inset[ring]*axis)
        offset = np.asarray(offset,dtype='f')
        # The gaze and blink library runs over 192 frames, starting at 2689.
        def keys(ob,fn,stride,delta=0.):
            samples = [np.asarray(fn(2689+i),dtype='f')+delta for i in range(0,192,stride)]
            loop_keys(ob,samples+[samples[0]],192,'牧归 · 瞬目')
        keys(globe,gaze,6)
        keys(lid,blink,1,offset)
        ticks = (1614,1688,1723,1784,1852,1905,1972,2004) if s>0 else (1652,1736,1830,1918,1973)
        for f in range(FIRST-1,LAST+2):
            flick = sum(b._pulse(f,k,2.45)-.42*b._pulse(f,k+4.,1.96) for k in ticks)
            pitch = .127*sin(.186*f+s)-.376*flick
            roll = s*(.036*cos(f*.512)+.283*flick)
            b._key(ear,f,(s*.139,-.081,-.003),(pitch,roll,s*(.198+.219*flick+.039*sin(f*.148))))
    for f in range(FIRST-1,LAST+2):
        b._key(head,f,*_look(f))
    return head


def _tail(root,skin,petal,height):
    """An unrestrained fly swish with a travelling wave and a loose switch."""
    m = b._Clay()
    base = (.184,.109,.061) if petal else (.076,.056,.042)
    dark = (.063,.033,.017) if petal else (.031,.021,.017)
    samples = []
    def ring(i,u,v,w,col):
        samples.append((i,u,v,w))
        return m.point(b.ZERO,col)
    prev = None
    for i in range(26):
        t = i/25
        rad = (.037*exp(-7*t)+.012+.018*b._pulse(t,.82,.107))*(1-.87*b._ease((t-.87)/.14))
        tint = b._mix(base,dark,b._ease((t-.657)/.11))
        row = [ring(i,rad*cos(k*tau/12),rad*sin(k*tau/12),0.,tint) for k in range(12)]
        if prev:m.join(prev,row)
        else:m.face(row[::-1])
        prev=row
    m.face(prev)
    rng=Random(813)
    for i in range(12 if petal else 35):
        angle=i*2.399
        r=rng.uniform(.019,.039)
        length=rng.uniform(-.021,.072)
        for j,k in enumerate((17,20,23,25)):
            row=[]
            a=angle+.174*j
            rad=r*(.35,.86,1.,.62)[j]
            thick=(.008 if petal else .0038)*(.75,1.,.91,.19)[j]
            for n in range(4):
                u=rad*cos(a)+thick*cos(pi*.5*n)
                v=rad*sin(a)+thick*sin(pi*.5*n)
                row.append(ring(k,u,v,length*(j/3)**2,b._tint(dark,rng.uniform(.53,1.46))))
            if j:m.join(prev,row)
            prev=row
    def swing(f):
        t,w=_phase(f)
        p,rot = _back(f,height)
        p += rot@V((0.,.744-KNOT,1.216-height))
        p += w*V((.011*cos(t+.33),0.,-.011*sin(2*t-.39)))
        points=[p]
        for j in range(1,26):
            u=j/25
            k=f-6.31*u
            a=.16*sin(k*.135+.684)+.092*cos(k*.298)
            a += sum(value*b._pulse(k,when,spread) for when,value,spread in (
                (1630,.69,4.84),(1638,-.51,5.46),(1714,-.62,5.65),(1783,.63,5.23),
                (1843,-.58,4.93),(1852,.31,5.19),(1892,.76,5.64),(1904,-.47,5.62),
                (1942,-.52,6.13),(1970,.57,6.11),(1987,-.76,5.77),(1996,.48,4.04)))
            tilt=(.24+1.06*u)*a
            aft=1.258*exp(-7.93*u)+.18+.214*a*a+.1*sin(8*u)
            p=p+.0391*V((sin(tilt)*cos(aft),sin(aft),-cos(tilt)*cos(aft)))
            points.append(p)
        axes=[]
        horizontal=X
        for i,pt in enumerate(points):
            down=(points[min(i+1,25)]-points[max(0,i-1)]).normalized()
            normal=down.cross(horizontal).normalized()
            horizontal=normal.cross(down).normalized()
            axes.append((pt,horizontal,normal,down))
        return [axes[i][0]+axes[i][1]*u+axes[i][2]*v+axes[i][3]*w
                for i,u,v,w in samples]
    m.v=swing(FIRST)
    tail=_named(m.build('长尾',[skin],root),'尾梢')
    _morph(tail,swing,'牧归 · 赶蝇',2)
    return tail


def build(ground,petal=False):
    """Return the moving root. The child can be added after this call."""
    walk = _Steps(ground)
    stage = _empty('田径')
    root = _empty('驮童',stage)
    skin = b._pigment('青灰短绒',.677,petal,118)
    wet = b._pigment('鼻镜',.419,petal,157)
    horn = b._pigment('弯角',.579,petal,78)
    iris = b._pigment('琥珀眼',.136,petal)
    keratin = b._pigment('沉角分蹄',.534,petal,89)
    height = _body(root,walk,skin,petal)
    _head(root,petal,skin,horn,wet,iris)
    _tail(root,skin,petal,height)
    toes = []
    for s,fore in ORDER:
        name = ('左' if s>0 else '右')+('前' if fore else '后')+'蹄'
        toe = _named(_hoof(petal).build('分蹄',[keratin],root),name)
        toe.scale = SCALE
        toes.append(toe)
    # Two half-frame shutter guards, hidden at either neighbouring frame.
    for f,h in ((1,-84.),(FIRST-.51,-84.),(FIRST-.49,0.),(LAST+.49,0.),(LAST+.51,-84.)):
        b._key(stage,f,(0.,0.,h))
    for f in range(FIRST-1,LAST+2):
        pos,yaw = pose(f)
        b._key(root,f,pos,(0.,0.,yaw))
        for obj,leg in zip(toes,ORDER):
            p,q,_ = walk.step(f,*leg)
            b._key(obj,f,p,q.to_quaternion())
    for o in [stage,*stage.children_recursive]:
        b._linear(o)
    return root

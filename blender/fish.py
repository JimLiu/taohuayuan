"""游鱼。A creek shoal, a still-water shoal and two short surface breaches.

+X is the nose, Z is up. Geometry is in body lengths, animation in metres and
frames at 24 fps. All deformations, including the fins, are editable linear
absolute shape keys. The two leaps fall at the same phase of a 56-frame loop.
"""
from math import atan2, cos, exp, pi, sin, sqrt, tau
from random import Random
from functools import lru_cache
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from cast import loop_keys


# Moment of highest COM, position on water at that instant, xy velocity,
# body length and depth of approach. +/- six frames are centre crossings.
BREACHES = (
    (245, (.45,-58.,0.), (1.460,.360), .493, .30),
    (2149, (-20.6,97.5,-.13), (1.15,.975), .553, .351)
)
X,Y,Z = Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
NOSE = .411
# Parameter measured from the snout, half width, half depth, spine offset.
SECTIONS = (
    (0.,   .008,.008,-.030),
    (.012, .024,.023,-.023),
    (.044, .046,.041,-.016),
    (.096, .063,.066,-.011),
    (.151, .074,.086,-.008),
    (.212, .082,.103,-.002),
    (.288, .088,.124, .007),
    (.375, .089,.132, .012),
    (.455, .083,.128, .016),
    (.535, .071,.112, .019),
    (.629, .053,.087, .015),
    (.707, .035,.061, .011),
    (.761, .023,.047, .009),
    (.810, .014,.046, .009),
    (.843, .003,.047, .009),
)
# Linear pigments from the olive back, through the flank, to the pale belly.
PALETTES = (
    ((.045,.080,.071),(.416,.489,.376),(.827,.781,.575),(.396,.210,.083)),
    ((.062,.091,.083),(.362,.498,.516),(.840,.876,.846),(.260,.242,.161)),
    ((.028,.050,.047),(.253,.343,.272),(.667,.604,.404),(.427,.199,.042)),
    ((.077,.084,.041),(.496,.403,.226),(.794,.730,.521),(.503,.204,.062)),
    ((.031,.068,.085),(.296,.395,.436),(.621,.704,.674),(.202,.215,.206)),
)


def _mix(a,b,t):
    t=max(0.,min(1.,t))
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def _tint(a,s):
    return tuple(min(1.,x*s) for x in a)


def _ease(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


@lru_cache(maxsize=1024)
def _section(t):
    if t<=0.:return SECTIONS[0][1:]
    for j,(a,b) in enumerate(zip(SECTIONS,SECTIONS[1:])):
        if t>b[0]:continue
        h=b[0]-a[0]
        p,q=SECTIONS[max(0,j-1)],SECTIONS[min(j+2,len(SECTIONS)-1)]
        u=(t-a[0])/h
        def cubic(k):
            m=h*(b[k]-p[k])/(b[0]-p[0])
            n=h*(q[k]-a[k])/(q[0]-a[0])
            d=b[k]-a[k]
            return a[k]+u*(m+u*(3*d-2*m-n+u*(m+n-2*d)))
        return cubic(1),cubic(2),cubic(3)
    return SECTIONS[-1][1:]


def _skin(t,a,relief=0):
    w,h,d=_section(t)
    return Vector((NOSE-t,(w+relief)*sin(a),d+(h+relief)*cos(a)))


def _pigment(i,t,a):
    ink,silver,belly,rust=PALETTES[i]
    v=cos(a)
    side=_mix(silver,ink,_ease((v+.09)/1.08)**.73)
    c=_mix(side,belly,_ease(-v/.96))
    head=_mix(ink,_mix(belly,rust,.34),_ease((.91-v)*.53)**1.41)
    c=_mix(head,c,_ease((t-.091)/.13))
    # The lateral line runs from the operculum to the caudal peduncle.
    line=exp(-((v+.031-.069*sin(t*7))/.047)**2)*_ease((t-.18)/.07)
    flecks=sin(77*t+4*sin(a))*cos(22*a+9*t)+.47*sin(153*t+15*a)
    c=_mix(c,_mix(ink,rust,.24),.88*_ease((t-.711)/.124))
    return _tint(c,(1-.25*line)*(1.-.19*_ease((t-.6)/.26))*(1+flecks*.075))


class _Mesh:
    def __init__(self,i):
        self.i=i
        self.close=i==0
        self.r=Random(721+i*697)
        self.v,self.color,self.f,self.ids,self.flex=[],[],[],[],[]

    def add(self,p,color,fin=0.):
        j=len(self.v)
        self.v.append(Vector(p))
        self.color.append((*color,1.))
        self.flex.append(fin)
        return j

    def face(self,indices,material=0):
        self.f.append(indices)
        self.ids.append(material)

    def connect(self,first,n,cyclic=True,flip=False,material=0):
        for j in range(n if cyclic else n-1):
            p,q=first+j,first+(j+1)%n
            f=(p,q,q+n,p+n)
            self.face(f[::-1] if flip else f,material)

    def bead(self,at,radii,col,material=0,n=12,rows=6):
        at=Vector(at)
        for i in range(rows+1):
            a=pi*(.004+.992*i/rows)
            for k in range(n):
                b=tau*k/n
                p=at+Vector((radii[0]*sin(a)*cos(b),radii[1]*sin(a)*sin(b),radii[2]*cos(a)))
                self.add(p,col)
            if i:self.connect(len(self.v)-2*n,n,True,True,material)

    def thread(self,points,sizes,col,n=6,material=0):
        points=[Vector(p) for p in points]
        for j,p in enumerate(points):
            w=(points[min(j+1,len(points)-1)]-points[max(j-1,0)]).normalized()
            if not j:u=w.orthogonal().normalized()
            v=w.cross(u).normalized()
            u=v.cross(w)
            for k in range(n):
                a=k*tau/n
                self.add(p+sizes[j]*(u*cos(a)+v*sin(a)),_tint(col,.9+.13*cos(a)))
            if j:self.connect(len(self.v)-2*n,n,material=material)

    def finish(self,name,materials):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        mesh.update()
        for mat in materials:mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index',np.array(self.ids,'i'))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.ids),dtype=bool))
        attr=mesh.color_attributes.new('鳞色','FLOAT_COLOR','POINT')
        attr.data.foreach_set('color',np.array(self.color,'f').ravel())
        ob=bpy.data.objects.new(name,mesh)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def _body(m):
    # Extra rings near the mouth and the narrowing waist keep the profile
    # round. Near-camera scales are laid in staggered rows over the flank.
    n=32 if m.close else 22
    stations=[.0,.009,.022,.039]+list(np.linspace(.056,.843,39 if m.close else 24))
    for j,t in enumerate(stations):
        for k in range(n):
            a=k*tau/n
            m.add(_skin(t,a),_tint(_pigment(m.i,t,a),m.r.uniform(.95,1.04)))
        if j:m.connect(len(m.v)-2*n,n)
    m.face(tuple(range(n-1,-1,-1)))
    m.face(tuple(range(len(m.v)-n,len(m.v))))
    rows=26 if m.close else 14
    columns=23 if m.close else 16
    width=.607/columns
    # Foreshortened scale tips overlap the next row. The darker distal rim
    # and the highlight above it stay attached to the bending skin.
    for j in range(rows):
        a=j*tau/rows
        for k in range(columns):
            t=.211+(k+.41*(j%2)+m.r.uniform(-.066,.066))*width+.031*sin(a)**2
            if t>.798:continue
            shade=_tint(_pigment(m.i,t,a),m.r.uniform(.71,1.28))
            amount=1.-.48*_ease((t-.53)/.25)
            arc=.65*tau/rows
            def point(u,v,h,brightness):
                return m.add(_skin(t+u*width,a+v*arc,h*amount),_tint(shade,brightness))
            if m.close:
                origin=point(-.57,0,-.002,.68)
                for u,h,l in [(.17,.00197,1.12),(.579,.0014,.77)]:
                    js=[point(u-.435*v*v,v,h-.0019*v*v,l*(1.13-.29*v*v)) for v in (-1.,-.46,.13,.68,1.)]
                    if u<.3:
                        for p,q in zip(js,js[1:]):m.face((origin,q,p))
                    else:m.connect(js[0]-5,5,False)
            else:
                root=point(-.58,0,-.001,.8)
                tip=point(.52,0,.0004,.71)
                mid=point(.16,0,.003,1.28)
                up=point(-.04,-1,-.001,.91)
                down=point(-.04,1,-.001,.85)
                m.face((root,up,mid,down))
                m.face((mid,up,tip,down))


def _head(m):
    ink,silver,belly,rust=PALETTES[m.i]
    dark=(.008,.011,.009)
    lip=_mix(rust,belly,.53)
    m.bead((.397,0,-.035),(.015,.031,.009),dark,n=14)
    for s in (-1,1):
        # Fleshy upper and lower lips, narrowing to the two barbels.
        for j in (1,-1):
            pts=[(.411,.0,-.035+j*.008),(.409,.012*s,-.033+j*.008),
                 (.399,.026*s,-.033+j*.005),(.378,.037*s,-.032+j*.002)]
            m.thread(pts,[.006,.006,.005,.003],_tint(lip,1.02+.15*j))
        if m.close:
            m.thread([(.386,s*.031,-.033),(.372,s*.047,-.042),(.354,s*.053,-.056),
                      (.333,s*.052,-.059),(.315,s*.045,-.061)],
                     [.0027,.0024,.0019,.001,.00028],_mix(ink,rust,.55))
            m.thread([(.402,s*.022,-.033),(.397,s*.035,-.04),(.39,s*.041,-.053)],
                     [.0017,.0013,.00035],rust)
        # The gill opening is set slightly behind the curved bony plate.
        pts=[]
        for j in range(12):
            t=j/11
            a=s*(.655+t*1.94)
            b=.165+.065*sin(pi*t)**.73-.017*t
            pts.append(_skin(b,a,.0007))
        m.thread(pts,[.001+.002*sin(pi*i/11) for i in range(12)],_mix(ink,rust,.34))
        if m.close:
            m.thread([p+X*.005 for p in pts],[.001+.0027*sin(pi*i/11) for i in range(12)],_mix(silver,belly,.24))
            m.bead(_skin(.058,.932*s,.0006),(.006,.0025,.0036),_tint(ink,.35),n=8,rows=4)
        n=18 if m.close else 10
        rows=8 if m.close else 5
        at=_skin(.111,s*1.198,-.002)
        m.bead(at,(.023,.010,.022),_tint(ink,.28),2,n,rows)
        m.bead(at+Y*s*.004,(.019,.0094,.019),(.434,.323,.136),2,n,rows)
        m.bead(at+Y*s*.007+X*.001,(.0151,.008,.0151),dark,2,n,rows)
        m.bead(at+Y*s*.015+X*.004+Z*.006,(.0033,.0014,.0029),(.978,.98,.896),2,8,4)


def _fin(m,count,curve,shade,paired=False,flip=False,tail=False):
    # A corrugated web with alternating strong and soft rays. The root
    # remains flush with the body during the pectoral downstroke.
    n=7 if m.close else 4
    for j in range(count*2+1):
        t=j/(2*count)
        a,b,c=map(Vector,curve(t))
        c+=(c-b)*m.r.uniform(-.044,.043)
        tone=m.r.uniform(.81,1.13)*(.59 if j%2 else 1.25)
        # Strong leading rays and irregular pale web margins give the
        # thinner fins a different response to light than the scales.
        ray=_mix(shade,PALETTES[m.i][1],.44 if paired else .103)
        if j%2==0:
            ray=_mix(ray,PALETTES[m.i][2],.09+.134*abs(t-.5))
        for k in range(n):
            u=k/(n-1)
            p=a.lerp(b,u).lerp(b.lerp(c,u),u)
            p+=(Z if paired else Y)*(.0017*(-1)**j*sin(pi*u))
            col=_tint(ray,tone*(.68+.49*u-.21*u**5))
            col=_mix(col,PALETTES[m.i][1],.405*u**5)
            m.add(p,col,u if paired else -u if tail else 0.)
        if j:m.connect(len(m.v)-2*n,n,False,flip,1)


def _fins(m):
    ink,silver,belly,rust=PALETTES[m.i]
    dorsal=_mix(ink,silver,.18)
    def caudal(t):
        a=2*t-1
        return ((-.368+.011*a*a,0,.01+.042*a),
                (-.467,.007*sin(pi*t),.01+.083*a),
                (-.517-.081*abs(a)**1.32+.011*a**8,.005*sin(pi*a),.008+.126*a+.012*a*a))
    _fin(m,27 if m.close else 15,caudal,_mix(ink,rust,.318),tail=True)
    def back(t):
        h=.083*exp(-8.48*t)+.024*(1-t)+.011*sin(5.47*t-.31)
        x=.407-(.341+t*.297)
        z=_skin(.341+t*.297,0).z
        return ((x,0,z-.014),(x-.028,0,z+h*.68),(x-.064-.018*t,0,z+h-.013*t))
    _fin(m,19 if m.close else 12,back,dorsal)
    def anal(t):
        return ((-.149-.106*t,0,-.070+.032*t),
                (-.204-.08*t,0,-.111+.037*t),(-.262-.061*t,0,-.126+.068*t))
    _fin(m,9,anal,_mix(rust,ink,.26))
    for s in (1,-1):
        def pectoral(t):
            return (_skin(.232+.029*t,s*(1.64+.47*t),-.008),
                    (.132-.021*t,s*(.126-.018*t),-.038-.047*t),
                    (.017+.057*t-.038*sin(pi*t),s*(.173-.058*t),-.057-.063*t-.009*sin(pi*t)))
        def pelvic(t):
            return (_skin(.41+.071*t,s*(2.51+.31*t),-.017),
                    (-.064-.044*t,s*(.081-.038*t),-.127),
                    (-.127-.007*t,s*(.086-.046*t),-.151+.035*t))
        _fin(m,17 if m.close else 8,pectoral,_mix(rust,ink,.42),True,s<0)
        _fin(m,9 if m.close else 6,pelvic,_mix(rust,silver,.18),True,s<0)


def _swim(m):
    # Integrate a travelling wave in tangent angle, rather than sliding
    # vertex loops sideways. The spine then keeps its length at full flex.
    period=(56,13,11,17,14)[m.i]
    rest=np.array(m.v,dtype='d')
    flex=np.maximum(0.,m.flex)
    web=np.maximum(0.,-np.asarray(m.flex))
    station=NOSE-rest[:,0]
    s=np.linspace(-.06,1.08,321)
    ds=s[1]-s[0]
    tail=np.maximum(0.,s-.216)/.78
    poses=[]
    for step in range(period):
        u=step/period
        if m.close:
            t=(step-(BREACHES[0][0]-1)+period//2)%period-period//2
            air=exp(-(t/6.8)**4)
            effort=exp(-((t+8)/4.3)**2)+.72*exp(-((t-8)/4.4)**2)
            # The final thrust clears the surface. Phase then advances more
            # slowly through the aerial arc and quickens on re-entry.
            phase=tau*6*u-.81*sin(t*tau*3/period)
            strength=.88+.49*effort-.23*air
            upturn=air*(.52*cos(.397*t+.343)*tail**1.21-.105)
            dive=exp(-((t-6.8)/3.)**2)
            tuck=air+.31*effort+.57*dive
        else:
            phase=tau*u+m.i*1.97
            strength=1.08+.11*cos(phase*2)
            upturn=0.
            tuck=dive=0.
        wave=phase-s*tau*.98
        yaw=(.039+.637*tail**1.51)*strength*np.sin(wave)+.041*np.cos(phase+.7)
        pitch=upturn+.044*tail*np.cos(wave)
        tangent=np.stack((-np.cos(yaw)*np.cos(pitch),-np.sin(yaw)*np.cos(pitch),-np.sin(pitch)),axis=1)
        spine=np.vstack((np.zeros((1,3)),np.cumsum((tangent[1:]+tangent[:-1])*(ds*.5),axis=0)))
        def sample(attr):return np.interp(station,s,attr)
        coords=np.column_stack([sample(axis)-np.interp(NOSE,s,axis) for axis in spine.T])
        lateral=rest[:,1].copy()
        vertical=rest[:,2].copy()
        fan=.55+.45*sin(phase+.9)
        # The outer caudal rays trail the spine. At re-entry the exposed
        # fin twists before it follows the rest of the body underwater.
        ripple=.023*np.cos(phase+.94+vertical*3.6)
        lateral+=web**1.6*(ripple-.052*dive)
        vertical+=web**2.*(.008*np.sin(phase-.54)+.019*dive)
        lateral+=np.sign(lateral)*flex*(.023*fan-.029*tuck)
        vertical+=flex*(.019*cos(phase+.9)+.015*tuck)
        # Local cross-section remains normal to the spine. This also carries
        # the hard parts of the head and the individual rays of the fins.
        a,b=sample(yaw),sample(pitch)
        coords[:,0]-=lateral*np.sin(a)+vertical*np.cos(a)*np.sin(b)
        coords[:,1]+=lateral*np.cos(a)-vertical*np.sin(a)*np.sin(b)
        coords[:,2]+=vertical*np.cos(b)
        poses.append(coords)
    return poses+[poses[0]],period


def _materials():
    result=[]
    for label,roughness in (('鱼鳞',.237),('鱼鳍',.351),('鱼眼',.098)):
        name='游鱼 · '+label
        mat=bpy.data.materials.get(name)
        if mat is None:
            mat=bpy.data.materials.new(name)
            mat.use_nodes=True
            tree=mat.node_tree
            color=tree.nodes.new('ShaderNodeVertexColor')
            color.layer_name='鳞色'
            color.location=(-390,240)
            bs=tree.nodes.get('Principled BSDF')
            tree.links.new(color.outputs[0],bs.inputs['Base Color'])
            bs.inputs['Roughness'].default_value=roughness
            bs.inputs['IOR'].default_value=1.394
            bs.inputs['Coat Weight'].default_value=.27
            bs.inputs['Coat Roughness'].default_value=.17
            if label=='鱼鳞':
                bs.inputs['Metallic'].default_value=.17
            elif label=='鱼鳍':
                bs.inputs['Transmission Weight'].default_value=.11
        result.append(mat)
    return result


def _model(i,materials):
    m=_Mesh(i)
    _body(m)
    _head(m)
    _fins(m)
    ob=m.finish(('青鲤','青鲫','乌鲫','金鲫','银鲫')[i],materials)
    samples,period=_swim(m)
    loop_keys(ob,samples,period,'摆尾')
    return ob


def _leap(index,frame):
    apex,base,velocity,length,depth=BREACHES[index]
    t=(frame-apex)/24.
    r=abs(t)
    g=9.81
    # Ballistic flight between centre crossings. The submerged approach
    # and dive match position and velocity at both ends of the parabola.
    if r<.25:
        z=.5*g*(.25**2-r*r)
    else:
        duration=3.*depth/(g*.25)
        z=-depth*(1.-max(0.,1.-(r-.25)/duration)**3)
        z+=.026*sin(t*2.6)*_ease((r-.68)/.46)
    d=max(0.,r-.36)
    q=min(1.,d/.49)
    # Integral of eased burst velocity. Ease back into the current.
    travelled=min(r,.36)+.49*(q-.82*(q**3-.5*q**4))
    coast=max(0.,d-.49)
    travelled+=.18*2.16*(1.-exp(-coast/2.16))
    travelled*=1 if t>=0 else -1
    side=.084*sin(1.84*t)*_ease((r-.61)/.96)+.081*coast
    vx,vy=velocity
    result=Vector((base[0]+vx*travelled-side*vy,
                   base[1]+vy*travelled+side*vx,base[2]+z))
    if index==1 and frame<2128 and bpy.context.scene.get('willow_landing'):
        u=(frame-2017)/111.
        opening=Vector((-20.72+.242*u+.088*sin(tau*u),94.87+1.77*u+.024*cos(tau*u),result.z))
        return result.lerp(opening,_ease((2128-frame)/34.))
    return result


def _pose(path,frame,roll,span=.1):
    p=path(frame)
    v=path(frame+span)-path(frame-span)
    pitch=atan2(v.z,sqrt(v.x**2+v.y**2))
    yaw=atan2(v.y,v.x)
    q=Quaternion(Z,yaw)@Quaternion(Y,-pitch)@Quaternion(X,roll)
    return p,q


def _key(ob,frames,action):
    ob.rotation_mode='QUATERNION'
    last=None
    for f in frames:
        p,q=action(f)
        if last is not None and q.dot(last)<0:q=-q
        ob.location,ob.rotation_quaternion=p,q
        ob.keyframe_insert('location',frame=f)
        ob.keyframe_insert('rotation_quaternion',frame=f)
        last=q
    ad=ob.animation_data
    for c in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
        for k in c.keyframe_points:k.interpolation='LINEAR'


def _jump(ob,i):
    apex,base,velocity,length,depth=BREACHES[i]
    ob.scale=(length,)*3
    def act(f):
        t=f-apex
        roll=(-.637 if i==0 else -.064)*exp(-(t/6.7)**2)+.149*sin(.43*t)*exp(-(t/10.)**2)+.046*cos(f*.48)
        return _pose(lambda x:_leap(i,x),f,roll,.1+2.5*_ease((abs(t)-10.)/11.))
    _key(ob,sorted(set(range(apex-158,apex+162,3))|set(range(apex-46,apex+47))),act)


# Local along-stream offset, cross-stream offset, immersion, length, morph.
CREEK=(
    (-.945, .302,.157,.227,1),
    (-.526, .446,.230,.285,3),
    ( .224, .686,.164,.254,2),
    ( .817, .332,.127,.198,4),
    ( .890,-.027,.171,.251,1),
    ( .217,-.332,.239,.314,3),
    (-.182,-.267,.128,.188,4),
    (-.771,-.429,.171,.238,2),
)
POOL=(
    (-1.087,.805,.212,.309,4),(-.524,.661,.168,.266,2),(.372,.69,.221,.324,1),
    (1.252,.324,.241,.279,2),(.762,-.536,.176,.267,3),(-.451,-.532,.22,.342,4)
)


def _school(ob,origin,forward,peak,layout,index,breach):
    x,y,z,length,model=layout[index]
    if breach and layout is POOL and bpy.context.scene.get('willow_landing'):
        # The low ledge on the east of the island reaches under the water.
        # The pod splits around it, leaving the jumping fish a channel.
        dx,dy={0:(1.13,1.265),1:(1.54,1.17),5:(.201,0.)}.get(index,(0.,0.))
        origin=origin+Vector((dx,dy,0))
    deep=(1.,.88,1.07,1.02,.77)[model]
    ob.scale=(length,length*(.53+.47*deep),length*deep)
    right=Vector((-forward.y,forward.x,0))
    phi=2.39996*index+.77*model
    speed=.21+.14*sin(.547+phi)**2
    def flow(f):
        t=(f-peak)/24.
        d=.61*t+.39*2.13*np.tanh(t/2.13)
        u=x+speed*d+.065*sin(t*1.32+phi)
        v=y+.072*sin(1.56*t+phi)+.052*cos(1.94*t-phi)
        w=z+.021*sin(2.09*t+phi)
        if breach:
            # Nearby fish peel away from the launch first. On diving back in
            # the carp startles the fish nearest the arrival ring.
            s=t+.212-.41*max(.0,min(1.,.5+x))
            shock=_ease(s/.48)*(1.-_ease((s-.52)/1.32))
            alarm=exp(-.94*y*y-.39*x*x)
            turn=shock*alarm
            u+=.164*turn+.109*alarm*_ease((s-.52)/.89)
            v+=.227*turn*(1 if y>0 else -1)
            w+=.066*turn
        return origin+forward*u+right*v-Z*w
    def action(f):
        roll=.089*sin(.41*f+phi)+.051*sin(.23*f+1.4*phi)
        return _pose(flow,f,roll,3.6)
    _key(ob,range(peak-175,peak+176,2),action)


def build():
    materials=_materials()
    fish=[_model(i,materials) for i in range(5)]
    placed=[]
    def use(i,name):
        proto=fish[i]
        if proto in placed:
            ob=bpy.data.objects.new(name,proto.data)
            bpy.context.scene.collection.objects.link(ob)
        else:
            ob=proto
            ob.name=name
        placed.append(ob)
        return ob
    for i,(name,school) in enumerate((('武陵溪',CREEK),('美池',POOL))):
        _jump(use(0,name+' · 跃鲤'),i)
        apex,base,(vx,vy),length,depth=BREACHES[i]
        forward=Vector((vx,vy,0)).normalized()
        for j,row in enumerate(school):
            _school(use(row[-1],name+' · 鱼群'),Vector(base),forward,apex,school,j,True)
    # Subtle movement beneath the blossom reflections and the empty stream.
    for name,peak,centre,direction in (
        ('随花',721,(-2.45,-6.84,.0),(-.42,.92,.0)),
        ('向晚',5803,(3.46,13.29,.0),(.24,-.98,.0))):
        for j,row in enumerate(POOL[1:5]):
            _school(use(row[-1],name+' · 游鱼'),Vector(centre),Vector(direction).normalized(),
                    peak,POOL[1:5],j,False)
    return placed

"""Riding backwards on the buffalo with a bamboo flute. Dimensions in the existing actor's rig.

The flute, its tone holes and both hand poses share a coordinate frame.
X runs down the bore, Y points back, Z is the upper face of the bamboo.
The head carries the pipe. Each sleeve is solved back from a wrist on it.
"""
from math import cos, sin, pi, tau, exp, sqrt
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector as V
from mathutils.kdtree import KDTree

import cast
import pasture

_START, _END, _PERIOD = 1590, 2017, 440
_SCALE = cast.HEIGHTS['child']/1.72
# Absolute film frames and number of closed tone holes. The two phrases
# use D G A G E D / D E G A G E, with an audible breath in between.
_PITCHES = ((1871,6),(1883,3),(1894,2),(1911,3),(1923,5),(1937,6),
            (1970,6),(1978,5),(1985,3),(1992,2),(1999,3),(2008,5))
_FACE_STEPS = 88
_HOLES = (.183,.212,.240,.286,.315,.345)
_SPAN = (-.064,.420)
_RADIUS = .01365
_Z = cast.Z


def _ease(t):
    t=min(1.,max(0.,t))
    return t*t*(3.-2.*t)


def _pulse(f,at,width):
    return exp(-((f-at)/width)**2)


def _frame(index):
    # Metal and Blender sample the same absolute key cycles from frame 1.
    origin=_START-5
    return origin + (index+1-origin)%_PERIOD


def _cycle(obj,count,at,label):
    def keys():
        first=at(_frame(0))
        yield first
        for i in range(1,count):
            yield at(_frame(_PERIOD*i/count))
        yield first
    cast.loop_keys(obj,keys(),_PERIOD,label)


def _breath(f):
    first=_ease((f-1865.)/6.)*(1.-_ease((f-1945.)/5.))
    second=_ease((f-1964.)/6.)*(1.-_ease((f-2012.)/5.))
    inhale=_pulse(f,1866.,3.68)+_pulse(f,1963.,4.8)
    return first+second,inhale


def _mood(f,petal):
    puff,breath=_breath(f)
    blink=.666*sum(_pulse(f,c,2.51) for c in (1631.,1746.,1831.,1896.,1951.,1996.))
    w={'jawOpen':(.010+.014*puff+.041*breath) if petal else (.022+.018*puff+.055*breath),
       'mouthPucker':(.373+.261*puff if petal else .203+.192*puff)+.031*cos(.42*(f-1873)),
       'mouthFunnel':.118+.054*puff, 'browInnerUp':.056+.091*breath}
    for tag in ('Left','Right'):
        w['eyeBlink'+tag]=blink
        w['mouthSmile'+tag]=(.22 if petal else .137)*(1.-puff)*(1.-.85*breath)
        w['eyeSquint'+tag]=.066*puff
        w['cheekSquint'+tag]=.156*puff
        w['eyeLookDown'+tag]=(.174+.136*sin((f-1881)*.097))*(1.-blink)
        w[('eyeLookOut' if tag=='Left' else 'eyeLookIn')+tag]=(.129+.043*cos(.182*f))*(1.-blink)
    return w


def _portrait(head,petal):
    if petal:
        import petal_cast
        head.scale=(1.257,)*3
        head.location=(0.,-.012,.159*1.257)
        face=petal_cast.Portrait('child')
        face.smile=.137
        surface=face.relief
        def purse(x,z):
            r=(x/.025)**2+((z+.079)/.013)**2
            return surface(x,z)+.005*np.exp(-r)
        face.relief=purse
        base=petal_cast.Sculpt()
        face.base(base)
        face.hairdo(base,False,2)
        base.finish('牧童 · 双髻',head)
        opening=face.perform(_mood(_frame(0),True))
        obj=opening.finish('牧童 · 气息',head)
        _cycle(obj,_FACE_STEPS,lambda f: face.perform(_mood(f,True),True).vertices(),'牧童 · 眼唇')
        # The lips are the final strip in the portrait mesh. Track
        # both central points on the lower vermilion border.
        return _track(obj,_FACE_STEPS,(-10*36+17,-10*36+18))
    head.scale=(1.235,)*3
    head.location=(0.,0.,.244*1.235-.032)
    cast.face('child',head)
    obj=next(o for o in head.children if o.name.startswith('面容 · '))
    obj.data=obj.data.copy()
    obj.name=obj.data.name='面容 · 小牧童'
    base=np.empty((len(obj.data.vertices),3),dtype='f')
    obj.data.vertices.foreach_get('co',base.ravel())
    units=cast.expressions()
    n=len(units['jawOpen'])
    # Interpolate the fitted face channels on additional cheek samples
    # and the little fibres of the lids. Do not touch shared village heads.
    tree=KDTree(n)
    for j,p in enumerate(base[:n]):
        tree.insert(p,j)
    tree.balance()
    links=np.array([[(j,d) for _,j,d in tree.find_n(p,4)] for p in base[n:]])
    ids=links[:,:,0].astype('i')
    weights=1./np.square(.00028+links[:,:,1])
    weights/=weights.sum(axis=1,keepdims=True)
    def posed(f):
        delta=np.zeros_like(base[:n])
        for key,w in _mood(f,False).items():
            delta+=units[key]*w
        out=base.copy()
        out[:n]+=delta
        out[n:]+=(delta[ids]*weights[:,:,None]).sum(axis=1)
        return out
    _cycle(obj,_FACE_STEPS,posed,'牧童 · 眼唇')
    return _track(obj,_FACE_STEPS,(495,))


def _track(obj,count,ids):
    # Use the interpolated performance, not an independent mouth cue.
    def centre(key):
        return sum((key.data[i].co for i in ids),V())/len(ids)
    positions=[centre(key) for key in obj.data.shape_keys.key_blocks]
    def anchor(f):
        u=((f-1)%_PERIOD)*count/_PERIOD
        i=int(u)
        return positions[i].lerp(positions[i+1],u-i)
    return anchor


def _size(x):
    return _RADIUS-.0017*x+.00042*cos(17*x+.1)+.00012*sin(42*x)


def _pipe(parent,petal):
    """A continuous wall returning down all seven bevelled openings."""
    p=cast.Parts()
    def material(name,real,bright,rough=.57):
        return cast.material(name,bright if petal else real,surface='wood',rough=rough)
    reed=material('竹节 · 笛管',(.495,.251,.058),(.927,.449,.061),.43)
    edge=material('竹节 · 蜜黄',(.628,.372,.113),(1.,.732,.245))
    heart=material('竹节 · 管腔',(.074,.034,.013),(.211,.072,.024))
    thread=material('绢带 · 束笛',(.139,.033,.019),(.62,.029,.015))
    cord=material('麻布 · 麻丝',(.453,.235,.077),(.952,.712,.107))
    n=38
    def cross(x,a,offset=0):
        r=_size(x)+offset
        return V((x,-sin(a)*r,cos(a)*r))
    def seam(x):
        return -.37*_ease((.126-x)/.091)
    def ring(x,offset=0):
        return [cross(x,a+seam(x),offset) for a in cast.angles(n)]
    # Between openings the seam closes. Two ruled skins meet at each
    # throat, so a lifted finger uncovers a real bore and a pared rim.
    last=_SPAN[0]
    for i,x in enumerate((0.,*_HOLES)):
        rx=.0097 if not i else .0051
        half=.583 if not i else .385
        at=-.37 if not i else .0
        for mat,depth in ((reed,0.),(heart,-.0031)):
            def loop(pos,angle):
                return [cross(pos,seam(pos)+angle+(tau-2*angle)*j/n,depth) for j in range(n+1)]
            skin=[loop(z,0.) for z in np.linspace(last,x-rx,max(2,int((x-rx-last)/.032)+1))[:-1]]
            for a in np.linspace(-pi*.5,pi*.5,13):
                skin.append(loop(x+rx*sin(a),half*cos(a)))
            if i==len(_HOLES):
                skin.extend(loop(z,0.) for z in (.374,.397,_SPAN[1]))
            p.patch(mat,skin if not depth else skin[::-1])
        rim=[]
        for width,bias in ((1.,0.),(.93,.00036),(.837,-.00014),(.823,-.00284),(1.,-.0031)):
            rim.append([cross(x+rx*cos(a)*width,at+half*sin(a)*width,bias) for a in cast.angles(24)])
        p.patch(edge,rim[:3][::-1],True)
        p.patch(heart,rim[2:][::-1],True)
        last=x+rx
    # A closed node at the short end. Wind a fine cord over the two
    # shoulders of the bamboo, with a single contrasting turn.
    for j,end in enumerate(_SPAN):
        sign=1 if not j else -1
        rows=[ring(end),ring(end-.00043*sign,-.0007),ring(end-.00032*sign,-.0028),
              ring(end,-.0031)]
        p.patch(edge,rows if j else rows[::-1],True)
        centre=end+.014*sign
        p.patch(thread,[ring(centre+b,r) for b,r in (
            (-.0091,-.00024),(-.0082,.00068),(.0082,.00068),(.0091,-.00024))],True)
        curve=[cross(centre+.00148*(s/24.-5.5),s*tau/24.,.00096) for s in range(265)]
        p.tube(thread,curve,.00074,5)
        for b in (-.0064,.0064):
            rows=ring(centre+b,.00132)
            p.tube(cord,rows+rows[:1],.00053,6)
    p.tube(heart,[(x,0,0) for x in (-.037,-.025)],.0114,n)
    for c in (.104,.383):
        p.patch(edge,[ring(c+b,r) for b,r in ((-.007,-.0002),(-.002,.00084),(-.0004,.0011),
                (.001,.0008),(.003,.00044),(.007,-.0002))],True)
    obj=p.finish('牧童 · 六孔横笛',parent)
    import bmesh
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000001)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def _ramp(u):
    u=np.clip(u,0,1)
    return u*u*(3.-2.*u)


def _lift(f,hole):
    """The two-frame pose grid reaches each new fingering by its note."""
    value=0.
    for (_,count),(later,closed) in zip(_PITCHES,_PITCHES[1:]):
        prev=float(hole>=count)
        nxt=float(hole>=closed)
        lead=(later-1)%2+(.31 if hole==3 else .0)
        value+=(nxt-prev)*_ease((f-later+2.32+lead)/2.32)
    return value*(1.-_ease((f-2015)/5.))


def _hand(side):
    """Bend the four finger rays of the fitted open hand around the pipe.

    Thumb lies along the back of the bamboo. The other digits keep the
    pad, nail and skin relief of the original mesh in moving tangent planes.
    All finger lengths are expressed in the glove mesh's local millimetres.
    """
    distal=side>0
    digits=(3,4,5) if distal else (0,1,2)
    u0=323. if distal else 220.
    x,y,z=cast.hand_meshes()['open'].T*1000.
    x=np.maximum(-43.,x)
    rest=np.column_stack((u0-y,side*(107.-.58*x-.815*z),-58.+.815*x-.58*z))
    wrist=V((u0*.001,side*.107,-.058))
    thumb=_ramp((y+.62*z-45.)/14.)*_ramp((116.-x)/10.)
    rest+=thumb[:,None]*_ramp((x-42.)/57.)[:,None]*np.array([26.,-side*9.,-14.93])
    # Root, first and second joints, fingertip, axial offsets in the
    # outstretched mesh. Parameterise each finger separately.
    joints=[((91.,113.,138.,164.),(27.,34.5,39.,41.),(7.,10.,16.,22.)),
            ((94.,118.,145.,176.),(7.,9.,9.,10.),(4.,8.,14.,22.)),
            ((91.,114.,138.,164.),(-11.,-12.,-14.,-16.),(5.,7.,17.,26.)),
            ((85.,103.,117.,132.),(-28.,-32.,-35.,-36.),(8.,13.,19.,28.))]
    lines=np.stack([np.interp(x,k,r) for k,r,h in joints])
    width=2.6+5.7*_ramp((108.-x)/22.)
    basis=-((lines-y)/width)**2
    blend=np.exp(basis-basis.max(axis=0,keepdims=True))
    blend/=blend.sum(axis=0,keepdims=True)
    blend*=(_ramp((x-82.)/25.)*(1.-thumb))[None,:]
    grip=rest.copy()
    hinges=[]
    for j,(kx,ky,kz) in enumerate(joints):
        t=np.clip((x-kx[0])/(kx[-1]-kx[0]),0.,1.)
        finger=_HOLES[digits[j]]*1000. if j<3 else (373. if distal else 264.)
        y0=107.-.58*kx[0]-.815*kz[0]
        z0=-58.+.815*kx[0]-.58*kz[0]
        h=(1.-t)[:,None]
        g=t[:,None]
        # Bow the proximal phalanx gently above the tube. The last joint
        # turns inward towards the tone hole, the little finger stays free.
        a=np.array([u0-ky[0],y0,z0])
        b=a+np.array([0.,-15.,27.])
        c=np.array([finger,(18.,22.,22.,27.)[j],(29.,34.,25.,32.)[j]])
        d=np.array([finger,14.,17.] if j==3 else [finger,-6.,14.])
        point=h**3*a+3*h*h*g*b+3*h*g*g*c+g**3*d
        tangent=h*h*(b-a)+2*h*g*(c-b)+g*g*(d-c)
        dy,dz=tangent[:,1],tangent[:,2]
        length=np.hypot(dy,dz)
        deep=z-np.interp(x,kx,kz)
        point[:,0]-=y-lines[j]
        point[:,1]-=deep*dz/length
        point[:,2]+=deep*dy/length
        point[:,1]*=side
        if j<3:
            ids=(blend[j]>.94)&(t>.60)
            # Seat the fleshy pad on both sides of the opening.
            point[:,1]+=side*(-3.,0.,-3.)[j]*_ramp((t-.35)/.5)
            radius=1000.*_size(finger*.001)
            fit=np.sqrt(np.maximum(0.,radius**2-point[ids,1]**2))-point[ids,2]
            fall=_ramp((t-.43)/.44)
            point[:,2]+=fall*(max(fit)-2.7)
            norm=np.maximum(.001,np.hypot(point[:,1],point[:,2]))
            delta=radius-1.1-norm
            point[:,1:]*=(1+fall*.5*(delta+np.sqrt(delta*delta+1.0))/norm)[:,None]
            hinges.append((digits[j],side*y0,z0,blend[j]*_ramp(t*3.4)))
        grip+=blend[j,:,None]*(point-rest)
    def pose(f):
        result=grip.copy()
        for hole,y0,z0,weight in hinges:
            angle=-side*_lift(f,hole)*(.343 if hole==4 else .376)
            a,b=grip[:,1]-y0,grip[:,2]-z0
            result[:,1]+=weight*(a*(cos(angle)-1.)-b*sin(angle))
            result[:,2]+=weight*(a*sin(angle)+b*(cos(angle)-1.))
        return result*.001
    return wrist,pose


def _play(f,lip,petal):
    t=(f-1871.)/24.
    phase,go=pasture._phase(f)
    puff,breath=_breath(f)
    # The seat follows the buffalo. The trunk absorbs the low-frequency
    # roll and the head stays steadier than the withers below it.
    walk=go*sin(phase-.68)
    nod=go*cos(2.*phase-.47)
    hip=V((.005*walk,0.,.122+.0022*nod))
    rest=1.-_ease((f-1844.)/25.)
    release=_ease((f-1947.)/8.)*(1.-_ease((f-1960.)/9.))+.45*_ease((f-2014.)/5.)
    spine=Euler((.038+.017*sin(2.18*t)-.022*nod+.024*rest,
                 .024*walk+.009*sin(2.42*t),
                 -.089+.025*sin(1.98*t-.35)+.013*go*cos(phase-.23))).to_matrix()
    neck=hip+spine @ (_Z*.553)+_Z*(.009*breath+.0021*puff)
    angles=Euler((.047+.037*sin(3.81*t-.89)-.077*breath-.027*release-.011*nod,
                  .015+.021*sin(3.26*t+.72)+.034*walk,
                  -.72+.054*sin(2.43*t-1.)+.059*release+.125*rest+.026*walk))
    rot=angles.to_matrix()
    mouth=neck+rot @ lip(f)
    tilt=.145+.05*breath+.072*release-.034*puff+.017*cos(4.87*t)+.017*nod
    yaw=(-.116 if petal else -.168)+.011*sin(t*4.)
    tube=rot @ Euler((.0,tilt,yaw)).to_matrix()
    separate=.143*rest+.040*release+.011*(1.-puff)
    at=mouth-tube @ V((0.,(.0124 if petal else .01172)+.471*separate,.00724+separate))
    return hip,spine,neck,angles,at,tube


def _elbow(shoulder,wrist,side):
    span=wrist-shoulder
    reach=span.length
    axis=span.normalized()
    centre=shoulder+axis*((.303**2-.26**2+reach**2)/(2*reach))
    across=V((side*.69,-.54 if side<0 else .07,-.94))
    across=(across-axis*axis.dot(across)).normalized()
    return centre+across*sqrt(max(.003,.303**2-(centre-shoulder).length_squared))


def _body(cloth,wrist,lip,f,petal):
    hip,spine,_,_,at,tube=_play(f,lip,petal)
    p=cast.Parts()
    for side in (-1,1):
        shoulder=hip+spine @ V((.182*side,0.,.402))
        target=at+tube @ wrist[side]
        elbow=_elbow(shoulder,target,side)
        start=len(p.v)
        cast.sleeve(p,cloth[0],cloth[1],shoulder,elbow,target,pose='flute')
        # The palm turns toward the pipe. Rotate the rolled lining,
        # its narrow welt and the outside together about the wrist.
        axis=(target-elbow).normalized()
        fingers=tube @ V((0,-side*.58,.815))
        rotation=axis.rotation_difference(fingers)
        zero=Matrix.Identity(3).to_quaternion()
        data=np.asarray(p.v[start:])
        for j in range(23,32):
            t=(j-22)/9
            rows=slice(j*32,(j+1)*32 if j<31 else None)
            pivot=target-axis*(.046-.04*t)
            orientation=zero.slerp(rotation,.78*_ease(t)).to_matrix()
            data[rows]=np.array(pivot)+(data[rows]-pivot) @ np.array(orientation).T
        p.v[start:]=data
    return p


def _belt(torso,mat):
    """A pair of short handwoven tails free to sway below the sash knot."""
    def cloth(f):
        a=(f-1871)/24.
        phase,go=pasture._phase(f)
        p=cast.Parts()
        for k in (0,1):
            rows=[]
            for j in range(14):
                t=j/13
                turn=sin(3.8*a+.96*k-1.28*t)+.65*go*sin(phase-1.9*t)
                cross=cos(5.4*a-2.21*t+k)
                q=.23*cross+.65*k*t+.38*sin(3.1*t+a)
                x=.083-.09*k*t-.072*t*t+.036*t*t*turn
                y=-.168-.126*t-.023*t*cross
                z=.119-t*(.150+.024*k)+.014*turn*t*t+.017*go*t*sin(2*phase-1.74*t)
                rows.append([(x+u*cos(q),y+u*sin(q)-.0011*cos(u*147.),z+.16*u) for u in (-.012,-.009,0,.009,.012)])
            p.patch(mat,rows)
        return p
    obj=cloth(_frame(0)).finish('牧童 · 腰绦',torso)
    _cycle(obj,110,lambda f: cloth(f).v,'牧童 · 衣带临风')


def _ribbons(head,petal):
    """Wind catches just the cut ends of the two hair ties."""
    silk=cast.material('绢 · 牧童发带',(.978,.14,.058) if petal else (.274,.037,.018))
    fine=cast.material('绢 · 牧童发缘',(1.,.37,.081) if petal else (.429,.095,.023))
    def at(f):
        p=cast.Parts()
        for side in (-1,1):
            tilt=Matrix.Rotation(.138,3,'Y') @ Matrix.Rotation(-.197,3,'X')
            if petal:
                pivot=V((side*.161,.006,.116))
            else:
                bun=V((side*.061,-.018,-.014))
                pivot=bun+tilt @ V((side*.015,-.005,-.016))
                p.tube(silk,[bun+tilt @ V((.0164*cos(t),.0178*sin(t),-.0163+.001*sin(t*2))) for t in (*cast.angles(32),0.)],.0028,7)
                p.ball(silk,pivot,(.0041,.0064,.0045),10)
            for j in range(2):
                rows=[]
                for k in range(14):
                    u=k/13.
                    t=(f-1871)/24.
                    beat,go=pasture._phase(f)
                    wind=sin(t*4.8-1.94*u+.13*j-.38*side)+.34*cos(7.6*t-u)
                    wind+=.617*go*sin(2*beat-1.11*u+.41*side)
                    pos=pivot+V((side*(.007*sin(2.4*u)+u*(.012+.014*j))+.006*u*u*wind,
                                 u*(.026-.016*j)+.0096*u*u*wind,
                                 -u*(.073-.022*j)+.006*u*u*wind+.005*sin(4*u)))
                    phase=1.46*u+j-.47*wind
                    width=V((cos(phase),sin(phase),.11*sin(3*u)))
                    normal=V((-sin(phase),cos(phase),.24))
                    r=(.008 if petal else .005)*(.89+.11*sin(4.*u))
                    rows.append([pos+width*(r*w)+normal*(.0015*w*w) for w in (-1.,-.86,0.,.86,1.)])
                p.patch(silk,[row[1:-1] for row in rows])
                p.patch(fine,[row[:2] for row in rows])
                p.patch(fine,[row[-2:] for row in rows])
        return p
    obj=at(_frame(0)).finish('牧童 · 双髻绦带',head)
    _cycle(obj,110,lambda f: at(f).v,'牧童 · 发绦')


# The saddle profile is in metres in the rider's coordinate frame. The hip,
# outer thigh, knee and shin follow the actual cross-section of the two oxen.
_CROOK = np.array([
    (.035, .009, .056,.069),(.061, .004, .055,.068),
    (.083,-.008, .053,.066),(.113,-.020, .047,.064),
    (.148,-.035, .036,.063),(.183,-.053, .020,.063),
    (.216,-.073,-.001,.061),(.242,-.092,-.029,.060),
    (.262,-.105,-.057,.061),(.279,-.114,-.087,.062),
    (.288,-.117,-.107,.061),(.296,-.116,-.127,.059),
    (.306,-.111,-.149,.061),(.317,-.104,-.170,.065),
    (.327,-.098,-.189,.062),(.333,-.092,-.202,.054),
    (.341,-.086,-.223,.055),(.350,-.078,-.244,.051),
    (.358,-.071,-.264,.048),(.365,-.063,-.287,.043),
    (.371,-.057,-.309,.036),(.375,-.051,-.331,.034),
    (.379,-.046,-.354,.031)])


def _leg(side,petal,cloth):
    p=cast.Parts()
    trim=cloth[1]
    lower=cast.material('靛染',(.042,.078,.091))
    sock=cast.material('行縢',(.32,.251,.177))
    straw=cast.material('履 · 草绳',(.204,.107,.037))
    dark=cast.material('鞋底',(.047,.026,.015),surface='wood')
    pts=_CROOK.copy()
    if petal:
        pts[:,0]+=.019*_ramp((pts[:,0]-.050)/.225)
        pts[:,2]+=.004*_ramp((.29-pts[:,0])/.17)
    # Compression under the seat, then breathing room for the calf.
    u=np.arange(len(pts))
    pts[:,2]+=(.0005+.0019*(side>0))*np.exp(-(u/2.4)**2)
    pts[:,2]-=.0092*np.exp(-((u-4.7)/2.76)**2)
    pts[:,0]-=.0096*np.exp(-((u-6.32)/2.08)**2)
    pts[:,0]+=(.002+(side>0)*.009+.002*petal)*np.exp(-((u-13.2)/2.8)**2)
    pts[:,1]+=.009*side*_ramp((pts[:,0]-.112)/.217)
    pts[:,0]*=side
    # Further stations soften the knee. The calf narrows gradually
    # below its gathered hem, so the binding never cuts into the linen.
    samples=np.arange(2*len(pts)-1)*.5
    i=np.minimum(samples.astype(int),len(pts)-2)
    u=(samples-i)[:,None]
    a,b,c,d=pts[np.maximum(i-1,0)],pts[i],pts[i+1],pts[np.minimum(i+2,len(pts)-1)]
    pts=b+.5*u*(c-a+u*(2*a-5*b+4*c-d+u*(3*(b-c)+d-a)))
    centres=[V(pos[:3]) for pos in pts]
    rows=[]
    n=32
    normal=cast.Y.copy()
    for j,(_,_,_,r) in enumerate(pts):
        c=centres[j]
        station=samples[j]
        along=(centres[min(j+3,len(pts)-1)]-centres[max(0,j-3)]).normalized()
        normal=(normal-along*normal.dot(along)).normalized()
        across=along.cross(normal)
        ring=[]
        for a in cast.angles(n):
            radial=normal*cos(a)+across*sin(a)
            fold=(.0037 if station<16 else .0018)*(sin(7*a+.23*station)+.50*cos(9*a-.38*station))
            fold+=.0038*cos(3*a+.90*station+side)*exp(-((station-12.)/3.7)**2)
            crease=exp(-((station-12.34)/2.4)**2)*(.73+.27*radial.y)
            wave=2.56*station+2.18*cos(a+.8*side)+.81*sin(3*a)
            fold+=(.0048 if not petal else .0027)*crease*sin(wave)
            fold+=.0033*exp(-((station-9.4)/2.12)**2)*max(0.,-radial.y)
            fold+=.0034*exp(-((station-14.39)/.54)**2)
            ring.append(c+radial*(r+fold))
        rows.append(ring)
    # A single sheet changes dye at the wrapping line. The hem of the
    # trousers and the first fold of linen share this very same seam.
    p.patch(lower,rows,True,True)
    p.m.append(sock)
    p.idx[30*n:(len(rows)-1)*n]=[1]*((len(rows)-31)*n)
    p.idx[-1]=1
    c=centres[30]
    welt=[v+(v-c).normalized()*.0009 for v in rows[30]]
    p.tube(sock,[*welt,welt[0]],.00227,6)
    for k in (-1,1):
        path=[]
        for j in range(76):
            u=j/75
            w=2*(15.12+6.81*u)
            i=int(w)
            b=(k*j+9)%n
            q=centres[i].lerp(centres[i+1],w-i)
            pt=rows[i][b].lerp(rows[i+1][b],w-i)
            path.append(pt+(pt-q).normalized()*.0011)
        p.tube(trim,path,.00177,5)
    ankle=centres[-1]
    shoe_start=len(p.v)
    roll=Euler((.361-.024*side,.023*side,.285*side)).to_matrix()
    q=ankle+roll @ V((0.,-.034,-.028))
    p.ball(dark,q-roll @ _Z*.013,(.039,.094,.016),20,roll)
    p.ball(trim,q+roll @ _Z*.008,(.0385,.091,.031),20,roll)
    for z in (-.010,-.006):
        p.tube(straw,[q+roll @ V((.0381*cos(t),.092*sin(t),z))
                      for t in (*cast.angles(40),0.)],.00183,6)
    # Two crossed laces on the instep tuck into the stitched sole.
    for k in (-1,1):
        path=[q+roll @ V((.0374*cos(t),-.035+.019*k*cos(t),.006+.030*sin(t)))
              for t in np.linspace(-.21,pi+.22,17)]
        p.tube(straw,path,.00264,6)
    base=np.asarray(p.v)
    p.v=(base/_SCALE).tolist()
    knee=np.array(centres[20])
    foot=np.array(ankle)
    weight=_ramp((-.049-base[:,2])/.155)
    def at(f):
        phase,push=pasture._phase(f)
        a=phase-.94+side*pi*.5
        swing=push*(.135*sin(a)+.052*sin(2*a-.18))+.032*sin(.188*f+side)
        bend=side*(.034+.019*push*cos(a-.27))
        wave=Euler((swing,-bend,.045*push*cos(a))).to_matrix()
        kick=Euler((.69*swing+.047*sin(.216*f-.82*side),.032*side*cos(a),0.)).to_matrix()
        v=base.copy()
        v[shoe_start:]=(v[shoe_start:]-foot) @ np.array(kick).T+foot
        v+=((v-knee) @ np.array(wave).T-(v-knee))*weight[:,None]
        return v/_SCALE
    return p,at


def _riding_hem(parent,cloth,petal):
    robe,trim,_,_=cloth
    p=cast.Parts()
    # Ease the lower edge over both thighs before turning it back beside
    # the knees. The two sides flare independently with each hoof fall.
    n=84
    ts=np.array(cast.angles(n))
    side=np.sin(ts)
    front=np.cos(ts)
    width=np.abs(side)
    controls=_CROOK[:10].copy()
    if petal:
        controls[:,0]+=.019*_ramp((controls[:,0]-.050)/.225)
        controls[:,2]+=.004
    def ring(u):
        x=side*(.131+.139*u+.016*sin(pi*u))
        y=-front*(.098+.087*u)-.072*width**2*u-.018*u
        wave=.0037*np.sin(12*ts+1.44*u)+.0024*np.sin(19*ts-3.31*u)
        x+=wave*side*u
        y-=wave*front*u
        z=.120-.120*(1.-(1.-u)**1.25)-.031*x*x-.008*front*u
        z+=.0081*u*np.sin(5*ts+.846*u)+.0062*np.sin(3*ts)*u
        z+=u*((.036+.006*petal)*np.maximum(0.,-front)**12+(.003+.007*petal)*np.maximum(0.,front)**5-.037*width**4)
        # Draw in the loose front lap and the pleat under the spine.
        # Leave the corresponding side folds free to lift at each step.
        seat=np.maximum(0.,-front)**4
        lap=np.maximum(0.,front)**4
        z-=u*u*((.012+.006*petal)*seat*np.exp(-((side-.057)/.34)**2)
                +(.013+.008*petal)*lap*np.exp(-((side-.107)/.29)**2)
                -.0036*lap*np.exp(-((side+.076)/.174)**2))
        for cx,cy,cz,r in controls:
            d=(np.abs(x)-cx)**2+(y-cy-.009*side)**2
            # A smooth envelope over the curved thigh rather than a
            # horizontal bell. The shallow overhang gives the cloth weight.
            drape=cz+r+.015-d/(r*1.68)
            z=.5*(drape+z+np.sqrt((drape-z)**2+.000041))
        z+=.0017+.0031*np.sin(17*ts+2.1*u)*np.sin(pi*u)
        z+=.0038*np.sin(10*ts+1.49*u)+.0024*np.cos(8*ts-2.7*u)
        return np.column_stack((x,y,z))
    rows=[ring(t) for t in np.linspace(0.,1.,17)]
    # Spread a single grab of cloth into the neighbouring pleats.
    rows=[.57*row+.215*(np.roll(row,1,axis=0)+np.roll(row,-1,axis=0)) for row in rows]
    p.patch(robe,rows[::-1],True)
    # The rolled binding stands proud of the cloth by a few millimetres.
    ledge=np.column_stack((side,-front,.18+width**4))
    p.patch(trim,[a+ledge*b for a,b in (
        (rows[-1],-.0039),(rows[-1],.0014),(rows[-2],.0017),
        (rows[-3],.0014),(rows[-3],-.0003))],True)
    piping=cast.material('衣缘 · 牧童',(.233,.146,.071))
    line=rows[-3]+.0027*ledge
    p.tube(piping,[*line,line[0]],.00127,5)
    base=np.asarray(p.v)
    p.v=(base/_SCALE).tolist()
    ob=p.finish('牧童 · 骑裾',parent)
    x,y,z=base.T
    free=np.clip((.108-z)/.112,0.,1.)*_ramp((np.hypot(x,y)-.108)/.094)
    free*=.26+.74*_ramp((np.abs(x)-.027)/.092)
    def at(f):
        phase,walk=pasture._phase(f)
        beat=walk*np.sin(phase-2.*y)
        v=base.copy()
        v[:,0]+=(.0034*beat+.0019*np.sin(.175*f+6*x))*free
        v[:,1]+=.004*beat*free
        v[:,2]+=(.0035*beat+.0029*np.sin(.236*f+15*x))*free
        return v/_SCALE
    _cycle(ob,110,at,'牧童 · 迎风裾')


def _riding_clothes(torso,skirt,cloth,petal):
    # cast.costume shares torso and skirt datablocks with the other
    # children. Replace only the just-created standing hem on this rider.
    for child in list(skirt.children):
        bpy.data.objects.remove(child,do_unlink=True)
    import bmesh
    top=next(o for o in torso.children if o.name.startswith('交领 · '))
    top.data=top.data.copy()
    top.data.name='交领 · 倒骑牧童'
    bm=bmesh.new()
    bm.from_mesh(top.data)
    # The old rigid knot tails are two disconnected strips. Keep the
    # knotted belt and fit the new fluttering ends to it in _belt.
    tails={v for v in bm.verts if v.co.z<-.062}
    queue=list(tails)
    while queue:
        pt=queue.pop()
        for edge in pt.link_edges:
            x=edge.other_vert(pt)
            if x not in tails:
                queue.append(x)
                tails.add(x)
    if tails and len(tails)<196:
        bmesh.ops.delete(bm,geom=list(tails),context='VERTS')
        bm.to_mesh(top.data)
    bm.free()
    for side in (-1,1):
        leg,at=_leg(side,petal,cloth)
        ob=leg.finish('牧童 · '+('右' if side<0 else '左')+'足与行縢',skirt)
        _cycle(ob,110,at,'牧童 · 垂足')
    # Seat the folded breeches between the inner thighs. Their lower
    # surface compresses slightly into the fur and follows the hip.
    seat=cast.Parts()
    indigo=cast.material('靛染',(.042,.078,.091))
    seat.ball(indigo,V((0.,.008,.050)),(.125,.103,.057),28)
    folds=np.asarray(seat.v)
    folds[:,1]+=.026*_ramp(folds[:,1]/.076)*_ramp((.067-folds[:,2])/.045)
    seat.v=(folds/_SCALE).tolist()
    seat.finish('牧童 · 坐褶',skirt)
    _riding_hem(skirt,cloth,petal)


def build(root,petal=False):
    """Parent an independent, backwards-facing rider to the moving seat."""
    root=cast.attach('田塍 · 牧童',pasture.seat(root))
    root.scale=(_SCALE,)*3
    root.rotation_euler.z=pi
    torso=cast.attach('牧童 · 上身',root)
    skirt=cast.attach('牧童 · 下裳',root)
    neck=cast.attach('牧童 · 吟风',root)
    head=cast.attach('牧童 · 面颊与髻',neck)
    holder=cast.attach('牧童 · 短笛',root)
    cloth=cast.costume('child','stand',torso,skirt,0)
    _riding_clothes(torso,skirt,cloth,petal)
    mouth=_portrait(head,petal)
    def lip(f):
        return head.location+mouth(f)*head.scale.x
    _pipe(holder,petal)
    _ribbons(head,petal)
    _belt(torso,cloth[1])
    skin=cast.material('掌心 · '+cast.NAMES['child'],(.532,.303,.185),surface='skin',rough=.56)
    data=[('open',side,skin,V((0.,0.,0.)),Matrix.Identity(3).to_quaternion()) for side in (-1,1)]
    cast.animate_hands(holder,'child',[data],_PERIOD)
    wrist={}
    for side in (-1,1):
        hand='右' if side<0 else '左'
        ob=next(o for o in holder.children if cast.NAMES['child']+hand in o.name)
        ob.animation_data_clear()
        ob.name='牧童 · '+hand+'手'
        ob.data=ob.data.copy()
        ob.data.name=ob.name
        wrist[side],at=_hand(side)
        ob.data.vertices.foreach_set('co',at(_frame(0)).astype('f').ravel())
        _cycle(ob,_PERIOD//2,at,'牧童 · 换指')
    def figure(f):
        return _body(cloth,wrist,lip,f,petal)
    body=figure(_frame(0)).finish('牧童 · 鼓袖',root)
    _cycle(body,110,lambda f: figure(f).v,'牧童 · 按笛')
    for f in range(_START-1,_END+2):
        hip,spine,p,angles,at,tube=_play(f,lip,petal)
        torso.location=hip
        torso.rotation_euler=spine.to_euler()
        neck.location=p
        neck.rotation_euler=angles
        holder.location=at
        holder.rotation_euler=tube.to_euler()
        for o in (torso,neck,holder):
            for path in ('location','rotation_euler'):
                o.keyframe_insert(path,frame=f)
    import story
    for obj in (torso,neck,holder):
        story.linear(obj)
    return root

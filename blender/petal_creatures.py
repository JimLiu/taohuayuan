"""绮春 · The four small close-up actors.

Only the bind meshes change. Existing perch and toes, stridulation, amphibian
limb targets and the fish's travelling spine all remain in the shot rigs.
Call install() once, before the animated edition is constructed.
"""
from math import cos, exp, pi, sin, sqrt, tau
from mathutils import Vector as V
import cricket
import fish
import marsh
import songbirds as tit

X, Y, Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
PEARL = V((1., .895, .687))
INK = V((.029, .011, .014))


def _ramp(x):
    x = max(0., min(1., x))
    return x*x*(3.-2.*x)


class _Clay(cricket.Paint):
    """A collection of shaded patches in a single articulated part."""
    def oval(self, center, axes, tint, n=24, mat=None):
        center = V(center)
        u,v,w = axes
        if u.cross(v).dot(w)<0: u=-u
        rings, colors = [], []
        for j in range(n//2+1):
            h = pi*.988*(j/(n//2)-.5)
            ring=[]
            for i in range(n):
                a=tau*i/n
                x,y,z=cos(a)*cos(h),sin(a)*cos(h),sin(h)
                p=center+u*x+v*y+w*z
                ring.append(p)
                if callable(tint): colors.append(tint(x,y,z,p))
            rings.append(ring)
        self.patch(mat,rings,True,True)
        self.tint(colors if colors else [tint]*(len(rings)*n))

    def silk(self, points, radii, tint, n=10, mat=None):
        self.tube(mat,points,radii,n)
        self.tint([tint]*(n*len(points)))

    def plumage(self):
        piece=tit._Part()
        piece.v,piece.f=self.v,self.f
        piece.rgb=[self.tints[i][:3] for i in range(len(self.v))]
        return piece

    def amphibian(self):
        piece=marsh._Model()
        piece.v,piece.f=self.v,self.f
        piece.c=[x for i in range(len(self.v)) for x in self.tints[i]]
        return piece

    def scales(self,m,material):
        start=len(m.v)
        for i,p in enumerate(self.v):m.add(p,self.tints[i][:3])
        for face in self.f:m.face(tuple(start+k for k in face),material)


def _eye(piece, at, normal, r, rim, iris, gaze=0., mat=None, n=32):
    """Domed iris inset inside a soft orbital rim. All parts blink together."""
    at=V(at)
    front=V(normal).normalized()
    across=Z.cross(front).normalized()
    up=front.cross(across)
    top,low=V((.009,.004,.008)),V((.079,.026,.012))
    # Radius, depth, gaze offset, upper and lower colours. A deeper root
    # seats the eye in the face even at a three-quarter angle.
    profile=[
        (1.02,-.41,0.,rim*.61,rim*.83),
        (1.03,-.064,0.,rim*.89,rim),
        (.99,.063,0.,INK,rim),
        (.934,.116,0.,INK,INK*.82),
        (.90,.134,0.,PEARL*.57,PEARL),
        (.828,.197,.77,PEARL*.92,PEARL),
        (.78,.217,.87,top,low),
        (.735,.246,.9,top,iris*.83),
        (.69,.282,.93,low*.33,iris),
        (.603,.322,1.,top,iris*.77),
        (.57,.332,1.,top,top),
        (.47,.366,1.,top,top*1.9),
        (.31,.4,1.,V((.027,.019,.028)),top),
        (.012,.416,1.,top*1.87,top)]
    rings,colors=[],[]
    for width, depth, steer, c0, c1 in profile:
        ring=[]
        for i in range(n):
            a=tau*i/n
            ring.append(at+r*(across*(width*cos(a)+steer*gaze)+up*(1.047*width*sin(a))+
                              front*depth))
            colors.append(c0.lerp(c1,_ramp(.49-.64*sin(a))))
        rings.append(ring)
    piece.patch(mat,rings,True,True)
    piece.tint(colors)
    # Two warm reflected spots remain readable even in an extremely wide shot.
    for dx,dz,size,depth in [(-.235,.324,.159,.405),(.255,.090,.069,.414)]:
        p=at+r*(across*(dx+gaze)+up*dz+front*depth)
        piece.oval(p,(across*r*size,up*r*size,front*r*size*.48),
                   V((1.23,1.2,1.09)),12,mat)


# Yellow-bellied tit. The original head, neck, tail and mandibular hinges
# are in mm. Pattern the cheek directly on the curved head to avoid seams.
BLUE=V((.039,.158,.216))
CAP=V((.017,.056,.111))
GOLD=V((1.,.539,.049))


def _plumage(parent,head,rng):
    clay=_Clay()
    if head:
        def crown(x,y,z,p):
            coat=CAP.lerp(BLUE,_ramp(.35+.76*z))
            patch=((x+.081)/.989)**2+((z+.347-.089*x)/.605)**2
            cheek=PEARL.lerp(V((1.,.324,.131)),
                            .86*exp(-((x-.295)**2+(z+.235)**2)*37.5))
            return coat.lerp(cheek,_ramp((1.-patch)*2.66)*_ramp((abs(y)-.05)*5.))
        clay.oval((-1.,0.,2.7),(X*20.2,Y*19.72,Z*18.64),crown,56)
        for s,k,h in ((.8,10.,.48),(-.7,11.9,.636),(.02,10.7,.37)):
            direction=V((-1.,s*.38,h)).normalized()
            right=Z.cross(direction).normalized()
            clay.oval((-7.8,s*4.5,18.7),(right*4.,direction.cross(right)*2.7,direction*k),
                      lambda x,y,z,p:BLUE.lerp(V((.072,.235,.298)),.52+.44*z),24)
        return clay.plumage().build('颊斑与乌冠',parent)
    def breast(x,y,z,p):
        back=_ramp((.174-x+.373*z)*2.28)
        belly=GOLD.lerp(V((1.,.826,.306)),_ramp(-z*.953+.038))
        bib=_ramp((p.z-36.-12.*abs(y)**1.4)/3.3)*_ramp(x*4.)
        return belly.lerp(BLUE,back).lerp(CAP,bib)
    # A slight forward lean keeps the breast tucked around the neck as
    # the head darts from side to side.
    clay.oval((-1.9,0.,34.7),(V((28.,0.,7.1)),Y*21.4,V((1.6,0.,20.6))),breast,44)
    return clay.plumage().build('胸腹细绒',parent,offset=tit.HIP)


def _feathers(clay,side):
    def plume(a,b,w,d,tone,tip=0.):
        a,b=V(a),V(b)
        axis=(b-a).normalized()
        cross=Y.cross(axis).normalized()
        def dye(x,y,t,p):
            c=tone*(.94+.064*x+.069*t)
            return c.lerp(PEARL,.92*_ramp((t-tip)*9.)) if tip else c
        clay.oval((a+b)*.5,(cross*w,axis.cross(cross)*d,(b-a)*.5),dye,22)
    # The secondary row sweeps across the flight feathers in a pale arc.
    for i in range(4):
        plume((5,side*16,34+i*2.8),(-43+i*4.1,side*(7+i*1.5),20+i*4.9),
              4.3,3.31,CAP.lerp(BLUE,.068+.155*i))
    for i in range(4):
        plume((11,side*15.5,34.1+i*2.63),(-24+i*2.,side*19,26+4.66*i),
              4.11,3.69,BLUE*(.79+i*.184),.588+.049*i)
    for i in range(3):
        plume((14,side*14.,35+i*3.62),(-12+i*2.7,side*21.4,31+i*5.67),
              4.8,3.51,BLUE*(1.+i*.247),.69)
    plume((15,side*15.8,39),(-5,side*20.7,40),7.4,4.91,BLUE*1.412)


def _beak(clay,top):
    rings,colors=[],[]
    for x,w,h in ((2,5.51,4.7),(5.42,5.88,4.66),(8.7,4.57,4.08),(11.4,3.24,2.94),
                  (13.6,1.94,1.73),(14.7,.92,.91),(14.99,.14,.22)):
        ring=[]
        for i in range(26):
            a=tau*i/26
            k=sin(a) if top else -sin(a)
            z=h*max(.0,k)**.73+.134
            ring.append((x if top else x*.94,w*cos(a),(z if top else -.776*z)
                         +.0138*(12-x)**2-.428))
            c=GOLD if top else V((.915,.255,.032))
            colors.append(c.lerp(V((.396,.055,.045)),_ramp((.22-k)*4.6)))
        rings.append(ring)
    clay.patch(None,rings,True,True)
    clay.tint(colors)


class _TitPart(tit._Part):
    """Exchange the drawn parts at assembly, before their joints are keyed."""
    def build(self,name,parent,material='羽毛',offset=(0,0,0)):
        clay=_Clay()
        if name=='黑瞳':
            side=1 if parent.location.y>0 else -1
            normal=V((.586,.809*side,.072))
            _eye(clay,(2.23,3.19*side,.78),normal,6.22,
                 CAP,V((.51,.177,.045)),gaze=-.091*side,n=36)
        elif name=='飞羽与双道翼斑':
            _feathers(clay,1 if offset[1]>0 else -1)
        elif name=='尾羽':
            for k in (-2,-1,0,1,2):
                end=V((-46+2.*abs(k),5.1*k,-2.3-.87*abs(k)))
                across=end.cross(Z).normalized()
                def tint(x,y,z,p):
                    return BLUE.lerp(CAP,.17+.142*abs(k)).lerp(PEARL,.89*_ramp((z-.68)*8.))
                clay.oval(end*.5,(across*3.56,end.normalized().cross(across)*1.94,
                                   end*.5),tint,22)
        elif name=='喙缘':
            _beak(clay,'上喙' in parent.name)
        elif name=='跗跖与钩趾':
            self.rgb=[V((.396,.15,.042))*(.65+2.46*c[0]) for c in self.rgb]
        if clay.v:
            self.v,self.f=clay.v,clay.f
            self.rgb=[clay.tints[i][:3] for i in range(len(self.v))]
        return super().build(name,parent,material,offset)


# Jade-green and golden carp. Each entry is the back, flank, abdomen and fins.
# School members use the same five shared meshes and absolute-key periods.
CARP=tuple(tuple(map(V,swatches)) for swatches in (
    ((.907,.109,.022),(1.,.462,.059),(1.,.859,.536),(.918,.144,.036)),
    ((.022,.176,.169),(.155,.572,.442),(.847,.937,.671),(.078,.395,.314)),
    ((.019,.08,.172),(.091,.313,.492),(.738,.839,.874),(.026,.119,.233)),
    ((.539,.129,.016),(.933,.543,.123),(.958,.888,.617),(.749,.291,.089)),
    ((.054,.227,.304),(.501,.756,.783),(.886,.967,.928),(.121,.451,.586))
))


def _carp_skin(t,a,relief=0):
    w,h,d=fish._section(t)
    broad=1.-_ramp((t-.127)/.404)
    # Lift and widen the forehead, easing back to the original narrow wrist.
    w*=1.+.428*broad+.158*_ramp((.78-t)/.25)
    h*=1.+.649*broad+.212*_ramp((.78-t)/.27)
    return V((fish.NOSE-t,(w+relief)*sin(a),d+(h+relief)*cos(a)))


def _scales(m):
    back,flank,cream,fin=CARP[m.i]
    def pigment(t,a):
        k=cos(a)
        color=flank.lerp(back,_ramp((k+.13)*1.071)).lerp(cream,_ramp((.13-k)*1.54))
        if m.close:
            # Broad ivory saddle markings wrap continuously over the spine.
            hatch=t+.023*sin(4*a+3*t)+.027*(1.-k)
            white=max(_ramp((.061-abs(hatch-.296))/.028)*_ramp((k-.32)/.36),
                      _ramp((.067-abs(hatch-.632))/.033)*_ramp((k+.12)/.32))
            c=color.lerp(cream,white)
            return c.lerp(fin,.59*exp(-((t-.178)**2+(.046+.144*k)**2)*855))
        return color
    n=32 if m.close else 20
    count=45 if m.close else 24
    for j in range(count+1):
        t=.843*(j/count)**1.43
        for i in range(n):
            a=tau*i/n
            m.add(_carp_skin(t,a),pigment(t,a))
        if j:m.connect(len(m.v)-2*n,n)
    m.face(tuple(reversed(range(n))))
    m.face(tuple(range(len(m.v)-n,len(m.v))))
    if not m.close:return
    # Scalloped, deliberately sparse rows. Each stroke follows the moving
    # surface; no floating scale planes when the fish flicks its tail.
    for s in (-1,1):
        for j in range(3):
            for i in range(5-j):
                t=.312+j*.032+i*.066
                a=.954+j*.31
                for k in range(9):
                    u=k*.25-1.
                    b=s*(a+u*.177)
                    w=t-.024*u*u
                    c=pigment(w,b)
                    for h in (-1.,1.):
                        lit=c.lerp(cream,.47) if h<0 else c*.88
                        m.add(_carp_skin(w+.005*h*(1.-.945*u*u),b,.00169),lit)
                    if k:m.connect(len(m.v)-4,2,False,s<0)


def _carp_head(m):
    back,flank,cream,fin=CARP[m.i]
    clay=_Clay()
    for s in (-1,1):
        r=.066 if m.close else .056
        normal=V((.335,.938*s,.128)).normalized()
        _eye(clay,_carp_skin(.132,1.354*s,-.009),normal,r,
             back*.67,V((.572,.253,.047)),-s*.078,n=28 if m.close else 16)
        pts=[]
        for i in range(16):
            u=i/15
            a=s*(1.011+u*1.352)
            t=.196+.053*sin(u*pi)
            pts.append(_carp_skin(t,a,.0014))
        m.thread(pts,[.00066+.00369*sin(pi*i/15) for i in range(16)],flank*.58)
        # The mouth curves from an inset lower lip to the cheek.
        pts=[]
        for i in range(11):
            u=i/10
            pts.append(_carp_skin(.064*u*u,s*(1.81+.111*sin(pi*u)-.215*u),.002))
        m.thread(pts,[.005-.0029*(i/10)**3 for i in range(11)],INK)
        m.bead(pts[-1],(.004,.0043,.004),fin*.29,n=8,rows=4)
        m.bead(_carp_skin(.048,.854*s),(.008,.006,.005),back*.33,n=10,rows=5)
    clay.scales(m,2)


def _carp_fins(m):
    back,flank,cream,fin=CARP[m.i]
    def sheet(count,curve,flex=0.,flip=False):
        # Fan the soft membranes from a buried hinge. Preserve the original
        # signed flex convention for the pectoral fins (+) and tail (-).
        n=10 if m.close else 6
        for j in range(count+1):
            t=j/count
            a,b,c=map(V,curve(t))
            for i in range(n):
                u=i/(n-1)
                p=a.lerp(b,u).lerp(b.lerp(c,u),u)
                ray=sin(4*pi*t)**4
                p+=(Y if flex<=0 else Z)*(.0042*sin(pi*u)*ray)
                color=fin.lerp(flank,.47*u+.074*ray).lerp(cream,_ramp((u-.73)*3.52)*.78)
                m.add(p,color*(.83+.17*u+.126*ray),u*flex)
            if j:m.connect(len(m.v)-2*n,n,False,flip,1)
    def caudal(t):
        a=2*t-1.
        x=-.52-.116*sin(abs(a)*2.16)**2+.174*abs(a)**9
        return ((-.365,0.,.01+.041*a),(-.452,.014*sin(pi*t),.01+.111*a),
                (x,.011*sin(pi*a),.012+.167*sin(.514*pi*a)))
    sheet(34 if m.close else 20,caudal,-1.)
    def crest(t):
        p=_carp_skin(.318+t*.327,0.,-.019)
        h=.109*sin(pi*t)**.61*(1.33-.71*t)+.019
        return p,p+V((.018-.083*t,0.,h*.73)),p+V((-.044-.044*t,0.,h))
    sheet(19,crest)
    def anal(t):
        p=_carp_skin(.541+.106*t,pi,-.019)
        h=.07*sin(t*pi)**.62
        return p,p+V((-.068,0.,-.03-h*.91)),p+V((-.096-.038*h,0.,-.012-h))
    sheet(12,anal)
    for s in (-1,1):
        def paddle(t):
            p=_carp_skin(.235+.088*t,s*(1.671+.505*t),-.013)
            return (p,(.134-.061*t,s*(.156-.043*t),-.046-.071*t),
                    (.036+.071*t-.077*sin(pi*t)**.64,s*(.191-.064*t),-.057-.094*t))
        def pelvic(t):
            p=_carp_skin(.397+.083*t,s*(2.438+.296*t),-.017)
            return (p,(-.066-.049*t,s*(.116-.058*t),-.153),
                    (-.106-.066*sin(pi*t)**.73,s*(.108-.057*t),-.187+.045*t))
        sheet(16,paddle,1.,s<0)
        sheet(10,pelvic,1.,s<0)


# Pond frog. The three soft volumes share the same belly colour. The lips
# are drawn on the snout parametrically so they stay put during both jumps.
MINT=V((.102,.452,.147))
LEAF=V((.346,.639,.142))
MILK=V((1.,.843,.484))
PINE=V((.027,.219,.092))


def _frog_face():
    clay=_Clay()
    def back(x,y,z,p):
        hue=MINT.lerp(LEAF,_ramp(.31+.68*z))
        return hue.lerp(MILK,_ramp((-z-.16)*2.5))
    clay.oval((0.,5.8,20.1),(X*21.4,V((0.,31.8,-5.7)),Z*17.32),back,50)
    # Follow the curved back with small rounded markings. The skin and
    # markings are batched into a single rigid mesh.
    for s in (-1,1):
        for x,y,r in ((.63,.41,.179),(.798,.154,.117),(.351,.65,.124),(.525,.004,.101)):
            normal=V((s*x,y,sqrt(1.-x*x-y*y)))
            across=normal.cross(Z).normalized()
            up=normal.cross(across)
            rows=[]
            for scale in (.003,.31,.65,1.):
                ring=[]
                for j in range(20):
                    a=tau*j/20
                    u,v,w=(normal+r*scale*(across*cos(a)+up*sin(a))).normalized()*1.006
                    ring.append((21.4*u,5.8+31.8*v,20.1+17.32*w-5.7*v))
                rows.append(ring[::-1])
            clay.patch(None,rows,True)
            clay.tint([PINE.lerp(MINT,.167)]*80)
    center=V((0.,-21.2,26.55))
    def cheeks(x,y,z,p):
        face=MINT.lerp(LEAF,_ramp(.417+.475*z+.32*abs(x)))
        rose=exp(-((y+.184)**2+(z-.016)**2)*18.2)
        return face.lerp(V((1.,.339,.139)),rose).lerp(MILK,_ramp((-z-.13)*5.))
    clay.oval(center,(X*24.71,Y*21.61,Z*16.58),cheeks,54)
    def surface(a,h):
        rad=sqrt(1.-h*h)
        return center+V((24.71*sin(a)*rad,-21.61*cos(a)*rad,16.58*h))
    smile=[]
    for i in range(35):
        t=i/17.-1.
        smile.append(surface(t*1.31,-.214+.178*t**4))
    clay.silk(smile,[.66+.105*cos(i*pi/17) for i in range(35)],INK)
    for s in (-1,1):
        clay.oval(smile[0 if s<0 else -1],(X*.98,Y*.92,Z*.89),INK,12)
        clay.oval(surface(s*.234,.334),(X*.904,Y*.73,Z*1.212),PINE*.53,14)
        clay.oval((s*12.79,-24.73,37.89),(X*11.18,Y*11.62,Z*12.68),
                  lambda x,y,z,p:MINT.lerp(LEAF,.424+.394*z),28)
    return clay


def _frog_toes(s,rear):
    clay=_Clay()
    for i in range(5 if rear else 4):
        a=(i-(2 if rear else 1.5))*.325
        axis=V((sin(a)*s,-cos(a),0.))
        length=(16.4 if rear else 12.)*(1.-.63*abs(a))
        r=1.28 if rear else 1.05
        clay.silk([Y,axis*length*.48+Z*.42,axis*(length*.84),axis*length-Z*.25],
                  [1.76,r,r*.72,r*.61],LEAF*.82)
        clay.oval(axis*length-Z*.21,(X*1.491*r,Y*1.519*r,Z*.84*r),
                  V((.948,.589,.113)),12)
    clay.oval((0,.73,.12),(X*3.96,Y*5.12,Z*1.87),MINT,16)
    return clay


def _frog():
    root=marsh._empty('池南 · 泽蛙',marsh.A)
    root.scale=(.001,)*3
    root['landing_frame']=2240
    root['units']='millimetres'
    hide,eye=marsh.skin('泽蛙 · 蛙衣',.432),marsh.skin('泽蛙 · 蛙眼',.136)
    nodes=hide.node_tree.nodes
    for n in list(nodes):
        if n.type in ('BUMP','TEX_NOISE'):nodes.remove(n)
    def part(name,clay,pivot=(0,0,0),wet=False):
        ob=marsh._part(root,'泽蛙 · '+name,clay.amphibian(),pivot)
        ob.data.materials[0]=eye if wet else hide
        return ob
    part('背纹、鼓膜、颌线',_frog_face())
    clay=_Clay()
    clay.oval((0.,-20.1,16.69),(X*17.3,V((0.,19.94,-1.31)),Z*10.91),MILK,28)
    throat=part('呼吸',clay,(0,-13,21))
    eyes,limbs=[],[]
    for s in (-1,1):
        clay=_Clay()
        _eye(clay,(s*18.07,-30.52,40.14),(s*.658,-.756,.107),8.75,
             PINE,V((.732,.285,.034)),s*.087,n=36)
        eyes.append(part('金瞳',clay,(s*15.95,-28.44,37.4),True))
        def segment(label,r0,r1,peak,thick,color):
            # The inherited two-link solver stretches a 10 mm section along
            # local -Z. Rounded ends extend just past both joint centres.
            m=_Clay()
            def shade(j,t,y,z):
                base=color.lerp(LEAF,.152+.192*y)
                if label=='后股':
                    spot=(t*.1-.45)**2+(y-.36)**2
                    base=base.lerp(PINE,.554*_ramp((.025-spot)*96.))
                return base
            m.loft(None,[(x,0,0,w,w*thick) for x,w in (
                (-1.81,.21),(-1.66,.581*r0),(-1.04,.86*r0),(0,r0),
                (1.7,.49*(r0+peak)),(3.7,peak),(5.46,.39*r1+.61*peak),
                (7.2,.69*r1+.31*peak),(9.11,r1),(10.,r1*.91),(10.61,.74*r1),
                (11.21,.36*r1),(11.31,.16))],shade,n=20)
            m.v=[V((v[1],-v[2],-v[0])) for v in m.v]
            ob=part(label,m)
            ob.rotation_mode='QUATERNION'
            return ob
        limbs.append((s,segment('肱',4.71,3.68,5.,1.,MINT),
                      segment('前臂',4.04,2.58,3.82,.97,MINT),
                      segment('后股',7.5,6.71,9.85,1.06,MINT*.77),
                      segment('胫',6.12,4.41,6.14,1.,MINT*.85),
                      segment('跖',3.46,2.48,3.3,1.,MINT),
                      part('前趾',_frog_toes(s,False)),part('后趾',_frog_toes(s,True))))
    return root,throat,eyes,limbs


# Field cricket in lamplight. Use the same pigments and material flags on
# the shell, folded wings, six feet, feelers and the wet stones below them.
CHESTNUT=V((.342,.106,.037))
HONEY=V((.888,.408,.071))
TOFFEE=V((.576,.218,.044))
COCOA=V((.121,.039,.024))


def _thorax(parent):
    shell=cricket.SHELL
    part=_Clay()
    part.oval((-4.68,0.,-.521),(X*8.22,Y*2.78,Z*2.57),COCOA,26,shell)
    # Broad overlapping abdominal shields are visible between the hind legs.
    for i in range(7):
        t=i/6
        w=3.21-1.47*(1.-t)**2
        def segment(x,y,z,p):
            color=CHESTNUT.lerp(TOFFEE,_ramp(.21+.86*z))
            return color.lerp(HONEY,.27*_ramp((-x+.32)*1.16))
        part.oval((-11.46+1.74*i,0.,-.964+.628*t),
                  (X*1.87,Y*w,Z*(w*.887)),segment,22,shell)
    for s in (-1,1):
        def tip(u):
            return V((-11.74-6.9*u,s*(1.07+3.21*u),-.47+.84*sin(pi*u)+1.62*u))
        part.silk([tip(i/15) for i in range(16)],[.398-.334*i/15 for i in range(16)],
                  TOFFEE,10,shell)
    part.oval((1.64,0.,-.276),(X*4.55,Y*3.21,Z*2.975),CHESTNUT,24,shell)
    def shield(x,y,z,p):
        band=_ramp((.117-abs(x+.422))*19.)
        edge=_ramp((.069-abs(x+.58))*23.)
        return CHESTNUT.lerp(TOFFEE,_ramp(.65*z+.58)).lerp(HONEY,band+.46*edge)
    part.oval((3.36,0.,.24),(X*3.34,Y*3.64,Z*3.52),shield,32,shell)
    return part.finish('胸腹与尾须',parent)


def _cricket_head(parent):
    shell=cricket.SHELL
    tree=cricket.EYE.node_tree
    if not tree.nodes.get('斑纹'):
        node=tree.nodes.new('ShaderNodeVertexColor')
        node.name=node.layer_name='斑纹'
        tree.links.new(node.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
    part=_Clay()
    center=V((1.878,0.,.125))
    def pigment(x,y,z,p):
        color=TOFFEE.lerp(CHESTNUT,_ramp((z-.11)*1.48))
        color=color.lerp(HONEY,_ramp((-.11-z)*3.7))
        return color.lerp(V((.92,.162,.056)),.924*exp(-((x-.267)**2+(z+.274)**2)*31))
    part.oval(center,(X*3.214,Y*3.631,Z*4.035),pigment,40,shell)
    for s in (-1,1):
        # Slightly forward-facing eyes leave room for the independent scapes.
        _eye(part,(3.243,2.811*s,1.348),(.481,.845*s,.246),1.78,
             COCOA,V((.602,.219,.052)),-.1*s,cricket.EYE,n=30)
        # The ochre ring at the base of the mobile antenna is part of the head.
        part.oval((4.514,1.317*s,.486),(X*.566,Y*.569,Z*.54),HONEY,16,shell)
        part.oval((3.53,1.406*s,-2.57),(X*.759,Y*.89,Z*.77),CHESTNUT,16,shell)
        for x,z in ((.18,-.27),(.39,-.371),(.01,-.347)):
            p=center+V((x*3.214,s*3.631*sqrt(1.-x*x-z*z),4.035*z))
            part.oval(p,(X*.121,Y*.089,Z*.117),PEARL,10,shell)
    smile=[]
    for i in range(23):
        t=i/11-1.
        a=t*.971
        h=-.465+.181*t*t
        r=sqrt(1.-h*h)
        smile.append(center+V((3.214*cos(a)*r,3.631*sin(a)*r,4.035*h)))
    part.silk(smile,.087,INK,10,shell)
    head=part.finish('螓首',parent)
    head.location=(5.36,0,.01)
    return head


def _forewing(parent,s):
    part=_Clay()
    # A curved, closed wing with a shallow resonator, a folded outer edge
    # and a raised gilded harp. The two wings still open on separate hinges.
    def point(u,v,h):
        taper=.062+.982*max(0.,sin(pi*(.142+.858*u)))**.512
        x=.396-14.46*u
        y=s*(1.043+v*taper*2.692)
        z=-.057-.97*u+.686*sin(pi*u)-.467*v-.631*u*u
        z+=taper*(.349*h-.636*v*v-1.931*_ramp((v-.352)/.958))
        return V((x,y,z))
    rings,colors=[],[]
    mint=V((.187,.447,.144))
    tip=V((.487,.682,.172))
    for i in range(27):
        u=i/26
        ring=[]
        for j in range(30):
            a=-s*tau*j/30
            v,h=cos(a),sin(a)
            ring.append(point(u,v,h))
            col=mint.lerp(tip,_ramp(.426+.64*u-.432*v))
            col=col.lerp(HONEY,_ramp((abs(v)-.934)*15.))
            colors.append(col*(.92+.115*h))
        rings.append(ring)
    part.patch(cricket.COAT,rings,True,True)
    part.tint(colors)
    def vein(uv,r,tint):
        points=[point(u,v,sqrt(1.-v*v))+Z*.019 for u,v in uv]
        part.silk(points,r,tint,7,cricket.COAT)
    vein([(i/24,.411+.181*sin(i*.131)) for i in range(25)],.083,HONEY)
    vein([(.458+.189*cos(a),-.121+.365*sin(a)) for a in (tau*i/32 for i in range(33))],.056,tip)
    for j in range(4):
        vein([(.161+.148*j+.187*i/16,.57+.394*i/16) for i in range(17)],.043,tip)
    ob=part.finish('覆翅' if s<0 else '鸣翅',parent)
    ob.location=(1.695,0,3.28 if s<0 else 3.005)
    return ob


class _LegPaint(cricket.Paint):
    """Keep the original IK lengths, kneecaps and exact stone contact."""
    def loft(self,mat,stations,dye=None,n=28,power=1):
        if mat==cricket.SHELL:
            long=len(stations)>30
            def dye(i,x,q,r):
                k=(i/(len(stations)-1))
                c=CHESTNUT.lerp(TOFFEE,_ramp(r*.61+.44))
                if long:c=c.lerp(HONEY,.62*_ramp((.197-abs(r-.135))*5.))
                return c.lerp(COCOA,.83*_ramp((k-.843)*8.))
        super().loft(mat,stations,dye,n,power)

    def tube(self,mat,points,radii,n=8):
        # Short, round tibial spurs. Keep the anchored tarsal claws intact.
        if mat==cricket.EDGE and n==7 and len(points)==4:
            points=points[:3]
            radii=(.177,.144,.082)
        super().tube(mat,points,radii,n)


def install():
    tit._Part=_TitPart
    tit._plumage=_plumage
    fish._body=_scales
    fish._head=_carp_head
    fish._fins=_carp_fins
    marsh.body=_frog
    cricket.trunk=_thorax
    cricket.face=_cricket_head
    cricket.wing=_forewing
    cricket.Paint=_LegPaint
    cricket.tuft=lambda *args:None

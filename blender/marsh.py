"""南岸 · Between the pond and the lane. A frog on two wet stepping stones.

In the frog's local system +Z is up and -Y runs from vent to snout. Build the
animal in millimetres, including the skin folds and the tips of the toes. The
stones, splash and camera positions are expressed in metres in the scene.
"""
from math import cos,sin,tau,pi,exp,atan2,sqrt
from random import Random
from mathutils import Vector
import bpy
from livestock import _Model,_empty,_part,_tint
import terrain as land
import basin

A=Vector((-17.936,89.805,-.052))
B=Vector((-17.733,89.849,-.076))
C=Vector((-17.481,90.007,-.134))
POOL=-.13
FRONT=Vector((0,0,-1))
MOSS=(.129,.233,.039)
JUNIPER=(.031,.066,.012)
LEMON=(.517,.58,.123)
GOLD=(.503,.318,.084)
SLATE=(.051,.042,.016)
BONE=(.722,.659,.393)
RUST=(.19,.083,.027)


def blend(a,b,k):
    return tuple(x+max(0,min(1,k))*(y-x) for x,y in zip(a,b))


def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)


def pulse(f,a,b,c,d):
    return ease((f-a)/(b-a))*ease((d-f)/(d-c))


def skin(label,r):
    m=land.material(label,MOSS,r)
    n=m.node_tree.nodes
    vert=n.new('ShaderNodeVertexColor')
    vert.layer_name='毛色'
    vert.location=-560,270
    bs=n.get('Principled BSDF')
    land.link(m,vert,bs,0,'Base Color')
    bs.inputs['Coat Weight'].default_value=.38
    bs.inputs['Coat Roughness'].default_value=r*.59
    if r>.16:
        tex=land.node(m,'TexNoise',-650,-300,Scale=27,Detail=4,Roughness=.75)
        bump=land.node(m,'Bump',-216,-263,Strength=.32,Distance=.00033)
        land.link(m,tex,bump,0,'Height')
        land.link(m,bump,bs,0,'Normal')
    return m


def stipple(t,a,p):
    x,y,z=p
    patch=sin(.78*x+.33*y)*sin(y*.77-z*.193)+.41*cos(y*.43+x*.52+z*.74)
    c=blend(MOSS,JUNIPER,(patch-.317)*2.44)
    c=blend(c,LEMON,max(0,sin(a))*exp(-.411*x*x))
    c=blend(c,SLATE,.93*exp(-((z-27-.042*y)/2.91)**2))
    c=blend(c,BONE,ease((23.-z)/8.))
    return _tint(c,1.+.17*sin(y*1.98+.34*z)+.11*sin(x*2.05+z*.43))


def body():
    root=_empty('池南 · 泽蛙',A)
    root.scale=(.001,)*3
    root['landing_frame']=2240
    root['units']='millimetres'
    hide,eye=skin('泽蛙 · 蛙衣',.34),skin('泽蛙 · 蛙眼',.103)
    def part(label,m,pivot=(0,0,0),wet=False,parent=None):
        o=_part(parent or root,'泽蛙 · '+label,m,pivot)
        o.data.materials[0]=eye if wet else hide
        return o
    m=_Model()
    m.loft([(0,38,17,4,4),(0,32,16,11,9),(0,25,18,17,13),(0,15,19,20,16),
            (0,3,21,19.5,16),(0,-8,24,17,15),(0,-19,26,20,14.7),
            (0,-27,26.5,18.8,13.7),(0,-34,26,15,9.4),(0,-39,26,10,5.7),
            (0,-41.6,25.8,4,2.4)],stipple,62,BONE,7)
    for s in (-1,1):
        m.oval((s*12.4,-25,35.3),(8.05,10.4,9.3),stipple,sides=32)
        m.oval((s*17.62,-12.3,28.6),(1.89,4.54,4.16),(.074,.093,.022),sides=24)
        m.oval((s*18.03,-12.4,28.65),(1.65,3.47,3.41),
               lambda t,a,p:_tint((.219,.191,.056),1.+.2*cos(a*6.)*sin(t*12.)),sides=24)
        # A narrow gilded fold above the tympanum, continuing down the back.
        for k in (0,1):
            stripe=[]
            for x,y,z,r in [(3,35,20,.27),(10.3,28,25.4,1.14),(14.8,14.3,30.9,1.18),
                    (13.7,3,32.8,1.27),(13.,-6.6,35.04,1.08),(15.,-15.,36.4,1.04),
                    (16.2,-20,38.,.7)]:
                stripe.append(((x+.25*k)*s,y,z-.97*k-.49,.91*r,.76*r))
            m.loft(stripe,lambda t,a,p:blend(LEMON if k==0 else JUNIPER,
                   MOSS,.42+.19*cos(p.y*1.64)+.13*sin(3*a)),14,stride=5)
        m.oval((s*5.7,-38.72,29.5),(1.32,1.41,.88),JUNIPER,sides=14)
        m.oval((s*5.7,-39.27,29.98),(.66,.7,.77),(.013,.014,.006))
        for k,c in enumerate((SLATE,BONE)):
            edge=[]
            for x,y,z in ((18.3,-12.3,22.3),(19.94,-18,22.85),(19.02,-25.4,23.37),
                          (16.26,-32,23.1),(10.62,-38,23.9),(4.,-41.1,24.4),(0,-41.7,24.3)):
                edge.append((s*x,y,z-k*1.1,.54+.26*k,.49+.22*k))
            m.loft(edge,c,12,stride=4)
    # A scattering of irregular tubercles on the dorsal skin.
    rng=Random(426)
    for j in range(195):
        y=rng.uniform(-5.,24.)
        x=rng.uniform(-13.,13.)
        z=36.54-.0048*(y-3.)**2-.068*y-16.*(1.-sqrt(max(.001,1.-(x/19.)**2)))
        r=rng.uniform(.33,1.01)
        m.oval((x,y,z),(r,r*1.26,.57*r),_tint(stipple(0,1.3,(x,y,z)),.9),sides=7)
    whole=part('背纹、鼓膜、颌线',m)
    m=_Model()
    m.oval((0,-19.3,17),(15.7,18.15,9.47),BONE,-.09,32)
    throat=part('呼吸',m,(0,-13,21))
    eyes=[]
    for sign in (-1,1):
        m=_Model()
        p=Vector((sign*15.95,-28.44,37.4))
        # The pupil is horizontal. A radial iris and two catches under the lid.
        d=Vector((sign*.827,-.563,.094)).normalized()
        q=d.cross(Vector((0,0,1))).normalized()
        top=q.cross(d).normalized()
        m.oval(p,(4.89,5.33,5.01),(.014,.012,.003),sides=26)
        # Tapered, mottled skin over the dorsolateral edge of the cornea.
        hood=_Model()
        for direction in (-1,1):
            arc=[]
            for i in range(19):
                a=pi*i/18.
                h=sin(a)**.64
                radius=.39+(.93 if direction>0 else .28)*h
                v=p+q*(5.11*cos(a))+top*(4.27*direction*sin(a))+d*(2.18+.31*h)
                arc.append((*v,radius,radius*.82))
            hood.loft(arc,lambda t,a,p:blend(JUNIPER,MOSS,.48+.33*cos(p.y*1.75)+.21*sin(a)),10)
        part('眼睑',hood)
        base=len(m.v)
        for j,(r,depth) in enumerate([(0.,5.35),(.66,5.11),(.685,5.06),(.78,4.69),(.94,4.15),(1.,3.52)]):
            for i in range(60):
                a=i*tau/60
                width=4.46*r
                pos=p+q*(width*cos(a))+top*(width*sin(a)*(.53 if j<3 else .89))+d*depth
                tone=rng.uniform(.44,1.33)*(.8-.22*sin(a)+.16*cos(17*a))
                c=(.004,.004,.002) if j<2 else (_tint(GOLD,tone) if j<=4 else SLATE)
                m.v.append(pos)
                m.c.extend((*c,1.))
                if j:
                    k=base+60*j+i
                    l=base+60*j+(i+1)%60
                    m.f.append((k-60,l-60,l,k))
        for off,v,r in [(-1.6,1.62,.38),(-.66,1.98,.19)]:
            m.oval(p+q*off+top*v+d*4.88,(r,r,r),(.83,.86,.69),sides=10)
        eyes.append(part('金瞳',m,p,True))
    limbs=[]
    for s in (-1,1):
        def bars(name,profile):
            m=_Model()
            def hue(t,a,p):
                spots=sin(6.27*pi*t+.82*cos(2*a)+.47*s)+.43*sin(7.*a+sin(13*t))
                c=blend(MOSS,(.023,.049,.013),(spots-.27)*2.1)
                return blend(c,LEMON,(.09-.085*cos(a))*(1.-ease(spots)))
            m.loft([(0,0,-t*10,w,h) for t,w,h in profile],hue,33,stride=11)
            ob=part(name,m)
            ob.rotation_mode='QUATERNION'
            return ob
        def digits(rear):
            m=_Model()
            for i in range(5 if rear else 4):
                a=(i-(2 if rear else 1.5))*.325
                dx=sin(a)*s
                dy=-cos(a)
                length=(16.4 if rear else 12.)*(1.-.63*abs(a))
                r=1.06 if rear else .84
                m.loft([(0,1,0,1.72,1.14),(dx*length*.5,dy*length*.51,.6,r,r),
                        (dx*length*.87,dy*length*.87,-.15,r*.71,r*.65),
                        (dx*length,dy*length,-.43,.64*r,.53*r)],(.32,.352,.089),11)
                m.oval((dx*length,dy*length,-.25),(1.21*r,1.39*r,.72*r),(.367,.317,.073))
            m.oval((0,.73,.12),(3.72,5.21,1.71),(.231,.254,.058),sides=14)
            return part('后趾' if rear else '前趾',m)
        fore=bars('肱',[(-.24,1,1),(-.1,4.7,5.2),(.41,4.5,4.05),(.95,3.22,3.67),(1.14,1.31,1.)])
        front=bars('前臂',[(-.17,1,1),(.14,3.83,3.92),(.52,3.,3.2),(1,2.1,2.03),(1.14,1.2,1.31)])
        thigh=bars('后股',[(-.26,2,2),(-.05,7.,6.4),(.421,8.6,9.4),(.87,6.1,6.79),(1.13,3.2,4.)])
        hind=bars('胫',[(-.14,1.74,2.),(.07,5.87,6.1),(.52,5.38,5.04),(.91,3.86,3.82),(1.11,1.,1.)])
        ankle=bars('跖',[(-.18,1.25,1.23),(-.01,3.31,3.61),(.31,2.48,2.47),(.98,2.27,2.18),(1.14,.65,.65)])
        limbs.append((s,fore,front,thigh,hind,ankle,digits(False),digits(True)))
    return root,throat,eyes,limbs


def motion(rig):
    import story
    root,throat,eyes,limbs=rig
    animated=set()
    def stamp(ob,prop,val):
        setattr(ob,prop,val)
        ob.keyframe_insert(prop,frame=f)
        animated.add(ob)
    def fit(ob,a,b):
        v=b-a
        stamp(ob,'location',a)
        stamp(ob,'rotation_quaternion',FRONT.rotation_difference(v.normalized()))
        stamp(ob,'scale',(1.,1.,v.length/10))
    # Vertical velocity follows the free-flight duration and landing height.
    # The second impact is followed by a short underwater glide.
    for f in range(2163,2278):
        t=f/24.
        j=f>=2220
        start=2230 if j else 2205
        stop=2240 if j else 2212
        a,b=(B,C) if j else (A,B)
        dt=(stop-start)/24
        u=max(0,min(1,(f-start)/(stop-start)))
        pos=a.lerp(b,u)
        pos.z+=4.905*dt*dt*u*(1-u)
        squeeze=pulse(f,start-6,start-2,start-1,start+1)
        absorb=pulse(f,stop-1,stop+1,stop+2,stop+6)
        if f>=2240:
            elapsed=(f-2240)/24.
            along=(1-exp(-4.6*elapsed))
            pos+=Vector((.146*along,.147*along,-.181*along))
        bend=.76*sin((.45-u)*pi)*sin(pi*u)**.62
        tilt=.29*pulse(f,start-1,start+1,start+1.25,start+4)
        pitch=-bend-tilt+.055*squeeze+.061*absorb
        if f>=2236:pitch+=.85*ease((f-2236)/4)
        if f>2241:pitch*=1-ease((f-2241)/5)
        pos.z-=.0044*(squeeze+absorb)
        pos.z+=.00038*sin(t*10)
        yaw=1.123+.532*ease((f-2198)/8)-.261*ease((f-2213)/7)+.727*ease((f-2223)/7)
        stamp(root,'location',pos)
        stamp(root,'rotation_euler',(pitch,.032*sin(t*7),yaw))
        opened=1.-.89*max(pulse(f,2196,2197,2197.3,2199),pulse(f,2211,2212,2212.2,2214),
                         pulse(f,2237,2240,2242,2244))
        for eye in eyes:stamp(eye,'scale',(1.,1.,opened))
        breath=.24*(.5+.5*sin(13.8*t))+.17*pulse(f,2214,2217,2219,2224)
        stamp(throat,'scale',(1.+breath*.36,1.,.93+breath))
        fore=pulse(f,start-1,start+1.7,stop-1,stop+1)
        out=pulse(f,start-.66,start+1.25,stop-3,stop+.5)
        if f>2239:out=1.-.54*sin((f-2239)*.29)**2
        for s,arm,hand,leg,shin,ankle,fingers,toes in limbs:
            def v(x,y,z):return Vector((s*x,y,z))
            def pose(rest,full,amt):return v(*rest).lerp(v(*full),amt)
            shoulder=v(13.1,-9,22)
            elbow=pose((24.6,2.6,12.4),(22.6,-24.,20.2),fore)
            wrist=pose((24.4,-13.7,2),(19.5,-41.,16.),fore)
            hip=v(10.,26.,16.)
            knee=pose((24.3,2.3,15.8),(20.,53.,10.4),out)
            heel=pose((26.,35.,8.3),(18.,84.,5.),out)
            palm=pose((27.,17.9,2),(14.,99.,1.3),out)
            knee+=v(11.8,-1.,-8.5)*sin(out*pi)
            tension=squeeze+absorb
            elbow+=v(3.5,2.,2.)*tension
            knee+=v(2.2,-2.,2.)*tension
            wrist.z+=tension*4.4
            palm.z+=tension*4.4
            fit(arm,shoulder,elbow)
            fit(hand,elbow,wrist)
            stamp(fingers,'location',wrist)
            stamp(fingers,'rotation_euler',(.15*fore,0,.246*s))
            fit(leg,hip,knee)
            fit(shin,knee,heel)
            fit(ankle,heel,palm)
            stamp(toes,'location',palm)
            stamp(toes,'rotation_euler',(.03-.15*out,0,s*(.45+2.64*out)))
    for ob in animated:story.linear(ob)


def shoal():
    """A shelf of weathered gritty stone protruding through the real pond."""
    rng=Random(634)
    rand=rng.uniform
    mats=[land.soil(k,.398,t,.35) for k,t in [
        ('lichen_rock',(.65,.711,.52)),('mossy_rock',(.78,.82,.64))]]
    def outcrop(top,rx,ry,depth,i):
        v,faces=[],[]
        n=64
        for j in range(23):
            u=j/22.
            a=.012+u*(pi-.024)
            for k in range(n):
                theta=tau*k/n
                r=sin(a)**.78*(1.+.12*cos(theta*3+i)+.042*sin(theta*7-3*i))
                x=rx*r*cos(theta)
                y=ry*r*sin(theta)
                z=-depth*(1.-max(-1.,min(1.,1.11*cos(a))))
                fac=ease((sqrt(x*x+y*y)-.046)/.055)
                scatter=land.fb((top.x+x)*31,(top.y+y)*31,z*27)
                z+=(.00057+.008*fac)*scatter
                z+=.0049*fac*sin(theta*3.1+.84)*r
                v.append((x,y,z))
                if j:
                    p=j*n+k
                    q=j*n+(k+1)%n
                    faces.append((p-n,p,q,q-n))
        faces.extend([tuple(range(n)),tuple(reversed(range(len(v)-n,len(v))))])
        ob=land.mesh('池岸 · 湿石',v,faces,mats[i%2])
        ob.location=top
    outcrop(A,.145,.117,.096,0)
    outcrop(B,.106,.092,.099,1)
    for i in range(28):
        x=rand(-18.37,-17.46)
        y=rand(89.49,89.865)
        s=rand(.019,.082)
        if min((Vector((x,y,p.z))-p).length for p in [A,B])<s+.081:continue
        z=max(-.142,basin.height(x,y)+s*rand(.46,1.13))
        outcrop(Vector((x,y,z)),s,s*rand(.58,.93),s*.74,i)
    # Small sedges, gold seed heads and the soft green filaments at the edge.
    mats=[land.material('春草 · 水莎',c) for c in [
        (.069,.129,.022),(.138,.216,.033),(.26,.345,.035),(.38,.44,.105),
        (.29,.138,.016),(.621,.356,.048)]]
    for j,(x,y,r) in enumerate(((-18.09,89.8,.216),(-17.614,89.982,.112),
                    (-18.014,89.71,.140),(-17.831,89.917,.162),
                    (-17.821,89.706,.102),(-17.32,89.927,.158),
                    (-17.49,89.694,.121),(-17.65,89.79,.099))):
        vs,fs,ids=[],[],[]
        z=POOL-.021
        for b in range(22):
            a=tau*rng.random()
            length=r*rand(.53,1.49)
            axis=Vector((cos(a),sin(a),0))
            across=Vector((-sin(a),cos(a),0))
            radius=rand(.011,.041)
            base=axis*radius
            bloom=rng.random()<.11
            droop=rand(.19,.79) if not bloom else .22
            w=rand(.0012,.0046) if not bloom else .0018
            c=rng.randrange(4)
            n=10
            for k in range(n+1):
                u=k/n
                p=base+axis*length*droop*(.4*u+u*u*.52)
                p.z=length*(u-.61*droop*u**3)
                width=w*(1-(.56 if bloom else .997)*u**2)
                q=across*width
                i=len(vs)
                vs.extend((p-q,p+axis*.26*width,p+q))
                if k:
                    fs.extend(((i-3,i-2,i+1,i),(i-2,i-1,i+2,i+1)))
                    ids.extend((c,min(3,c+1)))
            if bloom:
                # Connected tapering seed head. A previous pass left tiny
                # regular, disjoint triangles against the water.
                for k in range(12):
                    center=p+Vector((.00061*cos(k*2.38),.00061*sin(k*2.38),.00124*k))
                    grain=rand(.00125,.00188)
                    for h in range(5):
                        u=h/4.
                        width=grain*(.27+.73*sin(pi*u))
                        for b0 in range(7):
                            a0=tau*b0/7
                            vs.append(center+Vector((width*cos(a0),width*sin(a0),u*.00305)))
                        if h:
                            ii=len(vs)-7
                            for l in range(7):
                                i1=ii+l
                                i2=ii+(l+1)%7
                                fs.append((i1-7,i2-7,i2,i1))
                                ids.append(4+int(h>=3 and k%3==1))
        patch=land.mesh('美池 • 菖蒲 · 近景',vs,fs,mats,True,ids)
        patch.location=(x,y,z)
    # Floating leaves with a radial notch, cupped rim and spoke veins.
    for j in range(3):
        m=_Model()
        for _ in range(112):
            x,y=rand(-18.3,-17.18),rand(89.86,90.64)
            if ((x-C.x)**2+(y-C.y)**2)<.128**2:continue
            if cos(25*x)+sin(19*y)<-.26:continue
            r=rand(.005,.019)
            a=rand(0,tau)
            center=Vector((x,y,POOL+.00045+rand(.0,.00094)))
            for k in range(21):
                angle=a+tau*(k/21.)
                for h,t in enumerate((.01,.37,.76,1.)):
                    u=angle+.06*sin(k*3.)
                    d=.83+.038*rand(-1,1)
                    point=center+Vector((cos(u),sin(u)*d,.02+.105*t*t+.039*sin(3*u)))*r*t
                    m.v.append(point-Vector((-17.71,90.15,POOL)))
                    col=blend((.057,.141,.025),(.207,.274,.048),t*.77+.15*sin(k*.8))
                    m.c.extend((*_tint(col,1.19 if k%3==1 else 1),1.))
                    if h and k:
                        i=len(m.v)-1
                        m.f.append((i-5,i-4,i,i-1))
        mesh=m.build('浮萍 · 南汀')
        mesh.materials[0]=skin('春草 · 萍叶',.41)
        leaf=land.place('浮萍 · 南汀',mesh,(-17.71,90.15,POOL))
        import orchard
        def drift(t):
            return (0.,0.,.026*sin(t+3*j)),(.013*sin(t+j),.018*sin(t*2.-j),0.)
        orchard._breeze(leaf,(0,0,0),0,1,drift,172+21*j)


def build():
    shoal()
    motion(body())


def track(frame):
    # A measured pan, starting fractionally before each jump. A softer vertical
    # response keeps the edge of the stone in view after take-off.
    t=(frame-2191)/66.
    a=ease((frame-2197)/23)
    b=ease((frame-2222)/27)
    tilt=.047*pulse(frame,2203,2208,2209,2215)+.118*pulse(frame,2228,2234,2236,2242)
    mark=A+Vector((.04+.164*a+.232*b,.019+.023*a+.161*b,.029-.019*a-.045*b+tilt))
    eye=Vector((-17.621+.182*t,89.067-.136*t,.277-.051*t))
    return eye,mark

"""湿岩、岩生植物与溪源。The two portals are the ends of one mesh-lined pass."""
from math import sin, cos, pi, tau, exp, sqrt
from random import Random

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import terrain as t

V = Vector

def rill(y):
    # Downstream from the right-hand seep. Rolls past the gravel to the creek.
    x = 1.82 + .093*sin(4.4*y) + .035*sin(8*y) - .106*(41.72-y)
    z = .34 + min(.0, (y-41.)*.26) + .016*sin(y*9.1) + (y-41.)*.044
    return x, z

def bank(x,y,z):
    if 39<=y<=42.36:
        u,h=rill(y)
        dist=abs(x-u)
        return z - .143*exp(-dist*dist*12.)
    return z

class Patch:
    def __init__(self):
        self.p=[]
        self.faces=[]
        self.ids=[]
    def face(self,idx,ids):
        self.faces.append(tuple(ids))
        self.ids.append(idx)
    def twig(self,path,r,idx=0,n=5):
        for i,point in enumerate(path):
            a=(path[min(len(path)-1,i+1)] - path[max(i-1,0)]).normalized()
            if not i:
                b=a.orthogonal().normalized()
            c=a.cross(b).normalized()
            b=c.cross(a)
            k=len(self.p)
            self.p.extend(point+r[i]*(b*cos(j*tau/n)+c*sin(j*tau/n)) for j in range(n))
            if i:
                for j in range(n):
                    h=(j+1)%n
                    self.face(idx,(k+j-n,k+h-n,k+h,k+j))
    def leaf(self,a,b,w,idx):
        # A slightly cupped oval, central crease and an asymmetric tip.
        k=len(self.p)
        length=(b-a).length
        d=V((0,0,-length*.13))
        self.p.append(a)
        mid=a.lerp(b,.41)-d*.81
        self.p.extend([mid+w+d*.51,mid,mid-w+d*.66,
                       a.lerp(b,.75)+w*.6,a.lerp(b,.76)-d*.65,
                       a.lerp(b,.72)-w*.56,b])
        for f in [(0,1,2),(0,2,3),(1,4,5,2),(2,5,6,3),(4,7,5),(5,7,6)]:
            self.face(idx,[i+k for i in f])
    def build(self,label,mats):
        return t.mesh(label,self.p,self.faces,mats,True,self.ids)

def overhang(rear):
    rng=Random(5101+rear)
    rnd=rng.uniform
    # Anchor each sprig to the evaluated surface instead of a generic plane.
    lip=bpy.data.objects['天光 • 洞缘'+('.001' if rear else '')]
    canopy=BVHTree.FromObject(lip,bpy.context.evaluated_depsgraph_get())
    roots=Patch()
    sgn=1 if rear else -1
    top=4. if rear else .34
    h=V((0,sgn,0))
    def start(x,z):
        return canopy.ray_cast((x,71. if rear else 36.,z),-h,9.)[0]
    colors=[t.material('山木 • 垂根',(.076,.043,.020),.87)]
    for c in ((.032,.093,.01),(.076,.171,.031),(.141,.244,.05),(.19,.31,.047),(.098,.153,.047)):
        colors.append(t.material('春草 • 岩生藤',c,.54))
    for i in range(98 if not rear else 52):
        x=rnd(-4.9,4.61)
        z=top+rnd(1.18,3.48)
        if -1.75<x<1.03:z=top+rnd(2.44,3.14)
        base=start(x,z)
        if not base:continue
        length=rnd(.24,1.18)
        if abs(x+.3)<.87:length*=.51
        twist=rnd(0,tau)
        green=rng.random()<.73
        curve=[]
        width=rnd(.004,.016)
        for j in range(16):
            u=j/15
            a=sin(u*6.+twist)
            p=base+V((u*.19*a,sgn*(.188*sqrt(u)+.04*u*cos(u*6.1+twist)),-u*length))
            if not j:p-=h*.104
            curve.append(p)
            if green and j and rng.random()<.85:
                side=(-1)**j
                angle=twist+j*2.431
                ax=V((cos(angle),sgn*rnd(.15,.78),rnd(-1.05,.19)))
                mag=rnd(.047,.142)*(.46+.54*sin(pi*u))
                tip=p+ax*mag
                w=V((sin(angle),-.49,rnd(-.36,.42))).normalized()*mag*.29
                roots.leaf(p,tip,w,rng.randint(1,5))
            if j>4 and j<12 and rng.random()<.147:
                d=V((rnd(-.11,.11),sgn*.051,rnd(-.27,-.11)))
                roots.twig([p,p+.47*d+h*.044,p+d],[.003,.002,.00035])
        roots.twig(curve,[.00047+width*(1.-j/15)**1.43 for j in range(16)])
    roots.build('攀缘 • 穴外' if not rear else '攀缘 • 穴内',colors)
    # Polypody fronds. They grow out from the rock face and then turn down.
    for i in range(43):
        x=rng.choice((-1,1))*rnd(1.2,4.7)-.26
        z=top+rnd(.18,3.6)
        if i%2:z=top+rnd(2.66,3.81)
        q=start(x,z)
        if q is None:continue
        o=t.place('蕨 • 崖隙',rng.choice(t.scans['fern_02']),q-.029*h,rnd(.33,1.59))
        o.rotation_euler=(rnd(.43,1.07)*-sgn,rnd(-.29,.29),rnd(-.61,.61))
        if not rear and i%4==0 and abs(x)>2.7:
            # Sink the central body into the wall to avoid free-floating stones.
            p=q-h*.087
            t.place('风化 • 岩棱',rng.choice(t.scans['rock_moss_set_01']),p,
                    (rnd(.31,.72),rnd(.11,.21),rnd(.17,.37)),rnd(-.18,.18))

def cascade():
    from cast import loop_keys
    rng=Random(1599)
    rnd=rng.uniform
    # Broad shelves with the upper spring at a shadowed seam.
    for x,y,z,w,d,h in [(1.916,42.38,1.89,.76,.32,.325),(2.26,42.41,1.42,.48,.29,.71),
                         (1.42,42.57,1.24,.41,.24,.88),(1.88,42.12,.84,.69,.31,.57),
                         (1.77,41.81,.48,.48,.157,.26),(1.85,41.7,.33,.66,.33,.22)]:
        t.place('泉眼 • 湿岩',rng.choice(t.scans['rock_moss_set_01']),(x,y,z),(w,d,h),rnd(-.18,.18))
    for x,y,z,mag in [(1.77,42.12,1.84,.72),(2.24,42.14,1.92,.47),(1.53,42.21,1.94,.64),
                       (1.34,42.23,.81,1.),(2.19,41.87,.47,.98),(1.52,41.76,.5,.88)]:
        t.place('苔泉 • 伏蕨',rng.choice(t.scans['fern_02']),(x,y,z),mag,rnd(0,tau))
    for k in range(44):
        y=rnd(39.44,41.62)
        x,z=rill(y)
        x+=rng.choice((-1,1))*rnd(.11,.63)
        t.place('滩边 • 砾',rng.choice(t.scans['rock_07']),(x,y,z-rnd(.01,.095)),rnd(.24,1.62),rnd(0,tau))
        if k%4==0:
            t.place('泉眼 • 石蕨',rng.choice(t.scans['fern_02']),(x,y,z-.054),rnd(.53,1.53),rnd(0,tau))
    water=t.material('泉流 • 碎玉',(.127,.199,.157),.108)
    bs=water.node_tree.nodes['Principled BSDF']
    bs.inputs['IOR'].default_value=1.333
    bs.inputs['Transmission Weight'].default_value=.62
    bs.inputs['Coat Weight'].default_value=.43
    foamy=t.material('泉沫 • 微澜',(.46,.534,.49),.26)
    def mesh_at(phase):
        m=Patch()
        rand=Random(391)
        # A lip that drains into thin lamellae and then breaks into beads.
        # A packet takes a little over half a second to fall 1.35 metres.
        g=9.81
        duration=.534
        for n in range(29):
            x0=1.852+rand.uniform(-.119,.121)
            a=tau*rand.random()
            r0=rand.uniform(.003,.012)
            vx=rand.uniform(-.086,.082)
            vy=rand.uniform(.86,1.21)
            path=[];rr=[]
            for j in range(48):
                u=j/47
                age=duration*u
                w=phase-4.43*u+a
                # Each particle keeps the horizontal velocity it had at the lip.
                x=x0+age*(vx+.045*sin(w))+.003*sin(3*w+.53*a)
                y=42.49-.337*min(1.,u*6.)-age*(vy+.074*cos(3*w))+.023*sin(a)
                z=1.75-g*age*age*.5
                path.append(V((x,y,z)))
                breakup=max(0.,min(1.,1.06-1.23*u+.39*sin(3*w)+.23*cos(9*w+1.24*a)))
                rr.append(.00011+r0*(1.42-.72*u)*breakup*(1.+.27*sin(7*w)))
            m.twig(path,rr,0,5)
        for n in range(360):
            # Each tiny ellipsoid has its long axis along the instantaneous
            # velocity vector. Taper to zero for the two samples around reset.
            u=(phase/tau+rand.random())%1
            age=u*duration
            a=tau*rand.random()
            x0=1.852+rand.uniform(-.113,.121)
            vx=rand.uniform(-.16,.155)
            vy=rand.uniform(.94,1.24)
            x=x0+vx*age
            y=42.151-vy*age+.021*sin(a)
            z=1.75-.5*g*age*age
            p=V((x,y,z))
            r=rand.uniform(.0016,.0054)*max(.00001,min(1.,(min(u,1.-u)-.043)*18))
            d=V((vx,-vy,-age*g)).normalized()*(r*(1.64+1.74*u))
            m.twig([p-d,p,p+d],[.029*r,r,.029*r],n%9==0,4)
        for n in range(72):
            # Droplets just above the lower pool. Scale to zero at the wrap.
            x0=1.86+rand.uniform(-.16,.14)
            y0=41.55+rand.uniform(-.11,.16)
            u=(phase/tau+rand.random())%1
            v=rand.uniform(.045,.22)
            vx=rand.uniform(-.23,.21)
            vy=rand.uniform(-.38,.08)
            p=V((x0+vx*u,y0+vy*u,.364+4*v*u*(1-u)))
            a=V((vx,vy,v*4*(1-2*u))).normalized()
            r=rand.uniform(.002,.009)*max(.0001,min(1.,(min(u,1.-u)-.043)*18))
            m.twig([p-a*r*2,p,p+a*r*2],[r*.04,r,r*.04],1,4)
        return m
    first=mesh_at(0)
    flow=first.build('分泉 • 飞珠',[water,foamy])
    loop_keys(flow,[first.p]+[mesh_at(tau*j/26).p for j in range(1,26)]+[first.p],13,'涓滴')
    # Ripples on the sloping apron of water, running right to the stream.
    def sheet(u,v):
        y=41.74-2.46*v
        x,z=rill(y)
        side=u*2-1
        spread=.306+.062*sin(12.*v)+.044*t.fb(u,v*3)
        return x+spread*side,y,z-.036-.058*side**4+.012*t.fb(u*6.,v*29.)
    t.grid('泉脉 • 归溪',21,83,sheet,water)
    for j in range(13):
        y=rnd(39.9,41.55)
        x,z=rill(y)
        t.place('濯石',rng.choice(t.scans['rock_07']),(x+rnd(-.23,.23),y,z-.102),rnd(.48,.89),rnd(0,tau))

def brow_ferns():
    """Small hanging spleenworts and root filaments at the stream portal."""
    stone=bpy.data.objects['泉脉 • 眉石']
    # First row is the actual free edge, stored in increasing x order.
    rim=[]
    for vertex in stone.data.vertices:
        if rim and vertex.co.x<rim[-1].x:break
        rim.append(vertex.co.copy())
    mats=[t.material('山木 • 湿岩须根',(.047,.021,.011),.71)]
    mats.extend(t.material('春草 • 石生小蕨',c,.47) for c in
                ((.039,.115,.022),(.063,.192,.035),(.15,.249,.031),(.146,.205,.038)))
    rng=Random(3298)
    rnd=rng.uniform
    for x,radius,count in [(-1.09,.231,4),(-.774,.105,2),(-.216,.273,4),
                           (-.146,.118,2),(.183,.214,3)]:
        org=min(rim,key=lambda q:abs(q.x-x))
        cluster=Patch()
        for k in range(count):
            length=radius*(1.-.53*k/count)
            right=(-1 if k%2 else 1)
            turn=right*rnd(.23,.88)
            bend=rnd(.47,1.36)
            spin=rnd(-.18,.13)
            def point(s):
                return length*V((turn*(1.08*s-.47*s*s)+spin*sin(4.1*s),
                                -bend*(.25*s+.25*sin(2.05*s)),.08*s-.94*s**1.49))
            path=[point(j/14) for j in range(15)]
            path[0]=V((0,.004,.026))
            cluster.twig(path,[.00027+.0021*(1.-j/14) for j in range(15)])
            for j in range(3,15):
                s=j/15
                a=point(s)
                across=V((1.,spin*2.,turn*.75)).normalized()
                axis=(point(s+.035)-a).normalized()
                for direction in (-1,1):
                    start=a+axis*length*.014*direction
                    size=length*(.094+.053*sin(pi*s))*(1.-.74*s*s)*rnd(.83,1.16)
                    delta=(direction*across+(.37+.87*s*s)*axis).normalized()
                    tip=start+delta*size+V((0,rnd(-.31,.04)*size,-.07*size))
                    cluster.leaf(start,tip,axis*size*.19,rng.randrange(1,5))
        for sign in (-1,1):
            extent=radius*rnd(.72,1.2)
            twist=V((sign*.017,-.012,0))
            pts=[V((.0,.006,.017))]
            for j in range(1,15):
                u=j/14
                pts.append(twist*(.1+u)+V((.005*sin(u*11),-.029*sin(u*2.41),-extent*u)))
            cluster.twig(pts,[.00022+.00133*(1.-j/14) for j in range(15)],n=4)
        obj=cluster.build('石隙 • 羽蕨',mats)
        obj.location=org

def build():
    if bpy.context.scene.get('willow_landing'):brow_ferns()
    overhang(False)
    overhang(True)
    cascade()

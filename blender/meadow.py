"""Creekside detail for 芳草鲜美 and the wayfinding stone.

Everything is planted at the creek mesh. No camera-facing elements.
"""
from math import sin,cos,tau,pi,exp
from random import Random
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import terrain as t
import orchard
from spring import Patch

def buttercup(seed):
    rng=Random(seed)
    m=orchard._ColorMesh()
    # Five glossy, overlapping petals with a deep ochre nectary.
    for j in range(5):
        a=tau*j/5+rng.uniform(-.13,.13)
        length=rng.uniform(.83,1.08)
        tilt=rng.uniform(.11,.36)
        for i in range(12):
            u=.5-.5*cos(i*pi/11.)
            w=(.028+.51*sin(pi*u)**.61)*(.64+.66*u)
            for k in range(13):
                v=k/6.-1.
                r=length*(u+v*.05*u-.05*exp(-27*v*v)*u**5)
                s=v*w
                h=.087+.162*u+.19*u**2-tilt*u**5+.21*s*s+.021*cos(v*5.9+j)*u**2
                h+=.012*u*sin(v*15+u*2.1+a)
                e=.95+.037*sin(v*19+2.*u)+.04*sin(2.*a)
                pale=exp(-19.5*(1-u))
                col=(e,(.213+.47*u**.57+.13*pale)*e,(.007+.037*u+.123*pale)*e)
                idx=m.part((r*cos(a)-s*sin(a),r*sin(a)+s*cos(a),h),col)
                if i and k:m.quad(idx-14,idx-13,idx,idx-1)
    up=V((0.,0.,1.))
    m.dot(V((0,0,.112)),up,.261,.115,(.48,.243,.012),14)
    for k in range(46):
        a=k*2.4
        r=.28*(k/46)**.5
        axis=V((r*cos(a),r*sin(a),.94)).normalized()
        z=.21+.115*cos(r*4.)
        p=V((axis.x,axis.y,z))
        m.dot(p-axis*.043,axis,.014,.127,(.76,.35,.009),4)
        m.dot(p+axis*.082,axis,.028,.04,(.98,.618,.025),7)
    return m

def build():
    scene=bpy.context.scene
    ground=BVHTree.FromObject(scene.objects['武陵 • 溪滩'],bpy.context.evaluated_depsgraph_get())
    grasses=[t.material('春草 • 细叶',c,.45) for c in [
        (.024,.087,.008),(.053,.149,.014),(.101,.211,.026),(.181,.284,.035),
        (.272,.302,.058),(.452,.381,.086),(.177,.323,.036),(.298,.402,.083)]]
    grasses.append(t.material('露滴 • 岸草',(.317,.414,.32),.026))
    dew=grasses[-1].node_tree.nodes['Principled BSDF']
    dew.inputs['IOR'].default_value=1.334
    dew.inputs['Transmission Weight'].default_value=.95
    proto=[buttercup(84+j) for j in range(5)]
    pink=[]
    for j in range(3):
        blossom=orchard._ColorMesh()
        orchard._petal(blossom,0,1,.102,.024,j*1.17,False)
        pink.append(blossom)
    def plant(x,y,scale,seed,hero=False):
        rng=Random(seed)
        rnd=rng.uniform
        z=ground.ray_cast((x,y,4.),(0,0,-1))[0].z
        pivot=V((x,y,z))
        leaf=Patch()
        head=orchard._ColorMesh()
        drops=8
        def floor(dx,dy):
            hit=ground.ray_cast((x+dx,y+dy,4.),(0,0,-1))[0]
            return V((dx,dy,hit.z-z-.009))
        def bead(point,r):
            for j in range(7):
                angle=(j/6-.5)*pi
                for k in range(11):
                    a=k*tau/11
                    n=len(leaf.p)
                    leaf.p.append(point+r*V((cos(angle)*cos(a),cos(angle)*sin(a),.86*sin(angle))))
                    m=n-10 if k==10 else n+1
                    if j:leaf.face(drops,(n-11,m-11,m,n))
        for i in range(69 if hero else 24):
            root=floor(rnd(-.27,.356)*scale,rnd(-.307,.303)*scale)
            if z+root.z<-.015:continue
            for k in range(rng.randrange(5,10)):
                h=rnd(.101,.297)*scale
                dry=rng.random()<.12
                idx=rng.choice([4,5]) if dry else rng.choice([0,1,1,2,2,3,6])
                r=root+V((rnd(-.021,.021),rnd(-.027,.027),-.008))
                width=rnd(.006,.017)*scale
                theta=rnd(0,tau)
                pitch=rnd(.15,1.57)
                forward=V((cos(theta),sin(theta),0.))
                side=V((-sin(theta),cos(theta),0.))
                for j in range(13):
                    u=j/12
                    up=V((0,0,1))
                    lean=h*pitch*u**1.49*.63
                    height=h*u*(1.-.264*pitch*pitch*u*u)
                    mid=r+forward*lean+up*height
                    w=width*(.777+.42*u)*(.018+1.-u**2)**.84
                    tangent=side*cos(u*1.52)+forward*sin(u*1.52)
                    vein=w*(forward*.283+.12*up)
                    n=len(leaf.p)
                    leaf.p.extend([mid-w*tangent,mid+vein,mid+w*tangent])
                    if j:
                        leaf.face(idx,(n-3,n-2,n+1,n))
                        leaf.face(idx if j<7 or idx in (4,5) else min(7,idx+1),(n-2,n-1,n+2,n+1))
                    if hero and 5<j<11 and rng.random()<.03:
                        rad=rnd(.00088,.00273)
                        bead(mid+vein+up*rad*.56,rad)
        # Stalks from the same root share anchor and motion with their flowers.
        for j in range(21 if hero else 9):
            a=rnd(0,tau)
            dx,dy=rnd(-.19,.24)*scale,rnd(-.27,.25)*scale
            h=rnd(.117,.342)*scale
            if j==0 and hero:dx,dy,h=.018,-.011,.248
            base=floor(dx,dy)
            if z+base.z<.006:continue
            v=V((cos(a),sin(a),0.))
            def stem(u):
                return base+v*(sin(2.43*u)*h*.23)+V((0.,0.,h*u))
            leaf.twig([stem(k/12) for k in range(13)],[scale*(.0019-.00085*k/12) for k in range(13)],2,6)
            for k in [.28,.51,.7]:
                length=rnd(.029,.072)*scale
                w=V((v.y,-v.x,-.12))*length*.26
                leaf.leaf(stem(k),stem(k)+(v+V((0,0,.44)))*length,w,rng.randrange(2,5))
            normal=V((rnd(-.91,-.137),rnd(-.8,.485),rnd(.56,.96))).normalized()
            head.add(rng.choice(proto),stem(1.),normal,rnd(.013,.024)*scale,rnd(0,tau),
                    (rnd(.88,1.01),rnd(.77,1.18),rnd(.79,1.14)))
        if hero:
            for j in range(12):
                root=floor(rnd(-.22,.19),rnd(-.265,.24))
                if z+root.z>=.002:
                    root.z+=.018
                    head.add(rng.choice(pink),root,V((-.31,.06,.93)).normalized(),rnd(.67,1.21),rnd(0,tau),(1.,1.,1.))
        grass=leaf.build('芳草 • 叶脉与露水',grasses)
        flowers=head.build('芳草 • 溪黄花',scene.collection)
        anchor=t.place('芳草 • 一簇',None,pivot)
        for ob in (grass,flowers):
            if ob:ob.parent=anchor
        def lean(q):
            return ((.018*sin(q+seed),.044*sin(q+seed+.81)+.017*sin(q*3+.52),.008*cos(q+.41)),(0,0,0))
        orchard._breeze(anchor,(0,0,0),0,1,lean,rng.randrange(71,98))
    for i,(x,y,mag) in enumerate([(6.61,1.49,1.),(6.75,1.93,.85),(6.45,1.01,.93),(6.93,1.59,1.14),
                                 # Around the wayfinding stone, including room for the
                                 # longest blades to bend in a gust. Keep seed order.
                                 (9.04,23.34,.77),(8.24,25.26,1.02),(9.37,24.6,1.26),
                                 (-7.51,-4.59,.94),(-7.44,-4.13,1.2),(7.21,2.31,.84)]):
        plant(x,y,mag,300+i,i==0)

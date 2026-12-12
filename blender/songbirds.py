"""A male yellow-bellied tit, Pardaliparus venustulus, on the pond tree.

Bird sections, feather tracts, joints and the final twig are drawn in mm.
Mesh and pose coordinates are converted to metres on insertion, including
child transforms, so all exported animation matrices are rigid.
"""
from math import sin, cos, pi, tau, sqrt, atan2, radians
from random import Random

import bpy
import numpy as np
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
import orchard
import wind


TREE = V((-14, 97, -.08))
FORK = V((-14.5609, 95.8612, 2.2116))
PERCH = V((-15.721, 95.325, 2.108))
TURN = .31
UP = V((0,0,1))
CROWN = V((.018,.028,.041))
CHALK = V((.93,.87,.72))
SULPHUR = V((.899,.639,.05))
FLIGHT = V((.044,.062,.082))


def _joint(name,parent,pos):
    o=bpy.data.objects.new('山雀 · '+name,None)
    bpy.context.scene.collection.objects.link(o)
    o.empty_display_size=.005
    o.parent=parent
    o.location=V(pos)*.001
    return o


def _material(name):
    if mat:=bpy.data.materials.get('山雀 · '+name):
        return mat
    mat=bpy.data.materials.new('山雀 · '+name)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    bs=nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value={'羽毛':.74,'瞳':.215,'喙':.46,'趾':.621}.get(name,.65)
    if name=='羽毛':
        bs.inputs['Sheen Weight'].default_value=.1
        bs.inputs['Sheen Roughness'].default_value=.76
    col=nodes.new('ShaderNodeVertexColor')
    col.location=(-500,300)
    col.layer_name='雀色'
    mat.node_tree.links.new(col.outputs[0],bs.inputs['Base Color'])
    return mat


class _Part:
    def __init__(self):
        self.v,self.f,self.rgb=[],[],[]

    def put(self,p,c):
        self.v.append(p)
        self.rgb.append(c)
        return len(self.v)-1

    def strip(self,prev,cur,closed=False):
        for i in range(0 if closed else 1,len(cur)):
            self.f.append((prev[i-1],prev[i],cur[i],cur[i-1]))

    def pipe(self,path,radii,color,n=9):
        path=list(map(V,path))
        for k,p in enumerate(path):
            axis=(path[min(k+1,len(path)-1)]-path[max(0,k-1)]).normalized()
            if not k:
                u=axis.orthogonal().normalized()
            v=axis.cross(u).normalized()
            u=v.cross(axis)
            ring=[]
            for j in range(n):
                a=tau*j/n
                tint=color[k] if isinstance(color,list) else color
                ring.append(self.put(p+(u*cos(a)+v*sin(a))*radii[k],tint))
            if k:self.strip(prev,ring,True)
            prev=ring

    def build(self,name,parent,material='羽毛',offset=(0,0,0)):
        xyz=(np.asarray(self.v,dtype='f')-np.asarray(offset,dtype='f'))*.001
        m=bpy.data.meshes.new('山雀 · '+name)
        m.from_pydata(xyz,[],self.f)
        m.polygons.foreach_set('use_smooth',np.ones(len(self.f),dtype=bool))
        m.materials.append(_material(material))
        m.update()
        rgba=np.ones((len(xyz),4),dtype='f')
        rgba[:,:3]=self.rgb
        attr=m.color_attributes.new(name='雀色',type='FLOAT_COLOR',domain='POINT')
        attr.data.foreach_set('color',rgba.ravel())
        # Plumage grain follows the moving surface in both renderers.
        uv=xyz[:,[0,2]]*np.array([1.85,4.6],dtype='f')
        uv[:,0]+=xyz[:,1]*.644
        uv[:,1]-=xyz[:,0]*2.07
        ids=np.empty(len(m.loops),dtype='i')
        m.loops.foreach_get('vertex_index',ids)
        m.uv_layers.new(name='羽轴').uv.foreach_set('vector',uv[ids].ravel())
        ob=bpy.data.objects.new(m.name,m)
        bpy.context.scene.collection.objects.link(ob)
        ob.parent=parent
        return ob


def _clip(x):
    return max(0,min(x,1.))


def _profile(rows,z):
    # Catmull-Rom sections (z, sagittal centre, half-length, half-width).
    z=max(rows[0][0],min(z,rows[-1][0]))
    k=next(i for i in range(len(rows)-1) if rows[i+1][0]>=z)
    a,b,c,d=rows[max(0,k-1)],rows[k],rows[k+1],rows[min(len(rows)-1,k+2)]
    t=(z-b[0])/(c[0]-b[0])
    return [b[j]+.5*t*(c[j]-a[j]+t*(2*a[j]-5*b[j]+4*c[j]-d[j]+
            t*(-a[j]+3*b[j]-3*c[j]+d[j]))) for j in range(1,4)]


BODY=((15,-10,.01,.01),(16,-10,8,4.1),(18,-10,17,8.3),
      (21,-9,23,12),(26,-6,27,16),(31,-2,28,18.2),(37,1,26,18.8),
      (43,3,23,17.5),(48,6.8,18.3,14.7),(52,10,13.6,11.2),
      (55,12,8,6.3),(56,13,.01,.01))
HEAD=((-13,-1,.01,.01),(-12,0,7.3,6),(-9,-.2,12,10.8),
      (-5,-.5,14.6,13.7),(0,-.6,15.9,15.1),(5,-.8,15.6,14.5),
      (9,-1.3,13.6,12.9),(12,-1.8,10.7,9.5),
      (14,-2.3,6.7,6.5),(15,-2.1,.01,.01))
HIP=V((-4,0,23))
NECK=V((12.5,0,53.45))


def _plumage(parent,head,rng):
    """Contoured breast, crown and short overlapping pointed down feathers."""
    part=_Part()
    rows=HEAD if head else BODY

    def at(a,z):
        x,rx,ry=_profile(rows,z)
        u=cos(a)
        p=V((x+rx*u,ry*sin(a),z))
        if head:
            inside=(p.x+2.3)/13.25
            upper=3.8-.241*p.x-.041*(p.x+2)**2
            lower=-8.7+6.25*inside**2+.074*p.x
            patch=min((upper-z)*1.6,(z-lower)*1.6,(.97-abs(inside))*16)
            hind=min((-u-.962)*41,10-z,z+3.2)
            k=_clip(.42+max(hind,patch))
            c=(CROWN*(1+.034*z)).lerp(CHALK,k)
        else:
            c=SULPHUR.lerp(V((.98,.818,.315)),.76*_clip((31-z)*.093))
            c=c.lerp(V((.173,.193,.092)),_clip((.02-u)*1.48))
            c=c.lerp(CROWN,_clip((.31-u)*1.4)*_clip((z-23)/9))
            bib=34.1+18.6*abs(sin(a))**1.72
            if u>0: c=c.lerp(CROWN,_clip((z-bib)*.93))
            c=c.lerp(CROWN,_clip((z-40+.14*p.x)/3))
        return p,c

    for j in range(62):
        z=rows[0][0]+(rows[-1][0]-rows[0][0])*(.5-.5*cos(pi*j/61))
        ring=[]
        for i in range(84):
            p,c=at(tau*i/84,z)
            ring.append(part.put(p,c*rng.uniform(.84,1.11)))
        if j:part.strip(prev,ring,True)
        prev=ring
    for _ in range(2800 if head else 4240):
        z=rng.uniform(rows[0][0]+.65,rows[-1][0]-.47)
        a=rng.uniform(-pi,pi)
        p,c=at(a,z)
        if head:
            if (p.x-7.6)**2+(p.z-3.65)**2<8.2:continue
        elif p.x<7 and abs(p.y)>8 and z>23:
            continue
        # Feather streamlines point down and back. A few longer filaments
        # break the contour, but leave the eye and base of the beak clear.
        run=rng.uniform(1.34,3.48)*(1 if head else 1.48)
        da=sin(a)*run*(.048 if head else .031)
        dz=run*((.47 if head else .68)-.63*cos(a)*_clip((z-rows[0][0]-10)/10))
        dz+=rng.uniform(-.4,.4)
        q,d=at(a+da,max(rows[0][0],min(rows[-1][0],z-dz)))
        u=at(a+.01,z)[0]-p
        v=at(a,z+.025)[0]-p
        norm=u.cross(v).normalized()
        width=norm.cross(q-p).normalized()*rng.uniform(.084,.48)
        lift=norm*rng.uniform(.18,.61)
        tint=rng.uniform(.71,1.31)
        for j,(t,w,h) in enumerate(((0,.31,-.3),(.5,1,.77),(1,.017,1))):
            mid=p.lerp(q,t)+lift*h
            tone=c.lerp(d,t*.44)*tint
            edge=[part.put(mid-width*w,tone*.86),part.put(mid+width*w,tone*1.11)]
            if j:part.strip(last,edge)
            last=edge
    return part.build('颊斑与乌冠' if head else '胸腹细绒',parent,
                      offset=(0,0,0) if head else HIP)


def _eye(head,side):
    origin=V((7.6,side*12.28,3.65))
    axis=V((.496,.868*side,.061)).normalized()
    x=UP.cross(axis).normalized()
    z=axis.cross(x)
    ob=_joint('瞬膜',head,origin)
    m=_Part()
    # Dark limbus, narrow warm iris and a domed black pupil.
    for j,(r,h,c) in enumerate(((2.86,-.46,(.041,.05,.063)),
                    (2.56,.51,(.066,.065,.069)),(2.36,.75,(.041,.033,.031)),
                    (2.21,.86,(.008,.006,.006)),(2.04,.98,(.082,.051,.036)),
                    (1.78,1.14,(.065,.039,.018)),(1.61,1.22,(.004,.003,.002)),
                    (.85,1.46,(.002,.002,.002)),(.01,1.56,(.002,.002,.002)))):
        ring=[]
        for i in range(30):
            a=tau*i/30
            ring.append(m.put((x*cos(a)+z*sin(a))*r+axis*h,V(c)*(.87+.26*sin(a))))
        if j:m.strip(prev,ring,True)
        prev=ring
    for dx,dz,r in ((-.62,.88,.248),(-.08,1,.093)):
        p=axis*1.42+x*dx+z*dz
        m.pipe([p-axis*.058,p,p+axis*.056],[r*.66,r,.002],(.9,.97,1.12),12)
    m.build('黑瞳',ob,'瞳')
    for f,y in [(2566,1),(2567,.095),(2568,.52),(2569,1)]:
        ob.scale.z=y
        ob.keyframe_insert('scale',index=2,frame=f)


def _bill(parent,top):
    m=_Part()
    joint=_joint('上喙' if top else '下喙',parent,(12,0,1.28))
    # Sharply keeled upper mandible overlaps the more slender lower one.
    for j,(x,w,h) in enumerate(((-2,4,3.86),(1.2,3.39,3.16),(4.5,2.39,2.36),
                                (8,1.4,1.44),(11,.62,.65),(12,.072,.06))):
        ring=[]
        for i in range(24):
            a=tau*i/24
            b=sin(a)
            if not top:b=-b
            if b>=0:
                c=V((.035,.039,.049))*(.85+.76*b) if top else V((.085,.082,.078))*(1-.21*b)
            else:c=V((.38,.106,.075))*(1-.067*x)
            zz=(h*max(0.,b)**1.7+.095 if top else -.735*h*max(0.,b)**.83-.105)
            ring.append(m.put(V((x if top else x*.963,cos(a)*w,zz-.051*x)),c))
        if j:m.strip(old,ring,True)
        old=ring
    if top:
        for sign in (-1,1):
            m.pipe([(2.6,sign*1.81,1.73),(3.18,sign*1.78,1.62),(4.15,sign*1.72,1.28)],
                   [.028,.355,.024],(.002,.003,.005))
    m.build('喙缘',joint,'喙')
    for f,v in [(2531,0),(2547,0),(2549,.77),(2550,.89),(2552,0),
                (2553,.12),(2555,1),(2557,.06),(2558,.15),(2560,.74),(2562,0)]:
        joint.rotation_euler.y=v*(-.087 if top else .342)
        joint.keyframe_insert('rotation_euler',index=1,frame=f)


def _wing(parent,side,rng):
    """Folded remiges with pale outer webs under two rows of coverts."""
    pivot=V((7,side*13,42))
    joint=_joint('翅根',parent,pivot-HIP)
    m=_Part()
    def feather(a,b,width,layer,tint,tip=0.,bar=0.,margin=.15):
        x0,z0=a
        x1,z1=b
        d=V((x1-x0,0,z1-z0)).normalized()
        across=V((d.z,0,-d.x))
        bend=rng.uniform(.84,1.08)
        zone=rng.uniform(.72,1.16)
        for i in range(20):
            t=i/19
            r=width*(.04+sin(pi*t)**.31)*(.76+.62*t)*bend
            base=V((x0,0,z0)).lerp(V((x1,0,z1)),t)
            base.z+=1.21*bend*sin(t*pi)
            row=[]
            for k in (-1,-.86,-.68,-.43,-.09,-.035,0,.035,.09,.43,.68,.86,1):
                pt=base+across*((k+.31*sin(pi*t))*r)
                pt-=d*(.27*sin(11*k+14*t)*abs(k)**5+.34*abs(k)**2)
                cx,rx,ry=_profile(BODY,pt.z)
                extent=ry*sqrt(max(.0,1-((pt.x-cx)/max(.04,rx))**2))
                # The leading edge follows the breast. Long primaries are
                # nearly parallel and lift clear of the flank over the tail.
                lateral=max(5.,18.31-.303*max(-pt.x,0)-.18*max(0,pt.x-7)-
                            .047*abs(pt.z-.35*pt.x-37)**2)
                pt.y=side*(max(lateral,extent+.24)+layer+
                           (1-k*k)*.32+(.113 if k==0 else 0.))
                pale=CHALK if bar else V((.347,.345,.165))
                green=_clip((k-.63)*3)*margin
                off=.15*(1-abs(k))
                c=tint.lerp(pale,green)
                c=c.lerp(CHALK,tip*_clip((t-.798+bar*off)*8))*zone
                c*=.81+.26*(1-abs(k))+.15*sin(68*t+6*abs(k))
                if k==0:c=c.lerp(V((.398,.348,.231)),.42)
                row.append(m.put(pt,c))
            if i:m.strip(old,row)
            old=row

    for i in range(9):
        t=i/8
        feather((4-8*t,34+7*t),(-45+21*t,21-1.05*sin(pi*t)+8*t),
                2.3+i*.096,.19+i*.174,FLIGHT*rng.uniform(.81,1.34),.19+.41*t,.1,.34)
    for i in range(6):
        t=i/5
        feather((8-8*t,32+11*t),(-19-8*t,24+10*t),
                2.48,.95+.21*i,FLIGHT*rng.uniform(.55,.89),.95,.49,.22)
    for i in range(6):
        t=i/5
        feather((10-7*t,34+10*t),(-7-11*t,28+11*t),
                2.71,2.08+.162*i,FLIGHT*rng.uniform(.59,1.04),.73,.22,.14)
    for i in range(8):
        t=i/7
        feather((12-6*t,36+9*t),(-3-7*t,29.5+11.6*t),
                2.22,2.72+i*.124,V((.079,.099,.119))*rng.uniform(.67,1.14),.0,0,.18)
    for i in range(8):
        t=i/7
        feather((13-3*t,38+5.5*t),(.5-19*t,32+10.9*t),
                1.9,3.7+.097*i,V((.056,.077,.09))*rng.uniform(.69,1.28),.0,0,.12)
    m.build('飞羽与双道翼斑',joint,offset=pivot)
    _angles(joint,[(2531,0,0,0),(2540,0,.89,0),(2542,side*2,-2.4,side*1.1),
                   (2543,side*-2,1.9,side*-1.4),(2545,0,-.66,side*.7),(2548,0,0,0),
                   (2566,0,1.2,0),(2572,0,0,0)])


def _tail(parent,rng):
    pivot=V((-23,0,25))
    ob=_joint('尾脂腺',parent,pivot-HIP)
    m=_Part()
    for i in range(10):
        k=2*(i/9)-1
        L=47.6-3.17*abs(k)+rng.uniform(-.57,.57)
        for j in range(22):
            t=j/21
            row=[]
            for s in (-1,-.8,-.45,-.1,0,.1,.45,.8,1):
                r=(.04+sin(pi*t)**.28)*3.22
                z=-3.6*t+.87*sin(t*pi)-1.58*abs(s)-abs(k)*1.46-.21*k+(.12 if not s else 0)
                c=(FLIGHT*(.51+.39*abs(k))).lerp(CHALK,.52*_clip((t-.845)*9)*abs(k))
                c=c.lerp(V((.238,.261,.158)),.18*_clip((abs(s)-.81)*7))
                c*=1-.15*abs(s)+.23*sin(79*t+7*abs(s))
                row.append(m.put(V((-L*t,k*(3+t*5.25)+s*r,z)),c))
            if j:m.strip(prev,row)
            prev=row
    # Close the shallow centre between the two folded rows of rectrices.
    for i in range(15):
        t=i/14
        row=[]
        for j in range(9):
            k=j*.25-1
            row.append(m.put(V((-(46.1-3.91*abs(k))*t,k*(3+4.45*t),
                                -3.6*t+.84*sin(pi*t)-1.35-abs(k)*1.36-.21*k)),FLIGHT*.79))
        if i:m.strip(prev,row)
        prev=row
    m.build('尾羽',ob)
    _angles(ob,[(2531,-1,1,3),(2538,2,-3,-1),(2541,-2,11,-2),
                (2545,0,-4,2),(2550,0,.7,-.4),(2557,2,-2,-.5),(2563,-1,.5,1),
                (2568,1,10,3),(2572,-2,-1,1),(2578,0,1,-1)])


def _feet(base,bark):
    """Three anterior digits and a reversed hallux curve around the twig."""
    m=_Part()
    mesh=bark.data
    surface=BVHTree.FromPolygons([v.co for v in mesh.vertices],
                                 [f.vertices[:] for f in mesh.polygons])
    sizes=[.74,.69,.57,.57,.64,.55,.49,.61,.53,.43,.32,.185,.024]
    horn=V((.163,.166,.153))
    for side in (-1,1):
        # Feet are staggered on the twig. Tarsi slope back into the thighs.
        x=side*7.13
        sole=V((x,-.39,7.19-.15*x))
        ankle=V((-5+side*4,side*6.6,22))
        shin=ankle.lerp(V((-6,side*8,29)),.74)
        m.pipe([sole,sole.lerp(ankle,.085),sole.lerp(ankle,.32),ankle,shin],
               [1.14,1.28,.92,1.043,1.8],horn,12)
        for k in range(10):
            t=.164+k*.068
            p=sole.lerp(ankle,t)
            m.pipe([p,p.lerp(ankle,.04),p.lerp(ankle,.078)],
                   [.94,1.032,.941],[horn*.71,horn*1.33,horn*.83],10)
        for finger in (-1,0,1,2):
            rear=finger==2
            spread=(1 if rear else finger)*2.58
            direction=1 if rear else -1
            travel=2.02 if rear else 1.92 if finger else 2.23
            curve=[]
            for i in range(13):
                f=i/12
                u=f*travel
                xp=x+spread*(1-(1-f)**2)
                radius=(7.37-.014*xp)*(1-.258*max(0.,f-.81))
                # The bark ridges are large relative to a toe. Project each
                # pad to the actual skin and curl the claw into its surface.
                p=V((xp,direction*radius*sin(u),radius*cos(u)-.15*xp))
                hit,n,_,_=surface.find_nearest(p*.001)
                curve.append(hit*1e3+n*(sizes[i]*.79-.023*max(0,i-9)))
            colors=[horn*(.83+.5*(i%3==1)) for i in range(9)]+[CROWN]*4
            m.pipe(curve,sizes,colors,8)
        v=ankle-sole
        breeches=_Part()
        shade=V((.45,.342,.105))
        breeches.pipe([sole+v*t for t in (.67,.82,1.03,1.29,1.51)],
                      [.89,2.08,3.39,3.62,2.7],[shade*.51,shade*.91,SULPHUR,
                      SULPHUR*.87,SULPHUR*.66],14)
        breeches.build('腿羽',base)
    m.build('跗跖与钩趾',base,'趾')


def _angles(o,poses):
    for f,a,b,c in poses:
        o.rotation_euler=radians(a),radians(b),radians(c)
        o.keyframe_insert('rotation_euler',frame=f)


def _perch(rng):
    root=_joint('池畔同风',None,TREE*1e3)
    wind.key(root,wind.GREEN,*wind.phases(*TREE[:2],wind.GREEN))
    spring=_joint('新枝弯曲',root,(FORK-TREE)*1e3)
    swing=Matrix.Rotation(-TURN,3,'Z') @ ((FORK-PERCH)*1000)
    base=_joint('落脚',spring,(PERCH-FORK)*1e3)
    base.rotation_euler.z=TURN
    # Place the perch frame at the foot contact, then rotate it around
    # the actual parent fork, not around the bird.
    rng2=Random(8124)
    p,q=wind.phases(*PERCH[:2],wind.GREEN)
    for f in range(2525,2586,3):
        t=f/24
        spring.rotation_euler=(0,.002*sin(5*t+p*.8)+.00066*sin(17*t+q)+.012*sin(pi*_clip((f-2528)/54)),.004*sin(3.22*t+q))
        spring.keyframe_insert('rotation_euler',frame=f)
    wood=orchard._Wood(rng2)
    leaves=orchard._ColorMesh()
    leaf=orchard._leaf(True,True)
    distant=orchard._leaf(True,False)
    def stem(path,r,n=10):
        pts=[V(pt)*.001 for pt in path]
        wood.stem(pts,[sz*.001 for sz in r],n)
        return pts
    def sprig(path,density):
        pts=stem(path,[2.11,1.93,1.27,.83,.215],7)
        turn=rng.uniform(0,tau)
        for k in range(density):
            center,d=orchard._sample(pts,(k+.55)/density)
            radial=orchard._radial(d,turn+k*orchard.GOLDEN)
            heading=(radial+d*.66-UP*rng.uniform(.05,.61)).normalized()
            normal=(UP-heading*UP.dot(heading)).normalized()
            v=normal.orthogonal().normalized()
            a=atan2(normal.cross(v).dot(heading),v.dot(heading))
            tone=rng.uniform(.61,1.21)
            leaves.add(leaf if abs(center.x)<.219 else distant,center,normal,rng.uniform(.059,.111),a+rng.uniform(-.37,.37),
                       (tone,tone,1.3*tone))
    stem([swing,(1090,99,30),(890,87,-55),(719,39,-79),(542,44,-82),
          (440,51,-67),(311,39,-37),(193,23,-28),(114,9,-11),
          (71,3,-9),(46,1,-6.1),(24,-.1,-3.6),(12,0,-1.8),(0,0,0),(-12,0,1.8),
          (-25,-.2,3.7),(-43,-1.2,3.2),(-75,1,.7),(-108,3,-6),(-143,6,12),
          (-180,22,37),(-228,41,60),(-295,50,128)],
         [42,31,28,23,19,17,13,10.4,8.74,8.54,7.7,7.1,6.91,6.8,6.63,
          6.48,6.01,5.57,5.39,4.46,3.4,2.91,1.67],22)
    # Keep the optical window clear around the moving head and tail.
    for sign in (-1,1):
        v=V((193,23,-28)) if sign==1 else V((-180,22,37))
        for i in range(3):
            end=v+V((rng.uniform(30,117)*sign,rng.uniform(-84,79),rng.uniform(-36,140)))
            sprig([v,v.lerp(end,.27),v.lerp(end,.46)+V((3,-8,0)),
                   v.lerp(end,.8),end],6)
    sprig([(71,3,-9),(87,20,-12),(104,23,-21),(145,41,-26),(173,42,-23)],4)
    sprig([(-108,3,-6),(-119,8,13),(-123,11,40),(-146,21,69),(-158,18,97)],5)
    sprig([(-228,41,60),(-239,54,75),(-247,57,96),(-279,51,121),(-295,50,128)],6)
    for t in (0,.5,1.):
        p=V((890,87,-55)).lerp(V((719,39,-79)),t)
        off=p+V((rng.uniform(-220,-71),rng.uniform(160,307),rng.uniform(60,248)))
        stem([p,p.lerp(off,.35),p.lerp(off,.77)+V((10,0,11)),off],[9,7.5,4,2])
        for j in range(6):
            end=off+V((rng.uniform(-163,-21),rng.uniform(-91,163),rng.uniform(-75,184)))
            sprig([off,off.lerp(end,.18),off.lerp(end,.54)+V((0,17,5)),off.lerp(end,.74),end],8)
    # Woody spurs and a pair of opening, russet-tipped leaf buds.
    for a,b in [((56,2,-7),(63,4,3.1)),((-83,2,0),(-89,1,12.2)),
                ((102,8,-11),(110,5,-2))]:
        a,b=V(a),V(b)
        stem([a,a.lerp(b,.55),b],[2.62,1.94,.56],8)
        for n in (0,1):
            anchor=(b if n==0 else a.lerp(b,.82))*.001
            normal=V((1.,-.47,.31)).normalized()
            leaves.add(leaf,anchor,normal,.012-n*.003,-.46+n*.37,(2.65,1.33,.74))
    # Lichen rosettes are sampled on the actual bark rings, so their
    # pale fringes remain flush with the branch even when it recoils.
    lichen=_Part()
    for _ in range(53):
        i=rng.randrange(8,18)
        j=rng.randrange(22)
        u,v=rng.random(),rng.random()
        def edge(k):
            return wood.v[22*k+j].lerp(wood.v[22*k+(j+1)%22],v)
        c=edge(i).lerp(edge(i+1),u)
        along=(edge(i+1)-edge(i)).normalized()
        across=(wood.v[22*i+(j+1)%22]-wood.v[22*i+j]).normalized()
        normal=across.cross(along).normalized()
        if normal.y>.3 or normal.z<-.66: continue
        for j in range(rng.randint(3,12)):
            r=rng.uniform(.193,.85)
            centre=c*1e3+along*rng.uniform(-1.67,1.67)+across*rng.uniform(-.62,.62)
            tint=V((.235,.274,.117))*rng.uniform(.41,1.13)
            mid=lichen.put(centre+normal*.071,tint*.47)
            for n in range(8):
                a=tau*n/8
                pt=centre+(along*cos(a)*1.61+across*sin(a))*rng.uniform(.63,1.14)*r
                lichen.put(pt+normal*.128,tint*rng.uniform(.83,1.34))
                lichen.f.append((mid,mid+1+n,mid+1+(n+1)%8))
    lichen.build('枝条地衣',base,'地衣')
    tw=wood.build(bpy.context.scene.collection)
    tw.name=tw.data.name='山雀 · 春木细枝'
    tw.parent=base
    leaves.build('山雀 · 嫩叶',bpy.context.scene.collection).parent=base
    return base,tw


def build():
    rng=Random(2851)
    base,wood=_perch(rng)
    _feet(base,wood)
    yaw=_joint('蹬枝',base,(0,0,0))
    yaw.rotation_euler.z=-.44
    body=_joint('腰身',yaw,HIP)
    head=_joint('顾盼',body,NECK-HIP)
    _plumage(body,False,rng)
    _plumage(head,True,rng)
    for side in (1,-1):
        _eye(head,side)
        _wing(body,side,rng)
    _bill(head,True)
    _bill(head,False)
    _tail(body,rng)
    _angles(body,[(2529,-1,3,2),(2537,1,5,0),(2542,-1,-2,-1),
                  (2545,2,-1,-2),(2551,.7,-3.8,1),(2554,2,-2,1),
                  (2560,-1,-3.2,-.5),(2563,0,-1,1),(2568,1,4,-4),
                  (2573,2,1,-4),(2580,-.25,-.5,1)])
    _angles(head,[(2529,3,9,-6),(2534,1,12,-4),(2536,8,1,-32),
                  (2538,12,-1,-52),(2542,3,2,-48),(2546,0,-2,-7),
                  (2549,-1,-11,4),(2551,-1,-6,5),(2555,-2,-14,8),
                  (2558,0,-7,7),(2560,1,-9,5),(2563,2,-1,4),
                  (2567,-6,12,-11),(2571,-11,4,-19),(2575,2,-5,21),
                  (2580,0,-3,23)])
    return base

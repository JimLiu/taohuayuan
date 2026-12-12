"""The two adult village dogs. Forward = -Y. Distances are metres.

The feet lock to the triangulated ground in world space. The small biarticular
links solve in the dog's own space so the same rig can trot, stop or bow.
"""
from math import sin, cos, pi, tau, floor, hypot, sqrt
from bisect import bisect_right
from functools import lru_cache

import bpy
import numpy as np
from mathutils import Vector, Euler, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

from livestock import _Model, _part, _empty, _fur, _tint, WHITE

PELVIS = (0,.251,.426)
NECK = (0,-.184,.439)
NAPE = (0,-.292,.588)
BRUSH = (0,.315,.467)
CHIN = (0,-.389,.564)
PAD = (.059,.037,.026)
FLESH = (.482,.099,.092)


def clamp(t):
    return max(0,min(1,t))


def ease(t):
    t = clamp(t)
    return t*t*(3-2*t)


def event(f,start,up,down,stop):
    return ease((f-start)/(up-start)) * ease((stop-f)/(stop-down))


def blend(a,b,t):
    return tuple(u+(v-u)*t for u,v in zip(a,b))


def groom(ob,pivot,seed,n,length,region):
    # Fur direction is measured in the animal's bind pose.
    tr = ob.location.copy()
    ob.location = pivot
    _fur(ob,seed,n,length,region)
    ob.location = tr


# Orthonormal frame through the zygomatic arch. Keep the blink pivot as the
# origin, and project both the living lid and the fur beneath it into this frame.
EYE_X, EYE_Y, EYE_Z = .058, -.438, .64
SIDE, FRONT = .63, sqrt(1.-.63**2)


def _socket(x,y,z):
    dx,dy,dz = np.abs(x)-EYE_X, y-EYE_Y, z-EYE_Z
    lateral = FRONT*dx+SIDE*dy
    depth = SIDE*dx-FRONT*dy
    u = (lateral+.0087)/.0157
    v = (dz-.0018-.0021*u)/.0098
    return np.hypot(u,v),lateral,dz,depth


def _smooth(t):
    t = np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def _field(values,attr,width,kind='f'):
    a=np.empty((len(values),width),dtype=kind)
    values.foreach_get(attr,a.ravel())
    return a


def _face_fur(ob,pivot,seed,ear=False):
    """Comb the hair *on the fused skin*, including the inside of the ear.

    Short half-buried tapered ribbons keep the coat attached on moving ears.
    The temple, jawline and nape have different growth directions. The shortest
    down is at the rim of the eye, where it must clear even a half-closed lid.
    """
    rng=np.random.default_rng(seed)
    mesh=ob.data
    mesh.calc_loop_triangles()
    tri=_field(mesh.loop_triangles,'vertices',3,'i')
    area=_field(mesh.loop_triangles,'area',1).ravel().astype(float)
    n=2950 if ear else 27400
    ids=tri[rng.choice(len(tri),n,p=area/area.sum())]
    bary=rng.dirichlet((1,1,1),size=n).astype('f')
    def sample(values):
        return (values[ids]*bary[:,:,None]).sum(axis=1)
    def unit(v):
        return v/np.maximum(1e-8,np.linalg.norm(v,axis=1,keepdims=True))
    roots=sample(_field(mesh.vertices,'co',3))
    normal=unit(sample(_field(mesh.vertices,'normal',3)))
    tone=sample(_field(mesh.color_attributes['毛色'].data,'color',4))
    x,y,z=(roots+np.array(pivot)).T
    direction=np.empty_like(roots)
    s=np.sign(x)
    if ear:
        # Guard hairs run from the root towards the tip on both sides.
        # A few longer, paler wisps turn inwards from the rim of the bowl.
        rim=_smooth((.813-z)/.052)*_smooth((-normal[:,1]-.17)/.72)
        direction[:,0]=s*(.34-.82*rim)
        direction[:,1]=-.15-.27*rim
        direction[:,2]=1.
        length=.003+.004*_smooth((.801-z)/.087)+.006*rim
        width=rng.uniform(.000125,.00048,n)
        tone[:,:3]+=np.array([.358,.239,.157])*rim[:,None]*rng.random((n,1))**2
        keep=z>.677
    else:
        r,_,_,depth=_socket(x,y,z)
        temple=_smooth((y+.474)/.139)
        brow=_smooth((z-.603)/.072)
        direction[:,0]=np.tanh(x*47.)*(.71-.62*temple)
        direction[:,1]=.92-.34*(1.-brow)*temple
        direction[:,2]=-.60+.78*brow-.33*temple+.09*np.sin(y*83.+x*51.)
        # Longer tips below the cheek follow the ruff over the moving joint.
        cheek=_smooth((z-.548)/.026)*(1.-_smooth((z-.603)/.07))*temple
        length=.0038+.0062*temple+.0048*brow+.015*cheek
        length*=.55+.45*_smooth((r-1.2)/.9)
        width=rng.uniform(.00015,.00057,n)
        keep=((r>1.27)|(depth<-.025))&(y>-.546)&(z>.555)&(tone[:,0]>.056)
    direction+=rng.normal(0,.175,roots.shape)
    tangent=unit(direction-normal*(direction*normal).sum(axis=1,keepdims=True))
    right=unit(np.cross(tangent,normal))*width[:,None]
    curve=(length*rng.uniform(.58,1.18,n))[:,None]
    rise=curve*rng.uniform(.16,.47,(n,1))
    base=roots-normal*.0004
    mid=roots+tangent*curve*.49+normal*rise*.69
    tip=roots+tangent*curve+normal*rise
    vs=np.stack((base-right,base+right,mid-right*.58,mid+right*.58,tip),axis=1)[keep]
    tones=(tone*rng.uniform(.72,1.23,(n,1)))[keep]
    tones=tones[:,None,:]*np.array([.77,.77,1.,1.,1.22])[None,:,None]
    tones[:,:,3]=1.
    n=len(vs)
    faces=np.array([[0,1,3],[3,2,0],[2,3,4]],dtype='i')+np.arange(n,dtype='i')[:,None,None]*5
    fur=bpy.data.meshes.new('短绒 · 耳廓' if ear else '短绒 · 额颊')
    fur.vertices.add(n*5)
    fur.vertices.foreach_set('co',vs.astype('f').ravel())
    fur.loops.add(faces.size)
    fur.loops.foreach_set('vertex_index',faces.ravel())
    fur.polygons.add(n*3)
    fur.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype='i'))
    fur.polygons.foreach_set('use_smooth',np.ones(n*3,dtype=bool))
    fur.update()
    fur.color_attributes.new('毛色','BYTE_COLOR','POINT').data.foreach_set('color',tones.astype('f').ravel())
    fur.materials.append(mesh.materials[0])
    tuft=bpy.data.objects.new(fur.name,fur)
    tuft.parent=ob
    bpy.context.scene.collection.objects.link(tuft)


class Dog:
    def __init__(self,dark):
        self.dark = dark
        self.name = '黧 · 黑背犬' if dark else '禾 · 黄犬'
        self.scale = 1.045 if dark else .96
        self.root = _empty(self.name,(0,0,0))
        self.root.scale = (self.scale,)*3
        self.root['age_class'] = 'adult'
        self.root['animal'] = 'village dog'
        self.root['contact'] = 'Paws follow the local triangulated surfaces at 24 fps'
        self.keys = {}
        self.tawny = (.355,.14,.041) if dark else (.564,.256,.084)
        self.sable = (.115,.084,.067) if dark else (.253,.092,.027)
        self.beige = (.648,.363,.14) if dark else (.795,.56,.289)
        self.cream = (.799,.677,.518) if dark else WHITE
        self.torso()
        self.muzzle()
        self.tail()
        self.legs = {(s,front): self.leg(s,front) for s in (-1,1) for front in [True,False]}

    def part(self,parent,label,m,pivot=(0,0,0),base=(0,0,0),merge=False):
        return _part(parent,self.name+' · '+label,m,pivot,base,merge)

    def coat(self,t,a,p):
        # The dark dog's saddle tapers towards his neck and elbows.
        edge = p.z-.406+.033*sin(14*p.y)+.023*sin(43*p.y+9*p.x)
        if self.dark:
            c = blend(self.tawny,self.sable,ease((edge+.1)/.118))
            return _tint(c,1.04-.25*max(0,sin(a)))
        return _tint(self.tawny,1.05-.52*max(0,sin(a))+.105*cos(13*p.y))

    def torso(self):
        m = _Model()
        m.loft([(0,.382,.398,.011,.019),(0,.344,.414,.073,.083),
                (0,.262,.427,.106,.114),(0,.16,.425,.088,.098),
                (0,.057,.408,.095,.114),(0,-.071,.407,.114,.139),
                (0,-.174,.411,.111,.149),(0,-.231,.421,.089,.125),
                (0,-.281,.433,.042,.071),(0,-.293,.436,.01,.028)],
               self.coat,26,self.beige,stride=3)
        self.body = self.part(self.root,'腰背与胸廓',m,PELVIS,merge=True)
        groom(self.body,PELVIS,54,30600,.021,'body')
        m = _Model()
        def throat(t,a,p):
            width=.066-.17*abs(.526-p.z)+.008*sin(66*p.z+47*p.x)
            center=.008*sin(32*p.z)+.006*sin(80*p.z)
            white=ease((width-abs(p.x-center)+.024)/.043)
            white*=ease((p.z-.347)/.169)*ease((-sin(a)-.26)/.63)
            return blend(self.coat(t,a,p),self.cream,white*.87)
        m.loft([(0,-.114,.425,.063,.068),(0,-.181,.437,.099,.127),
                (0,-.222,.463,.105,.129),(0,-.263,.521,.097,.113),
                (0,-.299,.571,.089,.094),(0,-.319,.609,.08,.071),
                (0,-.337,.631,.042,.04)],throat,38,stride=5)
        self.neck = self.part(self.body,'颈鬃',m,NECK,PELVIS)
        groom(self.neck,NECK,125,17100,.031,'ruff')

    def sculpt_mask(self):
        """Cut shallow orbital sockets, then paint markings across the union.

        Using positions on the welded surface avoids a sharp line where a
        zygomatic arch, whisker pad or brow was fused to the skull.
        """
        mesh=self.head.data
        xyz=_field(mesh.vertices,'co',3)
        x,y,z=(xyz+np.array(NAPE)).T
        r,u,v,depth=_socket(x,y,z)
        # Cheekbone, soft depression below the brow, and the raised orbital rim.
        offset=-.0029+.0052*_smooth((r-.78)/.64)
        target=-.00051-.122*u-.208*v-.0005*(u/.015)**2+offset
        shift=(target-depth)*(1.-_smooth((r-1.39)/.74))*_smooth((depth+.021)/.011)
        xyz[:,0]+=shift*SIDE*np.sign(x)
        xyz[:,1]-=shift*FRONT
        mesh.vertices.foreach_set('co',xyz.ravel())
        mesh.update()

        x,y,z=(xyz+np.array(NAPE)).T
        a=np.abs(x)
        noise=.0027*np.sin(139*x+69*z)+.0016*np.cos(215*z+79*y+93*x)
        rgb=np.tile(self.tawny,(len(x),1))
        def glaze(col,weight):
            rgb[:]+=(np.asarray(col)-rgb)*weight[:,None]
        # A guard-hair saddle and the lighter whisker pads and throat. These
        # transitions run obliquely across the cheek into the neck markings.
        back=_smooth((z-.57)/.089)*_smooth((y+.471)/.101)
        glaze(self.sable,back*(.94 if self.dark else .21))
        if not self.dark:
            glaze((.644,.219,.044),.64*_smooth((z-.569)/.067))
        muzzle=_smooth((-.403-y+noise)/.076)
        cream=_smooth((.605-z+.015*muzzle+noise)/.047)
        glaze(self.beige,.9*muzzle)
        glaze(self.cream,.93*cream*(.83+.17*muzzle))
        bridge=_smooth((z-.592)/.028)*_smooth((-.418-y)/.082)
        glaze(_tint(self.tawny,.52),.6*bridge)
        spot=((z-.597-.16*(y+.401)+noise)/.025)**2+((y+.416)/.04)**2
        glaze(self.beige,.49*np.exp(-spot))
        glaze(self.cream,.38*np.exp(-((z-.595+noise)/.017)**2-((y+.409)/.05)**2))
        if self.dark:
            blaze=_smooth((.013+noise-a)/.009)*_smooth((z-.61)/.051)*_smooth((-.358-y)/.056)
            glaze(self.cream,blaze*.81)
        # Dark guard hairs accent the eyes, with pale hairs above each ridge.
        brow=((u+.001)/.021)**2+((z-.665-.07*u+noise)/.011)**2
        glaze(blend(self.beige,self.cream,.76),.73*np.exp(-brow)*_smooth((depth+.036)/.024))
        shade=(1.-_smooth((r-.99)/1.03))*_smooth((depth+.026)/.014)
        glaze(_tint(self.sable,.49),.87*shade)
        # Soft black upper lip and the short groove beneath the nose.
        lip=.557+.012*_smooth((-.514-y)/.041)+.01*_smooth((y+.456)/.052)
        glaze((.062,.031,.017),_smooth((lip+.002-z)/.006)*_smooth((-.409-y)/.025))
        seam=_smooth((.005-a)/.004)*_smooth((-.539-y)/.012)
        glaze(self.sable,.73*seam)
        rgba=np.ones((len(x),4),dtype='f')
        rgba[:,:3]=rgb*(.96+.055*np.sin(x*351+y*412+z*275))[:,None]
        mesh.color_attributes['毛色'].data.foreach_set('color',rgba.ravel())

    def muzzle(self):
        m=_Model()
        m.loft([(0,-.237,.624,.039,.043),(0,-.289,.631,.083,.084),
                (0,-.342,.633,.098,.094),(0,-.388,.63,.088,.083),
                (0,-.418,.617,.069,.063),(0,-.451,.599,.052,.045),
                (0,-.468,.593,.023,.024)],self.tawny,24,stride=3)
        m.loft([(0,-.369,.597,.066,.067),(0,-.424,.595,.059,.047),
                (0,-.473,.59,.05,.037),(0,-.513,.587,.044,.033),
                (0,-.542,.59,.034,.029),(0,-.554,.595,.02,.02)],self.beige,20)
        for s in (-1,1):
            m.oval((.053*s,-.41,.636),(.028,.027,.023),self.sable,.29)
            m.oval((.052*s,-.414,.661),(.022,.022,.014),self.beige,-.18)
            m.oval((.056*s,-.404,.601),(.028,.031,.028),self.beige)
            m.oval((.023*s,-.515,.577),(.023,.036,.023),self.cream)
        self.head=self.part(self.neck,'额颊与吻',m,NAPE,NECK,True)
        self.sculpt_mask()
        _face_fur(self.head,NAPE,72)

        m=_Model()
        self.nose(m)
        # The underside tapers out of sight at the commissure. In particular
        # no separate black "mouth" has to project beyond a white cheek.
        def upper(row,theta):
            y,width,center,height=row
            z=center+height*sin(theta)
            tint=.48+.38*max(0,-sin(theta))+.19*sin(92*y)
            return (width*cos(theta),y,z),_tint((.049,.019,.015),tint)
        self.skin(m,[
            (-.38,.018,.57,.004),(-.405,.036,.563,.006),
            (-.422,.042,.556,.006),(-.44,.04,.553,.006),
            (-.461,.036,.552,.0055),(-.486,.034,.553,.005),
            (-.519,.034,.556,.004),(-.536,.026,.56,.004),
            (-.545,.014,.565,.004),(-.549,.005,.568,.003)],
            upper,26,3)
        for s in (-1,1):
            # Fan the vibrissae out from different rows on the whisker pad.
            for k in range(10):
                row=k%3
                y=-.488-.011*(k//3)-.0028*row
                z=.59-.006*row-.0013*(k//3)+.0011*sin(k*5.7)
                reach=.049+.015*sin(k*4.37+s)
                def hair(t):
                    x=.039+reach*t
                    bend=.001+.023*t*t-.004*sin(t*pi)+.005*sin(k*1.62)*t
                    drop=t*(.005-.0058*row)-t*t*(.005+.009*row)
                    radius=.000242*(1.-.91*t)
                    return (s*x,y+bend,z+drop,radius,radius)
                m.loft([hair(j*.25) for j in range(5)],_tint(self.beige,.47+.22*sin(k*2.)),4)
        self.part(self.head,'鼻镜与触须',m,NAPE,NAPE)

        m=_Model()
        def lower(row,theta):
            y,width,center,height=row
            z=center+height*sin(theta)
            edge=ease((sin(theta)-.14)/.58)*ease((-.382-y)/.053)
            white=ease((-.39-y)/.064)
            wool=blend(self.beige,self.cream,white)
            return (width*cos(theta),y,z),blend(wool,(.056,.023,.02),edge)
        self.skin(m,[
            (-.352,.04,.568,.041),(-.39,.048,.554,.031),
            (-.413,.047,.548,.021),(-.437,.044,.544,.016),
            (-.476,.039,.54,.015),(-.514,.034,.541,.0135),
            (-.529,.028,.541,.012),(-.535,.018,.544,.009),
            (-.538,.005,.546,.004)],lower,30,3)
        m.oval((0,-.483,.553),(.03,.047,.006),_tint(FLESH,.63),.042,16)
        for s in (-1,1):
            m.loft([(s*.026,-.505,.546,.0034,.0046),
                    (s*.026,-.505,.552,.00285,.0034),
                    (s*.026,-.503,.559,.0006,.0007)],self.cream,10)
        self.jaw=self.part(self.head,'颌',m,CHIN,NAPE)
        m=_Model()
        # The tongue retracts around its old pivot. Delay the downward curl
        # until the broad part of the tip has cleared the lower incisors.
        m.loft([(0,-.49,.562,.025,.006),(.001,-.529,.562,.024,.006),
                (.003,-.555,.56,.022,.005),(.004,-.569,.555,.019,.004),
                (.005,-.575,.547,.016,.003),(.005,-.576,.541,.009,.002)],
               lambda t,a,p:_tint(FLESH,.76+.38*t-.31*ease(1.-abs(p.x-.005*t)/.004)),18)
        self.tongue=self.part(self.jaw,'舌',m,(0,-.49,.562),CHIN)

        self.eyes,self.ears={},{}
        cornea=bpy.data.materials.get('绒犬 · 琥珀虹膜')
        if cornea is None:
            cornea=self.head.data.materials[0].copy()
            cornea.name='绒犬 · 琥珀虹膜'
            bs=cornea.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Roughness'].default_value=.286
            bs.inputs['Coat Weight'].default_value=.38
            for link in list(bs.inputs['Normal'].links):
                cornea.node_tree.links.remove(link)
        for s in (-1,1):
            side='左' if s<0 else '右'
            self.eyes[s]=self.eye(s,side,cornea)
            self.ears[s]=self.ear(s,side)

    @staticmethod
    def skin(m,profile,surface,sides,steps,reverse=False):
        """Continuous closed cross-sections, interpolated through landmarks."""
        start=len(m.v)
        path=[Vector(row) for row in profile]
        for i in range((len(path)-1)*steps+1):
            j=min(i//steps,len(path)-2)
            t=i/steps-j
            a,b,c,d=path[max(j-1,0)],path[j],path[j+1],path[min(j+2,len(path)-1)]
            row=b+.5*t*((c-a)+t*(2*a-5*b+4*c-d+t*(-a+3*b-3*c+d)))
            for k in range(sides):
                q,rgb=surface(row,tau*k/sides)
                m.v.append(q)
                m.c.extend((*rgb,1.))
                if i:
                    h=start+i*sides+k
                    l=start+i*sides+(k+1)%sides
                    face=(h-sides,l-sides,l,h)
                    m.f.append(face[::-1] if reverse else face)
        bottom=tuple(range(start,start+sides))
        top=tuple(range(len(m.v)-sides,len(m.v)))
        m.f.extend((bottom,top[::-1]) if reverse else (bottom[::-1],top))

    def nose(self,m):
        # Each ala, the lateral slit, the perforated-looking vestibule and
        # the philtrum are sculpted into one tapered rhinarium.
        def surface(row,theta):
            z,width,base,reach=row
            x=width*cos(theta)
            side=abs(x)
            y=base+reach*sin(theta)
            front=ease(-sin(theta)*2.15)
            nostril=hypot((side-.0151)/.0074,(z-.6006-.23*(side-.0151))/.00501)
            pit=1.-ease((nostril-.49)/.59)
            lip=1.-ease(abs(nostril-1.21)/.36)
            slit=.5961-.0016*ease((side-.016)/.009)+.0029*ease((side-.023)/.006)
            groove=(1.-ease(abs(z-slit)/.00184))*ease((side-.011)/.009)
            cleft=(1.-ease(side/.0021))*ease((.6-z)/.014)
            grain=.68*sin(x*2254.+sin(z*1211.))+.32*cos(z*3700.+x*1198.)
            y+=front*(.0068*pit-.001*lip+.0041*groove+.0018*cleft+.00011*grain)
            pigment=.82+.21*grain+.32*lip+.37*ease((z-.598)/.017)
            dark=max(pit,groove,cleft)*front
            rgb=blend(_tint((.051,.037,.027),pigment),(.002,.0015,.001),dark)
            return (x,y,z),rgb
        self.skin(m,[
            (.578,.003,-.553,.006),(.582,.012,-.554,.012),
            (.589,.023,-.554,.016),(.596,.028,-.553,.018),
            (.604,.03,-.552,.0185),(.611,.027,-.55,.018),
            (.616,.019,-.548,.015),(.619,.004,-.547,.004)],
            surface,80,5)

    def ear(self,s,side):
        m=_Model()
        pivot=(.055*s,-.322,.68)
        fold=self.dark and s<0
        def surface(row,theta):
            z,center,width,base,thickness=row
            u=cos(theta)
            x=s*(center+width*u)
            # The bowl is recessed into the front of the same helix that
            # defines the silhouette. Both surfaces meet at a single tip.
            front=-sin(theta)
            bowl=ease((front-.41)/.58)*ease((z-.679)/.052)*ease((.811-z)/.035)
            lower=ease((z-.709)/.013)*ease((.752-z)/.027)
            ridge=(1.-ease(abs(u+.35+.16*lower)/.25))*lower*max(0,front)
            y=base+thickness*(-front+.22*u+.84*bowl-.32*ridge)
            y-=.0039*ease((.769-z)/.075)*max(0.,front)*u*u
            if fold and z>.746:
                # The black dog's left ear bends *through* its thickness,
                # preserving a rounded rim all the way around the fold.
                angle=(z-.746)/.034
                radius=.034+y+.32
                y=-.354+radius*cos(angle)
                z=.746+radius*sin(angle)
            coat=blend(self.tawny,self.sable,.43+.51*ease((z-.698)/.108))
            inner=(.462,.219,.143) if not self.dark else (.306,.134,.082)
            color=blend(coat,inner,ease((front-.51)/.29)*ease(bowl*4.2))
            shade=.99-.15*bowl+.29*ridge+.08*sin(theta*7.+z*97.)
            return (x,y,z),_tint(color,shade)
        self.skin(m,[
            (.653,.046,.048,-.318,.035),(.685,.055,.05,-.322,.031),
            (.711,.064,.046,-.325,.025),(.742,.077,.035,-.324,.019),
            (.769,.089,.025,-.324,.014),(.792,.097,.014,-.325,.008),
            (.804,.1,.0074,-.328,.0051),(.807,.101,.0028,-.329,.0023)],
            surface,40,4,reverse=s<0)
        ear=self.part(self.head,side+'耳',m,pivot,NAPE)
        _face_fur(ear,pivot,959+s,True)
        return ear

    def eye(self,s,side,cornea):
        m=_Model()
        anchor=Vector((s*EYE_X,EYE_Y,EYE_Z))
        def dome(u,v,r):
            x=.0157*u-.0087
            z=.0018+.0021*u+v*(.0103 if v>0 else .0092)*(1.-.37*u*u)
            base=-.00051-.122*x-.208*z-.0005*(x/.015)**2
            # Iris and aperture have different geometries. The lower eyelid
            # follows the globe, then rolls out into the fur of the cheek.
            cap=.0044-.0034*u*u-.0021*v*v
            lid=.00147*ease((r-.92)/.16)-.0048*ease((r-1.08)/.31)
            y=base+cap+lid
            return anchor+Vector((s*(FRONT*x+SIDE*y),SIDE*x-FRONT*y,z))
        n=64
        rows=[j/25 for j in range(1,24)]+[.96,.99,1.02,1.06,1.1,1.16,1.24,1.37]
        m.v.append(dome(0,0,0))
        m.c.extend((.003,.002,.002,1.))
        for j,r in enumerate(rows):
            for k in range(n):
                a=tau*k/n
                u,v=r*cos(a),r*sin(a)
                q=dome(u,v,r)
                # The irises turn gently inward. The limbus lies behind the
                # upper lid, with a little amber light along the lower margin.
                dist=hypot((u+.134)*1.49,v*(1.-.37*u*u)+.212*u+.083)
                amber=(.241,.084,.025) if self.dark else (.285,.106,.034)
                iris=_tint(amber,(.78-.46*v)*(.95+.13*cos(a*27.+2.4*dist)))
                c=blend((.003,.002,.002),iris,ease((dist-.655)/.097))
                c=blend(c,(.034,.013,.006),ease((dist-.89)/.146))
                c=_tint(c,1.-.68*ease((v-.315)/.518))
                tear=ease((v+.07)/.52)*ease((.94-r)/.38)
                c=blend(c,(.176,.177,.162),.132*tear)
                if r>.92:
                    c=blend((.021,.012,.008),_tint(self.sable,.81),ease((r-1.01)/.26))
                    if u<-.84:
                        c=blend(c,(.123,.04,.021),.34)
                m.v.append(q)
                m.c.extend((*c,1.))
                h=1+n*j+k
                l=1+n*j+(k+1)%n
                face=(h-n,h,l,l-n) if j else (0,h,l)
                m.f.append(face if s>0 else face[::-1])
        # Keep the high-reflectance tear film off the pigmented lid and fur.
        cap_faces=23*n
        for u,v,r in [(-.159-.167*s,.304,.00146),(-.159+.057*s,.407,.00063)]:
            m.oval(dome(u,v,hypot(u,v)),(r,r*.76,r*.89),(.997,.969,.887),sides=9)
        eye=self.part(self.head,side+'瞳',m,anchor,NAPE)
        eye.data.materials.append(cornea)
        material=np.zeros(len(m.f),dtype='i')
        material[:cap_faces]=1
        eye.data.polygons.foreach_set('material_index',material)
        return eye

    def tail(self):
        m = _Model()
        if self.dark:
            line = [(0,.307,.465,.036,.039),(-.009,.396,.501,.034,.035),
                    (-.015,.459,.582,.035,.041),(-.036,.475,.67,.04,.044),
                    (-.046,.451,.729,.036,.036),(-.047,.407,.772,.024,.024),
                    (-.04,.365,.786,.006,.006)]
        else:
            line = [(0,.311,.457,.036,.04),(0,.388,.504,.034,.035),
                    (.012,.444,.601,.038,.04),(.033,.424,.682,.044,.045),
                    (.057,.343,.719,.04,.043),(.075,.261,.693,.034,.037),
                    (.077,.2,.628,.022,.026),(.074,.181,.57,.007,.007)]
        m.loft(line,lambda t,a,p:self.sable if t<.22 or self.dark and t<.72
               else (self.tawny if t<.79 else self.cream),18,self.beige,3)
        self.brush = self.part(self.body,'卷尾' if not self.dark else '白梢尾',m,BRUSH,PELVIS)
        groom(self.brush,BRUSH,217,8700,.037,'brush')

    def leg(self,s,front):
        side = ('左' if s<0 else '右')+('前' if front else '后')
        def bone(label,rows,color,index):
            m = _Model()
            m.loft([(0,0,-z,x,y) for z,x,y in rows],color,16,stride=3)
            ob = self.part(self.root,side+label,m)
            groom(ob,(0,0,.25),843+11*s+4*int(front)+index,
                  (5200,2950,1610)[index],(.016,.010,.007)[index],'leg')
            ob.rotation_mode = 'QUATERNION'
            return ob
        top = self.sable if self.dark else self.tawny
        upper = bone('臂' if front else '股',
            [(-.079,.01,.026),(-.04,.048,.062),(.025,.053,.073),
             (.094,.048,.064),(.151,.041,.044),(.183,.019,.023)] if front else
            [(-.084,.01,.016),(-.044,.044,.065),(.028,.061,.085),
             (.089,.057,.076),(.141,.042,.057),(.179,.016,.022)],
            lambda t,a,p: blend(top,self.tawny,ease((t-.27)*2.1)),0)
        heel=blend(self.beige,self.cream,(.33 if s>0 else .17)+.11*front)
        toe=blend(self.beige,self.cream,(.74 if s>0 else .51)+.12*front)
        fore = bone('小臂' if front else '胫',
            [(-.028,.02,.024),(.006,.039,.045),(.065,.032,.039),
             (.137,.022,.024),(.164,.024,.029),(.179,.008,.01)],
            lambda t,a,p: blend(self.tawny,heel,ease((t-.18+.055*cos(a*3))*1.34)),1)
        lower = bone('掌' if front else '跖',
            [(-.019,.013,.017),(.004,.023,.026),(.072,.02,.022),
             (.147,.023,.024),(.165,.015,.012)],
            lambda t,a,p: blend(heel,toe,ease(t+.14*cos(3*a))),2)
        m = _Model()
        m.oval((0,-.012,.03),(.034,.048,.029),toe,-.04)
        m.oval((0,-.014,.011),(.031,.04,.011),PAD)
        for k in (-1.5,-.5,.5,1.5):
            m.oval((k*.016,-.046+.005*abs(k),.019),(.011,.022,.018),_tint(toe,.92),sides=10)
            m.oval((k*.016,-.064+.005*abs(k),.012),(.0034,.007,.003),PAD,sides=8)
        paw = self.part(self.root,side+'爪',m)
        groom(paw,(0,0,.0),954+4*s+int(front),1200,.006,'leg')
        return upper,fore,lower,paw

    def key(self,ob,attr,f,value):
        self.keys.setdefault((ob,attr),[]).append((f,*value))

    def save(self):
        # Construct whole editable curves in a single batch. Constant channels
        # (e.g. the X and Y of a shin's scale) don't need thousands of keys.
        tracks = {}
        for (ob,attr),rows in self.keys.items():
            a = np.asarray(rows,dtype='f')
            setattr(ob,attr,tuple(a[0,1:]))
            if ob not in tracks:
                act = bpy.data.actions.new(ob.name+' · 院中')
                slot = act.slots.new('OBJECT',ob.name)
                strip = act.layers.new('步态').strips.new(type='KEYFRAME')
                tracks[ob] = strip.channelbag(slot,ensure=True)
                anim = ob.animation_data_create()
                anim.action,anim.action_slot = act,slot
            for j,arr in enumerate(a.T[1:]):
                if arr.max()-arr.min() < 1.e-6:
                    continue
                curve = tracks[ob].fcurves.new(attr,index=j)
                # Collapse runs of constant values while keeping both ends.
                d = np.abs(np.diff(arr))>1e-7
                keep = np.r_[True,d]|np.r_[d,True]
                data = np.column_stack((a[keep,0],arr[keep])).ravel()
                pts = curve.keyframe_points
                pts.add(len(data)//2)
                pts.foreach_set('co',data)
                pts.foreach_set('interpolation',np.full(len(pts),1,dtype='i'))
                curve.update()
        self.keys.clear()

    def animate(self,ground,encounter=None):
        dark = self.dark
        size = self.scale
        # The original walking track includes the distant tableau behind
        # the flock. Only the courtyard insert uses contact constraints.
        self.route = _Route(DARK if dark else WHEAT)

        @lru_cache(None)
        def route(t):
            x,y,a=self.route(t)
            if dark and encounter is not None and 3045<t<3210:
                # Pass behind the man in blue and rejoin the lane once
                # the two villagers have gone inside. Change the route
                # before estimating footfalls so every step stays planted.
                bend=event(t,3045,3082,3137,3210)
                # Stay on the far side of the doorpost for the close
                # question shot. Avoid a stray nose at the host's hand.
                x-=.238*bend+.70*event(t,3045,3099,3110,3210)
                a+=1.102*_bell(t,3045,3058,3082)-.128*_bell(t,3140,3162,3192)
                y+=.837*bend
            return x,y,a

        height = lru_cache(None)(ground.ground)
        def mounted(t):
            return event(t,2561,2586,2607,2625)
        @lru_cache(None)
        def plant(s,front,t):
            x,y,a = route(t)
            bow = event(t,4481,4493,4506,4518) if not dark else 0.
            lean = mounted(t) if dark else 0.
            lx = s*(.079+(.015*bow if front else .012*lean))
            ly = (-.189+.025*s-.156*bow if front else .278-.027*s-.04*lean)
            dx = x+size*(cos(a)*lx-sin(a)*ly)
            dy = y+size*(sin(a)*lx+cos(a)*ly)
            return Vector((dx,dy,height(dx,dy)-.003)),a
        down = Vector((0,0,-1))
        def part(ob,a,b,f,norm):
            v=b-a
            self.key(ob,'location',f,a)
            self.key(ob,'rotation_quaternion',f,down.rotation_difference(v.normalized()))
            self.key(ob,'scale',f,(1,1,v.length/norm))
        for f in range(1581,4705):
            t = f/24.
            phase = t+(1.41 if dark else 0.)
            x,y,yaw = route(f)
            gx,gy,ga = route(f-1)
            dx,dy,da = route(f+1)
            speed = hypot(gx-dx,gy-dy)*12
            run = clamp(speed/.93)
            step = clamp(speed*2.2+abs(ga-da)*4.22)
            walk = f+(2.31 if dark else 0.)
            cycle = 12.
            stride = tau*walk/cycle
            sway = .0075*step*sin(stride)+.0018*cos(5.2*phase)
            up = .017*step*sin(stride*2-1.02)+.0034*sin(4.6*phase)
            z = height(x,y)-.004
            self.key(self.root,'location',f,(x,y,z))
            self.key(self.root,'rotation_euler',f,(0,0,yaw))
            mount = mounted(f)
            high = float(dark)*mount
            bow = event(f,4481,4493,4506,4518) if not dark else 0.
            # Looking down on the lane, then flicking an ear towards the visitor.
            listen = event(f,2613 if dark else 2606,2632 if dark else 2619,2656,2675)
            look = event(f,4514 if dark else 4526,4524 if dark else 4533,4550,4561)
            turn = event(f,4564,4572,4595,4605)
            sniff = (.5+.5*sin(1.41*phase+sin(phase*.73)))**4
            sniff *= (1-step*.96)*(1-mount)*(1-bow)*(1-listen)*(1-look)*(1-turn)
            if 2547<f<2708:
                sniff *= .14
            braced = .051*mount*(not dark)
            hips = Vector((sway,.251-.087*high,.426+up+.059*high-braced))
            orientation = Euler((.032*sniff+.01*sin(stride*2)*run-.716*high+.421*bow,
                                 -.025*step*cos(stride),.041*step*sin(stride)+.018*sin(4.26*phase)))
            self.key(self.body,'location',f,hips)
            self.key(self.body,'rotation_euler',f,orientation)
            # Neck and poll have separate pitch, roll and turn channels. The
            # neck stretches to sniff. The muzzle then angles down at the scent.
            turn_to = (.41 if dark else -.49)*listen+(.305 if dark else -.535)*look
            turn_to += (-.29 if dark else .44)*turn
            turn_to += (.256*sin(2.17*phase)+.17*sin(3.36*phase))*(1-step)*(1-mount)
            bark = event(f,2640,2644,2645,2649) if dark else event(f,4502,4506,4507,4511)
            pitch = .045+.655*sniff+.051*sin(3.8*phase)+.11*step-.158*listen-.065*look
            pitch -= .073*bark
            pitch += .573*high-.133*bow
            self.key(self.neck,'rotation_euler',f,(pitch,-.034*sin(phase*2),turn_to*.63))
            tilt = (.211 if dark else -.31)*look+.081*sin(2.03*phase)+.036*step*sin(stride)
            self.key(self.head,'rotation_euler',f,(.015+.429*sniff+.11*high+.196*bow+
                    .035*cos(phase*4.73)-.041*look-.091*bark,tilt,turn_to*.47+.054*cos(6.12*phase)))
            pant = clamp(.65*step+.9*bow+.28+.37*sin(.83*phase))
            pant *= (1-.85*sniff)*(1-.95*look)*(1-.63*bark)
            winded=sin(phase*16+sin(phase*3))
            self.key(self.jaw,'rotation_euler',f,(-.019+(.24+.087*winded)*pant+.356*bark,0,0))
            self.key(self.tongue,'scale',f,(1,.12+(.907+.12*winded)*pant,.08+.98*pant))
            self.key(self.tongue,'rotation_euler',f,(.176*pant*cos(phase*16),
                     .074*pant*sin(stride+.23),.106*pant*sin(stride*2-.4)))
            blink = min(1.,abs((f+(37 if dark else 0))%89-21)/2.04,
                        abs((f+(17 if dark else 0))%137-93)/2.12)
            for s in (-1,1):
                self.key(self.eyes[s],'scale',f,(1,1,max(.084,ease(blink))))
                twitch = (.5+.5*sin((4.22+s*.56)*phase+s))**16
                self.key(self.ears[s],'rotation_euler',f,
                         (-.34*run+.12*cos(stride)*step+.29*twitch+.07*sniff+.11*listen,
                          s*(.09+.31*twitch-.06*look+.14*step),s*(.15*sin(phase*3)+.20*twitch)))
            energy = .38+.23*sin(phase*2.87)+.29*step+.38*look+.45*bow+.15*listen
            wag = sin(phase*(13.3 if dark else 15.4)+.88*sin(phase*1.92))*energy
            self.key(self.brush,'rotation_euler',f,(
                -.46*run+.165*sin(3.72*phase)-.38*high-.11*sniff,
                .78*wag+(.0 if dark else 1.32*mount),-.49*wag-(0. if dark else 1.72*mount)))
            rot = orientation.to_matrix()
            for (s,front),(arm,fore,lower,paw) in self.legs.items():
                # Trot in diagonal pairs. A short interval of double support
                # holds the four toes still while the centre of mass advances.
                delay = (6 if (s>0) == front else 0)+(.4 if front else -.5)+(1 if dark else 0)
                ft = floor((f-delay+cycle*.5)/cycle)*cycle+delay
                early = f < ft
                t0,t1 = (ft-cycle,ft) if early else (ft,ft+cycle)
                pa,fa = plant(s,front,t0)
                pb,fb = plant(s,front,t1)
                u = clamp(((f-t0)/cycle-.26)/.48)
                k = ease(u)
                lift = sin(pi*u)*min(.095,(pb-pa).length*.193)
                loc = pa.lerp(pb,k)-Vector((x,y,z))
                point = Vector((cos(yaw)*loc.x+sin(yaw)*loc.y,-sin(yaw)*loc.x+cos(yaw)*loc.y,
                                loc.z+lift))/size
                toe = fa+(fb-fa)*k-yaw
                contact = high if front else .0
                if contact:
                    point = point.lerp(Vector((s*.145,-.393,.361-.012*s)),contact)
                self.key(paw,'location',f,point)
                self.key(paw,'rotation_euler',f,(lift*4.8*cos(pi*u)+contact*.67,
                                               .27*s*contact,toe*(1.-contact)))
                start = hips+rot@(Vector((s*(.08 if front else .074),-.165 if front else .254,
                                          .423 if front else .427))-Vector(PELVIS))
                end = point+Vector((0,0,.035-.016*contact))
                wrist = end+Vector((0,.019+.067*contact if front else .049,
                                   (.061 if front else .103)+.023*lift))
                # Opposing carpal and hock bends. Shortening of the hip-to-paw
                # vector increases the flexion instead of shrinking the limb.
                d = wrist-start
                natural = .347 if front else .361
                length = max(natural,d.length+.008)
                bend = .5*sqrt(max(.006,length*length-d.length_squared))
                perp = Vector((0,-d.z,d.y)).normalized()
                elbow = start+d*.485+perp*(bend if front else -bend)
                elbow.x += .006*s
                part(arm,start,elbow,f,.155)
                part(fore,elbow,wrist,f,.161)
                part(lower,wrist,end,f,.15)
        if encounter is not None:
            encounter.pose(self)
        self.save()


WHEAT = [
    (1581,-1.46,114.25,1.39),(1658,-.52,114.14,1.62),(1706,.44,114.66,2.17),
    (1794,1.6,115.24,1.58),(1880,1.6,115.24,1.58),(1921,1.6,115.24,.1),
    (1962,1.44,113.87,-.58),(2090,.62,113.49,-1.56),
    (2186,-.54,113.76,-1.61),(2262,-1.63,114.01,-1.98),
    (2304,-1.63,114.01,-3.87),(2390,-1.04,114.69,-4.4),
    (2438,-1.04,114.69,-4.4),(2463,-1.03,114.73,-4.71),
    (2554,-1.23,114.73,-4.712),(2607,-1.23,114.73,-4.712),
    (2636,-0.97,114.37,-5.52),(2657,-0.92,113.74,-6.18),(2697,-0.92,113.74,-6.18),
    (2765,0.02,113.6,-4.96),(2828,1.06,113.56,-4.73),(2928,3.71,112.92,-4.98),
    (3197,3.71,112.92,-4.98),(3233,3.71,112.92,-2.09),(3266,2.48,113.67,-2.35),
    (3338,2.31,115.18,-3.26),(3591,2.31,115.18,-3.26),
    (3815,1.66,114.11,-.91),(3966,-.88,113.7,-1.56),(4198,-1.57,113.87,-1.77),
    (4299,-1.57,113.87,-3.34),(4377,-1.34,114.47,-4.47),(4432,-1.31,114.47,-4.62),
    (4447,-.62,114.38,-4.98),(4463,0.62,113.91,-5.13),(4476,1.63,113.72,-5.96),
    (4487,1.71,113.7,-6.58),(4501,1.71,113.7,-6.58),(4519,1.72,113.7,-6.89),
    (4536,1.69,113.64,-6.79),(4563,1.69,113.64,-6.79),(4586,1.31,113.43,-7.44),
    (4616,0.24,113.45,-7.96),(4704,-1.31,113.82,-8.16)]
DARK = [
    (1581,.58,115.01,-1.77),(1745,-1.12,115.38,-1.79),(1892,-1.69,115.37,-1.5),
    (1969,-1.69,115.37,1.12),(2096,-.27,114.86,1.72),(2200,-.27,114.86,1.72),
    (2220,-.27,114.86,.26),(2298,.46,114.29,1.38),(2387,.46,114.29,-1.21),
    (2491,-2.15,114.26,-1.76),(2539,-2.15,114.26,-4.14),
    (2567,-1.91,114.73,-4.71),(2585,-1.758,114.73,-4.712),
    (2608,-1.758,114.73,-4.712),(2629,-2.057,114.82,-4.97),
    (2658,-2.025,114.32,-5.95),(2692,-1.95,114.08,-6.05),
    (2748,-1.95,114.08,-6.05),(2786,-1.95,114.08,-3.42),
    (2899,-1.61,117.74,-3.16),(2975,-1.23,119.31,-4.16),
    (3044,-.41,119.41,-4.67),(3101,.38,119.16,-5.09),(3263,.78,114.66,-6.29),
    (3417,1.37,115.42,-3.98),(3634,1.37,115.42,-3.98),
    (3812,.61,114.79,-1.25),(3995,-2.02,114.37,-1.55),
    (4241,-2.02,114.37,-1.55),(4312,-2.02,114.37,-3.61),
    (4416,-2.11,114.99,-4.58),(4443,-2.01,114.98,-4.73),
    (4459,-1.29,114.89,-4.89),(4474,-0.43,114.71,-4.94),
    (4490,-0.046,114.43,-5.57),(4506,-0.046,114.4,-5.8),
    (4535,-0.09,113.92,-6.93),(4553,-0.34,113.75,-7.06),
    (4571,-0.34,113.75,-7.06),(4598,-1.24,113.89,-8.22),
    (4627,-1.98,114.87,-8.89),(4704,-1.98,114.87,-8.89)]


class _Route:
    def __init__(self,marks):
        self.path=marks
        self.frames=[row[0] for row in marks]

    def __call__(self,f):
        i = max(0,bisect_right(self.frames,f)-1)
        a = self.path[i]
        b = self.path[min(len(self.path)-1,i+1)]
        u = clamp((f-a[0])/max(1,b[0]-a[0]))
        # Match acceleration at the beginning/end of a run. Through-keys
        # preserve horizontal velocity, without steering past a resting mark.
        before = self.path[max(0,i-1)]
        after = self.path[min(len(self.path)-1,i+2)]
        def component(j):
            def tangent(x,y,z):
                v = (y[j]-x[j])/max(1,y[0]-x[0])
                w = (z[j]-y[j])/max(1,z[0]-y[0])
                return 2*v*w/(v+w) if v*w>0. else 0.
            return a[j]+(b[j]-a[j])*ease(u)+(b[0]-a[0])*u*(1-u)*(
                (1-u)*tangent(before,a,b)-u*tangent(a,b,after))
        return tuple(map(component,(1,2,3)))


# At the courtyard, X is measured in world space and Y from the centre
# of the path. Zero heading means facing east. Angles are in radians.
_LANE = 114.73
_EAST = -1.5*pi
_UP = Vector((0.,0.,1.))


def _bell(f,begin,peak,end):
    return ease((f-begin)/(peak-begin))*ease((end-f)/(end-peak))


# The lighter dog steps forward, shifts onto the forefeet, then turns toward
# the hens. The dark dog approaches at a slight angle, gathers, then follows.
_POSITIONS = (
    _Route([
        (2548,-1.229,0.,.001),(2561,-1.23,0.,.001),
        (2567,-1.225,-.002,.005),(2572,-1.211,-.004,-.012),
        (2578,-1.154,.001,-.022),(2584,-1.126,-.004,-.03),
        (2595,-1.113,-.01,-.046),(2604,-1.094,-.018,-.061),
        (2611,-1.082,-.02,-.079),(2616,-1.041,-.033,-.185),
        (2621,-.991,-.084,-.377),(2627,-.969,-.178,-.55),
        (2633,-.966,-.301,-.737),(2636,-.97,-.36,-.808),
        (2646,-.948,-.65,-1.153)]),
    _Route([
        (2548,-2.105,-.329,.434),(2555,-2.176,-.292,.316),
        (2562,-2.159,-.205,.239),(2568,-2.137,-.164,.161),
        (2571,-2.107,-.125,.112),(2574,-1.989,-.074,.086),
        (2578,-1.665,-.026,.063),(2581,-1.447,-.009,.046),
        (2585,-1.315,-.006,.038),(2588,-1.302,-.007,.017),
        (2593,-1.282,-.003,.009),(2599,-1.313,-.009,-.023),
        (2605,-1.274,-.014,-.021),(2610,-1.281,-.01,-.044),
        (2613,-1.334,-.014,-.063),(2617,-1.562,-.003,-.105),
        (2621,-1.847,.034,-.139),(2625,-1.994,.08,-.21),
        (2631,-2.056,.093,-.29),(2637,-2.049,.033,-.489),
        (2646,-2.038,-.111,-.894)]))


# (toe-off, touch-down, world X, lateral offset, heading). A pair of frame
# numbers links the end of the passage back to the ordinary walking track.
# Feet hold their ground between steps, even during the change of direction.
_FOOTFALLS = (
    {(-1,True): [(2566,2572,-.949,-.093,-.013),(2580,2585,-.914,-.118,-.045),
                 (2612,2618,-.888,-.222,-.311),(2622,2627)],
     ( 1,True): [(2571,2577,-.922,.077,.023),(2594,2599,-.894,.061,-.105),
                 (2616,2622,-.834,-.113,-.477),(2626,2632)],
     (-1,False):[(2574,2580,-1.443,-.113,.06),(2599,2604,-1.372,-.101,-.012),
                 (2617,2623,-1.295,-.108,-.302),(2626,2631)],
     ( 1,False):[(2566,2571,-1.421,.096,-.029),(2580,2586,-1.379,.107,-.056),
                 (2611,2617,-1.267,.098,-.219),(2622,2627)]},
    {(-1,True): [(2548,2554,-1.91,-.294,.255),(2560,2566,-1.879,-.195,.172),(2570,2622,-1.774,-.082,-.182),
                 (2625,2630)],
     ( 1,True): [(2553,2559,-1.996,-.086,.216),(2564,2569,-1.879,-.023,.13),(2572,2621,-1.695,.084,-.168),
                 (2625,2632)],
     (-1,False):[(2553,2559,-2.383,-.324,.213),(2564,2570,-2.211,-.211,.14),
                 (2572,2578,-1.704,-.136,.088),(2586,2591,-1.637,-.139,.034),
                 (2613,2618,-1.99,-.076,-.193),(2621,2626,-2.301,.018,-.303),
                 (2629,2633)],
     ( 1,False):[(2549,2554,-2.384,-.23,.344),(2559,2564,-2.347,-.09,.193),(2567,2572,-2.061,.025,.122),
                 (2578,2584,-1.655,.132,-.02),(2597,2602,-1.628,.141,-.042),
                 (2617,2623,-2.142,.154,-.12),(2625,2630)]})


class _Meeting:
    """A brief interaction on the lane. Use the actual skinned surfaces
    as constraints, and put the result on the existing editable joints.
    The later game of chase keeps the original animation curves.
    """
    def __init__(self,ground):
        self.height=lru_cache(None)(ground.ground)
        self.support={}

    @staticmethod
    def _skin(body):
        mesh=body.data
        mesh.calc_loop_triangles()
        return BVHTree.FromPolygons(_field(mesh.vertices,'co',3).tolist(),
               _field(mesh.loop_triangles,'vertices',3,'i').tolist(),all_triangles=True)

    def _measure(self,animal):
        # These are bind-pose coordinates. Store just the contact patch,
        # then transform the samples to the two animated body spaces.
        if animal.dark:
            self.chest=self._skin(animal.body)
            return
        self.back=self._skin(animal.body)
        self.ridge=[]
        for i in range(-4,5):
            for j in range(-14,13):
                p=self.back.ray_cast((i*.014,j*.009,.24),-_UP,.51)[0]
                if p is not None:
                    self.ridge.append(p)
        self.side={}
        for s in (-1,1):
            # Contact the sides of the ribs and leave room for the advancing
            # shoulder. Stagger the pads, with one slightly higher.
            q=(s*.21,-.23+s*.027,.013+s*.006)
            pt,n,_,_=self.back.ray_cast(q,(-s,0,0),.302)
            self.side[s]=(pt,n)

    def _contact(self,f,hip,axis):
        # Measure dorsal skin against the underside of the other thorax.
        # The motion includes a varying pitch and a small torsional swing.
        # Both affect the height at which the two coats meet.
        origin,saddle=self.support[f]
        inv=axis.inverted()
        lower=inv@(origin-hip)
        transform=inv@saddle
        ray=inv@_UP
        gap=-1.
        factor=1./ray.length_squared
        for p in self.ridge:
            q=lower+transform@p
            hit=self.chest.ray_cast(q-ray*.42,ray,.85)[0]
            if hit is not None:
                gap=max(gap,(q-hit).dot(ray)*factor)
        return gap

    def _step(self,x,lateral,heading):
        y=_LANE+lateral
        # Average the slope across the width of a paw, so that small
        # ground triangles under individual toes have little influence.
        a=_EAST+heading
        h=self.height
        dx=(h(x+.033,y)-h(x-.033,y))/.066
        dy=(h(x,y+.033)-h(x,y-.033))/.066
        tilt=(dy*cos(a)-dx*sin(a),-dx*cos(a)-dy*sin(a),a)
        return Vector((x,y,h(x,y)-.00152)),Euler(tilt).to_matrix()

    def _brace(self,side,f):
        origin,basis=self.support[f]
        p,n=self.side[side]
        normal=(basis.inverted().transposed()@n).normalized()
        point=origin+basis@p+normal*.00112
        # The pad lies flat against the flank. The toes curl down the rib
        # cage and the wrist floats a little farther out than the toes.
        tip=basis@Vector((0,-.512+.064*side,-1))
        y=-(tip-normal*tip.dot(normal)).normalized()
        x=y.cross(normal)
        rot=Matrix((x,y,normal)).transposed()
        return point+y*.014,rot

    def _tracks(self,animal):
        # Start and finish on real planted samples of the surrounding trot.
        self.steps={}
        self.outside={}
        self.first={}
        def old_foot(paw,t):
            def channel(o,label):
                keys=animal.keys[o,label]
                return keys[t-keys[0][0]][1:]
            origin=Vector(channel(animal.root,'location'))
            rot=Euler(channel(animal.root,'rotation_euler')).to_matrix()
            p=origin+rot@Vector(channel(paw,'location'))*animal.scale
            r=rot@Euler(channel(paw,'rotation_euler')).to_matrix()
            return p,r
        for k,plan in _FOOTFALLS[int(animal.dark)].items():
            paw=animal.legs[k][-1]
            self.outside[k]={t:old_foot(paw,t) for t in range(2548,2646)}
            self.first[k]=plan[0][0] if animal.dark else 2560
            a=self.outside[k][self.first[k]]
            steps=[]
            for lift,land,*target in plan:
                b=self._step(*target) if target else old_foot(paw,land)
                steps.append((lift,land,a,b))
                a=b
            self.steps[k]=steps

    def _foot(self,f,side,front):
        steps=self.steps[side,front]
        for start,stop,a,b in steps:
            if f<=start:
                if f<self.first[side,front]:
                    return *self.outside[side,front][f],0.,0.
                return *a,0.,0.
            if f>stop:
                continue
            # The two forelegs lift independently and land in reverse
            # order. During contact the reference frame is the other
            # dog's moving rib cage.
            if stop-start>20:
                reach=2581 if side<0 else 2584
                free=2615 if side<0 else 2613
                rising=f<2600
                t=clamp((f-start)/(reach-start) if rising else (stop-f)/(stop-free))
                u=ease(t)
                p,r=a if rising else b
                q,s=self._brace(side,f)
                arch=sin(pi*t)
                high=(.169 if rising else .138)+(.138 if side>0 else 0.)
                pos=p.lerp(q,u)+Vector((-.043,.115 if side>0 else -.087,high))*arch
                rot=r.to_quaternion().slerp(s.to_quaternion(),u)
                return pos,rot.to_matrix(),u,0.
            t=(f-start)/(stop-start)
            u=ease(t)
            p,r=a
            q,s=b
            dist=(p-q).length
            height=sin(pi*t)*min(.083,.008+dist*.19)
            pos=p.lerp(q,u)+Vector((0.,side*.19*height,height))
            rot=r.to_quaternion().slerp(s.to_quaternion(),u).to_matrix()
            rot=rot@Matrix.Rotation(5.7*height*cos(pi*t),3,'X')
            return pos,rot,0.,height
        return *self.outside[side,front][f],0.,0.

    def _leg(self,k,limb,hips,body):
        s,front=k
        arm,fore,lower,paw=limb
        f=self.f
        pt,orientation,contact,lift=self._foot(f,s,front)
        foot=(self.inverse@(pt-self.origin))/self.dog.scale
        rotation=self.inverse@orientation
        angles=rotation.to_euler('XYZ',self.footangles[k])
        self.footangles[k]=angles
        self.set(paw,'location',foot,1.)
        self.set(paw,'rotation_euler',angles,1.)
        anchor=Vector((s*(.08 if front else .074),-.165 if front else .254,
                       .423 if front else .427))-Vector(PELVIS)
        if self.dog.dark and not front:
            anchor.x+=s*.017*event(f,2573,2584,2614,2621)
        start=hips+body@anchor
        end=foot+rotation@Vector((0.,.001,.035))
        if front:
            wrist=end+rotation@Vector((0.,.019+.048*contact,.061-.043*contact+.023*lift))
        else:
            # Hocks open as the animal rises onto its rear feet. Under
            # load, spread the knees slightly, keeping the pastern short.
            press=event(f,2570,2581,2615,2623)
            push=press if self.dog.dark else 0.
            wrist=end+rotation@Vector((s*.006*press,.049-.024*push,.103+.017*push+.023*lift))
        d=wrist-start
        n=d.normalized()
        guide=Vector((s*(.125+.622*contact),1.,.067)) if front else Vector((s*.254,-1.,0.))
        bend_axis=(guide-n*n.dot(guide)).normalized()
        reach=.347 if front else .361
        bend=.5*sqrt(max(.006,max(reach,d.length+.008)**2-d.length_squared))
        elbow=start+d*.485+bend_axis*bend
        joint=(arm,fore,lower)
        for part,a,b,l in zip(joint,(start,elbow,wrist),(elbow,wrist,end),(.155,.161,.15)):
            v=b-a
            rotation=(-_UP).rotation_difference(v.normalized())
            self.set(part,'location',a)
            self.set(part,'rotation_quaternion',rotation)
            self.set(part,'scale',(1.,1.,v.length/l))

    def old(self,ob,attr):
        keys=self.dog.keys[ob,attr]
        return keys[self.f-keys[0][0]][1:]

    def set(self,ob,attr,value,weight=None):
        if weight is None:
            weight=self.mix
        keys=self.dog.keys[ob,attr]
        slot=self.f-keys[0][0]
        if weight<1.:
            old=keys[slot][1:]
            if attr=='rotation_quaternion':
                value=Quaternion(old).slerp(Quaternion(value),weight)
            else:
                value=blend(old,value,weight)
        keys[slot]=(self.f,*value)
        return value

    def _trunk(self):
        dog=self.dog
        f=self.f
        dark=dog.dark
        x,lat,theta=_POSITIONS[int(dark)](f)
        y=_LANE+lat
        self.origin=Vector(self.set(dog.root,'location',(x,y,self.height(x,y)-.004)))
        heading=self.set(dog.root,'rotation_euler',(0.,0.,_EAST+theta))
        rot=Euler(heading).to_matrix()
        self.inverse=rot.transposed()
        breathe=sin(.216*(f-2576)+(.71 if dark else 0.))
        if dark:
            gather=_bell(f,2564,2570,2576)
            rise=event(f,2569,2579,2615,2623)
            ready=_bell(f,2573,2578,2585)
            landing=_bell(f,2617,2623,2628)
            braced=event(f,2580,2584,2613,2617)
            on_left=_bell(f,2585,2590,2599)
            on_right=_bell(f,2596,2603,2609)
            pitch=.064*gather-.454*rise-.088*ready+.072*landing
            pitch+=.026*on_left-.025*on_right+.012*breathe
            sway=.0086*on_right-.0075*on_left+.0041*sin(.394*f+.76)
            up=.426+.026*rise+.026*braced-.045*gather+.034*ready-.031*landing+.03*_bell(f,2612,2617,2623)
            up+=.0042*breathe
            shoulder=.034*on_left-.026*on_right+.014*sin(.398*f)
            turn=.039*on_right-.026*on_left+.023*sin(.228*f+.5)
            scale=(1.+.015*braced+.006*breathe,1.+.008*ready-.007*braced,1.-.012*braced+.006*breathe)
        else:
            yield_back=event(f,2576,2584,2613,2621)
            settle=_bell(f,2578,2585,2591)
            left=_bell(f,2586,2593,2600)
            shift=_bell(f,2599,2605,2613)
            kick=_bell(f,2616,2620,2626)
            pitch=-.058*yield_back+.023*kick-.016*settle+.013*shift+.007*breathe
            sway=.004*sin(.301*f)+.0074*left-.0067*shift
            up=.426-.056*yield_back-.018*settle-.015*shift+.009*left+.004*breathe
            up-=.014*kick
            shoulder=.029*left-.032*shift+.012*cos(.316*f)
            turn=.023*left-.031*shift-.016*sin(.157*f)
            scale=(1.+.019*yield_back+.007*breathe,1.+.009*yield_back,1.-.021*yield_back+.008*breathe)
        stretch=blend((1.,1.,1.),scale,self.mix)
        dog.key(dog.body,'scale',f,stretch)
        angle=self.set(dog.body,'rotation_euler',(pitch,shoulder,turn))
        body=Euler(angle).to_matrix()@Matrix.Diagonal(Vector(stretch))
        axis=rot@body*dog.scale
        hips=Vector(blend(self.old(dog.body,'location'),(sway,.251,up),self.mix))
        base=self.origin+rot@hips*dog.scale
        if not dark:
            self.support[f]=(base,axis)
        elif 2571<=f<=2623:
            dh=self._contact(f,base,axis)
            if dh>-.13:
                close=event(f,2578,2583,2613,2617)
                clearance=dh+.00179
                hips.z+=max(clearance,clearance*close)/dog.scale
        self.set(dog.body,'location',hips,1.)
        return hips,body

    def _expression(self):
        f=self.f
        dog=self.dog
        dark=dog.dark
        quiet=event(f,2562,2579,2612,2627)
        attention=event(f,2613 if dark else 2610,2620 if dark else 2617,2631,2643)
        startle=_bell(f,2612 if dark else 2610,2617 if dark else 2615,2625)
        if dark:
            smell=event(f,2546,2556,2570,2576)
            check=_bell(f,2560,2564,2569)
            spring=event(f,2570,2579,2614,2622)
            search=sin(.644*(f-2557))*smell
            neck=.118+.204*smell+.487*spring-.083*attention+.061*search
            neck+=.069*_bell(f,2582,2589,2597)+.047*sin(.232*f)
            head=.057+.127*smell-.086*spring-.082*startle+.074*check
            head+=.041*cos(.353*f)
            turn=-.429*smell-.402*spring-.475*attention+.047*sin(.273*f+.36)
            tilt=.051*sin(.198*f)-.126*startle
            pant=.16-.14*smell+.094*spring+.19*attention+.11*cos(.429*f)
            tail=.17*sin(.267*f)-.39*spring-.36*attention
            wag=(.51-.32*quiet)*sin(.391*f+.5*sin(.167*f))
            brush=(tail,.19+.74*wag,-.38*wag)
            blink=min(1.,abs(f-2564)/1.96,abs(f-2585)/2.3,abs(f-2617)/1.91)
        else:
            glance=event(f,2551,2568,2574,2591)
            strain=_bell(f,2579,2585,2595)+.73*_bell(f,2597,2604,2611)
            sniff=_bell(f,2548,2559,2568)
            neck=.041+.226*strain+.229*sniff-.146*startle-.088*attention
            neck+=.04*sin(.27*f+.3)
            head=.022+.137*strain+.17*sniff-.055*attention+.056*cos(.243*f)
            turn=-.81*glance-.058*strain-.58*attention-.308*startle
            turn+=.103*sin(.211*f+.3)
            tilt=.092*glance-.143*startle+.048*cos(.361*f)
            pant=.31-.162*glance-.095*strain+.138*attention+.098*cos(.432*f+.83)
            tuck=event(f,2550,2564,2617,2630)
            wag=(1.-.92*tuck)*sin(.432*f+.06*sin(.187*f))
            curl=event(f,2579,2585,2609,2614)
            brush=(-1.13*tuck+.159*wag,1.062*tuck+.39*wag,-1.442*tuck-.147*curl-.23*wag)
            blink=min(1.,abs(f-2558)/2.,abs(f-2583)/2.18,abs(f-2614)/1.89)
        self.set(dog.neck,'rotation_euler',(neck,.41*tilt,turn*.55))
        self.set(dog.head,'rotation_euler',(head,tilt,turn*.45+.028*cos(.373*f)))
        self.set(dog.brush,'rotation_euler',brush)
        pant=clamp(pant)
        self.set(dog.jaw,'rotation_euler',(-.019+.26*pant,0.,0.))
        self.set(dog.tongue,'scale',(1.,.12+.94*pant,.08+.98*pant))
        self.set(dog.tongue,'rotation_euler',(.092*pant,.044*pant*sin(.78*f),.043*pant*cos(.63*f)))
        for s in (-1,1):
            self.set(dog.eyes[s],'scale',(1,1,max(.081,ease(blink))))
            cue=(2613 if dark else 2610)+(2 if s>0 else 0)
            listen=_bell(f,cue,cue+3,cue+10)
            back=_bell(f,2571+s,2577,2585) if dark else _bell(f,2577+s,2583,2592)
            flick=_bell(f,2590+s*3,2594+s*3,2602+s*3)
            angle=(-.24*back+.193*listen+.087*flick+.041*sin(.38*f+s),
                   s*(.093+.137*back+.123*flick-.052*listen),
                   s*(.23*flick+.108*sin(.273*f)+.276*listen)-.137*attention)
            self.set(dog.ears[s],'rotation_euler',angle)

    def pose(self,animal):
        self.dog=animal
        self._measure(animal)
        self._tracks(animal)
        self.footangles={k:Euler() for k in animal.legs}
        for f in range(2548,2646):
            self.f=f
            self.mix=event(f,2548,2559,2629,2645)
            if self.mix==0.:
                animal.key(animal.body,'scale',f,(1.,1.,1.))
                continue
            hips,body=self._trunk()
            self._expression()
            for k,limb in animal.legs.items():
                self._leg(k,limb,hips,body)


def pair(ground):
    scene=bpy.context.scene
    encounter=_Meeting(ground) if scene.get('willow_landing') and not scene.get('petal_style') else None
    for dark in (False,True):
        animal = Dog(dark)
        animal.animate(ground,encounter)

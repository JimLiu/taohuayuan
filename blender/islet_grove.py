"""石矶 · A bankside elm and its small spring plant community.

All placement is relative to ford's actual earth, deck and steps. Each bough
moves at a real wood joint. Crown, meadow and rafts have separate pigments so
the light and leaf colours can change through the seasons.
"""
from math import cos, hypot, pi, sin, sqrt, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector as V

import ford
import orchard
import wind

Z=V((0.,0.,1.))
GOLDEN=pi*(3.-sqrt(5.))
PREFIX='石矶 · '
DARK=V((.021,.104,.041))
MID=V((.108,.305,.045))
LIGHT=V((.368,.629,.111))
STEM=V((.079,.045,.018))


def _unit(a):
    return V((cos(a),sin(a),0.))


def _clip(x):
    return max(0.,min(1.,x))


def _paint(label):
    material=PREFIX+'透光花叶 · '+label
    if mat:=bpy.data.materials.get(material):return mat
    mat=orchard._silk().copy()
    mat.name=material
    mat.diffuse_color=(.13,.337,.059,1.)
    return mat


def _bark():
    name=PREFIX+'老干'
    if mat:=bpy.data.materials.get(name):return mat
    mat=orchard._bark().copy()
    mat.name=name
    tree=mat.node_tree
    base=tree.nodes['Principled BSDF'].inputs['Base Color']
    base.links[0].from_node.inputs[2].default_value=(1.11,1.08,1.04,1.)
    tone=tree.nodes.new('ShaderNodeMixRGB')
    tone.blend_type='MULTIPLY'
    tone.location=(-142,258)
    tone.inputs[0].default_value=1.
    color=tree.nodes.new('ShaderNodeVertexColor')
    color.layer_name='春色'
    color.location=(-410,37)
    tree.links.new(base.links[0].from_socket,tone.inputs[1])
    tree.links.new(color.outputs[0],tone.inputs[2])
    tree.links.new(tone.outputs[0],base)
    return mat


class _Brush:
    """A single local pivot, with IDs shared by the Blender and web exporters."""
    def __init__(self):
        self.v,self.c,self.f,self.uv=[],[],[],[]

    def put(self,v,c):
        self.v.append(v)
        self.c.append(c)
        return len(self.v)-1

    def rows(self,start,n,loop=False):
        for j in range(n if loop else n-1):
            k=start+j
            l=start+(j+1)%n
            self.f.extend(((k,l,l+n),(l+n,k+n,k)))

    def twig(self,path,radii,color=STEM,n=4):
        for j,p in enumerate(path):
            tangent=(path[min(len(path)-1,j+1)]-path[max(0,j-1)]).normalized()
            if not j:right=tangent.orthogonal().normalized()
            other=tangent.cross(right).normalized()
            right=other.cross(tangent)
            for i in range(n):
                a=tau*i/n
                self.put(p+radii[j]*(cos(a)*right+sin(a)*other),color*(.81+.24*sin(a)))
            if j:self.rows(len(self.v)-2*n,n,True)

    def leaf(self,p,d,size,width,c,tilt=.0,curl=.0):
        # Two curved stations either side of the rib. The asymmetry and
        # changing tilt give different colours to the two faces in side light.
        d=d.normalized()
        side=Z.cross(d).normalized()
        up=d.cross(side)
        u=side*cos(tilt)+up*sin(tilt)
        v=d.cross(u)
        u=-u
        a=self.put(p,c*.57)
        for t,w,h in ((.341,1.,.094),(.697,.818,.064)):
            mid=p+size*(t*d+(h+curl*t*t)*v+.036*u)
            self.put(mid-size*width*w*u,c*.81)
            self.put(mid+size*.042*v,c*1.21)
            self.put(mid+size*width*w*.91*u,c*.967)
        self.put(p+size*(d+(curl-.037)*v),c*1.17)
        self.f.extend(((a,a+2,a+1),(a,a+3,a+2),(a+4,a+5,a+7),(a+5,a+6,a+7)))
        self.rows(a+1,3)

    def finish(self,label,mat,pivot,parent=None,sway=0.):
        if not self.f:return
        data=bpy.data.meshes.new(PREFIX+label)
        n=len(self.v)
        xyz=np.array(self.v,dtype='f')-np.asarray(pivot,dtype='f')
        data.vertices.add(n)
        data.vertices.foreach_set('co',xyz.ravel())
        data.loops.add(3*len(self.f))
        data.loops.foreach_set('vertex_index',np.array(self.f,dtype='i').ravel())
        data.polygons.add(len(self.f))
        data.polygons.foreach_set('loop_start',np.arange(0,len(self.f)*3,3,dtype='i'))
        data.polygons.foreach_set('use_smooth',np.ones(len(self.f),dtype=bool))
        data.update()
        rgba=np.ones((n,4),dtype='f')
        rgba[:,:3]=np.asarray(self.c,dtype='f')
        colors=data.color_attributes.new('春色','BYTE_COLOR','POINT')
        colors.data.foreach_set('color',rgba.ravel())
        if self.uv:
            data.uv_layers.new(name='皮纹').uv.foreach_set('vector',np.asarray(self.uv,dtype='f').ravel())
        ob=orchard._link(data,mat,bpy.context.scene.collection)
        ob.location=pivot
        ob.parent=parent
        if sway:
            w=V(pivot)+(parent.location if parent else V())
            wind.key(ob,sway,*wind.phases(w.x,w.y,wind.GREEN))
        return ob


def _spline(points,stride):
    p=list(map(V,points))
    for k in range(len(p)-1):
        a,b,c,d=p[max(0,k-1)],p[k],p[k+1],p[min(len(p)-1,k+2)]
        for i in range(stride):
            t=i/stride
            yield b+.5*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)))
    yield p[-1]


def _timber(wood,controls,rng,n=16,stride=4):
    """Transport fluted bark around a curved load-bearing limb. The UV seam
    is split only at corners. Ridges follow the wood rather than the world."""
    rings=list(_spline(controls,stride))
    path=[V(r[:3]) for r in rings]
    phase=rng.uniform(-pi,pi)
    height=min(.91,max(.245,controls[0][-1]*7.))
    width=max(.29,tau*controls[0][-1]/height)
    u,v=rng.random(),rng.random()
    for j,(p,station) in enumerate(zip(path,rings)):
        tangent=(path[min(j+1,len(path)-1)]-path[max(j-1,0)]).normalized()
        if not j:right=tangent.orthogonal().normalized()
        else:
            v0=v
            v+=(p-path[j-1]).length/height
        across=tangent.cross(right).normalized()
        right=across.cross(tangent)
        t=j/(len(rings)-1)
        for k in range(n):
            a=k*tau/n
            q=a+.187*sin(4.2*t+phase)+.064*sin(11.*t+3.*a)
            swell=.064*cos(5.*q+phase)+.046*sin(7.*a-2.7*t)
            vein=sin(11.*q+phase)*cos(2.*q-3.*t)
            rib=.037*vein-.061*max(0.,cos(13.*q+2.23*t))**7
            normal=right*cos(a)+across*sin(a)
            bark=p+station[3]*normal*(1.+swell+rib)
            moss=_clip(.42+.57*normal.z+.39*sin(7.*q+2.48*v)-.367*abs(bark.z))
            c=V((1.22,1.16,1.137)).lerp(V((1.01,1.83,.682)),moss)
            wood.put(bark,c*(.912+2.79*rib))
        if j:
            wood.rows(len(wood.v)-2*n,n,True)
            for k in range(n):
                lo=u+k*width/n
                hi=lo+width/n
                wood.uv.extend(((lo,v0),(hi,v0),(hi,v),(hi,v),(lo,v),(lo,v0)))


# East is right as viewed from the southern bank. The near elbow bends back
# towards the pavilion before sending a low branch out over the open pond.
_BOLE=((-.065,.029,-.27,.561),(.01,0.,.015,.416),(.162,-.041,.421,.323),
       (.295,.061,.884,.295),(.195,.134,1.264,.329),(-.021,.156,1.622,.273),
       (-.388,.049,2.186,.244),(-.525,.131,2.646,.198),(-.432,.236,3.182,.149),
       (-.583,.194,3.607,.118),(-.342,.118,4.094,.084),(-.465,.224,4.42,.062))
_LIMBS=(
    ((.242,.089,1.13,.217),(-.165,-.063,1.487,.157),(-.723,-.167,1.845,.128),
     (-1.187,-.226,2.217,.116),(-1.869,-.179,2.337,.084),(-2.463,-.35,2.288,.056)),
    ((-.426,.076,2.281,.17),(-.938,.001,2.696,.142),(-1.244,.117,3.127,.1),
     (-1.697,.202,3.273,.072),(-2.061,.141,3.56,.051)),
    ((-.427,.232,3.179,.141),(-.793,.366,3.529,.094),(-1.19,.461,3.754,.074),
     (-1.286,.417,4.128,.061)),
    ((-.11,.113,1.745,.175),(.024,.303,2.239,.134),(.085,.397,2.713,.111),
     (.067,.541,3.095,.091),(.522,.835,3.599,.081),(1.231,.844,3.838,.055)),
    ((-.461,.166,2.94,.13),(-.107,-.121,3.361,.103),(.357,-.223,3.561,.071),
     (.627,-.31,3.923,.05)),
    ((-.553,.213,3.665,.094),(-.122,.409,3.981,.073),(.237,.575,4.193,.056)),
    ((-.412,.086,2.253,.116),(-.577,.576,2.669,.084),(-.961,1.075,2.822,.067)),
    ((-1.186,-.222,2.206,.075),(-1.535,-.37,2.141,.049),(-1.723,-.592,1.933,.027),
     (-2.062,-.679,1.831,.009),(-2.263,-.752,1.89,.0018)),
)
# Limb index and anchor station, centre, horizontal breadth and vertical fullness.
_CROWN=(
    (0,-1,(-3.174,-.492,2.347),.737,.382),(0,-1,(-2.528,-1.133,2.519),.698,.297),
    (0,-2,(-2.389,.402,2.507),.779,.37),(0,-2,(-1.879,-.223,2.668),.584,.373),
    (0,-3,(-1.143,-.974,2.417),.602,.314),(1,-1,(-2.531,.289,3.748),.745,.439),
    (1,-2,(-2.076,-.448,3.596),.712,.498),(1,-3,(-1.327,-.714,3.279),.541,.428),
    (2,-1,(-1.516,.686,4.373),.796,.483),(2,-2,(-1.675,1.118,3.956),.58,.444),
    (3,-1,(1.823,.987,4.039),.727,.535),(3,-1,(1.384,.393,4.438),.704,.505),
    (3,-2,(.88,1.388,4.133),.617,.425),(4,-1,(1.076,-.446,4.055),.641,.516),
    (4,-2,(.086,-.987,3.886),.639,.501),(5,-1,(.487,.712,4.832),.864,.565),
    (6,-1,(-1.453,1.436,3.251),.676,.455),(6,-1,(-.235,1.707,3.388),.633,.394),
    (8,-1,(-.484,-.106,4.942),.871,.591),(8,-2,(-.839,-.629,4.337),.846,.489),
    (8,-2,(-.224,.99,4.425),.853,.546),
)


def _panicle(mesh,rng,root,axis,length,shade,compact=False,light=1.):
    """An outward spray of alternate leaves with young tips tilted skywards."""
    rand=rng.uniform
    tangent=axis.normalized()
    path=[root,root+axis*.431+.022*Z,root+axis]
    r=.009 if not compact else .0051
    mesh.twig(path,[r,r*.629,r*.12])
    n=rng.randint(11,16) if not compact else rng.randint(7,11)
    angle=rand(0,tau)
    for j in range(n):
        t=(j+rand(.337,.794))/n
        p,_=orchard._sample(path,t)
        radial=orchard._radial(tangent,angle+j*GOLDEN)
        direction=radial+tangent*(.4+.641*t)+Z*(.154+.311*t)
        c=shade.lerp(LIGHT,(.069+.538*t**4)*rand(.6,1.17))*rand(.658,1.1)*light
        mesh.leaf(p,direction,length*rand(.751,1.269)*(1.12-.285*t),
                  rand(.217,.341),c,rand(-.965,.972),rand(-.41,.148))


def _pad(rng,start,center,r,h):
    mesh=_Brush()
    rand=rng.uniform
    fork=start.lerp(center,.46)-Z*h*.35
    mesh.twig([start,start.lerp(fork,.6)+.041*Z,fork,center],
              [.071,.052,.039,.012],STEM,8)
    phase=rand(0,tau)
    for j in range(7):
        a=phase+j*GOLDEN
        d=_unit(a)
        off=V((r*d.x,.876*r*d.y,0))*rand(.366,.657)
        lift=rand(-.359,.611)*h
        cluster=center+off+Z*lift
        base=fork.lerp(center,rand(.15,.73))
        knee=base.lerp(cluster,.654)-Z*h*.19
        mesh.twig([base,knee,cluster],[.032,.024,.009],STEM,5)
        hue=_clip(.189+.28*(center.z-2.51)+.323*lift/h+.248*rand(-1.,1.))
        shade=DARK.lerp(MID,hue)
        size=.94 if lift>0 else .827
        for k in range(6):
            az=a+GOLDEN*k
            reach=r*rand(.244,.58)
            tip=cluster+_unit(az)*reach+Z*rand(-.17,.355)*h
            if k==0:tip+=Z*.548*h
            root=knee.lerp(cluster,rand(.188,.988))
            light=.67+.766*_clip((tip.z-center.z)/h+.227+.092*(center.z-3.1))
            _panicle(mesh,rng,root,tip-root,rand(.134,.189)*size,shade,light=light)
    return mesh


def _ancient_tree(rng):
    x,y=ford.TREE
    foot=V((x,y,ford.surface(x,y)))
    wood=_Brush()
    _timber(wood,_BOLE,rng,42,6)
    for stations in _LIMBS:_timber(wood,stations,rng,22,5)
    for j in range(9):
        d=_unit(j*GOLDEN+.255)
        curve=Z.cross(d)*rng.uniform(-.295,.301)
        span=rng.uniform(.733,1.319)
        roots=[]
        for t,h,r in ((0.,.411,.186),(.275,.159,.149),(.552,.061,.087),
                      (.77,.024,.058),(1.,-.091,.024)):
            v=d*t*span+curve*sin(pi*t)
            v.z=ford.surface(x+v.x,y+v.y)-foot.z+h
            roots.append((*v,r))
        _timber(wood,roots,rng,12,3)
    tree=wood.finish('伏水老榆',_bark(),V())
    tree.location=foot
    wind.key(tree,.0017,*wind.phases(x,y,wind.GREEN))
    for i,(limb,node,center,r,h) in enumerate(_CROWN):
        start=V((_BOLE if limb==8 else _LIMBS[limb])[node][:3])
        pad=_pad(rng,start,V(center),r,h)
        pad.finish('迎风榆梢 '+str(i+1),_paint('榆冠'),start,tree,rng.uniform(.016,.043))
    return tree


def _tendrils(tree,rng):
    """Lay an ivy leader on the actual bark and trail its new shoots below."""
    from mathutils.bvhtree import BVHTree
    data=tree.data
    surface=BVHTree.FromPolygons([v.co for v in data.vertices],
                                  [f.vertices[:] for f in data.polygons],all_triangles=True)
    rand=rng.uniform
    ivy=_Brush()
    for j in range(3):
        path=[]
        for i,station in enumerate(_spline(_BOLE[1:7],9)):
            a=-2.41+.66*j+.041*i+.19*sin(i*.275+j)
            target=V(station[:3])+_unit(a)*(station[3]+.038)
            p,n,_,_=surface.find_nearest(target)
            p+=n*.006
            path.append(p)
            if i%2==0:
                tip=n*.36+_unit(a+(-1)**(i//2)*1.49)-Z*rand(.015,.56)
                ivy.leaf(p,tip,rand(.075,.157),rand(.256,.553),
                         DARK.lerp(MID,rand(.06,.71)),rand(-1.03,.96),-.29)
        ivy.twig(path,[.014-.009*i/len(path) for i in range(len(path))])
    ivy.finish('攀援',_paint('藤叶'),V(),tree)
    # The sparse lower spur is a useful break between the two fans of leaves.
    spur=_Brush()
    base=V(_LIMBS[7][-2][:3])
    for u in range(4):
        a=rand(0,tau)
        stem=base+_unit(a)*rand(.17,.34)+Z*rand(.03,.225)
        _panicle(spur,rng,base,stem-base,.107,DARK,True)
    spur.finish('疏芽',_paint('榆冠'),base,tree,.052)
    for k in range(5):
        start=V(_LIMBS[0][-2][:3]).lerp(V(_LIMBS[0][-1][:3]),.415+.137*k)
        start.z-=.017
        h=(.371,.678,.301,.758,.511)[k]
        drape=_Brush()
        path=[]
        for i in range(11):
            u=i/10
            p=start-V((.137*sin(pi*u+k)*u,.121*sin(4.11*u+k)*u,h*u))
            path.append(p)
            if i>1 and rng.random()>.16:
                d=_unit(GOLDEN*i+k)+Z*rand(-.88,.33)
                drape.leaf(p,d,rand(.064,.11),.417,DARK.lerp(MID,.071+.064*i),
                           rand(-.7,.98),-.436)
        drape.twig(path,[.0058-i*.00046 for i in range(11)],STEM,3)
        drape.finish('垂蔓',_paint('藤叶'),start,tree,.127+.017*k)


_SHRUBS=( # x, y, height, breadth
    (-22.713,97.164,1.23,.76),(-22.86,98.47,.888,.64),
    (-23.83,99.212,1.019,.587),(-22.268,97.521,.534,.49),
    (-27.199,96.474,.742,.592),(-28.671,97.494,.619,.522),
    (-27.19,98.93,1.09,.67),(-26.176,95.919,.389,.349),
    (-27.184,97.318,.791,.425),(-23.092,96.84,.534,.377),
    (-25.633,99.391,.803,.541),(-28.386,98.948,.754,.47)
)


def _shrub(rng,index,x,y,height,radius,bed=None):
    if bed is None:
        if not ford.plantable(x,y):return
        bed=ford.surface(x,y)
    rand=rng.uniform
    anchor=V((x,y,bed-.038))
    mesh=_Brush()
    buds=_Brush()
    bloom_rng=Random(923+index)
    blossom={0:(.991,.617,.657),4:(1.,.822,.656),5:(.965,.352,.381),
             8:(.997,.524,.618),9:(1.,.815,.478),10:(1.,.821,.722),
             12:(.983,.434,.529),14:(.973,.823,.582)}.get(index)
    phase=rand(0,tau)
    scale=.50+.61*height
    for j in range(7 if height>.68 else 5):
        a=phase+j*GOLDEN
        d=_unit(a)
        at=anchor+_unit(rand(0,tau))*rand(.027,.106)-Z*.071
        reach=.071+.71*j/7.
        direction=d*(radius*reach)+Z*height*(.947-.452*reach+rand(-.1,.18))
        elbow=at+direction*.52+Z*rand(-.053,.068)+d*.051
        end=at+direction
        mesh.twig([at,at.lerp(elbow,.46)+Z*.023,elbow,elbow.lerp(end,.55)+d*.045,end],
                  [i*scale for i in (.029,.024,.018,.011,.007)],STEM,6)
        tint=DARK.lerp(MID,rand(.049,.77))
        for i in range(7):
            az=a+GOLDEN*i
            root=elbow.lerp(end,.12+.143*i)
            arm=(d*.126+_unit(az)*rand(.126,.274)+Z*rand(.141,.349))*scale
            _panicle(mesh,rng,root,arm,rand(.107,.17)*min(1.,scale),tint,True)
            if blossom and i>2 and bloom_rng.random()<.329:
                tip=root+arm
                up=(arm.normalized()+V((0.,-.699,.612))).normalized()
                for k in range(1+(j+i)%2):
                    normal=(up+_unit(k*2.71+j)*.355).normalized()
                    p=tip+normal*(.071+.034*k)
                    buds.twig([tip,p],[.003,.001],MID,3)
                    _daisy(buds,bloom_rng,p,bloom_rng.uniform(.039,.067),V(blossom),normal,5)
    stem=mesh.finish('檐下新丛',_paint('灌丛'),anchor,None,rand(.043,.079))
    if buds.v:
        flowers=buds.finish('花信',_paint('野花'),anchor)
        flowers.parent=stem
        flowers.location=(0,0,0)


def _grass(mesh,rng,root,h,n,wet=False):
    rand=rng.uniform
    tone=rand(.56,1.141)
    for i in range(n):
        az=GOLDEN*i+rand(-.51,.51)
        d=_unit(az)
        normal=Z.cross(d)
        length=rand(.659,1.271)*h
        bend=rand(.239,.891)*(1. if not wet else .58)
        width=rand(.006,.017)*(1.18 if wet else .79)
        at=root+d*rand(.0,.049)
        spine=d*(bend*length)
        c=V((.125,.291,.051)).lerp(V((.416,.541,.061)),rand(.0,.69))*tone
        for t,w in ((0.,.606),(.382,1.),(.731,.699),(1.,.039)):
            p=at+spine*t**1.51+Z*(length*t*(1.-1.18*bend**2*t*t))
            cross=normal*(1.-.616*t)+d*(.543*t)
            lit=c*(.25+.861*t)
            mesh.put(p-width*w*cross,lit*.74)
            mesh.put(p+width*w*cross,lit)
            if t:mesh.rows(len(mesh.v)-4,2)
        if wet and i%9==1:
            # A few early, slim tawny seed heads above the sedges.
            start=at+Z*length*1.13+spine*.56
            mesh.twig([at,start,start+Z*.074+spine*.111],
                      [.003,.009,.0018],V((.377,.266,.07)),4)


def _frond(mesh,rng,root,az,length):
    rand=rng.uniform
    d=_unit(az)
    across=Z.cross(d)
    factor=rand(.611,1.01)
    def spine(t):
        return root+length*(d*t**1.316+Z*factor*(1.949*t-t*t*1.613))
    mesh.twig([spine(i/8) for i in range(9)],[.006-.00059*i for i in range(9)],
              V((.095,.191,.031)),3)
    for i in range(10):
        t=.194+.084*i
        color=DARK.lerp(MID,.198+.68*t)*rand(.711,1.311)
        for s in (-1,1):
            v=across*s+d*(.22+.691*t)-Z*.134
            size=(.028+.229*sin(t*pi)**.789)*length
            mesh.leaf(spine(t+.01*s),v,size,.181,color,s*.276,-.175)


def _daisy(mesh,rng,p,r,c,up,petals=7):
    """Wild roses with turned petal edges and a small raised ochre centre."""
    right=up.orthogonal().normalized()
    other=up.cross(right)
    phase=rng.uniform(0,tau)
    for i in range(petals):
        a=tau*i/petals+phase
        axis=right*cos(a)+other*sin(a)
        side=axis.cross(up)
        w=.58 if petals==5 else .369
        lift=up*r*rng.uniform(.17,.55)
        v=axis*r*rng.uniform(.884,1.111)
        root=mesh.put(p+v*.089,c*.46)
        mesh.put(p+v*.529+lift*.83-side*w*r,c*.938)
        mesh.put(p+v*.642+lift*.257,c*.934)
        mesh.put(p+v*.529+lift*.62+side*w*r,c*.819)
        mesh.put(p+v*.947+lift*.86-side*w*r*.51,c*1.15)
        mesh.put(p+v+lift*.79,c*1.1)
        mesh.put(p+v*.941+lift+side*w*r*.51,c)
        mesh.f.extend(((root,root+2,root+1),(root,root+3,root+2)))
        mesh.rows(root+1,3)
    base=mesh.put(p+up*r*.297,(1.,.656,.068))
    for i in range(8):
        a=tau*i/8
        mesh.put(p+r*((right*cos(a)+other*sin(a))*.287+up*.121),(.924,.327,.033))
        mesh.f.append((base,base+1+i,base+1+(i+1)%8))


def _outcrops():
    """The loose stones are a separate, world-space mesh above the earth."""
    from mathutils.bvhtree import BVHTree
    shoreline=bpy.data.objects.get('柳汀 · 水际层岩')
    if not shoreline:return None
    mesh=shoreline.data
    return BVHTree.FromPolygons([v.co for v in mesh.vertices],
                                [face.vertices[:] for face in mesh.polygons])


def _seedbed(stones,p,q):
    """Move a stem out of the rock into the closest gap on the same slope.
    Keep the random sample stream independent of how many stones are present.
    """
    if not stones:return
    soil=ford.surface(p.x,p.y)
    axis=(q-p).normalized()
    length=(q-p).length
    for k in range(236):
        offset=_unit(k*GOLDEN)*(.054*sqrt(k))
        at=p+offset
        if not ford.plantable(at.x,at.y):continue
        offset.z=ford.fringe(at.x,at.y)-soil
        at.z+=offset.z
        top=stones.ray_cast(at+Z*1.5,-Z)[0]
        if top and top.z>at.z+.071:continue
        if stones.ray_cast(at,axis,length+.039)[0]:continue
        if stones.find_nearest(q+offset,.053)[0]:continue
        p+=offset
        q+=offset
        return


def _meadow(rng,stones):
    rand=rng.uniform
    # Root patches follow the terrace heights independently. Soft blades are
    # buried to cover the very small vertical deflection of the lateral gust.
    for i in range(10):
        for j in range(6):
            patch=_Brush()
            point=V((ford.CX+.783*(i-4.5),ford.CY+.747*(j-2.5),0))
            point.z=ford.surface(point.x,point.y)
            for k in range(73):
                x,y=point.x+rand(-.416,.416),point.y+rand(-.417,.417)
                if not ford.plantable(x,y):continue
                if hypot(x-ford.TREE[0],y-ford.TREE[1])<.257:continue
                z=ford.surface(x,y)
                richness=.563+.278*cos(x*6.19+y*2.31)+.188*sin(y*6.79)
                if rng.random()>richness+.136:continue
                at=V((x,y,z-.061))
                _grass(patch,rng,at,rand(.117,.206)+.072*richness,rng.randint(6,13))
            patch.finish('石间芳草',_paint('莎草'),point,None,.055)
    for i in range(29):
        a=tau*i/29.+.046
        r=rand(.721,.896)
        x=ford.CX+3.8*cos(a)*r
        y=ford.CY+2.3*sin(a)*r
        if not ford.plantable(x,y):continue
        p=V((x,y,ford.surface(x,y)-.011))
        fern=_Brush()
        for k in range(5):
            _frond(fern,rng,p,a+GOLDEN*k,rand(.226,.46))
        fern.finish('阴坡蕨',_paint('蕨叶'),p,None,.063)
    for i in range(23):
        a=GOLDEN*i
        r=rand(.719,.891)
        x=ford.CX+3.8*cos(a)*r
        y=ford.CY+2.3*sin(a)*r
        anchor=V((x,y,ford.surface(x,y)))
        flowers=_Brush()
        roots=[]
        color=V(((.998,.712,.608),(.962,.243,.272),(1.,.862,.649),
                 (.773,.418,.743),(.944,.768,.704))[i%5])
        for j in range(rng.randint(6,14)):
            x,y=anchor.x+rand(-.376,.376),anchor.y+rand(-.279,.279)
            if not ford.plantable(x,y):continue
            p=V((x,y,ford.surface(x,y)-.039))
            d=_unit(rand(0,tau))
            q=p+d*rand(.072,.162)+Z*rand(.192,.411)
            _seedbed(stones,p,q)
            roots.append(p)
            middle=p.lerp(q,.5)+d*.023
            flowers.twig([p,middle,q],[.0041,.0031,.0017],MID,3)
            for sign in (-1,1):
                flowers.leaf(middle,d*sign+Z*.23,.091,.318,MID,.47,-.236)
            up=(Z+_unit(rand(0,tau))*rand(.3,1.384)).normalized()
            _daisy(flowers,rng,q,rand(.033,.062),color,up,5 if i%3 else 7)
        if roots:flowers.finish('野蔷薇与堇花',_paint('野花'),sum(roots,V())/len(roots),None,.071)


def _primroses(stones):
    """Small, pale blooms come forward against the north side of the scree."""
    rng=Random(3071)
    rand=rng.uniform
    for i,(x,y,h,n) in enumerate(((-28.74,97.28,.43,9),(-27.94,96.96,.546,11),
                 (-27.45,96.35,.517,7),(-26.66,96.114,.517,10),(-25.527,95.837,.406,12),
                 (-23.15,96.696,.405,9),(-22.313,97.574,.598,12),(-27.47,98.395,.242,8))):
        anchor=V((x,y,ford.surface(x,y)))
        spray=_Brush()
        roots=[]
        for j in range(n):
            d=_unit(j*GOLDEN)
            p=anchor+d*rand(.044,.207)
            if not ford.plantable(p.x,p.y):continue
            p.z=ford.surface(p.x,p.y)-.056
            q=p+(d+V((0.,-.73,0.)))*rand(.067,.171)+Z*rand(.69,1.1)*h
            _seedbed(stones,p,q)
            roots.append(p)
            bend=p.lerp(q,.428)+d*.037
            spray.twig([p,bend,q],[.0038,.0031,.0016],MID,3)
            spray.leaf(bend,d+Z*.19,.173,.223,MID,.723,-.165)
            normal=(Z*.851+_unit(rand(.0,tau))*.646+V((0.,-.39,0.))).normalized()
            color=V((.988,.867,.561 if i%2 else .822))
            _daisy(spray,rng,q,rand(.029,.061),color,normal,7)
        if roots:spray.finish('晓黄与露白',_paint('野花'),sum(roots,V())/len(roots),None,.071)


def _pad_leaf(mesh,rng,p,r):
    # Radial veins fan out from the petiole; the V-notch remains open in
    # the actual geometry and its reflection, including from a grazing angle.
    n=21
    phase=rng.uniform(0,tau)
    bend=rng.uniform(-.024,.051)
    split=rng.uniform(.147,.436)
    tint=V((.048,.204,.107)).lerp(V((.258,.436,.072)),rng.random())
    tint*=rng.uniform(.527,1.062)
    center=mesh.put(p,tint*.527)
    for i in range(n+1):
        u=i/n
        a=u*(tau-split)+phase
        d=_unit(a)
        size=r*(1.+.048*sin(5*a)-.029*cos(8.*a))
        ridge=.024*sin(a*7.+1.)+.041*cos(a*3.)+bend*sin(a-phase)
        for t in (.487,.934,1.):
            v=_unit(phase)*(-r*.139*t)
            lift=.009+.09*t**3+ridge*t*t
            color=tint*(.89+.15*(i%2)+.078*sin(a*5.)+.344*(t==1.))
            mesh.put(p+size*(d*t+Z*lift)+v,color)
        if i:
            k=center+1+(i-1)*3
            mesh.f.append((center,k,k+3))
            mesh.rows(k,3)


def _tuft(mesh,p,angle,span,rise,rng,n):
    """Arching strap leaves. Blades fold down either side of a midrib."""
    rand=rng.uniform
    for j in range(n):
        az=angle+rand(-1.54,1.54)
        d=_unit(az)
        normal=Z.cross(d)
        w=rand(.011,.022)*min(1.,span*3.12)
        stem=p+d*rand(.019,.072)
        lean=rand(-.218,.224)
        length=span*rand(.56,1.128)
        high=rise*rand(.864,1.17)
        droop=rand(.617,1.193)
        twist=rand(-1.107,1.121)
        tone=V((.061,.171,.033)).lerp(V((.294,.483,.083)),rand(0.,1.))
        for i in range(8):
            t=i/7.
            axis=d+normal*lean*t
            q=stem+axis*(length*t**1.64)+Z*(high*t*(2.44-2.21*t*droop))
            tangent=(axis*(1.64*length*t**.64)+Z*(high*(2.44-4.42*t*droop))).normalized()
            u=normal*cos(t*twist)+tangent.cross(normal)*sin(t*twist)
            v=tangent.cross(u)
            width=w*(.026+.967*(1.-t**3))
            color=tone*(.293+.837*t)
            mesh.put(q-(u+v*.11)*width,color*.764)
            mesh.put(q+v*.193*width,color*1.327)
            mesh.put(q+(u-v*.32)*width,color)
            if i:mesh.rows(len(mesh.v)-6,3)


def _pocket(stones,x,y,search=.19):
    """Sample exposed earth instead of placing flowers through rock tops."""
    for j in range(29 if search else 1):
        radius=search*sqrt(j/28.)
        u=x+radius*cos(j*GOLDEN)
        v=y+radius*sin(j*GOLDEN)
        z=ford.fringe(u,v)
        if z<ford.WATER+.013 or u> -21.507:continue
        p=V((u,v,z))
        if stones:
            hit=stones.ray_cast(p+Z*1.44,-Z)[0]
            if hit and hit.z>z+.025:continue
        return p


def _runners(stones):
    """Set creeping stems against the exposed lip of each mapped ledge."""
    if not stones:return
    rng=Random(38276)
    rand=rng.uniform
    for x,y,az,span,fall in ((-30.573,98.099,3.898,.428,.304),
            (-30.412,98.386,4.245,.246,.217),(-30.113,97.809,5.092,.266,.219),
            (-29.817,97.354,4.572,.215,.189),(-21.625,96.185,5.213,.288,.351),
            (-22.321,95.942,4.747,.194,.166),(-21.475,96.423,.107,.171,.218)):
        root=stones.ray_cast(V((x,y,1.36)),-Z)[0]
        if not root:continue
        ivy=_Brush()
        for j in range(4):
            d=_unit(az+rand(-.876,.881))
            side=Z.cross(d)
            length=span*rand(.711,1.159)
            h=fall*rand(.621,1.072)
            start=root-Z*.016
            path=[start]
            for i in range(1,11):
                a=pi*.05*i
                p=root+d*(length*sin(a))-Z*(h*(1.-cos(a)))+side*.026*sin(a*4.)
                norm=(Z*cos(a)+d*sin(a)).normalized()
                hit=stones.ray_cast(p+norm*.113,-norm,.188)[0]
                if hit:p=hit+norm*.005
                step=(p-path[-1]).length
                if step>.111:break
                if step<.011:continue
                path.append(p)
                size=rand(.053,.126)*(1.-.032*i)
                color=DARK.lerp(MID,rand(.16,.68)+.024*i)
                direction=side*(-1)**i+norm*.409+d*.574-Z*.147*i
                ivy.leaf(p,direction,size,rand(.297,.491),color,rand(-.756,.837),-.173)
            if len(path)>1:
                ivy.twig(path,[.0047-.00029*i for i in range(len(path))],STEM,3)
        ivy.finish('青络依岩',_paint('藤叶'),root,None,.035)


def _wings(stones):
    """Flora of the low shelves. Leave the pale faces of both slabs bare."""
    _runners(stones)
    rng=Random(57917)
    rand=rng.uniform
    for index,(x,y,height,r) in enumerate(((-29.38,98.431,.538,.502),
                    (-29.322,97.895,.282,.356),(-22.041,96.862,.377,.382))):
        p=_pocket(stones,x,y)
        if p:_shrub(rng,12+index,p.x,p.y,height,r,p.z)
    for i,(cx,cy,w,d,theta) in enumerate(ford.WINGS):
        # Divide the shelf into short swaying patches. Roots sit below the
        # surface to accommodate the slight rotation of a shared patch.
        for j in range(3):
            for k in range(2):
                tuft=_Brush()
                pivot=V((cx+(j-1)*w*.524,cy+(.746*k-.373)*d,0.))
                pivot.z=ford.fringe(*pivot[:2])
                for q in range(92):
                    x,y=pivot.x+rand(-.49,.49),pivot.y+rand(-.451,.451)
                    if ford.fringe(x,y)-ford.surface(x,y)<.038:continue
                    at=_pocket(stones,x,y,0.)
                    if not at:continue
                    h=rand(.163,.274)*(1.+.239*sin(6.1*x-2.63*y))
                    _grass(tuft,rng,at-Z*.072,h,rng.randint(6,11),at.z<-.031)
                tuft.finish('石隙细草',_paint('莎草'),pivot,None,.045)
    # Cliffs collect ferns and pale saxifrage. Stem and flower share an
    # anchor and a birth order for the four-season version.
    for i,(x,y,az,length) in enumerate(((-30.58,98.413,4.113,.451),
            (-29.731,98.147,3.44,.442),(-29.639,97.798,4.113,.518),
            (-29.192,97.548,4.317,.396),(-29.771,98.709,2.433,.427),
            (-22.453,96.402,5.329,.476),(-21.813,96.802,5.233,.44))):
        p=_pocket(stones,x,y,.24)
        if not p:continue
        p.z-=.037
        fern=_Brush()
        for k in range(4):
            _frond(fern,rng,p,az+rand(-1.263,1.263),length*rand(.692,1.212))
        fern.finish('石上舒蕨',_paint('蕨叶'),p,None,.052)
        buds=_Brush()
        col=V((.993,.851,.619) if i%3 else (.967,.439,.568))
        for k in range(rng.randint(4,8)):
            d=_unit(az+rand(-1.366,1.366))
            a=p+d*rand(.007,.064)
            q=a+d*rand(.039,.244)+Z*rand(.284,.457)
            b=a.lerp(q,.436)+d*.026
            if stones and (stones.ray_cast(a,(b-a).normalized(),(b-a).length)[0]
                    or stones.ray_cast(b,(q-b).normalized(),(q-b).length+.053)[0]
                    or stones.find_nearest(q,.055)[0]):continue
            buds.twig([a,b,q],[.0038,.0032,.0016],MID,3)
            buds.leaf(b,d+Z*.348,.107,.232,MID,.541,-.211)
            up=(Z+d*.446+V((.272,-.332,0.))).normalized()
            _daisy(buds,rng,q,rand(.029,.049),col,up,5)
        buds.finish('岩隙碎锦',_paint('野花'),p,None,.063)
    # The first three fans spill from the gaps between the landing and bank.
    for u,v,az,length,height in ((-.94,-1.626,5.437,.309,.477),
            (-.828,-1.797,5.39,.431,.463),(-.767,-2.049,5.622,.337,.403),
            (-.724,-2.159,5.792,.293,.297),(-.608,-2.353,5.818,.244,.258),
            (.964,-1.955,4.386,.251,.282)):
        x,y,_=ford._world(u,v,0.)
        p=V((x,y,ford.fringe(x,y)-.052))
        leaves=_Brush()
        _tuft(leaves,p,az,length,height,rng,14 if u<0 else 8)
        leaves.finish('阶边兰草',_paint('莎草'),p,None,.061)
    for x,y,az,h in ((-30.576,98.413,3.285,.336),(-29.77,97.822,3.697,.511),
                     (-29.262,97.599,4.526,.418),(-22.372,96.298,4.458,.397),
                     (-21.891,96.89,5.951,.412),(-21.67,96.861,5.38,.293)):
        p=_pocket(stones,x,y,.171)
        if not p:continue
        p.z-=.047
        grass=_Brush()
        _tuft(grass,p,az,h*1.145,h,rng,13)
        _grass(grass,rng,p,h*1.161,19,True)
        grass.finish('矶上垂莎',_paint('水草'),p,None,.074)


def _pad_flower(mesh,rng,p,color):
    stem=p+_unit(rng.uniform(0,tau))*.027
    q=stem+Z*rng.uniform(.037,.086)
    up=(Z+_unit(rng.uniform(0,tau))*.559).normalized()
    mesh.twig([p-Z*.031,stem,q],[.006,.004,.002],MID,4)
    _daisy(mesh,rng,q,rng.uniform(.034,.057),V(color),up,5)


def _drift(raft,anchor,j):
    ob=raft.finish('荇叶轻波',_paint('浮叶'),anchor)
    if ob:
        def drift(t):
            a=t+1.763*j
            return (0.,0.,.0187*sin(a)),(.025*sin(a),.017*cos(2*t-j),.0014*cos(2*a))
        orchard._breeze(ob,(0,0,0),0,1,drift,94+j*7)


def _clear(stones,x,y,r):
    if x+1.235*r> -21.037 or y-1.235*r<94.816:return False
    if ford.fringe(x,y)>ford.WATER-.037:return False
    if stones:
        p=V((x,y,ford.WATER))
        if stones.find_nearest(p,r*1.057+.021)[0]:return False
        hit=stones.ray_cast(p+Z*1.44,-Z)[0]
        if hit and hit.z>=ford.WATER-.035:return False
    return True


def _new_rafts(stones,used):
    rng=Random(7315)
    rand=rng.uniform
    for j,(cx,cy,rx,ry,az,n) in enumerate(((-31.343,98.473,.702,.278,1.229,10),
              (-31.019,97.397,.706,.314,.731,13),(-29.868,97.034,.694,.27,-.378,10),
              (-25.161,95.244,.469,.254,-.38,7),(-22.712,95.631,.695,.233,-.494,10),
              (-21.604,95.537,.483,.247,.355,11),(-21.426,97.738,.621,.156,.949,6))):
        anchor=V((cx,cy,ford.WATER+.005))
        raft=_Brush()
        placed=0
        for k in range(86):
            u,v=rand(-1.,1.),rand(-1.,1.)
            if u*u+v*v>1.:continue
            x,y=cx+rx*u*cos(az)-ry*v*sin(az),cy+rx*u*sin(az)+ry*v*cos(az)
            r=rand(.059,.154)
            if any((x-a)**2+(y-b)**2<(.946*(r+s))**2 for a,b,s in used):continue
            if not _clear(stones,x,y,r):continue
            used.append((x,y,r))
            p=V((x,y,ford.WATER+rand(.0027,.0053)))
            _pad_leaf(raft,rng,p,r)
            if placed==1 and j in (1,2,3,5):
                _pad_flower(raft,rng,p,(.995,.342,.527))
            elif placed==4 and j in (0,1,4):
                _pad_flower(raft,rng,p,(.986,.798,.586))
            placed+=1
            if placed>=n:break
        _drift(raft,anchor,j+13)


def _shoreline(rng,stones):
    rand=rng.uniform

    def point(a,r):
        dx,dy=3.8*cos(a),2.3*sin(a)
        radius=ford._radius(ford.CX+dx,ford.CY+dy)
        return ford.CX+dx*r/radius,ford.CY+dy*r/radius

    def open_water(x,y):
        u,v=ford._local(x,y)
        # The stair toe and the adjacent carp's take-off lane stay clear.
        return not ((abs(u)<1.09 and v<-.83) or (x> -21.761 and 96.58<y<98.53))

    # Intermittent reed groups occupy the damp lower shelf, leaving broad
    # glimpses of stone and fallen petals between their fans.
    for j in range(27):
        a=(j+.39)*tau/27.+rand(-.049,.05)
        x,y=point(a,.931)
        if not open_water(x,y):continue
        anchor=V((x,y,ford.surface(x,y)))
        reeds=_Brush()
        h=rand(.233,.482)
        for k in range(rng.randint(5,13)):
            x,y=point(a+rand(-.097,.097),rand(.891,1.072))
            if not open_water(x,y):continue
            p=V((x,y,ford.surface(x,y)-.071))
            _grass(reeds,rng,p,rand(.72,1.166)*h,rng.randint(9,17),True)
        reeds.finish('水际菖蒲',_paint('水草'),anchor,None,.091)

    # Rafts of fringed water-lily and white water-crowfoot. Most plants
    # still carry only young leaves; a few flowers break the waterline.
    used=[]
    for j,(angle,extent) in enumerate(((.466,.27),(.93,.18),(1.67,.16),(2.27,.31),
            (2.96,.19),(3.323,.26),(3.713,.191),(4.07,.334),(4.391,.12),
            (4.574,.207),(4.719,.134),(5.54,.121),(5.765,.19))):
        x,y=point(angle,1.111)
        anchor=V((x,y,ford.WATER+.005))
        raft=_Brush()
        for k in range(66):
            a=rand(angle-extent,angle+extent)
            d=rand(.997,1.24)+.086*(j==6)
            x,y=point(a,d)
            if not open_water(x,y):continue
            if ford.surface(x,y)>ford.WATER-.021:continue
            r=rand(.062,.178)*(.67 if d>1.197 else 1.)
            if any((x-u)**2+(y-v)**2<(.913*(r+s))**2 for u,v,s in used):continue
            # Do not change the random pattern of unaffected rafts when
            # isolated leaves are displaced by the new shelves.
            # Do not change the random pattern of unaffected rafts when
            # isolated leaves are displaced by the new shelves.
            used.append((x,y,r))
            chosen=raft if _clear(stones,x,y,r) else _Brush()
            p=V((x,y,ford.WATER+rand(.0026,.0056)))
            _pad_leaf(chosen,rng,p,r)
            if rng.random()<.147:
                color=(.954,.787,.727) if j%3 else (1.,.634,.059)
                _pad_flower(chosen,rng,p,color)
        _drift(raft,anchor,j)
    _new_rafts(stones,used)


def build():
    rng=Random(41567)
    tree=_ancient_tree(rng)
    _tendrils(tree,rng)
    for i,row in enumerate(_SHRUBS):_shrub(rng,i,*row)
    stones=_outcrops()
    _meadow(rng,stones)
    _primroses(stones)
    _shoreline(rng,stones)
    _wings(stones)
    return tree

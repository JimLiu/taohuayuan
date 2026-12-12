"""A winding lane, irrigation bunds, spring planting and a settlement."""
from math import sin, cos, tau, pi, sqrt, exp
from random import Random
from mathutils import Vector
import bpy
from terrain import scan, grid, material, soil, fb, stream, grove, grasses, place, mesh, link, node

R = Random(7102)
rand, pick = R.uniform, R.choice

def lane(y):
    x=.97*sin((y-75)*.186)+1.15*sin(.28*y)
    return -.26+(x+.26)*min(1.,max(0.,(y-66.)/9.))
# The bank from the river crossing to the frogs is the same in both cuts.
# The spring landing needs an extra western and northern arm of open water.
WIDE_POOL=False
def shore(x,y):
    if not WIDE_POOL:return x,y
    return (x+.834*min(0.,x+21.5),y+.872*max(0.,y-97.))

def pool(x,y):
    if WIDE_POOL:
        x-=.834/1.834*min(0.,x+21.5)
        y-=.872/1.872*max(0.,y-97.)
    return ((x+21.5)/11.5)**2+((y-97)/8.1)**2+.18*fb(.17*x,.17*y)
def height(x,y):
    return (.023*fb(.54*x,.54*y)+.013*fb(x*1.75,y*1.75)
           +4*max(0,min(1,(80-y)/11))**1.5 - 1.15*max(0,min(1,1.06-pool(x,y))))

def roadwidth(y):
    return 1.16+.13*sin(y*.59)+.068*fb(y*1.36,0)+.078*sin(y*1.73)

def roadheight(x,y):
    fraction=abs(x-lane(y))/roadwidth(y)
    return height(x,y)+max(0.,.021-.059*fraction**7)

def patchsoil(label,key,size,mult):
    m=soil(key,size,mult)
    m.name='土石 • '+label
    shade=m.node_tree.nodes.get('Principled BSDF')
    previous=shade.inputs[0].links[0].from_node
    vertex=node(m,'VertexColor',-440,260)
    vertex.layer_name='磨损'
    mix=node(m,'MixRGB',-173,300)
    mix.blend_type='MULTIPLY'
    mix.inputs[0].default_value=1.
    link(m,vertex,mix,0,2)
    link(m,previous,mix,0,1)
    link(m,mix,shade,0,0)
    return m

def stain(obj,fn):
    import numpy as np
    color=obj.data.color_attributes.new('磨损','FLOAT_COLOR','POINT')
    a=np.asarray([(*fn(*v.co),1.) for v in obj.data.vertices],dtype='f')
    color.data.foreach_set('color',a.ravel())
    return obj

def bamboo(loc):
    """Ringed culms with branching sprays of lance-shaped leaves."""
    key='斑竹 • '+str(R.randrange(3))
    # Each of the nine culms gets a pivot at its own foot. The three
    # mesh families and the original scatter sequence are preserved.
    def clump(scale,yaw):
        for i in range(9):
            name=key+' / '+str(i+1)
            data=bpy.data.meshes[name]
            x,y,z=data['root']
            at=(loc[0]+scale*(x*cos(yaw)-y*sin(yaw)),
                loc[1]+scale*(x*sin(yaw)+y*cos(yaw)),loc[2]+z*scale)
            last=place(name,data,at,scale,yaw)
        return last
    if key+' / 1' in bpy.data.meshes:
        return clump(rand(.82,1.25),rand(0,tau))
    vs=[]; fs=[]; ids=[]
    mats=[material('竹',c) for c in [(.166,.24,.075),(.38,.38,.133),(.038,.101,.025),(.115,.213,.038),(.26,.37,.077)]]
    def rod(a,b,r,r2,id):
        axis=(b-a).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        k=len(vs)
        for p,w in [(a,r),(b,r2)]:
            vs.extend(p+w*(u*cos(j*tau/7)+v*sin(j*tau/7)) for j in range(7))
        for j in range(7):
            i=(j+1)%7
            fs.append((k+j,k+i,k+7+i,k+7+j))
            ids.append(id)
    for culm in range(9):
        vs=[]; fs=[]; ids=[]
        p=Vector((rand(-1,1),rand(-1,1),-.23))
        foot=p.copy()
        n=R.randrange(15,24)
        d=Vector((rand(-.06,.06),rand(-.05,.05),rand(.29,.42)))
        for j in range(n):
            q=p+d
            r=.047*(1-j/n)**.55
            rod(p,q,r,r*.97,0)
            rod(q-d*.035,q,r+.004,r+.005,1)
            p=q
            if j<n*.31: continue
            a=j*2.4+rand(-1,1)
            u=Vector((cos(a),sin(a),rand(.24,.93)))
            v=Vector((-sin(a),cos(a),0))
            length=rand(.56,1.6)
            rod(p,p+u*length,.008,.001,0)
            for i in range(5):
                d1=u+v*rand(-2,2)
                start=p+u*length*rand(.24,.96)
                rod(start,start+d1*.45,.006,.001,0)
                for l in range(11):
                    start1=start+d1*rand(.13,.44)
                    z=Vector((0,0,rand(-.28,-.08)))
                    tip=(d1.normalized()+v*rand(-1.7,1.7))*rand(.13,.21)+z
                    w=v*rand(.013,.032)
                    k=len(vs)
                    vs.extend((start1,start1+tip*.43+w-z*.24,start1+tip,start1+tip*.43-w-z*.24))
                    fs.append((k,k+1,k+2,k+3))
                    ids.append(R.randrange(2,5))
        name=key+' / '+str(culm+1)
        template=mesh(name,[v-foot for v in vs],fs,mats,True,ids)
        template.data['root']=list(foot)
        bpy.data.objects.remove(template,do_unlink=True)
    return clump(1.,0.)

def fields():
    earth=patchsoil('雨后 • 田埂','brown_mud_leaves_01',2.82,(1.19,1.07,.81))
    plain=soil('forest_ground_04',3.28,(.97,1.09,.74))
    # Use a single continuous ground surface underneath the lanes and courts.
    grid('桃源 • 平旷',676,541,lambda u,v:(u*180-90,63+v*144,height(u*180-90,63+v*144)),plain)
    road=patchsoil('阡陌 • 行迹','grass_path_2',2.82,(1.06,.94,.81))
    def track(u,v):
        y=65.15+116*v
        x=lane(y)+(2*u-1)*roadwidth(y)
        return x,y,height(x,y)+.021-.059*abs(2*u-1)**7
    def wear(x,y,z):
        side=abs(x-lane(y))/roadwidth(y)
        line=abs(side-.32+.07*sin(2.37*y))
        edge=min(1,max(0,side*1.7-.44+.21*fb(4*x,y*1.3)))
        a=.93+.29*fb(x*1.32,y*.98)-.19*exp(-19*line)
        return (a*(1.-.48*edge),a*(1.-.41*edge),a*(1.-.54*edge))
    stain(grid('阡陌 • 主径',29,836,track,road),wear)
    clay=soil('forest_ground_04',2.69,(.74,.61,.48))
    water=stream()
    if WIDE_POOL:
        grid('美池',24,22,lambda u,v:(u*41-47,85+v*32,-.13),water)
    else:
        grid('美池',16,16,lambda u,v:(u*31-37,85+v*23,-.13),water)
    for i in range(84):
        a=rand(0,tau)
        x,y=cos(a)*11.6-21.5,sin(a)*8.22+97
        x,y=shore(x,y)
        z=height(x,y)
        # Leave the two small amphibian stepping stones a clear margin.
        if -18.8<x<-18.46 and 88.9<y<89.2:
            x-=.253
            z=height(x,y)
        scan('rock_moss_set_01',(x,y,z-.018),rand(.17,.95))
        scan('fern_02',(x+.27,y-.21,z-.03),rand(.81,2.2))
    if WIDE_POOL:
        # Sandstone perches, rising from the shelf. Reuse meshes here so
        # subsequent stochastic meadow and village placement stays fixed.
        from terrain import scans
        rest=Random(88371)
        for i,(x,y) in enumerate(((-35.77,100.7),(-35.14,103.04),(-17.6,104.31))):
            place('rock_moss • 白鹭落脚',scans['rock_moss_set_01'][0],(x,y,-.278),(.86,.78,.87),.42*i)
            place('rock_moss • 水际',scans['rock_moss_set_01'][-1],(x,y,-.945),(1.25,1.05,1.67),.82*i)
            for j in range(4):
                yaw=j*2.4
                place('rock_moss • 浅滩',rest.choice(scans['rock_moss_set_01']),
                      (x+.55*cos(yaw),y+.57*sin(yaw),-.42),rest.uniform(.26,.59),yaw)
    for i in range(8):
        a=rand(.56,3.22)
        bamboo((*shore(cos(a)*13-21.5,sin(a)*9.62+97),-.06))
    grass=grasses()
    meadow=[grove(grass,190,.47,.52,rand(.15,.33),True) for _ in range(3)]
    for _ in range(1050):
        y=rand(69,154)
        x=lane(y)+pick([-1,1])*rand(1.11,3.9)
        if 111<y<129 and abs(x)<1.84:continue
        place('路畔',pick(meadow),(x,y,height(x,y)-.036),rand(.74,1.29),rand(0,tau))
    # Beds fit the meander of the main lane. Each seedling patch is four rows.
    plants=[]
    for col in [(.11,.31,.017),(.24,.43,.035),(.32,.46,.074),(.47,.46,.077)]:
        plants.append(material('禾苗',col))
    def patch(kind):
        vs=[];fs=[];ids=[]
        for row in range(5):
            for col in range(5):
                x=(row-2)*.286+rand(-.018,.018)
                y=(col-2)*.285+rand(-.03,.03)
                for _ in range(10 if kind==0 else 20):
                    a=rand(0,tau)
                    w=rand(.007,.016)
                    h=rand(.12,.29) if kind==0 else rand(.28,.58)
                    d=rand(.15,.88)*h
                    u,v=cos(a),sin(a)
                    k=len(vs)
                    vs.extend([(x-u*w,y-v*w,-.021),(x+u*w,y+v*w,-.021),
                               (x+u*w-v*d*.28,y+v*w+u*d*.28,h*.68),
                               (x-u*w-v*d*.28,y-v*w+u*d*.28,h*.68),(x-v*d,y+u*d,h)])
                    fs.extend([(k,k+1,k+2,k+3),(k+3,k+2,k+4)])
                    ids.extend([R.randrange(kind,kind+3)]*2)
        o=mesh('秧田 • 母株',vs,fs,plants,False,ids)
        m=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        return m
    patches=[patch(0),patch(1)]
    # Continue the outer mud face down into the plain. Sample the very
    # same boundary as the bank, so no open black seam can become visible.
    edge_rnd=Random(3912)
    for side in [-1,1]:
        for row in range(8):
            y0=80+row*11
            for col in range(5):
                if side==-1 and col in [1,2] and row in [0,1,2]: continue
                if row in [3,4,5,6] and col<3:continue
                if row==7 and col<2:continue
                kind=pick([0,0,1,1,2])
                if col==0 and row==1:kind=0
                def bed(u,v,z):
                    y=y0+10.97*v+.47*sin(.21*u+col+row)
                    x=side*(2.8+10.81*(col+u))+lane(y)
                    if WIDE_POOL and side<0 and col>=3 and row<=3:
                        x-=10.65*min(1.,max(0.,(124-y)/10.4))
                    return x,y,z
                def bund(u,v):
                    f=max(0,1-min(u,v,1-u,1-v)*19)
                    x,y,z=bed(u,v,.046+.192*f**1.6)
                    return x,y,z+.027*fb(x*2,y*2)+.009*sin(x*4.6+y*3.3)
                bank=grid('田埂',46,46,bund,earth)
                bank.data.materials.append(clay)
                for face in bank.data.polygons:
                    face.material_index=int(face.center.z<.097)
                def mud(x,y,z):
                    light=.51+.23*fb(.8*x,.78*y)+min(.61,max(0.,(z-.125)*6.17))
                    return light,light*.94,light*.85
                stain(bank,mud)
                def perimeter(i):
                    return [(i,0.),(1.,i),(1.-i,1.),(.0,1.-i)]
                rim=[(bund(a,b),a,b) for seg in range(4)
                     for j in range(46) for a,b in [perimeter(j/46)[seg]]]
                count=len(rim)
                outside=[]; faces=[]
                def expand(x,y,z,a,b,s):
                    dx=side*s*(a-.5)*2
                    return (x+dx,y+(b-.5)*2*s,z)
                for i,(p,a,b) in enumerate(rim):
                    x,y,z=p
                    width=.26+.061*fb(x*1.42,y*1.91)
                    outside.extend([p,expand(x,y,z-.077,a,b,width*.43),expand(x,y,-.12,a,b,width)])
                    for k in (0,1):
                        n=i*3+k;m=((i+1)%count)*3+k
                        faces.append((n,n+1,m+1,m))
                    if row<3 and col<3 and edge_rnd.random()<.34:
                        base=expand(x,y,z-.072,a,b,width*.31)
                        place('田塍 • 碎草',edge_rnd.choice(meadow),base,edge_rnd.uniform(.18,.69),edge_rnd.uniform(0,tau))
                stain(mesh('田塍 • 泥岸',outside,faces,earth),mud)
                grid('水田',9,32,lambda u,v:bed(.019+.962*u,.019+.962*v,.119),water)
                if kind!=2:
                    for i in range(7):
                        for j in range(7):
                            place('新秧',patches[kind],bed(.5+(i-3)*.132,.5+(j-3)*.132,.121),(1,1,rand(.8,1.1)))
    for i in range(123):
        x,y=rand(-31,32),rand(114,157)
        if abs(x)<2.5: continue
        place('庭草',pick(meadow),(x,y,-.04),.69,rand(0,tau))

def village(hamlet,orchard):
    earth=patchsoil('晒场 • 泥灰','grass_path_2',3.4,(1.025,.845,.635))
    houses=[(-7.6,126,0,0),(8.15,123,-.21,1),(20.5,124,.17,2),(-19.4,124,.28,3),(-28,130,.67,2),
        (28,135,-.68,3),(-13.6,137,.09,1),(-24,144,.38,0),(-4.5,143,.12,3),(6.6,137,-.06,0),
        (17,135,-.09,2),(21,146,-.45,1),(9.6,153,-.26,3),(-16.4,151,-.1,0),(-27,156,.38,3),(30,151,-.7,2)]
    for i,(x,y,a,t) in enumerate(houses):
        hamlet.house((x,y,0),a,t)
        def court(u,v):
            rx=(u-.5)*(10.8+.19*sin(8*v))
            dy=v*7.59-7.59-.16*sin(18*u)
            px,py=x+rx*cos(a)-dy*sin(a),y+dy*cos(a)+rx*sin(a)
            edge=max(0.,max(abs(2*u-1),1-v)*1.4-.46)
            return px,py,.033+.008*fb(px*3,py*3)-.081*edge**8
        def scrape(px,py,z):
            noise=fb(px*1.08,py*1.21)
            damp=.82+.2*noise+.067*fb(px*4.1,py*4.32)-.23*max(0,1-z*31.)
            return damp,damp,damp
        stain(grid('晒场',54,43,court,earth),scrape)
        if i<2 or i%3==0:
            for pts in [[(-5,-2),(-5,-7)],[(5,-2),(5,-7)],[(-5,-7),(-1.2,-7)],[(1.2,-7),(5,-7)]]:
                hamlet.fence(*[(x+dx,y+dy,0) for dx,dy in pts])
        if i>0:
            for _ in range(13):
                u,v=x+pick([-1,1])*rand(4.1,5.3),y+rand(-6,3)
                scan(pick(['fern_02','shrub_03','rock_moss_set_02']),(u,v,-.078),rand(.51,1.58))
    hamlet.well((3.75,115,.01))
    hamlet.feast((-7.6,120.77,.047),.04)
    for x,y in [(11,115),(-14,129),(24,118),(23,130),(17,142),(-25,119),(-12,151),(-6,131),(-17,106),(20,160),(-26,83)]:
        if WIDE_POOL and y==106:y=113.9
        for i in range(4):
            bamboo((x+rand(-1.7,1.7),y+rand(-1.7,1.7),-.046))
    for x,y,s,g in [(-4.95,114.5,1.74,True),(-11.8,118.6,.92,False),(7.6,115,1.14,False),(-16,117,1.3,True),
                    (13.9,127,1.42,True),(3.1,129,1.3,False),(2.8,145,1.76,True),(-14,97,1.46,True),(-28,103,1.23,False)]:
        if WIDE_POOL and (x,y)==(-28,103):x,y=-35.4,110.3
        orchard.tree((x,y,-.08),rand(0,tau),s,R.randrange(4),green=g)
    for _ in range(245):
        a=rand(0,tau)
        x,y=cos(a)*rand(53,83),130+sin(a)*rand(55,69)
        if abs(x)<7 and y<82:continue
        orchard.tree((x,y,height(x,y)-.26),rand(0,tau),rand(1.1,2.43),R.randrange(3),green=R.random()>.06)
    for _ in range(58):
        x,y=rand(-40,40),rand(66,78)
        if abs(x)<4.1:continue
        orchard.tree((x,y,height(x,y)-.24),rand(0,tau),rand(.9,1.7),R.randrange(3),green=R.random()>.17)

    for _ in range(300):
        y=rand(92,137)
        x=lane(y)+pick([-1,1])*rand(1.05,1.65)
        scan('stone_01',(x,y,height(x,y)-.005),rand(.18,.63))
    gardens(earth)

def gardens(earth):
    from random import Random
    rng=Random(415)
    u=rng.uniform
    ground=grasses()
    greens=[grove(ground,95,.42,.38,u(.105,.25),True) for _ in range(5)]
    # The worn threshold merges with a loose network of beaten-earth spurs.
    def alley(a,b,w):
        xa,ya=a;xb,yb=b
        dx,dy=xb-xa,yb-ya
        norm=max(.01,sqrt(dx*dx+dy*dy))
        def point(v,t):
            offset=(v-.5)*w*(.94+.17*sin(23*t))+.21*sin(6*t)
            x=xa+dx*t-offset*dy/norm;y=ya+dy*t+offset*dx/norm
            return x,y,height(x,y)+.017-.071*abs(v*2-1)**6
        def warm(x,y,z):
            f=.92+.24*fb(2.*x,y)
            return f,f*.93,f*.89
        stain(grid('田间小道',11,int(norm*6),point,earth),warm)
    for a,b,w in [((-8.,119.5),(-.4,115.),1.48),((-.65,115.),(4.2,115.4),1.64),
                  ((3.9,115.),(8.,117.1),1.42),((7.3,116.8),(25.,115.3),1.5),
                  ((-7.3,118.1),(-23.,114.4),1.26),((.6,125.),(13.3,130.),1.6),
                  ((1.2,132.),(-13.6,131.8),1.5),((-.6,139.),(8.,145.),1.6),
                  ((0.,142.),(-20.,140.),1.55),((12.,130.),(24.,128.),1.46)]:
        alley(a,b,w)
    # Scatter rooted tufts, leaving openings around the actors and the footpath.
    for i in range(3060):
        y=u(68,156)
        x=lane(y)+rng.choice([-1,1])*u(.87,1.55)
        if 108.8<y<122.:continue
        place('路肩 • 碎草',rng.choice(greens),(x,y,roadheight(x,y)-.02),u(.31,.92),u(0,tau))
    for i in range(2750):
        y=u(112,164)
        x=u(-37,37)
        if abs(x-lane(y))<1.28 or (abs(x)<3.4 and y<119.):continue
        if -12.8<x<-2.6 and 117.5<y<128:continue
        if -7.1<x< -2.5 and 113.4<y<117.4: continue
        if fb(x*.59,y*.59)<.017:continue
        place('宅旁草',rng.choice(greens),(x,y,height(x,y)-.015),u(.41,1.32),u(0,tau))
    for i in range(330):
        y=u(109,124)
        x=u(-14.7,12.6)
        if (abs(x)<3.1 or (x< -3 and 117<y<124)) and i%4:continue
        if abs(x+7.6)<2.32 and y>118.95:continue
        place('庭边 • 碎草',rng.choice(greens),(x,y,height(x,y)-.017),u(.19,.63),u(0,tau))
    # Springs and reeds around the pond have open patches for bird landings.
    grass=[material('春草 • 菖蒲',c) for c in ((.074,.16,.032),(.18,.28,.044),(.27,.33,.068),(.39,.36,.091),(.48,.47,.152))]
    reeds=[grove(grass,163,.21,.23,u(.43,.83)) for _ in range(4)]
    for i in range(335):
        a=u(0,tau)
        d=u(.88,1.073)
        x,y=shore(-21.5+cos(a)*11.5*d,97+sin(a)*8.1*d)
        z=height(x,y)
        if -.32<z<.02 and not (-22<x<-14 and y<94):
            place('美池 • 菖蒲',rng.choice(reeds),(x,y,z-.023),u(.63,1.27),u(0,tau))
    # Curled leaves of brassicas in loose beds, trellis stakes and bean runners.
    plotmat=soil('brown_mud_leaves_01',1.78,(.91,.82,.65))
    leafm=[material('春草 • 园蔬',c) for c in ((.032,.087,.031),(.078,.18,.049),(.149,.276,.071),(.275,.413,.107))]
    def kale():
        vs=[];fs=[];ids=[]
        for j in range(14):
            a=j*2.39996
            r=Vector((cos(a),sin(a),0))
            side=Vector((sin(a),-cos(a),0))
            extent=u(.15,.29)*(1.-.043*j)
            shade=min(3,j//5+rng.randint(0,1))
            h=u(.16,.24)
            for k in range(8):
                t=k/7
                bend=h*(t*.94-.7*t*t*(1-j/13)+.29*sin(t*pi))
                w=(.008+.087*sin(t*pi)**.57)*u(.79,1.14)
                for i in [-1,0,1]:
                    v=r*(t*extent)+i*side*w
                    v.z=bend+i*i*w*.32
                    idx=len(vs);vs.append(v)
                    if k and i!=-1:
                        fs.append((idx-4,idx-3,idx,idx-1));ids.append(shade)
        ob=mesh('畦蔬',vs,fs,leafm,True,ids)
        data=ob.data
        bpy.data.objects.remove(ob,do_unlink=True)
        return data
    heads=[kale() for i in range(3)]
    for x,y,rows in [(-10.9,115.,5),(4.15,112.29,3),(15.7,118.2,5),(-2.25,127.3,4),(-4.,133.,6),
                     (-26.4,119.,5),(19.6,138.8,6),(7.,142.3,4),(-32.,131.,6),(-11.,144.,5)]:
        def plot(a,b):
            px=x+(a-.5)*rows*.5;py=y+(b-.5)*2.86
            h=.11*sin(a*rows*pi)**2+.014*fb(a*13,b*6)
            return px,py,(h+.055)*min(1,min(a,b,1-a,1-b)*24.)-.013
        grid('菜畦',rows*7,26,plot,plotmat)
        for a in range(rows):
            for b in range(6):
                pt=plot((a+u(.38,.62))/rows,(b+u(.32,.68))/6)
                place('园蔬',rng.choice(heads),pt,u(.72,1.2),u(0,tau))

"""郡下与南阳。Detached sets for the two late narrative cutaways.

Coordinates are in metres, east is +X, the camera approaches from -Y.
Everything is generated natively, including the ink lines on the travel map.
"""
from math import sin, cos, tau, pi, exp
from mathutils import Vector
from mathutils.noise import noise
import bpy

import basin
import camera
import cast
import hamlet
import orchard
from hamlet import Part, _pot, _sash

COURT = (-117.,120.,0.)
STUDY = (-151.,120.,0.)


def point(origin,x,y,z):
    return tuple(a+b for a,b in zip(origin,(x,y,z)))


def _garden(origin, width, depth):
    at = lambda x,y,z: point(origin,x,y,z)
    m = Part(581)
    m.box((0,0,-.2),(28,28,.4),'旧石')
    # Boundary wall with projecting ties, tiled coping and a dark rubble footing.
    for side in (-1,1):
        m.box((side*width,0,.913),(.296,20,1.827),'白灰')
        m.box((side*width,0,.184),(.364,20,.37),'旧石')
        m.box((side*width,0,1.811),(.531,20,.135),'瓦当')
        m.box((side*width,0,1.896),(.267,20,.096),'青瓦')
        for y in range(-9,10,3):
            m.box((side*width,y,.877),(.354,.165,1.755),'朽木')
    m.box((0,depth,.866),(width*2.05,.317,1.736),'黄泥')
    m.box((0,depth,1.71),(width*2+.34,.406,.126),'瓦当')
    m.box((0,depth,.168),(width*2+.23,.365,.339),'旧石')
    # A narrow double slope with pan tiles below the ridges. A bed of mortar
    # and a round cap close the former triangular holes against the sky.
    for side in (-1,1):
        y=depth+side*.18
        m.beam((-width-.112,y,1.807),(width+.112,y,1.807),.398,.067,
               '旧石',.008,roll=-side*.393)
    for i in range(-int(width*5),int(width*5)+1):
        x=i*.2
        m.rod((x-.103,depth,1.913),(x+.103,depth,1.913),.072,'灰瓦',n=10)
        for side in (-1,1):
            y = depth+side*m.rand.uniform(.332,.36)
            m.rod((x,depth,1.916),(x,y,1.769),.047,m.rand.choice(('灰瓦','青瓦')),.055,n=9)
            m.rod((x,y,1.769),(x,y+side*.016,1.765),.056,'瓦当',n=10)
            m.rod((x,y+side*.015,1.765),(x,y+side*.02,1.763),.032,'灰瓦',n=9)
    m.mesh('庭院与粉墙',loc=origin)
    gap=-4.71 if origin==STUDY else -2.42
    for x,y,s in ((width-.865,-.625,.92),(-width+.82,1.69,1.04),(gap,depth-.375,.82)):
        orchard.tree(at(x,y,0),x,s,1,True)
    for x,y in ((-width+.94,-3.47),(width-.91,3.51),(1.05,depth-.82),(width-1.41,-3.89)):
        basin.bamboo(at(x,y,-.04))


def _scroll(m,x,y,z,length,radius,tied=False):
    """Rod, exposed layers of silk, end cap and flat binding cord."""
    r = radius
    a,b = y-length/2,y+length/2
    m.rod((x,a,z),(x,b,z),r,'绢帛',n=42)
    m.rod((x,a-.014,z),(x,b+.014,z),.41*r,'漆',n=22)
    for end,sign in ((a,-1),(b,1)):
        for h,w in ((.008,.442),(.013,.48)):
            m.rod((x,end+h*sign,z),(x,end+(h+.002)*sign,z),r*w,'熟铜',n=22)
        for i in range(5):
            y0 = end+sign*i*.00037
            m.rod((x,y0,z),(x,y0+.00058*sign,z),r*(.937-i*.109),'绢帛',n=36)
            m.stain(len(m.verts)-72,.51 if i%2 else 1.03)
        m.rod((x,end-.014*sign,z),(x,end-.007*sign,z),r*1.006,'浅墨',n=36)
    if tied:
        m.rod((x,y-.017,z),(x,y+.016,z),r+.001,'朱漆',n=34)
        for i in range(5):
            m.rod((x,y-.009+i*.004,z),(x,y-.007+i*.004,z),r+.002,'箍绳',n=28)
        m.oval((x,y,z+r),(.011,.012,.006),'陈草',n=10)
        for sign in (-1,1):
            m.rod((x,y,z+r),(x+sign*r,y+.012*sign,z+r*.294),.002,'箍绳',n=6)


def _desk(p,x,y,z):
    # Unequal rolls, inkstone, three loose slips and an ear cup.
    p.box((x,y,z+.322),(1.592,.68,.067),'榆木',.011)
    for s in (-1,1):
        p.box((x+s*.696,y,z+.162),(.07,.589,.277),'梁木')
        p.box((x+s*.696,y,z+.033),(.099,.659,.066),'漆')
        p.box((x,y+s*.309,z+.267),(1.524,.052,.058),'漆')
        p.box((x,y+s*.314,z+.276),(1.537,.05,.009),'朱漆')
        for end in (-1,1):
            p.beam((x+end*.691,y+s*.269,z+.142),(x+end*.485,y+s*.269,z+.298),
                   .038,.042,'漆',.007)
    _scroll(p,x+.449,y-.01,z+.387,.467,.031,True)
    _scroll(p,x+.523,y+.039,z+.392,.392,.036,True)
    p.lathe((x-.481,y+.113,z+.356),[(0,0),(.073,.001),(.078,.009),(.077,.026),
             (.072,.029),(.061,.028),(.057,.021),(.044,.016),(0,.016)],'黑灰',n=44)
    p.rod((x-.481,y+.113,z+.372),(x-.481,y+.113,z+.375),.056,'黑陶',n=38)
    p.rod((x-.522,y+.147,z+.364),(x-.485,y+.135,z+.428),.011,'墨',n=8)
    for j in range(3):
        p.beam((x-.682+j*.006,y-.247+j*.029,z+.361),
               (x-.417+j*.009,y-.268+j*.027,z+.361),.025,.008,'木胎',.001)
        for k in range(10-j):
            a = x-.654+k*.022+j*.006
            b = y-.248+j*.029-.0021*k
            # Small remnants of ink, not legible words or screen titles.
            for h in range(p.rand.randint(2,5)):
                r = p.rand.uniform(-.007,.006)
                p.beam((a+r,b-.006,z+.3651),(a+r+p.rand.uniform(-.004,.004),b+.005,z+.3651),
                       .00074,.00033,'浅墨',0.)
    hamlet._cup(p,x+.65,y+.139,z+.356,.019)


def _folding_screen(m):
    """Layers of ink and mineral pigment, contiguous at each hinge."""
    for j in range(-2,3):
        x,y=j*.699,3.322+.095*(-1)**j
        m.box((x,y,1.687),(.683,.086,2.06),'漆')
        m.box((x,y-.045,1.726),(.589,.026,1.839),'麻布')
        for h in (.886,2.562):
            m.box((x,y-.06,h),(.578,.021,.016),'朱漆')
        for side in (-1,1):
            m.box((x+side*.241,y,.637),(.061,.33,.15),'梁木')
            for h in (.91,2.516):
                m.box((x+side*.314,y-.049,h),(.055,.018,.112),'铜',.005)
                for d in (-.026,.026):
                    m.rod((x+side*.314,y-.057,h+d),(x+side*.314,y-.062,h+d),.008,'熟铜',n=8)
        if j<2:
            for h in (1.,2.41):
                m.box((x+.35,3.322,h),(.051,.248,.129),'铜')
        for layer in range(3):
            prev = None
            for i in range(73):
                xx = x-.29+.58*i/72
                phase = xx*3.622+layer*2.62
                h = 1.863-.283*layer+.238*cos(phase)+.145*sin(phase*2.53)
                h += .071*sin(xx*22+layer)+.048*sin(xx*41)+m.rand.uniform(-.019,.019)
                h=max(.965,h)
                depth=y-.061-.002*layer
                cur=m.loop([(xx,depth,.916),(xx,depth,h)])
                # Hilltops are darker, feet disappear into mist.
                m.dye(cur[0],(.849,.906,.939))
                c = .687-layer*.179+m.rand.uniform(-.054,.052)
                m.dye(cur[1],(c*.715,c,c*1.26))
                if prev:
                    m.face((prev[0],cur[0],cur[1],prev[1]),'麻布')
                prev=cur
        # Sparse clusters of windblown pines, ink dabs and passing geese.
        def mark(points,widths,tone):
            prev = None
            for k,(xx,zz) in enumerate(points):
                a = Vector(points[max(0,k-1)])
                b = Vector(points[min(k+1,len(points)-1)])
                vert = (b-a).normalized()
                dx,dy=-vert.y*widths[k],vert.x*widths[k]
                cur=m.loop([(x+xx-dx,y-.069,zz-dy),(x+xx+dx,y-.069,zz+dy)])
                for v in cur:
                    m.dye(v,(tone*.668,tone,tone*1.29))
                if prev:
                    m.face((prev[0],cur[0],cur[1],prev[1]),'麻布')
                prev=cur
        if j in (-2,2):
            for i in range(4 if j>0 else 2):
                base=-.167+i*.092+m.rand.uniform(-.016,.016)
                h=m.rand.uniform(.24,.62)
                mark([(base,.956),(base+.034,1.04+h*.49),(base+.018,1.04+h)],
                     [.0061,.0042,.0017],.237)
                for k in range(14):
                    sign=(-1)**k
                    z=1.03+h*(1-.062*k)
                    w=sign*(.024+.0049*k)*m.rand.uniform(.679,1.09)
                    mark([(base+.024,z+.007),(base+.021+.46*w,z-.008),(base+.024+w,z+.011)],
                         [.005,.013,.002],m.rand.uniform(.16,.452))
        if j in (-1,0):
            for i in range(3):
                xx = -.169+i*.168
                z = 2.21-.118*j+.109*sin(i*3.739+3.511*j)
                mark([(xx-.056,z+.027),(xx-.026,z+.026),(xx,z),(xx+.033,z+.018),(xx+.045,z+.014)],
                     [.0001,.0053,.0035,.0041,.0001],.254)


def _archive(m,x,y,z):
    """Low cabinet with document cases and rolls tied in twine."""
    for s in (-1,1):
        m.box((x+s*.972,y,z+.605),(.057,.527,1.209),'梁木')
        m.box((x+s*.372,y,z+.605),(.039,.528,1.209),'梁木')
    for j in range(4):
        h=z+.116+j*.365
        m.box((x,y,h),(1.968,.537,.052),'榆木')
        m.box((x,y-.267,h),(1.968,.053,.049),'漆')
        for i in (-1,0,1):
            cx=x+i*.682
            if (j+2*i)%3 and j!=3:
                for k in range(m.rand.randint(1,2)):
                    b=h+.095+k*.139
                    m.box((cx,y,b),(.454,.43,.131),'漆')
                    m.box((cx,y,b+.037),(.467,.451,.033),'朱漆')
                    m.box((cx,y-.227,b),(.048,.018,.071),'铜')
            elif j!=3:
                for k in range(m.rand.randint(3,4)):
                    a=cx-.197+k*.128
                    b=h+.087
                    c=y-.195+m.rand.uniform(-.025,.036)
                    m.rod((a,c,b),(a,y+.202,b),.062,'芦秆' if k%3 else '麻布',n=14)
                    m.rod((a,c-.014,b),(a,c+.012,b),.028,'木胎',n=11)
                    m.rod((a,y-.124,b),(a,y-.104,b),.064,'箍绳',n=14)
    _pot(m,(x+.446,y,z+1.238),.703,'青瓷')
    _pot(m,(x+.11,y-.027,z+1.238),.451,'黑陶',True)


def _court():
    at = lambda x,y,z: point(COURT,x,y,z)
    _garden(COURT,8.35,9.)
    m = Part(1284)
    # Staggered flags lead to three risers, the central bay open to the court.
    for j in range(16):
        for i in range(-7,8):
            m.box((i*.881+.44*(j%2),-8.417+j*.526,-.067),(.875,.519,.188),m.rand.choice(('砂石','砂石','旧石')),.011)
    m.box((0,3.37,.189),(11.73,6.841,.572),'旧石')
    for i in range(21):
        m.box((0,.061+.321*i,.52),(11.767,.316,.09),'朽木')
    for i in range(3):
        for j in range(4):
            h=.207+i*.178
            x=(j-1.5)*.925
            y=-.846+i*.327
            m.box((x,y,h*.5),(.921,.352,h),m.rand.choice(('旧石','砂石','砂石')),.011)
            m.box((x,y-.011,h-.027),(.919,.367,.055),'砂石',.009)
    for s in (-1,1):
        m.beam((s*1.932,-1.072,.166),(s*1.932,.089,.603),.178,.217,'旧石')
        m.box((s*5.719,3.514,1.923),(.245,5.91,2.881),'白灰')
        for j in range(5):
            x = s*(2.554+j*.732)
            m.box((x,.248,.861),(.717,.12,.536),'漆')
            _sash(m,x,.287,2.004,.653,1.686)
        for x in (s*2.174,s*5.414):
            for y in (.031,3.64):
                m.lathe((x,y,.563),[(.288,0),(.29,.049),(.257,.119),(.196,.157),(.186,.21),(0,.21)],'砂石',n=20)
                m.rod((x,y,.719),(x,y,3.526),.174,'朱漆',.151,n=22)
                for h in (.775,3.092):
                    m.rod((x,y,h),(x,y,h+.115),.188,'漆',n=24)
                m.lathe((x,y,.564),[(.286,.047),(.283,.063),(.275,.068),(.264,.079),
                          (.269,.087),(.257,.098),(.241,.109)],'旧石',n=32)
                for h in (.781,.877,3.127):
                    m.lathe((x,y,h),[(.183,-.006),(.19,-.003),(.191,.006),(.184,.009)],
                            '铜',n=30)
                for k in range(14):
                    a=k*tau/14
                    m.rod((x+.185*cos(a),y+.185*sin(a),.831),
                          (x+.192*cos(a),y+.192*sin(a),.831),.011,'熟铜',n=7)
                m.box((x,y,3.266),(.422,.389,.166),'漆')
                m.box((x,y,3.435),(.789,.373,.142),'朱漆')
                m.box((x,y,3.531),(.336,.894,.185),'漆')
                for t in (-1,1):
                    m.beam((x,y,2.932),(x+t*.644,y,3.359),.143,.129,'漆')
        hamlet._lantern(m,s*1.843,-.225,2.478,.412,3.506,True)
        _archive(m,s*3.29,4.509,.566)
        for j in range(6):
            x=s*(.48+j*.935)
            m.box((x,6.24,1.021),(.926,.056,.924),'朽木')
            m.box((x,6.189,1.472),(.946,.106,.082),'漆')
            m.box((x+.468,6.218,2.458),(.067,.128,1.946),'梁木')
    m.box((0,6.38,1.989),(11.53,.179,3.11),'土坯')
    m.box((0,3.254,3.578),(12.05,6.996,.189),'朽木')
    m.box((0,.032,3.199),(11.314,.268,.297),'漆')
    m.box((0,.029,3.147),(11.398,.282,.035),'旧竹')
    for i in range(24):
        m.box((0,-.222+i*.303,3.446),(11.884,.109,.114),'榆木')
    # Retain the tiled eave silhouette from the village but expose an audience hall beneath it.
    m.mesh('郡下 · 丹楹与石阶',loc=COURT)
    name='郡府 · 灰瓦屋面'
    roof=bpy.data.collections.new(name)
    hamlet._roof(roof,5.15,1)
    for part in list(roof.objects):
        if '筒瓦' in part.name:
            part.location = at(0,3.28,.412)
            part.scale=(1.283,1.289,1.148)
            bpy.context.collection.objects.link(part)
        else:
            bpy.data.objects.remove(part,do_unlink=True)
    bpy.data.collections.remove(roof)
    m = Part(199)
    _folding_screen(m)
    _desk(m,.419,2.298,.567)
    m.mesh('郡下 · 屏风与公案',loc=COURT)
    cast.person('fisher',at(-.885,-1.762,.027),2.57,'greet')
    cast.person('official',at(.744,.853,.568),-.565,'talk')
    camera.light('郡舍 · 庭中返光','AREA',at(-2.88,-2.737,3.119),(1.,.82,.645),187,at(.689,.664,1.82),2.296)


def build():
    _court()
    _study()


def _lamp(at):
    """A shallow oil dish above a footed bronze stem and a twisted wick."""
    p = Part(62)
    p.lathe((0,0,0),[(0,.001),(.056,.001),(.061,.002),(.068,.005),(.071,.012),(.069,.015),
              (.057,.02),(.046,.021),(.032,.026),(.025,.035),(.02,.045),(.021,.049),(.025,.052),
              (.026,.058),(.017,.062),(.014,.078),(.014,.101),(.018,.112),(.026,.115),(.029,.12),
              (.028,.125),(.017,.131),(.017,.144),(.024,.149),(.027,.152),(.027,.156),(.023,.161),
              (.029,.167),(.044,.172),(.062,.175),(.074,.18),(.084,.188),(.091,.203),
              (.096,.211),(.095,.214),(.089,.215),(.084,.208),(.079,.202),
              (.07,.194),(.063,.193),(.053,.188),(.022,.18),(0,.18)],'铜',n=64)
    for h,r in ((.009,.072),(.017,.064),(.053,.025),(.06,.021),(.118,.028),
                (.152,.028),(.18,.073),(.193,.089),(.212,.096)):
        p.lathe((0,0,h),[(r-.003,-.003),(r+.001,-.001),(r+.0004,.001),(r-.004,.003)],
                '熟铜',n=56)
    # An old ring handle and raised ribs round the cup.
    for i in range(18):
        a,b = (i*pi/18,(i+1)*pi/18)
        def handle(t):
            return (.003,.085+.057*sin(t),.152+.048*cos(t))
        p.rod(handle(a),handle(b),.0044,'铜',n=9)
    p.beam((.003,.085,.104),(.002,.017,.118),.009,.013,'铜')
    for i in range(31):
        a=i*tau/31
        p.rod((.071*cos(a),.071*sin(a),.178),(.087*cos(a),.087*sin(a),.192),.0018,'熟铜',
              .0024,n=5)
    p.lathe((0,0,0),[(0,.198),(.073,.198),(.078,.201),(.08,.206)],'酒',n=58)
    for j in range(3):
        path = []
        for i in range(12):
            angle = j*tau/3 + .96*i
            path.append((-.031+.00281*i+.00131*cos(angle),.007-.00065*i+.00161*sin(angle),
                         .193+.00221*i+.00132*cos(angle)))
        for i in range(11):
            p.rod(path[i],path[i+1],.00181,'黑灰' if i>5 else '陈草',n=7)
    p.mesh('铜灯 · 腹棱与握环',loc=at)
    wick=hamlet._flame(point(at,0,0,.215),'焰')
    glow=camera.light('案头灯火','POINT',point(at,0,0,.255),(1.,.446,.179),3.2,size=.056)
    for f in (*range(5300,5675,5),5678,5681,5685,5689,5693):
        fade = 1. if f<=5678 else max(.001,(5693-f)/15)
        height = 1+.133*cos(f*.574)+.058*sin(f*.371)
        wick.scale=(fade,fade,fade*height)
        wick.rotation_euler.y=.15*sin(f*.231)
        wick.keyframe_insert('scale',frame=f)
        wick.keyframe_insert('rotation_euler',frame=f)
        glow.data.energy = (1.956+height*.85)*fade
        glow.data.keyframe_insert('energy',frame=f)


def _travel_map(m,z):
    """An imaginary route through the hills. Ink follows a buckled silk sheet."""
    x0 = -.038
    def sheet(x,y):
        fold = .0017*exp(-((x-.086)/.013)**2)+.00091*exp(-((x+.106)/.009)**2)
        grain = .00048*sin(46*x+3*y)*cos(31*y+7*x)
        return (x+x0,y,z+.0015+fold+grain+.00396*(abs(x)/.327)**13)
    prev = None
    for j in range(59):
        y = .216*(j/29-1)
        cur = m.loop(sheet((i/46-1)*.327,y) for i in range(93))
        for i,k in enumerate(cur):
            x = .327*(i/46-1)
            tone = .952+.119*noise(Vector((x,y,.31))*42)+m.rand.uniform(-.062,.052)
            tone *= (1.-.213*(abs(y)/.216)**9-.194*(abs(x)/.327)**9)
            m.dye(k,(tone,tone*.993,tone*.946))
            if prev and i:
                m.face((prev[i-1],prev[i],cur[i],cur[i-1]),'绢帛',smooth=True)
        prev=cur
    for side in (-1,1):
        _scroll(m,x0+.326*side,0,z+.017,.44,.019)
    def ink(path,width,key='墨',depth=.00038):
        # Variable pressure and pooled strokes. Thin ribbons have no tube highlights.
        prev = None
        for i,pt in enumerate(path):
            a,b=path[max(0,i-1)],path[min(i+1,len(path)-1)]
            delta=Vector((b[0]-a[0],b[1]-a[1],0)).normalized()
            w = width*m.rand.uniform(.73,1.18)
            if key=='青墨':
                w *= 1.42-.857*i/(len(path)-1)
            if i==0 or i+1==len(path):
                w*=.623
            centre = Vector(sheet(*pt))+Vector((0,0,depth))
            shift=Vector((-delta.y,delta.x,0))*w
            cur=m.loop((centre-shift,centre+shift))
            tone=m.rand.uniform(.59,1.47)
            for v in cur:
                m.dye(v,tone)
            if prev:
                m.face((prev[0],cur[0],cur[1],prev[1]),key)
            prev=cur
    for s in (-1,1):
        for d in (.173,.177):
            ink([(x*.006,s*d) for x in range(-51,52)],.00064,'浅墨')
    def river(t):
        return (-.184+.355*t+.054*sin(11*t)+.023*sin(27*t)+.0052*sin(71*t),
                -.171+t*.337+.007*sin(14*t))
    def tributary(origin,step,n,w):
        pts = []
        dx = step[0]
        for i in range(n):
            t=i/n
            a = origin[0]+step[0]*t+.012*sin(12*t)*sin(pi*t)
            b = origin[1]+step[1]*t+.013*sin(17*t)*sin(pi*t)
            if abs(a)>.298 or abs(b)>.163:
                break
            pts.append((a,b))
        ink(pts,w,'墨',.00048)
        if n==30 and len(pts)>20:
            tributary(pts[17],(.032,-.069 if dx<0 else .068),17,.00054)
    for i,t in enumerate((.098,.175,.244,.298,.409,.54,.641,.713,.75,.899)):
        side = (-1)**i
        tributary(river(t),(side*m.rand.uniform(.101,.234),m.rand.uniform(-.088,.061)),30,.00086)
    route = []
    for i in range(141):
        x,y = river(i/140)
        route.append((x,y))
    # The blue-green wash tapers upstream. Two imperfect black banks overlap it.
    ink(route,.00435,'青墨')
    for bank in (-1,1):
        ink([(x+bank*(.0067-i*.000027),y) for i,(x,y) in enumerate(route)],.00067,'墨',.00073)
    for cx,cy,w,h in ((-.242,.099,.046,.037),(-.088,.092,.086,.051),(-.198,-.031,.041,.032),
                      (.185,.002,.061,.043),(.204,-.106,.063,.04),(.047,-.079,.059,.036),
                      (.261,.099,.026,.049),(-.033,-.142,.038,.016),(-.274,-.126,.018,.034)):
        phase = m.rand.uniform(0,tau)
        for level in range(3):
            pts=[]
            for i in range(63):
                a = i*tau/62
                r = (1.-level*.265)*(1+.148*sin(5*a+phase)+.11*cos(9*a-phase)+.046*cos(16*a))
                x = cx+w*cos(a)*r
                y = cy+h*sin(a)*r
                pts.append((x,y))
                if level==0 and i%2:
                    ink([(x,y),(x+.006*cos(a),y+.005*sin(a))],.00053,'浅墨')
            ink(pts,.00081-.00019*level,'墨' if level==0 else '浅墨')
    for j,t in enumerate((.078,.183,.369,.496,.716,.84)):
        x,y=river(t)
        x+=.026*(-1)**j
        ink([(x+.008*cos(i*pi/9),y+.008*sin(i*pi/9)) for i in range(19)],.00123,'朱漆',.00094)
        if j<5:
            for i in range(5):
                a=i*.017+t
                b=a+.009
                ink([(river(s)[0]+(-1)**j*.026,river(s)[1]) for s in (a,b)],.00067,'朱漆',.00083)
    # Pencil-thin reed brush, lacquer grip, bronze ferrule and splayed hairs.
    start=Vector((-.276,-.258,z+.00698))
    axis=Vector((.984,.177,.032))
    for a,b,r0,r1,mat in ((0.,.014,.007,.007,'漆'),(.014,.29,.0067,.0059,'榆木'),
                         (.29,.327,.006,.0069,'漆'),(.327,.336,.0069,.0058,'熟铜'),
                         (.336,.347,.0058,.0043,'陈草'),(.347,.37,.0043,.0004,'墨')):
        m.rod(start+axis*a,start+axis*b,r0,mat,r1,n=14)
    for i in range(17):
        d = Vector((0,.0045*sin(tau*i/17),.0045*cos(tau*i/17)))
        m.rod(start+axis*.341+d,start+axis*m.rand.uniform(.363,.371)+d*.148,.00058,
              '墨' if i%4 else '浅墨',.00013,n=4)
    for j in range(6):
        a=.27+j*.0038
        m.rod(start+axis*a,start+axis*(a+.0015),.0065,'朱漆',n=12)
    # The handle rests on the table. A jade cradle supports the shaft
    # ahead of its centre of mass and keeps the wet hairs off the silk.
    q=start+axis*.225
    m.box((q.x,q.y,z+.0045),(.014,.058,.007),'青瓷',.002)
    for s in (-1,1):
        m.oval((q.x,q.y+.016*s,z+.0105),(.007,.009,.011),'青瓷',n=12)


def _travel_kit(m):
    """A woven travelling basket, a cloth bundle and a bamboo walking stick."""
    x,y,z=-2.193,1.578,.204
    # Alternating warp and weft. Rounded corners distinguish this from a pot.
    def wall(a,t,d=0.):
        dx=cos(a)
        dy=sin(a)
        def spread(v):
            return abs(v)**.714*(1 if v>=0 else -1)
        return (x+(.216+.04*t+d)*spread(dx),y+(.145+.041*t+d)*spread(dy),
                z+.558*t+.004*cos(a*3))
    m.box((x,y,z+.017),(.381,.247,.031),'榆木')
    for i in range(30):
        t=.021+i*.033
        loops=[]
        for j in (-1,1):
            ring=m.loop(wall(a*pi/20,t+.0168*j,.006*(-1)**(a+i)) for a in range(40))
            loops.append(ring)
        m.join(*loops,m.rand.choice(('芦秆','旧竹','芦秆','陈草')),smooth=True)
    for i in range(40):
        a=i*pi/20
        m.rod(wall(a,.007),wall(a,.999),.0079,'旧竹',n=5)
    for h in (.021,.073,.886,.962,.987):
        for i in range(40):
            m.rod(wall(i*pi/20,h,.007),wall((i+1)*pi/20,h,.007),.009,
                  '箍绳' if h==.886 else '稻草',n=6)
    for j in (-1,1):
        for i in range(11):
            def strap(t):
                return (x+j*.127,y-.161-.118*sin(pi*t)-.031*t,z+.067+.424*t)
            m.beam(strap(i/11),strap((i+1)/11),.039,.012,'陈草')
    m.oval((x,y,z+.548),(.231,.167,.118),'靛蓝',n=20)
    for i in range(17):
        a=i*tau/17
        m.beam((x+.198*cos(a),y+.149*sin(a),z+.59),
               (x+.054*cos(a),y+.037*sin(a),z+.669),.029,.015,'靛蓝',.006)
    m.oval((x,y,z+.666),(.053,.052,.041),'箍绳')
    for i in (-1,1):
        m.oval((x+i*.055,y,z+.681),(.064,.041,.027),'靛蓝',(0,i*.31,.26),n=14)
    staff=Vector((-2.48,1.638,.209))
    axis=Vector((-.372,.661,1.446))
    for j in range(8):
        p=staff+axis*(j/8)
        m.rod(p,staff+axis*((j+1)/8),.021,'旧竹',.019,n=10)
        m.rod(p,p+axis*.008,.023,'芦秆',n=10)
    m.rod(staff+.862*axis,staff+axis,.022,'箍绳',n=10)
    for j in range(22):
        a=staff+(.868+j*.006)*axis
        m.rod(a,a+axis*.004,.023,'陈草',n=9)
    _pot(m,(-1.761,1.824,z),.677,'陶釉',True)
    _pot(m,(-1.619,1.523,z),.461,'黑陶')


def _study():
    at = lambda x,y,z: point(STUDY,x,y,z)
    _garden(STUDY,6.79,6.47)
    m = Part(532)
    # A sheltered, open-front reading room frames a bamboo garden.
    m.box((0,-.41,.065),(7.181,6.861,.132),'旧石')
    for j in range(25):
        m.box((0,j*.274-3.695,.167),(7.208,.271,.073),'榆木',.004)
    for side in (-1,1):
        x = side*3.453
        m.box((x,-.435,.411),(.15,6.71,.42),'黄泥')
        m.box((x,-.435,2.646),(.15,6.71,.52),'白灰')
        for y in (-3.53,-1.58,.36,2.411):
            m.rod((x,y,.2),(x,y,2.948),.112,'梁木',n=14)
        for h in (.634,2.306):
            m.box((x,-.432,h),(.236,6.715,.115),'梁木')
        for i in range(38):
            m.box((x,i*.165-3.517,1.48),(.043,.038,1.656),'榆木')
        m.box((side*2.733,2.378,1.566),(1.504,.218,2.71),'黄泥')
        m.box((side*2.733,2.239,.344),(1.504,.112,.281),'朽木')
        m.box((side*2.733,2.181,.477),(1.504,.124,.044),'梁木')
        _sash(m,side*1.663,2.328,1.491,.74,1.721)
        for j in range(4):
            m.box((side*(1.307+.216*j),2.318,1.486),(.023,.082,1.654),'榆木')
        m.box((side*1.258,2.291,1.583),(.13,.208,2.769),'梁木')
    m.box((0,2.326,.407),(4.131,.198,.413),'黄泥')
    m.box((0,2.326,.621),(4.258,.26,.1),'朽木')
    m.box((0,2.326,2.597),(4.174,.235,.493),'白灰')
    m.box((0,2.277,2.374),(7.026,.261,.166),'梁木')
    m.box((0,-.41,2.926),(7.87,7.16,.169),'朽木')
    for j in range(7):
        m.box((0,-3.07+j*.923,2.832),(7.252,.162,.156),'梁木')
    # A raised woven blind. The slats cast thin bands of shade.
    for i in range(34):
        m.rod((-1.218,2.234,2.321-i*.016),(1.218,2.234,2.321-i*.016),.008,'旧竹',n=5)
    m.rod((-1.218,2.234,1.783),(1.218,2.234,1.783),.042,'芦秆',n=12)
    for j in range(6):
        x=-1.142+j*.443
        m.rod((x,2.192,1.77),(x,2.221,2.367),.0065,'箍绳',n=5)
    _travel_kit(m)
    # Half-rolled mat, uneven knotted ties, bamboo end caps.
    for i in range(11):
        a=i*tau/11
        h=1.781+.037*cos(a)
        y=2.234+.037*sin(a)
        m.rod((-1.222,y,h),(1.222,y,h),.009,m.rand.choice(('芦秆','旧竹')),n=6)
    for x in (-.947,.935):
        m.rod((x,2.234,1.745),(x,2.183,1.781),.007,'箍绳',n=6)
        m.rod((x,2.183,1.781),(x,2.179,2.334),.006,'箍绳',n=6)
        m.rod((x,2.185,1.776),(x+.025,2.16,1.463),.004,'箍绳',n=6)
        m.oval((x+.025,2.16,1.453),(.012,.012,.026),'木胎')
    # Shelves of wrapped bamboo slips and rolls.
    for x in (1.694,2.994):
        m.box((x,1.898,.941),(.061,.436,1.476),'梁木')
    for j in range(4):
        z=.281+j*.426
        m.box((2.345,1.887,z),(1.287,.418,.051),'朽木')
        for i in range(8):
            x = 1.83+i*.146
            if j==3 and i>2:
                continue
            n = m.rand.randint(1,3)
            for k in range(n):
                h=z+.091+k*.119
                x+=m.rand.uniform(-.009,.009)
                d=m.rand.uniform(-.026,.031)
                m.rod((x,1.712+d,h),(x,2.042+d,h),.061,m.rand.choice(('麻布','芦秆','陈草')),n=14)
                m.rod((x,1.782+d,h),(x,1.802+d,h),.064,'箍绳',n=14)
                m.rod((x,1.701+d,h),(x,1.738+d,h),.057,'木胎',n=13)
                m.rod((x,1.692+d,h),(x,1.768,h),.017,'箍绳')
    _pot(m,(2.793,1.84,1.589),.74,'青瓷')
    m.box((-.081,.279,.21),(2.09,1.704,.013),'陈草')
    for j in range(92):
        m.box((-.081,-.549+j*.0183,.218),(2.014,.0178,.009),'芦秆',.003)
    _desk(m,0,0,.224)
    _travel_map(m,.582)
    m.mesh('南阳 · 竹帘、简牍与山行图',loc=STUDY)
    _lamp(at(-.548,-.083,.58))
    for x,y in ((.96,4.652),(2.03,4.289),(-3.97,4.463)):
        basin.bamboo(at(x,y,-.103))
    orchard.tree(at(1.031,5.855,-.026),-.916,.836,1,True)
    scholar=cast.person('elder',at(.036,.746,.224),-.261,'kneel',1.036)
    scholar.name='南阳 · 刘子骥'
    # The gaze rests on the map while the existing head motion continues.
    head=next(child for child in scholar.children if child.name.startswith('首'))
    head.delta_rotation_euler.x=.282
    # Cut from the reader to the lamp at the empty desk. The abandoned
    # map stays in position. Hold the change across the end of the reel.
    import story
    cut=story.frame(231.6)
    scholar.keyframe_insert('delta_location',frame=cut-1)
    scholar.delta_location.z=-70
    scholar.keyframe_insert('delta_location',frame=cut)
    action=scholar.animation_data
    for curve in action.action.layers[0].strips[0].channelbag(action.action_slot).fcurves:
        if curve.data_path=='delta_location':
            for pt in curve.keyframe_points:pt.interpolation='CONSTANT'
    camera.light('书斋 · 窗光','AREA',at(-1.121,2.213,1.782),(1.,.845,.588),41.,at(.169,0,.63),1.66)
    camera.light('书斋 · 照面','AREA',at(-1.369,-1.516,1.684),(1.,.826,.676),52.,at(.12,.478,1.12),1.42)

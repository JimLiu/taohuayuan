"""绮春 · 桃源的茅庐、瓦舍和灶火。

Install in the animation build before basin.village. The original house
dispatcher, four linked collections, footprints and lights stay in place.
Each surface is a mesh with a plain linear Principled colour, including
the curved roof, the bevels and the stove opening. No camera-dependent LOD.
"""
from math import ceil, cos, pi, sin, tau
import bpy
from mathutils import Vector as V

import hamlet


# Plain colours carry to both export paths. Keep warm but leave room for
# the peaches and clothes to be the most saturated colours in a shot.
_COLOURS = {
    '杏仁': (.957, .751, .451), '羊脂': (.98, .855, .641),
    '杏脯': (.93, .524, .248), '新麦': (.98, .649, .327),
    '内壁': (.486, .245, .118), '里间': (.23, .105, .061),
    '米石': (.655, .459, .315), '灰褐': (.377, .241, .172),
    '浅石': (.755, .586, .418), '灰紫': (.337, .21, .211),
    '栗': (.201, .051, .031), '绛': (.134, .031, .021),
    '枣红': (.361, .086, .042), '梨': (.526, .194, .077),
    '茶': (.365, .133, .059), '枝心': (.789, .397, .124),
    '浅竹': (.807, .426, .135), '竹青': (.399, .306, .084),
    '秋竹': (.528, .25, .068), '晒谷': (.943, .539, .121),
    '麦芽': (.87, .412, .081), '花蜜': (.969, .513, .099),
    '柿黄': (.808, .296, .058), '密束': (.644, .212, .047),
    '檐影': (.481, .135, .049), '蒲绳': (.412, .119, .042),
    '橘红': (.75, .166, .069), '落霞': (.852, .247, .098),
    '瓦肚': (.554, .093, .047), '陶檐': (.391, .066, .022),
    '红泥': (.752, .201, .074), '朱砂': (.736, .066, .032),
    '陶胎': (.486, .117, .046), '花盆': (.756, .246, .115),
    '瓦釉': (.092, .263, .264), '天青釉': (.216, .567, .55),
    '深釉': (.057, .084, .109), '荷叶': (.184, .39, .091),
    '碧叶': (.061, .247, .149), '春芽': (.409, .527, .084),
    '山楂': (.786, .077, .029), '豆黄': (1., .602, .052),
    '灯纱': (1., .588, .162), '余烬': (.629, .074, .012),
    '铜钉': (.719, .359, .071), '古金': (.943, .521, .086),
    '烟煤': (.063, .032, .024), '暗口': (.029, .014, .01),
    '茶汤': (.381, .139, .032), '湛蓝': (.057, .221, .351),
    '水蓝': (.188, .469, .626), '云白': (.998, .853, .601),
}
_Z = V((0., 0., 1.))
_X = V((1., 0., 0.))
_Y = V((0., 1., 0.))


def _material(key):
    name = '绮春 · 屋舍 · '+key
    if existing := bpy.data.materials.get(name):
        return existing
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    m.diffuse_color = (*_COLOURS[key], 1.)
    m.roughness = .34 if '釉' in key or key in ('茶汤','铜钉') else .59
    bs.inputs['Base Color'].default_value = m.diffuse_color
    bs.inputs['Roughness'].default_value = m.roughness
    bs.inputs['Specular IOR Level'].default_value = .31
    if key == '铜钉':
        bs.inputs['Metallic'].default_value = .27
    if key in ('灯纱', '余烬'):
        bs.inputs['Emission Color'].default_value = m.diffuse_color
        bs.inputs['Emission Strength'].default_value = .31 if key == '灯纱' else .74
    return m


class _Clay(hamlet.Part):
    """Furniture and beams have rolled ends, not just a softened normal."""
    def mesh(self, name, coll=None, loc=(0,0,0)):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.verts, [], self.faces)
        for key in self.keys:
            data.materials.append(_material(key))
        data.polygons.foreach_set('material_index', self.slots)
        data.polygons.foreach_set('use_smooth', self.smooth)
        data.update()
        ob = bpy.data.objects.new(name, data)
        (coll or bpy.context.collection).objects.link(ob)
        ob.location = loc
        return ob

    def beam(self, a, b, w, d, key='栗', bevel=.023, roll=0):
        a, b = V(a), V(b)
        x, y, z = hamlet._basis(b-a)
        if roll:
            x, y = x*cos(roll)+y*sin(roll), y*cos(roll)-x*sin(roll)
        r = min(bevel, .465*min(w,d,(b-a).length))
        u, v = w*.5-r, d*.5-r
        corners = [(u,v),(-u,v),(-u,-v),(u,-v)]
        arc = []
        n = 3 if r>.05 else 2
        for i,(h,k) in enumerate(corners):
            for j in range(n+1):
                angle = (i+j/n)*pi*.5
                arc.append((x*h+y*k, x*cos(angle)+y*sin(angle)))
        last = None
        for end in (-1,1):
            for j in range(n+1):
                angle = (.495*j/n if end>0 else -.495*(1-j/n))*pi
                c = (b if end>0 else a) + z*r*(sin(angle)-end)
                cur = self.loop(c+h+k*(r*cos(angle)) for h,k in arc)
                if last is None:
                    self.face(cur[::-1],key)
                else:
                    self.join(last,cur,key,smooth=True)
                last = cur
        self.face(last,key)

    def box(self, p, dim, key='栗', bevel=.024):
        super().box(p,dim,key,bevel)

    def tube(self, points, radius, key, n=10, round_end=False):
        """Parallel transport around a bend for ridges and clay strips."""
        points = list(map(V, points))
        radii = radius if isinstance(radius, (tuple,list)) else [radius]*len(points)
        tangent = [(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
                   for i in range(len(points))]
        rings = list(zip(points,tangent,radii))
        if round_end:
            ends = []
            for p,t,r in (rings[0],rings[-1]):
                sign = 1 if ends else -1
                ends.append([(p+sign*t*r*sin(a), t, r*cos(a)) for a in (.62,1.16,1.538)])
            rings = ends[0][::-1]+rings+ends[1]
        x = _Z if abs(tangent[0].z)<.87 else _X
        last = None
        for p,t,r in rings:
            x = (x-t*x.dot(t)).normalized()
            y = t.cross(x)
            cur = self.loop(p+r*(x*cos(i*tau/n)+y*sin(i*tau/n)) for i in range(n))
            if last is None:
                self.face(cur[::-1],key)
            else:
                self.join(last,cur,key,smooth=True)
            last = cur
        self.face(last,key)


def _porch_frame(coll, w, v, eave):
    m = _Clay(160+v)
    z = eave-.205
    depth = -2.509
    for x in (-w+.744,-1.128,1.128,w-.744):
        base = (x,depth,.268)
        m.lathe(base,[(.18,0),(.205,.013),(.212,.051),(.209,.084),(.183,.13),
                      (.153,.16),(.133,.177),(.083,.177)],'米石',n=18)
        m.lathe(base,[(.12,.147),(.143,.16),(.147,.23),(.141,.27),
                      (.126,.3),(.117,z-.46),(.142,z-.37),(.151,z-.23)],'栗',n=20)
        for h in (.247,z-.439):
            m.lathe(base,[(.133,h-.029),(.148,h-.026),(.15,h),(.143,h+.021),
                          (.126,h+.023)],'枣红',n=20)
        m.box((x,depth,z-.084),(.363,.312,.154),'枣红',.041)
        m.box((x,depth,z+.034),(.545,.31,.123),'栗',.037)
        m.box((x,-.093,z+.084),(.174,5.58,.178),'栗',.037)
        for s in (-1,1):
            if abs(x+s*.504)>w-.36:
                continue
            m.beam((x,depth,z-.47),(x+s*.534,depth,z+.012),.128,.144,'栗',.041)
    m.box((0,depth,z+.129),(2*w-.57,.243,.208),'栗',.036)
    # A few distinct exposed rafter ends break up the shaded lip.
    for j in range(round(4*w)+1):
        x = (w-.486)*(2*j/round(4*w)-1)
        m.beam((x,-2.46,z+.216),(x,-3.206,z-.039+.145*(abs(x)/w)**4),
               .142,.178,'枣红',.042)
    m.mesh('廊下 · 柱础与斜撑',coll)


def _roof(coll, w, v):
    """One rounded shell. The front and rear share their corners and rim."""
    tiled = v == 1
    eave = (2.862,3.113,2.777,2.888)[v]
    rise = (2.068,1.907,1.975,2.233)[v]
    hip = (1.636,.361,.574,1.255)[v]
    thick = (.369,.222,.327,.406)[v]
    depth = 3.31
    top = ('麦芽','瓦肚','花蜜','柿黄')[v]
    hem = '陶檐' if tiled else '檐影'
    _porch_frame(coll,w,v,eave)
    m = _Clay(87+v)
    def span(t):
        return w-hip*(1.-t)
    def height(u,t):
        up = (.23 if tiled else .196)*abs(u)**3.4
        lean = (.047*sin(4.7*u+v)+.029*sin(6.69*u-v+1.8*t))*(.5 if tiled else 1.)
        return eave+rise*(1.-t)*(.689+.311*(1.-t))+up+lean
    def slope(u,t,s):
        return V((u*span(t),s*depth*t,height(u,t)))
    def hip_line(s,t,side):
        # Sit on the middle of the rounded corner rather than extending
        # the last centimetres of the hip through empty air.
        u = 1.-.293*(.037+.356*t)/span(t)
        return V((s*u*span(t),side*t*(depth-.293*.394),height(s*u,t)+.019))
    # A small radius at the ridge grows to a generous radius at the eaves.
    # Keep a fixed number of points per course to avoid cracks at all LODs.
    def perimeter(t,h,topside,roll):
        a,b = span(t)+roll,depth*t+roll
        rx,ry = .037+.356*t,.394*t
        for k in range(4):
            nx,ny = ((0,-1),(1,0),(0,1),(-1,0))[k]
            sx,sy = ((1,-1),(1,1),(-1,1),(-1,-1))[k]
            count = (44 if nx else 92) if not tiled else (20 if nx else 52)
            for j in range(count+7):
                if j<count:
                    u = 2*j/count-1
                    x = nx*a-ny*u*(a-rx)
                    y = ny*b+nx*u*(b-ry)
                else:
                    ang = (k-1+(j-count)/7)*pi/2
                    x = sx*(a-rx)+rx*cos(ang)
                    y = sy*(b-ry)+ry*sin(ang)
                z = height(x/a,t)+h
                if not tiled:
                    # Pressed folds in the thatch fade out well before the
                    # ridge. The same wave crosses from the top around the lip.
                    angle = (j+k*7)*pi*.5
                    u = sin(angle+.55*sin(j*.371+v+k))
                    taper = sin(pi*min(j,count)/count)**.333
                    z += taper*(.044*u+.028*sin(j*.522+v))*t**1.67
                    shift = taper*t**5*(.031*u+.017*cos(j*.746+k))
                    x += nx*shift
                    y += ny*shift
                elif topside and t<.975:
                    z += .017*cos(8*pi*t)
                yield x,y,z
    def cap(ring,z,bottom):
        # Avoid relying on the triangulation of a non-planar n-gon with
        # hundreds of nearly collinear corners at the apex of the roof.
        mid = m.loop([(0,0,z)])[0]
        for j,i in enumerate(ring):
            a,b = ring[j-1],i
            m.face((b,a,mid) if bottom else (a,b,mid),hem if bottom else top)
    last = None
    def course(t,h,key,topside=False,roll=0.):
        nonlocal last
        cur = m.loop(perimeter(t,h,topside,roll))
        if last is None:
            cap(cur,height(0,t)+h,True)
        else:
            m.join(last,cur,key,smooth=True)
        last = cur

    # The underside runs into the lintels. Its outer lip is a continuous roll.
    course(.696,-thick-.234,hem)
    course(.842,-thick-.061,hem)
    course(.94,-thick,hem)
    for j in range(9):
        a = (j/8-.5)*pi
        # Roll around the actual edge normal. Merely extending the slope
        # bunches up the vertices at the ends of a narrow gable.
        roll = (.131 if tiled else .176)*cos(a)
        course(.964,thick*(sin(a)-1)*.5-.43*roll,
               hem if j<3 else ('橘红' if tiled else top),roll=roll)
    n = 30 if tiled else 17
    for j in range(1,n+1):
        course(.964-.952*j/n,0.,top,True)
    cap(last,height(0.,.012),False)
    half = span(0)
    if tiled:
        count = round(2*w/.363)
        for side in (-1,1):
            for j in range(count):
                u = (.93 if count>20 else .907)*(2*j/(count-1)-1)
                line = [slope(u,t/20,side)+_Z*(.006+.014*cos(.4*pi*t)) for t in range(21)]
                key = '橘红' if j%4 else '落霞'
                m.tube(line,.096,key,n=12)
                c = line[-1]
                d = V((0,side,-.203)).normalized()
                m.rod(c-d*.058,c+d*.089,.117,'橘红',.127,n=16)
                m.rod(c+d*.086,c+d*.111,.103,'陶檐',n=16)
                m.rod(c+d*.109,c+d*.12,.067,'落霞',n=16)
                m.oval(c+d*.116,(.029,.025,.029),'晒谷',n=10)
            for s in (-1,1):
                line = [hip_line(s,t*.049,side) for t in range(21)]
                m.tube(line,.124,'橘红',n=14,round_end=True)
    else:
        # A few slim sculpted straw ridges, never a forest of thin cards.
        # Short and long strokes merge back into the underlying shape.
        rng = m.rand
        for side in (-1,1):
            for j in range(25):
                u = .899*(j/12-1)+rng.uniform(-.023,.023)
                t0 = rng.uniform(.079,.752)
                t1 = min(.942,t0+rng.uniform(.097,.443))
                key = (('花蜜','花蜜','柿黄'),(),('晒谷','晒谷','麦芽'),
                       ('麦芽','麦芽','密束'))[v][j%3]
                radius = rng.uniform(.031,.062)
                path,rs = [],[]
                for k in range(9):
                    a = k/8
                    t = t0+(t1-t0)*a
                    path.append(slope(u+.006*sin(pi*a+j),t,side)-_Z*.012)
                    rs.append(radius*(.135+.865*sin(a*pi)**.45))
                m.tube(path,rs,key,n=7)
        for s in (-1,1):
            for side in (-1,1):
                line = [hip_line(s,.966*t/18,side) for t in range(19)]
                m.tube(line,.115,'麦芽' if v==3 else '花蜜',n=12,round_end=True)
    # Crown, rolled ends and rounded bindings. The highest part lifts
    # slightly at each end, with different spans on all four homes.
    def crown(u):
        return V((u*(half+.061),0,height(u,0)+.118+.061*abs(u)**5))
    r = .166 if tiled else .216
    m.tube([crown(i/16-1) for i in range(33)],r,'橘红' if tiled else '柿黄',
           n=18,round_end=True)
    ties = 7 if tiled else (5 if v!=2 else 4)
    for i in range(ties):
        u = .939*(2*i/(ties-1)-1)
        key = '陶檐' if tiled else '密束'
        m.tube([crown(u-.068/half),crown(u),crown(u+.068/half)],
               [r*.97,r*1.11,r*.97],key,n=14)
    m.mesh('绮春 · 筒瓦与云头' if tiled else '绮春 · 蜜色茅顶',coll)


def _jar(m, p, size, clay, covered=False, broad=False):
    x,y,z = p
    neck = .214 if broad else .15
    m.lathe(p,[(0,0),(.133,0),(.153,.011),(.168,.054),(.214,.124),(.233,.204),
               (.236,.263),(.224,.311),(.205,.342),(neck,.378),(neck,.408),
               (neck+.02,.415),(neck+.022,.433),(neck+.012,.447),(neck-.014,.446),
               (neck-.02,.429),(neck-.021,.362),(.143,.162),(.05,.044),(0,.04)],
            clay,size,n=20)
    m.lathe(p,[(.207,.329),(.218,.33),(.215,.34),(.203,.348)],'古金',size,n=20)
    if covered:
        m.lathe(p,[(.144,.434),(.174,.442),(.177,.453),(.155,.474),
                   (.051,.497),(.034,.506),(0,.506)],'浅竹',size,n=20)
        m.oval((x,y,z+.513*size),(.041*size,.041*size,.035*size),'栗',n=12)


def _inside(coll,w,v):
    m = _Clay(116+v)
    m.box((0,1.897,1.544),(w*2-.323,.16,2.775),'里间',.046)
    for sign in (-1,1):
        # Keep the space from y=-1.535 through -.55 for the night guests.
        x = sign*(w-.499)*.5
        m.box((x,.225,1.55),(.135,3.27,2.731),'内壁',.039)
        m.box((sign*((w-.12)+1.035)/2,.195,1.494),(2.116,.184,2.562),'里间',.065)
    for z in (.387,.856,1.365,1.852):
        m.box((0,1.569,z),(w-.314,.399,.078),'茶',.028)
    for i in (-1,0,1):
        m.box((i*(w*.5-.254),1.566,1.177),(.089,.395,1.776),'栗',.026)
    for j in range(3):
        for k in (-2,-1,1,2):
            if (k+j+v)%5==2:
                continue
            _jar(m,(k*.33,1.54,(.426,.895,1.404)[j]),.64+.12*sin(2*k-j),
                 ('深釉','陶胎','天青釉')[(k+j)%3],k==1)
    m.box((-.344,.249,.414),(1.346,.669,.157),'茶',.056)
    m.box((-.344,.249,.508),(1.237,.58,.049),'浅竹',.022)
    m.mesh('里间 · 榻与陶罐',coll)


def _casement(m,x,y,z,w,h,guest=False):
    """Straight lower mullions and a short woven transom above the eyes."""
    bottom,top = z-h*.5,z+h*.5
    for s in (-1,1):
        m.box((x+s*(w*.5+.024),y,z),(.126,.212,h+.184),'栗',.033)
    m.box((x,y-.016,top+.032),(w+.318,.239,.124),'栗',.039)
    m.box((x,y-.039,bottom-.048),(w+.347,.314,.128),'枣红',.04)
    if h<.61:
        for i in range(-2,3):
            m.box((x+i*w*.165,y,z),(.04,.087,h),'茶',.016)
        return
    m.box((x,y,z),(.064,.119,h),'栗',.021)
    transom = top-.187
    m.box((x,y-.016,transom),(w,.119,.064),'茶',.021)
    count = 8 if w>1.49 else 6
    for i in range(count):
        a,b = x-w*.5+i*w/count,x-w*.5+(i+1)*w/count
        m.beam((a,y,(top if i%2 else transom)),(b,y,(transom if i%2 else top)),
               .047,.062,'茶',.014)
    for side in (-1,1):
        for q in ((.425,) if guest else (.205,.368)):
            m.box((x+side*w*q,y,(bottom+transom)*.5),
                  (.039,.072,transom-bottom),'茶',.015)
        m.oval((x+side*(w*.5+.029),y-.102,transom),(.027,.017,.027),'铜钉',n=10)
    if not guest:
        m.box((x,y,bottom+.137),(w,.074,.051),'茶',.016)


def _door(m,side,gap,v):
    angle = (1.16,.96,0.,.4)[v]*(1. if side>0 else 1.23)
    dx,dy = -side*cos(angle),sin(angle)
    def at(u,d,z):
        return V((side*gap+dx*u+dy*side*d,-1.616+dy*u+cos(angle)*d,z))
    for i in range(3):
        u = (i+.5)*.255
        m.beam(at(u,0,.302),at(u,0,2.295),.255,.104,
               '茶' if i==1 else '梨',.024,-side*angle)
    for z in (.56,1.215,2.015):
        m.beam(at(.008,-.063,z),at(.766,-.063,z),.081,.115,'栗',.027)
        for u in (.085,.666):
            m.oval(at(u,-.11,z),(.023,.023,.023),'铜钉',n=10)
    m.oval(at(.651,-.134,1.207),(.061,.061,.061),'铜钉',n=14)
    m.tube([at(.651+.057*cos(tau*i/16),-.174,1.158+.078*sin(tau*i/16))
            for i in range(17)],.013,'古金',n=8)


def _walls(coll, W, h, variant):
    v = variant
    p = _Clay(117+v)
    p.box((0,-.115,-.104),(2*W+.248,5.167,.603),'灰褐',.122)
    p.box((0,-.14,.178),(2*W+.318,5.319,.189),'米石',.076)
    # Rounded blocks, with a recessed mortar face instead of dark open gaps.
    for side in (-1,1):
        for horizontal,span in ((True,W*2+.311),(False,5.083)):
            n = round(span/.746)
            for j in range(n):
                a = span*((j+.5)/n-.5)
                pos = (a,-.135+side*2.565,.064) if horizontal else (side*(W+.087),a-.106,.064)
                dim = (span/n-.009,.216,.307) if horizontal else (.217,span/n-.009,.308)
                p.box(pos,dim,('浅石','米石','米石','灰褐')[(j+v+side)%4],.064)
    p.box((0,-2.219,.216),(2*W+.227,1.211,.112),'茶',.046)
    p.box((0,-3.206,-.053),(2.043,.519,.33),'米石',.085)
    p.box((0,-2.958,.059),(1.837,.431,.298),'浅石',.08)
    p.mesh('台基 · 圆石与两级踏步',coll)

    m = _Clay(100+v)
    edge, gap = W-.12,.773
    win = min(1.64,edge-1.46)
    front = -1.535
    wall = ('杏仁','羊脂','新麦','杏脯')[v]
    z0,top = .268,h+.098
    mid = (z0+top)/2
    m.box((0,.411,.203),(2*W,4.17,.134),'内壁')
    # A high opening on the rear wall, in the same position as before.
    for s in (-1,1):
        m.box((s*(W+.423)/2,2.345,mid),(W-.423,.308,top-z0),wall,.083)
    m.box((0,2.345,1.047),(1.035,.307,1.569),wall,.071)
    m.box((0,2.345,(2.169+top)/2),(1.069,.307,top-2.169),wall,.073)
    _casement(m,0,2.506,2.009,.918,.444)
    for s in (-1,1):
        cx = (edge+1.035)*.5
        m.box((s*(W-.135),.406,mid),(.297,4.151,top-z0),wall,.081)
        m.box((s*(edge+gap)/2,front,.709),(edge-gap+.109,.287,.946),wall,.069)
        for a,b in ((gap,cx-win*.5),(cx+win*.5,edge)):
            m.box((s*(a+b)/2,front,1.676),(b-a+.063,.282,1.197),wall,.053)
        _casement(m,s*cx,-1.671,1.68,win,1.073,v==1 and s<0)
        _door(m,s,gap,v)
        for x,y,width in ((edge,-1.664,.208),(edge,2.409,.216),(.849,-1.676,.184)):
            m.box((s*x,y,mid),(width,.228,top-z0+.006),'栗',.053)
        m.box((s*(edge+gap)/2,-1.69,1.087),(edge-gap,.149,.122),'枣红',.032)
        for y in (-.082,1.702):
            m.box((s*(W-.02),y,mid),(.174,.186,top-z0),'枣红',.049)
        for z in (.461,h-.187):
            m.box((s*(W-.063),.429,z),(.199,4.247,.164),'枣红',.039)
    m.box((0,front,(top+2.192)*.5),(2*W,.281,top-2.192),wall,.061)
    for z in (.347,2.299):
        m.box((0,-1.686,z),(2*W+.099,.216,.176),'栗',.042)
        m.box((0,2.452,z),(2*W+.092,.18,.157),'枣红',.04)
    m.box((0,-1.701,2.391),(2.073,.241,.132),'枣红',.042)
    for s in (-1,1):
        m.oval((s*.843,-1.821,2.374),(.041,.031,.041),'铜钉',n=12)
    m.mesh('前堂 · 夯土、两扇门与花棂',coll)
    _inside(coll,W,v)


def _lamp(m, x):
    """The gauze centre still sits at the film light (+/- .869,-2.596,2.245)."""
    p = (x,-2.596,2.097)
    m.lathe(p,[(.07,.01),(.106,.021),(.123,.058),(.135,.112),(.135,.179),
               (.121,.24),(.097,.279),(.071,.282)],'灯纱',n=24)
    for side in (-1,1):
        z = .148+.137*side
        m.lathe(p,[(0,z-.026),(.093,z-.026),(.114,z-.016),(.119,z+.002),
                   (.111,z+.019),(.097,z+.023),(0,z+.023)],'枣红',n=20)
        m.lathe(p,[(.109,z-.007),(.12,z-.005),(.122,z),(.116,z+.01)],
                '铜钉',n=20)
    for j in range(6):
        a = j*tau/6
        path = [V(p)+V((r*cos(a),r*sin(a),z))
                for r,z in ((.101,.019),(.128,.071),(.136,.131),
                            (.135,.179),(.121,.242),(.101,.282))]
        m.tube(path,.0068,'枣红',n=6)
    m.rod((x,p[1],2.386),(x,p[1],2.946),.013,'栗',n=8)
    m.oval((x,p[1],2.063),(.038,.038,.036),'铜钉',n=12)
    m.lathe((x,p[1],1.958),[(0,.007),(.038,0.),(.043,.016),(.021,.095),
                            (.014,.104)],'朱砂',n=12)


def _linen(coll,frame,x0,sign,v):
    """Broad, weighted apron folds with a cream selvedge and a pinned top."""
    frame.rod((x0,-2.514,2.088),(-sign*1.111,-2.514,2.088),.043,'茶',n=12)
    m = _Clay(36+v)
    weights = []
    across = 20
    for j,h in enumerate(((.716,.991),(),(.726,),(.817,.66))[v]):
        x0 = -sign*(1.326+j*.719)
        tint = '湛蓝' if (j+v)%2==0 else '水蓝'
        for i in (0,1):
            x = x0-sign*(.059+i*.476)
            frame.box((x,-2.579,2.103),(.061,.064,.144),'浅竹',.024)
        prev = None
        for k in range(17):
            f = (.0,.014,.038,.063,.108,.184,.26,.37,.49,.616,.712,.798,
                 .862,.887,.929,.954,1.)[k]
            curve = []
            for i in range(across+1):
                u = i/across
                x = x0-sign*(.609*u+.037*f*sin(u*3.61+j))
                y = -2.572+min(.023,.16*f)*sin(tau*2.5*u+.4*j)+f*(.058*cos(12*u+j*.5)-.02)
                z = 2.127-f*h+.018*sin(tau*u+j)*f-.017*f*sin(pi*u)
                z += f*.031*max(0,1-10*min(u,1-u))**2
                curve.append((x,y,z))
                weights.append(f)
            cur = m.loop(curve)
            if prev is not None:
                key = '云白' if k in (3,13,15) else tint
                for i in range(across):
                    ids = (prev[i],prev[i+1],cur[i+1],cur[i])
                    m.face(ids if sign>0 else ids[::-1],key,smooth=True)
            prev = cur
    ob = m.mesh('风过晾布 · 水蓝',coll)
    basis = ob.shape_key_add(name='垂落')
    for gust in (0,1):
        key = ob.shape_key_add(name=('拂动','风浪')[gust])
        for i,pt in enumerate(basis.data):
            x,y,z = pt.co
            u = weights[i]
            wave = .69+.31*sin(x*7.-u*4.+gust*pi)
            key.data[i].co = (x+.033*u**2*wave,
                              y+(-.21 if not gust else .13)*u**1.62*wave,
                              z+.033*u**2*wave**2)
        for f in range(1,5968,12):
            phase = f*(.081 if not gust else .117)+gust*2.93+v*1.7
            key.value = .465+.38*sin(phase)+.093*cos(.385*phase)
            key.keyframe_insert('value',frame=f)


def _logs(m,sign,v):
    count = (5,5,4,6)[v]
    for i in range(3):
        for k in range(count-i):
            x = sign*(1.443+(.274 if v==0 else 0.)+(k+.5*i)*.22)
            y = -2.52+.066*cos(5.3*k+1.26*i)
            z = .378+.181*i
            r = .111+.004*cos(6.8*k+2.9*i)
            a,b = V((x,y,z)),V((x+.042*sin(i+k),-1.77,z))
            m.tube((a,a+(b-a)*.081,a+(b-a)*.89,b),
                   (r*.94,r,r*.981,r*.954),'栗' if (i+k)%3==1 else '茶',n=13)
            m.rod(a-_Y*.004,a+_Y*.003,r*.844,'枝心',n=14)
            if (k+i)%3!=2:
                m.rod(a-_Y*.007,a-_Y*.003,r*.42,'浅竹',n=11)


def _sprig(m, stem, a, scale):
    # Radishes are native to the meal. Keep the leaves broad at this size.
    for k in range(5):
        ang = a+k*tau/5
        x = V((cos(ang),sin(ang),0.))
        side = V((-sin(ang),cos(ang),0.))
        length = (.154+.035*sin(k+a))*scale
        path = [stem+x*(length*(j/7)**1.48)+_Z*length*sin(2.269*j/7)
                for j in range(8)]
        last = None
        for i,p in enumerate(path):
            tangent = (path[min(7,i+1)]-path[max(0,i-1)]).normalized()
            front = tangent.cross(side)
            w = (.026+.316*sin(pi*i/7)**.63)*length
            cur = m.loop(p+w*(side*cos(tau*j/7)+.284*front*sin(tau*j/7)) for j in range(7))
            if last is not None:
                m.join(last,cur,('春芽','碧叶','荷叶')[k%3],smooth=True)
            last = cur


def _basket(m, at, turn):
    m.lathe(at,[(0,.004),(.186,.004),(.231,.021),(.252,.089),(.279,.214),
               (.297,.234),(.296,.259),(.285,.27),(.268,.267),(.262,.24),
               (.197,.057),(.097,.038),(0,.037)],'浅竹',n=28)
    for z in (.053,.218):
        r = .235+z*.216
        m.lathe(at,[(r-.011,z-.017),(r+.006,z-.019),(r+.01,z),
                    (r+.006,z+.016),(r-.012,z+.018)],'秋竹',n=24)
    c = V(at)
    m.tube([c+V((.264*cos(i*pi/16),.036*sin(i*pi/16),.214+.384*sin(i*pi/16)))
            for i in range(17)],.022,'茶',n=10)
    for k in range(7):
        a = k*tau/7+turn*.27
        p = c+V((.164*cos(a),.167*sin(a),.25+.03*sin(k+turn)))
        m.oval(p,(.076,.081,.082),'豆黄' if k%3 else '山楂',n=12)
    _sprig(m,c+V((.04,-.034,.24)),turn,1.06)


def _porch(coll,w,v):
    m = _Clay(v+332)
    s = (-1,1,1,-1)[v]
    _logs(m,s,v)
    _jar(m,(-s*1.723,-2.094,.271),1.29,'瓦釉',True)
    _jar(m,(-s*1.452,-2.374,.271),.695,'花盆')
    _basket(m,(-s*(2.311 if v!=2 else 2.217),-2.221,.273),v*.63)
    if v!=2:
        # A broom leans against the outer wall, tucked behind the near post.
        x = s*(w-1.348)
        m.rod((x,-2.371,.531),(x-.104*s,-1.83,1.993),.034,'茶',n=10)
        m.lathe((x,-2.376,.272),[(.001,0),(.173,0),(.181,.031),(.121,.164),
                (.088,.272),(.074,.342),(.046,.396),(.009,.41)],'晒谷',n=20)
        for z in (.551,.597):
            m.lathe((x,-2.376,z),[(.076,-.017),(.096,-.01),(.096,.011),(.076,.017)],
                    '蒲绳',n=16)
    # Bundles of mature grain. Three simple drooping heads read from the lane.
    for j in range(2 if v==2 else 3):
        x = s*(1.608+.301*j)
        z = 2.148+.059*sin(j*4.+v)
        p = V((x,-2.53,z))
        m.rod(p,p+_Z*.773,.013,'茶',n=7)
        for k in range(4):
            a = k*tau/4+.278*j
            tip = p+V((.089*cos(a),.089*sin(a),-.241+.043*sin(a)))
            tone = ('浅竹','晒谷','花蜜','豆黄')[k]
            m.rod(p,tip,.008,'秋竹',n=6)
            for i in range(5):
                m.oval(p.lerp(tip,.399+.136*i),
                       (.033-.002*i,.033-.002*i,.034),tone,n=8)
            d = p.lerp(tip,.39)
            m.oval(d+V((.031*cos(a),.031*sin(a),.021)),
                   (.022,.017,.082),'竹青',rot=(.773*sin(a),-.773*cos(a),0.),n=8)
        m.oval(p,(.058,.058,.043),'朱砂',n=10)
    if v in (0,1):
        for side in (-1,1):
            _lamp(m,side*.869)
    if v!=1:
        _linen(coll,m,-s*(w-.894),s,v)
    m.mesh('廊下 · 谷穗与竹篮',coll)


def _stove(coll,v):
    """The original pair of hearths and the smoke anchor in house space."""
    m = _Clay(v+714)
    # Wide clay mouth, narrowing towards the rear flue.
    m.box((0,-.581,.179),(.747,1.009,.433),'红泥',.142)
    for s in (-1,1):
        m.box((s*.283,-1.105,.125),(.253,.362,.34),'红泥',.089)
    m.box((0,-.918,.365),(.813,.83,.203),'红泥',.096)
    m.box((0,-.405,.373),(.623,.671,.208),'红泥',.093)
    m.box((0,-1.116,.164),(.352,.041,.329),'暗口',.019)
    mouth = [(.164,-1.276,-.008),(.164,-1.276,.126)]
    mouth.extend((.164*cos(i*pi/16),-1.276,.126+.158*sin(i*pi/16)) for i in range(1,17))
    mouth.append((-.164,-1.276,-.008))
    m.tube(mouth,.042,'陶胎',n=10)
    for j in range(7):
        a = j*tau/7
        m.oval((.101*cos(a),-1.227+.047*sin(a),.076),(.062,.055,.052),'余烬',n=8)
    for i in (-1,0,1):
        x = .094*i
        c = V((1.4*x,-1.528-.048*cos(3*i+v),.069))
        m.rod(c,(x,-1.136,.116),.041,'栗',.04,n=10,cap='枝心')
    # The lip of the vent is at local (0,0,.95), left free for the smoke.
    m.lathe((0,0,0),[(.218,.044),(.224,.306),(.191,.49),(.168,.552),
                     (.136,.642),(.117,.837),(.133,.876),(.128,.935),
                     (.108,.95),(.081,.95),(.077,.909)],'陶胎',n=24)
    m.lathe((0,0,0),[(.134,.855),(.141,.874),(.14,.923),(.13,.933),
                     (.1,.939)],'红泥',n=24)
    m.lathe((0,0,0),[(.091,.949),(.07,.885),(.06,.74),(0,.718)],'烟煤',n=20)
    # An open kettle and a lidded steamer, with matching bamboo rims.
    m.lathe((0,-.953,.437),[(0,0),(.181,.009),(.219,.082),(.238,.149),
                            (.244,.197),(.256,.229),(.251,.246),(.234,.253),
                            (.213,.23),(.204,.169),(.107,.032),(0,.021)],'深釉',n=28)
    m.rod((0,-.953,.59),(0,-.953,.645),.216,'茶汤',n=32)
    for i,(x,y,a) in enumerate(((.093,.067,.8),(.07,.113,-.7),(-.095,.065,.08),
                               (-.132,-.021,-.5),(.012,-.023,-.92),(.082,-.104,.5),
                               (-.038,-.106,1.16))):
        m.oval((x,-.953+y,.645),(.036,.017,.008),
               ('荷叶','春芽','新麦')[i%3],rot=(0.,.094,a),n=10)
    for s in (-1,1):
        m.tube([(s*(.228+.086*sin(pi*k/12)),-.953+.085*cos(pi*k/12),
                 .632+.061*sin(pi*k/12)) for k in range(13)],.022,'深釉',n=8)
    _jar(m,(0,-.458,.434),.793,'陶胎',False,True)
    m.lathe((0,-.458,.793),[(.161,-.008),(.191,-.008),(.201,.004),(.197,.021),
                            (.169,.042),(.069,.078),(0,.079)],'浅竹',n=22)
    m.tube([(.056*cos(i*pi/10),-.458,.862+.051*sin(i*pi/10)) for i in range(11)],
           .018,'茶',n=8)
    _jar(m,(.626,-.789,.027),.865,'天青釉')
    m.tube(((.623,-.78,.092),(.749,-.679,.76)),.018,'茶',n=10,round_end=True)
    m.mesh('小灶 · 陶甑与炊烟口',coll,(-3.15,-3.78,0))


def _fence(a,b):
    """Round bamboo with a gently irregular silhouette, open at the gate."""
    axis = V(b)-V(a)
    side = V((-axis.y,axis.x,0.)).normalized()
    length = axis.xy.length
    posts = max(1,ceil(length/1.458))
    m = _Clay(round(1024*(sum(a)+sum(b))))
    for i in range(posts+1):
        p = axis*(i/posts)
        h = m.rand.uniform(.936,1.043)
        m.rod(p-_Z*.116,p+_Z*h,.069,'茶',.064,n=10)
        m.oval(p+_Z*h,(.064,.064,.052),'枝心',n=10)
        for z in (.253,.668):
            m.rod(p+_Z*(z-.027),p+_Z*(z+.026),.081,'蒲绳',n=10)
    for z in (.253,.668):
        m.tube((-side*.059+_Z*z,axis-side*.059+_Z*z),.046,'秋竹',n=10,round_end=True)
    for j in range(posts):
        count = round(length/posts/.206)
        for i in range(1,count):
            p = axis*((j+i/count)/posts)
            lean = axis.normalized()*m.rand.uniform(-.081,.081)
            c = p+_Z*m.rand.uniform(.781,.906)+lean
            m.tube((p-_Z*.087,c),.04,m.rand.choice(('浅竹','浅竹','秋竹')),n=8,round_end=True)
    return m.mesh('竹篱 · 春院',loc=a)


def install():
    """Install only in the optional animated version, before the first house."""
    hamlet._roof = _roof
    hamlet._walls = _walls
    hamlet._porch = _porch
    hamlet._stove = _stove
    hamlet.fence = _fence

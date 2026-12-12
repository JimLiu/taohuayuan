"""绮春 · 鸡犬相闻

Only the sculptors are replaced. poultry._play and canines.Dog.animate still
own the food, floor contacts, wrist rotations, blinks, calls and timing.
Coordinates in metres. The animals face local -Y, with Z up.
"""
from math import sin, cos, pi, tau
import bpy
import numpy as np
from mathutils import Euler, Vector

import canines
import poultry
from livestock import _empty, _part


X = np.array([1.,0.,0.])
Y = np.array([0.,1.,0.])
Z = np.array([0.,0.,1.])
O = (0.,0.,0.)
CREAM = (.997,.863,.584)
PEARL = (.997,.967,.883)
COCOA = (.046,.013,.01)
BLACK = (.008,.006,.011)
HONEY = (.971,.409,.034)
CORAL = (.884,.046,.039)
ROSE = (.977,.194,.186)
RED = (.687,.025,.031)
PINK = (.958,.284,.212)


def _unit(d):
    return d/np.maximum(1.e-10, np.linalg.norm(d,axis=-1,keepdims=True))


def _ease(t):
    t = np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def _mix(a,b,t):
    return np.asarray(a)+(np.asarray(b)-a)*np.asarray(t)[...,None]


def _tone(a,b):
    return np.clip(np.asarray(a)*np.asarray(b)[...,None],0.,1.)


def _material(key):
    name = '绮春 · 鸡犬 · '+key
    if mat := bpy.data.materials.get(name):
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bs = nodes.get('Principled BSDF')
    rgb = nodes.new('ShaderNodeVertexColor')
    rgb.layer_name = '绒彩'
    rgb.location = (-396,237)
    mat.node_tree.links.new(rgb.outputs[0],bs.inputs['Base Color'])
    mat.roughness = {'绒面':.584, '琥珀眼':.253, '湿润':.304,
                     '嫩红':.478, '星光':.33}.get(key,.495)
    bs.inputs['Roughness'].default_value = mat.roughness
    bs.inputs['Specular IOR Level'].default_value = .279
    if key == '星光':
        bs.inputs['Emission Color'].default_value = (1.,.981,.949,1.)
        bs.inputs['Emission Strength'].default_value = .797
    elif key == '绒面':
        bs.inputs['Sheen Weight'].default_value = .066
    elif key == '琥珀眼':
        bs.inputs['Coat Weight'].default_value = .11
    return mat


def _spline(rows, stride):
    v = np.asarray(rows)
    t = np.linspace(0.,len(v)-1,(len(v)-1)*stride+1)[:,None]
    i = np.minimum(t[:,0].astype(int),len(v)-2)
    a,b,c,d = v[np.maximum(i-1,0)],v[i],v[i+1],v[np.minimum(i+2,len(v)-1)]
    t -= i[:,None]
    return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a)))


class _Model:
    """Closed, smooth lofts and rounded feather volumes, batched per joint."""
    def __init__(self):
        self.p,self.c,self.f,self.ids = [],[],[],[]
        self.keys = {}
        self.n = 0

    def grid(self,points,colors,mat='绒面',caps=True):
        rings,sides,_ = points.shape
        self.p.append(points.reshape(-1,3))
        self.c.append(np.broadcast_to(colors,points.shape).reshape(-1,3))
        idx = np.arange(rings*sides).reshape(rings,sides)+self.n
        nxt = np.roll(idx,-1,axis=1)
        quads = np.stack((idx[:-1],nxt[:-1],nxt[1:],idx[1:]),axis=-1).reshape(-1,4)
        self.f.extend(quads.tolist())
        if caps:
            self.f.extend((idx[0,::-1].tolist(),idx[-1].tolist()))
        self.ids.extend([self.keys.setdefault(mat,len(self.keys))]*(len(quads)+2*int(caps)))
        self.n += rings*sides

    def sweep(self,rows,color,axis=X,n=14,step=3,mat='绒面',transport=False):
        """Radius along axis projected on the cross section and across it."""
        profile = _spline(rows,step)
        path = profile[:,:3]
        direction = _unit(np.gradient(path,axis=0))
        if transport:
            # Transport the width across each primary's bend. Projecting
            # straight down one axis would twist the web at the wrist.
            chord = _unit(path[-1]-path[0])
            u = _unit(axis-chord*(chord@axis))
            wide = u-(chord+direction)*((direction@u)/(1.+direction@chord))[:,None]
        else:
            wide = _unit(axis-direction*(direction@axis)[:,None])
        height = np.cross(direction,wide)
        t = np.linspace(0.,1.,len(path))[:,None]
        angle = np.arange(n)[None,:]*tau/n
        x = wide*np.maximum(.00017,profile[:,3:4])
        y = height*np.maximum(.00017,profile[:,4:5])
        points = (path[:,None,:]+x[:,None,:]*np.cos(angle)[...,None]
                  + y[:,None,:]*np.sin(angle)[...,None])
        self.grid(points,color(points,t,angle) if callable(color) else color,mat)

    def oval(self,center,r,color,rot=O,n=14,mat='绒面'):
        t = np.linspace(-.492*pi,.492*pi,max(n//2,6)+1)[:,None]
        a = np.arange(n)[None,:]*tau/n
        p = np.stack((np.cos(t)*np.cos(a),np.cos(t)*np.sin(a),
                      np.broadcast_to(np.sin(t),(len(t),n))),axis=-1)*r
        if rot != O:
            p = p@np.asarray(Euler(rot).to_matrix()).T
        p += center
        self.grid(p,color(p,t/pi+.5,a) if callable(color) else color,mat)

    def feather(self,a,b,c,axis,width,thickness,color,point=.29,n=9,rows=12):
        """A curved scoop. Its two faces meet along a soft rolled rim."""
        a,b,c = map(np.asarray,(a,b,c))
        t = .5-.5*np.cos(np.linspace(0.,pi,rows))[:,None]
        p = (1.-t)**2*a+2.*t*(1.-t)*b+t*t*c
        w = (.023+.977*np.sin(t*pi)**.525)*(1.+point*(1.-2.*t))
        self.sweep(np.concatenate((p,w*width,w*thickness),axis=1),color,
                   axis=axis,n=n,step=1,transport=True)

    def build(self,name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(np.concatenate(self.p),[],self.f)
        for k in self.keys:
            mesh.materials.append(_material(k))
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.f),dtype=bool))
        mesh.polygons.foreach_set('material_index',np.asarray(self.ids,dtype='i'))
        rgba = np.ones((self.n,4),dtype='f')
        rgba[:,:3] = np.concatenate(self.c)
        mesh.color_attributes.new('绒彩','FLOAT_COLOR','POINT').data.foreach_set('color',rgba.ravel())
        mesh.update()
        return mesh


def _eye(m,side,center,normal,w,h,bird=False):
    """A single convex eye with a warm limbal ring and two tiny catchlights.

    Keep the globe and highlights together on the old lid-scale channel.
    The centre of the closing slit is the same point as in the original rig.
    """
    normal = _unit(np.array(normal))
    right = _unit(np.cross(Z,normal))
    up = np.cross(normal,right)
    center = np.asarray(center)
    r = np.array([1.126,1.052,1.,.941,.887,.843,.795,.76,.704,
                  .639,.608,.521,.392,.235,.113,.015])[:,None]
    depth = np.array([-.286,-.024,.062,.13,.158,.194,.23,.248,.272,
                      .301,.316,.34,.369,.394,.407,.409])[:,None]
    a = np.arange(32)[None,:]*tau/32
    x = r*np.cos(a)-side*.113*_ease((.921-r)/.15)
    z = r*np.sin(a)*(.955+.045*np.cos(a))+.039*_ease((.894-r)/.14)
    def xyz(x,z,d):
        return (center+(np.asarray(x)*w)[...,None]*right
                +(np.asarray(z)*h)[...,None]*up+(np.asarray(d)*w)[...,None]*normal)
    iris = _mix((.153,.048,.009),(.641,.273,.052) if bird else (.446,.177,.039),
                _ease((-z+.477)/1.08))
    edge = _mix(COCOA,PEARL,_ease((.982-r)/.062))
    col = _mix(edge,COCOA,_ease((.853-r)/.06))
    col = _mix(col,iris,_ease((.801-r)/.072))
    col = _mix(col,BLACK,_ease((.659-r)/.064))
    m.grid(xyz(x,z,depth),col,'琥珀眼',False)
    # Seal the tiny central ring, keeping the buried rear rim open.
    m.f.append(list(range(m.n-32,m.n)))
    m.ids.append(m.keys['琥珀眼'])
    for x,z,d,q in ((-.284,.369,.373,.207),(.198,-.251,.386,.081)):
        radius = w*q
        m.oval(xyz(x-.102*side,z,d),(radius,)*3,PEARL,n=10,mat='星光')


# Dark breast, saddle, hackles and long sickle feathers of each named bird.
_BIRDS = (
    ((.155,.061,.036),(.769,.135,.032),(.991,.482,.063),(.017,.146,.156)),
    ((.039,.092,.126),(.517,.113,.044),(.998,.884,.668),(.021,.121,.107)),
    ((.537,.246,.084),(.749,.332,.082),(.998,.645,.239),(.24,.077,.031)),
    ((.825,.676,.47),(.717,.494,.262),(.998,.906,.702),(.351,.151,.057)),
    ((.269,.087,.041),(.524,.143,.041),(.93,.411,.075),(.118,.043,.024)),
)


def _breast(m,i):
    body,saddle,collar,tail = _BIRDS[i]
    def coat(p,t,a):
        x,y,z = p.transpose(2,0,1)
        v = z-.097-.124*y
        c = _mix(body,saddle,_ease((v+.065)/.079))
        if i>=2:
            c = _mix(c,collar,.52*_ease((-z+.006)/.11))
        return c
    m.oval((0,.004,.017),(.126,.192,.133),coat,rot=(.195,0.,0.),n=32)
    for side in (-1,1):
        for k in range(4):
            x = side*(.018+k*.023)
            t = k/3.
            m.feather((x,.012,.129-.021*t),(x*1.16,.139,.17-.018*t),
                      (x*1.13,.235-.036*t,.069-.035*t),
                      X,.027,.017,_tone(saddle,1.12-.13*t))


def _neck(m,i,length):
    body,saddle,collar,tail = _BIRDS[i]
    def tone(p,t,a):
        return _mix(_mix(saddle,collar,.53),collar,_ease(t*1.94))
    m.sweep([(0,.014,-.041,.036,.034),(0,.011,-.014,.078,.079),
             (0,.013,.034,.087,.091),(0,.016,length*.542,.072,.073),
             (0,.009,length*.811,.052,.056),(0,0,length,.045,.045)],
            tone,n=26,step=4)
    # A scalloped cape over the breast. Tilt each petal in its own tangent
    # frame so the collar stays closed on the lunge and during the crow.
    count = 10 if i<2 else 8
    for j in range(count):
        a = j*tau/count+pi*.5
        out = X*cos(a)+Y*sin(a)
        across = np.cross(Z,out)
        p = out*.048+Y*.008+Z*(length*.759)
        q = out*.108+Y*.014+Z*(length*.362)
        r = out*.109+Y*.026-Z*(.036+.025*cos(2.*a)**2-.019*sin(a))
        c = _tone(collar,.935+.065*cos(3*a))
        m.feather(p,q,r,across,.035,.019,c,point=-.096,n=11)
    for j in range(count):
        a = (j+.5)*tau/count+pi*.5
        out = X*cos(a)+Y*sin(a)
        m.feather(out*.039+Z*(length*.934),out*.077+Y*.006+Z*(length*.632),
                  out*.094+Y*.014+Z*(length*(.229+.057*sin(3.*a))),
                  np.cross(Z,out),.029,.011,_mix(collar,CREAM,.102),point=-.113)


def _comb(m,i):
    size = (1.,.906,.51,.444,.548)[i]
    # Rounded lobes rise from a continuous comb and lean towards the tail.
    for k in range(4):
        y = (-.031,-.008,.019,.047)[k]
        base = .046-.006*abs(k-1)
        height = (.051,.076,.072,.058)[k]*size
        m.feather((0,y,base-.012),(.003*sin(k),y+.006,base+height*.71),
                  (.003*cos(k),y+.012+.003*k,base+height),X,
                  .015+.006*size,.017+.005*size,
                  _tone(CORAL,.95+.07*sin(k*1.73)),point=-.205,n=14,rows=14)
    m.oval((0,.013,.05),(.023,.061,.021),RED,n=20)


def _bird_head(m,i):
    collar = _BIRDS[i][2]
    face = _mix(collar,CREAM,.125 if i<2 else .245)
    m.oval((0,.008,.004),(.067,.067,.064),face,n=32)
    for s in (-1,1):
        # Soft cheek feathers sweep backwards under the ear patch.
        m.feather((s*.047,-.009,-.019),(s*.069,.027,-.026),
                  (s*.039,.084,-.019),Z,.022,.012,collar)
        m.feather((s*.044,.001,-.029),(s*.064,.029,-.042),
                  (s*.036,.066,-.044),Z,.014,.013,face)
        m.oval((s*.054,-.019,-.014),(.009,.021,.013),
               _mix(CORAL,PINK,.61) if i<2 else _mix(face,PINK,.56),
               rot=(.19,.0,-s*.29),n=16)
        # A short arch is visible over each eye even in a profile view.
        m.feather((s*.042,-.034,.029),(s*.053,-.02,.044),
                  (s*.056,.001,.033),Z,.0039,.0042,
                  (.469,.162,.032) if i!=1 else (.45,.218,.102),point=.112)
    _comb(m,i)
    # The solver in poultry._play expects this exact beak tip. Thicken the
    # root and the nostrils, leaving the reach of both birds unchanged.
    m.sweep([(0,-.032,.001,.021,.012),(0,-.049,.0,.029,.019),
             (0,-.068,-.004,.026,.015),(0,-.081,-.011,.017,.01),
             (0,-.088,-.018,.009,.006),(0,-.091,-.026,.00028,.00028)],
            lambda p,t,a:_mix((1.,.612,.047),(.961,.295,.026),t),n=22,mat='喙')
    for s in (-1,1):
        m.oval((s*.022,-.066,.004),(.003,.006,.0039),(.333,.088,.017),
               rot=(.23,.184,-s*.32),n=10)
    m.oval((0,-.058,-.016),(.024,.021,.006),(.367,.065,.014),
           rot=(.183,.0,.0),n=16)


def _bird_eyes(m):
    for s in (-1,1):
        _eye(m,s,(s*.0592,-.0234,.009),(s*.865,-.494,.01),.0194,.0218,True)


def _wattle(m,i):
    male = i<2
    for s in (-1,1):
        m.feather((s*.011,-.006,.013),(s*.021,-.011,-.035),
                  (s*.021,-.001,-.066 if male else -.046),
                  X,.0155 if male else .013,.022 if male else .017,
                  _tone(RED,1.061+.06*s),point=-.505,n=12,rows=16)


def _bill(m):
    m.sweep([(0,-.027,-.009,.011,.005),(0,-.047,-.016,.024,.011),
             (0,-.067,-.019,.021,.007),(0,-.077,-.021,.013,.005),
             (0,-.084,-.022,.001,.001)],HONEY,n=18,mat='喙')


def _wing(m,i,s,hand):
    body,copper,hackle,ink = _BIRDS[i]
    if hand:
        # The wrist joint is local x=0. Primaries fan behind it when open.
        for j in range(7):
            t = j/6.
            x = s*(.206-.162*t**1.72+.013*sin(5.*t))
            end = (x,-.027+.193*t,-.021-.025*t)
            c = _mix(ink,copper,.091+.189*t)
            m.feather((-.027*s,-.033+.081*t,.0),
                      (.64*x,-.059+.217*t,.002-.028*t),end,
                      _unit(Y-X*(s*.625*t)),.029+.008*t,.015,c,
                      n=10,rows=13,point=.039)
        for j in range(5):
            t = j/4
            m.feather((-.037*s,-.031+.076*t,-.003),
                      (.044*s,-.003+.112*t,-.041),
                      (s*(.106-.074*t),.015+.129*t,-.038),
                      Y,.029,.013,_mix(ink,copper,.325+.217*t),point=-.137)
    else:
        m.oval((s*.071,.023,-.004),(.123,.106,.046),copper,n=24)
        for j in range(6):
            t = j/5.
            x = s*(.153*t-.018)
            tip = (x+s*(.091*t+.004),.146+.025*sin(pi*t)-.008*t,-.038)
            m.feather((x,-.026,.008),(x+.058*s*t,.085,-.029),tip,
                      X,.035,.017,_tone(ink,.851+.512*t),point=-.171)
        for j in range(5):
            t = j/4.
            x = s*(.147*t-.008)
            m.feather((x,-.026,-.025),(x+.031*s,.059,-.072),
                      (x+s*.046,.098+.035*sin(pi*t),-.046),X,
                      .031,.016,_mix(copper,hackle,.228+.085*cos(j)),point=-.173)
        m.oval((s*.057,.009,-.039),(.091,.067,.026),copper,n=18)


def _tail(m,i):
    body,saddle,hackle,ink = _BIRDS[i]
    if i<2:
        # Paired sickles. Their broad side is perpendicular to the spine
        # even around the return curl, without a painted or alpha-cut edge.
        for s in (-1,1):
            for j in range(5):
                t = j/4.
                x = s*(.014+.073*t)
                base = (x*.42,.082,.071)
                bend = (x*.904,.226+.029*t,.451-.178*t)
                end = (x*1.147,.39-.117*t,-.039+.124*t)
                c = _mix(ink,(.032,.294,.296),.16+.156*cos(4*t+i))
                m.feather(base,bend,end,X,.022,.037,c,point=.338,n=12,rows=23)
            for j in range(4):
                x=s*(.037+.014*j)
                m.feather((x*.519,.048,.088),(x,.159,.215-.03*j),
                          (x*1.471,.232-.008*j,.084-.02*j),X,.021,.039,
                          _tone(saddle,1.116-.132*j),point=.224)
    else:
        for j in range(7):
            v = j/3-1.
            x = v*.083
            m.feather((x*.33,.092,.065),(x*.844,.202,.183),
                      (x,.301-.041*v*v,.247-.099*v*v),X,
                      .026,.031,_tone(ink,1.033+.184*cos(j)),point=-.096)
        for j in (-1,1):
            m.feather((j*.029,.076,.092),(j*.091,.171,.181),
                      (j*.081,.232,.106),X,.027,.026,saddle)


def _drumstick(m,i,upper):
    if upper:
        m.sweep([(0,0,-.011,.034,.038),(0,0,.026,.055,.056),
                 (0,0,.064,.045,.044),(0,0,.093,.027,.03),
                 (0,0,poultry.SHANK[0],.013,.014)],_BIRDS[i][0],n=16)
        m.oval((0,0,poultry.SHANK[0]),(.016,.017,.016),HONEY,n=12)
    else:
        m.sweep([(0,0,-.008,.013,.014),(0,0,.039,.013,.014),
                 (0,0,.092,.011,.012),(0,0,poultry.SHANK[1],.014,.016)],
                HONEY,n=14)


def _talons(m,s):
    m.oval((0,0,poultry.TOE),(.019,.023,.012),HONEY,n=16)
    for j in (-1,0,1,2):
        x,y = (-.008*s,.034) if j==2 else (j*.034,-.069+.017*abs(j))
        m.sweep([(0,0,.012,.009,.009),(x*.36,y*.36,.01,.009,.009),
                 (.83*x,.83*y,.009,.008,.008),(x,y,.008,.007,.007),
                 (x*1.11,y*1.11,.006,.002,.003)],HONEY,n=10,step=2)


def _bird(i):
    """Same part order, parents, scale and pivots as poultry._build."""
    name = ('雄鸡 · 赤羽','雄鸡 · 银颈','母鸡 · 麻黄','母鸡 · 米白','母鸡 · 褐羽')[i]
    root = _empty(name,O)
    root.rotation_mode = 'QUATERNION'
    root.scale = ((1.,.947,.92,.876,.986)[i],)*3
    def model(label,fn,*args,parent=None):
        m = _Model()
        fn(m,*args)
        ob = _part(parent or root,name+' · '+label,m,O)
        ob.rotation_mode = 'QUATERNION'
        return ob
    body = model('躯干',_breast,i)
    tail = model('尾羽',_tail,i)
    neck = model('颈羽',_neck,i,.219 if i<2 else .169)
    head = model('头冠',_bird_head,i)
    eyes = model('眼珠',_bird_eyes,parent=head)
    wattles = model('肉垂',_wattle,i,parent=head)
    wattles.location = (0,-.022,-.017)
    jaw = model('下喙',_bill,parent=head)
    wings,legs = [],[]
    for s,side in ((-1,'左'),(1,'右')):
        wings.append((model(side+'肩翼',_wing,i,s,False),model(side+'飞羽',_wing,i,s,True)))
        legs.append((model(side+'胫',_drumstick,i,True),model(side+'跗',_drumstick,i,False),
                     model(side+'足',_talons,s)))
    return root,body,tail,neck,head,eyes,wattles,jaw,wings,legs


class _VillageDog(canines.Dog):
    """The original joint offsets and solver with a freshly sculpted coat."""
    def torso(self):
        self.tawny = (.521,.183,.053) if self.dark else (.847,.364,.084)
        self.sable = (.089,.057,.064) if self.dark else (.457,.141,.032)
        self.beige = (.884,.472,.144) if self.dark else (.961,.612,.203)
        self.cream = (.986,.794,.522) if self.dark else (.997,.894,.699)
        m = _Model()
        def saddle(p,t,a):
            _,y,z = p.transpose(2,0,1)
            edge = z-.362+.027*np.cos(10.*y)
            color = _mix(self.tawny,self.sable if self.dark else _tone(self.tawny,.808),
                         _ease((edge+.022)/.056))
            return _mix(color,self.cream,_ease((.332-z+.019*np.cos(10.*y))/.046))
        m.sweep([(0,.396,.421,.014,.022),(0,.372,.421,.077,.082),
                 (0,.301,.422,.124,.123),(0,.23,.416,.127,.132),
                 (0,.117,.409,.112,.118),(0,.019,.409,.117,.138),
                 (0,-.076,.407,.131,.161),(0,-.164,.412,.129,.168),
                 (0,-.228,.421,.108,.136),(0,-.28,.428,.056,.089),
                 (0,-.304,.439,.01,.016)],saddle,n=32,step=4)
        self.body = self.part(self.root,'腰背与胸廓',m,canines.PELVIS)
        m = _Model()
        def bib(p,t,a):
            width = .41+.247*np.sin(t*pi)
            inset = _ease((-np.sin(a)-(1.-width))/.22)
            back = self.sable if self.dark else self.tawny
            base = _mix(back,self.tawny,_ease((-np.sin(a)+.073)/.531))
            return _mix(base,self.cream,inset)
        m.sweep([(0,-.128,.413,.069,.072),(0,-.191,.444,.113,.144),
                 (0,-.235,.489,.117,.148),(0,-.272,.539,.109,.13),
                 (0,-.308,.593,.106,.101),(0,-.344,.639,.078,.074),
                 (0,-.367,.665,.043,.043)],bib,n=36,step=5)
        for j in (-1,0,1):
            m.feather((j*.054,-.326,.545),(j*.072,-.331,.432),
                      (j*.048,-.256,.328+.039*abs(j)),X,.047,.026,self.cream,
                      point=.139,n=12,rows=15)
        self.neck = self.part(self.body,'颈鬃',m,canines.NECK,canines.PELVIS)

    def ear(self,s,side):
        pivot = (.055*s,-.322,.68)
        m = _Model()
        # The left ear of the dark dog flops forward at the tip. The paired
        # ears pivot independently on the old listening and running channels.
        fold = self.dark and s<0
        outside = self.sable if self.dark else self.tawny
        rows = [(s*.055,-.32,.659,.051,.043),
                (s*.072,-.318,.713,.063,.042),
                (s*.096,-.32,.761,.051,.032)]
        if fold:
            rows.extend([(s*.111,-.344,.791,.042,.029),
                         (s*.129,-.383,.792,.035,.023),
                         (s*.138,-.415,.773,.022,.017),
                         (s*.139,-.421,.756,.006,.005)])
        else:
            rows.extend([(s*.114,-.319,.804,.035,.023),
                         (s*.127,-.319,.829,.022,.017),
                         (s*.134,-.321,.841,.011,.009),
                         (s*.135,-.321,.844,.005,.004)])
        def pigment(p,t,a):
            d = _mix(outside,_tone(self.sable,.678),_ease((t-.35)/.58))
            inside = _ease((-np.sin(a)-.571)/.216)*_ease((t-.14)/.117)*_ease((.815-t)/.155)
            return _mix(d,(.665,.244,.137) if self.dark else (.977,.394,.202),inside)
        m.sweep(rows,pigment,n=28,step=4)
        if not fold:
            m.feather((s*.125,-.331,.817),(s*.104,-.359,.744),
                      (s*.072,-.355,.693),X,.031,.008,
                      (.814,.295,.173) if self.dark else (.994,.479,.26),point=-.152)
        return self.part(self.head,side+'耳',m,pivot,canines.NAPE)

    def muzzle(self):
        m = _Model()
        def mask(p,t,a):
            x,y,z = p.transpose(2,0,1)
            field = self.sable if self.dark else self.tawny
            stripe = _ease((.029-np.abs(x)-.44*(z-.641))/.013)*_ease((-.426-y)/.022)
            jaw = _ease((.614-z+.012*np.sin(38.*np.abs(x)))/.032)
            side = _ease((np.abs(x)-.052)/.039)*_ease((.714-z)/.052)
            color = _mix(field,self.tawny,side)
            return _mix(color,self.cream,np.maximum(stripe,jaw))
        m.oval((0,-.35,.635),(.133,.118,.125),mask,n=44)
        for s in (-1,1):
            # Short swept cheek tufts and a cream bib give both dogs a soft
            # silhouette. No guard-hair cards, alpha maps or remeshing.
            m.feather((s*.105,-.39,.623),(s*.14,-.347,.631),
                      (s*.148,-.297,.603),Z,.032,.019,
                      self.tawny if self.dark else self.beige,n=12)
            m.feather((s*.076,-.416,.593),(s*.139,-.364,.592),
                      (s*.127,-.275,.555),Z,.039,.023,self.cream,n=12)
            m.oval((s*.078,-.413,.604),(.041,.039,.04),self.cream,n=20)
            # A little toasted marking above each brow and a thinner accent.
            m.feather((s*.031,-.447,.678),(s*.066,-.456,.706),
                      (s*.09,-.415,.68),Z,.009,.011,
                      self.beige if self.dark else self.sable,n=11)
        self.head = self.part(self.neck,'额颊与吻',m,canines.NAPE,canines.NECK)

        m = _Model()
        m.sweep([(0,-.36,.607,.067,.041),(0,-.423,.609,.077,.047),
                 (0,-.467,.601,.071,.043),(0,-.511,.597,.061,.036),
                 (0,-.531,.595,.044,.031),(0,-.545,.592,.01,.009)],
                self.cream,n=24)
        for s in (-1,1):
            m.oval((s*.031,-.503,.587),(.036,.042,.029),self.cream,n=22)
            m.oval((s*.054,-.459,.589),(.03,.047,.028),self.cream,n=18)
            for j,(x,y,z) in enumerate(((.057,-.531,.591),(.066,-.51,.58),(.062,-.52,.6))):
                m.oval((s*x,y,z),(.0033,.0031,.0034),self.sable,n=9)
            # The smile line rolls into the cheek instead of crossing the
            # lower jaw. The dark throat stays hidden behind it at rest.
            m.sweep([(s*.052,-.494,.559,.001,.002),(s*.068,-.462,.565,.004,.004),
                     (s*.075,-.436,.58,.004,.004),(s*.079,-.434,.589,.001,.002)],
                     COCOA,axis=X,n=9)
        m.oval((0,-.476,.563),(.055,.061,.012),COCOA,n=22)
        nose = (.032,.015,.014)
        m.sweep([(0,-.548,.586,.006,.007),(0,-.548,.592,.024,.018),
                 (0,-.543,.607,.037,.026),(0,-.538,.623,.038,.024),
                 (0,-.534,.631,.028,.016),(0,-.533,.634,.009,.008)],
                nose,n=26,mat='湿润')
        for s in (-1,1):
            m.oval((s*.021,-.561,.605),(.007,.005,.005),BLACK,n=12)
        m.oval((-.009,-.553,.627),(.011,.002,.0038),(.273,.182,.127),
               rot=(-.45,.0,-.18),n=12,mat='湿润')
        self.part(self.head,'鼻镜与触须',m,canines.NAPE,canines.NAPE)
        m = _Model()
        def lower(p,t,a):
            return _mix(self.cream,COCOA,_ease((np.sin(a)-.09)/.49))
        m.sweep([(0,-.358,.568,.037,.042),(0,-.396,.556,.061,.037),
                 (0,-.426,.549,.057,.024),(0,-.468,.546,.052,.021),
                 (0,-.497,.547,.048,.018),(0,-.523,.549,.037,.015),
                 (0,-.538,.551,.011,.006)],lower,n=24)
        m.oval((0,-.478,.56),(.041,.052,.009),(.454,.046,.039),n=16,mat='嫩红')
        self.jaw = self.part(self.head,'颌',m,canines.CHIN,canines.NAPE)
        m = _Model()
        def rose(p,t,a):
            groove = _ease((.0036-np.abs(p[:,:,0]-.006*t))/.0035)*_ease((.9-t)/.235)
            return _mix((.996,.158,.213),(.521,.044,.051),groove*.606)
        m.sweep([(0,-.487,.564,.024,.005),(0,-.521,.565,.029,.008),
                 (.003,-.551,.561,.032,.009),(.005,-.568,.55,.03,.009),
                 (.005,-.578,.533,.025,.007),(.006,-.581,.524,.015,.005),
                 (.006,-.582,.52,.005,.003)],rose,n=20,mat='嫩红')
        self.tongue = self.part(self.jaw,'舌',m,(0,-.49,.562),canines.CHIN)
        self.eyes,self.ears = {},{}
        for s,side in ((-1,'左'),(1,'右')):
            m = _Model()
            anchor = (s*canines.EYE_X,canines.EYE_Y,canines.EYE_Z)
            _eye(m,s,(s*.062,-.454,canines.EYE_Z),(s*.475,-.883,.01),.029,.033)
            self.eyes[s] = self.part(self.head,side+'瞳',m,anchor,canines.NAPE)
            self.ears[s] = self.ear(s,side)

    def tail(self):
        if self.dark:
            rows = [(0,.307,.465,.037,.042),(-.009,.396,.501,.049,.049),
                    (-.015,.459,.582,.056,.06),(-.036,.475,.67,.062,.065),
                    (-.046,.451,.729,.057,.054),(-.047,.407,.772,.041,.037),
                    (-.04,.376,.788,.024,.022),(-.038,.362,.791,.006,.006)]
        else:
            rows = [(0,.311,.457,.038,.045),(0,.388,.504,.052,.048),
                    (.012,.444,.601,.061,.065),(.033,.424,.682,.064,.067),
                    (.057,.343,.719,.058,.066),(.075,.261,.693,.051,.05),
                    (.077,.2,.628,.039,.045),(.074,.178,.578,.021,.024),
                    (.073,.174,.562,.006,.006)]
        m = _Model()
        def brush(p,t,a):
            base = self.sable if self.dark else self.tawny
            return _mix(base,self.cream,_ease((t-.617+.065*np.cos(a*3))/.146))
        m.sweep(rows,brush,n=22,step=4)
        self.brush = self.part(self.body,'白梢尾' if self.dark else '卷尾',m,
                               canines.BRUSH,canines.PELVIS)

    def leg(self,s,front):
        side = ('左' if s<0 else '右')+('前' if front else '后')
        def link(label,rows,coat):
            m = _Model()
            m.sweep([(0,0,-z,rx,ry) for z,rx,ry in rows],coat,n=18)
            ob = self.part(self.root,side+label,m)
            ob.rotation_mode = 'QUATERNION'
            return ob
        fur = self.sable if self.dark else self.tawny
        upper = link('臂' if front else '股',
                     [(-.088,.016,.028),(-.049,.051,.063),(.021,.067,.085),
                      (.094,.059,.067),(.151,.052,.052),(.183,.026,.033)] if front else
                     [(-.096,.016,.026),(-.054,.058,.074),(.032,.076,.106),
                      (.089,.071,.092),(.141,.057,.077),(.183,.029,.031)],
                     lambda p,t,a:_mix(fur,self.tawny,_ease((t-.273)*2.147)))
        heel = _mix(self.beige,self.cream,.32+front*.128)
        toe = _mix(self.beige,self.cream,.71+front*.181)
        fore = link('小臂' if front else '胫',
                    [(-.031,.025,.029),(.006,.048,.051),(.065,.042,.046),
                     (.127,.031,.032),(.157,.034,.036),(.184,.012,.015)],
                    lambda p,t,a:_mix(self.tawny,heel,_ease((t-.348)*2.037)))
        lower = link('掌' if front else '跖',
                     [(-.027,.019,.022),(.005,.032,.033),(.063,.03,.031),
                      (.141,.035,.032),(.172,.021,.018)],
                     lambda p,t,a:_mix(heel,toe,_ease((t-.096)*1.87)))
        m = _Model()
        m.oval((0,-.012,.034),(.043,.052,.034),toe,n=20)
        m.oval((0,-.017,.011),(.037,.045,.011),(.147,.062,.036),n=14)
        for k in (-1.5,-.5,.5,1.5):
            m.oval((k*.019,-.053+.006*abs(k),.021),(.014,.023,.02),
                   _tone(toe,1.-.044*abs(k)),n=12)
        return upper,fore,lower,self.part(self.root,side+'爪',m)


def install():
    """Apply only to the optional edition before story.actors runs."""
    poultry._build = _bird
    canines.Dog = _VillageDog

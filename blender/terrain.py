"""武陵溪与桃源盆地。All distances in metres, +Y upstream, Z up."""
from pathlib import Path
from math import sin, cos, tau, exp, sqrt, pi
from random import Random
import bpy
from mathutils import Vector, noise

LIB = Path(__file__).resolve().parents[1] / 'assets-src' / 'polyhaven'
R = Random(4312)
rand = R.uniform
pick = R.choice
scans = {}
def mesh(name, verts, faces, mat, smooth=True, ids=None):
    m = bpy.data.meshes.new(name)
    m.from_pydata(verts, [], faces)
    m.update()
    for s in mat if isinstance(mat, list) else [mat]:
        m.materials.append(s)
    if smooth:
        m.polygons.foreach_set('use_smooth', [True] * len(faces))
    if ids is not None:
        m.polygons.foreach_set('material_index', ids)
    return place(name, m, (0, 0, 0))

def place(name, data, loc, scale=1, yaw=0):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler.z = yaw
    o.scale = scale if isinstance(scale, tuple) else (scale,) * 3
    return o

def grid(name, nx, ny, fn, mat):
    vs = [fn(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]
    fs = [(k,k+1,k+nx+2,k+nx+1) for k in range(len(vs)-nx-1) if k%(nx+1)<nx]
    return mesh(name, vs, fs, mat)

def scan(key, loc, scale=1, yaw=None):
    if key not in scans:
        bpy.ops.import_scene.gltf(filepath=str(LIB/key/(key+'.gltf')),import_pack_images=False)
        objs=sorted(bpy.context.selected_objects,key=lambda o:o.name)
        scans[key]=[o.data for o in objs]
        for o in objs:
            bpy.data.objects.remove(o,do_unlink=True)
    return place(key, pick(scans[key]), loc, scale, rand(0,tau) if yaw is None else yaw)

def material(name, color, rough=.68):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*color,1)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=rough
    return m

def node(m, kind, x, y=0, **args):
    n=m.node_tree.nodes.new('ShaderNode'+kind)
    n.location=(x,y)
    for k,v in args.items():
        n.inputs[k.replace('_',' ')].default_value=v
    return n

def link(m,a,b,out=0,inp=0):
    m.node_tree.links.new(a.outputs[out],b.inputs[inp])
    return b

def ramp(m,n,points,x,y=0):
    r=link(m,n,node(m,'ValToRGB',x,y))
    col=r.color_ramp
    col.elements.remove(col.elements[1])
    for i,(p,c) in enumerate(points):
        e=col.elements.new(p) if i else col.elements[0]
        e.position=p
        e.color=(*c,1)
    return r

def soil(key, size, tint=(1,1,1), b=.25):
    m=material('土石 • '+key, (.35,.28,.17))
    coord=node(m,'TexCoord',-1200)
    mapping=node(m,'VectorMath',-980)
    mapping.operation='SCALE'
    mapping.inputs['Scale'].default_value=1/size
    link(m,coord,mapping,'Object')
    im=link(m,mapping,node(m,'TexImage',-770))
    im.image=bpy.data.images.load(str(next((LIB/key).glob('*diff*jpg'))),check_existing=True)
    im.projection='BOX'
    im.projection_blend=.3
    mul=node(m,'MixRGB',-420)
    mul.blend_type='MULTIPLY'
    mul.inputs[0].default_value=1
    mul.inputs[2].default_value=(*tint,1)
    shader=m.node_tree.nodes.get('Principled BSDF')
    link(m,im,mul,0,1)
    link(m,mul,shader)
    bump=node(m,'Bump',-230,-250,Strength=b,Distance=.045*size)
    link(m,im,bump,0,'Height')
    link(m,bump,shader,0,'Normal')
    return m

def stream():
    m=material('清溪 • 天光与细浪',(.033,.142,.129),.087)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['IOR'].default_value=1.34
    bs.inputs['Transmission Weight'].default_value=.36
    bs.inputs['Coat Weight'].default_value=.34
    bs.inputs['Coat Roughness'].default_value=.072
    coord=node(m,'TexCoord',-1180)
    mapping=node(m,'VectorMath',-990)
    mapping.operation='MULTIPLY'
    mapping.inputs[1].default_value=(1.1,3.8,1)
    link(m,coord,mapping,'Object')
    n=link(m,mapping,node(m,'TexNoise',-760,Scale=2.1,Detail=2.8,Roughness=.55))
    n.noise_dimensions='4D'
    n.inputs['W'].driver_add('default_value').driver.expression='frame * 0.004'
    bump=node(m,'Bump',-280,-150,Strength=.32,Distance=.019)
    link(m,n,bump,0,'Height')
    link(m,bump,bs,0,'Normal')
    return m

def hill_mat():
    m=material('远岫 • 林壑',(.11,.19,.09))
    bs=m.node_tree.nodes.get('Principled BSDF')
    co=node(m,'TexCoord',-1220)
    n=link(m,co,node(m,'TexNoise',-930,Scale=.084,Detail=8,Roughness=.68),'Object')
    rr=ramp(m,n,[(.27,(.017,.05,.032)),(.5,(.043,.107,.063)),(.66,(.15,.21,.087)),(.72,(.32,.35,.22))],-690)
    link(m,rr,bs)
    n2=link(m,co,node(m,'TexNoise',-880,-400,Scale=.68,Detail=5),'Object')
    bump=node(m,'Bump',-260,-210,Strength=.74,Distance=1.56)
    link(m,n2,bump,0,'Height')
    link(m,bump,bs,0,'Normal')
    return m

def fb(x,y,z=0):
    return noise.fractal((x,y,z),.82,2.08,4,noise_basis='PERLIN_NEW')
def creek(y):
    return 4.1*sin(.079*y)+.9*sin(.155*y)
def width(y):
    return 5.22+.55*sin(.15*y)+.57*cos(.34*y)+max(0,-y-22)*.09
def shore(x,y):
    d=abs(x-creek(y))-width(y)
    z=.05+.23*min(d,2)+.1*d+.066*max(0,d-4)**1.52+.035*max(-4,d)*sin(.82*x+.37*y)
    return max(-1.3,z+.37*fb(x*.27,y*.27)+.084*fb(x*1.45,y*1.45))
def rim(y):
    return .13*sin(.55*y)-.28
def path_z(y):
    return .34+min(1,max(0,(y-42)/20))*3.66

def mountains():
    import landscape
    landscape.hills()
    # Keep the downstream random sequence stable when changing ridge geology.
    for i in range(110):
        a=rand(0,tau)
        if 132+sin(a)*80<75 or cos(a)*82< -70:continue
        for _ in range(3): R.random()
        R.randrange(1)

def grove(grass,count,dx,dy,height,flower=False):
    """Curving blades grouped into instanced patches."""
    vs=[];fs=[];ids=[]
    for _ in range(count):
        x,y=rand(-dx,dx),rand(-dy,dy)
        h=rand(.4,1.25)*height
        w=rand(.023,.067)*h
        a=rand(0,tau)
        u,v=cos(a)*w,sin(a)*w
        k=len(vs)
        lean=rand(.13,.87)*h
        lx,ly=sin(a)*lean+.11*h, -cos(a)*lean
        vs.extend([(x-u,y-v,-.02),(x+u,y+v,-.02),(x+u*.69+lx*.25,y+v*.69+ly*.25,h*.57),(x-u*.69+lx*.25,y-v*.69+ly*.25,h*.57),(x+lx,y+ly,h)])
        fs.extend([(k,k+1,k+2,k+3),(k+3,k+2,k+4)])
        ids.extend([R.randrange(4)]*2)
        if flower and R.random()<.09:
            # Even the small flowers at a distance have curved edges, a
            # shaded centre and a different tilt on each stalk.
            theta=x*21.1+y*35.6
            length=.019+.0046*sin(6.1*theta)
            tilt=.24+.21*cos(theta)
            for j in range(5):
                a=j*tau/5+theta
                angle=pi*.12*sin(a+theta)
                r=length*(1+.12*cos(theta+j*7.))
                u,v=r*cos(a),r*sin(a)
                m=len(vs)
                for r0,r1 in [(0.,0.),(.42,-.29),(.79,-.38),(1.,-.251),
                              (1.09,.031),(.955,.307),(.66,.422),(.43,.31),(.62,0.)]:
                    sx,sy=u*r0-v*r1,v*r0+u*r1
                    sz=r*(.34*r0-.146*r0*r0+.45*r1*r1)+tilt*(sx*cos(theta)+sy*sin(theta))
                    vs.append((x+lx+sx,y+ly+sy,h+sz))
                for l in range(8):
                    fs.append((m+l,m+(l+1)%8,m+8));ids.append(4)
    o=mesh('禾 • 母株',vs,fs,grass,False,ids)
    m=o.data
    bpy.data.objects.remove(o,do_unlink=True)
    return m

def grasses():
    return [material('春草',c) for c in [(.064,.14,.021),(.17,.289,.038),(.29,.409,.067),(.34,.44,.1),(.95,.65,.1)]]

def river(orchard):
    bank=soil('forest_ground_04',2.6,(.74,1,.52))
    gravel=soil('ganges_river_pebbles',1.68,(.69,.79,.68))
    water=stream()
    def fn(u,v):
        y=-135+v*186
        x=creek(y)+(u*2-1)*35
        return x,y,shore(x,y)
    obj=grid('武陵 • 溪滩',240,670,fn,bank)
    obj.data.materials.append(gravel)
    for f in obj.data.polygons:
        f.material_index=int(f.center.z<.165)
    grid('一溪春水',65,360,lambda u,v:(creek(v*179-135)+(2*u-1)*(width(v*179-135)+2.2),v*179-135,.003*sin(v*2391+3*sin(u*24))*sin(u*38+v*251)),water)
    grass=grasses()
    patches=[grove(grass,245,.45,.42,rand(.17,.34),True) for i in range(4)]
    for side in [-1,1]:
        for row in range(4):
            for j in range(32):
                y=-90+j*4.18+rand(-1.1,1.1)+row*.88
                x=creek(y)+side*(width(y)+rand(.35,2.2)+row*4.1)
                z=shore(x,y)
                if orchard:
                    if row==0 and -8<y<1 and side==-1: x-=2.2
                    if row==0 and 22<y<38 and side==1: x+=1.9
                    z=shore(x,y)
                    orchard.tree((x,y,max(.05,z-.16)),rand(0,tau),rand(.83,1.38) if y>-42 else rand(1,1.89),R.randrange(4),green=y<-41,near=row==0 and -19<y<19)
        for i in range(196):
            y=rand(-112,42)
            d=rand(-.59,2.3)
            x=creek(y)+side*(width(y)+d)
            z=shore(x,y)
            s=rand(.19,1.13)**1.26
            scan('rock_moss_set_01',(x,y,z-.09*s),(s,s,s*rand(.71,1.6)))
            if i%3==0:
                scan('rock_moss_set_02',(x+rand(-1,1),y-.7,max(-.13,z-.18)),s*.64)
        for i in range(1030):
            y=rand(-56,42)
            d=rand(.3,5.6)
            x=creek(y)+side*(width(y)+d)
            z=shore(x,y)
            if z<.03: continue
            if i%4==1:
                scan(pick(['fern_02','fern_02','shrub_03']),(x,y,z-.045),rand(.93,2.26))
            else:
                patch=place('芳草',pick(patches),(x,y,z-.063),rand(.78,1.52),rand(0,tau))
                normal=Vector((shore(x-.2,y)-shore(x+.2,y),shore(x,y-.2)-shore(x,y+.2),.4))
                patch.rotation_euler=normal.to_track_quat('Z','Y').to_euler()
                if (abs(x-6.61)<.94 and abs(y-1.51)<1.18) or (abs(x-8.52)<1.10 and abs(y-24.2)<.87):
                    # Nearby detail patches replace these distant prototypes.
                    bpy.data.objects.remove(patch,do_unlink=True)
        for i in range(24):
            y=rand(-98,37)
            x=creek(y)+side*rand(19,34)
            s=rand(.72,1.48)
            rand(.65,1.4); rand(-.4,.4); R.randrange(1)
    if orchard:
        for y in range(-39,41,4):
            orchard.petals((creek(y),y,.004),(9,4),136)
    for x,y in [(-6,-15),(9,11),(-3,31),(3,-23)]:
        scan('dead_tree_trunk',(x,y,shore(x,y)-.069),1.27)

    if orchard:
        # A low lateral branch growing from the west bank. Keep the twig in the
        # same grove for wide views and for the 89 mm macro insert.
        x=-7.27
        orchard.tree((x,-3.75,shore(x,-3.75)-.14),.4,.69,1,near=True)
        wood=orchard._Wood(Random(653))
        curve=[Vector(q) for q in [(x,-3.75,.26),(-7.1,-3.72,1.11),(-6.74,-3.63,1.42),(-6.1,-3.67,1.49),(-5.5,-3.87,1.62),(-4.81,-3.83,1.615)]]
        wood.stem(curve,[.13,.115,.077,.052,.031,.018],10)
        wood.build(bpy.context.scene.collection)
        return orchard.spray((-4,-4,1.89),0)

def cave():
    wall=soil('mossy_rock',2.8,(.8,.86,.72),.5)
    earth=soil('dry_river_pebbles',1.95,(.67,.69,.63))
    fine=bpy.context.scene.get('willow_landing',False)
    def shell(u,v):
        a=u*tau
        y=43+v*22
        x=cos(a)*(.75+.17*sin(10*v)+.35*(2*v-1)**6)
        z=sin(a)*(1.42+.18*cos(v*23))
        n=.29*fb(x*2+1,.79*y,z*1.9)+(.05 if fine else .08)*fb(8*x,7*y,z*8)
        return rim(y)+x*(1+n),y,path_z(y)+1.1+z*(1+n*.59)
    grid('才通人 • 裂隙',164 if fine else 82,255 if fine else 189,shell,wall)
    import landscape
    landscape.passage(shell,wall,fine)
    import spring
    def slope(u,v):
        x=(u-.5)*10
        y=39+v*30
        return x,y,spring.bank(x,y,path_z(y)+.086*fb(2*x,2*y)+min(0,(y-41)*.26))
    grid('石径',88,217,slope,earth)
    for side in [-1,1]:
        for k in range(32):
            y=rand(43.8,64.5)
            x=rim(y)+side*rand(.89,1.26)
            scan('rock_moss_set_01',(x,y,path_z(y)+rand(.04,1.94)),rand(.09,.21))
        for j in range(16):
            y=rand(39,44)
            x=side*rand(1.6,5.6)
            scan('fern_02',(x,y,.25+min(0,(y-41)*.26)),rand(1.3,2.5))
        for j in range(15):
            y=rand(41.3,43.3)
            x=rim(y)+side*rand(1.39,3.6)
            if side>0 and x<2.74:x+=1.66
            scan('rock_moss_set_01',(x,y,.29),rand(.39,.77))
            scan('fern_02',(x+rand(-.23,.23),y-.3,rand(.27,.74)),rand(1.01,1.84))
    for i in range(128):
        y=rand(40,65)
        x=pick([-1,1])*rand(.44,.79)+rim(y)
        scan('rock_07',(x,y,path_z(y)+min(0,(y-41)*.26)-.01),rand(.33,1.33))
    for i in range(11):
        y=rand(41,43)
        x=pick([-1,1])*rand(1.16,4)
        scan('root_cluster_01',(x,y,.26),rand(.17,.34))

def cliff_grove(orchard):
    import landscape
    landscape.escarpment(orchard)

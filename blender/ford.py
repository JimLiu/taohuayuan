"""美池 · 柳汀小榭。An open shelter and landing on a small earthen island.

surface and plantable take world x,y; the deck faces local -Y. Terrain and
plants share the analytical ground surface rather than camera-space offsets.
"""
from math import atan2, cos, exp, hypot, pi, sin, tau

CX, CY = -25.45, 97.8
WATER = -.13
YAW = .47
TREE = (-28.08,98.12)
DECK = .67
_C, _S = cos(YAW),sin(YAW)


def _smooth(x):
    t = max(0.,min(1.,x))
    return t*t*(3.-2.*t)


def _radius(x,y):
    u,v = (x-CX)/3.8,(y-CY)/2.3
    a = atan2(v,u)
    r = hypot(u,v)
    return r*(1.+.032*sin(3*a+.4)+.026*sin(5*a-.4)+.017*sin(9*a+.33))


def _local(x,y):
    dx,dy = x-CX-.45,y-CY
    return _C*dx+_S*dy,_C*dy-_S*dx


def _world(u,v,z):
    return CX+.45+_C*u-_S*v,CY+_S*u+_C*v,z


def surface(x,y):
    """Height of the earth in metres, excluding loose stones and the landing."""
    dx,dy = x-CX,y-CY
    r = _radius(x,y)
    hill = .185*exp(-((dx+2.45)**2*.84+(dy-.38)**2*1.28))
    ground = .383+hill-.491*_smooth((r-.48)/.533)-.91*max(0.,r-.965)
    return (ground+.031*sin(2.86*dx+.48*dy)*cos(2.51*dy-.3*dx)
            +.017*sin(4.93*dy-3.74*dx+.67)+.009*sin(9.85*dx+8.67*dy))


# Side tongues beside the old island. These are separate low shelves, so
# original spring plant anchors do not move with the added ground.
WINGS = ((-29.34,98.284,1.61,1.13,-.16),
         (-22.57,96.79,1.42,.904,-.397))


def _wing(x,y,index):
    a,b,w,d,theta = WINGS[index]
    dx,dy = x-a,y-b
    u = (dx*cos(theta)+dy*sin(theta))/w
    v = (dy*cos(theta)-dx*sin(theta))/d
    t = atan2(v,u)
    r = hypot(u,v)*(1.+.037*sin(3*t+.127)+.052*sin(5*t+1.07)+.024*cos(8*t+.3))
    ridge = .084*exp(-((u+(.19 if index else -.13))**2*6.+(v-.035)**2*4.92))
    z = .189+ridge-.325*_smooth((r-.389)/.657)
    z += .024*sin(4.11*dx+3.86*dy)+.022*cos(8.31*dx-5.6*dy)+.009*sin(19.85*dx+12.73*dy)
    z -= 1.43*_smooth((r-.976)/.316)
    if index:
        # Stay west of the fish crossing, including the submerged toe.
        z -= 1.35*_smooth((x+21.235)/.256)
    return z,r


def fringe(x,y):
    """Planting height on both side shelves, including the original bank."""
    z = surface(x,y)
    for index,(a,b,w,d,_) in enumerate(WINGS):
        if abs(x-a)<w*1.42 and abs(y-b)<(d+.24)*1.4:
            z = max(z,_wing(x,y,index)[0])
    return z


def plantable(x,y):
    """Plant between the waterline rocks, plinth and stone steps."""
    u,v = _local(x,y)
    if abs(u)<1.53 and abs(v)<1.27:
        return False
    if abs(u)<.918 and v<-.93:
        return False
    return _radius(x,y)<.936 and surface(x,y)>WATER+.04


# The bracket, landing and four slopes borrow a vocabulary from early pottery
# models, not the proportions of a surviving Eastern Jin building. Compare
# https://www.chnmuseum.cn/zp/zpml/kgfjp/202110/t20211028_251949.shtml
# Keep bpy out of the terrain query path: planting tools also run in Python.
_WEAR = '火候与磨痕'
_PALETTE = {
    # base multiplier, roughness, optional Poly Haven tile and box scale (m^-1)
    '苔石·浅滩': ((.97,1.09,.74),.82,'forest_ground_04',1/3.28),
    '苔石·土岸': ((.62,.70,.41),.91,'grass_path_2',.71),
    '苔石·水际': ((.93,.93,1.077),.79,'mossy_rock',.59),
    '旧石·白岩': ((1.45,1.476,1.49),.72,'mossy_rock',0),
    '苔石·苍岩': ((1.88,2.16,2.36),.81,'lichen_rock',.67),
    '旧石·踏面': ((1.36,1.36,1.467),.612,'mossy_rock',0),
    '旧石·阶砌': ((1.382,1.475,1.581),.671,'mossy_rock',0),
    '丹木': ((.807,.249,.17),.62,'brown_planks_09',0),
    '深丹木': ((.538,.19,.137),.63,'brown_planks_09',0),
    '杉木': ((.77,.70,.61),.77,'brown_planks_09',0),
    '栗木': ((1.42,1.09,.83),.72,'weathered_planks',0),
    '青瓦·筒': ((.074,.087,.107),.635),
    '灰瓦·仰': ((.063,.066,.072),.717),
    '瓦当·灰陶': ((.058,.059,.062),.723),
    '青瓦·脊': ((.092,.102,.116),.677),
    '灰瓦·衬': ((.054,.05,.046),.83),
}


def _material(key):
    import bpy
    import hamlet
    if key not in _PALETTE:
        return hamlet.material(key)
    name = '柳汀·'+key
    if mat:=bpy.data.materials.get(name):
        return mat
    rgb,rough,*src = _PALETTE[key]
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb,1.)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    bs = nodes.get('Principled BSDF')
    bs.location = (410,100)
    nodes.get('Material Output').location = (740,100)
    bs.inputs['Roughness'].default_value = rough
    tint = nodes.new('ShaderNodeMixRGB')
    tint.location = (140,270)
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1.
    tint.inputs[1].default_value = (*rgb,1)
    vc = nodes.new('ShaderNodeVertexColor')
    vc.layer_name = _WEAR
    vc.location = (-145,420)
    link(vc.outputs['Color'],tint.inputs[2])
    link(tint.outputs[0],bs.inputs['Base Color'])
    if src:
        tile,scale = src
        im = nodes.new('ShaderNodeTexImage')
        im.location = (-530,170)
        im.image = bpy.data.images.load(str(hamlet.ASSETS/tile/(tile+'_diff_1k.jpg')),check_existing=True)
        if scale:
            geo = nodes.new('ShaderNodeNewGeometry')
            geo.location = (-1110,0)
            mul = nodes.new('ShaderNodeVectorMath')
            mul.operation = 'SCALE'
            mul.inputs['Scale'].default_value = scale
            mul.location = (-855,0)
            link(geo.outputs['Position'],mul.inputs[0])
            link(mul.outputs[0],im.inputs['Vector'])
            im.projection = 'BOX'
            im.projection_blend = .31
        mul = nodes.new('ShaderNodeMixRGB')
        mul.location = (-132,160)
        mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1.
        mul.inputs[1].default_value = (*rgb,1)
        link(im.outputs['Color'],mul.inputs[2])
        link(mul.outputs[0],tint.inputs[1])
        height = im.outputs['Color']
        depth = .033 if scale else .0065
    else:
        coord = nodes.new('ShaderNodeTexCoord')
        coord.location = (-710,-205)
        grain = nodes.new('ShaderNodeTexNoise')
        grain.location = (-445,-205)
        grain.inputs['Scale'].default_value = 62.
        grain.inputs['Detail'].default_value = 5.
        link(coord.outputs['Object'],grain.inputs['Vector'])
        height = grain.outputs['Fac']
        speck = nodes.new('ShaderNodeMixRGB')
        speck.location = (-151,88)
        speck.blend_type = 'MULTIPLY'
        speck.inputs[0].default_value = .59
        speck.inputs[1].default_value = (*(v/.705 for v in rgb),1.)
        link(height,speck.inputs[2])
        link(speck.outputs[0],tint.inputs[1])
        depth = .0041
    bump = nodes.new('ShaderNodeBump')
    bump.location = (142,-87)
    bump.inputs['Strength'].default_value = .38
    bump.inputs['Distance'].default_value = depth
    link(height,bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return mat


def _mesh(p,name,local=True):
    import bpy, numpy as np
    me = bpy.data.meshes.new(name)
    me.from_pydata(p.verts,[],p.faces)
    for key in p.keys:
        me.materials.append(_material(key))
    me.polygons.foreach_set('material_index',p.slots)
    me.polygons.foreach_set('use_smooth',p.smooth)
    uv = np.array(p.uvs,dtype='f').reshape((-1,2))
    # The two plank photographs run along opposite axes.
    if '丹木' in p.keys or '杉木' in p.keys or '深丹木' in p.keys:
        slot = np.repeat(np.asarray(p.slots),[len(f) for f in p.faces])
        pick = np.isin(slot,[p.keys[k] for k in ('丹木','杉木','深丹木') if k in p.keys])
        uv[pick] = uv[pick,::-1]
    # Pick the lighter, mostly bare patches in the same mossy-rock photograph
    # on worn treads and exposed cut faces. Project from their dominant plane.
    pick = [p.keys[k] for k in ('旧石·白岩','旧石·阶砌') if k in p.keys]
    if pick:
        nfaces = len(me.polygons)
        normals = np.empty((nfaces,3),dtype='f')
        me.polygons.foreach_get('normal',normals.ravel())
        lens = [len(f) for f in p.faces]
        dominant = np.repeat(np.abs(normals).argmax(1),lens)
        mask = np.isin(np.repeat(p.slots,lens),pick)
        pts = np.asarray(p.verts,dtype='f')[np.fromiter((k for f in p.faces for k in f),dtype='i')]
        for axis,(i,j) in enumerate(((1,2),(0,2),(0,1))):
            visible = mask & (dominant==axis)
            if local:
                pts_uv = pts[visible][:,[i,j]]
                # Keep equal physical scale in both directions. The short
                # stair run traverses a pale vein in the middle of the image.
                origin = ((-1.61,.21),(0.,.21),(0.,-1.66))[axis]
                scale = .173 if axis==1 else .191
                uv[visible] = (.177,.641)+(pts_uv-origin)*scale
            else:
                origin = ((CY,.11),(CX,.11),(CX,CY))[axis]
                uv[visible] = (.204,.583)+(pts[visible][:,[i,j]]-origin)*.301
    me.uv_layers.new(name='木石纹理').data.foreach_set('uv',uv.ravel())
    attr = me.color_attributes.new(name=_WEAR,type='FLOAT_COLOR',domain='POINT')
    rgba = np.ones((len(me.vertices),4),dtype='f')
    if p.tints:
        rgba[list(p.tints),:3] = list(p.tints.values())
    attr.data.foreach_set('color',rgba.ravel())
    me.update()
    ob = bpy.data.objects.new(name,me)
    bpy.context.collection.objects.link(ob)
    if local:
        ob.location = (CX+.45,CY,0)
        ob.rotation_euler.z = YAW
    return ob


def _watermark(p,k,tone):
    z = p.verts[k][2]
    wet = _smooth((z-WATER-.027)/.138)
    p.dye(k,(tone*(.34+.66*wet),tone*(.36+.64*wet),tone*(.292+.708*wet)))


def _soil(p):
    # Shallow root mound, narrow cuts at the stair, submerged apron below.
    n = 108
    rays = []
    for i in range(n):
        a = tau*i/n
        x,y = 3.8*cos(a),2.3*sin(a)
        k = _radius(CX+x,CY+y)
        rays.append((x/k,y/k))
    prev = None
    apron = (1.067,1.127,1.204,1.306,1.401,1.479)
    for j in range(41+len(apron),-1,-1):
        r = .035+.024*j if j<42 else apron[j-42]
        ring = []
        for dx,dy in rays:
            x,y = CX+r*dx,CY+r*dy
            # Bury the open apron below even the deepest basin sample. The
            # exposed underwater lip blends into the surrounding silt texture.
            z = surface(x,y)-.927*_smooth((r-1.12)/.359)
            u,v = _local(x,y)
            offset = .225*_smooth((-v-1.18)/1.326)
            if v<-.98 and abs(u-offset)<.934:
                cut = .48+.476*(v+1.16)
                z -= max(0,z-cut)*_smooth((.934-abs(u-offset))/.17)
            # Turn the submerged apron down well short of the channels used
            # by both fish schools, keeping the visible bank unchanged.
            if x>-21.362:
                x = -20.981-.381/(1.+(x+21.362)/.381)
            if y<95.064:
                y = 94.788+.276/(1.+(95.064-y)/.276)
            ring.append((x,y,z))
        row = p.loop(ring)
        for k in row:
            x,y,z = p.verts[k]
            _watermark(p,k,.888+.168*sin(x*5.3+2.12*y)+.113*cos(y*7.32-x*4.4))
        if prev:
            if r>=1.018:
                for k in row:
                    t = _smooth((r-1.018)/.178)
                    p.dye(k,tuple(t+(1.-t)*v for v in p.tints[k]))
            p.join(prev,row,'苔石·浅滩' if r>=1.018 else '苔石·土岸',smooth=True)
        prev = row
    hub = p.loop([(CX,CY,surface(CX,CY))])[0]
    for i,k in enumerate(prev):
        p.face((k,prev[(i+1)%n],hub),'苔石·土岸',smooth=True)


def _shelves(p):
    """Low silt-covered side spurs. Return their toes into the original bed."""
    for index,(cx,cy,w,d,theta) in enumerate(WINGS):
        nx,ny = 63,49
        x0,x1 = cx-1.445*w,min(-20.975,cx+1.445*w)
        y0,y1 = max(94.769,cy-1.57*d),cy+1.575*d
        grid = {}
        for j in range(ny+1):
            y = y0+(y1-y0)*j/ny
            for i in range(nx+1):
                x = x0+(x1-x0)*i/nx
                z,r = _wing(x,y,index)
                if r>1.398:
                    continue
                k = p.loop([(x,y,z)])[0]
                grid[i,j] = k
                _watermark(p,k,.887+.185*sin(3.72*y+2.07*x)+.091*cos(14.36*x-6.96*y))
                if r>1.02:
                    t = _smooth((r-1.02)/.17)
                    p.dye(k,tuple(t+val*(1.-t) for val in p.tints[k]))
                if not i or not j:
                    continue
                cell = [grid.get(pos) for pos in ((i-1,j-1),(i,j-1),(i,j),(i-1,j))]
                ids = tuple(q for q in cell if q is not None)
                if len(ids)<3 or max(p.verts[q][2] for q in ids)<-1.274:
                    continue
                p.face(ids,'苔石·浅滩' if z<-.201 else '苔石·土岸',smooth=True)


def _headlands(p):
    """A strip of cross-bedded ledges with irregular openings at water level."""
    white,dark,wet = '旧石·白岩','苔石·苍岩','苔石·水际'
    ledges = [
        # West: a standing stone, a tilted slab and two lower broken toes.
        (-30.178,98.543,.012,.284,.206,.902,-.272,white),
        (-30.272,98.419,-.132,.303,.237,.676,-.238,wet),
        (-30.093,98.277,-.112,.446,.297,.514,.341,white),
        (-30.611,98.015,-.164,.537,.338,.49,.212,white),
        (-30.296,97.837,-.235,.656,.337,.548,.232,white),
        (-30.643,97.598,-.241,.408,.236,.333,.467,wet),
        (-31.049,98.164,-.375,.332,.311,.594,.211,white),
        (-30.888,98.692,-.283,.282,.246,.448,-.64,dark),
        (-30.201,99.001,-.31,.551,.33,.476,-.261,wet),
        (-29.818,97.532,-.253,.468,.301,.484,-.177,wet),
        (-29.211,99.146,-.246,.459,.356,.602,.303,white),
        (-29.203,97.321,-.292,.438,.336,.445,.218,dark),
        # East: low shelves turn away from the route of the breaching fish.
        (-21.921,96.387,-.167,.428,.318,.62,.347,white),
        (-21.734,96.102,-.188,.452,.253,.485,.263,white),
        (-21.686,95.882,-.261,.331,.244,.394,.44,wet),
        (-21.385,96.331,-.283,.283,.233,.458,.057,dark),
        (-21.477,96.638,-.343,.34,.193,.504,-.567,wet),
        (-22.392,95.952,-.246,.38,.221,.532,-.566,white),
        (-22.811,96.143,-.263,.475,.267,.433,-.682,wet),
        (-22.755,96.431,-.164,.332,.286,.571,-.645,dark),
        (-23.008,96.632,-.113,.343,.279,.515,-.396,white)]
    for j,ledge in enumerate(ledges):
        start = len(p.verts)
        _boulder(p,*ledge)
        if j==0:
            # Water has cut a narrow waist below the leaning cap. Offset a
            # single mineral seam instead of repeating the tree-side stack.
            x,y,z,*_ = ledge
            for k in range(start,len(p.verts)):
                a,b,h = p.verts[k]
                t = (h-z)/.9
                neck = .24*exp(-((t-.53)/.192)**2)
                a = x+(a-x)*(1.-neck)-.121*t-.164*t*t
                b = y+(b-y)*(1.-neck)+.095*t
                p.verts[k] = a,b,h+.104*t+.195*(a-x)
    rand = p.rand.uniform
    for index,(cx,cy,w,d,theta) in enumerate(WINGS):
        for j in range(64):
            a = rand(1.26,5.123) if index==0 else rand(-2.305,.416)
            r = rand(.886,1.14)
            u,v = w*r*cos(a),d*r*sin(a)
            x = cx+u*cos(theta)-v*sin(theta)
            y = cy+u*sin(theta)+v*cos(theta)
            z = _wing(x,y,index)[0]
            rx = rand(.079,.261)
            if z<-.312 or (x+rx*1.52>(-21.416 if y+rx*1.6>96.85 else -20.982)):
                continue
            h = rx*rand(.996,1.61)
            _boulder(p,x,y,z-.51*h,rx,rx*rand(.65,.9),h,a+1.28,p.rand.choice((white,wet,dark)))


def _boulder(p,x,y,bottom,rx,ry,h,rot,kind):
    # Fractured strata have related upper/lower outlines and tilted bedding.
    rand = p.rand.uniform
    start = len(p.verts)
    n = 12 if rx>.355 else 9 if rx>.16 else 7
    c,s = cos(rot),sin(rot)
    lean = rand(-.28,.24)
    lean_y = rand(-.18,.23)
    dip = rand(-.195,.18)
    tone = rand(.78,1.19)
    rays = []
    for i in range(n):
        a = tau*(i+rand(-.198,.198))/n
        b = rand(.82,1.104)
        f = lambda t: (1 if t>0 else -1)*abs(t)**.695
        rays.append((b*f(cos(a)),b*f(sin(a)),rand(-.14,.115)))
    prev = None
    profile = [(0.,.79),(.19,1.),(.58,.962),(.87,.844),(1.,.524)]
    if n==7:
        profile = [(0.,.855),(.37,1.),(.854,.816),(1.,.432)]
    elif h>.54:
        profile[2:2] = [(.393,.959),(.443,.90),(.488,.983)]
    for j,(t,r) in enumerate(profile):
        ring = []
        for u,v,q in rays:
            a = rx*(r*u+lean*t+rand(-.047,.047))
            b = ry*(r*v+lean_y*t+rand(-.043,.043))
            z = bottom+h*(t+q*(.486 if t>=.84 else .17)+rand(-.029,.029))+dip*a
            ring.append((x+c*a-s*b,y+s*a+c*b,z))
        row = p.loop(ring)
        for k in row:
            _watermark(p,k,tone*rand(.881,1.14)*(.64 if t==.443 else 1.))
        if prev:
            for i,k in enumerate(row):
                q = (i+1)%n
                p.face((prev[i],prev[q],k),kind,smooth=(j<2 or n==7))
                p.face((k,prev[q],row[q]),kind,smooth=(j<2 or n==7))
        prev = row
    center = p.loop([(x+c*rx*lean-s*ry*lean_y,y+s*rx*lean+c*ry*lean_y,bottom+h*1.041)])[0]
    _watermark(p,center,tone)
    for i,k in enumerate(row):
        p.face((k,row[(i+1)%n],center),kind)
    if x>-22.43 and y>94.:
        # Move an entire outcrop intact, never slice off a tetrahedral end.
        points = p.verts[start:]
        limit = -21.409 if max(q[1] for q in points)>96.85 else -20.984
        move = max(q[0] for q in points)-limit
        if move>0.:
            p.verts[start:] = [(a-move,b,z) for a,b,z in points]


def _shore(p):
    rand = p.rand.uniform
    # Broken ledges beside the tree, and one low outcrop flanking the steps.
    ledges = [
        (-3.04, .77,-.236,.48,.356,1.226,-.56,'旧石·白岩'),
        (-3.24, .82,-.34,.42,.308,.717,-.37,'苔石·水际'),
        (-3.33, .43,-.24,.59,.366,.592,.188,'旧石·白岩'),
        (-2.58,-.77,-.087,.739,.443,.598,.16,'旧石·白岩'),
        (-2.7,-1.19,-.31,.696,.335,.56,.261,'苔石·水际'),
        (-1.81,-1.47,-.252,.423,.28,.611,-.71,'苔石·苍岩'),
        (-.57,-1.607,-.293,.412,.433,.859,-.16,'旧石·白岩'),
        (-.467,-1.935,-.295,.357,.275,.583,.36,'旧石·白岩'),
        (2.315,-.84,-.213,.426,.412,.746,-.25,'苔石·水际'),
        (2.815,-.908,-.32,.551,.351,.606,.4,'旧石·白岩'),
        (2.803,.624,-.15,.605,.404,.561,-.7,'旧石·白岩'),
        (1.078,1.787,-.215,.474,.29,.621,.25,'苔石·苍岩')]
    for dx,dy,*params in ledges:
        _boulder(p,CX+dx,CY+dy,*params)
    for n in range(186):
        # Cluster instead of lining the entire perimeter in a regular ring.
        a = p.rand.choice([.26,.643,.83,1.5,1.93,2.8,3.37,3.85,4.03,4.556,5.69,5.9])+rand(-.29,.29)
        k = _radius(CX+3.8*cos(a),CY+2.3*sin(a))
        r = rand(.884,1.157)/k
        x,y = CX+3.8*r*cos(a),CY+2.3*r*sin(a)
        rx = rand(.061,.17) if n>60 else rand(.174,.39)
        ry = rx*rand(.53,.945)
        h = rx*rand(.879,1.62)
        u,v = _local(x,y)
        if (abs(u)<.791+rx and v<-.75) or hypot(x-TREE[0],y-TREE[1])<.243+rx:
            continue
        z = surface(x,y)-.535*h
        if z+h<WATER-.14:
            continue
        key = p.rand.choice(['苔石·水际','旧石·白岩','苔石·苍岩'])
        _boulder(p,x,y,z,rx,ry,h,a+1.58+rand(-.547,.547),key)


def _block(p,x,y,top,w,d,h,rot,wear=0.,key='旧石·阶砌',lane=0.):
    """A dressed but irregular block, dished in the middle of the tread."""
    rand = p.rand.uniform
    c,s = cos(rot),sin(rot)
    tone = rand(.79,1.08)
    pitch,roll = rand(-.013,.013),rand(-.017,.017)
    # More samples on the nose of the step than on its sheltered rear edge.
    outline = [(-.94,-.95),(-.85,-1),(-.61,-1),(-.38,-1),(-.14,-1),(.124,-1),
               (.336,-1),(.567,-1),(.869,-1),(.965,-.904),(1,-.664),(1,.47),
               (.945,.913),(.769,1),(.067,1),(-.876,.974),(-1,.646),(-1,-.48)]
    if wear==0:
        outline = [outline[i] for i in (0,1,8,9,10,11,12,13,15,16,17)]
    points = [(w/2*u+rand(-.02,.02)*w,d/2*v+rand(-.017,.017)*d) for u,v in outline]
    prev = None
    profile = ((.92,0.),(1.,.197),(.991,.823),(.93,1.))
    if wear:
        profile = ((.901,0.),(.986,.227),(1.,.79),(.994,.893),(.974,.965),(.93,1.))
    for r,t in profile:
        ring = []
        for a,b in points:
            u = a*r+rand(-.002,.002)
            v = b*r+rand(-.002,.002)
            walk = exp(-((u+lane)/.337)**2)*max(0.,.516-v/d)
            v += wear*walk*.936*t
            if wear:
                # A nick on the arris and slight irregularity from hand dressing.
                v += .006*sin(12.4*a+7.154*top+4.12*t)
                v += .018*exp(-((u-.32*w)/.083)**2)*max(.0,t-.53)*1.95
            z = top-h*(1-t)+pitch*u+roll*v-wear*walk*t+rand(-.005,.005)
            ring.append((x+c*u-s*v,y+s*u+c*v,z))
        row = p.loop(ring)
        for k in row:
            _watermark(p,k,tone*rand(.925,1.069)*(.88+.12*t))
        if prev:
            p.join(prev,row,key,smooth=(t==.197 or (wear>0 and t>.814)))
        else:
            p.face(row[::-1],key)
        prev = row
    if wear:
        # Explicit transverse seams keep rolling tread normals out of the risers.
        inner = p.loop([(x+c*u,y+s*u,top+pitch*u-wear*.54*exp(-((u+lane)/.337)**2)) for u in (-w*.39,0,w*.39)])
        for k in inner:
            _watermark(p,k,tone*1.079)
        a,b,c = inner
        for k in range(9):
            p.face((row[k],row[k+1],a if k<3 else b if k<6 else c),key, smooth=True)
        for k in range(9,13):
            p.face((c,row[k],row[k+1]),key,smooth=True)
        for k in range(15,18):
            p.face((a,row[k],row[(k+1)%18]),key,smooth=True)
        for f in ((a,row[3],b),(b,row[6],c),(b,c,row[13],row[14]),
                  (a,b,row[14],row[15])):
            p.face(f,key,smooth=True)
    else:
        p.face(row,key)


TREADS = ((-.013,-1.296,1.431,.024),(.033,-1.568,1.367,.052),
          (.099,-1.838,1.295,.124),(.161,-2.106,1.263,.171),
          (.211,-2.373,1.181,.129),(.232,-2.635,1.182,.097),
          (.246,-2.889,1.139,.071))


def _tread(p,i,origin,top,w,theta):
    # Two of the courses consist of a pair of staggered flat finds from the
    # bank. Follow a single walking depression across the joint on each.
    from mathutils import Vector
    x,y = origin
    c,s = cos(theta),sin(theta)
    rand = p.rand.uniform
    splits = {1:.239,3:-.227}
    edges = [-w*.5]+([splits[i]] if i in splits else [])+[w*.5]
    wear = rand(.018,.032)
    center = rand(-.096,.059)
    patches = ((.137,.607),(.535,.691),(.143,.627),(.274,.753),
               (.173,.631),(.55,.702),(.195,.644))
    u0,v0 = patches[i]
    # Equal-scale UVs chosen from the bare stone in the moss photograph.
    # The wet nose below it has more lichen and slightly darker exposure.
    for j,(a,b) in enumerate(zip(edges,edges[1:])):
        off = .5*(a+b)
        start = len(p.verts)
        sf,su = len(p.faces),len(p.uvs)
        _block(p,x+c*off,y+s*off+rand(-.012,.012),top+rand(-.006,.005),
               b-a+.014,.426,rand(.249,.283),theta+rand(-.017,.017),
               wear,'旧石·踏面',off-center)
        q = []
        for ids in p.faces[sf:]:
            vertices = [Vector(p.verts[k]) for k in ids]
            n = (vertices[1]-vertices[0]).cross(vertices[2]-vertices[0])
            for px,py,pz in vertices:
                dx,dy,dz = px-x,py-y,pz-top
                u,v = dx*c+dy*s,dy*c-dx*s
                if abs(n.z)<.651*n.length:
                    u,v = (u,dz) if abs(n.x*c+n.y*s)<.71*n.length else (v,dz)
                q.extend((u0+u*.161+j*.031,v0+v*.161-.032*j))
        p.uvs[su:] = q
        for k in range(start,len(p.verts)):
            px,py,pz = p.verts[k]
            d = abs((px-x)*c+(py-y)*s-center)
            t = exp(-(d/.426)**2)*_smooth((pz-top+.09)/.087)
            boost = (.815+.126*t,.818+.106*t,.911+.137*t)
            p.dye(k,tuple(a*b for a,b in zip(p.tints[k],boost)))


def _landing(p):
    rand = p.rand.uniform
    for i in range(3):
        # Course joints stagger, their foundation goes below the sloping soil.
        top = .57-.241*i
        z = .277 if i<2 else .482
        for side in (-1,1):
            for turn in (0,1):
                length = 2.927 if turn==0 else 1.889
                n = 5 if turn==0 else 3
                knots = [0]+[(k+rand(-.21,.21))*length/n for k in range(1,n)]+[length]
                for a,b in zip(knots,knots[1:]):
                    u,v = .5*(a+b-length),side*(1.069 if turn==0 else 1.302)
                    if turn:
                        u,v = v,u
                    _block(p,u,v,top,b-a+.039,.366,z,turn*pi/2+rand(-.021,.021))
    # Seven worn treads bend down toward the fishing cove. The two narrowest
    # stones, below pond level, remain visible through the water.
    for i,(x,y,w,angle) in enumerate(TREADS):
        z = DECK-.135*(i+1)
        _tread(p,i,(x,y),z,w,angle)
        for side in (-1,1):
            if i<5:
                a = side*(.5*w-rand(.04,.106))
                height = rand(.346,.429)
                _boulder(p,x+a*cos(angle),y+a*sin(angle)+.032,z-height-rand(.064,.129),
                         rand(.153,.207),rand(.212,.25),height,angle+rand(-.21,.31),
                         '苔石·水际')
    for sx in (-1,1):
        for sy in (-1,1):
            _block(p,sx*1.169,sy*.927,.726,.364,.36,.19,rand(-.02,.017))
            p.lathe((sx*1.169,sy*.927,.718),
                    [(.149,0.),(.157,.028),(.144,.047),(.129,.056),(.121,.081),(.108,.088)],
                    '旧石·阶砌',n=20)


def _frame(p):
    rand = p.rand.uniform
    for i in range(14):
        y = (i-6.5)*.166
        start = len(p.verts)
        p.box((0,y,.616+rand(-.0018,.002)),(2.833+rand(-.02,.02),.162,.108),'杉木',.005)
        p.stain(start,rand(.797,1.13))
    for s in (-1,1):
        p.box((0,s*1.156,.587),(2.897,.085,.116),'栗木')
        p.box((s*1.416,0,.587),(.084,2.358,.116),'栗木')
    for sx in (-1,1):
        for sy in (-1,1):
            x,y = 1.169*sx,.927*sy
            start = len(p.verts)
            p.rod((x,y,.794),(x-.024*sx,y-.017*sy,2.638),.103,'丹木',top=.092,n=20)
            for k in range(start,len(p.verts)):
                a,b,z = p.verts[k]
                p.dye(k,rand(.84,1.13)*(.694 if z<1 else 1.))
            # Foot socket and shoulder, simple square bearing and crossed arms.
            p.lathe((x,y,.806),[(.104,0),(.11,.012),(.109,.056),(.102,.067)],'深丹木',n=20)
            x,y = x-.024*sx,y-.017*sy
            p.box((x,y,2.541),(.228,.228,.096),'深丹木',.014)
            p.box((x,y,2.64),(.279,.279,.125),'丹木',.014)
            for u,v in ((sx,0),(0,sy)):
                def along(a,b,z,width,h,key):
                    p.beam((x+u*a,y+v*a,z),(x+u*b,y+v*b,z),width,h,key)
                along(-.306,.311,2.719,.155,.111,'深丹木')
                along(-.445,.4,2.807,.149,.103,'丹木')
                for q in (-.338,.328):
                    p.box((x+q*u,y+q*v,2.88),(.177,.177,.082),'栗木')
                p.rod((x+.082*u,y+.082*v,2.416),(x+.109*u,y+.109*v,2.416),.014,'栗木',n=8)
    for s in (-1,1):
        # Tie beams and purlins. Short tenon ends are visible past the columns.
        p.box((0,s*.913,2.438),(2.64,.132,.159),'深丹木')
        p.box((s*1.145,0,2.438),(.13,2.171,.162),'深丹木')
        p.box((0,s*.913,2.907),(2.954,.135,.159),'栗木')
        p.box((s*1.145,0,2.907),(.135,2.502,.152),'栗木')
        p.box((0,s*.913,2.364),(2.46,.14,.034),'丹木',.006)
        p.box((s*1.145,0,2.364),(.14,2.05,.034),'丹木',.006)
        for i in (-1,1):
            p.box((s*1.145,i*.502,2.651),(.101,.097,.424),'深丹木')
            p.box((s*.657,i*.913,2.651),(.093,.108,.424),'深丹木')
            p.beam((s*.919,i*.913,2.514),(s*.501,i*.913,2.838),.066,.073,'丹木')
            p.beam((s*1.145,i*.719,2.514),(s*1.145,i*.328,2.838),.066,.073,'丹木')
        p.box((s*.417,0,2.975),(.151,2.063,.159),'栗木')
        p.box((s*.417,0,3.307),(.139,.147,.629),'栗木')
        p.box((s*.417,0,3.534),(.279,.18,.124),'栗木')
    p.box((0,0,3.621),(1.09,.176,.134),'栗木')
    # Narrow waist rails with open rectangular and diagonal bays.
    def balustrade(x,y,dx,dy,length,count):
        def at(t,z):
            return x+dx*t,y+dy*t,z
        def rail(a,b,z,w,d,key):
            p.beam(at(a,z),at(b,z),w,d,key,bevel=.005)
        rail(0,length,.844,.069,.073,'深丹木')
        rail(0,length,1.223,.071,.052,'丹木')
        rail(0,length,1.379,.097,.075,'丹木')
        for j in range(count):
            a = j*length/count
            b = (j+1)*length/count
            if j:
                w = .068 if j%2==0 else .047
                if j%2:
                    p.box(at(a,1.096),(w,w,.524),'丹木',.005)
                else:
                    p.box(at(a,1.013),(w,w,.696),'丹木',.005)
            z,z2 = (.86,1.211) if j%2==0 else (1.211,.86)
            p.beam(at(a,z),at(b,z2),.035,.038,'深丹木',.004)
        for j in range(count):
            p.box(at((j+.5)*length/count,1.293),(.042,.042,.121),'栗木',.004)
    for s in (-1,1):
        balustrade(s*1.17,-.926,0,1,1.852,6)
        balustrade(s*.768,-.926,s,0,.403,1)
        p.box((s*.768,-.926,1.057),(.102,.102,.835),'深丹木')
        p.box((s*.768,-.926,1.482),(.121,.121,.05),'丹木')
    balustrade(-1.17,.926,1,0,2.34,8)
    # Plain back bench, leaving the entrance and through-view clear.
    for x in (-.669,.669):
        p.box((x,.656,.835),(.139,.256,.347),'栗木')
        p.box((x,.656,.989),(.147,.337,.064),'深丹木')
    p.box((0,.656,1.054),(1.917,.327,.082),'杉木')


_W, _D, _RIDGE = 1.925,1.666,.451
_AXES = ((1,0),(0,1),(-1,0),(0,-1))


def _roof_point(side,u,t,h=0.):
    """Same edge curve on adjoining hips, with only the corners kicked up."""
    i,j = _AXES[side]
    if side%2:
        a,b = _D*t*u,_RIDGE+(_W-_RIDGE)*t
    else:
        a,b = (_RIDGE+(_W-_RIDGE)*t)*u,_D*t
    up = .036*(1-t)**3*(1. if side%2 else u**4)
    up += .242*abs(t)**2.12*abs(u)**3.83
    z = 2.818+.885*(1.-t)*(.507+.493*(1.-t))+up
    return (i*a+j*b,j*a-i*b,z+h)


def _underlay(p,side):
    # Two layers: timber boarding and the dark bedding exposed under each course.
    w = _D if side%2 else _W
    cuts = 24
    for level,key in ((-.087,'栗木'),(-.005,'灰瓦·衬')):
        rows = []
        for k in range(11):
            t = max(.004 if side%2 else .0,.099*k)
            row = p.loop(_roof_point(side,(2.*j/cuts-1),t,level) for j in range(cuts+1))
            if rows:
                for j in range(cuts):
                    a,b = j*w/cuts,(j+1)*w/cuts
                    c,d = k*.105,(k+1)*.105
                    ids = (rows[-1][j],rows[-1][j+1],row[j+1],row[j])
                    uv = ((a,c),(b,c),(b,d),(a,d))
                    p.face(ids if level<-.02 else ids[::-1],key,uv,True)
            rows.append(row)
        if level<-.02:
            bottom = rows[-1]
        else:
            for j in range(cuts):
                p.face((bottom[j],bottom[j+1],row[j+1],row[j]),'灰瓦·衬')
    # Curve the timber fascia in short joined lengths. Rafter sections actually
    # meet the hip beams, rather than extending through the next roof surface.
    for j in range(18):
        a,b = j/9.-1,(j+1)/9.-1
        p.beam(_roof_point(side,a-.002,.964,-.088),_roof_point(side,b+.002,.964,-.088),
               .078,.105,'深丹木',.005)
    count = 13 if side%2 else 15
    for j in range(count):
        u = (2*j+1.)/count-1.
        start = _start(side,abs(u*w))
        def at(t):
            return _channel(side,u*w,t,-.121)
        for k in range(3):
            a,b = start+(.977-start)*k/3.,start+(.977-start)*(k+1)/3.
            p.rod(at(a),at(b),.048,'栗木',n=9,cap='杉木')
        if abs(u)<.77:
            p.rod(at(.976),at(.988),.043,'深丹木',n=9,cap='杉木')
    for j in range(6):
        p.beam(_roof_point(side,1.,j/6.,-.146),_roof_point(side,1.,(j+1)/6.,-.146),
               .126,.157,'深丹木',.007)


def _start(side,x):
    # Real pan widths only narrow slightly. Clip each run against the hip.
    a,b = (0.,_D) if side%2 else (_RIDGE,_W)
    return max(.005,(.885*x-a)/(b-a-.115*x))


def _channel(side,x,t,h):
    extent = _D*t if side%2 else _RIDGE+(_W-_RIDGE)*t
    u = x*(.885+.115*t)/extent
    return _roof_point(side,u,t,h)


def _round_end(p,center,axis,r,key):
    """Worn annular lip on an unglazed tile end. No modern painted emblems."""
    from mathutils import Vector
    import hamlet
    x,y,z = hamlet._basis(axis)
    center = Vector(center)
    dirs = [x*cos(tau*i/14)+y*sin(tau*i/14) for i in range(14)]
    prev = None
    for rad,h,tint in ((.94,-.28,.71),(1.,-.087,1.0),(.943,.026,1.21),(.776,.041,1.08),(.719,-.051,.73)):
        row = p.loop(center+z*(r*h)+d*(r*rad) for d in dirs)
        for i in row:
            p.dye(i,tint)
        if prev:
            p.join(prev,row,key,smooth=True)
        else:
            p.face(row[::-1],key)
        prev = row
    p.face(prev,key)
    # A shallow moulded clay boss in the larger hip ends, with a small ring
    # of shell-like depressions. Skip these tiny details on the eaves.
    if r>.076:
        for k in range(8):
            a = tau*k/8.
            d = x*cos(a)+y*sin(a)
            start = center+d*(r*.511)-z*(.065*r)
            p.rod(start,start+z*(r*.063),r*.083,key,top=r*.061,n=7)
        p.rod(center-z*(.065*r),center+z*(.026*r),r*.254,key,top=r*.169,n=12)


def _tiles(p,side):
    rand = p.rand.uniform
    n = 16 if side%2 else 19
    w = _D if side%2 else _W
    pitch = 2*w/n
    rows = 7
    # Drain channels and rounded covers are separate shells, laid eave up.
    for cover in (False,True):
        key = '青瓦·筒' if cover else '灰瓦·仰'
        for j in range(1 if cover else 0,n):
            x = -w+pitch*(j if cover else j+.5)
            start = _start(side,abs(x))
            r = pitch*rand(.216,.23) if cover else pitch*.501
            if cover:
                profile = [(r*sin(pi*(i/6.-.5)),.018+r*.88*cos(pi*(i/6.-.5))) for i in range(7)]
            else:
                profile = [(r*(i*.5-1),.007+.03*(i*.5-1)**2) for i in range(5)]
            sway = rand(-.005,.005)
            tone = rand(.829,1.149)
            if side==2 and j%5 in (0,1):
                tone *= .78
            for k in range(rows-1,-1,-1):
                a = max(start,k/rows-.009)
                b = (k+1)/rows+rand(.002,.008)
                if k==rows-1:
                    b += .014 if cover else .005
                if b-a<.021:
                    continue
                shade = tone*rand(.799,1.176)
                lichen = rand(.06,.249) if p.rand.random()<.188 else .0
                prev = None
                # Last short return is the shadow line on the lower cut edge.
                for s,h,color in ((0.,-.003,.78),(.73,.003,1.),(1.,.013,1.07),(1.,-.004,.621)):
                    t = a+(b-a)*s
                    row = []
                    for u,z in profile:
                        xx = x+u+sway*t
                        clip = max(0.,_start(side,abs(xx))-.021)
                        tt = max(t,clip+.125*(t-a))
                        row.append(_channel(side,xx,tt,z+h))
                    cur = p.loop(row)
                    for i,idx in enumerate(cur):
                        val = color*shade*(.89+.118*sin(pi*i/(len(cur)-1)))
                        px,py,pz = row[i]
                        val *= 1.+.112*sin(13.5*px+9.4*py+28.77*pz)*cos(31.*py-13.*px)
                        growth = lichen*(1.-s)
                        p.dye(idx,(val*(1+.26*growth),val*(1.+.78*growth),val*(1.-.395*growth)))
                    if prev:
                        for i in range(len(prev)-1):
                            p.face((prev[i],cur[i],cur[i+1],prev[i+1]),key,smooth=(h!=-.004))
                    prev = cur
                if k==rows-1 and cover:
                    i,jj = _AXES[side]
                    _round_end(p,_channel(side,x+sway*b,b+.003,.019),(jj,-i,-.074),r*1.141,'瓦当·灰陶')


def _ridges(p):
    from mathutils import Vector
    import hamlet
    # Each arris rises with the curved roof. Individual short ridge covers have
    # a larger open end over the preceding one and a dark rolled cut line.
    def ridge(fn,n,r):
        for j in range(n):
            v0,v1 = j/n,(j+1)/n
            a,b = fn(v0),fn(v1)
            p.beam(a,b,r*1.546,r*1.427,'灰瓦·衬',.01)
            prev = None
            shade = p.rand.uniform(.888,1.13)
            for s,diam,m in ((-.039,.881,.83),(.768,.934,1.),(.966,1.,1.09),(1.,.981,.92),(1.,.821,.67)):
                t = v0+(v1-v0)*s
                x,y,z = hamlet._basis(fn(t+.001)-fn(t-.001))
                org = fn(t)+Vector((0.,0.,r*.458))
                cur = p.loop(org+(x*sin(pi*i/6)+y*cos(pi*i/6))*r*diam for i in range(12))
                for k in cur:
                    p.dye(k,shade*m)
                if prev:
                    p.join(prev[::-1],cur[::-1],'青瓦·脊',smooth=(diam!=.821))
                prev = cur
        _round_end(p,org+z*(.126*r),z,r*1.045,'青瓦·脊')
    for side in range(4):
        def hip(t):
            return Vector(_roof_point(side,1.,t*1.046,.059+.039*_smooth((t-.871)/.129)))
        ridge(hip,10,.091)
    for s in (-1,1):
        p.beam((0.,0.,3.74),(.411*s,0.,3.775),.222,.139,'灰瓦·衬',.014)
        p.beam((.395*s,0.,3.775),(.609*s,0.,3.864),.206,.132,'灰瓦·衬',.015)
        def crest(t):
            return Vector((s*.662*t,0.,3.812+.043*t*t+.031*t**6))
        ridge(crest,4,.109)


def _tackle(p):
    """A split-bamboo creel, a plain pole and a stoppered earthenware flask."""
    from mathutils import Vector
    x,y,z = -.809,-.253,DECK+.001
    rand = p.rand.uniform
    def radius(t):
        return .144+.052*sin(t*pi*.987)-.058*_smooth((t-.56)/.381)
    # Reeds alternate in front of and behind each warp. A dark inner shell
    # occludes the fine gaps without needing a separate set of inner bands.
    height = .351
    n,rows = 36,22
    shell = [(radius(j/12)-.006,j*height/12) for j in range(13)]
    p.lathe((x,y,z),shell,'箍绳',n=20)
    p.rod((x,y,z+.001),(x,y,z+.014),.138,'陈草',n=20)
    for j in range(rows):
        key = p.rand.choice(('旧竹','芦秆','芦秆','芦秆'))
        prev = None
        shade = (.72+.26*_smooth(j/5))*rand(.82,1.143)
        for f in (.036,.568,.951):
            t = (j+f)/rows
            ring = []
            for i in range(n):
                a = tau*i/n
                r = radius(t)+(.0041 if f==.568 else .0011)+.0045*cos(a*9+j*pi)
                ring.append((x+r*cos(a),y+r*sin(a),z+t*height+.00256*sin(5*a+j*.48)))
            cur = p.loop(ring)
            for i,k in enumerate(cur):
                p.dye(k,shade*rand(.781,1.121)*(1 if f==.568 else .68))
            if prev:
                p.join(prev,cur,key,smooth=True)
            prev = cur
    for i in range(18):
        a = i*tau/18
        u,v = cos(a),sin(a)
        prev = None
        for j in range(12):
            r = radius(j/11)+.003
            row = p.loop((x+u*r-v*b,y+v*r+u*b,z+j*height/11) for b in (-.0042,.0042))
            if prev:
                p.face((prev[0],prev[1],row[1],row[0]),'稻草')
            prev = row
    p.lathe((x,y,z),[(.139,0),(.151,.003),(.153,.017),(.146,.021)],'旧竹',n=30)
    p.lathe((x,y,z),[(.095,.329),(.101,.338),(.099,.348),(.105,.357),(.098,.365),
                (.084,.363),(.079,.351),(.086,.333),(.095,.329)],'芦秆',n=30)
    # Bent handle; the two ends tuck under the upper wicker bands.
    for off in (-.004,.004):
        prev = None
        for j in range(15):
            a = pi*j/14
            u = .109*cos(a)
            v = .014*sin(a)+off
            cur = (x+u*.919-v*.395,y+v*.919+u*.395,z+.307+.214*sin(a))
            if prev:
                p.rod(prev,cur,.006,'稻草',n=6)
            prev = cur
    # A tapered pole leans against the right hand post. Raised nodes and a
    # tied-off loop preserve the outline even as the background goes soft.
    a = Vector((.936,.158,.677))
    b = Vector((1.061,-.852,2.331))
    direction = (b-a).normalized()
    def pole(t):
        return a.lerp(b,t)+Vector((-.027*sin(t*pi),.017*sin(t*pi),0))
    def width(t):
        return .019-.013*t
    for j in range(10):
        v,u = j/10,(j+1)/10
        p.rod(pole(v),pole(u),width(v),'旧竹',top=width(u),n=9)
        p.rod(pole(v),pole(v)+direction*.011,width(v)+.002,'芦秆',n=9)
    for t in (.02,.144,.948):
        p.rod(pole(t),pole(t)+direction*.062,width(t)+.002,'箍绳',n=8)
    prev = None
    for j in range(14):
        t = j/13
        cur = pole(.988-.844*t)+Vector((-.086*sin(pi*t),-.187*sin(pi*t),-.099*sin(pi*t)))
        if prev:
            p.rod(prev,cur,.00146,'芦秆',n=5)
        prev = cur
    # Shallow throwing lines in a dark stoneware flask on the back bench.
    pos = (.573,.646,1.094)
    p.lathe(pos,[(.054,.001),(.073,.004),(.077,.017),(.076,.023),(.086,.046),(.097,.1),
                 (.098,.136),(.091,.158),(.078,.179),(.047,.196),(.036,.214),
                 (.034,.241),(.039,.244),(.042,.256),(.037,.261),(.028,.261),(.028,.24)],
            '黑陶',n=24)
    p.rod((.573,.646,1.339),(.573,.646,1.376),.029,'旧竹',top=.031,n=14)


def build():
    """Build once in the active collection. The pond and its plants are external."""
    from hamlet import Part
    result = []
    soil = Part(22196)
    _soil(soil)
    _shelves(soil)
    result.append(_mesh(soil,'柳汀 · 草岸',False))
    rocks = Part(8612)
    _shore(rocks)
    _headlands(rocks)
    result.append(_mesh(rocks,'柳汀 · 水际层岩',False))
    steps = Part(4390)
    _landing(steps)
    result.append(_mesh(steps,'柳汀 · 湿石踏步与台基'))
    wood = Part(11078)
    _frame(wood)
    result.append(_mesh(wood,'柳汀 · 丹柱勾栏'))
    roof = Part(40912)
    for side in range(4):
        _underlay(roof,side)
        _tiles(roof,side)
    _ridges(roof)
    result.append(_mesh(roof,'柳汀 · 四阿瓦顶'))
    gear = Part(1941)
    _tackle(gear)
    result.append(_mesh(gear,'柳汀 · 竹鱼篓与钓竿'))
    return result

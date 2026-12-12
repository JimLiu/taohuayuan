"""柳汀四时 · Snow following the ridges, tiles, banks, steps and elm.

Animation uses only local object matrices. Thin caps have a rolled edge which
returns into the solid supporting surface. The height at each vertex determines
when the substrate first disappears and, on thawing, comes back into view.
"""
from math import cos, sin, pi, hypot, atan2, exp
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy
import numpy as np

import ford
from seasons import weather

_LAYER = '雪光'
_Z = Vector((0.,0.,1.))


def _ramp(a,b,t):
    f = max(0.,min(1.,(t-a)/(b-a)))
    return f*f*(3.-2.*f)


def _bank(x,y,z):
    """Broad drifts broken by smaller windswept patches."""
    return (.45*sin(3.18*x-1.08*y+2.73*z+.53)*cos(2.43*y+3.7*z)
            +.31*cos(6.31*y+4.23*x+2.71*z)
            +.18*sin(x*11.1-y*7.68+z*7.21)
            +.11*cos(26.37*y+7.21*x)*sin(17.29*x-12.36*z))


def _snow():
    name = '柳汀 · 积雪'
    if m:=bpy.data.materials.get(name):
        return m
    m = bpy.data.materials.new(name)
    m.diffuse_color = (.858,.91,.962,1.)
    m.use_nodes = True
    nodes,link = m.node_tree.nodes,m.node_tree.links.new
    bs = nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value = .706
    bs.inputs['IOR'].default_value = 1.314
    col = nodes.new('ShaderNodeVertexColor')
    col.layer_name = _LAYER
    col.location = (-293,270)
    link(col.outputs['Color'],bs.inputs['Base Color'])
    coords = nodes.new('ShaderNodeTexCoord')
    coords.location = (-839,0)
    grit = nodes.new('ShaderNodeTexNoise')
    grit.location = (-611,-124)
    grit.inputs['Scale'].default_value = 181.
    grit.inputs['Detail'].default_value = 3.
    grit.inputs['Roughness'].default_value = .613
    link(coords.outputs['Object'],grit.inputs['Vector'])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-247,-86)
    bump.inputs['Strength'].default_value = .276
    bump.inputs['Distance'].default_value = .00265
    link(grit.outputs['Fac'],bump.inputs['Height'])
    link(bump.outputs['Normal'],bs.inputs['Normal'])
    return m


def _pack(winter,thaw):
    """Airborne snow starts before it can settle. A sunlit thaw opens
    bare patches while the air still carries the last flurries."""
    threshold,rate = (.303,1.66) if thaw else (.217,1.39)
    return (max(0.,winter-threshold)/(1.-threshold))**rate


def _animate(ob,depth,power):
    """Bury just below the receiving surface before hiding on dry frames."""
    keys = {round(t*weather.FPS)+1:w[-1] for t,w in weather.KEYS}
    # Explicit boundary samples keep direction and timing on the same integer
    # frame in Blender and in the sampled object-matrix export.
    for (a,k),(b,v) in zip(list(keys.items()),list(keys.items())[1:]):
        if k==0 and v>0:
            keys[a+1]=weather.weights(a/weather.FPS)[-1]
        if v==0 and k>0:
            keys[b-1]=weather.weights((b-2)/weather.FPS)[-1]
    for f,w in sorted(keys.items()):
        if w<=0:
            # Far below the lake bed, including the root object's local pivot.
            ob.location.z=-6.
        else:
            thaw = weather.weights((f-1)/weather.FPS)[0]>0.
            ob.location.z=-depth*(1.-_pack(w,thaw)**power)
        ob.keyframe_insert('location',index=2,frame=f)
    ad = ob.animation_data
    curve = ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves[0]
    pts = curve.keyframe_points
    for j,key in enumerate(pts):
        nxt = pts[min(j+1,len(pts)-1)]
        key.interpolation = 'CONSTANT' if min(key.co.y,nxt.co.y)<-2 else 'LINEAR'


class _Cap:
    def __init__(self,label,parent,depth,power):
        self.name = '柳汀 · 积雪 · '+label
        self.parent,self.depth,self.power = parent,depth,power
        self.verts,self.faces,self.colours = [],[],[]

    def add(self,x,y,z,tint=1.):
        i = len(self.verts)
        self.verts.append((x,y,z))
        c = min(1.05,tint*(1.+.016*cos(32.*x-8.15*z)*sin(36.6*y+5.38*z)))
        self.colours.append((.827*c**1.27,.888*c,.954*c**.72,1.))
        return i

    def tri(self,a,b,c):
        self.faces.append((a,b,c))

    def finish(self):
        if not self.faces:
            return None
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.verts,[],self.faces)
        me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=bool))
        me.materials.append(_snow())
        rgba = me.color_attributes.new(name=_LAYER,type='FLOAT_COLOR',domain='POINT')
        rgba.data.foreach_set('color',np.asarray(self.colours,dtype='f').ravel())
        me.update()
        ob = bpy.data.objects.new(self.name,me)
        bpy.context.collection.objects.link(ob)
        ob.parent = self.parent
        _animate(ob,self.depth,self.power)
        return ob


def _find(suffix):
    return next(o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.endswith(suffix))


def _cast(objects,frame=None):
    """Trace the upper envelope in the coordinate system of its receiver."""
    verts,faces = [],[]
    for ob in objects:
        start = len(verts)
        matrix = ob.matrix_world.copy()
        if frame:
            matrix = frame.matrix_world.inverted() @ matrix
        verts.extend(matrix@v.co for v in ob.data.vertices)
        faces.extend(tuple(start+i for i in t.vertices) for t in ob.data.loop_triangles)
    tree = BVHTree.FromPolygons(verts,faces,all_triangles=True)
    def cast(x,y):
        p,n,_,_ = tree.ray_cast((x,y,6.),(0,0,-1),12.)
        return (p.z,abs(n.z)) if p else (-10.,0.)
    return cast


def _grid(cap,xs,ys,sample,jump,return_depth=.003):
    """Shape soft margins around cliffs and exposed breaks in the snow.

    Safety derives from sampling the actual receivers. We only join adjacent
    samples on the same tread or continuous rock, and roll the final one or
    two rows back below the host. The narrow reveal is a genuine 3D edge.
    """
    n,m = len(xs),len(ys)
    base = np.full((m,n),-20.,dtype='f')
    height = np.zeros((m,n),dtype='f')
    color = np.zeros_like(height)
    for i,y in enumerate(ys):
        for j,x in enumerate(xs):
            point = sample(float(x),float(y))
            if point:
                base[i,j],height[i,j],color[i,j] = point
    ok = base>-3
    # Edge distances are truncated at three cells, preserving small patches.
    d = np.zeros_like(height)
    for _ in range(3):
        h = np.pad(d,1,constant_values=-1.)
        p = np.pad(base,1,constant_values=-20.)
        near = np.full_like(height,3.)
        for r,c in ((0,1),(1,0),(1,2),(2,1)):
            z = p[r:r+m,c:c+n]
            v = h[r:r+m,c:c+n]
            near = np.minimum(near,np.where(np.abs(z-base)<jump,v,-1.))
        d[ok] = near[ok]+1.
    # Pull the boundary towards the adjacent interior. Without this small
    # relaxation a diagonal ledge turns into a conspicuous staircase.
    xx,yy = np.meshgrid(xs,ys)
    if jump<.121:
        margin = ok & (d<=1.)
        count = np.zeros_like(d)
        weight = np.zeros_like(d)
        for data in (xx,yy,base):
            a = np.zeros_like(d)
            weight.fill(0.)
            for r,c in ((0,-1),(0,1),(1,0),(-1,0),(1,1),(-1,1),(1,-1),(-1,-1)):
                b = np.roll(base,(r,c),(0,1))
                touch = (np.abs(b-base)<.595*jump) & margin
                if r: touch[0 if r>0 else -1,:] = False
                if c: touch[:,0 if c>0 else -1] = False
                w = touch*(1.+np.roll(d,(r,c),(0,1)))
                a += w*(np.roll(data,(r,c),(0,1))-data)
                weight += w
            data += a/np.maximum(1.,weight)*np.where(d==0.,.375,.115)
        # Omit isolated specks without an interior to roll over.
        for r,c in ((0,-1),(0,1),(1,0),(-1,0)):
            near = np.roll(d,(r,c),(0,1))>=1
            if r: near[0 if r>0 else -1,:] = False
            if c: near[:,0 if c>0 else -1] = False
            count += near
        ok &= count>=1
    rr,cc = np.where(ok)
    ids = np.full_like(base,-1,dtype='i')
    for i,j in zip(rr,cc):
        t = (0.,.72,.944,1.)[int(d[i,j])]
        h = float(height[i,j])
        z = float(base[i,j])+h*t-return_depth*(1.-t)
        ids[i,j] = cap.add(float(xx[i,j]),float(yy[i,j]),z,float(color[i,j])*(.755+.245*t))
    # Retain three-corner triangles, split along the least steep diagonal.
    for i,j in zip(*np.where(ok[:-1,:-1]|ok[:-1,1:])):
        a,b,c,e = ids[i,j],ids[i,j+1],ids[i+1,j+1],ids[i+1,j]
        za,zb,zc,ze = base[i,j],base[i,j+1],base[i+1,j+1],base[i+1,j]
        if abs(za-zc)<=abs(zb-ze):
            if min(a,b,c)>=0 and max(za,zb,zc)-min(za,zb,zc)<jump:
                cap.tri(a,b,c)
            if min(a,c,e)>=0 and max(za,zc,ze)-min(za,zc,ze)<jump:
                cap.tri(a,c,e)
        else:
            if min(a,b,e)>=0 and max(za,zb,ze)-min(za,zb,ze)<jump:
                cap.tri(a,b,e)
            if min(b,c,e)>=0 and max(zb,zc,ze)-min(zb,zc,ze)<jump:
                cap.tri(b,c,e)


def _earth(soil,rocks,steps):
    cast = _cast((soil,rocks,steps))
    layer = _Cap('苔石与土岸',None,.116,.718)
    def at(x,y):
        u,v = ford._local(x,y)
        if abs(u)<1.458 and abs(v)<1.319:
            return
        if v<-1.135:
            i = min(6,max(0,round((-v-1.296)/.266)))
            cx,_,w,_ = ford.TREADS[i]
            if abs(u-cx)<.5*w+.137:
                return
        z,n = cast(x,y)
        if z<ford.WATER+.079 or n<.242:
            return
        a = _bank(x,y,z)
        water = _ramp(ford.WATER+.078,ford.WATER+.229,z)
        slope = _ramp(.208,.9,n)
        exposure = .415+.585*_ramp(1.,1.47,max(abs(u)/1.42,abs(v)/1.16))
        # The damp perimeter and steepest facets remain open on the lee side.
        h = (.057+.054*a+.014*sin(9.23*x+41.27*z))*slope*exposure*water
        if h<.005:
            return
        if h>.066:
            h=.066+.021*(1.-exp((.066-h)/.025))
        return z,h,.852+.126*a+.064*slope
    _grid(layer,np.arange(ford.CX-6.1,ford.CX+4.5,.0415),
          np.arange(ford.CY-2.87,ford.CY+2.87,.0415),at,.094,.011)
    return layer.finish()


def _stair(steps):
    cast = _cast((steps,),steps)
    layer = _Cap('临水踏步',steps,.069,1.138)
    def at(x,y):
        z,n = cast(x,y)
        if n<.481 or z<=ford.WATER+.114 or z>.564:
            return
        a = _bank(x,y,z)
        step = round((ford.DECK-z)/.135)
        # A shallow scallop is left on alternate sides of the walking line.
        cx,cy,_,angle = ford.TREADS[min(6,max(0,step-1))]
        track = cx+(.097 if step%2 else -.127)+.041*sin(y*6.741)
        v = y-cy-(x-cx)*sin(angle)
        wear = exp(-((x-track)/.156)**2-(v/.115)**2)
        heel = exp(-((x-track+.028)/.095)**2-((v-.084)/.074)**2)
        h = (.039+.037*a+.012*cos(x*11+z*19.5)-.061*wear-.031*heel)
        h += .0055*sin(57.31*x-49.*y)
        h *= _ramp(.368,.854,n)*_ramp(-.035,.194,z)
        if h<.003:
            return
        return z,min(h,.065),.915+.089*a
    _grid(layer,np.arange(-.91,1.01,.021),np.arange(-2.684,-1.12,.021),at,.053)
    return layer.finish()


def _verge(wood):
    # Spindrift settles along the exposed lip of the boards, scarcely reaching
    # the sheltered bench. Narrow eave shadows keep the middle of the deck bare.
    layer = _Cap('檐下薄痕',wood,.026,1.41)
    cast = _cast((wood,),wood)
    def at(x,y):
        if abs(x)<1.253 and y>-.964:
            return
        z,n = cast(x,y)
        if not (.63<z<.711 and n>.56):
            return
        a = _bank(x,y,z)
        r = max(abs(x)/1.386,-y/1.14)
        track = _ramp(.22,.83,abs(x))
        h = (.013+.012*a+.004*sin(11.93*x+7.23*y))*_ramp(.84,.978,r)*track
        if h<.0025:
            return
        return z,min(.022,h),.862+.097*a
    _grid(layer,np.arange(-1.392,1.4,.022),np.arange(-1.141,-.921,.019),at,.032)
    return layer.finish()


def _slope(x,y):
    """Return the roof bedding height and the transverse wave of the covers."""
    t0,t1 = abs(y)/ford._D,(abs(x)-ford._RIDGE)/(ford._W-ford._RIDGE)
    if t0>=t1:
        side,t,u = 0,t0,abs(x)/(ford._RIDGE+(ford._W-ford._RIDGE)*t0)
        across,n,w = abs(x),19,ford._W
    else:
        side,t,u = 1,t1,abs(y)/(ford._D*t1)
        across,n,w = abs(y),16,ford._D
    wavelength = 2*w/n*(.885+.115*t)
    wave = .5+.5*cos(2.*pi*(across/wavelength+n*.5))
    return ford._roof_point(side,u,t)[2],wave,t


def _drift(x,y,z):
    # Long gusts span many adjacent pans. The cross-wind eddies break the
    # front at individual courses, including over the transverse barrel ribs.
    return (.488+.372*_bank(.688*x+1.11,.789*y-1.891,.85*z)
            +.241*sin(2.35*x+1.14*y+.91*z)
            +.113*cos(4.45*y-2.139*x+z)
            +.069*sin(12.14*x-6.91*y-4.1*z))


def _tiles(roof):
    layer = _Cap('风吹瓦沟',roof,.082,1.83)
    def at(x,y):
        z,wave,t = _slope(x,y)
        a = _bank(x,y,z)
        lee = .55*sin(x*1.76+y*.916)+.42*cos(3.9*y+.62*x)
        margin = _ramp(.78,.992,t)
        # Keep the last few centimetres of the barrel ends free. The curved
        # cloth of snow bridges the pans, with shallow fluting over each rib.
        h = .031+.041*_drift(x,y,z)+.014*a+.023*wave
        h -= margin*(.019-.007*wave)
        h -= .023*_ramp(.264,.643,-a)*_ramp(-.823,.615,x-y)
        h += .0041*cos(13.72*x-23.31*y+10.184*z)
        return z,min(.075,max(-.003,h)),.914+.113*a+.036*wave+.073*lee
    # The boarding sits 87 mm below the analytic bed, deeper than the
    # entire animated stroke, including its 3 mm turned-in return.
    _grid(layer,np.linspace(-1.889,1.889,129),np.linspace(-1.632,1.632,111),at,.142)
    return layer.finish()


def _strip(cap,rows):
    prev = None
    for row in rows:
        if prev:
            for i,(a,b) in enumerate(zip(prev,prev[1:])):
                c,d = row[i],row[i+1]
                p,q,r = (Vector(cap.verts[k]) for k in (a,b,c))
                if (q-p).cross(r-p).z>=0:
                    cap.tri(a,b,c)
                    cap.tri(c,b,d)
                else:
                    cap.tri(a,c,b)
                    cap.tri(c,d,b)
        prev = row


def _ridges(roof):
    cast = _cast((roof,),roof)
    layer = _Cap('覆脊与檐角',roof,.061,.758)
    def run(count,fn,width):
        rows = []
        for j in range(count+1):
            t = j/count
            x,y = fn(t)
            px,py = fn(t+.001)
            dx,dy = px-x,py-y
            dist = hypot(dx,dy)
            edge = _ramp(0.,.072,min(t,1.-t))
            center,cosine = cast(x,y)
            if center<1. or cosine<.18:
                continue
            shade = _bank(x,y,center)
            a = width*(.892+.195*shade+.093*sin(t*21.))
            row = []
            for k in range(-5,6):
                u = k/5
                xx,yy = x+dy*u*a/dist,y-dx*u*a/dist
                z,_ = cast(xx,yy)
                # A narrow return wraps inside the clay, before its cut face.
                depth = (.036+.022*shade+.007*cos(14.273*t))
                h = min(.049,depth)*edge*(1.-u**2)**.621
                z = min(z,center+.013)
                row.append(layer.add(xx,yy,z+h-.004,.969+.037*shade-.057*u**4))
            rows.append(row)
        _strip(layer,rows)
    for side in range(4):
        def along(t):
            return ford._roof_point(side,1.,.121+.889*t)[:2]
        run(79,along,.055)
    run(49,lambda t:(1.278*t-.639,0.),.068)
    return layer.finish()


def _tile_caps(roof):
    """Settle the first veil on the actual curved tiles, across both pans
    and barrel crowns. A deeper, smoother drift later bridges the courses.
    Use the receiver's triangulation so a dusting of just a few millimetres
    never cuts stripes across the clay at the first or last snow."""
    layer = _Cap('背风筒瓦',roof,.0335,.903)
    mesh = roof.data
    clay = {i for i,m in enumerate(mesh.materials)
            if m.name.endswith(('灰瓦·仰','青瓦·筒'))}
    ids,edges,depths = {},{},{}
    def dust(i,j):
        key = min(i,j),max(i,j)
        if key in ids:
            return ids[key]
        x,y,z = (mesh.vertices[i].co+mesh.vertices[j].co)*.5
        _,wave,t = _slope(x,y)
        field = _drift(x,y,z)
        rough = _bank(x,y,z)
        h = .003+.0268*field+.0043*rough+.0018*wave
        h += .0021*sin(20.18*x-15.13*y+4.43*z)
        h -= .031*_ramp(.806,.977,t+.031*rough)
        if h>.025:
            h=.025+.0065*(1.-exp((.025-h)/.007))
        h=max(-.006,h)
        tone = .692+.124*rough+.183*field+.054*wave
        k = layer.add(x,y,z+h,tone)
        ids[key],depths[k] = k,h
        return k

    for tri in mesh.loop_triangles:
        if tri.material_index not in clay or tri.normal.z<.016:
            continue
        a,b,c=tri.vertices
        i,j,k=dust(a,a),dust(b,b),dust(c,c)
        p,q,r=dust(a,b),dust(b,c),dust(c,a)
        layer.tri(i,p,r)
        layer.tri(j,q,p)
        layer.tri(k,r,q)
        layer.tri(p,q,r)
        for u,v,w in ((i,p,j),(j,q,k),(k,r,i)):
            if (w,u) in edges:
                del edges[w,u]
            else:
                edges[u,w]=v
    # Close each cut edge inside its own clay shell. Insetting the return
    # by a hair avoids a coplanar face on the end lip of an overlapping pan.
    for (i,j),mid in edges.items():
        for p,q in ((i,mid),(mid,j)):
            if max(depths[p],depths[q])<=0:
                continue
            x,y,z=layer.verts[p]
            u,v,w=layer.verts[q]
            s=.00067/max(.001,hypot(x-u,y-v))
            a=layer.add(x+s*(y-v),y+s*(u-x),z-depths[p]-.006,.612)
            b=layer.add(u+s*(y-v),v+s*(u-x),w-depths[q]-.006,.612)
            layer.tri(p,a,b)
            layer.tri(p,b,q)
    return layer.finish()


def _limbs(tree):
    """Take real bark rings from the permanently visible bole, not the leaves."""
    import islet_grove as grove
    layer = _Cap('老榆枝背',tree,.037,.97)
    data = tree.data
    start = 0
    for limb,controls in enumerate((grove._BOLE,)+tuple(grove._LIMBS)):
        sides,stride = (42,6) if limb==0 else (22,5)
        stations = list(grove._spline(controls,stride))
        path = [Vector(v[:3]) for v in stations]
        rows = []
        for j,point in enumerate(path):
            ring = [data.vertices[start+j*sides+k].co.copy() for k in range(sides)]
            radius = stations[j][3]
            tangent = (path[min(j+1,len(path)-1)]-path[max(0,j-1)]).normalized()
            up = _Z-tangent*_Z.dot(tangent)
            t = j/(len(path)-1)
            if up.length<.411 or radius<.046 or min(j,len(path)-1-j)<1:
                if len(rows)>2:
                    _strip(layer,rows)
                rows = []
                continue
            tilt = up.length
            up.normalize()
            e0 = (ring[0]-point).normalized()
            e1 = tangent.cross(e0)
            middle = atan2(up.dot(e1),up.dot(e0))*sides/(2*pi)
            start_az = (middle/sides)*2*pi
            def surface(angle):
                v = angle*sides/(2*pi)
                k = int(v//1)
                return ring[k%sides].lerp(ring[(k+1)%sides],v-k)
            seed = _bank(*point)+.18*sin(22.*t+limb)
            section = []
            width = (.524+.354*tilt+.214*seed)*_ramp(.316,.637,tilt)
            for k in range(-5,6):
                u = k/5.
                pos = surface(start_az+width*u)
                # Snow settles on the upper arc. Bury the thinning edge inside
                # the bark, without shifting a flat card across its silhouette.
                tint = .964+.042*seed-.078*u**4
                h = (.024+.018*seed+.009*sin(14.23*t)+.004*u)
                h *= (1.-u*u)**.61*_ramp(.3,.92,tilt)
                h *= _ramp(.039,.087,radius)
                h *= _ramp(.044,.163,min(t,1.-t))
                pos.z += min(.035,h)-.002
                section.append(layer.add(*pos,tint))
            rows.append(section)
        if len(rows)>2:
            _strip(layer,rows)
        start += sides*len(stations)
    return layer.finish()


def build():
    """After ford.build() and islet_grove.build(); no scene or clock changes."""
    bpy.context.view_layer.update()
    soil,rocks,steps,roof,tree,wood = [_find(s) for s in (
        '柳汀 · 草岸','柳汀 · 水际层岩','柳汀 · 湿石踏步与台基',
        '柳汀 · 四阿瓦顶','石矶 · 伏水老榆','柳汀 · 丹柱勾栏')]
    layers = [_earth(soil,rocks,steps),_stair(steps),_tiles(roof),
              _ridges(roof),_tile_caps(roof),_limbs(tree),_verge(wood)]
    return [layer for layer in layers if layer]

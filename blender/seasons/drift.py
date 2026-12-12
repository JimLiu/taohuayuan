"""柳汀四时 · Petals, windborne leaves, and layered snowfall.

Call build() after the island, seasonal canopy and snow cover. There are no
runtime callbacks. The camera only distributes the airmasses at authoring time.
All trajectories are in world space, with the weather period written out to
the closing key at frame 2281 as well as the opening key at frame 1.
"""
from math import cos, sin, pi, tau, exp, sqrt, atan2
from random import Random

import bpy
import numpy as np
from mathutils import Vector as V, Euler, Quaternion, Matrix
from mathutils.bvhtree import BVHTree

import ford
from cast import loop_keys
from seasons import weather, lens

FPS, T, END = weather.FPS, weather.DURATION, weather.FRAMES
YEAR = '柳汀四时 · '
SILK = YEAR+'透光花叶 · '
SNOW, PETAL, LEAF = YEAR+'飞雪', SILK+'飞花', SILK+'落叶'
X,Y,Z = V((1,0,0)),V((0,1,0)),V((0,0,1))
WATER = ford.WATER
PARKED = V((-25.45,97.8,-43.))
MINIMUM = .00053


def _fade(x):
    a = min(1.,max(0.,x))
    return a*a*(3.-2.*a)


def _scale(rgb,t):
    return tuple(max(.001,min(1.,c*t)) for c in rgb)


def _blend(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def _surface(name):
    if mat := bpy.data.materials.get(name):
        return mat
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    tree = m.node_tree
    bs = tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value = .654 if name==SNOW else .49
    vc = tree.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = '本色'
    vc.location = (-474,131)
    tree.links.new(vc.outputs[0],bs.inputs['Base Color'])
    if name!=SNOW:
        back = tree.nodes.new('ShaderNodeBsdfTranslucent')
        back.location = (57,-412)
        tree.links.new(vc.outputs[0],back.inputs['Color'])
        mix = tree.nodes.new('ShaderNodeMixShader')
        mix.location = (370,109)
        mix.inputs[0].default_value = .31
        tree.links.new(bs.outputs[0],mix.inputs[1])
        tree.links.new(back.outputs[0],mix.inputs[2])
        out = tree.nodes.get('Material Output')
        out.location.x = 607
        tree.links.new(mix.outputs[0],out.inputs[0])
    return m


class _Mesh:
    def __init__(self):
        self.p, self.c, self.f = [],[],[]

    def point(self,p,c):
        self.p.append(V(p))
        self.c.append(c)
        return len(self.p)-1

    def grid(self,rows,stride):
        base = len(self.p)-rows*stride
        for i in range(rows-1):
            for j in range(stride-1):
                k = base+i*stride+j
                self.f.extend(((k,k+stride,k+stride+1),(k,k+stride+1,k+1)))

    def build(self,label,mat):
        data = bpy.data.meshes.new(YEAR+label)
        data.from_pydata(self.p,[],self.f)
        data.polygons.foreach_set('use_smooth',np.ones(len(self.f),dtype=bool))
        rgba = np.ones((len(self.p),4),dtype='f')
        rgba[:,:3] = self.c
        layer = data.color_attributes.new('本色','BYTE_COLOR','POINT')
        layer.data.foreach_set('color',rgba.ravel())
        data.materials.append(_surface(mat))
        data.update()
        return data


def _instance(label,data):
    ob = bpy.data.objects.new(YEAR+label,data)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_mode = 'QUATERNION'
    return ob


class _Tracks:
    """Compact multiple independent, editable channels into one action."""
    def __init__(self,label):
        self.action = bpy.data.actions.new(YEAR+label)
        self.strip = self.action.layers.new('过汀').strips.new(type='KEYFRAME')
        self.objects = []

    def write(self,ob,knots):
        # Unwrap the spring event across the end of December, splitting the
        # exact same segment at the cut. Keep the tiny parked mesh well below
        # the lake, moving it into place before the first visible beat.
        self.objects.append(ob)
        keys = {}
        for t,p,q,w in knots:
            keys[round(t*FPS)] = (p,q,max(MINIMUM,w))
        times = sorted(keys)
        if times[-1]-times[0]>=END-2:
            raise ValueError('Two periods of '+ob.name)
        rest = (PARKED,Quaternion(),MINIMUM)
        keys[times[0]-1] = rest
        keys[times[-1]+1] = rest
        if times[0]<END<times[-1] and END not in keys:
            left = max(i for i in times if i<END)
            right = min(i for i in times if i>END)
            u = (END-left)/(right-left)
            p,q,w = keys[left]
            a,b,c = keys[right]
            keys[END] = (p.lerp(a,u),q.slerp(b,u),w+u*(c-w))
        wrapped = {k%END:row for k,row in keys.items()}
        wrapped[END] = wrapped[0] = wrapped.get(0,rest)
        rows = []
        before = Quaternion()
        for f,(p,q,scale) in sorted(wrapped.items()):
            if before.dot(q)<0:q = -q
            rows.append((f+1,*p,*q,scale))
            before = q
        slot = self.action.slots.new('OBJECT',ob.name)
        bag = self.strip.channelbag(slot,ensure=True)
        ad = ob.animation_data_create()
        ad.action,ad.action_slot = self.action,slot
        data = np.asarray(rows,dtype='f')
        for prop,cols in (('location',(1,2,3)),('rotation_quaternion',(4,5,6,7)),
                          ('scale',(8,8,8))):
            for i,c in enumerate(cols):
                y = data[:,c]
                change = np.diff(y)!=0.
                mask = np.r_[change,True]|np.r_[True,change]
                values = np.column_stack((data[mask,0],y[mask]))
                fc = bag.fcurves.new(prop,index=i)
                pts = fc.keyframe_points
                pts.add(len(values))
                pts.foreach_set('co',values.ravel())
                pts.foreach_set('interpolation',np.ones(len(values),dtype='i'))
                fc.update()


class _Receivers:
    """Tiles, steps, the exposed soil, trunks and rocks intercept falling matter."""
    def __init__(self):
        points,triangles = [],[]
        # Keep the water plane separate: after landing on it, a blade must
        # remain free to drift. The visiting fish and birds also share the
        # island's prefix and must not be mistaken for fixed obstacles.
        fixed = {'柳汀 · '+s for s in ('草岸','水际层岩','湿石踏步与台基','丹柱勾栏',
                                       '四阿瓦顶','竹鱼篓与钓竿')}
        fixed.add('石矶 · 伏水老榆')
        for ob in bpy.context.scene.objects:
            if ob.type!='MESH' or ob.name not in fixed:
                continue
            m = ob.data
            start = len(points)
            matrix = ob.matrix_world.copy()
            points.extend(matrix@v.co for v in m.vertices)
            triangles.extend(tuple(start+j for j in f.vertices) for f in m.loop_triangles)
        self.tree = BVHTree.FromPolygons(points,triangles,all_triangles=True)

    def contact(self,a,b,offset):
        d = b-a
        hit,n,_,_ = self.tree.ray_cast(a,d.normalized(),d.length)
        if hit is not None and hit.z>=WATER:
            if n.dot(d)>0:n = -n
            return hit+n*offset,n,False
        if b.z<=WATER+offset:
            point = a.lerp(b,max(0.,min(1.,(a.z-WATER-offset)/max(.00001,a.z-b.z))))
            point.z = WATER+offset
            return point,Z,True
        return None


class _Bough:
    """Read just the two local bend channels of an actual harvested shoot."""
    def __init__(self,ob):
        nodes = []
        while ob is not None:
            ad = ob.animation_data
            curves = ()
            if ad and ad.action:
                bag = ad.action.layers[0].strips[0].channelbag(ad.action_slot)
                curves = [c for c in bag.fcurves if c.data_path=='delta_rotation_euler']
            nodes.append((ob.location.copy(),ob.rotation_euler.to_quaternion(),curves))
            ob = ob.parent
        self.nodes = nodes

    def at(self,t,point):
        p = point.copy()
        rot = Quaternion()
        for pos,base,curves in self.nodes:
            delta = Euler()
            for c in curves:
                delta[c.array_index] = c.evaluate(1+t*FPS)
            q = delta.to_quaternion()@base
            p = pos+q@p
            rot = q@rot
        return p,rot


def _sources(rng):
    pool = []
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or not ob.data.materials:continue
        if ob.data.materials[0].name!=SILK+'榆叶':continue
        if len(ob.data.vertices)<8:continue
        branch = _Bough(ob)
        for j in rng.sample(range(len(ob.data.vertices)//8),min(31,len(ob.data.vertices)//8)):
            root = ob.data.vertices[j*8].co.copy()
            tip = ob.data.vertices[j*8+7].co
            p = ob.matrix_world@root
            if p.z<1.74 or p.z>6.4:continue
            spin = atan2(tip.y-root.y,tip.x-root.x)
            pool.append((branch,root,spin,p))
    if not pool:raise ValueError('Plant the island and run seasons.canopy.prepare() first')
    rng.shuffle(pool)
    return pool


def _leaf(index):
    m = _Mesh()
    tone = ((.879,.198,.012),(.975,.351,.031),(.766,.044,.014),(.612,.119,.016),
            (.993,.611,.109),(.482,.064,.011),(.966,.418,.032))[index]
    # A swept blade, raised petiole and curled edges. The pale centre strip
    # follows the rib from the stem to the pointed tip.
    for k in range(11):
        t = k/10.
        w = .004+.245*(sin(pi*t)**.74)*(1.13-.306*t)
        for u in (-1.,-.093,0.,.093,1.):
            x = t-.5
            y = w*u+.044*sin(t*pi)
            z = .041*sin(4.88*t+index)*u+.064*(1.-abs(u))*sin(t*pi)-.047*t**3
            c = _scale(tone,(.689+.258*t+.081*sin(31*t+index+u))*(1. if abs(u)<.91 else .835))
            if u==0:c = _blend(c,(1.,.594,.173),.362)
            m.point((x,y,z),c)
    m.grid(11,5)
    i = m.point((-.498,-.009,-.002),tone)
    m.point((-.498,.009,.002),tone)
    m.point((-.631,-.031,-.022),_scale(tone,.314))
    m.f.append((i,i+1,i+2))
    return m.build('榆钱叶 '+str(index),LEAF)


def _petal(m,shade,q=Quaternion(),point=V(),length=1.):
    for k in range(8):
        t = k/7
        w = .013+.419*(sin(t*pi)**.588)*(.535+.68*t)
        for j in range(5):
            u = j*.5-1.
            x = t-.448-.069*t**6*(1.-abs(u))
            y = u*w
            z = .044*t*t+.059*u*u+.092*sin(pi*t)*abs(u)-.041*sin(4.*t+u*.3)
            c = _blend((.74,.065,.084),shade,.973*_fade(t*1.87)+.027)
            m.point(point+q@V((x*length,y*length,z*length)),_scale(c,1.-.084*u*u))
    m.grid(8,5)


def _roses(index):
    """A few rambling rose sprays amongst the lower, over-water limbs.
    Four of their petals are their own objects from bud to water contact."""
    m,p = _Mesh(),_Mesh()
    tone = ((1.,.573,.516),(1.,.746,.668),(.968,.327,.387),(1.,.656,.72))[index]
    _petal(p,tone)
    shed = []
    for j in range(4):
        a = j*2.4+.878*index
        flower = V((1.011*cos(a),1.093*sin(a),.395*sin(2*a)-.156))
        q = Euler((.544+.217*sin(a),.62*cos(a),a)).to_quaternion()
        # Calyx and the short pedicel back to the attachment.
        width = .047*Z.cross(flower).normalized()
        k = m.point(-width,(.096,.109,.026))
        for r in (width,flower+width,flower-width):m.point(r,(.227,.295,.053))
        m.f.extend(((k,k+1,k+2),(k,k+2,k+3)))
        for n in range(5):
            yaw = n*tau/5+.263*j
            r = q@Euler((.043*sin(a+n),-.287-.173*sin(n*2+a),yaw)).to_quaternion()
            mid = flower+r@V((.413,0.,0.))
            if n==(j+index)%5:shed.append((mid,r))
            else:_petal(m,tone,r,mid,.877)
        for n in range(7):
            angle = n*2.4
            center = flower+q@V((.089*cos(angle),.089*sin(angle),.084))
            i = m.point(center-X*.046,(1.,.64,.114))
            m.point(center+X*.047,(1.,.467,.021))
            m.point(center+Z*.074,(1.,.783,.13))
            m.f.append((i,i+1,i+2))
    return m.build('蔷薇',PETAL),p.build('绡瓣',PETAL),shed


def _fall(origin,rotation,birth,size,is_leaf,rng,receivers):
    # A terminal fall speed, broad eddies and a faster oscillation about the
    # leaf's centre of pressure share the winds used by the boughs.
    u = rng.uniform
    speed = u(1.03,1.441) if is_leaf else u(.623,.879)
    # A southerly spring gust carries the petals clear of the eaves.
    # In autumn the flow turns across the pond and under the far branches.
    vx,vy = (u(.74,1.56),u(-.112,1.213)) if is_leaf else (u(.49,1.452),u(-1.297,-.391))
    phi = -.76*origin.x-.64*origin.y+birth*tau*10/T
    phase = u(0,tau)
    spin = rng.choice((-1.,1.))*u(2.41,4.9)
    amp = u(.143,.291)
    yaw0 = rotation.to_euler().z+.163*sin(phase)
    end = 26.71 if is_leaf else T+11.128
    out = []
    contact = None
    dt = 6/FPS
    prev = origin
    for k in range(111):
        elapsed = k*dt
        t = birth+elapsed
        drag = 1.-exp(-5.7*elapsed)
        advance = elapsed-.175*drag
        gust = phi+elapsed*tau*10/T
        flutter = phase+elapsed*spin
        p = origin+V((vx*advance+(.348*sin(gust)+amp*sin(flutter))*drag,
                      vy*advance+(.179*sin(gust+.56)+amp*cos(flutter))*drag,
                      -speed*advance+.106*drag*sin(flutter-.92)))
        breeze = Euler((.86*sin(flutter)+.282*sin(gust),.566*cos(flutter*.75),yaw0+.55*spin*elapsed))
        q = rotation.slerp(breeze.to_quaternion(),_fade(elapsed/.438))
        if k:contact = receivers.contact(prev,p,size*(.079 if is_leaf else .152))
        if contact or t>=end:
            break
        prev = p
        out.append((t,p,q,size))
    if contact:
        p,n,lake = contact
        yaw = yaw0+.55*spin*elapsed
        flat = Z.rotation_difference(n)
        q = flat@Quaternion(Z,yaw)
        if out:
            # Flatten gently during the last part of the descent.
            for k in range(1,min(4,len(out))+1):
                a,b,r,w = out[-k]
                out[-k] = (a,b,r.slerp(q,.753*_fade((5-k)/4)),w)
        out.append((t,p,q,size))
        hold = min(end+.019-t,u(2.64,5.1) if lake else u(.843,2.613) if n.z>.61 else .349)
        hold = max(.23,hold)
        rate = u(.087,.174)
        for j in range(1,1+max(1,round(hold*6))):
            time = j*hold/max(1,round(hold*6))
            if lake:
                p1 = p+V((time*rate,.036*time+.018*sin(2.69*time),
                           .0016*sin(4.07*time+phase)))
                # A caught petal stops at the closest exposed pebble. Sweep
                # along the actual curved drift rather than the whole chord.
                a = out[-1][1]
                delta = p1-a
                if receivers.tree.ray_cast(a,delta.normalized(),delta.length+size*.36)[0]:
                    break
                q = Quaternion(Z,yaw+.287*time+.129*sin(2.8*time))
            else:p1 = p
            out.append((t+time,p1,q,size*_fade((hold-time)/.527)))
    a,b,q,w = out[-1]
    if w>MINIMUM:out.append((a+.16,b,q,MINIMUM))
    return out


def _flying_leaves(tracks,pool,rng,receivers):
    dry = [_leaf(i) for i in range(7)]
    for i in range(131):
        branch,point,spin,p = pool.pop()
        # A small offset on the opposite side of a real petiole preserves
        # the existing canopy and gives each blade a distinct silhouette.
        start = min(22.93,max(16.107,rng.gauss((16.86,18.91,20.74,21.832)[i%4],.797)))
        size = rng.uniform(.102,.173)
        rot = Euler((rng.uniform(-.49,.57),rng.uniform(-.7,.26),spin+2.466)).to_quaternion()
        center = point+rot@V((.63*size,0.,0.))
        data = rng.choice(dry)
        ob = _instance('离枝榆叶',data)
        knots = []
        for j in range(12,-1,-1):
            t = start-j*.1167
            pos,q = branch.at(t,center)
            knots.append((t,pos,q@rot,size*_fade((12-j)/6.)))
        knots += _fall(pos,q@rot,start,size,True,rng,receivers)
        tracks.write(ob,knots)


def _flying_petals(tracks,pool,rng,receivers):
    templates = [_roses(i) for i in range(4)]
    tips = []
    # Favour tip sprays on the exposed side of the elm. Keep neighbouring
    # clusters well separated, including those on the lower hanging bough.
    order = sorted(pool,key=lambda row:row[3].y-.153*row[3].z+.531*sin(3.81*row[3].x))
    for branch,point,spin,p in order:
        if not (1.86<p.z<5.79):continue
        if any((p-q).length<.459 for q in tips):continue
        tips.append(p)
        bloom,petal,parts = rng.choice(templates)
        group = _instance('蔷薇花枝',bloom)
        length = rng.uniform(.053,.084)
        # Four staggered petals start in the same moving local frame as the
        # flower. The first spring follows winter on the unwrapped timeline.
        az = rng.uniform(0.,tau)
        turn = Euler((.531+.663*rng.random(),-.274+.571*rng.random(),.448*sin(az))).to_quaternion()
        begin = rng.uniform(32.286,33.612)
        end = T+rng.uniform(7.431,8.708)
        def pose(t):
            pos,q = branch.at(t,point)
            scale = length*_fade((t-begin)/1.637)*_fade((end-t)/2.04)
            return pos,q@turn,scale
        timeline = list(np.linspace(begin,end,81))
        for j,(mid,angle) in enumerate(parts):
            start = max(begin+1.763,min(end-1.98,rng.gauss(T-1.851+j*2.046,.864)))
            # Each original petal has its own transform, even before release.
            release = round(start*FPS)
            ticks = list(range(round(begin*FPS),release,9))+[release]
            knots = []
            for k in ticks:
                t = k/FPS
                pos,q,w = pose(t)
                knots.append((t,pos+q@(mid*w),q@angle,w*.877))
            timeline.append(t)
            t,c,q,w = knots[-1]
            knots += _fall(c,q,t,w,False,rng,receivers)
            tracks.write(_instance('风中落英',petal),knots)
        tracks.write(group,[(t,*pose(t)) for t in sorted(timeline)])
        if len(tips)>=30:break


def _crystal(mesh,rng,radius,point):
    # A tiny irregular lenticular grain, with several facets lit even on
    # edge. The spindle avoids the on/off flashing of a single white plane.
    q = Euler((rng.uniform(0,pi),rng.uniform(-pi,pi),rng.uniform(-pi,pi))).to_quaternion()
    tone = _scale((.869,.911,.996),rng.uniform(.813,1.))
    top = mesh.point(point+q@(Z*radius*.572),tone)
    mesh.point(point-q@(Z*radius*.57),_scale(tone,.884))
    for i in range(6):
        a = tau*i/6.
        v = V((cos(a),sin(a)*.84,rng.uniform(-.187,.214)))*radius*rng.uniform(.72,1.193)
        mesh.point(point+q@v,_scale(tone,rng.uniform(.84,1.092)))
        j,k = top+2+i,top+2+(i+1)%6
        mesh.f.extend(((top,j,k),(top+1,k,j)))


def _crystal_cloud(rng,n):
    # Spatial separation is independent of crystal size. The flakes emerge
    # at independent rates, never contracting into a visible common point.
    m = _Mesh()
    centers,rank,phase = [],[],[]
    for i in range(n):
        a = tau*(i*.61803399+rng.uniform(-.06,.06))
        h = rng.uniform(-.963,.931)
        r = sqrt(1.-h*h)*rng.uniform(.439,1.124)
        center = V((r*cos(a),r*sin(a),h))
        _crystal(m,rng,rng.uniform(.0038,.0091),center)
        centers.extend([center]*8)
        rank.extend([rng.random()]*8)
        phase.extend([rng.uniform(0,tau)]*8)
    data = m.build('散雪',SNOW)
    centroids = np.asarray(centers,dtype='f')
    offset = np.asarray(m.p,dtype='f')-centroids
    phase = np.asarray(phase,dtype='f')
    rank = np.asarray(rank,dtype='f')
    # Shared shapes let individual grains wander inside a larger airmass.
    def samples():
        for k in range(77):
            t = T*k/76
            winter = weather.weights(t)[3]
            size = _fade_array((winter-.035-.364*rank)/.433)**.709
            wobble = np.stack((.079*np.sin(phase+tau*t*8/T),
                               .088*np.cos(phase+tau*t*11/T),
                               .053*np.sin(phase*.83+tau*t*13/T)),axis=-1)
            yield centroids+wobble+offset*(.003+.997*size[:,None])
    # The reference is part of the stack. It is reused by each linked copy.
    ob = _instance('初雪',data)
    loop_keys(ob,samples(),END,'雪阵')
    bpy.data.objects.remove(ob,do_unlink=True)
    return data


def _fade_array(x):
    u = np.clip(x,0.,1.)
    return u*u*(3.-2.*u)


def _lens_point(t,distance,rng):
    eye,target = lens.camera_at(t%T)
    direction = (target-eye).normalized()
    right = direction.cross(Z).normalized()
    up = right.cross(direction)
    width = distance*36./lens.LENS
    return eye+direction*distance+width*(right*rng.uniform(-.513,.513)+up*rng.uniform(-.276,.276))


def _air(t,mid,phase,v,omega,amp):
    age = t-mid
    gust = phase+tau*10*age/T
    return v*age+V((.314*sin(gust)+amp*cos(phase+omega*age),
                    .214*sin(gust*.712)+amp*sin(phase+omega*age),
                    .053*sin(phase+age*2.31)))


def _snow_ground(tracks,rng,receivers):
    grains = []
    for _ in range(8):
        m = _Mesh()
        _crystal(m,rng,1.,V())
        grains.append(m.build('细雪',SNOW))
    u = rng.uniform
    for i in range(216):
        # Free particles at roof height and below always hit real receivers.
        # Cover both the open side of the pond and the upstream eaves.
        mid = u(24.23,31.42)
        a = u(-pi,pi)
        r = sqrt(rng.random())*(8.483 if i%2 else 5.285)
        target = V((-26.09+r*cos(a),97.79+.89*r*sin(a),u(.199,6.731)))
        start = u(21.402,23.848)
        rise = u(.614,1.226)
        v = V((u(.344,1.149),u(-.314,.416),-rise))
        phase = u(-pi,pi)
        omega = u(1.413,3.896)
        scale = u(.0086,.0265)
        amp = u(.032,.167)
        t_end = u(32.378,35.467)
        origin = target+_air(start,mid,phase,v,omega,amp)
        top = receivers.tree.ray_cast(V((origin.x,origin.y,8.)),-Z,8.)[0]
        if top and origin.z<top.z+.173:
            target.z += top.z+.173-origin.z
        length = max(1,round((t_end-start)/.225))
        knots = []
        prev = None
        for j in range(length+1):
            t = start+(t_end-start)*j/length
            p = target+_air(t,mid,phase,v,omega,amp)
            q = Euler((t*1.853+phase,sin(t*1.953+phase),omega*t)).to_quaternion()
            intensity = _fade(weather.weights(t)[3]/.706)**.624
            size = scale*intensity*_fade((t-start)/.61)*_fade((t_end-t)/.715)
            if prev is not None:
                hit = receivers.contact(prev,p,scale*.363)
                if hit:
                    p,n,lake = hit
                    knots.extend(((t,p,q,size*.92),(t+(.106 if lake else .28),p,q,MINIMUM)))
                    break
            prev = p
            knots.append((t,p,q,size))
        if max(k[3] for k in knots)>.007:
            tracks.write(_instance('汀上雪',rng.choice(grains)),knots)


def _exposed(centre,radius,t):
    eye,target = lens.camera_at(t)
    d = (target-eye).normalized()
    right = d.cross(Z).normalized()
    h = right.cross(d)
    offset = centre-eye
    half = offset.dot(d)*18./lens.LENS
    return abs(offset.dot(right))<=half+radius and abs(offset.dot(h))<=half*.79+radius


def _snow_air(tracks,rng):
    # Separate banks at distance and in front of the pavilion. The orbital
    # camera is used only to sample initial world positions. The drifts are
    # free of the camera after that, with closer flakes crossing more quickly.
    u = rng.uniform
    clouds = [_crystal_cloud(rng,rng.randint(8,15)) for j in range(19)]
    for i in range(164):
        mid = min(32.554,max(22.679,rng.gauss(27.46,2.276)))
        for attempt in range(44):
            depth = u(7.84,16.72) if i%4==0 else u(14.35,27.1)
            target = _lens_point(mid,depth,rng)
            radius = depth*u(.074,.124)
            speed = u(.602,1.147)
            v = V((u(.45,1.096),u(-.375,.468),-speed))
            phi = u(.0,tau)
            omega = u(1.131,2.372)
            amp = u(.024,.169)
            def centre(t):
                return target+_air(t,mid,phi,v,omega,amp)
            # Even at full extent the cloud cannot reach the lake, pass
            # inside the pavilion, or graze a lens on the moving dolly.
            halo = 1.32*radius
            # Terminate entire groups outside the frustum, before they enter
            # the island's solid envelope. Winter thins before the thaw.
            visible = [t for t in np.arange(21.,35.77,.19)
                       if _exposed(centre(t),halo+.36,t)]
            if not visible:continue
            start,end = max(21.05,min(visible)-.707),min(36.14,max(visible)+.707)
            if centre(end).z<halo+WATER+.14:continue
            for time in np.arange(start,end,.32):
                c = centre(time)
                if c.z<halo+6.46 and (c-V((-28.974,98.154,c.z))).length<halo+4.097:break
                if c.z<halo+4.41 and (c-V((-24.98,97.805,c.z))).length<halo+3.017:break
                if c.z<halo+1.481 and (c-V((-25.994,97.513,c.z))).length<halo+5.75:break
                if (lens.camera_at(time)[0]-c).length<halo+4.615:break
            else:break
        else:continue
        axis = V((u(-1,1),u(-1,1),u(.527,1.))).normalized()
        spin = u(-.194,.194)
        knots = []
        steps = max(8,round((end-start)/.243))
        for j in range(steps+1):
            t = start+(end-start)*j/steps
            q = Quaternion(axis,phi+spin*(t-mid))
            w = radius*_fade((t-start)/.414)*_fade((end-t)/.414)
            knots.append((t,centre(t),q,w))
        tracks.write(_instance('空中雪',rng.choice(clouds)),knots)


def build():
    """Build after canopy.prepare(). The pre-existing wind channels are untouched."""
    scene = bpy.context.scene
    if scene.get('柳汀风物'):
        return [o for o in scene.objects if o.get('柳汀风物')]
    frame = scene.frame_current
    scene.frame_set(1)
    rng = Random(18751)
    receivers = _Receivers()
    pool = _sources(rng)
    leaves = _Tracks('叶随西风')
    petals = _Tracks('落花逐水')
    snow = _Tracks('寒汀飞雪')
    _flying_leaves(leaves,pool,rng,receivers)
    _flying_petals(petals,pool,rng,receivers)
    _snow_ground(snow,rng,receivers)
    _snow_air(snow,rng)
    result = leaves.objects+petals.objects+snow.objects
    for ob in result:
        ob['柳汀风物'] = True
    scene['柳汀风物'] = True
    scene.frame_set(frame)
    return result

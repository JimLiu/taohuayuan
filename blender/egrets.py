"""Small white egrets, framed for the rice fields and pool in story.shots().
Local forward is -Y. All pivots live in the bird's metre-scale body space.
The exporter reads the same animated object matrices as Blender.
"""
from math import pi, tau, sin, cos, atan2, exp

import bpy
from mathutils import Vector, Matrix, Quaternion
from livestock import _Model, _empty, _tint, _plume

PEARL = (.893, .909, .936)
SHADE = (.626, .703, .79)
INK = (.012, .017, .018)
FOOT = (.626, .364, .042)
LIMB = (.115, .124)
ANKLE = .019 + sum(LIMB)*cos(.23)
SPAN = (.127, .146, .264)
ZERO = (0, 0, 0)


def _natural():
    """Keep the stylised edition on its original feather palette."""
    scene = bpy.context.scene
    return scene.get('willow_landing') or scene.get('柳汀草木')


def _tones():
    if _natural():
        return (.748, .773, .81), (.468, .553, .646)
    return PEARL, SHADE


def _surface(eye):
    name = '白鹭 · 琥珀眼' if eye else '白鹭 · 霜白羽毛'
    if mat := bpy.data.materials.get(name):
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*INK, 1) if eye else (*_tones()[0], 1)
    tree = mat.node_tree
    bsdf = tree.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = .14 if eye else .67
    bsdf.inputs['Sheen Weight'].default_value = 0 if eye else .13
    color = tree.nodes.new('ShaderNodeVertexColor')
    color.location = -600, 100
    color.layer_name = '毛色'
    tree.links.new(color.outputs[0], bsdf.inputs['Base Color'])
    return mat


def _feather(m, a, b, c, across, width, tint):
    """Arch the shaft, split each web along a light rachis and taper the tip."""
    a, b, c, across = map(Vector, (a,b,c,across))
    tone = m.rng.uniform(.926, 1.068)
    river = _natural()
    for i in range(12):
        t = .5-.5*cos(pi*i/11)
        vane = tint
        if river:
            # Cool reflected skylight under the coverts, ivory at the tips.
            vane = (tint[0]*(.746+.4*t), tint[1]*(.81+.304*t), tint[2]*(.886+.18*t))
        p = (1-t)**2*a + 2*t*(1-t)*b + t*t*c
        axis = (b-a).lerp(c-b,t).normalized()
        n = axis.cross(across).normalized()
        if n.z < 0:
            n = -n
        side = n.cross(axis).normalized()
        w = width*(.013+sin(pi*t)**.472) * (.91+.2*t)
        for j, u in enumerate((-1,-.54,0,.29,.72)):
            m.v.append(p+w*(u*side-(.14*u*u+.06*u)*n))
            f = tone * (.79+.17*t) * (.86,1.,1.09,.97,.87)[j]
            if river:
                # Darker overlapping vanes and a white rachis towards the tip.
                f *= (.938,.982,1.029,1.,.938)[j]
            m.c.extend((*_tint(vane,f),1))
            if i and j:
                k = len(m.v)-1
                m.f.append((k-6,k-1,k,k-5))


def _body():
    pearl, shade = _tones()
    m = _Model()
    m.loft([(0,.141,.001,.003,.005),(0,.102,.001,.036,.03),
            (0,.064,0,.053,.048),(0,-.005,0,.063,.064),
            (0,-.061,.002,.057,.061),(0,-.095,.008,.044,.051),
            (0,-.119,.017,.031,.037),(0,-.13,.023,.009,.012)],
           pearl,24,shade,3)
    # A short fan projects beyond the soft scapular feathers.
    for i in range(12):
        x = (i-5.5)/5.5
        _feather(m,(.017*x,.061,.015),(.032*x,.15,.018),
                 (.061*x,.218-.019*x*x,.001-.018*x*x),(1,0,0),.017,pearl)
    for s in (-1,1):
        for i in range(15):
            t = (i+.5)/15
            a = (t-.23)*1.77
            x,z = .055*cos(a),.057*sin(a)
            _plume(m,(s*x*.86,-.068,z*.86),
                   (s*x*1.49,.019,z*1.39),
                   (.029*s,.151+m.rng.uniform(-.02,.033),z*.43),
                   (s*sin(a),0,-cos(a)),.012,pearl,soft=True)
        # Fine breeding plumes on the upper breast.
        for i in range(9):
            u = (i+.5)/9
            _plume(m,(.029*s*u,-.101,.033),(.039*s*u,-.13,-.035),
                   (.047*s*u,-.077+m.rng.uniform(-.026,.02),-.075+.023*u),
                   (s,0,0),.0055,pearl,True,True)
    return m


def _neck(i):
    pearl, _ = _tones()
    m = _Model()
    w = (.032, .0215, .019)[i]
    r = (.0215, .019, .017)[i]
    # Curve the ends into the adjacent sections, keeping the outline soft.
    bend = (-.008,.001,.008)[i]
    m.loft([(0,.002,-.014,w*.48,w*.48),(0,0,.003,w,w),
            (0,bend,.032,(w+r)/2,(w+r)/2),
            (0,bend,.056,r*1.045,r*1.045),
            (0,0,.085,r,r),(0,-.003,.098,r*.47,r*.47)],pearl,16)
    m.oval((0,0,.086),(r*1.04,r,r),pearl)
    return m


def _head():
    pearl, shade = _tones()
    m = _Model()
    m.loft([(0,.048,.002,.004,.005),(0,.026,.004,.024,.022),
            (0,0,.003,.027,.027),(0,-.023,.002,.019,.021),
            (0,-.043,.001,.007,.008)],pearl,18,shade,3)
    # Almost straight black dagger with a pale line along the closed mandibles.
    m.loft([(0,-.018,-.001,.012,.01),(0,-.044,0,.008,.007),
            (0,-.095,.001,.004,.004),(0,-.135,.001,.0003,.00034)],
           INK,11)
    for s in (-1,1):
        m.loft([(.019*s,-.015,.004,.004,.008),(.012*s,-.031,.003,.004,.005),
                (.007*s,-.043,.001,.001,.004)],(.379,.36,.139),8)
        m.loft([(.009*s,-.032,-.001,.00055,.00054),(.003*s,-.108,-.001,.00013,.00013)],
               (.226,.185,.126),4)
        _plume(m,(s*.007,.003,.027),(s*.012,.072,.027),(s*.017,.155,-.014),
               (1,0,0),.0023,pearl,True,True)
    return m


def _eyes():
    m = _Model()
    for s in (-1,1):
        m.oval((s*.024,-.013,.006),(.0035,.006,.006),INK)
        m.oval((s*.026,-.013,.006),(.0028,.005,.005),(.804,.56,.083))
        m.oval((s*.027,-.013,.006),(.00235,.0031,.0031),INK)
        m.oval((s*.029,-.0145,.0075),(.00063,.00075,.00071),(1,1,1),sides=7)
    return m


def _legs(i):
    _, shade = _tones()
    m = _Model()
    for s in (-1,1):
        x = .019*s
        if i == 0:
            m.loft([(x,0,.002,.013,.014),(x,0,-.035,.012,.012),
                    (x,0,-.068,.005,.006)],shade,9)
            m.loft([(x,0,-.042,.005,.005),(x,0,-.107,.0032,.0032),
                    (x,0,-.115,.0051,.0051)],INK,8)
            m.oval((x,0,-.115),(.005,.006,.006),INK,sides=8)
        elif i == 1:
            m.loft([(x,0,.002,.0048,.0048),(x,0,-.108,.003,.003),
                    (x,0,-.124,.0035,.0038)],INK,8)
        else:
            for j in (-1,0,1):
                m.loft([(x,0,.004,.0025,.0025),(x+j*.009,-.018,0,.0019,.002),
                        (x+j*.021,-.059+.018*abs(j),-.001,.0008,.0009)],FOOT,6)
            m.loft([(x,0,0,.0027,.0023),(x,.025,-.002,.0007,.0007)],FOOT,6)
    return m


def _wing(s,i):
    """Two overlapping cambered panels, ending in ten separate primaries."""
    pearl, shade = _tones()
    m = _Model()
    m.rng.seed(1173+i+7*s)
    length = SPAN[i]
    river = _natural()
    if i < 2:
        # Upper and lower surfaces of the leading edge and secondary coverts.
        for k in range(9):
            f = k/8
            x = s*(length*f + (2*f-1)*.017)
            y = -.026 + .027*(f if i==0 else 1-f)
            edge = .106+.022*sin(pi*f)
            for j in range(16):
                a = tau*j/16
                t = .5-.5*cos(a)
                m.v.append(Vector((x,y+t*edge,.011*sin(a)-.016*t*t)))
                value = .99-.17*t
                if river:
                    # Fade the leading panel into the overlap with the vanes.
                    value *= .943-.177*t-.04*(2*f-1)**2
                m.c.extend((*_tint(pearl if j<8 else shade,value),1))
                if k:
                    n = len(m.v)-1
                    p = n+1 if j<15 else n-15
                    face = (n-16,n,p,p-16)
                    m.f.append(face if s==1 else face[::-1])
        for k in range(12):
            t = k/11
            x = s*length*t
            edge = .197 + .011*sin(pi*t) - i*.021*t
            # Adjacent rows fan across each joint under the coverts.
            flare = .052*(2*t-1)**3
            _feather(m,(x,.034,.001),(x+s*flare*.51,.122,-.013),
                     (x+s*flare,edge+m.rng.uniform(-.006,.004),-.04-.007*t),
                     (1,0,0),.021,pearl)
            _feather(m,(x,.002,.009),(x+s*flare*.19,.071,.021),
                     (x+s*flare*.74,edge*.76,-.021),(1,0,0),.019,pearl)
            _feather(m,(x,.012,-.008),(x+s*flare*.18,.071,-.02),
                     (x+s*flare*.67,edge*.71,-.031),(1,0,0),.019,pearl)
    else:
        for k in range(10):
            t = k/9
            r = length*(1-.89*t**1.87)
            y = -.033+.201*t
            _feather(m,(-s*.021,.102*t,.001),(s*r*.73,y*.62-.021,.013-.037*t),
                     (s*r,y,-.023-.026*t+.007*sin(k*2)),(0,1,0),.033+.013*t,pearl)
        for k in range(12):
            t = k/11
            x = length*(.71-.69*t**1.74)
            _feather(m,(-s*.021,.078*t,.007),(s*x*.64,.063*t,.019),
                     (s*x,-.024+.162*t,.001-.031*t),(0,1,0),.027+.009*t,pearl)
    for v in m.v:
        v.y -= .052
    return m


def _bind(name, parent, model=None, eye=False):
    mesh = bpy.data.meshes.get(name)
    if not mesh:
        mesh = model().build(name)
        mesh.materials[0] = _surface(eye)
    part = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(part)
    part.parent = parent
    part.rotation_mode = 'QUATERNION'
    return part


def _perch(aim):
    """Find an exposed patch of low slope on the scanned stone, near the aim."""
    x, y, z = aim
    stones = [(o,o.matrix_world.inverted()) for o in bpy.context.scene.objects
              if o.name.startswith('rock_moss') and
              abs(o.location.x-x)<3.6 and abs(o.location.y-y)<3.6]
    if not stones:
        return Vector(aim)
    def top(a,b):
        h = -10
        for ob,inv in stones:
            ok, point, normal, index = ob.ray_cast(inv @ Vector((a,b,3)), (0,0,-1))
            if ok:
                h = max(h,(ob.matrix_world @ point).z)
        return h
    best, score = Vector(aim), -10
    for i in range(-11,12):
        for j in range(-10,11):
            a, b = x+.049*i, y+.043*j
            h = top(a,b)
            value = .54*h-.43*((a-x)**2+(b-y)**2)
            if h<.06 or value<score:
                continue
            sample = [top(a+u,b+v) for u,v in ((.037,0),(-.037,0),(0,.037),(0,-.037))]
            value -= 2.74*(max(sample)-min(sample))
            if value > score:
                score, best = value, Vector((a,b,h+.002))
    return best


def _smooth(t,a,b):
    u = min(1.,max(0.,(t-a)/(b-a)))
    return u*u*(3-2*u)


def _path(points,t):
    # Time-weighted Hermite interpolation. Zero velocity at the landing stone.
    if t <= points[0][0]:
        return points[0][1].copy()
    if t >= points[-1][0]:
        return points[-1][1].copy()
    for i in range(len(points)-1):
        a,p = points[i]
        b,q = points[i+1]
        if a<=t<=b:
            u = (t-a)/(b-a)
            start,r = points[max(0,i-1)]
            end,s = points[min(i+2,len(points)-1)]
            m = (q-r)*((b-a)/(b-start)) if i else Vector(ZERO)
            n = (s-p)*((b-a)/(end-a)) if i+2<len(points) else Vector(ZERO)
            return p+u*(m+u*(3*(q-p)-2*m-n+u*(m+n-2*(q-p))))


def _routes(index,scale):
    """A short hop to an empty paddy, followed by a low turn over the pool."""
    wade = .119 + scale*ANKLE - .039
    first = Vector(((4.32,96.11),(5.72,95.26),(7.34,94.43))[index]+(wade,))
    rest = Vector(((-8.25,104.12),(-6.68,104.93),(-5.08,105.57))[index]+(wade,))
    start = (73.42,74.97,77.17)[index]
    end = start+3.34+.14*index
    one = [(start,first)]
    for f,d,z in [(.11,.05,.89),(.31,.29,1.58),(.59,.64,1.36),
                  (.82,.91,.97),(.942,.989,.56)]:
        p = first.lerp(rest,d)
        # Clear the walker in both camera views. The first pair gain
        # height, the third takes a longer, lower arc nearer the rice.
        arch = sin(d*pi)
        p.y -= (-.13,.12,4.57)[index]*arch
        p.z = z+(1.48,1.81,-.02)[index]*arch**.85
        one.append((start+f*(end-start),p))
    one.append((end,rest))

    if bpy.context.scene.get('willow_landing'):
        # Turn around the island instead of passing through the new tree.
        # The low glide is in front of the steps. The last bird lands on
        # a separate stone beyond the leaping fish.
        lead=[(81.24,rest),(81.89,(-9.69,101.77,2.81)),(82.79,(-11.82,97.89,3.94)),
              (83.76,(-14.54,93.55,2.52)),(84.83,(-19.24,92.61,1.56)),
              (86.12,(-25.47,92.9,1.08)),(87.18,(-30.73,93.41,.89)),
              (88.15,(-34.56,96.17,1.07)),(88.85,(-35.85,99.19,1.28))]
        follow=[(83.04,rest),(83.62,(-8.97,102.68,2.87)),(84.64,(-10.765,98.55,4.37)),
                (85.86,(-14.69,92.16,2.67)),(86.97,(-20.31,91.72,1.78)),
                (88.11,(-26.53,92.05,1.43)),(89.37,(-32.59,94.1,1.03)),
                (90.4,(-35.21,98.77,1.12)),(90.96,(-35.68,101.38,1.45))]
        far=[(85.61,rest),(86.31,(-8.21,103.47,1.64)),(87.31,(-11.77,101.87,2.17)),
             (88.04,(-14.18,101.65,1.68)),(88.76,(-16.81,101.34,1.1)),(89.36,(-17.94,102.83,1.04))]
        two=[(t,Vector(p)) for t,p in (lead,follow,far)[index]]
        perch=_perch(((-35.77,100.7,.35),(-35.14,103.04,.3),(-17.6,104.31,.35))[index])
        perch.z += scale*(ANKLE+.0016)
        t,prev=two[-1]
        flare=prev.lerp(perch,.76)
        flare.z=perch.z+.238
        two.extend([(t+.352,flare),(t+.622,perch)])
        return one,two

    perch = _perch(((-27.12,103.43,.61),(-24.21,104.82,.71),(-21.0,104.18,.48))[index])
    perch.z += scale*(ANKLE+.0016)
    start = (82.76,84.26,85.91)[index]
    turn = (1.34,1.61,1.96)[index]
    two = [(start,rest)]
    p = rest.lerp(Vector((-13.5,100.52,0)),.19)
    p.z = 1.19
    two.extend([(start+.35*turn,p),
                (start+turn*.71,Vector((-11.39,100.67,1.897))),
                (start+turn,Vector((-13.72,101.52+.025*index,2.217))),
                (start+turn+.26,Vector((-15.21,102.01,2.036)))])
    # Follow the open channel between the tree and bamboo. The lead bird passes furthest
    # from the camera. The last turns early to settle on the near-right rock.
    passes = (
        [( .69,-17.81,101.73,1.41),(1.36,-21.8,100.97,.875),
         (1.88,-24.57,101.18,.916),(2.21,-25.91,102.07,1.11)],
        [( .72,-17.64,100.97,1.42),(1.35,-21.47,99.98,.783),
         (1.8,-23.43,100.49,.942),(2.23,-24.15,102.84,1.38)],
        [( .65,-17.06,101.17,1.29),(1.29,-20.17,99.84,.695),
         (1.68,-21.37,101.11,.782),(2.,-21.47,102.73,.89)],
    )
    for dt,x,y,z in passes[index]:
        two.append((start+turn+dt, Vector((x,y,z))))
    t,prev = two[-1]
    flare = prev.lerp(perch,.79)
    flare.z = perch.z + .225
    two.extend([(t+.274,flare),(t+.513,perch)])
    return one,two


def _basis(x,y):
    x = Vector(x).normalized()
    z = x.cross(Vector(y)).normalized()
    return Matrix((x,z.cross(x),z)).transposed().to_quaternion()


def _key(ob,f,pos,quat,scale=None):
    if quat.dot(ob.rotation_quaternion)<0:
        quat = -quat
    ob.location = pos
    ob.rotation_quaternion = quat
    ob.keyframe_insert('location',frame=f)
    ob.keyframe_insert('rotation_quaternion',frame=f)
    if scale is not None:
        ob.scale = scale
        ob.keyframe_insert('scale',frame=f)


def _stroke(frame,wings,s,phase,open_wing,power,bank):
    origin = Vector((s*.043,-.034+.051*open_wing,.031))
    for i,obj in enumerate(wings):
        # The elbow leads the wrist. The distal feathers flex back during
        # recovery. As the bird settles, fold these three links in a Z.
        angle = phase-(0,.339,.87)[i]
        recovery = max(0,-sin(angle))
        elevation = (.154,.117,.046)[i]+power*((.942,.918,.86)[i]*cos(angle)
                                     - (0,.08,.29)[i]*recovery)+.13*s*bank
        sweep = (.14,-.168,-.026)[i]+power*recovery*(.043,-.067,.329)[i]
        tangent = (cos(elevation)*cos(sweep),s*sin(sweep)*cos(elevation),s*sin(elevation))
        flying = _basis(tangent,(0,1,-.031+power*.23*cos(angle+.82)))
        closed = _basis(((.197,.113,-.211)[i],s*(1,-1,1)[i],s*(-.022,-.044,-.111)[i]),
                        (.09*s,0,-1))
        # Interpolate the leading edge separately from the chord to avoid
        # spinning a folding outer wing through the body.
        e = open_wing
        axis = (closed @ Vector((1,0,0))).lerp(flying @ Vector((1,0,0)),e).normalized()
        chord = (closed @ Vector((0,1,0))).lerp(flying @ Vector((0,1,0)),e)
        q = _basis(axis,chord)
        extent = .78+.22*e
        _key(obj,frame,origin,q,(extent,.35+.65*e,.66+.34*e))
        origin += s*SPAN[i]*extent*axis


def _act(root,neck,head,legs,wings,routes,index):
    one,two = routes
    rate = (2.87,3.03,3.17)[index]
    for f in range(1591,2581):
        t = (f-1)/24
        # Sample slowly while wading, on every frame during the two flights.
        if f%5 and (t<one[0][0]-.6 or one[-1][0]+.56<t<two[0][0]-.6 or
                    t>two[-1][0]+.7):
            continue
        path = one if t < .5*(one[-1][0]+two[0][0]) else two
        start,stop = path[0][0],path[-1][0]
        age,left = t-start,stop-t
        p = _path(path,t)
        clock = min(stop-.125,max(start+.125,t))
        a,b,c = [_path(path,clock+d) for d in (-.112,0,.112)]
        direction = c-a
        airborne = _smooth(age,0,.29)*_smooth(left,0,.35)
        yaw = atan2(direction.x,-direction.y)
        if one[-1][0]<t<two[0][0]:
            # A wading bird turns to face the second flight.
            inbound = one[-1][1]-one[-2][1]
            outbound = two[1][1]-two[0][1]
            h = atan2(inbound.x,-inbound.y)
            diff = atan2(outbound.x,-outbound.y)-h
            yaw = h+diff*_smooth(t,one[-1][0]+.57,two[0][0]-.7)
        spread = _smooth(age,-.205,.031)*_smooth(left,-.298,.007)
        bank = max(-.473,min(.473,(b-a).cross(c-b).z*3.65))*airborne
        # A short, shallow glide over the brightest water reflection.
        low = _smooth(age,1.12,1.64)*_smooth(left,.51,1.01)
        if path is two:
            low *= _smooth(p.x,-16.5,-20.4)
        steady = .74-(.605,.659,.689)[index]*low
        phase = tau*(rate*age+.148*sin(2.3*age)+.074*sin(.92*age))
        force = max(steady,_smooth(age,.76,.26),.91*_smooth(left,.74,.26))
        phase *= _smooth(age,0,.139)
        # Pitch up to arrest the descent. The tips fan above the feet and
        # finish on the recovery stroke, clear of the bank.
        braking = _smooth(left,.29,.052)
        phase = phase + braking*(tau*round(rate*(stop-start-.145))-phase)
        power = force*_smooth(left,-.194,.041)
        pitch = -(.136*exp(-((age-.31)/.31)**2)*_smooth(age,-.028,.164)
                    +.246*exp(-((left-.24)/.24)**2)*_smooth(left,-.014,.14))
        p.z -= .031*cos(phase-.68)*airborne*force
        pulse = _smooth(age,-.26,-.075)*_smooth(age,.075,-.055)
        p.z -= .035*pulse
        q = Quaternion((0,0,1),yaw) @ Quaternion((0,1,0),bank) @ Quaternion((1,0,0),pitch)
        _key(root,f,p,q)
        for s,pair in zip((-1,1),wings):
            _stroke(f,pair,s,phase,spread,power,bank)

        folded = _smooth(age,.058,.62)*_smooth(left,.15,.92)
        glance = sin(t*2.63+index)+.41*sin(t*4.86+index)
        alert = (1-folded)*(.079*glance+.287*pulse)
        base = Vector((0,-.091,.008))
        for j,part in enumerate(neck):
            bend = (.462,-.307,.288)[j] + folded*(.967,-.846,.861)[j] + alert*(1,-.62,.83)[j]
            nq = Quaternion((1,0,0),bend)
            _key(part,f,base,nq)
            base += nq @ Vector((0,0,.086))
        watch = (.75,-.49,.91)[index]*_smooth(t,two[-1][0]+.12,two[-1][0]+.85)
        look = Quaternion((0,0,1),.31*glance*(1-folded)+watch)
        level = Quaternion((0,1,0),-bank*.68) @ Quaternion((1,0,0),-pitch+.053+.14*alert)
        _key(head,f,base,look @ level)

        trail = _smooth(age,.06,.52)*_smooth(left,.19,.68)
        hinge = .23*(1-trail)+.389*pulse
        base = Vector((0,.029,-.019))
        for j,obj in enumerate(legs):
            if j<2:
                lean = 1.523*trail + hinge*(2*j-1)
            else:
                lean = -3.216*trail
            leg = Quaternion((1,0,0),lean)
            _key(obj,f,base,leg)
            if j<2:
                base += leg @ Vector((0,0,-LIMB[j]))
    for part in [root,*root.children]:
        ad = part.animation_data
        if ad:
            for curve in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
                for k in curve.keyframe_points:
                    k.interpolation = 'LINEAR'


def build():
    """Build the three birds in the scene's root collection, return their rigs."""
    birds = []
    bpy.context.view_layer.update()
    for i,scale in enumerate((1.024,.927,.984)):
        root = _empty('白鹭 · '+('引飞','相随','归池')[i],ZERO)
        root.rotation_mode = 'QUATERNION'
        root.scale = (scale,)*3
        _bind('白鹭 · 躯干与尾羽',root,_body)
        neck = [_bind('白鹭 · 颈'+str(k+1),root,lambda:_neck(k)) for k in range(3)]
        head = _bind('白鹭 · 头冠与喙',root,_head)
        _bind('白鹭 · 眼',head,_eyes,True)
        legs = [_bind('白鹭 · '+name,root,lambda:_legs(k))
                for k,name in enumerate(('胫','跗','趾'))]
        wings = [[_bind('白鹭 · '+('左' if s<0 else '右')+name,root,lambda:_wing(s,k))
                  for k,name in enumerate(('肩翼','次级飞羽','初级飞羽'))] for s in (-1,1)]
        routes = _routes(i,scale)
        _act(root,neck,head,legs,wings,routes,i)
        birds.append(root)
    return birds

"""The village flock. Metres, 24 fps. All birds face local -Y.
The articulated parts are keyed directly for both Cycles and Metal.
"""
from math import cos, sin, pi, tau, acos, atan2, floor, sqrt
from random import Random
from functools import lru_cache

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from livestock import _Model, _tint, _empty, _part, _bird_body, _bird_tail, BLACK

X, Y, Z = Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
ORIGIN = Vector((0,0,0))
# Body, saddle, hackles, sickles. A red rooster and a silver duckwing.
PLUMAGE = (
    ((.061,.044,.027),(.544,.114,.021),(.87,.32,.046),(.013,.071,.08)),
    ((.028,.043,.057),(.228,.063,.028),(.876,.773,.552),(.015,.062,.048)),
    ((.451,.281,.115),(.477,.233,.082),(.81,.532,.271),(.116,.062,.035)),
    ((.623,.507,.371),(.508,.426,.258),(.79,.655,.455),(.192,.108,.048)),
    ((.206,.081,.036),(.347,.117,.036),(.591,.243,.075),(.066,.041,.031)),
)
GOLD = (.704,.361,.078)
RED = (.657,.026,.019)
SHANK = (.118,.112)
TOE = .012



def _plume(m,base,mid,tip,span,width,color,pointed=False):
    """A twisted shaft, an unequal pair of webs, and broken distal barbs."""
    p,q,r=map(Vector,(base,mid,tip))
    across=Vector(span).normalized()
    dist=(p-r).length
    n=15 if dist>.17 else 10 if dist>.074 else 7
    lean=m.rng.uniform(-.17,.17)
    curl=m.rng.uniform(-.47,.47)
    shade=m.rng.uniform(.78,1.24)
    for i in range(n+1):
        # Denser final rings avoid a squared-off feather tip in silhouette.
        t=.5-.5*cos(pi*i/n)
        axis=(q-p).lerp(r-q,t).normalized()
        normal=axis.cross(across).normalized()
        lateral=normal.cross(axis)
        centre=p.lerp(q,t).lerp(q.lerp(r,t),t)
        width_at=width*(.004+sin(pi*t)**(.85 if pointed else .54))*(.83+.35*t)
        for side in (-1,0,1):
            x=side*width_at*(1+side*lean)
            if side and .48<t<.99:
                x*=m.rng.uniform(.88,1.07)
            v=centre+lateral*x+normal*(curl*t*x-.138*abs(x))+axis*(abs(x)*.122)
            value=shade*(.84+.27*t)*(.83 if side<0 else 1.02 if side else 1.12)
            m.v.append(v)
            m.c.extend((*_tint(color,value),1))
        if i:
            k=len(m.v)-3
            m.f.extend(((k-3,k,k+1,k-2),(k-2,k+1,k+2,k-1)))


def _neck(m,length,rooster,palette):
    body,copper,hackle,ink=palette
    m.loft([(0,.006,-.018,.069,.071),(0,.012,.016,.08,.073),
            (0,.018,.075,.064,.058),(0,.009,length*.74,.049,.048),
            (0,0,length,.032,.034)],hackle,18,body)
    # Uneven lancets trail down the side of the neck across the breast.
    # Shorter upper layers overlap them. The bottom row blends into the bib.
    for row,n in enumerate((71,67,58,46,42)):
        for i in range(n):
            a=(i+.38*row)*tau/n+m.rng.uniform(-.035,.035)
            out=Vector((cos(a),sin(a),0))
            tangent=out.cross(Z)
            z=(.39+row*.143+m.rng.uniform(-.058,.058))*length
            base=Vector((0,.012,z))+out*(.032+.007*(4-row))
            reach=length*m.rng.uniform(.48,.72)*(1.-.098*row)
            radius=.105-.014*row
            # The lower tips sweep towards the tail, leaving a soft
            # irregular edge instead of a straight line around the neck.
            end=Vector((0,.031+.009*sin(3*a),z-reach))+out*radius
            end+=tangent*m.rng.uniform(-.012,.012)
            w=m.rng.uniform(.006,.010)+.0008*(4-row)
            tone=_tint(hackle,m.rng.uniform(.69,1.23))
            if row==0:
                tone=tuple(.45*c+.55*b for c,b in zip(tone,body))
            if m.rng.random()<.115:
                tone=tuple(.39*c+.61*d for c,d in zip(tone,ink))
            mid=base.lerp(end,.47)+out*m.rng.uniform(.017,.034)
            _plume(m,base,mid,end,tangent,w,tone,True)
            if rooster and row<4:
                _plume(m,base+out*.004,mid+out*.002,end+out*.001,
                       tangent,w*.11,_tint(tone,.37),True)
                # Catch-light on fine trailing filaments at the tip.
                for sign in (-1,1):
                    p=base.lerp(mid,.67).lerp(mid.lerp(end,.67),.67)
                    _plume(m,p+tangent*sign*w*.65,
                           mid.lerp(end,.86)+tangent*sign*w*.42+out*.006,
                           end+tangent*sign*.003-Z*m.rng.uniform(.004,.018),
                           tangent,.0012,_tint(tone,1.23),True)


def _mantle(m,male,breast,palette):
    _bird_body(m,male,breast,palette,False)
    if not male:return
    body,copper,hackle,ink=palette
    # Pointed saddle feathers hide the join between the covert rows,
    # the fluffy flank, and the long sickle feathers of the rooster.
    for sign in (-1,1):
        for i in range(132):
            t=m.rng.uniform(0,1)
            a=m.rng.uniform(.0,1.37)
            side=Vector((sign*cos(a),0,-sin(a)))
            x=sin(a)*sign
            y=-.045+.148*t
            z=breast+.126*cos(a)+.172*y
            p=Vector((.102*x,y,z))
            q=Vector((.146*x+.008*sign,y+.054,z+.018-.035*sin(a)))
            r=Vector((.101*x+.017*sign,y+.104,z-.05-.042*t))
            tone=_tint(copper if t>.44 else body,m.rng.uniform(.48,1.06))
            _plume(m,p,q,r,side,.009,tone,True)


def _face(m,rooster,palette,variant):
    hackle = palette[2]
    comb = (1.02,.89,.56,.51,.44)[variant]
    m.oval((0,.001,.001),(.042,.051,.043),hackle,sides=22)
    for i in range(94):
        a = 2.39996*i
        t = i/94
        x,y = cos(a),sin(a)
        radius = .039*sqrt(max(0.,1-(.83-1.52*t)**2))
        z = .034-.063*t
        p = (x*radius,.007+y*radius,z)
        _plume(m,p,(.052*x,.013+.048*y,z-.006),
               (.041*x,.033+.038*y,z-.029),(-y,x,.12),
               .006,_tint(hackle,m.rng.uniform(.86,1.28)),True)
    # Soft lobes at the comb base connect the serrations without gaps.
    m.loft([(0,-.046,.019,.003,.006),(0,-.026,.038,.011*comb,.015),
            (0,.002,.041,.012*comb,.019*comb),(0,.034,.037,.009*comb,.021*comb),
            (0,.059,.031,.005*comb,.009*comb)],RED,14)
    for i in range(6):
        y = (i-2.3)*.0153
        h = .036+(.052-.006*abs(i-2))*comb*m.rng.uniform(.9,1.14)
        m.loft([(0,y,.035,.01*comb,.013),
                (.002*sin(i),y+.006,.039+.014*comb,.009*comb,.012),
                (.004*cos(i),y+.01+i*.002,h-.006,.004*comb,.005),
                (.005*cos(i),y+.012+i*.002,h,.0018,.002)],RED,10)
    m.loft([(0,-.028,.002,.022,.015),(0,-.056,-.004,.015,.013),
            (0,-.081,-.012,.008,.008),(0,-.091,-.026,.001,.001)],
           lambda t,a,p:_tint(GOLD,1.26-.59*t),14)
    for s in (-1,1):
        m.oval((s*.033,-.013,-.004),(.0107,.033,.026),RED,-.29,16)
        m.oval((s*.041,.004,-.019),(.005,.011,.014),
               (.694,.473,.257) if variant in (1,3) else _tint(RED,.76))
        m.oval((s*.015,-.057,-.002),(.0012,.0043,.0018),(.121,.064,.039),-.24)
        m.oval((s*.041,-.016,.009),(.0045,.0103,.0096),(.197,.057,.024))
        m.oval((s*.04,-.016,.017),(.005,.014,.0037),_tint(RED,1.15),.13)


def _eyes(m):
    for s in (-1,1):
        m.oval((s*.044,-.016,.009),(.0039,.0084,.0084),BLACK,sides=16)
        m.oval((s*.046,-.016,.009),(.003,.007,.007),(.524,.246,.047),sides=16)
        m.oval((s*.048,-.017,.009),(.0019,.0051,.0051),(.004,.005,.005),sides=16)
        m.oval((s*.05,-.018,.011),(.00084,.0012,.0012),(.994,.967,.902),sides=8)


def _throat(m,rooster):
    comb = 1 if rooster else .63
    for s in (-1,1):
        m.loft([(s*.012,0,.006,.008,.01),(s*.014,-.008,-.013,.01,.018),
                (s*.016,-.001,-.049*comb,.011,.021*comb),
                (s*.014,.004,-.073*comb,.003,.008)],_tint(RED,.84),14)


def _wing(m,s,distal,palette):
    body,copper,hackle,ink = palette
    # Rows of coverts approach the wrist from both sides. The underside
    # is exposed as a bird lifts its wing and folds it over its back.
    if distal:
        for i in range(12):
            t = i/11
            length = .210-.165*t**1.72+.014*sin(6*t)+m.rng.uniform(-.008,.009)
            end = Vector((s*length,-.021+.163*t,-.018-.026*t+.007*cos(i)))
            shade = tuple(a*(.89+.34*t)+.165*b for a,b in zip(ink,copper))
            _plume(m,(-s*.031,-.031+.091*t,0),
                   (s*length*.71,-.051+.164*t,.008-.03*t),
                   end,(s*(-.58*t),1,.03),.027+.017*t,shade,False)
            for face in (-1,1):
                _plume(m,(-s*.036,.064*t,.002*face),
                       (s*length*.49,.051*t,.018*face),end*.67+Z*.002*face,
                       (s*(-.56*t),1,.03),.029,
                       _tint(copper,.68+.14*sin(22*t)),False)
        return
    # Taper both ends of the shoulder at the attachment. The shaft of
    # each secondary points aft. Its tip fans out beyond the soft web.
    for i in range(16):
        t = .5-.5*cos(pi*i/15)
        x = s*(.191*t-.022)
        for k in range(16):
            a = tau*k/16
            w = .04+.96*sin(pi*t)**.31
            y = .027-.072*cos(a)*w
            z = .022*sin(a)*w-.083*y
            m.v.append(Vector((x,y,z)))
            m.c.extend((*_tint(copper,m.rng.uniform(.8,1.05)),1))
            if i:
                j=len(m.v)-1
                b=j+1 if k<15 else j-15
                f=(j-16,j,b,b-16)
                m.f.append(f if s>0 else f[::-1])
    for i in range(18):
        t = (i+m.rng.uniform(-.24,.24))/17
        x = s*(.153*t-.008)
        _plume(m,(x,-.021,.006),(x+s*.024,.074,-.015),
               (x+s*(.082*t-.01),.151+.027*sin(pi*t)-.018*t+m.rng.uniform(-.009,.009),-.037+.011*cos(i)),
               (1,-.18*s,.02),.026,_tint(ink,.81+.5*t),False)
    for face in (-1,1):
        for k in range(5):
            for i in range(15):
                t = (i+m.rng.uniform(-.24,.24))/14
                x = s*(.15*t-.01)
                y = -.039+.022*k+.016*m.rng.random()
                dz = .009+.012*max(0,sin(pi*t))+.004*sin(.63*k)
                z = dz*face-.105*y
                shade = _tint(copper,.61+.63*m.rng.random())
                if (k==4 and i>5) or (k==3 and i>10):
                    shade = _tint(ink,.9+.5*m.rng.random())
                _plume(m,(x,y,z-.008*face),(x+s*.019,y+.023,z+.019*face),
                       (x+s*(.038+.013*t),y+.062+m.rng.uniform(-.014,.014),z-.009*face),
                       (1,-.38*s,.09),.012,shade,False)


def _tail(m,male,breast,palette):
    if not male:
        _bird_tail(m,male,breast,palette)
        return
    body,copper,hackle,ink = palette
    for sign in (-1,1):
        for i in range(15):
            t = i/14
            x = sign*(.012+.075*t)
            jitter = m.rng.uniform(-.035,.026)
            base = Vector((x*.42,.083,.06))
            mid = Vector((x*.79,.198+.61*jitter,.423-.148*t+.49*jitter))
            end = Vector((x*1.14,.39-.096*t+jitter,.035+.14*t+jitter))
            pigment = _tint(ink,m.rng.uniform(.72,1.56))
            _plume(m,base,mid,end,(sign*.87,-.19,.81),.032,pigment,i<4)
            # Overlapping iridescent webs make a gently irregular sickle.
            if i<10:
                p=Vector((x*1.07,.225,.446-.154*t+jitter))
                q=Vector((x*1.64,.392-.119*t+jitter,-.081+.174*t+jitter))
                _plume(m,base,p,q,(sign*.8,.26,.64),.026,pigment,False)
                if i%3:
                    _plume(m,base,p+Z*.006,q-Z*.019,
                           (sign*.74,.27,.68),.0024,_tint(pigment,1.61),True)
            for j in range(3):
                f = .053*j
                _plume(m,(x*.53,.031,.069),(x*1.19,.121,.222-f-.061*t),
                       (x*1.38,.212+.044*t,.139-.139*t-f),
                       (sign*.72,-.16,.96),.014,_tint(copper,1.07-.17*j),True)


def _limb(m,upper,coat):
    if upper:
        m.loft([(0,0,-.006,.046,.047),(0,0,.044,.042,.043),
                (0,0,.084,.025,.027),(0,0,.112,.012,.012)],coat,14)
        m.oval((0,0,SHANK[0]),(.012,.013,.012),GOLD)
    else:
        m.loft([(0,0,-.006,.009,.01),(0,0,.032,.008,.009),
                (0,0,.093,.006,.0065),(0,0,SHANK[1],.008,.008)],GOLD,10)
        for i in range(12):
            z = .01+i*.0075
            w = .009-.00021*i
            m.oval((0,0,z),(w,w*1.05,.0018),_tint(GOLD,.76),sides=6)


def _toes(m,s):
    m.oval((0,0,.011),(.01,.015,.009),GOLD)
    for i in (-1,0,1,2):
        if i==2:
            x,y = -.008*s,.034
        else:
            x,y = i*.034,-.069+.017*abs(i)
        m.loft([(0,0,.013,.005,.006),(x*.36,y*.36,.007,.004,.005),
                (x*.83,y*.83,.005,.0032,.004),(x,y,.004,.003,.003)],GOLD,8)
        m.loft([(x,y,.005,.003,.003),(1.08*x,1.08*y,.005,.002,.002),
                (1.15*x,1.15*y,.001,.00051,.0005)],(.437,.218,.062),6)


def _build(i):
    male = i<2
    size = (1.,.947,.92,.876,.986)[i]
    palette = PLUMAGE[i]
    name = ('雄鸡 · 赤羽','雄鸡 · 银颈','母鸡 · 麻黄','母鸡 · 米白','母鸡 · 褐羽')[i]
    root = _empty(name,(0,0,0))
    root.rotation_mode = 'QUATERNION'
    root.scale = (size,)*3
    def part(key,fn,*args,parent=None):
        model = _Model()
        model.rng.seed(337+i*199+len(key))
        fn(model,*args)
        o = _part(parent or root,name+' · '+key,model,ORIGIN)
        o.rotation_mode='QUATERNION'
        return o
    length = .219 if male else .169
    body = part('躯干',_mantle,male,.019,palette)
    tail = part('尾羽',_tail,male,.019,palette)
    neck = part('颈羽',_neck,length,male,palette)
    head = part('头冠',_face,male,palette,i)
    eyes = part('眼珠',_eyes,parent=head)
    eye_material=bpy.data.materials.get('雄鸡 · 琥珀眼')
    if eye_material is None:
        eye_material=eyes.data.materials[0].copy()
        eye_material.name='雄鸡 · 琥珀眼'
        nodes=eye_material.node_tree.nodes
        bs=nodes.get('Principled BSDF')
        eye_material.node_tree.links.new(next(n for n in nodes if n.type=='VERTEX_COLOR').outputs[0],bs.inputs[0])
        bs.inputs['Roughness'].default_value=.18
        eye_material.node_tree.links.remove(bs.inputs['Normal'].links[0])
    eyes.data.materials[0]=eye_material
    wattles = part('肉垂',_throat,male,parent=head)
    wattles.location=(0,-.022,-.017)
    jaw = part('下喙',lambda m:m.loft([(0,-.028,-.009,.018,.008),
                (0,-.061,-.016,.011,.005),(0,-.085,-.022,.001,.001)],_tint(GOLD,.73),11),parent=head)
    wings,legs = [],[]
    for s,label in ((-1,'左'),(1,'右')):
        wings.append((part(label+'肩翼',_wing,s,False,palette),part(label+'飞羽',_wing,s,True,palette)))
        legs.append((part(label+'胫',_limb,True,palette[0]),part(label+'跗',_limb,False,palette[0]),
                     part(label+'足',_toes,s)))
    return root,body,tail,neck,head,eyes,wattles,jaw,wings,legs


def _pulse(t,centre,radius):
    return .5+.5*cos(pi*min(1.,abs((t-centre)/radius)))


def _mix(t):
    t = max(0.,min(1.,t))
    return t*t*(3-2*t)


def _route(i):
    # Raise two separate gatherings of grain. Across the dialogue the birds
    # stay on the shoulders of the path, behind the three standing actors.
    hero = [
        [(2573,-.13,111.54,1.75),(2589,.099,111.597,1.58),(2601,.111,111.596,1.59),
         (2612,.066,111.594,1.53),(2623,.110,111.587,1.59),(2631,.1785,111.594,1.597),
         (2639,.059,111.575,1.59),(2647,.099,111.559,1.65),(2654,.172,111.566,1.674),
         (2663,.036,111.55,1.63),(2679,.162,111.603,1.49),(2694,.192,111.59,1.28)],
        [(2573,1.246,111.73,-1.38),(2595,.861,111.625,-1.52),(2601,.868,111.62,-1.49),
         (2611,.91,111.578,-1.64),(2623,.849,111.595,-1.55),(2631,.791,111.62,-1.46),
         (2641,.925,111.641,-1.52),(2647,.859,111.64,-1.5),(2655,.7845,111.638,-1.45),
         (2663,.973,111.675,-1.36),(2675,1.163,111.75,-1.71),(2694,1.316,111.89,-1.1)],
        [(2573,1.155,112.651,-.39),(2602,1.062,112.439,-.46),(2615,1.039,112.356,.39),
         (2627,1.372,112.475,1.988),(2648,1.762,112.748,2.162),(2665,1.685,112.836,3.91),
         (2694,1.514,112.818,4.91)],
        [(2573,-.897,112.039,.43),(2600,-.735,111.894,1.13),(2619,-.83,111.868,.16),
         (2636,-1.149,111.892,-1.36),(2658,-1.256,112.008,-2.1),(2694,-1.122,112.34,-3.58)],
        [(2573,1.92,111.25,-1.03),(2601,1.772,111.19,-.717),(2625,1.811,111.061,.56),
         (2648,2.08,111.339,2.26),(2663,2.12,111.473,2.8),(2694,1.98,111.678,3.78)],
    ][i]
    quiet = [
        [(4415,-1.226,111.661,1.22),(4457,-.93,111.56,1.59),(4495,-.679,111.765,2.3),
         (4532,-.713,111.921,3.34),(4578,-.852,112.14,3.96),(4614,-.84,112.149,3.55)],
        [(4415,2.31,112.255,-.34),(4468,2.139,112.037,-.6),(4508,2.084,111.776,-.38),
         (4546,2.171,111.573,.61),(4573,2.236,111.517,1.17),(4614,2.292,111.488,.62)],
        [(4415,.614,112.74,-.48),(4457,.505,112.581,-.97),(4501,.437,112.536,-1.91),
         (4550,.389,112.666,-3.28),(4614,.444,112.718,-4.77)],
        [(4415,-2.55,111.54,.42),(4452,-2.452,111.356,.56),(4493,-2.378,111.26,.16),
         (4539,-2.44,111.188,-.46),(4614,-2.611,111.21,-1.45)],
        [(4415,-.721,112.834,.51),(4472,-.608,112.727,.94),(4508,-.596,112.65,.38),
         (4554,-.644,112.732,-2.43),(4614,-.796,112.812,-3.52)]
    ][i]
    x,y,a=hero[0][1:]
    endx,endy,enda=hero[-1][1:]
    # Loops before and after the hero beat give each bird its own patch.
    travel=[]
    for first,last,step,cx,cy,angle in [(1560,2535,51+i*3,x,y,a),
                                        (2736,3690,57+i*4,endx,endy,enda),
                                        (3725,4411,62+i*3,*quiet[0][1:])]:
        for f in range(first,last,step):
            t=f/step+i*4.61
            travel.append((f,cx+.219*sin(t),cy+.191*cos(t*1.41),angle+.89*cos(t*1.27)))
    stops=sorted(travel+hero+quiet)
    def point(f):
        if f<=stops[0][0]:return stops[0][1:]
        for (start,x,y,a),(end,u,v,b) in zip(stops,stops[1:]):
            if f<=end:
                w=_mix((f-start)/(end-start))
                return x+(u-x)*w,y+(v-y)*w,a+atan2(sin(b-a),cos(b-a))*w
        return stops[-1][1:]
    return lru_cache(None)(point)


def _support(f,s,i,route,g,size):
    # Keep the planted toe in world space. Lift only one foot at a time.
    cycle=(9,9,8,10,10)[i] if 2560<=f<=2710 else 14+i
    shift = (i*3)+(.5*cycle if s>0 else 0.)
    t=(f+shift)/cycle
    k=floor(t)
    u=max(0.,(t-k-.536)/.464)
    def step(k):
        x,y,a=route((k+.27)*cycle-shift)
        offset=Quaternion(Z,a)@Vector((s*.046,-s*.021,0))*size
        return Vector((x+offset.x,y+offset.y,0)),a
    p,a=step(k)
    q,b=step(k+1)
    amount=min(1.,(p-q).length/.075)
    c=p.lerp(q,_mix(u))
    rise=sin(pi*u)**1.31*amount
    yaw=a+atan2(sin(b-a),cos(b-a))*_mix(u)
    c.z=g(c.x,c.y)-.001+.05*rise*size
    return c,yaw,rise


def _twist(axis,reference):
    z = axis.normalized()
    y = z.cross(reference).normalized()
    return Matrix((y.cross(z),y,z)).transposed().to_quaternion()


def _legs(track,parts,bodypos,bodyrot,pos,turn,i,route,g,size,f,air,thrust):
    for s,(upper,lower,toes) in zip((-1,1),parts):
        anchor,yaw,rise = _support(f,s,i,route,g,size)
        foot = (turn.inverted()@(anchor-pos))/size
        fling = Vector((s*.059,-.086-.078*s*thrust,bodypos.z-.142+.019*s))
        # On the ascent, the trailing foot folds up before the forward
        # tarsus reaches full extension. The toes open again for landing.
        tuck=0.
        if air>0. and s<0:
            apex=(2631.5+i*1.5) if f<2645 else 2656.-i
            tuck=_pulse(f,apex-1.14,4.76 if f<2645 else 3.94)
            fling.z+=.046*tuck
            fling.y+=.019*tuck
        foot=foot.lerp(fling,air)
        sole = Quaternion(Z,yaw-atan2(turn.to_matrix()[1][0],turn.to_matrix()[0][0])+s*.102)
        # Tip the planted foot onto the actual slope, not a horizontal
        # plane. Release this constraint before the airborne foot extends.
        dx,dy=anchor.x,anchor.y
        r=.036*size
        normal=Vector((g(dx-r,dy)-g(dx+r,dy),g(dx,dy-r)-g(dx,dy+r),2*r))
        slope=Z.rotation_difference(turn.inverted()@normal.normalized())
        sole=Quaternion().slerp(slope,(1-air)*(1-rise))@sole@Quaternion(X,.143*rise+(-.701+.59*tuck)*air)
        ankle = foot+sole@(Z*TOE)
        knee = bodypos+bodyrot@Vector((s*.046,-.032,-.032))
        line=ankle-knee
        u=line.normalized()
        v=(Y-u*u.y).normalized()
        a,b = SHANK
        d=max(.012,line.length)
        length=(a*a-b*b+d*d)/(2*d)
        hock=knee+u*length+v*sqrt(max(.0,a*a-length*length))
        for obj,p,q,L in [(upper,knee,hock,a),(lower,hock,ankle,b)]:
            track(obj,p,_twist(q-p,X),(1,1,(q-p).length/L))
        track(toes,foot,sole)


def _arm(track,parts,pos,rot,spread,cycle,flutter):
    # The wrist lags the shoulder. Fold the primaries against the saddle on
    # the way back in, with the outside of each wing facing outwards.
    for s,(upper,hand) in zip((-1,1),parts):
        p=pos+rot@Vector((s*.087,-.079,.042))
        for j,obj in enumerate((upper,hand)):
            t=cycle-.57*j+.078*s
            lift=.22+.858*cos(t)+.038*s-.09*j
            sweep=(.22 if j==0 else -.09)+max(0.,-sin(t))*.259
            open_x=Vector((s*cos(lift)*cos(sweep),cos(lift)*sin(sweep),sin(lift)))
            closed_x=Vector((s*(.166-.435*j),1,.144-.137*j)).normalized()
            blend=min(1.,spread*(1.09-.14*j)+flutter*(.72+j*.28))
            x=closed_x.lerp(open_x,blend).normalized()*s
            y=Vector((s*.10,0,-1)).lerp(Vector((0,1,.127*cos(t+1.27))),blend)
            z=x.cross(y).normalized()
            q=rot@Matrix((x,z.cross(x),z)).transposed().to_quaternion()
            scale=(.769+.231*blend,.614+.386*blend,.878+.122*blend)
            track(obj,p,q,scale)
            p+=q@(s*X*.153*scale[0])


def _display(f,i):
    # A short challenge, then two offset hops. Leg extension precedes wing
    # lift and the breast compresses briefly at both contacts with the ground.
    jump=air=spread=crouch=thrust=angle=0.
    if i>=2:
        return jump,air,spread,crouch,thrust,angle
    for start,end,rise in (((2624,2639,.397),(2651,2661,.153)) if i==0 else
                           ((2626,2640,.352),(2649,2661,.243))):
        t=(f-start)/(end-start)
        if -.49<t<1.57:
            jump=rise*4*max(0.,t*(1-t))
            air=_mix((f-start)/2.)*_mix((end-f)/2.)
            crouch=.028*_pulse(f,start-2,4)+.026*_pulse(f,end+1,4)
            spread=_mix((f-start+3)/4.1)*_mix((end-f+4)/4.8)
            thrust=_pulse(t,.49,.362)
            angle=(f-start+.29)*tau/(5.36+.29*i)
    return jump,air,spread,crouch,thrust,angle


def _play(f,i,route,g,size,parts,track):
    root,body,tail,neck,head,eyes,wattles,jaw,wings,legs=parts
    male=i<2
    x,y,yaw=route(f)
    pos=Vector((x,y,g(x,y)))
    orient=Quaternion(Z,yaw)
    track(root,pos,orient)
    t=f/(15.27+i*1.17)+1.83*i
    tick=t*(4.7+.3*i)
    pulse=lambda c,r:_pulse(f,c,r)
    jump,air,spread,crouch,thrust,cycle=_display(f,i)
    hero=2566<f<2711
    challenge=0.
    gape=0.
    flutter=0.
    if hero and male:
        bites = (2583,2593,2680,2688) if i==0 else (2589,2598,2693)
        # A quick extension, a short contact and a slower nod back up.
        peck=max(pulse(c,4.45+.24*(c%3) if f<c else 5.79-.17*(c%4)) for c in bites)
        challenge=_mix((f-2598-3*i)/8)*_mix((2670-f)/8)
        threat=(pulse(2618-i*4,4)+pulse(2646-i,3.6))*.233
        flutter=.206*pulse(2606+6*i,7.)+.283*pulse(2670+4*i,8.)
        gape=max(thrust,pulse(2609+6*i,5.),pulse(2668,4.))
    else:
        phase=(f+41*i+11)%(91+7*i)
        peck=max(_pulse(phase,c,5.85) for c in (12,22,64))
        flutter=.193*_pulse((f+27*i)%(121+i*8),27,7)
        threat=0.
        if hero:
            peck*=1-_mix((f-2605)/9)*_mix((2669-f)/10)
            flutter+=.38*pulse(2624+i*2,7.4)
        if 4435<f<4605:
            flutter+=.32*pulse(4452+i*18,7.2)*(i<3)
            peck=max(peck,pulse(4481+17*i,6.4))
            flutter*=1-.76*_mix((f-4536)/18)
    # The silver bird crows at the end of the courtyard cutaway.
    # The initial note opens the bill before the throat expands. A brief
    # second effort carries through the high note, then the head settles.
    crow=voice=0.
    if i==1 and 4546<f<4616:
        crow=_mix((f-4554)/11)*_mix((4607-f)/10)
        voice=_mix((f-4558)/4)*_mix((4600-f)/5)
        voice*=.72+.28*pulse(4568,6.)-.29*pulse(4574,3.)+.17*pulse(4581,5.)
        peck*=1.-_mix((f-4546)/8)*_mix((4616-f)/9)
        flutter+=.311*pulse(4563,6.7)+.176*pulse(4597,6.2)
    length=.219 if male else .169
    hip=.225 if male else .198
    phase=sin(tick)
    sway=(.010+.042*flutter)*sin(tick*.58)
    torso=.034*sin(2.31*t)+.397*peck+.174*challenge-.342*air-.2*thrust
    torso-=.178*crow+.045*voice
    bob=.0048*phase+.006*flutter*sin(1.74*f)+.014*crow
    bodypos=Vector((sway,-.011*peck,hip+bob-.015*peck-.037*challenge-crouch+jump))
    bodyrot=Quaternion(X,torso) @ Quaternion(Y,sway*1.72) @ Quaternion(Z,.185*flutter*cos(1.56*f))
    track(body,bodypos,bodyrot)
    tailq=bodyrot@Quaternion(X,.078*sin(tick+.63)+.151*challenge-.341*air)@Quaternion(Z,.096*cos(3.4*t))
    pivot=Vector((0,.114,.077))
    track(tail,bodypos+bodyrot@pivot-tailq@pivot,tailq)
    _arm(track,wings,bodypos,bodyrot,spread,cycle if spread else 1.78*f,flutter)
    _legs(track,legs,bodypos,bodyrot,pos,orient,i,route,g,size,f,air,thrust)

    # Neck and head have independent pitch. Solve neck angle for the end of
    # the bill at the local soil height. The comb stays above the beak.
    base=bodypos+bodyrot@Vector((0,-.076,.049))
    headangle=.17+.058*sin(2.43*t)+.085*challenge-.32*air+.268*thrust
    headangle=headangle*(1-peck)+1.127*peck
    turn=(.385*sin(1.27*t)+.199*cos(t*2.313))*(1-.93*challenge)*(1-peck)
    if hero and male:turn*=.34
    if crow:
        turn=turn*(1-crow)+(.351+.098*cos((f-4566)*.228))*crow
        headangle=headangle*(1-crow)-.34*crow-(.58+.032*sin(f*2.1))*voice
    if hero and not male:turn-=.26*pulse(2622,16.)
    # Brief bill-to-bill feints follow the offset arcs of the two jumps.
    lunge = pulse(2632,3.14) if i==0 else (pulse(2655,3.04) if i==1 else 0.)
    headangle+=(.513 if i==0 else .186)*lunge
    turn+=(.094 if i==0 else -.081)*lunge
    hq=Quaternion(Z,turn)@Quaternion(X,headangle)@Quaternion(Y,.062*cos(t*2.37)*(1-peck))
    tip=hq@Vector((0,-.091,-.026))
    bill=pos+orient@(base+tip-Y*(length*.91))*size
    z=(g(bill.x,bill.y)+.004-pos.z)/size
    contact=acos(max(-1.,min(1.,(z-base.z-tip.z)/length)))
    bend=.477+(.328 if i==0 else .165)*lunge+.041*phase+.424*challenge+threat+.294*thrust-.247*air
    bend=(contact*peck+bend*(1-peck))*(1.-crow)+(.185-.126*voice)*crow
    nq=Quaternion(Z,turn*.39)@Quaternion(X,bend)
    bristle=1+.142*challenge+.036*flutter*sin(1.76*f)+.061*voice
    track(neck,base,nq,(bristle,bristle,1.))
    track(head,base+nq@(Z*length),hq)
    # A blink lasts two or three frames. The wattle swings after a nod.
    blink=1-.943*_pulse((f+19*i)%(97+i*11),43,1.72)
    track(eyes,Vector((0,0,.009*(1-blink))),Quaternion(),(1,1,blink))
    throat=Quaternion(X,-headangle*.61+.123*sin(1.91*tick)+.208*air+.041*voice*sin(f*1.7))
    track(wattles,wattles.location.copy(),throat,(1,1,1-.065*peck+voice*(.12+.034*sin(f*2.39))))
    bite=(2583,2598)[i] if male else -100
    swallow=_pulse(f,bite+2,3.3)
    track(jaw,ORIGIN,Quaternion(X,.164*gape+.071*peck+.074*swallow+voice*(.413+.025*cos(1.96*f))))
    if male and bite<=f<=bite+7:
        # A kernel leaves the ground with the bill and slips between the
        # mandibles. Shrink only the last part hidden inside the mouth.
        headpos=base+nq@(Z*length)
        slide=_mix((f-bite-3.)/4.)
        at=Vector((0,-.088+.047*slide,-.026+.016*slide))
        return pos+orient@(headpos+hq@at)*size,orient@hq,(max(.0001,1.-slide),)*3


def _animate(parts,i,g):
    route=_route(i)
    channels={}
    frames=sorted(set(range(1589,2480,3))|set(range(2480,2560,2))|set(range(2560,2713))|
                  set(range(2713,3190,2))|set(range(3190,4250,6))|set(range(4250,4426,2))|
                  set(range(4426,4622)))
    def track(ob,p,q,scale=None):
        keys=channels.setdefault(ob,[])
        if keys and q.dot(Quaternion(keys[-1][3:7]))<0:q=-q
        keys.append((*p,*q,*(scale if scale else ())))
    kernels=[]
    for f in frames:
        caught=_play(f,i,route,g,parts[0].scale.x,parts,track)
        if caught:kernels.append((f,*caught))
    if kernels:
        seed=_Model()
        seed.oval((0,0,0),(.0046,.0021,.0023),(.91,.628,.19),-.08,7)
        grain=_part(None,'村口 · 衔谷',seed,ORIGIN)
        grain.rotation_mode='QUATERNION'
        first,at,q,scale=kernels[0]
        still=at.copy()
        still.z=g(still.x,still.y)+.0019
        for f in frames:
            if f<first:track(grain,still,Quaternion(Z,.34),scale)
            else:track(grain,*kernels[min(f-first,len(kernels)-1)][1:])
    # Write each channel in a single block. This avoids repeatedly sorting
    # hundreds of thousands of keys while building the full village.
    for ob,rows in channels.items():
        assert len(rows)==len(frames)
        v=np.array(rows,dtype='f')
        for prop,start,n in (('location',0,3),('rotation_quaternion',3,4),('scale',7,3)):
            if start>=v.shape[1]:continue
            if np.array_equal(v[:,start:start+n],np.broadcast_to(v[0,start:start+n],(len(rows),n))):
                setattr(ob,prop,v[0,start:start+n])
                continue
            ob.keyframe_insert(prop,frame=frames[0])
        ad=ob.animation_data
        if ad is None:continue
        for c in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
            column={'location':0,'rotation_quaternion':3,'scale':7}[c.data_path]+c.array_index
            keys=c.keyframe_points
            keys.add(len(frames)-1)
            keys.foreach_set('co',np.column_stack((frames,v[:,column])).astype('f').ravel())
            for k in keys:k.interpolation='LINEAR'
            c.update()


def _grain(g):
    m=_Model()
    r=Random(11160)
    for i in range(143):
        x,y=r.gauss(.48,.099),r.gauss(111.60,.091)
        scale=r.uniform(.62,1.38)
        z=g(x,y)+.0015*scale
        at=Vector((x,y,z))
        begin=len(m.v)
        tint=(.911,.618,.237) if i%3 else (.689,.294,.074)
        m.oval((x,y,z),(.00165*scale,.00362*scale,.0014*scale),_tint(tint,r.uniform(.67,1.18)),
               angle=r.uniform(-.22,.22),sides=5)
        rotation=Quaternion(Z,r.uniform(0.,tau))
        m.v[begin:]=[at+rotation@(p-at) for p in m.v[begin:]]
    return _part(None,'村口 · 散粟',m,ORIGIN)


def flock(ground):
    g=lru_cache(None)(ground.ground if hasattr(ground,'ground') else ground)
    roots=[]
    for i in range(5):
        parts=_build(i)
        _animate(parts,i,g)
        roots.append(parts[0])
    _grain(g)
    return roots

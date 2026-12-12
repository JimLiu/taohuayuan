"""Blocking & lenses. Timings refer to the project's unmodified reading."""
from math import sin, cos, pi, atan, atan2, exp
from pathlib import Path
import re
import bpy
from mathutils import Vector
import terrain as t
import camera as cam
import basin, cast, livestock, staging, canines, marsh, cricket, welcome

ROOT=Path(__file__).resolve().parents[1]
TIMES=[float(v) for v in re.findall(r't0: ([\d.]+)',(ROOT/'src/story/narration.js').read_text())]
TITLES=re.findall(r"name: '([^']+)'",(ROOT/'src/story/chapters.js').read_text())
# A shorter exposure keeps wing tips, fish scales and the little frog legible.
SHUTTER={'溪鱼':96.,'池畔':131.,'泽蛙':93.,'枝头黄腹山雀':127.,'争粟':114.,'鸡犬相闻':82.,'促织':119.,'耕牛':128.,'田间归牧':150.,'牛背倒骑':139.,'牧童短笛':142.}

def frame(sec): return round(sec*24)+1
def linear(owner):
    ad=owner.animation_data
    if not ad or not ad.action:return
    for f in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
        for k in f.keyframe_points:k.interpolation='LINEAR'
def hide_between(ob, sec1, sec2):
    for f,z in [(1,-700),(frame(sec1)-1,-700),(frame(sec1),0),(frame(sec2)-1,0),(frame(sec2),-700)]:
        ob.location.z+=z
        ob.keyframe_insert('location',frame=f)
        ob.location.z-=z
    linear(ob)

def boat_pos(sec):
    for a,b,y1,y2 in [(0,11.32,-76,-61),(11.32,17.48,-51,-40),(17.48,23.53,-29,-21),(23.53,31.64,-12,-3),
                       (31.64,39.4,1,11.6),(39.4,46.44,20,29),(46.44,52.44,33.7,36.6),
                       (200.19,207.16,36.,23.7),(212.01,215.05,-59,-51.76),(215.05,218.64,17.1,20.6),(218.64,224.43,-85.,-76.)]:
        if frame(a)<=frame(sec)<frame(b):
            y=y1+(y2-y1)*(sec-a)/(b-a)
            angle=-atan((t.creek(y+.5)-t.creek(y-.5)))+(pi if a==200.19 else 0)
            return (t.creek(y),y,.022*sin(sec*2.47)),(.011*sin(sec*1.87),.027*sin(sec*2.3),angle)
    return (0,0,-500),(0,0,0)

def actors():
    ground=staging.Footing()
    b=cast.boat((0,0,0))
    for f in range(1,5953):
        b.location,b.rotation_euler=boat_pos((f-1)/24)
        b.keyframe_insert('location',frame=f)
        b.keyframe_insert('rotation_euler',frame=f)
    linear(b)
    import water
    bpy.context.scene.frame_end=5952
    water.attach(b,boat_pos)
    moor=cast.boat((1.37,37.9,0),.41,crew=False)
    hide_between(moor,52.44,200.19)
    for f in list(range(frame(52.44),frame(56.92),3))+list(range(frame(194.5),frame(200.19),3)):
        moor.location=(1.37+.022*cos(.043*f),37.9+.046*sin(.089*f),.014*sin(.106*f))
        moor.rotation_euler=(.007*cos(.109*f),.013*sin(.103*f),.41+.016*sin(.051*f))
        moor.keyframe_insert('location',frame=f)
        moor.keyframe_insert('rotation_euler',frame=f)
    linear(moor)
    # The county magistrate sends an attendant. Differentiate the two in
    # silhouette: a young clean-shaven man, short coat, dark edges and low cap.
    # Keep both feet off the coiled line to starboard and behind the bow peg.
    follower=cast.person('man',(-.172,1.535,.2),pi+.19,'stand',.952)
    follower.name='郡下 · 随行小吏'
    coat=cast.material('衣 · 随行小吏',(.324,.212,.109))
    trim=cast.material('领 · 随行小吏',(.047,.034,.027))
    for part in follower.children_recursive:
        for slot in part.material_slots:
            tag=slot.material.name
            if tag.startswith(('武陵 · 衣 · ','武陵 · 领 · ','武陵 · 衣襟 · ')):
                # Costume pieces also belong to other actors in the village.
                slot.link='OBJECT'
                slot.material=coat if ' · 衣 · ' in tag else trim
    neck=next(p for p in follower.children if p.name.startswith('首 ·'))
    head=next(p for p in neck.children if p.name.startswith('面颊与髻'))
    cap=cast.Parts()
    cloth=cast.material('麻布 · 小吏黑帻',(.019,.016,.012))
    cast.profile(cap,cloth,[(-.074,.092,.116,-.018),(-.051,.094,.116,-.018),
        (-.032,.095,.114,-.017),(-.013,.089,.11,-.013),(.009,.077,.093,-.008),
        (.024,.056,.073,-.009),(.029,.035,.048,-.012)],.002)
    cast.profile(cap,trim,[(-.064,.094,.118,-.018),(-.057,.096,.118,-.018),
        (-.049,.095,.117,-.018)],.001)
    cap.finish('随行小吏 · 缁布束髻',head)
    # Look from one bank to the other while the fisher searches for his mark.
    for f,z in ((5089,-.19),(5117,-.8),(5158,-.42),(5248,.29),(5280,.77),(5325,.19)):
        neck.delta_rotation_euler=(.106,0.,z)
        neck.keyframe_insert('delta_rotation_euler',frame=f)
    follower.parent=b
    hide_between(follower,212.01,224.43)
    ground.walk('fisher',52.44,56.92,-.22,40.66,pi+.019)
    ground.walk('fisher',191.85,194.5,-.19,69.37,.0)
    ground.walk('fisher',194.5,200.19,-.3,46.6,.015)
    ground.walk('woman',56.92,84.,-.2+basin.lane(82.91),82.91,pi,lane=True)
    ground.walk('man',91.25,102.74,1.37,113.95,pi/2+.009,.95)
    ground.walk('man',102.74,112.19,-.24+basin.lane(128.),128.,0.,lane=True)
    ground.walk('child',136.97,141.72,-4.2,116.1,-2.38)
    ground.walk('man',136.97,141.72,-1.95,116.51,-1.93,.92)
    staging.stack()
    for kind,x,y,a in [('man',5.9,99.86,.48),('woman',8.4,103.59,1.6),('man',11.7,102.88,.1),('man',-5.2,89.64,-1.1)]:
        if bpy.context.scene.get('willow_landing') and kind=='woman':
            x,y=6.14,104.517
        ground.person(kind,x,y,a,'work')
    for k,x,y,a,p in [('elder',-3.5,114.16,1.1,'talk'),('child',-2.52,113.29,-2.0,'stand'),
                     ('woman',3.62,116.37,-.44,'stand'),('child',4.15,117.55,.91,'stand'),
                     ('man',9.01,117.99,-1.6,'stand'),('woman',-15.23,118.1,-.25,'talk'),
                     ('child',-15.75,117.3,2.8,'stand'),('man',1.44,130.03,-.5,'stand')]:
        view=ground.person(k,x,y,a,p)
        if k=='elder' or k=='child' and x<0: hide_between(view,66.25,123.93)
    for k,x,y,a,p in [('fisher',-.38,115.36,2.44,'greet'),('man',.72,116.9,-.72,'talk'),('woman',1.61,116.54,-1.21,'stand')]:
        hide_between(ground.person(k,x,y,a,p),123.93,132.12)
    for k,x,y,a in [('fisher',-8.04,121.61,.12),('elder',-7.16,121.63,-.16),('woman',-6.46,120.8,-1.54),('man',-8.75,120.7,1.61)]:
        # The man at the gate is the host beside the guest at supper.
        seated=cast.person(k,(x,y,.054),a,'kneel',variation=2 if k=='man' else None)
        if bpy.context.scene.get('willow_landing'):
            # Keep kneeling fingers just outside the lip of the low table.
            # Move the woven seats with their occupants, retaining each
            # person's character seed, hand animation and looks across the meal.
            dx,dy={'man':(-.119,-.005),'woman':(.104,.004),
                   'fisher':(0.,.043),'elder':(0.,.025)}[k]
            seated.location.x+=dx
            seated.location.y+=dy
        hide_between(seated,134.45,184.76)
    for k,x,y,a,p in [('woman',-4.95,117.75,-2.3,'stand'),
                      ('woman',-9.37,118.41,2.54,'talk'),('man',-10.55,117.63,2.18,'stand')]:
        hide_between(ground.person(k,x,y,a,p),136.97,175.32)
    for k,x,y,a,p in [('fisher',.23,108.99,2.83,'greet'),('elder',.69,110.91,-.31,'talk'),('man',1.6,111,-.81,'stand')]:
        hide_between(ground.person(k,x,y,a,p),184.76,194.5)
    livestock.flock(ground)
    canines.pair(ground)
    welcome.build(ground)
    return ground

def reaction(f,t):
    # Mount the reaction camera on a parallel track alongside the moving
    # sampan. Follow its heading, keeping horizon roll off the camera.
    (x,y,z),(_,_,a)=boat_pos((f-1)/24.)
    def offset(dx,dy,dz):
        return Vector((x+cos(a)*dx-sin(a)*dy,y+sin(a)*dx+cos(a)*dy,dz))
    return (offset(-2.52+.304*t,.54-.418*t,1.51-.127*t+.02*sin(t*pi)),
            offset(-.105,-1.169+.07*t,1.659+.032*t))

def reaction_pose(f0,f1):
    p,a=reaction(f0,0.)
    q,b=reaction(f1,1.)
    return tuple(p),tuple(q),tuple(a),tuple(b)

def alongside(f,t):
    (x,y,z),(_,_,a)=boat_pos((f-1)/24.)
    def offset(dx,dy,dz):
        return Vector((x+cos(a)*dx-sin(a)*dy,y+sin(a)*dx+cos(a)*dy,dz))
    return (offset(5.38-2.22*t,1.69-1.1*t,1.09+.35*t),
            offset(0.,-.43-.412*t,1.282+.224*t))

def shots(petal=False,landing=False,tillage=False):
    # (time, title, dolly start/end, aim start/end, focal length, aperture)
    shots=[]
    # The illustrated heads and topknots sit higher than in the other cut.
    # Allow them space without moving the dolly or losing raised hands.
    headroom={'问讯':(.147,.161,52),'具答之':(.054,.126,50),
              '便要还家':(.064,.078,None),'忆先世':(.023,.039,72),
              '举家避乱':(.039,.033,50),'不知有汉':(.049,.055,49),
              '叹惋':(.009,.021,52),'问所从来':(.018,.025,39)}
    def shot(time,name,p,q,a,b,lens,fstop=5.6):
        if landing and name=='问讯':
            a=(1.044,116.81,1.334)
            b=(1.038,116.85,1.374)
            lens=51
        if petal and name in headroom:
            dz,dw,mm=headroom[name]
            a=(*a[:2],a[2]+dz)
            b=(*b[:2],b[2]+dw)
            lens=mm or lens
        shots.append((time,name,p,q,a,b,lens,fstop))
    def rel(x,y,v):return(x+v[0],y+v[1],v[2])
    def follow(ch,offset1,offset2,look1,look2,lens):
        a,b=TIMES[ch:ch+2]
        x,y,_=boat_pos(a)[0]
        X,Y,_=boat_pos(b-.042)[0]
        shot(a,TITLES[ch],rel(x,y,offset1),rel(X,Y,offset2),rel(x,y,look1),rel(X,Y,look2),lens)
    bx,by,_=boat_pos(8.333333)[0]
    xx,yy,_=boat_pos(0)[0]
    shot(0.0,TITLES[0],(xx+3,yy-17,10),(bx+1.38,by-14.78,6.47),(xx,yy+3,.2),(bx,by+2.25,.86),42)
    shot(8.375,'溪鱼',(-.825,-60.18,2.17),(.9,-60.52,.828),(-.32,-58.14,-.044),(.986,-57.95,.109),55,6.35)
    if petal:
        p,a=alongside(frame(TIMES[1]),0.)
        q,b=alongside(frame(TIMES[2])-1,1.)
        shot(TIMES[1],TITLES[1],tuple(p),tuple(q),tuple(a),tuple(b),52,2.22)
    else:
        follow(1,(-2.84,-7.75,2.36),(-2.61,-7.2,1.97),(0,-.6,1.17),(0,0,1.09),48)
    follow(2,(1,-10.3,2.3),(.26,-8.5,1.38),(-.86,1,1.94),(0,0,1.52),32)
    shot(23.53,'桃蕊',(-4.044,-4.84,1.92),(-3.957,-4.72,1.899),(-4.007,-4.012,1.89),(-4,-4.012,1.89),94,7.8)
    shot(26.05,'芳草鲜美',(5.947,1.013,.391),(5.894,1.232,.367),(6.629,1.472,.326),(6.646,1.515,.316),64,5.3)
    shot(28.21,'水上落英',(-2.95,-13.16,.24),(-2.33,-10.9,.21),(-2.6,-7.25,.31),(-1,-4,.45),53,3.2)
    shot(31.64,'甚异之',*reaction_pose(frame(31.64),frame(35.36)-1),56,3.55)
    x,y,z=boat_pos(35.36)[0]
    X,Y,Z=boat_pos(39.35)[0]
    shot(35.36,'复前行',(x-1.52,y-8.5,1.24),(X-1.65,Y-7.9,1.93),(x+.35,y+.2,1.44),(X+.16,Y+.83,1.5),35)
    shot(39.4,'林尽',(3.4,7,4.3),(3.12,17.83,6.41),(3,25,1.4),(-.3,41,5.93),30)
    shot(46.44,'若有光',(-1.47,30.94,1.86),(-1.05,35.13,1.48),(-.38,42.8,1.68),(-.25,43,1.63),48)
    shot(52.44,'舍船',(3.65,34.78,2.03),(.67,38.76,1.69),(.44,40.89,1.19),(-.26,44.64,1.98),36,3.5)
    shot(56.92,'才通人',(-.32,46.5,2.3),(-.34,52.3,3.69),(-.28,59,4.96),(-.32,65,5.49),22)
    shot(61.48,'山行',(-.23,58.66,4.77),(-.28,62.23,5.21),(-.27,65,5.24),(-.19,71,5.21),24)
    shot(66.25,'豁然开朗',(-.15,65.7,5.6),(-1.28,74.3,9.62),(.3,114,.5),(-2.85,115,1.8),28)
    if tillage:
        # Coming out of the pass, discover the child from behind the
        # animal, then move to its left flank without crossing the lane.
        import pasture
        def pastoral(f0,f1,name,p,q,a,b,mm,stop):
            x,y,_=pasture.pose(f0)[0]
            X,Y,_=pasture.pose(f1)[0]
            shot((f0-1)/24,name,rel(x,y,p),rel(X,Y,q),rel(x,y,a),rel(X,Y,b),mm,stop)
        pastoral(1825,1872,'田间归牧',(-1.51,-8.18,1.78),(-3.54,-6.73,1.49),
                 (0,.74,1.10),(-.11,.62,1.113),43,2.56)
        pastoral(1873,1960,'牛背倒骑',(-5.84,-1.79,1.229),(-5.59,-1.163,1.174),
                 (0,.276,1.103),(0,.266,1.109),43,3.84)
        pastoral(1961,2016,'牧童短笛',(-2.61,-2.206,1.768),(-2.305,-2.011,1.793),
                 (.0,-.021,1.72),(.0,-.073,1.754),48,3.85)
    else:
        shot(76,'春水满畴',(-4,74,11.3),(-12,87,14),(-5,109,1.25),(-12.75,113,1.5),34)
    if landing:
        import waterside
        shot(84,'柳汀',*waterside.study())
        shot(88.12,'池畔',(-16.81,89.64,1.67),(-18.12,90.42,1.27),(-20.32,97.07,.396),(-20.09,97.1,.293),65,3.52)
    else:
        shot(84,'池畔',(-13,92,1.24),(-17.7,92.8,1.36),(-23,103,.91),(-25,102,.74),41)
    m0,n0=marsh.track(frame(91.25))
    m1,n1=marsh.track(frame(94.)-1)
    shot(91.25,'泽蛙',tuple(m0),tuple(m1),tuple(n0),tuple(n1),79,10.35)
    shot(94.0,'桃源全景',(32,85,19),(17,94,15),(0,127,1.62),(-2.6,128,1),35)
    shot(98.78,'土地平旷',(4.7,88,4.95),(5.61,89.64,4.33),(8.14,109,.92),(8.43,109,.95),38)
    shot(100.85,'屋舍俨然',(-3.44,100.6,5.2),(-2.66,102.39,4.89),(3.1,126,2.41),(4.28,126,2.5),48)
    shot(102.74,'桑竹',(-9,86.9,5.27),(-11,88.5,4.36),(-19,100,.7),(-23,101,1.17),37)
    shot(105.42,'枝头黄腹山雀',(-15.666,94.619,2.382),(-15.578,94.675,2.375),(-15.728,95.303,2.136),(-15.708,95.311,2.168),106,8.8)
    if tillage:
        # The two roosters occupy the focus plane for both takes. The dogs
        # remain beyond the far shoulder of the lane and react to the spar.
        shot(2570/24 if landing else 107.47,'争粟',(.966,107.242,.954),(.968,108.27,.83),
             (.347,111.714,.366),(.298,111.626,.358),52,1.34)
        shot(2623/24,'鸡犬相闻',(.977,108.638,.626),(2.092,107.785,.691),
             (.438,111.61,.309),(.718,111.652,.263),61,2.12)
    else:
        shot(107.47,'鸡犬相闻',(1.05,105.23,.65),(2.15,107.02,.74),(.68,111.92,.44),(.19,111.92,.51),46,3.5)
    if tillage:
        import buffalo
        shot(112.19,'耕牛',*buffalo.shot())
        shot(2759/24,'种作',(2.5,94.1,1.34),(3.25,94.1,1.21),
             (6.36,100.19,1.03),(6.49,100.28,.987),63)
        # Cut from the man lifting the hoe to the woman pulling another
        # row. The two editions have slightly different field layouts.
        if petal:
            shot(2804/24,'男女衣着',(12.095,101.40,1.296),(11.92,101.58,1.288),
                 (8.801,103.40,1.025),(8.73,103.36,1.071),51,3.71)
        else:
            shot(2804/24,'男女衣着',(10.239,101.8,1.24),(9.736,102.234,1.18),
                 (6.50,104.30,.936),(6.499,104.26,1.032),58,3.71)
    else:
        shot(112.19,'种作',(2,94.1,1.42),(3.72,94.1,1.14),(6.3,100.1,1.04),(6.53,100.33,.97),63)
    shot(119.05,'黄发垂髫',(.38,109.51,1.09),(-.53,109.43,1.01),(-3.04,113.89,1.12),(-3.25,113.86,1.14),52,3.2)
    shot(123.93,'问所从来',(2.65,110.53,1.49),(2.21,111.42,1.44),(.33,116.22,1.03),(.28,116.31,1.05),41,3.2)
    shot(126.54,'问讯',(-.04,114.19,1.48),(.14,114.41,1.46),(1.065,116.81,1.297),(1.055,116.85,1.326),56,3.6)
    shot(129.46,'具答之',(2.27,116.31,1.47),(1.96,116.21,1.42),(-.51,115.42,1.39),(-.51,115.41,1.34),53,3.45)
    shot(132.12,'便要还家',*welcome.arrival())
    shot(134.45,'设酒',(-7.07,119.1,1.31),(-7.52,119.27,1.17),(-7.91,120.8,.53),(-7.97,120.78,.59),55,2.9)
    shot(136.97,'乡邻',(-8.44,113.86,1.42),(-8.13,114.58,1.32),(-7.46,118.71,1.24),(-7.52,118.89,1.19),29)
    shot(141.72,'忆先世',(-7.99,119.04,1.1),(-7.5,119.15,1.06),(-7.18,121.49,.94),(-7.13,121.5,.94),75,2.75)
    shot(145.06,'举家避乱',(-8.67,119.34,.99),(-8.45,119.22,1.06),(-7.45,121.44,.86),(-7.46,121.43,.88),52,3.35)
    shot(148.31,'四山环抱',(-24,94,24),(-14,87,30),(-1,143,10),(6,152,17),27)
    shot(157.07,'不知有汉',(-7.05,119.31,1.12),(-7.36,119.49,1.02),(-7.64,121.58,.88),(-7.59,121.55,.91),51,3.2)
    shot(161.42,'对坐',(-6.94,119.1,1.27),(-7.13,119.27,1.28),(-7.63,121.54,.84),(-7.72,121.59,.88),42,4.5)
    shot(164.35,'围席',(-7.94,117.8,2.15),(-7.07,118.16,1.79),(-7.64,121.05,.67),(-7.666 if landing else -7.72,121.17,.71),35.5 if landing else 40)
    shot(170.45,'叹惋',(-7.66,119.89,.78),(-7.8,119.78,.88),(-7.16,121.59,.95),(-7.18,121.6,.93),53,3.1)
    shot(175.32,'灯火',*welcome.night())
    shot(178.16,'烛下酒食',(-6.95,119.68,1.01),(-7.14,119.78,.94),(-7.64,120.9,.569),(-7.69,120.96,.576),47,2.8)
    shot(180.32,'促织',*cricket.SHOT)
    shot(182.35,'晓色',(4.3,103,9.6),(7,105,8.74),(4,126,1.65),(7,127,2.25),39)
    shot(184.76,'勿道',(3.21,104.56,1.52),(3.69,105.53,1.56),(.59,110,1.15),(.81,110.51,1.25),49)
    shot(191.85,'辞去',(-.95,74.2,5.84),(-.53,71.4,5.5),(-.11,68.92,4.94),(-.19,66.7,4.99),41,3.7)
    shot(194.5,'复出',(-.29,50.79,3.32),(-.33,44.53,2.01),(-.27,46.4,2.13),(.04,40.92,1.27),26,3.1)
    shot(200.19,'扶向路',(-1.62,42.52,2.41),(1.35,35.09,2.24),(1.12,36,.94),(3.22,27.46,.98),34)
    shot(205.13,'处处志之',(5.88,24.76,1.12),(5.97,23.98,.96),(8.49,24.21,.739),(8.49,24.2,.639),73,4.3)
    shot(207.16,'诣太守',(-114.6,112.35,1.45),(-115.35,113.24,1.55),(-117,119.92,1.35),(-117,119.92,1.235),42)
    shot(212.01,'随其往',(5.27,-71.4,3.26),(3.24,-63.1,3.44),(3.84,-58.33,1.34),(2.64,-51.7,1.27),44)
    shot(215.05,'寻向所志',(5.97,23.98,.96),(5.88,24.76,1.12),(8.49,24.2,.639),(8.49,24.21,.584),73,4.3)
    shot(218.64,'遂迷',(-3.72,-96.,4.78),(-3.17,-91.,6.33),(-2.56,-84.96,1.26),(1.85,-76.9,1.54),42)
    shot(224.43,'南阳',(-149.15,116.88,1.36),(-149.9,117.31,1.14),(-151,120.05,.99),(-151,120.05,.99),48)
    shot(231.6,'未果',(-151.99,118.862,1.116),(-151.79,119.132,1.222),(-151.312,119.84,.703),(-151.389,119.863,.643),54,8)
    shot(238.83,'无问津者',(3.6,7,.58),(2.73,3,2.18),(4.1,18,1.7),(4.1,23,1.7),33)
    shot(244.4,'余韵',(-4,-4.72,1.89),(-3.96,-4.78,1.91),(-4,-4.012,1.89),(-4,-4.012,1.89),81,8)
    return shots

def direct(s, lights):
    s.frame_start=1
    s.frame_end=5952
    takes=shots(s.get('petal_style',False),s.get('willow_landing',False),s.get('spring_tillage',False))
    cues={107.47:2570/24} if s.get('willow_landing') else {}
    assert len(TIMES)==len(TITLES)==28 and all(cues.get(t,t) in [k[0] for k in takes] for t in TIMES)
    for i,(sec,name,p,q,a,b,lens,aperture) in enumerate(takes):
        start=frame(sec)
        stop=frame(takes[i+1][0])-1 if i+1<len(takes) else s.frame_end
        eye=cam.eye(f'{i+1:02} · {name}',p,a,lens,aperture)
        eye.data['shutter_angle']=SHUTTER.get(name,162.)
        if name=='池畔' and s.get('willow_landing'):eye.data['shutter_angle']=94.
        if name=='牧童短笛':eye.data['iris_ev']=-.035 if s.get('petal_style') else -.092
        if name=='男女衣着':eye.data['iris_ev']=-.096
        if name=='耕牛':eye.data['iris_ev']=.09
        mark=s.timeline_markers.new(eye.name,frame=start)
        mark.camera=eye
        if i==0:s.camera=eye
        # Small tracking arcs. Retain the lens axis on a moving subject and
        # ease into the cut without stopping the dolly at every edit.
        p,q,a,b=map(Vector,(p,q,a,b))
        axis=(a-p).normalized()
        cross=axis.cross(Vector((0,0,1))).normalized()
        focus=(a-p).length
        close=focus<3.8
        track=name in TITLES[:5] or name in ('复前行','扶向路','随其往','遂迷','水上落英')
        foot=name in ('才通人','山行','复出','舍船','辞去')
        # In the tight passage, a hint of footfall is transferred to the rig.
        # Insert shots keep the original arc direction on subsequent takes.
        move_id=i-int(bool(s.get('willow_landing') or s.get('spring_tillage')) and sec>=2623/24)
        if s.get('spring_tillage') and sec>=119.05:move_id-=2
        if s.get('spring_tillage') and sec>=84.:move_id-=2
        amp=min(.19,focus*.011,(q-p).length*.17)*(-1 if move_id%3==1 else 1)
        if name in ('处处志之','寻向所志'):amp=.012
        if name in ('促织','枝头黄腹山雀'):amp*=.37
        spar=s.get('spring_tillage') and name in ('争粟','鸡犬相闻')
        if spar:amp=0.
        spacing=1 if name=="泽蛙" or spar else 2 if foot or name=="甚异之" else 6
        for f in [*range(start,stop,spacing),stop]:
            t=(f-start)/(stop-start)
            x=t+t*(1-t)*(2*t-1)*(.11 if track else .34 if close else .24)
            phi=(f-start)/24.
            arc=sin(pi*t)
            sway=amp*arc
            step=sin(2*pi*1.73*phi)*arc*.013 if foot else 0.
            lift=sway*(.31+.09*sin(2.27*phi))
            pos=p.lerp(q,x)+cross*(sway+.28*step)+Vector((0,0,lift+step))
            target=a.lerp(b,x)+cross*(sway*.21)+Vector((0,0,.27*lift+.44*step))
            if name=="甚异之":pos,target=reaction(f,x)
            if name=="缘溪" and s.get('petal_style'):pos,target=alongside(f,x)
            if name=="柳汀":
                from waterside import orbit
                pos,target=orbit(t)
            if name=="泽蛙":pos,target=marsh.track(f)
            if spar and name=='鸡犬相闻':
                # The camera operator anticipates the rise, with smaller
                # movement than either bird and no exaggerated vertical bob.
                target.z+=.244*exp(-((f-2632)/6.44)**2)+.123*exp(-((f-2655)/5.94)**2)
            eye.location=pos
            r=(target-pos).to_track_quat('-Z','Y').to_euler()
            if f!=start:r.make_compatible(eye.rotation_euler)
            eye.rotation_euler=r
            eye.data.dof.focus_distance=(target-pos).length
            for k in ['location','rotation_euler']:eye.keyframe_insert(k,frame=f)
            eye.data.dof.keyframe_insert('focus_distance',frame=f)
        linear(eye)
        linear(eye.data)
    sun,sky,haze=lights
    if s.get('willow_landing'):
        # A soft eastern sky outside the mountain changes as we cut
        # through the pass. Keep the light stationary within the shots.
        old=sun.rotation_euler.copy()
        west=(-Vector((-.79,-.236,.653))).to_track_quat('-Z','Y').to_euler()
        west.make_compatible(old)
        for f,angle in [(1,old),(1590,old),(1591,west),(3171,west),(3172,old)]:
            sun.rotation_euler=angle
            sun.keyframe_insert('rotation_euler',frame=f)
        linear(sun)
    for sec,direct,ambient,mist,color,ev in [
        (0,6.1,.72,.007,(1,.75,.48),.23),(46,6.1,.72,.007,(1,.75,.48),.23),
        (51,6.1,.78,.007,(1,.75,.48),.56),(58,6.1,.78,.007,(1,.75,.48),1),
        (63,6.1,.78,.007,(1,.75,.48),1),(66.4,6.4,.77,.005,(1,.8,.59),.26),
        (141,6.8,.68,.005,(1,.84,.64),.24),(159,5.4,.62,.005,(1,.74,.5),.3),
        (174,2.56,.27,.007,(1,.48,.18),.14),(177,.21,.07,.009,(.52,.66,1),.26),
        (182.30,.21,.07,.009,(.52,.66,1),.26),(182.35,4.9,.76,.01,(1,.68,.41),.31),
        (204,5.7,.81,.007,(1,.78,.52),.25),(212,1.46,.8,.015,(.83,.9,1),.36),
        (224.39,1.5,.8,.091,(.83,.9,1),.36),(224.43,5.88,.77,.005,(1,.74,.45),.25),
        (244,6.6,.7,.009,(1,.76,.49),.2),(248,6.6,.7,.009,(1,.76,.49),.2)]:
        f=frame(sec)
        sun.data.energy=direct
        sun.data.color=color
        sun.data.keyframe_insert('energy',frame=f)
        sun.data.keyframe_insert('color',frame=f)
        for socket,value in [(sky,ambient),(haze,mist)]:
            socket.default_value=value
            socket.keyframe_insert('default_value',frame=f)
        s.view_settings.exposure=ev
        s.view_settings.keyframe_insert('exposure',frame=f)
    s.sequence_editor_create().strips.new_sound('李立宏 · 桃花源记',str(ROOT/'src/assets/audio/taohuayuan-lilihong.m4a'),1,1)
    linear(s)
    s.frame_set(1)

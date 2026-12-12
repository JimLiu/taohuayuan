"""柳汀四时 · Two camphors reaching over the pond from the outer embankment.

Call build() after drift.build(). The roots, forks and terminal sprays all
have fixed world-space anchors. Only rotations at wood joints are animated.
"""
from math import sin, cos, tau
from random import Random

import bpy
import numpy as np
from mathutils import Vector as V, Quaternion
import islet_grove as grove
from seasons import canopy, weather

PREFIX='柳汀四时 · 岸樟 · '
UP=V((0.,0.,1.))
GOLD=grove.GOLDEN

# Bole anchor, lean towards water and height to the main fork.
# Centre, spread, bend angle, cycles/year, time offset and phase for each limb.
_TREES=(
    ((-23.23,62.37,-.57),(-.114,.993,0.),11.887,
        (((-24.7973,70.4035,13.0320),.91, .125,18,-.212,-1.19),
         ((-23.9072,70.1564,13.1771),1.,  .123,17, .000,-1.20),
         ((-21.2749,70.8888,12.9970),.944,.212,17, .000, 1.034),
         ((-20.5377,71.3386,12.5827),.91, .137,16, .184, .920))),
    ((11.74,98.139,-.56),(-.999,.031,0.),14.457,
        (((3.2167,97.4894,16.4048),.887,.142,18,8.403,.996),
         ((2.9054,98.4404,16.3757),1.05,.195,18,8.55,1.13),
         ((3.2026,99.4203,16.3273),.96, .093,18,8.71,1.46))),
)


def _tube(brush,nodes,color,n=6):
    spline=list(grove._spline([(*p,r) for p,r in nodes],3))
    brush.twig([V(v[:3]) for v in spline],[v[3] for v in spline],color,n)


def _fan(stems,leaves,base,destination,spread,rng):
    """Alternate leaves on short twigs, young coppery tips above older foliage."""
    u=rng.uniform
    axis=(destination-base).normalized()
    side=axis.orthogonal().normalized()
    cross=axis.cross(side)
    az=u(0.,tau)
    hue=u(.097,.945)
    shade=V((.019,.095,.041)).lerp(V((.146,.414,.061)),hue)
    path=[base]
    for j in range(1,7):
        t=j/6
        path.append(base.lerp(destination,t)+(.017*sin(t*4)*cross+.029*sin(t*5)*side)*spread)
    stems.twig(path,[.0046,.0044,.004,.0031,.0027,.0019,.0008])
    for j in range(2,13):
        t=j*.5
        a=az+j*GOLD+u(-.17,.17)
        root=path[int(t)].lerp(path[min(6,int(t)+1)],t%1)
        direction=(side*cos(a)+cross*sin(a)+axis*u(.117,.953)+UP*u(-.11,.41))
        tone=shade*u(.73,1.147)
        if j>=10:tone=tone.lerp(V((.343,.492,.102)),u(.061,.612))
        leaves.leaf(root,direction,spread*u(.063,.111),u(.192,.311),tone,u(-.77,.58),u(-.341,.11))


def _bough(wood,canopy_brush,hinge,point,spread,forward,side,rng,secondary):
    u=rng.uniform
    base=hinge.lerp(point,.691)-UP*.126+side*u(-.141,.159)
    crown=point-UP*.183
    _tube(wood,[(hinge,.042),(hinge.lerp(base,.48)-UP*.078,.031),(base,.019),(crown,.009)],grove.STEM)
    for k in range(9):
        angle=k*GOLD+u(-.33,.33)
        radius=spread*(.065+.313*(k/8)**.418)
        offset=(side*(1.22*cos(angle))+forward*.675*sin(angle))*radius
        bud=point+offset+UP*(u(.042,.212)-radius*.251-.325*offset.dot(forward))
        start=base.lerp(crown,u(.039,.842))
        fork=start.lerp(bud,.56)-UP*.038
        wood.twig([start,fork,bud],[.009,.006,.0025])
        for j in range(rng.randint(5,8)):
            az=j*GOLD+.771*k
            tip=bud+spread*(u(.076,.239)*(side*cos(az)+forward*sin(az))+
                            UP*u(-.074,.13))
            _fan(wood,canopy_brush,fork.lerp(bud,u(.21,.87)),tip,spread,rng)
            if j%2==0:
                bridge=tip+UP*.011+side*secondary.uniform(-.128,.137)
                _fan(wood,canopy_brush,fork.lerp(bud,.76),bridge,spread,secondary)


def _wind(ob,side,amplitude,cycles,crest,phase,flex=1.):
    """A gust, a slow bend and a smaller torsion, closed in angle and velocity."""
    end=weather.FRAMES
    axis=side.normalized()
    ob.rotation_mode='QUATERNION'
    def wave(i):
        a=tau*((i%end)/end-crest/weather.DURATION)
        return (amplitude*cos(cycles*a+phase)+.019*sin(9*a+.37),
                .024*sin(12*a+phase)+.012*cos(27*a))
    base,bias=wave(crest*weather.FPS)
    rows=[]
    step=5 if flex==1. else 12
    for i in range(0,end+1,step):
        k,j=wave(i)
        q=Quaternion(axis,(k-base)*flex)@Quaternion(UP,(j-bias)*flex)
        rows.append((i+1,*q))
    curve=np.array(rows,dtype='f')
    ob.keyframe_insert('rotation_quaternion',frame=1)
    ad=ob.animation_data
    ad.action.name=PREFIX+'风过枝头'
    bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    # Periodic cubic tangents carry the actual velocity through the cut.
    tangents=(np.roll(curve[:-1],-1,axis=0)-np.roll(curve[:-1],1,axis=0))/6.
    handles=np.concatenate((tangents,tangents[:1]),axis=0)
    handles[:,0]=step/3.
    for channel in bag.fcurves:
        pts=channel.keyframe_points
        pts.add(len(rows)-1)
        columns=[0,channel.array_index+1]
        pts.foreach_set('co',curve[:,columns].ravel())
        pts.foreach_set('interpolation',np.full(len(rows),2,dtype='i'))
        for sign,handle in ((-1,'handle_left'),(1,'handle_right')):
            pts.foreach_set(handle+'_type',np.zeros(len(rows),dtype='i'))
            pts.foreach_set(handle,(curve+sign*handles)[:,columns].ravel())
        channel.update()


def _umbel(seed):
    """Small shared clusters belonging to the shaded side of the crown."""
    rng=Random(seed)
    u=rng.uniform
    brush=grove._Brush()
    paint=V((.024,.095,.029)).lerp(V((.086,.233,.061)),rng.random())
    for j in range(21):
        a=j*GOLD
        tangent=V((cos(a),sin(a),0.))
        across=tangent.cross(UP)
        t=u(.21,.97)
        bud=tangent*t+UP*(.923-.517*t+u(-.267,.473))
        hand=bud*.69-UP*.063+across*u(-.119,.145)
        brush.twig([V(),hand,bud],[.016,.008,.002])
        color=paint*u(.645,1.23)
        for k in range(3):
            sprig=bud+tangent*u(.026,.29)+across*(k-1)*.19+UP*u(-.288,.237)
            brush.twig([hand,sprig],[.005,.0015],n=3)
            for h in range(8):
                hinge=hand.lerp(sprig,.33+.093*h)
                az=GOLD*h+.933*a
                direction=V((sin(az),cos(az),u(-.574,.371)))
                brush.leaf(hinge,direction,u(.104,.19),u(.223,.331),
                           color*u(.63,1.31),u(-1.,1.),u(-.15,.11))
    return brush


def _shoulder(tree,base,knee,high,fork,forward,side,scatter,rng):
    """A slanting bole and low forks, also seen from the opposite bank."""
    u=rng.uniform
    bark=V((.057,.043,.029))
    _tube(tree,[(base,.417),(base.lerp(knee,.47)+side*.274,.273),
                (knee,.208),(knee.lerp(high,.51)-side*.427,.178),
                (high,.138),(fork,.084)],bark,10)
    for j in range(5):
        a=GOLD*j
        foot=base+.926*UP
        root=base+1.587*V((cos(a),sin(a),0.))
        _tube(tree,[(foot,.103),(foot.lerp(root,.521),.18),(root,.076)],bark)
    for j,p in enumerate((knee,high,high,fork,fork)):
        sign=(-1,1,-1,1,-1)[j]
        end=p+side*sign*u(1.339,3.057)+forward*u(-1.374,.978)+UP*u(1.08,2.373)
        elbow=p.lerp(end,.48)+UP*.334-side*sign*.341
        _tube(tree,[(p,.078),(elbow,.061),(end,.028)],bark,7)
        for k in range(3):
            tip=end+side*u(-.713,.813)+forward*u(-.981,.916)+UP*u(-.216,.982)
            hand=elbow.lerp(end,k*.49)
            tree.twig([hand,hand.lerp(tip,.71)+UP*.18,tip],[.021,.012,.005])
            scatter(tip,u(.497,.961))
        bend=elbow+forward*u(-1.787,.93)+side*sign*.88-UP*.231
        tree.twig([elbow,bend],[.037,.009])
        scatter(bend,.659)
    for j in range(3):
        spur=fork.lerp(high,u(.18,.82))
        tip=spur+side*u(-1.23,1.264)+forward*u(-.934,.67)+UP*1.445
        tree.twig([spur,spur.lerp(tip,.55)-side*.217,tip],[.038,.027,.006])
        scatter(tip,u(.59,.914))


def _bank(soil,root,direction):
    """Low, irregular root ledge extending down into the submerged shelf."""
    count=24
    tint=V((.103,.112,.077))
    for j,(width,z) in enumerate(((5.741,-10.42),(3.901,-1.667),(2.585,-.323),
                                  (2.194,-.058),(1.843,.116),(.674,.254),(.001,.279))):
        center=V((root.x,root.y,z))-direction*(width*.289)
        for k in range(count):
            a=k*tau/count
            r=width*(1.+.093*sin(a*3.73)+.048*cos(7*a-.275*j))
            v=V((cos(a),sin(a),.028*sin(5*a+.414*j)))
            soil.put(center+v*r,tint*(.742+.118*sin(a*5-1.13*j)))
        if j:soil.rows((j-1)*count,count,True)


def build():
    """Create anchored, fully modelled near-bank branches in the seasonal scene."""
    if bpy.context.scene.get('岸樟'):
        return [o for o in bpy.context.scene.objects if o.name.startswith(PREFIX)]
    label=canopy.SILK+'香樟'
    leaf=bpy.data.materials.get(label)
    if not leaf:
        leaf=grove._paint('榆冠').copy()
        leaf.name=label
    wood=canopy._material('木梢')
    masonry=wood.copy()
    masonry.name=canopy.YEAR+'堤岸砂石'
    rng=Random(51731)
    parts=[]
    def add(brush,name,material,pivot):
        ob=brush.finish(name,material,pivot)
        ob.name=PREFIX+name
        ob.data.name=ob.name
        parts.append(ob)
        return ob
    secondary=[]
    shade=Random(35017)
    def scatter(pivot,size):
        if len(secondary)<5:
            brush=_umbel(443123+len(secondary))
            ob=add(brush,'背荫',leaf,V())
            ob.location=pivot
            secondary.append(ob)
        else:
            ob=bpy.data.objects.new(PREFIX+'背荫',shade.choice(secondary).data)
            bpy.context.scene.collection.objects.link(ob)
            ob.location=pivot
            parts.append(ob)
        ob.scale=V((size,size,size*shade.uniform(.79,1.196)))
        azimuth=shade.uniform(0.,tau)
        ob.delta_rotation_quaternion=Quaternion(UP,azimuth)
        if ob in secondary:
            _wind(ob,V((.391,.927,0.)),.087,19,0.,azimuth,.318)
        else:
            template=secondary[(len(parts)+3)%len(secondary)]
            ob.rotation_mode='QUATERNION'
            ad=ob.animation_data_create()
            ad.action=template.animation_data.action
            ad.action_slot=template.animation_data.action_slot
    index=0
    for origin,lean,height,arms in _TREES:
        root=V(origin)
        forward=V(lean).normalized()
        side=forward.cross(UP)
        fork=root+forward*3.038+UP*height+side*.341
        tree=grove._Brush()
        base=root+side*2.681-forward*.761
        bank=grove._Brush()
        _bank(bank,base,forward)
        add(bank,'叠岸',masonry,base)
        knee=root+UP*4.243+forward*.79+side*.61
        high=root.lerp(fork,.694)+side*.668
        _shoulder(tree,base,knee,high,fork,forward,side,scatter,shade)
        for tip,width,amplitude,cycles,crest,phase in arms:
            point=V(tip)
            hinge=point-forward*2.342-UP*.584+side*rng.uniform(-.174,.157)
            link=fork.lerp(hinge,.61)-UP*rng.uniform(.311,.574)
            _tube(tree,[(fork,.079),(link,.061),(hinge,.041)],grove.STEM,8)
            scatter(link,.747)
            scatter(hinge,.546)
            stems=grove._Brush()
            blades=grove._Brush()
            _bough(stems,blades,hinge,point,width,forward,side,rng,Random(33053+index))
            index+=2
            swing=add(stems,'柔枝',wood,hinge)
            canopy_ob=add(blades,'青叶',leaf,hinge)
            canopy_ob.parent=swing
            canopy_ob.location=V()
            _wind(swing,side,amplitude,cycles,crest,phase)
        index+=1
        add(tree,'樟干',wood,base)
    bpy.context.scene['岸樟']=True
    return parts

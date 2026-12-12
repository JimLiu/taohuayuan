"""The two invitations, seen at the gate and through a neighbour's lattice."""
from math import sin, cos, pi, atan2, exp
import bpy
import cast
from mathutils import Vector, Quaternion, Euler
import hamlet

# Grey-tiled house in basin.village. Local y increases into the room.
_YAW = -.21
def _at(x, y, z):
    return (8.15 + x*cos(_YAW) - y*sin(_YAW),
            123 + x*sin(_YAW) + y*cos(_YAW), z)


def arrival():
    """Follow the guest at shoulder height as the host turns to his courtyard."""
    return ((-7.57,114.49,1.43),(-8.04,115.99,1.36),
            (-7.463,118.63,1.177),(-7.438,119.36,1.22),45,2.95)


def night():
    """Slide past the neighbour's light to two profiles in the side room."""
    return (_at(-1.52,-6.95,1.81),_at(-1.96,-4.67,1.66),
            _at(-2.006,-1.65,1.825),_at(-2.73,-1.35,1.573),54,3.85)


def _stand_in(name, label):
    # The hero's portrait and the stitched sleeve / finger motion stay linked.
    # A collection instance would freeze all its child pivots on Metal.
    src=bpy.context.scene.objects[name]
    def duplicate(old, parent):
        ob=old.copy()
        bpy.context.collection.objects.link(ob)
        ob.parent=parent
        if not parent:
            ob.name=label
            ob.animation_data_clear()
        elif old.name.startswith('首 · 回顾'):
            ob.animation_data.action=old.animation_data.action.copy()
        for child in old.children:
            duplicate(child,ob)
        return ob
    ob=duplicate(src,None)
    neck=next(c for c in ob.children if c.name.startswith('首 · 回顾'))
    return ob,neck


def _angle(neck, f, pitch, yaw):
    neck.delta_rotation_euler=(pitch,0.,yaw)
    neck.keyframe_insert('delta_rotation_euler',frame=f)


def _step(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def _invite(actor, start, serving=False):
    """Refit one sleeve at the cast's existing morph samples to match its hand."""
    # Use the arm between the camera and the figure at the window. The host
    # at the gate needs the other arm free, so that he can show the way in.
    import story
    body=next(c for c in actor.children if c.name.startswith('衣袖 · '))
    tag='村妇左' if serving else '乡人右'
    hand=next(c for c in actor.children if tag in c.name)
    if serving:
        p=hamlet.Part(4312)
        hamlet._cup(p,.098,-.008,.023,.017)
        cup=p.mesh('余人 · 奉酒')
        cup.parent=hand
    torso=next(c for c in actor.children if c.name.startswith('上身'))
    body.data=body.data.copy()
    hand.animation_data_clear()
    ad=torso.animation_data
    tracks=ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
    def sample(path,f):
        return tuple(c.evaluate(f) for c in tracks if c.data_path==path)
    blocks=body.data.shape_keys.key_blocks
    cycle=max(c.keyframe_points[-1].co.x for c in tracks)-1
    for i,block in enumerate(blocks):
        # The end of a cycle falls inside the take. Key both sides of the
        # loop identically, and sample the torso before solving the sleeve.
        f=1+cycle*i/(len(blocks)-1)
        t=(f-start+14)%cycle-14
        hip=Vector(sample('location',f))
        rot=Euler(sample('rotation_euler',f)).to_matrix()
        part=cast.Parts()
        if serving:
            lift=_step((t-5)/24)
            reach=_step((t-20)/25)
            shoulder=hip+rot @ Vector((.164,0,.402))
            wrist=hip+Vector((.134-.037*reach,-.218-.298*reach,
                              .194+.209*lift+.064*reach))
            elbow=cast.arm_elbow(shoulder,wrist+Vector((0,-.077,.028)),1)
            # Approximate the armhole of the seated robe at the shoulder seam.
            def yoke(a,z,h):
                return Vector(((.22+h)*sin(a),-(.131+h)*cos(a),z))
            cast.sleeve(part,None,None,shoulder,elbow,wrist,yoke=(yoke,rot,hip,1))
            q=Quaternion((0,0,1),-pi/2)
        else:
            lift=_step((t-6)/21)
            reach=_step((t-18)/20)
            settle=_step((t-39)/19)
            shoulder=hip+rot @ Vector((-.182,0,.402))
            grip=hip+rot @ Vector((-.26+.108*lift-.32*reach,-.19-.278*lift+.079*reach,
                                  -.164+.394*lift-.163*settle))
            elbow=cast.arm_elbow(shoulder,grip,-1)
            part.wrists=[]
            wrist=cast.hand_frame(part,None,-1,'talk',elbow,grip,rot,hip,0.)
            cast.sleeve(part,None,None,shoulder,elbow,wrist)
            q=part.wrists[0][-1] @ Quaternion((1,0,0),1.04*lift)
        # cast.gesture builds each side in order, leg first, sleeve last.
        off=len(block.data)//(1 if serving else 2)-len(part.v)
        for j,v in enumerate(part.v):
            block.data[off+j].co=v
        hand.location=wrist
        hand.rotation_quaternion=q
        for path in ('location','rotation_quaternion'):
            hand.keyframe_insert(path,frame=start+t)
    story.linear(hand)


def _gate(ground):
    import story
    f0=story.frame(132.12)
    f1=story.frame(134.45)
    guest,head=_stand_in('武陵渔人 · walk','还家 · 入篱')
    host,look=_stand_in('乡人 · talk','还家 · 让客')
    _invite(host,f0)
    stride=guest['walk_stride']/guest['walk_period']
    x,y=-8.15,117.45
    for f in range(f0,f1):
        t=f-f0
        turn=_step((t-14)/32)
        a=2.986+.134*turn
        guest.location=(x,y,ground.ground(x,y)-.004)
        guest.rotation_euler.z=a
        # Plant the outside foot. The face turns to the guest first, then
        # the shoulder opens into the courtyard on the spoken “要”.
        b=-1.22-.52*turn
        hx=-6.69+.143*(cos(-1.22)-cos(b))+.032*(sin(-1.22)-sin(b))
        hy=119.22+.143*(sin(-1.22)-sin(b))-.032*(cos(-1.22)-cos(b))
        host.location=(hx,hy,ground.soles(hx,hy,b))
        host.rotation_euler.z=b
        for actor in (guest,host):
            actor.keyframe_insert('location',frame=f)
            actor.keyframe_insert('rotation_euler',frame=f)
        nod=exp(-((t-30)/8.5)**2)
        _angle(look,f,.14*nod,atan2(x-hx,hy-y)-b-.28*nod)
        _angle(head,f,.201*exp(-((t-40)/7.)**2),-.52*(1-_step((t-35)/19)))
        x+=stride*sin(a)
        y-=stride*cos(a)
    for actor in (guest,host):
        actor.location.z=-700.
        for f in (1,f0-1,f1):
            actor.keyframe_insert('location',frame=f)
        story.linear(actor)


def _neighbours():
    import story
    # A low raised bed and a warm, woven partition behind the guests. The
    # heads in the two casements are actual members of the existing cast.
    panel=hamlet.Part(4033)
    panel.box((-3.065,-.987,.483),(1.91,.949,.424),'朽木')
    panel.box((-2.892,-1.04,1.127),(.396,.665,.045),'木胎')
    for dy in (-.22,.22):
        panel.box((-2.892,-1.04+dy,.9),(.317,.064,.41),'榆木')
    hamlet._wine(panel,-2.788,-.822,1.15)
    hamlet._cup(panel,-2.94,-1.111,1.15,.02)
    prev=None
    for j in range(24):
        z=.95+j*.063
        row=[]
        for i in range(51):
            x=-4.37+i*.047
            y=-.538+.012*sin(23*x)+.006*sin(47*x+.33*z)
            k=panel.loop([(x,y,z)])[0]
            row.append(k)
            r=((x+3.04)/.83)**2+((z-1.37)/.76)**2
            m=(.057+.69*exp(-r))*(.82+.097*sin(x*24)+.07*sin(x*47))
            panel.dye(k,(m,m*.71,m*.52))
        if prev:
            for i in range(50):
                panel.face((prev[i],prev[i+1],row[i+1],row[i]),'灯纱',smooth=True)
        prev=row
    screen=panel.mesh('余人 · 隔扇与坐榻',loc=_at(0,0,0),yaw=_YAW)
    story.hide_between(screen,175.32,182.35)
    for name,x,face in [('武陵渔人 · kneel',-3.328,1),('村妇 · kneel',-2.403,-1)]:
        actor,neck=_stand_in(name,'余人 · 窗下'+name.split()[0])
        actor.location=_at(x,-1.045,.695)
        actor.rotation_euler.z=_YAW+face*pi/2
        story.hide_between(actor,175.32,178.16)
        if face<0:
            _invite(actor,4209,True)
        for f in range(4209,4277,2):
            t=f-4209
            nod=exp(-((t-(48 if face>0 else 23))/9.)**2)
            _angle(neck,f,.18*nod,-.65 if face>0 else .043)


def build(ground):
    """Call at the end of story.actors so that mesh and pose links are live."""
    _gate(ground)
    _neighbours()

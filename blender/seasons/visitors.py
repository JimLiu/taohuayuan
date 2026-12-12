"""柳汀四时 · 银鳞、归鹭和燕子。

Run build() after the island and its canopy. The entire 38-second score uses
world-space paths. Frame 2281 closes each 60 Hz track on frame 1. The shot
ends one sample earlier, so there is no held frame at the loop point.
"""
from bisect import bisect_right
from math import sin, cos, pi, tau, exp, atan2, hypot
from random import Random

import bpy
import numpy as np
from mathutils import Vector as V, Quaternion as Q

import egrets
import fish
import ford
from livestock import _Model, _empty
from seasons.weather import DURATION, FPS, FRAMES, weights, ramp

X, Y, Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
WATER = ford.WATER
APEX = 859
LEAP = (APEX-1)/FPS
CENTRE = V((-20.382,96.527,WATER))
BURST = V((.91,-1.316,0.))


def _arc(t, a, b, c, d):
    return ramp(a,b,t)*(1-ramp(c,d,t))


def _route(points):
    """Closed, time-weighted Hermite curve. The birds complete their
    return journeys away from the island even while outside the frame.
    """
    knots=[(s,V(p)) for s,*p in points]
    ext=[(s+dt,p) for dt in (-DURATION,0,DURATION) for s,p in knots]
    clock=[s for s,p in ext]

    def sample(t):
        t %= DURATION
        j=bisect_right(clock,t)-1
        (a,p),(b,q),(c,r),(d,s)=ext[j-1:j+3]
        u=(t-b)/(c-b)
        v=(r-p)*((c-b)/(c-a))
        w=(s-q)*((c-b)/(d-b))
        return q+u*(v+u*(3*(r-q)-2*v-w+u*(v+w-2*(r-q))))
    return sample


# Two egrets round the southern landing in spring. They part off to
# the east. One makes a final low pass north of the pavilion in autumn.
_OUT=((0.,-46.,86.,3.6),(1.3,-39.,88.,2.2),(2.65,-32.,90.46,1.59),
      (3.85,-25.93,93.56,.792),(5.06,-21.31,95.12,1.471),
      (6.14,-20.08,99.85,2.297),(7.46,-18.97,106.73,2.23),
      (9.41,-18.7,116.17,3.67))
_RETURN=((11.95,-24.8,126.,4.63),(14.21,-37.,121.,3.54),
         (16.3,-42.5,111.,3.9),(17.92,-35.3,102.86,2.64),
         (19.19,-28.5,101.64,1.552),(20.30,-22.63,101.15,.717),
         (21.63,-16.1,100.52,1.55),(23.91,-5.84,93.65,4.31),
         (26.3,-7.91,81.14,5.72),(29.5,-19.24,70.12,5.25),
         (33.,-40.21,66.1,4.35),(35.8,-51.7,77.62,4.03))
_OTHER=((12.21,-7.51,126.,4.29),(15.69,7.69,119.34,5.61),
        (19.2,11.36,100.1,3.43),(22.35,6.81,85.6,3.51),
        (26.79,-10.28,66.53,4.97),(31.3,-32.36,59.47,5.26),
        (35.4,-50.14,74.34,4.481))
_HERONS=tuple(_route(_OUT+path) for path in (_RETURN,_OTHER))

# The small birds dip across the warm roof line and reappear above
# the high forks when the last of the snow melts.
_SWEEP=_route(((.5,3.8,76.3,5.1),(2.2,2.5,64.4,4.84),(4.4,-11.6,58.2,4.23),
        (6.3,-20.,68.,3.59),(8.,-22.69,78.,3.16),
        (9.22,-22.12,87.47,4.052),(10.33,-24.51,96.19,5.424),
        (10.98,-27.69,100.69,6.269),(11.91,-30.,108.,4.52),
        (14.,-38.94,121.,4.78),(17.,-60.,119.4,5.61),
        (20.1,-67.23,97.,3.44),(24.,-57.61,75.,4.81),
        (27.4,-47.32,85.,5.16),(30.1,-47.,104.,5.80),
        (31.88,-36.22,101.17,5.31),(32.99,-28.79,98.42,6.68),
        (33.59,-24.37,95.62,5.6),(34.92,-15.21,91.05,4.09),
        (36.38,-7.5,84.4,3.13)))


def _bird(track, i, t):
    u=tau*t/DURATION
    if track=='egret':
        p=_HERONS[i](t-i*.442)
        if i:
            p+=V((.76*sin(2*u),-.581*cos(2*u-.98),.687+.184*sin(3*u)))
        return p
    p=_SWEEP(t-i*.288)
    p+=V((i*(.716*sin(4*u+.6*i)-.48),i*.54*cos(3*u+.65*i),
          .144*sin(37*u+i*1.44)+.14*i*cos(9*u+i)+.392*i*_arc(t,32.78,33.16,34.04,34.76)))
    return p


class _Motion:
    """Collect the joints together, then write linear, editable curves.
    A single pass also keeps the quaternion signs continuous through turns.
    """
    def __init__(self):
        self.channels={}

    def pose(self,object_,f,p,q,scale=None):
        self.channels.setdefault((object_,'location'),[]).append((f,*p))
        self.channels.setdefault((object_,'rotation_quaternion'),[]).append((f,*q))
        if scale is not None:
            self.channels.setdefault((object_,'scale'),[]).append((f,*scale))

    def finish(self):
        tracks={}
        for (obj,attr),values in self.channels.items():
            obj.rotation_mode='QUATERNION'
            data=np.array(values,dtype='f')
            if attr=='rotation_quaternion':
                flips=(data[1:,1:]*data[:-1,1:]).sum(axis=1)<0.
                data[1:,1:]*=np.cumprod(np.where(flips,-1.,1.))[:,None]
            setattr(obj,attr,tuple(data[0,1:]))
            for i,v in enumerate(data[:,1:].T):
                if np.ptp(v)<1.e-7:continue
                if obj not in tracks:
                    action=bpy.data.actions.new('四时 · '+obj.name)
                    slot=action.slots.new('OBJECT',obj.name)
                    strip=action.layers.new('循迹').strips.new(type='KEYFRAME')
                    tracks[obj]=strip.channelbag(slot,ensure=True)
                    ad=obj.animation_data_create()
                    ad.action,ad.action_slot=action,slot
                curve=tracks[obj].fcurves.new(attr,index=i)
                pts=curve.keyframe_points
                pts.add(len(v))
                pts.foreach_set('co',np.column_stack((data[:,0],v)).ravel())
                pts.foreach_set('interpolation',np.full(len(v),1,dtype='i'))
                curve.update()
        self.channels.clear()


def _passerine_body():
    """A swallow in flight. Long, separate outer tail feathers steer
    into a bank. The lower breast is ivory, with a russet forehead.
    """
    m=_Model()
    night=(.011,.018,.034)
    glint=(.033,.067,.122)
    buff=(.82,.76,.59)
    rufous=(.46,.117,.034)
    m.loft([(0,.059,.006,.004,.004),(0,.037,.003,.012,.011),
            (0,.006,.001,.018,.016),(0,-.013,0,.019,.019),
            (0,-.029,.005,.016,.015),(0,-.041,.008,.006,.005)],
           glint,16,buff,3)
    m.oval((0,-.031,.011),(.015,.018,.015),night,sides=14)
    m.oval((0,-.038,.005),(.012,.014,.009),rufous,sides=12)
    m.oval((0,-.044,.018),(.009,.005,.005),rufous,sides=10)
    m.loft([(0,-.042,.009,.007,.005),(0,-.054,.009,.005,.002),
            (0,-.061,.008,.0006,.0003)],night,8)
    for s in (-1,1):
        m.oval((.0128*s,-.038,.013),(.0021,.0023,.0021),(.004,.005,.006),sides=8)
        for j in range(6):
            q=j/5
            length=.084+.057*q**4
            tip=s*(.005+.037*q)
            egrets._feather(m,(s*.005,.032,.003),(.52*tip,.071,.006),
                            (tip,length,-.008*q),(1,0,0),.006,glint if j%2 else night)
    return m


def _passerine_wing(side,index):
    """A pointed outer hand and a shorter arm with overlapping coverts."""
    m=_Model()
    s=side
    slate=(.019,.03,.054)
    if index==0:
        # Camber in the inner panel. Each pair of rings encloses the
        # leading edge, keeping a solid silhouette on a steep upstroke.
        for j in range(10):
            u=j/9
            for k in range(12):
                a=tau*k/12
                x=s*(.074*u-.005)
                y=-.009-.004*u+(.016+.006*sin(pi*u))*(1-cos(a))
                z=.004*sin(a)+.003*sin(pi*u)+.002*cos(a)
                m.v.append(V((x,y,z)))
                m.c.extend((*((.022,.044,.081) if k<6 else (.135,.147,.154)),1.))
                if j:
                    n=len(m.v)-1
                    h=n+1 if k<11 else n-11
                    face=(n-12,n,h,h-12)
                    m.f.append(face if s>0 else face[::-1])
        for k in range(8):
            u=k/7
            x=s*u*.061
            egrets._feather(m,(x,.001,.001),(x,.026,.002),
                (x-s*.009,.046-.009*u,-.006),(1,0,0),.0076,slate)
    else:
        for k in range(9):
            u=k/8
            dist=.101*(1-.897*u**1.61)
            egrets._feather(m,(-s*.007,-.01+.021*u,.002),
                (s*dist*.57,-.012+.053*u,.005),
                (s*dist,.019+.036*u,-.009*u),(0,1,0),.0068+.004*u,
                (.038,.052,.078) if k%2 else slate)
    return m


def _flight(kind,i):
    egret=kind=='egret'
    label=('白鹭 · ' if egret else '春燕 · ')
    root=_empty(label+('领飞','相随','掠枝')[i],(0,0,0))
    root.rotation_mode='QUATERNION'
    root.scale=((1.068,.948)[i] if egret else (1.038,.931,.978)[i],)*3
    root['旅鸟']=kind
    bind=egrets._bind
    if egret:
        bind('白鹭 · 躯干与尾羽',root,egrets._body)
        neck=[bind('白鹭 · 颈'+str(k+1),root,lambda:egrets._neck(k)) for k in range(3)]
        head=bind('白鹭 · 头冠与喙',root,egrets._head)
        bind('白鹭 · 眼',head,egrets._eyes,True)
        legs=[bind('白鹭 · '+name,root,lambda:egrets._legs(k))
              for k,name in enumerate(('胫','跗','趾'))]
        shape,span=egrets._wing,egrets.SPAN
    else:
        bind('春燕 · 玄背与剪尾',root,_passerine_body)
        shape,span=_passerine_wing,(.063,.101)
    wings=[[bind(label+('左' if s<0 else '右')+str(k+1),root,lambda:shape(s,k))
            for k in range(len(span))] for s in (-1,1)]
    motion=_Motion()
    for frame in range(1,FRAMES+2):
        t=(frame-1)/FPS
        pos=_bird(kind,i,t)
        # Out of sight behind the far water, sample the return more sparsely.
        if (pos.x+26.)**2+(pos.y-97.6)**2>15.4**2 and (frame-1)%3:
            continue
        dt=.078 if egret else .066
        a,c=(_bird(kind,i,t+d) for d in (-dt,dt))
        vel=(c-a)/(2*dt)
        accel=(a+c-2*pos)/(dt*dt)
        speed=max(.18,hypot(vel.x,vel.y))
        bank=atan2(vel.cross(accel).z/speed,9.81)
        limit=.52 if egret else .84
        bank=max(-limit,min(limit,bank))
        yaw=atan2(vel.x,-vel.y)
        pitch=-atan2(vel.z,speed)
        u=tau*t/DURATION
        if egret:
            # The lead bird glides over the water. The companion is still
            # rowing and starts its own glide after the first bird banks.
            beats=(111,118)[i]
            phase=beats*u+1.74*i+.79*sin(13*u+.86*i)+.46*sin(7*u)
            shift=.815*i
            glide=_arc(t,2.91+shift,3.35+shift,3.96+shift,4.45+shift)
            glide+=_arc(t,18.68,19.01,19.64,20.1)
            force=(.797+.081*sin(11*u+i))*(1-.963*glide)
            pos.z-=.029*force*cos(phase-.68)
            pitch+=.019*force*cos(phase+.7)
        else:
            beats=(312,339,304)[i]
            phase=beats*u+1.81*i+1.05*sin(21*u-i*.7)
            glide=ramp(-.94,.35,sin(47*u+1.76*i)+.42*sin(81*u+i))
            force=.862-.823*glide
            pos.z-=.006*force*cos(phase-.41)
            pitch+=.036*force*cos(phase+.4)
        motion.pose(root,frame,pos,Q(Z,yaw)@Q(Y,bank)@Q(X,pitch))

        for s,panels in zip((-1,1),wings):
            origin=V((s*.043,.017,.031)) if egret else V((s*.012,-.011,.008))
            for j,part in enumerate(panels):
                # The elbow leads the wrist. Primaries sweep back on the
                # recovery stroke and twist into a flatter gliding surface.
                if egret:
                    angle=phase-(0.,.339,.87)[j]
                    recovery=max(0.,-sin(angle))
                    elevation=(.154,.117,.046)[j]+force*((.94,.918,.86)[j]*cos(angle)
                               -(0.,.08,.29)[j]*recovery)+.13*s*bank
                    sweep=(.14,-.168,-.026)[j]+force*recovery*(.043,-.067,.329)[j]
                else:
                    angle=phase-.71*j
                    recovery=max(0.,-sin(angle))
                    elevation=.104-.063*j+force*(1.06*cos(angle)-.39*j*recovery)+.17*s*bank
                    sweep=.041+.116*j+.442*force*recovery*(.32+j)
                axis=V((cos(elevation)*cos(sweep),s*sin(sweep)*cos(elevation),s*sin(elevation)))
                chord=(0,1,-.031+force*.273*cos(angle+.82))
                motion.pose(part,frame,origin,egrets._basis(axis,chord))
                origin+=s*span[j]*axis
        if egret:
            # The neck retracts into an S in flight, the feet trail.
            # Compensate for most of the body lean to hold a steady gaze.
            eye=.039*sin(21*u+i)+.051*glide
            origin=V((0,-.091,.008))
            for j,part in enumerate(neck):
                q=Q(X,(1.429,-1.153,1.149)[j]+eye*(1.,-.76,.92)[j])
                motion.pose(part,frame,origin,q)
                origin+=q@V((0,0,.086))
            look=Q(Z,.104*sin(17*u+i)+.16*bank)@Q(Y,-.76*bank)@Q(X,-pitch+.054+eye)
            motion.pose(head,frame,origin,look)
            origin=V((0,.029,-.019))
            for j,part in enumerate(legs):
                q=Q(X,(1.493,1.534,-3.216)[j]+.027*sin(25*u+i))
                motion.pose(part,frame,origin,q)
                if j<2:origin+=q@V((0,0,-egrets.LIMB[j]))
    motion.finish()
    return root


def _clock(t):
    """One lap in a year. Winter slows the schools and the fish sink
    below the surface glare while the island is covered in snow.
    """
    u=tau*t/DURATION
    return u-.50*(sin(u-4.652)+sin(4.652))


# Each shoal takes a slightly different line around the island. Entries
# after the leading angle give variant, length, lag, lateral lane and depth.
_SCHOOLS=(
    (.029,((1,.492,0.,.018,.172),(0,.38,.141,-.133,.201),
           (3,.429,.197,.284,.189),(2,.344,.309,.013,.174),
           (0,.283,.373,.416,.214))),
    (2.041,((3,.472,0.,.016,.181),(2,.391,.114,.319,.167),
           (1,.374,.22,-.124,.197),(3,.445,.304,.242,.21))),
    (3.537,((0,.412,0.,.029,.18),(3,.337,.134,.358,.155),
           (2,.488,.169,-.115,.201),(1,.363,.307,.039,.208))),
)


def _cruise(t,angle,lag,lane,depth,index):
    u=tau*t/DURATION
    _,_,autumn,winter=weights(t%DURATION)
    phase=1.349*index
    swing=.084*sin(3*u+angle*5)+.014*sin(9*u+.7*phase)
    a=angle+lag-_clock(t)+swing
    da=lane+.084*sin(7*u+phase)+.062*cos(13*u+angle)
    # Give the flight of submerged steps its own pocket of open water.
    x=-26.10+(6.258+da)*sin(a)
    y=97.72-(4.079+da)*cos(a)-.198*exp(-((sin(a)-.397)/.274)**2)*max(0.,cos(a))
    h=depth+.024*cos(4*u+phase)+.011*sin(17*u+phase)
    z=WATER-h-.584*winter-.044*autumn
    return V((x,y,z))


def _carp(t):
    u=tau*t/DURATION
    dt=(t-LEAP+DURATION/2)%DURATION-DURATION/2
    r=abs(dt)
    a=1.282+_clock(LEAP)-_clock(t)
    x=-26.10+(6.18+.135*sin(4*u))*sin(a)
    y=97.72-(4.226+.139*cos(3*u))*cos(a)
    # The lateral acceleration flattens out before the launch, then
    # the fish coasts through the dive and turns back into the current.
    after=max(0.,r-.355)
    dx=min(r,.355)+.201*(1-exp(-after/.201))
    dy=min(r,.355)+.226*(1-exp(-after/.473))+.518*after
    turn=1-ramp(.432,1.865 if dt<0. else 2.11,r)
    x+=(CENTRE.x+BURST.x*(dx if dt>=0 else -dx)-x)*turn
    y+=(CENTRE.y+BURST.y*(dy if dt>=0 else -dy)-y)*turn
    # A half-second ballistic arc. The cubic below water matches the
    # vertical component of velocity at both crossings of the surface.
    d=.279+.038*cos(9*u)+.478*weights(t%DURATION)[3]
    if r<=.25:
        h=4.905*(.25**2-r*r)
    else:
        h=-d*(1-max(0.,1-(r-.25)*2.4525/(3*d))**3)
    return V((x,y,WATER+h))


def _species(index,mats):
    # Angular speeds differ even inside the same shoal. Each tail cycle
    # divides 2280 so the last body deformation continues through the cut.
    palette,period=( (1,30), (3,38), (4,20), (2,24), (3,19) )[index]
    m=fish._Mesh(palette)
    fish._body(m)
    fish._head(m)
    fish._fins(m)
    if index in (1,4):
        # Gold on the back, flecked with bronze. Leave the eyes intact.
        for j,(p,c) in enumerate(zip(m.v,m.color)):
            top=ramp(-.025,.106,p.z)*(1-ramp(.206,.271,p.x))
            bronze=.75+.21*cos(23*p.x+11*p.y)+.048*sin(82*p.y-17*p.x)
            k=top*bronze*(.92 if index==4 else .66)
            m.color[j]=tuple(c[n]*(1-k)+k*v for n,v in enumerate((.572,.216,.041)))+(1.,)
    ob=m.finish('柳汀 · '+('银鲫','金鲫','青鲫','乌鲫','跃鲤')[index],mats)
    samples,_=fish._swim(m)
    if index==4:
        # A different entry phase keeps the caudal fin legible at apex.
        samples=samples[6:-1]+samples[:7]
    fish.loop_keys(ob,samples,period,'汀前摆尾')
    return ob


def _swimmer(ob,path,index,length,jumper=False):
    ob.scale=(length,)*3
    ob['游鱼身长']=length
    motion=_Motion()
    for f in range(1,FRAMES+2):
        if (f-1)%4 and not (jumper and abs(f-APEX)<56):continue
        t=(f-1)/FPS
        u=tau*t/DURATION
        roll=.077*sin((39+index)*u+1.716*index)+.043*cos(12*u+.863*index)
        if jumper:
            roll+=.352*exp(-((t-LEAP-.032)/.191)**2)
        p,q=fish._pose(path,t,roll,.013 if jumper else .056)
        motion.pose(ob,f,p,q)
    motion.finish()


def _shoal():
    mats=fish._materials()
    out=[]
    types={}
    for angle,rows in _SCHOOLS:
        for variant,length,lag,lane,depth in rows:
            if variant not in types:
                ob=_species(variant,mats)
                types[variant]=ob.data
            else:
                ob=bpy.data.objects.new(types[variant].name,types[variant])
                bpy.context.scene.collection.objects.link(ob)
            j=len(out)
            path=lambda t:_cruise(t,angle,lag,lane,depth,j)
            _swimmer(ob,path,j,length)
            out.append(ob)
    carp=_species(4,mats)
    _swimmer(carp,_carp,len(out),.583,True)
    return [*out,carp]


def _spray():
    # A small crescent of beads follows the most energetic rim. Use two
    # droplets on one trajectory to limit the number of moving instances.
    m=_Model()
    m.oval((0,0,0),(1.,.949,1.),(.86,.933,.987),sides=8)
    m.oval((.67,-.11,-2.15),(.41,.38,.421),(.96,.98,1.),sides=6)
    mesh=m.build('柳汀 · 碎珠')
    mat=bpy.data.materials.new('飞沫 · 柳汀')
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(.768,.895,.934,1.)
    bs.inputs['Roughness'].default_value=.089
    bs.inputs['Transmission Weight'].default_value=.82
    bs.inputs['IOR'].default_value=1.333
    mesh.materials[0]=mat
    rng=Random(7531)
    rand=rng.uniform
    out=[]
    motion=_Motion()
    for frame,size,count,label in ((APEX-15,.86,13,'破水'),(APEX+15,1.17,19,'归水')):
        root=_empty('柳汀 · '+label,CENTRE+BURST*((frame-APEX)/FPS))
        root['water_contact_frame']=frame
        root['water_contact_strength']=size
        out.append(root)
        for j in range(count):
            bead=bpy.data.objects.new('柳汀 · 飞沫',mesh)
            bpy.context.scene.collection.objects.link(bead)
            bead.parent=root
            angle=tau*(j+rand(-.33,.33))/count
            axis=V((cos(angle),sin(angle),0))
            dense=j%3==0
            radius=rand(.009,.017) if dense else rand(.0044,.0098)
            speed=axis*rand(.30,1.071)+.138*BURST
            speed.z=(rand(.75,1.55) if dense else rand(1.1,2.123))*size**.5
            base=axis*rand(.026,.072)
            emit=rand(-2.96,2.7)
            life=2*speed.z/9.81
            # Outside their life the droplets rest at an identical
            # hidden position, so the matrix track itself also loops.
            last=frame+int(life*FPS)+10
            for f in [1,*range(frame-9,last+1),FRAMES+1]:
                age=(f-frame-emit)/FPS
                flying=-.05<age<life+.05
                if flying:
                    p=base+age*speed-4.905*age*age*Z
                    v=speed-9.81*age*Z
                    q=Z.rotation_difference(v.normalized())
                    s=radius*_arc(age,-.023,.016,life-.014,life+.024)
                    scale=max(.000097,s)
                    stretch=1.+(.78 if dense else .46)*v.length
                else:
                    p,q,scale,stretch=V((0,0,-1.61)),Q(),.000097,1.
                motion.pose(bead,f,p,q,(scale,.94*scale,scale*stretch))
    motion.finish()
    return out


def build():
    """Return the animated roots and the two water-contact markers."""
    fishes=_shoal()
    birds=[_flight('egret',i) for i in range(2)]
    birds.extend(_flight('swallow',i) for i in range(3))
    return [*fishes,*birds,*_spray()]

"""绮春版的面部造型与表演。Call install() only in the animated edition.

All coordinates below are in metres, with +Z up, -Y towards the audience.
The origin of a head is at its eye line. Its parent is the original neck
joint, so the sleeve, hand, prop, walk and sitting tracks remain untouched.
"""
from math import pi, sin, cos
import bpy
import numpy as np

import cast

TAU = pi*2
LAYER = '绮色'
PREFIX = '绮春 · '
_NAMES = dict(cast.NAMES, scholar='刘子骥')
_SKIN = dict(fisher=(.894,.432,.238), elder=(.917,.556,.332),
             man=(.787,.371,.205), woman=(1.,.593,.385),
             child=(1.,.59,.366), official=(.938,.509,.302),
             scholar=(.906,.483,.299))
_HAIR = dict(fisher=(.074,.028,.018), man=(.048,.021,.014),
             woman=(.054,.021,.029), child=(.112,.045,.025),
             official=(.033,.024,.032), elder=(.722,.667,.562),
             scholar=(.122,.116,.127))
# A restrained colour echo on the knots, pins and hat cords.
JADE = (.043,.315,.294)
CORAL = (.741,.113,.071)
GOLD = (.946,.494,.115)


def _mix(a,b,t):
    return np.asarray(a)+(np.asarray(b)-a)*np.asarray(t)[...,None]


def _ramp(t):
    v=np.clip(t,0.,1.)
    return v*v*(3.-2.*v)


def _unit(p):
    return p/np.maximum(1.e-10,np.linalg.norm(p,axis=-1,keepdims=True))


def _xyz(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)


def _curve(points,steps):
    """Open Catmull-Rom through the artist's cross-section landmarks."""
    a=np.asarray(points,dtype=np.float64)
    s=np.linspace(0.,len(a)-1,steps*(len(a)-1)+1)
    i=np.minimum(s.astype(int),len(a)-2)
    t=(s-i)[:,None]
    p,q,r,u=a[np.maximum(0,i-1)],a[i],a[i+1],a[np.minimum(i+2,len(a)-1)]
    return q+.5*t*((r-p)+t*(2*p-5*q+4*r-u+t*(3*q-p-3*r+u)))


def _surface(label):
    name=PREFIX+label
    if mat:=bpy.data.materials.get(name):
        return mat
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    bs=nodes.get('Principled BSDF')
    tint=nodes.new('ShaderNodeVertexColor')
    tint.layer_name=LAYER
    tint.location=(-400,285)
    mat.node_tree.links.new(tint.outputs[0],bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value={
        '桃肌':.56,'琥珀':.29,'明珠':.32,'丝光':.424,
        '金玉':.32,'丝绳':.67,'竹篾':.56,'红绡':.50,
    }.get(label,.55)
    if label=='桃肌':
        bs.inputs['Subsurface Weight'].default_value=.056
        bs.inputs['Subsurface Scale'].default_value=.012
    elif label=='明珠':
        bs.inputs['Emission Color'].default_value=(1.,.992,.943,1.)
        bs.inputs['Emission Strength'].default_value=.82
    elif label=='琥珀':
        bs.inputs['Coat Weight'].default_value=.068
        bs.inputs['Specular IOR Level'].default_value=.195
    elif label=='金玉':
        bs.inputs['Coat Weight'].default_value=.162
    return mat


class Sculpt:
    """Batch parametric patches. Later performance samples only need positions."""
    def __init__(self,pose_only=False):
        self.pose_only=pose_only
        self.points=[]
        self.colors=[]
        self.labels=[]
        self.faces=[]
        self.slots=[]
        self.start=0

    def sheet(self,mat,grid,color,wrap=False,close=False,reverse=False):
        grid=np.asarray(grid)
        m,n,_=grid.shape
        self.points.append(grid.reshape(-1,3))
        if self.pose_only:
            return
        self.colors.append(np.broadcast_to(color,grid.shape).reshape(-1,3))
        if mat not in self.labels:
            self.labels.append(mat)
        index=self.labels.index(mat)
        j=np.arange(n if wrap else n-1)
        i=self.start+n*np.arange(m-1)[:,None]
        a,b=i+j,i+(j+1)%n
        faces=np.stack((a,b,b+n,a+n),axis=-1).reshape(-1,4)
        self.faces.extend((faces[:,::-1] if reverse else faces).tolist())
        self.slots.extend([index]*len(faces))
        if close:
            low=list(range(self.start,self.start+n))
            high=list(range(self.start+n*(m-1),self.start+n*m))
            self.faces.extend((low,high[::-1]) if reverse else (low[::-1],high))
            self.slots.extend((index,index))
        self.start+=m*n

    def ball(self,mat,center,size,c,n=20,roll=0.,tilt=0.):
        t=np.arange(n)*TAU/n
        a=np.linspace(-1.55,1.55,n//2+1)[:,None]
        x=size[0]*np.cos(a)*np.cos(t)
        y=size[1]*np.cos(a)*np.sin(t)
        z=size[2]*np.sin(a)
        x,z=cos(roll)*x-sin(roll)*z,sin(roll)*x+cos(roll)*z
        y,z=cos(tilt)*y-sin(tilt)*z,sin(tilt)*y+cos(tilt)*z
        self.sheet(mat,_xyz(x,y,z)+center,c,True,True)

    def lock(self,mat,path,c,steps=4,n=12,normal=(0,-1,0),stripe=0.):
        """A rounded, tapered lock. The last two columns are width and depth."""
        line=_curve(path,steps)
        p=line[:,:3]
        tangent=_unit(np.gradient(p,axis=0))
        up=np.broadcast_to(normal,p.shape)
        side=_unit(np.cross(up,tangent))
        # Carry the transverse frame through curls at the end of a lock.
        flips=np.sum(side[1:]*side[:-1],axis=1)<0
        side[1:]*=np.cumprod(np.where(flips,-1.,1.))[:,None]
        out=np.cross(tangent,side)
        t=np.arange(n)*TAU/n
        w,d=np.maximum(.00023,line[:,3:5]).T
        offset=(w[:,None]*np.cos(t))[...,None]*side[:,None,:]
        offset+=(d[:,None]*np.sin(t))[...,None]*out[:,None,:]
        if stripe and not self.pose_only:
            glint=.84+.17*np.sin(t)+stripe*np.exp(-((np.cos(t)-.27)/.25)**2)
            c=np.asarray(c)*glint[:,None]
        self.sheet(mat,p[:,None,:]+offset,c,True,True)

    def vertices(self):
        return np.concatenate(self.points).astype('f')

    def mesh(self,label):
        name=PREFIX+label
        data=bpy.data.meshes.new(name)
        data.from_pydata(self.vertices().tolist(),[],self.faces)
        for tag in self.labels:
            data.materials.append(_surface(tag))
        data.polygons.foreach_set('material_index',np.asarray(self.slots,dtype='i'))
        data.polygons.foreach_set('use_smooth',np.ones(len(self.faces),dtype=bool))
        layer=data.color_attributes.new(LAYER,'FLOAT_COLOR','POINT')
        rgba=np.ones((self.start,4),dtype='f')
        rgba[:,:3]=np.concatenate(self.colors)
        layer.data.foreach_set('color',rgba.ravel())
        data.update()
        return data

    def finish(self,label,parent):
        return cast.attach(PREFIX+label,parent,self.mesh(label))


def _reuse(label,parent):
    mesh=bpy.data.meshes.get(PREFIX+label)
    return cast.attach(PREFIX+label,parent,mesh) if mesh is not None else None


# chin, jaw, apple of cheek, temples, forehead, crown
_SKULL=_curve([
    (-.143,.009,.013,-.047),(-.138,.049,.048,-.044),
    (-.123,.088,.078,-.035),(-.101,.118,.096,-.025),
    (-.075,.14,.111,-.016),(-.045,.153,.121,-.009),
    (-.004,.155,.128,-.004),(.04,.153,.131,.001),
    (.081,.144,.127,.005),(.119,.121,.113,.008),
    (.146,.086,.086,.009),(.162,.051,.054,.009),
    (.169,.011,.014,.009)],7).T


class Portrait:
    def __init__(self,role):
        self.role=role
        self.label=_NAMES[role]
        self.skin=np.array(_SKIN[role])
        self.hair=np.array(_HAIR[role])
        self.senior=role in ('elder','scholar')
        self.child=role=='child'
        self.woman=role=='woman'
        self.width={'man':.976,'elder':1.037,'scholar':.966,
                    'child':1.061,'official':.981}.get(role,1.)
        self.eye_x=.0595*self.width
        self.eye_z=-.006 if self.child else .001
        self.eye_w,self.eye_h={
            'fisher':(.036,.033),'child':(.04,.0375),'elder':(.034,.028),
            'official':(.033,.028),'woman':(.0375,.0338),
            'man':(.034,.0305),'scholar':(.033,.0285)
        }[role]
        self.smile={'fisher':.86,'elder':.92,'woman':.94,'child':1.,
                    'man':.8,'official':.41,'scholar':.64}[role]
        self.iris={'woman':(.273,.077,.052),'elder':(.216,.118,.045),
                   'child':(.329,.131,.039),'scholar':(.111,.156,.144)
                   }.get(role,(.26,.103,.031))

    def section(self,z):
        w,d,y=(np.interp(z,_SKULL[0],v) for v in _SKULL[1:])
        if self.child:
            w=w*(1.-.047*_ramp((-z-.079)/.055))
        if self.woman:
            w=w*(1.-.075*_ramp((-z-.041)/.079))
        if self.role in ('official','elder'):
            w=w*(1.+.048*_ramp((-z-.046)/.08))
        return w*self.width,d,y

    def relief(self,x,z):
        """Facial planes are part of the head, even in an extreme profile."""
        a=np.abs(x)
        young=self.child or self.woman
        nose=.0127 if young else .0195 if self.senior else .0169
        radius=np.square(x/(.019 if young else .022))+np.square((z+.033)/.016)
        bulb=np.exp(-.884*radius**1.31)
        bridge=.0083*np.exp(-np.square(x/.014)-np.square((z+.01)/.043))
        cheek=.012*np.exp(-np.square((a-.076)/.043)-np.square((z+.048)/.033))
        muzzle=.004*np.exp(-np.square(x/.055)-np.square((z+.074)/.031))
        eyes=.0069*np.exp(-np.square((a-self.eye_x)/.043)-np.square(z/.032))
        return bridge+nose*bulb+cheek+muzzle-eyes

    def front(self,x,z):
        w,d,y=self.section(z)
        return y-d*np.sqrt(np.maximum(0.,1.-np.square(x/w)))-self.relief(x,z)

    def skin_color(self,x,z):
        a=np.abs(x)
        flush=np.exp(-np.square((a-.087)/.039)-np.square((z+.046)/.026))
        flush+=.51*np.exp(-np.square(x/.023)-np.square((z+.034)/.017))
        glow=np.exp(-np.square((a-.043)/.074)-np.square((z-.035)/.079))
        red=(1.,.207,.16) if self.woman or self.child else (.93,.198,.097)
        rgb=_mix(self.skin,red,flush*(.775 if self.child or self.woman else .656))
        return rgb*(.96+.078*glow)[...,None]

    def base(self,m):
        z=_SKULL[0][:,None]
        # Extra front samples resolve the nose without weighting down the back.
        clock=np.linspace(-pi,pi,172,endpoint=False)
        t=clock-.497*np.sin(clock)
        w,d,cy=self.section(z)
        x=w*np.sin(t)
        y=cy-d*np.cos(t)
        mask=_ramp(np.cos(t)/.47)
        y-=self.relief(x,z)*mask
        c=_mix(self.skin,self.skin_color(x,z),mask)
        m.sheet('桃肌',_xyz(x,y,z),c,True,True)
        # A short neck reaches just inside the existing collar at every nod.
        z,w,d,y=_curve([(-.218,.036,.032,.017),(-.188,.047,.047,.017),
                         (-.149,.052,.048,.015),(-.103,.064,.057,.011),
                         (-.076,.071,.064,.006)],3).T
        t=np.arange(40)*TAU/40
        m.sheet('桃肌',_xyz(w[:,None]*np.sin(t),y[:,None]-d[:,None]*np.cos(t),
                            z[:,None]),self.skin*.953,True,True)
        for s in (-1,1):
            self.ear(m,s)
            self.sclera(m,s)
            if not self.senior:
                for x,z,r in ((.077,-.046,.00201),(.09,-.041,.00161),(.093,-.05,.0015)):
                    z-=.0026*(s<0)
                    c=_mix(self.skin_color(x,z),(.298,.064,.034),.441)
                    m.ball('桃肌',(s*x,self.front(x,z),z),(r,r*.69,r),c,10)
            if not self.child:
                x=.0117 if self.woman else .014
                z=-.042
                m.ball('桃肌',(s*x,self.front(x,z),z),(.00328,.00084,.00143),
                       self.skin*(.563,.397,.366),12,roll=s*.28)

    def ear(self,m,s):
        # Rounded lobule and folded outer helix, scooped from one surface.
        cx=.149*self.width
        t=np.arange(32)*TAU/32
        r=np.array([.014,.27,.48,.58,.73,.86,.94,1.])[:,None]
        x=cx+.028*r*np.cos(t)+.003*r*np.sin(t)
        z=-.016+.036*r*np.sin(t)
        y=.004-.013*np.exp(-np.square((r-.77)/.242))+.005*r*np.cos(t)
        c=_mix(self.skin,(.872,.272,.171),.74*(1.-_ramp((r-.45)/.28)))
        m.sheet('桃肌',_xyz(s*x,y,z),c,True,reverse=s>0)
        m.ball('桃肌',(s*cx,.012,-.016),(.028,.014,.0361),self.skin*.936,28)

    def globe(self,s,u,v,lift=0.):
        x=s*(self.eye_x+self.eye_w*u)
        z=self.eye_z+self.eye_h*(v+.047*u)
        d=.00034+.0155*np.maximum(0.,1.-.979*u*u-.981*v*v)**1.61
        y=self.front(x,z)-d-lift
        return _xyz(x,y,z)

    def sclera(self,m,s):
        t=np.arange(52)*TAU/52
        r=np.linspace(.008,1.,11)[:,None]
        u,v=r*np.cos(t),r*np.sin(t)
        c=_mix((.996,.925,.812),(.657,.451,.366),.44*_ramp((r-.61)/.4))
        c=c*(1.-.097*_ramp(v))[...,None]
        m.sheet('琥珀',self.globe(s,u,v),c,True,reverse=s>0)

    def iris_disk(self,m,s,xlook,zlook):
        # The iris follows the sclera, including its curvature towards the nose.
        # A honey-coloured lower sector and a finely striated limbal ring catch
        # the skylight. Two smaller reflections share the eye's tangent plane.
        rx=.692 if not self.child else .743
        rz=rx*self.eye_w/self.eye_h
        cx=-.071+s*.308*xlook
        cz=.041+.224*zlook
        t=np.arange(32)*TAU/32
        r=np.array([.005,.46,.62,.666,.715,.81,.91,.96,1.])[:,None]
        u,v=cx+rx*r*np.cos(t),cz+rz*r*np.sin(t)
        if not m.pose_only:
            hue=.86-.43*np.sin(t)+.095*np.sin(t*15.+r*3.)
            iris=np.array(self.iris)*hue[...,None]
            iris=_mix((.014,.006,.011),iris,_ramp((r-.62)/.09))
            iris=_mix(iris,(.026,.011,.017),_ramp((r-.88)/.101))
            # An upper crescent, cooler and softer than the pinlight.
            light=_ramp((v-.008)/.51)*_ramp((.95-r)/.26)
            iris=_mix(iris,(.36,.39,.48),light*.28)
        else:
            iris=None
        m.sheet('琥珀',self.globe(s,u,v,.00067),iris,True,reverse=s>0)
        for du,dv,size in [(-.235,.29,.0054),(.221,-.217,.0021)]:
            t=np.arange(13)*TAU/13
            radius=np.array([.016,.73,1.])[:,None]*size
            u=cx+s*du+radius*np.cos(t)/self.eye_w
            v=cz+dv+radius*np.sin(t)/self.eye_h
            m.sheet('明珠',self.globe(s,u,v,.00126),(.996,.99,.961),True,reverse=s>0)

    def lids(self,m,s,blink,wide,lift,smile,grief):
        # Both lids run over a complete eye, so the pupil stays circular as
        # the upper lid passes across it. They share a crease at full closure.
        t=np.linspace(-1.555,1.555,25)
        u=1.077*np.sin(t)
        taper=np.cos(t)
        meet=(-.127+.11*smile)*taper+.022*u
        for upper in (True,False):
            h=(.799+.226*wide+.17*lift-.81*grief if upper else
               -.726-.071*wide+.069*smile+.096*lift+.267*grief)
            h=min(.957,h)
            edge=h*taper*(1.-.144*u*u)-.039*u*taper-.021*u*taper
            edge=edge*(1.-blink)+blink*(meet+(-.025 if upper else .025))
            sign=1 if upper else -1
            outer=sign*1.24*taper
            # The outermost ring lies inside the cheek. The inner one rolls
            # over the whites before the pigmented margin turns inwards.
            weights=np.array([.0,.077,.23,.43,.628,.787,.9,1.])[:,None]
            v=edge+weights*(outer-edge)
            r=np.hypot(u,v)
            shift=.00146+.00038*np.sin(pi*weights)
            shift=shift-(shift+.000491)*_ramp((r-.953)/.251)
            grid=self.globe(s,u,v,shift)
            if not m.pose_only:
                c=self.skin_color(grid[:,:,0],grid[:,:,2])
                shade=.11 if upper else .017
                c=_mix(c,(.539,.145,.082),shade*(1.-weights))
            else:
                c=None
            m.sheet('桃肌',grid,c,reverse=(s<0)==upper)
            # Rounded lash line, broader at the far corner of the upper lid.
            thick=(.088 if upper else .026)*(.29+.89*taper+.219*u)
            if upper and self.woman:
                thick*=1.43
            v=edge+sign*np.array([-.47,.26,.93])[:,None]*thick
            height=np.array([.00226,.00318,.00254])[:,None]
            line=(.036,.012,.013) if upper else (.28,.102,.061)
            m.sheet('丝光',self.globe(s,u,v,height),line,reverse=(s<0)==upper)
            if upper and self.woman:
                for i in (20,21):
                    a,b,h=self.globe(s,u[i],edge[i],.00264)
                    m.lock('丝光',[(a,b,h,.0021,.0018),(a+s*.004,b+.001,h+.003,.0016,.0013),
                                   (a+s*.0076,b+.0025,h+.007,.00047,.00036)],
                           line,steps=2,n=6)

    def brow(self,m,s,inside,outside):
        old=self.role=='elder'
        base=.046 if old else .049
        c=(.875,.812,.68) if old else self.hair*.92
        x=np.array([.023,.034,.052,.074,.095,.103])*s*self.width
        z=base+np.array([.0,.004,.007,.007,.002,-.003])
        z+=np.linspace(.038*inside,.035*outside,len(z))
        z+=.0016*s*np.sin(np.arange(len(z))*.75)
        y=self.front(x,z)-np.array([-.00038,.0011,.00161,.00146,.00047,-.00024])
        r=np.array([.0021,.0063,.0066,.0058,.00335,.00065])
        r*=1.38 if old else .637 if self.woman else .84 if self.child else 1.
        m.lock('丝光',np.stack((x,y,z,r,r*.719),axis=1),c,steps=3,n=9,stripe=.124)

    def lips(self,m,smile,jaw,pucker):
        # One continuous strip from the lower lip through the tongue, opening
        # and upper teeth to the skin. Enamel vanishes when the lips touch.
        t=np.linspace(-1.557,1.557,36)
        u,g=np.sin(t),np.cos(t)
        span=(.032+.013*smile-.03*pucker)*self.width
        x=span*u
        centre=-.082+.0114*smile*(.58*u*u+.42*_ramp(abs(u)))+.0024*u*smile
        if self.child:
            centre+=.004
        gap=.00233+max(0.,jaw-.002)*.19
        if self.child:
            gap+=.0091*smile
        elif self.role=='fisher':
            gap+=.003*max(0.,smile)
        bottom=centre-(.813*gap)*g
        top=centre+.187*gap*g
        teeth=min(.0071,max(0.,gap-.0057)*.49)*(1.-.52*u*u)
        tongue=min(.008,max(0.,gap-.0074)*.345)*(1.-u*u)
        z=np.stack([bottom-.0071*g,bottom-.0048*g,bottom-.0022*g,bottom,
                    bottom+.00016*g,bottom+(.00017+tongue)*g,
                    bottom+(.00029+tongue)*g,top-(.00042+teeth)*g,
                    top-(.00029+teeth)*g,top-.00024*g,top,
                    top+.0029*g,top+.0065*g])
        lip=(.831,.153,.121) if self.woman else self.skin*(.936,.543,.614)
        dark=(.074,.019,.021)
        soft=_mix(self.skin,lip,.52)
        dye=np.array([self.skin,soft,lip,_mix(lip,dark,.33),(.764,.136,.143),
                      (.971,.265,.22),dark,dark,(.934,.828,.691),(.946,.857,.743),
                      dark,lip,self.skin])
        d=np.array([-.0013,.0015,.00246,.0019,.00141,.00125,.0011,.0009,
                    .00121,.00156,.00226,.00265,-.0016])[:,None]
        y=self.front(x,z)-d*(.46+.54*g)
        m.sheet('红绡',_xyz(x,y,z),dye[:,None,:])

    def perform(self,weights,pose_only=False):
        m=Sculpt(pose_only)
        grief=weights.get('mouthFrownLeft',0.)
        smile=self.smile+1.27*weights.get('mouthSmileLeft',0.)-8.32*grief
        if self.role in ('elder','fisher'):
            smile-=.182*weights.get('mouthPucker',0.)
        for s,side in ((1,'Left'),(-1,'Right')):
            blink=min(1.,weights.get('eyeBlink'+side,0.)*1.69)
            xlook=s*(weights.get('eyeLookOut'+side,0.)-weights.get('eyeLookIn'+side,0.))
            zlook=weights.get('eyeLookUp'+side,0.)-weights.get('eyeLookDown'+side,0.)
            wide=weights.get('eyeWide'+side,0.)-weights.get('eyeSquint'+side,0.)
            self.iris_disk(m,s,xlook,zlook)
            self.lids(m,s,blink,wide,zlook,smile,grief)
            down=weights.get('browDown'+side,0.)
            self.brow(m,s,weights.get('browInnerUp',0.)-.82*down+1.32*grief,
                      weights.get('browOuterUp'+side,0.)-.5*down-.43*grief)
        jaw=weights.get('jawOpen',0.)
        self.lips(m,smile,jaw,weights.get('mouthPucker',0.))
        return m

    def crown(self,m,covered,variant):
        # A single continuous hairline from brow to nape. Wind the low ridges
        # of the coif backwards towards the knot, keeping them off the face.
        t=TAU*np.arange(144)/144
        u=np.r_[0.,.018,.042,np.linspace(.071,1.,28)][:,None]
        f=np.cos(t)
        hairline=-.018+.073*f+.045*np.maximum(0.,f)**2
        hairline-=.025*_ramp(-f)+.007*np.sin(4*t+.21)
        if self.senior:
            hairline+=.014*np.maximum(0.,f)
        if self.woman:
            hairline-=.008*np.maximum(0.,f)
        z=hairline+(.169-hairline)*np.sin(u*1.56)
        w,d,y=self.section(z)
        ridge=np.cos(17*t+1.85*u+.75*np.sin(t*4.)+.67*np.sin(t*5.7)*np.sin(pi*u))
        grow=_ramp(u/.051)
        thick=-.002+(.016 if covered else .019)*grow
        thick=thick+(.0027*ridge+.002*np.sin(3*t+.32))*grow
        shell=_ramp((1.001-u)/.24)
        x=(w+thick*shell)*np.sin(t)
        y-= (d+thick*shell)*f
        y-=np.maximum(0.,f)*.004*_ramp((.119-z)/.084)
        z+=thick*u
        c=self.hair*(.934+.123*ridge+.089*grow)[...,None]
        if self.role=='scholar':
            silver=_ramp((abs(np.sin(t))-.8)/.17)*_ramp((.122-z)/.109)
            c=_mix(c,(.569,.539,.507),.79*silver)
        m.sheet('丝光',_xyz(x,y,z),c,True)
        m.ball('丝光',(0,.009,.17),(.043,.043,.0173),self.hair,24)
        # Each larger lock crosses its neighbour in a different plane.
        def wave(points,shade=1.,lift=.012):
            path=[]
            for x,z,width in points:
                x*=self.width
                # Sink each root slightly into the coif so the exposed
                # forelock has a round cross-section even in silhouette.
                u=len(path)/(len(points)-1)
                burial=.014*(1.-_ramp(u/.254))+.008*_ramp((u-.689)/.31)
                y=self.front(x,z)-lift-.006*_ramp((z-.045)/.081)+burial
                path.append((x,y,z,width,width*.724))
            m.lock('丝光',path,self.hair*shade,steps=5,n=14,stripe=.205)
        if covered and self.role in ('man','official'):
            pass
        elif self.child:
            wave([(-.081,.117,.017),(-.056,.107,.031),(-.032,.094,.029),
                  (-.024,.073,.015),(-.034,.065,.0016)],1.22)
            wave([(-.061,.128,.017),(-.022,.115,.028),(.013,.103,.028),
                  (.033,.082,.016),(.022,.07,.0015)],1.09,.018)
            wave([(.011,.132,.011),(.049,.108,.027),(.079,.09,.022),
                  (.104,.067,.015),(.108,.051,.002)],1.14)
            wave([(-.066,.109,.014),(-.092,.092,.027),(-.119,.068,.017),
                  (-.128,.044,.002)],.99)
        elif self.senior or self.woman:
            part=.012 if self.woman else -.006
            for s in (-1,1):
                high=.004 if self.woman else .018
                wave([(part-.008*s,.103+high,.012),(.041*s,.108+high,.023),
                      (.085*s,.099+high,.024),(.115*s,.074+high,.021),
                      (.138*s,.047,.016),(.137*s,.01,.002)],1.055)
                if self.woman:
                    wave([(.009,.106,.014),(.037*s,.09,.018),
                          (.079*s,.078,.015),(.112*s,.067,.008),
                          (.121*s,.05,.0014)],1.11,.017)
                else:
                    wave([(.04*s,.122,.009),(.073*s,.106,.017),
                          (.115*s,.085,.019),(.131*s,.059,.004)],1.04,.015)
        else:
            direction=-1 if variant==1 else 1
            def sweep(points,f,lift=.015):
                wave([(x*direction,z,r) for x,z,r in points],f,lift)
            sweep([(.046,.126,.016),(.014,.127,.031),(-.032,.116,.032),
                   (-.075,.092,.026),(-.109,.076,.013),(-.129,.048,.002)],.927)
            sweep([(.057,.121,.013),(.024,.111,.027),(-.012,.098,.024),
                   (-.048,.081,.013),(-.073,.08,.0019)],1.23,.023)
            sweep([(.044,.121,.015),(.072,.111,.025),(.105,.084,.022),
                   (.128,.057,.016),(.137,.033,.002)],1.08)
            if self.role=='fisher':
                sweep([(.043,.113,.008),(.03,.103,.018),(.004,.089,.012),
                       (-.018,.069,.0019)],1.09,.028)
        for s in (-1,1):
            # Soft sideburns tuck immediately in front of the ear.
            path=[(s*.108*self.width,-.042,.106,.005,.005),
                  (s*.124*self.width,-.052,.086,.018,.017),
                  (s*.139*self.width,-.059,.056,.024,.022),
                  (s*.145*self.width,-.054,.024,.021,.019),
                  (s*.14*self.width,-.052,-.003,.013,.016),
                  (s*.131*self.width,-.052,-.031,.0022,.0032)]
            c=self.hair if self.role!='scholar' else (.342,.319,.308)
            m.lock('丝光',path,c,steps=5,n=14,stripe=.116)
            if self.role in ('fisher','man','child'):
                curl=.013 if self.child else .006
                offset=.006*s
                wave([(s*.112,.074,.005),(s*.121,.056,.006),
                      (s*.125,.036+offset,.004),(s*(.125-curl),.021+offset,.001)],
                     1.12,.008)
            if self.woman:
                m.lock('丝光',[(s*.125,-.064,.055,.009,.009),
                       (s*.128,-.081,.022,.01,.009),(s*.131,-.082,-.01,.008,.006),
                       (s*.144,-.064,-.054,.0047,.004),
                       (s*.139,-.057,-.077,.0012,.0016)],self.hair*1.19,steps=5)

    def bun(self,m,center,size,tone,lean=0.):
        # Fold a handful of broad locks back over a knotted coil.
        t=TAU*np.arange(64)/64
        a=np.linspace(-1.514,1.522,23)[:,None]
        ridge=np.cos(8.*t+1.53*a)
        h=np.cos(a)*(.96+.052*ridge)
        x=size[0]*h*np.cos(t)
        y=size[1]*h*np.sin(t)
        z=size[2]*np.sin(a)
        p=_xyz(x*cos(lean)-z*sin(lean),y,z*cos(lean)+x*sin(lean))+center
        m.sheet('丝光',p,self.hair*(1.+.146*ridge)[...,None],True,True)
        m.ball('红绡',(center[0],center[1],center[2]-.7*size[2]),
               (size[0]*.875,size[1]*.896,.015),tone,30,lean)

    def ornament(self,m,variant):
        if self.role=='official':
            return
        if self.child:
            for s in (-1,1):
                self.bun(m,(s*.108,.019,.149),(.061,.064,.061),CORAL,-.34*s)
                for a in (-1,1):
                    m.lock('红绡',[(s*.103,.011,.121,.007,.006),
                           (s*.146,.008,.117,.012,.006),
                           (s*(.168+.008*a),.004+.022*a,.109+.009*a,.009,.005),
                           (s*(.19+.006*a),.003+.026*a,.101+.015*a,.003,.003)],
                           CORAL,steps=5)
                m.ball('金玉',(s*.141,-.019,.128),(.009,.009,.009),GOLD,16)
            return
        if self.woman:
            self.bun(m,(0,.084,.187),(.09,.082,.068),JADE)
            self.bun(m,(0,.114,.103),(.124,.079,.102),(.255,.095,.062))
            # A small five-petalled blossom on a transverse pin.
            m.lock('金玉',[(-.101,.047,.174,.0035,.0035),
                   (.079,.037,.183,.0046,.0046),(.132,.026,.19,.004,.004)],GOLD)
            cx,cy,cz=.108,.022,.192
            for a in np.linspace(0,TAU,5,endpoint=False):
                m.ball('红绡',(cx+.017*cos(a),cy,cz+.017*sin(a)),
                       (.017,.009,.012),(.982,.296,.253),18,a)
            m.ball('金玉',(cx,cy-.006,cz),(.011,.011,.011),GOLD,18)
            m.lock('金玉',[(cx+.008,cy,.182,.0016,.0016),
                   (cx+.028,cy-.014,.155,.0012,.0012),
                   (cx+.029,cy-.014,.13,.001,.001)],GOLD)
            m.ball('金玉',(cx+.029,cy-.014,.125),(.006,.006,.012),JADE,16)
            return
        tone=JADE if self.role in ('fisher','elder') else (.333,.127,.074)
        if self.role=='scholar':
            tone=(.13,.171,.217)
        if self.role=='man' and variant:
            tone=[CORAL,(.156,.244,.234),(.469,.145,.062)][variant]
        self.bun(m,(0,.033,.207),(.058,.062,.05),tone,.064)
        # The binding is just above the crown, visible from the supper table.
        t=np.arange(48)*TAU/48
        a=TAU*np.arange(11)[:,None]/10.
        width=.059+.0061*np.cos(a)
        q=_xyz(width*np.sin(t),.033-width*np.cos(t),
               .188+.0083*np.sin(a)+.0028*np.sin(t))
        m.sheet('红绡',q,tone,True)
        if self.role=='fisher':
            m.ball('金玉',(.028,-.022,.19),(.009,.007,.009),GOLD,16)
        if self.senior:
            m.lock('金玉',[(-.09,.033,.203,.001,.001),(-.062,.031,.202,.004,.004),
                   (.05,.024,.197,.0048,.0048),(.084,.021,.196,.006,.006)],GOLD)
            m.ball('金玉',(.083,.021,.196),(.01,.009,.01),tone,16)

    def beard(self,m):
        # Leave the lips uncovered throughout the answer and the sigh.
        if self.role not in ('elder','scholar','official'):
            return
        elder=self.role=='elder'
        c=self.hair*1.08 if elder else self.hair*.93
        for s in (-1,1):
            x=lambda u:s*u
            if elder:
                m.lock('丝光',[(x(.009),-.135,-.054,.007,.005),
                       (x(.024),-.141,-.056,.011,.009),
                       (x(.049),-.136,-.061,.013,.011),
                       (x(.068),-.128,-.074,.011,.009),
                       (x(.081),-.115,-.076,.008,.006),
                       (x(.087),-.107,-.066,.0008,.0008)],c,steps=5,n=14,stripe=.18)
            else:
                m.lock('丝光',[(x(.006),-.135,-.054,.003,.003),
                       (x(.02),-.14,-.056,.007,.005),
                       (x(.042),-.134,-.061,.006,.005),
                       (x(.061),-.121,-.069,.0045,.004),
                       (x(.069),-.116,-.067,.001,.001)],c,steps=5,stripe=.163)
        if self.role=='official':
            m.lock('丝光',[(0,-.111,-.113,.021,.006),(0,-.105,-.131,.023,.011),
                   (0,-.099,-.153,.014,.007),(0,-.093,-.161,.001,.001)],c)
            return
        for s in (-1,1):
            thickness=.032 if elder else .019
            m.lock('丝光',[(s*.132,-.055,-.014,.002,.002),(s*.132,-.064,-.034,.008,.008),
                    (s*.126,-.065,-.063,.013,.014),(s*.107,-.077,-.093,.02,.014),
                    (s*.076,-.099,-.119,thickness,.021),
                    (s*.041,-.107,-.148,thickness,.02),
                    (s*.023,-.102,-.169,.008,.009)],c*.86,5,14)
        m.ball('丝光',(0,-.081,-.14),(.084,.046,.047),c*.82,32)
        length=.208 if elder else .227
        for i in (-2,2,-1,1,0):
            x=i*.033
            w=.026 if i else .033
            reach=length-.018*abs(i)
            m.lock('丝光',[(x,-.092+.007*abs(i),-.098+.007*abs(i),w*.36,.006),
                  (.91*x,-.121+.008*abs(i),-.12,w,.018),
                  (.76*x,-.129+.008*abs(i),-.149,w,.018),
                  (.55*x,-.126+.005*abs(i),-(.157+reach)*.5,w*.715,.013),
                  (.33*x+.009,-.11,-reach,.002,.002)],
                  c*(1.-.077*abs(i)),steps=5,n=14,stripe=.12)

    def hairdo(self,m,covered,variant):
        self.crown(m,covered,variant)
        if not covered:
            self.ornament(m,variant)
        self.beard(m)


def cap(parent,magistrate):
    """Both the folded county headdress and the clerk's low cloth cap."""
    label='郡守 · 介帻' if magistrate else '随行 · 黑帻'
    if (obj:=_reuse(label,parent)) is not None:
        return obj
    if not magistrate:
        # The attendant starts out as one of the younger walking men.
        # Replace only this instance's coif. Its mesh is shared with villagers.
        skull=next((o for o in parent.children if o.name.startswith(PREFIX+'乡人')
                    and o.type=='MESH' and not o.data.shape_keys),None)
        if skull is not None:
            person=Portrait('man')
            bare=Sculpt()
            person.base(bare)
            person.hairdo(bare,True,0)
            skull.data=bare.mesh('小吏 · 帻下')
    m=Sculpt()
    navy=np.array((.041,.069,.107) if magistrate else (.073,.061,.059))
    trim=(.389,.102,.051) if magistrate else (.138,.066,.035)
    t=np.arange(72)*TAU/72

    def band(profile,color,pleats=False):
        z,w,d,y=_curve(profile,4).T
        v=_ramp((z-.125)/.071)[:,None]
        ridge=np.cos(12*t+1.31*np.sin(t))
        f=1.+.022*ridge*v if pleats else 1.
        q=_xyz(w[:,None]*f*np.sin(t),y[:,None]-d[:,None]*f*np.cos(t),
               z[:,None]+.012*np.cos(t)*(1.-v))
        m.sheet('丝绳',q,np.asarray(color)*(1.+.192*ridge*v)[...,None],True,True)

    if magistrate:
        band([(.066,.158,.143,.004),(.077,.166,.16,.003),
              (.11,.161,.166,.004),(.158,.135,.133,.012),
              (.196,.112,.102,.024),(.256,.101,.076,.044),
              (.272,.089,.061,.047),(.276,.031,.029,.047)],navy,True)
        band([(.068,.16,.158,.004),(.072,.167,.162,.004),
              (.079,.167,.165,.004),(.083,.164,.16,.004)],trim)
        # The piping turns into the upper edge of the russet band.
        band([(.079,.165,.164,.004),(.080,.168,.167,.004),
              (.082,.168,.168,.004),(.084,.164,.164,.004)],GOLD)
        m.ball('金玉',(0,-.163,.123),(.023,.009,.023),GOLD,24)
        m.ball('金玉',(0,-.17,.123),(.016,.007,.016),JADE,22)
        for s in (-1,1):
            m.lock('丝绳',[(s*.145,.018,.075,.022,.013),(s*.154,.023,.023,.019,.011),
                   (s*.157,.031,-.036,.017,.009),(s*.154,.042,-.056,.011,.007)],navy)
    else:
        band([(.061,.155,.147,.007),(.072,.168,.161,.005),
              (.114,.155,.16,.008),(.163,.129,.132,.011),
              (.223,.091,.094,.028),(.246,.066,.069,.033),
              (.252,.031,.031,.033)],navy,True)
        band([(.066,.161,.153,.005),(.071,.169,.163,.005),
              (.084,.167,.164,.005),(.09,.162,.158,.005)],trim)
    return m.finish(label,parent)


def hat(parent):
    """A rounded woven brim, jade band and the cord under the fisher's chin."""
    label='箬笠 · 春涧'
    if (obj:=_reuse(label,parent)) is not None:
        return obj
    m=Sculpt()
    t=np.arange(160)*TAU/160

    def point(t,r,h=0.):
        edge=.005*np.sin(3*t+.11)+.002*np.cos(t*5.)
        z=.219-.475*r+.098*r*np.cos(t)+edge*(r/.30)**2+h
        return _xyz(r*np.sin(t),-r*np.cos(t)-.006,z)

    # Keep a comparatively quiet underside. The narrow bevels on top and
    # the thicker turned edge get most of the sunlight when he looks down.
    r=np.linspace(.018,.295,18)[:,None]
    ridge=.077*np.sin(40*t)+.032*np.cos(80*t)
    honey=np.array((.897,.491,.135))
    m.sheet('竹篾',point(t,r),honey*(.97+ridge[:,None]),True,reverse=True)
    m.sheet('竹篾',point(t,r,-.009),(.572,.267,.071),True)
    for mid,width,shade in ((.294,.0078,(.526,.208,.037)),
                             (.286,.0038,GOLD),(.266,.0026,(.551,.265,.058)),
                             (.157,.0039,(.558,.271,.043))):
        a=np.arange(13)[:,None]*TAU/12
        q=point(t,mid+width*np.cos(a),-.002+width*np.sin(a))
        m.sheet('竹篾',q,shade,True)
    for i in range(40):
        a=TAU*i/40
        p=np.stack([point(a,r,.0007) for r in (.15,.175,.235,.268,.286)])
        width=np.array([.00075,.0018,.0022,.0024,.0014])
        m.lock('竹篾',np.column_stack((p,width,width*.69)),honey*1.11,2,6,normal=(0,0,1))
    for radius,w,c in ((.12,.022,JADE),(.097,.0029,GOLD),(.142,.0025,GOLD)):
        a=np.linspace(-1.47,1.47,7)[:,None]
        q=point(t,radius+w*np.sin(a),.001+.004*np.cos(a))
        m.sheet('丝绳',q,c,True,reverse=True)
    m.ball('金玉',(0,-.006,.211),(.033,.033,.013),(.792,.383,.069),28)
    for s in (-1,1):
        path=[(.151,-.046,.143),(.161,-.057,.084),(.16,-.068,.036),
              (.154,-.072,-.019),(.14,-.078,-.062),(.113,-.083,-.101),
              (.076,-.088,-.132),(.042,-.091,-.148),(.0,-.094,-.158)]
        m.lock('丝绳',[(s*x,y,z,.0036,.0034) for x,y,z in path],
               (.218,.089,.028),steps=4,n=9)
        m.lock('丝绳',[(0,-.094,-.158,.0048,.004),(.01*s,-.104,-.175,.0047,.004),
               (.014*s,-.114,-.193-.006*s,.003,.003)],JADE)
    m.ball('金玉',(0,-.097,-.159),(.009,.007,.008),GOLD,16)
    return m.finish(label,parent)


def cape(parent):
    """Overlapping curved rush leaves. Retain the original moving shoulder."""
    label,flex='蓑衣 · 叠穗','蓑衣 · 提肩'
    if _reuse(label,parent):
        return _reuse(flex,parent)
    mantle,arm=Sculpt(),Sculpt()
    straw=np.array((.648,.318,.068))

    def cape_point(t,u,h):
        rear=.5-.5*np.cos(t)
        q=1.-np.exp(-7*u)
        w=.093+.171*q+.016*u+.009*np.cos(5*t)*u
        d=.081+.082*q+.03*u
        drop=.112+.376*rear**1.57+.014*np.sin(5*t-.37)+.025*np.sin(3*t+.65)
        z=.552-.077*q-drop*np.maximum(0.,u-.079)**1.27
        return _xyz((w+h*q)*np.sin(t),-(d+h*q)*np.cos(t),z+h*(1.-.82*q))

    t=np.linspace(.555,TAU-.555,96)
    u=np.linspace(0,1.,17)[:,None]
    mantle.sheet('竹篾',cape_point(t,u,-.004),straw*.56,reverse=True)
    for layer,(end,count) in enumerate(((1.05,34),(.812,31),(.571,27))):
        for j,angle in enumerate(np.linspace(.59,TAU-.59,count)):
            section=arm if angle<1.43 else mantle
            a=np.arange(10)*TAU/10
            u=np.array([.0,.057,.11,.18,.27,.42,.63,.81,.93,.988,1.])[:,None]
            b=.099+.013*sin(j*3.+layer)
            width=b*(.79+.21*_ramp(u/.184))*(1.-.61*_ramp((u-.842)/.171))
            t=angle+width*np.cos(a)+.036*np.sin(u*4.+2.1*j+.94*layer)
            h=(.005+.0105*layer)*(.14+.86*_ramp(u/.135))
            h=h+.0088*np.sin(a)*(.26+.74*_ramp(u/.171))
            length=end+.053*cos(j*3.2+.96*layer)+.029*sin(4.5*j+layer)
            q=cape_point(t,u*length,h)
            c=straw*(.85+.128*layer+.119*sin(2.9*j+.3))
            c=c*(.93+.087*np.sin(a))[:,None]
            section.sheet('竹篾',q,c,True,True)
            if layer<2 or j%2==0:
                # One slim raised rib on the outer face of each sheaf.
                line=cape_point(t[:,2],u[:,0]*length,h[:,2]+.00105)
                w=.00158*(1.-_ramp((u[:,0]-.83)/.17)*.76)
                section.lock('竹篾',np.column_stack((line,w,w)),straw*1.25,1,5,
                             normal=(sin(angle),-cos(angle),.2))
    # Roll the cut roots inside a braided binding. Leave the front open
    # between the two ends where the fastening hangs.
    t=np.linspace(.528,TAU-.528,132)[:,None]
    a=TAU*np.arange(16)/16.
    for z,radius,c in ((.556,.018,(.512,.239,.052)),(.535,.012,(.694,.362,.082))):
        r=radius*np.cos(a)+.00086*np.cos(51*t)
        ring=_xyz((.1+r)*np.sin(t),-(.088+r)*np.cos(t),z+.85*radius*np.sin(a))
        yarn=(.96+.109*np.sin(43*t+2.*a))[...,None]
        mantle.sheet('丝绳',ring,np.array(c)*yarn,True,True,reverse=True)
    for s in (-1,1):
        mantle.lock('丝绳',[(s*.052,-.074,.551,.009,.008),
                (s*.061,-.119,.517,.008,.007),(s*.033,-.15,.476,.007,.006),
                (0,-.159,.455,.006,.006)],(.388,.147,.046),steps=5)
    mantle.ball('金玉',(0,-.163,.454),(.019,.009,.019),GOLD,20)
    mantle.ball('金玉',(0,-.17,.454),(.014,.006,.014),JADE,18)
    mantle.finish(label,parent)
    return arm.finish(flex,parent)


def _performance(role,pose,speaking,reaction,variant):
    """Keep the four original dialogue tracks and let listeners breathe."""
    if speaking:
        return '辞答',cast.EXCHANGE,cast.EXCHANGE//2,lambda f:cast.expression(role,f)
    if reaction=='punt':
        return '望花',96,48,cast.watch_mood
    if reaction=='greet':
        return '回礼',128,64,cast.reply_mood
    talk=pose=='talk'
    seed=list(_NAMES).index(role)*17+variant*11
    count=52 if talk else 43+seed%19
    period=104 if talk else count*3
    phase=TAU*(seed%count)/count
    def mood(t):
        def cue(where,width):
            x=(t/period-where+.5)%1.-.5
            return np.exp(-((x*period)/width)**2)
        blink=cue(((seed+6)%count)/count,2.75)
        a=TAU*t/period+phase
        look=.28*sin(a)+.15*cos(2*a)
        down=.42 if role=='scholar' else .246 if pose=='work' else .09
        jaw=(.075+.062*cos(9*a)+.034*sin(13*a))*max(0.,.31+cos(a)) if talk else 0.
        lift=.17*cue(.28,.149*period)
        w={'eyeBlinkLeft':.663*blink,'eyeBlinkRight':.668*blink,
           'browInnerUp':.055+lift,'browOuterUpLeft':lift*.91,
           'eyeLookOutLeft':look,'eyeLookInRight':look,
           'eyeLookDownLeft':down,'eyeLookDownRight':down,
           'jawOpen':max(jaw,0.),'mouthSmileLeft':.081*(1.+cos(2*a))}
        return w
    action='交谈' if talk else '俯首' if pose=='work' else '静听'
    return action+str(variant),period,count,mood


def face(kind,parent,speaking=False,scholar=False,reaction=None):
    role='scholar' if scholar else kind
    portrait=Portrait(role)
    actor=parent.parent.parent
    pose=actor.name.split(' · ')[-1].split('.')[0]
    variant=(int(abs(actor.location.x*1.46+actor.location.y*.73))%3
             if kind in ('man','woman','child') else 0)
    covered=(kind=='fisher' and pose not in ('kneel','sit')) or kind=='official'
    scale={'child':1.257,'woman':.964,'elder':1.008}.get(kind,1.)
    parent.scale=(scale,)*3
    parent.location=(0,-.012,.159*scale)
    label=portrait.label+(' · 笠下' if covered else '')+str(variant)
    if not _reuse(label,parent):
        m=Sculpt()
        portrait.base(m)
        portrait.hairdo(m,covered,variant)
        m.finish(label,parent)
    action,period,count,at=_performance(role,pose,speaking,reaction,variant)
    label=portrait.label+' · 表情 · '+action
    if _reuse(label,parent):
        return
    opening=portrait.perform(at(0))
    obj=opening.finish(label,parent)
    def keys():
        yield opening.vertices()
        for frame in range(1,count):
            yield portrait.perform(at(frame*period/count),True).vertices()
        yield opening.vertices()
    cast.loop_keys(obj,keys(),period,'神情 · '+action)


def _hand(kind):
    label=PREFIX+'掌指 · '+cast.NAMES[kind]
    if skin:=bpy.data.materials.get(label):
        return skin
    skin=bpy.data.materials.new(label)
    skin.use_nodes=True
    skin.diffuse_color=(*_SKIN[kind],1.)
    bs=skin.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=skin.diffuse_color
    bs.inputs['Roughness'].default_value=.55
    return skin


def _needlework(garment,label,panels):
    """Embroidery measured along the finished lapel, in torso space.

    The two edges of each stitch sit on neighbouring samples of the trimmed
    ribbon. This follows both the fall of the shoulder and the overlap at
    the waist without putting anything on the animated sleeve topology.
    """
    guest='武陵渔人' in label
    host='村老' in label or '访客' in label
    blossom='村妇' in label or '垂髫' in label
    name=PREFIX+'绣线 · '+label.split(' · ')[-1]
    thread=bpy.data.materials.get(name)
    if thread is None:
        c=(.744,.422,.111) if guest else (.785,.512,.261) if host else (
            (.956,.466,.205) if blossom else (.706,.417,.216))
        thread=bpy.data.materials.new(name)
        thread.use_nodes=True
        thread.diffuse_color=(*c,1.)
        bs=thread.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=thread.diffuse_color
        bs.inputs['Roughness'].default_value=.59

    for panel in panels:
        short=abs(panel[-1,4,0])<.066
        if short:
            panel=panel[:,::-1,:]
        spine=panel[:,5]
        arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(spine,axis=0),axis=1))]
        norm=_unit(np.cross(np.gradient(panel,axis=1),np.gradient(panel,axis=0)))
        norm*=np.where(norm[...,1:2]>0.,-1.,1.)

        def stroke(s,x,w=.00089):
            j=np.interp(s,arc,np.arange(len(arc)))
            # Widths authored on the returned lapel in cast.costume.
            k=np.interp(x,[-.017,-.01,0.,.009,.017],np.arange(3.,8.))
            a,b=j.astype(int),k.astype(int)
            u,v=(j-a)[:,None],(k-b)[:,None]
            def sample(field):
                return ((1.-u)*((1.-v)*field[a,b]+v*field[a,b+1])+
                        u*((1.-v)*field[a+1,b]+v*field[a+1,b+1]))
            normal=_unit(sample(norm))
            path=sample(panel)+.00046*normal
            across=w*_unit(np.cross(np.gradient(path,axis=0),normal))
            garment.patch(thread,np.stack((path-across,path+across),axis=1).tolist())

        begin=arc[np.flatnonzero((spine[:,1]<-.074)&(spine[:,2]<.512))[0]]
        end=arc[-1]-(.034 if short else .021)
        count=max(1,round((end-begin)/.043))
        pitch=(end-begin)/count
        for i in range(count):
            s=begin+pitch*(i+.5)
            if guest:
                # Two nested ripples follow the fisher's crossing collar.
                t=np.linspace(-1.885,1.885,15)
                for r in (.011,.006):
                    stroke(s+r*np.cos(t),r*np.sin(t))
            elif host:
                # A cloud hook with a small curled return.
                t=np.linspace(0.,1.,24)
                r=.0117-.0091*t
                stroke(s+.003+r*np.sin(2.19*pi*t),r*np.cos(2.19*pi*t))
                stroke(s-.0085*t,.0117-.0078*t*t,.00076)
            elif blossom:
                # A pair of slim leaves, alternately opening left and right.
                for side in (-1,1):
                    t=np.linspace(0.,TAU,13)
                    stroke(s+.005*side+.007*np.sin(t),side*(.005+.003*np.cos(t))+.002*np.sin(t))
            else:
                t=np.arange(5)*pi*.5
                stroke(s+.012*np.cos(t),.007*np.sin(t),.00079)


def install():
    """Install the portrait, wardrobe and headwear hooks of the petal edition.

    The county cap and the clerk's cap are made at different points in the
    original scene. Their final batched mesh is the sole shared hook here.
    """
    if cast.face is face:
        return
    prior_material=cast.material
    palms={'掌心 · '+name:kind for kind,name in cast.NAMES.items()}
    def material(name,*args,**kwargs):
        return _hand(palms[name]) if name in palms else prior_material(name,*args,**kwargs)
    class PortraitParts(cast.Parts):
        def patch(self,mat,rows,loop=False,caps=False):
            super().patch(mat,rows,loop,caps)
            if (not loop and len(rows)>45 and len(rows[0])==9 and mat and
                    mat.name.startswith('武陵 · 领 · ')):
                if not hasattr(self,'lapels'):
                    self.lapels=[]
                self.lapels.append(np.asarray(rows))

        def finish(self,name,parent,smooth=True,sub=0):
            if name.startswith('交领 · 束带 · ') and hasattr(self,'lapels'):
                _needlework(self,name,self.lapels)
            if name in ('帻','随行小吏 · 缁布束髻'):
                return cap(parent,name=='帻')
            return super().finish(name,parent,smooth,sub)
    cast.face=face
    cast.hat=hat
    cast.cape=cape
    cast.Parts=PortraitParts
    cast.material=material
    cast.hand_skin=lambda:_hand('fisher')

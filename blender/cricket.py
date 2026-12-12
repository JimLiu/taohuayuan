"""Lamp-lit field cricket, in millimetres beneath a single metre-scale root.

One 48-frame insert. The pulses of foley/cricket.flac land at offsets
3, 12, 22 and 31. Film-rate sampled strokes show their envelope, not the
acoustic carrier. The upper right wing folds over the left.

General posture reference: https://fieldguide.mt.gov/speciesDetail.aspx?elcode=IIORT44030
Right-over-left stridulation: https://pubmed.ncbi.nlm.nih.gov/34482021/
All geometry, patterns and animation here are original and texture-free.
"""
from math import cos, exp, pi, sin, sqrt, tau
from random import Random
import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree
from cast import Parts, attach, angles, loop_keys, Y, Z

START, END = 4329, 4376
AT = (-7.81, 120.09, .050)
# Start/end camera, focus points, lens and aperture for story.shot().
SHOT = ((-7.786,119.939,.091), (-7.793,119.944,.085),
        (-7.8065,120.087,.0578), (-7.806,120.0865,.0588), 99, 16)

def smooth(x):
    a=max(0.,min(1.,x))
    return a*a*(3-2*a)

def rot(a,axis='Y'):
    return Matrix.Rotation(a,3,axis)

def shade(name,rgb,rough,paint=False):
    label='促织 · '+name
    m=bpy.data.materials.get(label)
    if m: return m
    m=bpy.data.materials.new(label)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    tree=m.node_tree
    bs=tree.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Base Color'].default_value=(*rgb,1)
    if paint:
        node=tree.nodes.new('ShaderNodeVertexColor')
        node.layer_name='斑纹'
        node.location=(-380,235)
        tree.links.new(node.outputs['Color'],bs.inputs['Base Color'])
    return m

class Paint(Parts):
    """Keep pigment gradients fixed to the shell as the insect moves."""
    def __init__(self):
        super().__init__()
        self.tints={}

    def tint(self,colors):
        start=len(self.v)-len(colors)
        for j,c in enumerate(colors):
            self.tints[start+j]=(*c,1)

    def finish(self,name,parent):
        obj=super().finish('促织 · '+name,parent)
        if self.tints:
            data=obj.data.color_attributes.new(name='斑纹',type='FLOAT_COLOR',domain='POINT')
            colors=np.ones((len(self.v),4),dtype='f')
            for i,c in self.tints.items():
                colors[i]=c
            data.data.foreach_set('color',colors.ravel())
        return obj

    def loft(self,mat,stations,dye=None,n=28,power=1):
        """Section records are x, y, z, breadth, height in a local +X frame."""
        rows=[]
        colors=[]
        for j,(x,y,z,w,h) in enumerate(stations):
            row=[]
            for a in angles(n):
                c,s=cos(a),sin(a)
                q=c*max(.0001,abs(c))**(power-1)
                r=s*max(.0001,abs(s))**(power-1)
                # The cast of tiny ridges keeps the glossy cuticle from
                # reflecting the lamp as a flat unbroken white stripe.
                ripple=1+.0041*sin(13.8*x+7.08*a)+.0053*cos(6*x+12.43*a)
                row.append((x,y+w*q*ripple,z+h*r*ripple))
                if dye: colors.append(dye(j,x,q,r))
            rows.append(row)
        self.patch(mat,rows,True,True)
        if dye:self.tint(colors)

def make_paints():
    global SHELL,COAT,EYE,DARK,HAIR,JOINT,AMBER,HONEY,CAST,VEIN,EDGE,LEAF,DEW,STONE
    SHELL=shade('栗漆 · 甲壳',(.068,.031,.01),.307,True)
    COAT=shade('翅面',(.12,.061,.026),.348,True)
    EYE=shade('复眼 · 斑瞳',(.026,.011,.006),.157)
    DARK=shade('腹节',(.029,.011,.007),.474)
    HAIR=shade('绒刺',(.172,.09,.042),.59)
    JOINT=shade('褐漆 · 足节',(.150,.063,.016),.325)
    AMBER=shade('琥珀',(.259,.105,.029),.447)
    HONEY=shade('蜜色',(.41,.215,.072),.413)
    CAST=shade('甲面',(.097,.038,.013),.34,True)
    VEIN=shade('翅脉',(.072,.028,.014),.284)
    EDGE=shade('琥珀漆 · 棱光',(.211,.117,.026),.258)
    LEAF=shade('透光花叶 · 落英',(.28,.33,.074),.612,True)
    DEW=shade('露滴 · 石上',(.33,.41,.43),.07)
    drop=DEW.node_tree.nodes['Principled BSDF'].inputs
    drop['Transmission Weight'].default_value=.93
    drop['IOR'].default_value=1.333
    STONE=shade('旧石 · 庭阶',(.151,.133,.115),.634,True)

def tuft(part,rand,p,d,n=4):
    part.tube(HAIR,[V(p),V(p)+V(d)*.52,V(p)+V(d)],(rand.uniform(.013,.025),.01,.002),n)

def trunk(parent):
    part=Paint()
    rand=Random(424)
    part.ball(DARK,(-3.34,0,-.38),(8.5,2.73,2.48),36)
    # Independently rimmed abdominal tergites and paired cerci.
    for j in range(10):
        x=-11.93+j*1.19
        t=(9-j)/9
        z=-.41-.64*t
        w=3.02-1.76*t**3
        h=2.6-1.25*t**3
        row=[(x+a,0,z+b,w*s,h*s) for a,b,s in [
             (-.21,-.05,.86),(-.14,-.01,.957),(0,0,1.02),(.25,.02,1.015),(.96,.08,1),
             (1.14,.1,.97),(1.22,.1,.94)]]
        def color(i,x,q,r):
            c=V((.143,.06,.023))*(.74+.27*sin(4*r+.5)+.25*r)
            if i in (1,2):c*=1.66
            if -.53<r<-.12 and i in (2,3):c+=V((.219,.124,.052))
            return c
        part.loft(SHELL,row,color,n=24)
    for s in (-1,1):
        base=V((-11.9,s*1.09,-1.13))
        vec=V((-7.42,2.96*s,2.14))
        def arc(u):return base+vec*u+V((0,s*.3,.45))*sin(pi*u)
        part.tube(CAST,[arc(i/34) for i in range(35)],[.293-.27*i/34 for i in range(35)],9)
        part.tint([V((.088,.034,.014))*(1+.002*i+.25*(i%4==2)) for i in range(35) for k in range(9)])
        for i in range(64):
            a=rand.uniform(0,tau)
            u=rand.uniform(.02,.983)
            n=V((-.46,cos(a),sin(a)))
            tuft(part,rand,arc(u)+n*(.225-.21*u),n*rand.uniform(.21,.58))
    # Thoracic pleura, skirt and the rounded, cut-away shield.
    part.ball(JOINT,(1.5,0,-.41),(3.55,2.77,2.81),30)
    for s in (-1,1):
        for j in range(3):
            part.ball(JOINT,(-.81+2.31*j,2.04*s,-.84),(.98,1.05,1.59),16,rot(.51))
            part.tube(AMBER,[(-1.45+2.31*j,2.93*s,-.82),(-.9+2.31*j,3.1*s,-.59),
                             (-.5+2.31*j,2.92*s,-.3)],[.018,.064,.027],6)
    pigment=V((.11,.043,.017))
    def shield(j,x,q,r):
        c=pigment*(.84+.27*r+.24*sin(x*1.8+2.1*r)+.09*sin(19*q-6*x))
        c+=V((.346,.192,.069))*exp(-((r+.029+.23*sin(x*1.61))/.17)**2)*smooth((abs(q)-.68)/.25)
        if j in (1,2,22,23):c*=2.3
        c+=V((.162,.087,.026))*exp(-((r-.76-.088*cos(x*2.75))/.09)**2)
        return c*rand.uniform(.71,1.32)
    stations=[]
    for j in range(25):
        u=j/24
        w=1-.101*(j in (0,24))-.045*sin(pi*u)+.03*(j in (2,22))
        stations.append((1.61+4.14*u,0,.57,3.37*w,2.97*w))
    part.loft(SHELL,stations,shield,n=42,power=.775)
    for s in (-1,1):
        for i in range(43):
            x=rand.uniform(1.86,5.5)
            a=rand.uniform(-.9,1.29)
            c,r=cos(a),sin(a)
            w=1-.045*sin(pi*(x-1.61)/4.14)
            pos=V((x,3.34*s*c**.775*w,.57+2.93*r*abs(r)**(-.225)*w))
            tuft(part,rand,pos,V((-.87,s*c,r))*rand.uniform(.18,.495))
    return part.finish('胸腹与尾须',parent)

def face(parent):
    part=Paint()
    rand=Random(514)
    # +X faces screen right. The head pivots behind the large lateral eyes.
    rows=[]
    for j in range(33):
        a=-1.48+j*2.96/32
        rows.append((1.96+2.57*sin(a),0,.11-.28*sin(a),3.06*cos(a)**.81,3.19*cos(a)**.8))
    def color(j,x,q,r):
        c=V((.105,.041,.016))*(.74+.42*r+.16*sin(3*x+4*r))
        c+=V((.222,.101,.022))*exp(-((abs(q)-.367+.056*sin(x))/.072)**2)*smooth((r-.61)/.31)
        c+=V((.065,.032,.012))*exp(-((r+.5+.11*sin(4*x))/.08)**2)
        c+=V((.14,.067,.023))*exp(-((r+.19+.16*cos(x*8))/.125)**2)
        return c*rand.uniform(.77,1.22)
    part.loft(SHELL,rows,color,n=48)
    for s in (-1,1):
        base=V((2.85,2.41*s,.89))
        angle=rot(-.37*s,'Z') @ rot(.34)
        part.ball(EDGE,base,(1.21,.744,1.34),28,angle)
        part.ball(EYE,base+V((.048,.145*s,.01)),(1.155,.864,1.26),42,angle)
        # Ocellus, clypeus, paired mandibles and low labial palps.
        part.ball(AMBER,(3.91,1.05*s,1.72),(.204,.19,.202),14)
        part.ball(JOINT,(4.13,1.11*s,-.96),(.425,.96,.749),18,rot(.28))
        part.ball(DARK,(3.82,1.39*s,-1.86),(.59,.992,1.23),18,rot(.31))
        part.tube(JOINT,[(3.99,1.61*s,-2.08),(4.45,1.31*s,-2.45),(4.79,.67*s,-2.72),
                    (4.53,.19*s,-2.79)],(.409,.297,.248,.056),10)
        part.tube(AMBER,[(4.04,1.11*s,-2.46),(4.71,.965*s,-3.28),(4.51,1.17*s,-3.69),
                        (4.74,1.28*s,-4.02)],(.111,.139,.103,.061),7)
        part.ball(EDGE,(4.25,1.26*s,.51),(.4,.43,.46),14)
        for j in range(54):
            t=rand.uniform(-1.28,-.19)
            a=rand.uniform(-.13,.89)
            p=V((1.96+2.54*sin(a),s*3.06*cos(a)**.81*cos(t),.11-.28*sin(a)+3.17*cos(a)**.8*sin(t)))
            tuft(part,rand,p,V((.52,s*cos(t),sin(t)))*rand.uniform(.22,.49))
    part.ball(JOINT,(4.314,0,-1.24),(.516,1.285,.71),20)
    part.tube(HONEY,[(4.58,-.89,-1.22),(4.817,0,-1.44),(4.58,.89,-1.22)],(.031,.056,.026),7)
    head=part.finish('螓首',parent)
    head.location=(5.36,0,.01)
    return head

def feeler(parent,s):
    part=Paint()
    for m,pts,r in [
            (AMBER,[(0,0,0),(.38,s*.191,.17),(.64,s*.37,.45)],(.266,.246,.192)),
            (DARK,[(.61,s*.37,.45),(.934,.52*s,.678)],(.16,.183))]:
        part.tube(m,pts,r,10)
    def curve(f):
        pts=[]
        for i in range(41):
            a=i/40
            yaw=.38*s+.13*sin(f*.28+s*1.7+2.5*a)+.075*sin(f*.62+a*3)+.18*s*a
            pitch=.48-.53*a+.22*sin(.227*f+s*2.1+1.58*a)+.081*sin(.683*f-1.73*a)
            pitch-=.209*smooth((f-35)/4)+.49*smooth((f-40)/3)
            if i==0:pos=V((.898,.499*s,.67))
            else:pos+=V((cos(yaw)*cos(pitch),sin(yaw)*cos(pitch),sin(pitch)))*.696
            pts.append(pos.copy())
        return pts
    def whip(f):
        p=Paint()
        p.tube(CAST,curve(f),[.112-.072*t/40+.008*cos(pi*t) for t in range(41)],7)
        return p.v
    # The tip lags the flagellum. The shot is exactly one absolute-key period.
    start=len(part.v)
    part.tube(CAST,curve(0),[.112-.072*t/40+.008*cos(pi*t) for t in range(41)],7)
    part.tint([V((.093,.044,.016))*(.8+.7*(j%2)+.41*sin(.42*j)) for j in range(41) for i in range(7)])
    ob=part.finish('鞭节',parent)
    ob.location=(4.281,1.27*s,.56)
    loop_keys(ob,(part.v[:start]+whip((1+j-START)%48) for j in range(49)),48,'探路')
    return ob

def palp(parent,s):
    part=Paint()
    points=[(0,0,0),(.63,.52*s,-.62),(1.112,.72*s,-1.61),(2.17,.48*s,-2.08),(2.97,.741*s,-2.29)]
    for i in range(4):
        part.tube(AMBER if i in (0,2) else JOINT,points[i:i+2],(.132,.108),9)
        part.ball(JOINT,points[i],(.176,.18,.162),10)
    part.ball(EDGE,points[-1],(.397,.194,.182),14,rot(.29))
    ob=part.finish('颚须',parent)
    ob.location=(3.39,1.82*s,-1.88)
    return ob

def wing(parent,s):
    part=Paint()
    rand=Random(448+s)
    # The lateral field folds down over the body. The dorsal field carries a
    # large resonating cell and transverse braces, separate from the rib rim.
    def skin(u,v,raise_=0.):
        tip=max(.012,1-smooth((u-.785)/.226))**.44
        w=(.73+.30*smooth(u/.28))*tip
        x=-14.0*u+.79*v*v*tip+.74*(1-u)*v
        y=s*(-1.36*tip+(4.79*v+.21*sin(4.7*v))*w)
        z=.38*sin(4.1*u)-.89*u-(.28*v+.33*v*v+2.48*smooth((v-.65)/.46))*tip-1.27*(1-tip)
        z+=.068*sin(22*v+1.6*u)*sin(pi*u)
        return V((x,y,z))+V((0,s*smooth((v-.66)/.34),1-smooth((v-.66)/.34)))*raise_
    def pigment(u,v):
        light=exp(-((u-.156)/.108)**2-((v-.643)/.21)**2)
        mirror=exp(-((u-.577)/.152)**2-((v-.32)/.218)**2)
        rib=cos(v*31+u*1.2)
        return (V((.152,.085,.037))*(1+.43*rib+.138*sin(36*u-8*v))+
                V((.473,.3,.108))*light+V((.175,.114,.053))*mirror)
    rows=[]
    colors=[]
    for i in range(43):
        row=[]
        for j in range(27):
            u=i/42
            v=(j if s==1 else 26-j)/26
            row.append(skin(u,v))
            colors.append(pigment(u,v)*rand.uniform(.73,1.27))
        rows.append(row)
    part.patch(COAT,rows)
    part.tint(colors)
    def vein(uv,r=.032,m=VEIN):
        part.tube(m,[skin(u,v,r*.42) for u,v in uv],r,5)
    for j in (0,.57,.649,.74,.84,.925,1):
        vein([(i/32,j+.025*sin(pi*i/32)*sin(11*j+i/18)) for i in range(33)],
             .061 if j in (0,.649,1) else .035,EDGE if j in (.649,.925) else VEIN)
    vein([(.559+.148*cos(a),.291+.235*sin(a)+.058*cos(a)) for a in angles(31)+(0,)],.056,EDGE)
    vein([(.49+.142*u,.067+.44*u-.032*sin(u*pi)) for u in (j/9 for j in range(10))])
    for k in range(3):
        vein([(.373-.24*u+.072*k+.015*sin(pi*u),.56-.56*u) for u in (j/12 for j in range(13))],
             .031,VEIN if k else EDGE)
    for j in range(19):
        u=.083+.043*j+rand.uniform(-.011,.011)
        bend=rand.uniform(-.027,.028)
        end=rand.choice((.748,.922,.995,.993,.998))
        vein([(u+.032*t+bend*sin(2.4*t),.648+(end-.648)*t) for t in (k/6 for k in range(7))],.019)
    for k in range(5):
        vein([(.721+.24*t,.126*k+.055*t) for t in (j/8 for j in range(9))],.023)
    ob=part.finish('覆翅' if s<0 else '鸣翅',parent)
    ob.location=(1.695,0,3.28 if s<0 else 3.005)
    return ob

def leg(parent,s,j,stone):
    hind=j==2
    # Rest points are in mm from stone surface, in the neutral body frame.
    def point(x,y,z):
        return V((x,s*y,z))
    hip=[point(3.8,1.98,4.34),point(1.25,2.19,4.15),point(-1.18,2.12,4.35)][j]
    knee=[point(7.29,4.23,5.4),point(.33,5.34,5.26),point(-9.4,4.99,11.29)][j]
    ankle=[point(9.44,5.43,.33),point(-.89,6.51,.31),point(-12.64,6.4,.43)][j]
    if s>0:
        knee.x+=[-.86,1.02,.36][j]
        ankle.x+=[-1.44,1.38,1.3][j]
    a,b=(knee-hip).length,(knee-ankle).length
    upper=Paint()
    rand=Random(14+j*8+s)
    def stripe(i,x,q,r):
        t=x/a
        bright=exp(-((r+.54-.1*sin(t*5.2))/.17)**2)
        parallel=smooth((.68-r)/.27)*smooth((r+.39)/.23)
        band=sin(40*t+abs(r)*2.1+1.67*r)
        cut=smooth((band-.02)*1.52)*parallel
        c=V((.193,.094,.024))*(.91+.6*cut-.37*parallel+.26*r)
        c+=V((.319,.171,.052))*bright
        c*=.86+.116*sin(67*t-.61*r)
        if i in (1,2,36): c*=.44
        if i in (32,33): c*=1.64
        return c*rand.uniform(.63,1.41)
    if hind:
        widths=[]
        for i in range(39):
            t=i/38
            w=(.53+1.135*(1-smooth((t-.31)/.56)))*(.37+.63*smooth(t/.23))
            w+=.11*sin(t*5.7)+.326*exp(-((t-.942)/.065)**2)
            widths.append((a*t,0,.122*sin(pi*t),w*.69,w))
        upper.loft(SHELL,widths,stripe,26)
        for sign in (-1,1):
            upper.tube(EDGE,[(x,sign*w*.79,z+.61*h) for x,y,z,w,h in widths[1:-5]],.046,5)
        for i in range(2,36):
            x,_,z,w,h=widths[i]
            theta=rand.uniform(-1.69,1.69)
            tuft(upper,rand,(x,s*w*cos(theta),z+h*sin(theta)),
                (rand.uniform(.16,.33),s*.14*cos(theta),.149*sin(theta)))
    else:
        widths=[(a*t,0,.04,.586*z,.706*z) for t,z in [
                 (0,.63),(.082,.9),(.16,1),(.36,1.07),(.54,.97),(.66,.855),(.89,.583),(.98,.59),(1,.51)]]
        upper.loft(SHELL,widths,lambda i,x,q,r: V((.176,.079,.024))*(1.125+.63*r+.48*cos(x*3)),n=16)
        upper.tube(AMBER,[(x,w*s*.835,z-h*.551) for x,_,z,w,h in widths],.056,6)
    upper.ball(JOINT,(0,0,0),(.91,.815,.93) if hind else (.521,.513,.54),14)
    size=.596 if hind else .346
    upper.ball(DARK,(a,0,0),(size*1.21,size,size),16)
    upper.ball(EDGE,(a,size*.94*s,0),(size*.577,size*.27,size*.582),12)
    femur=upper.finish('后股' if hind else '步足股节',parent)
    lower=Paint()
    radius=.354 if hind else .244
    stations=[]
    for i in range(25):
        t=i/24
        w=radius*(.81+.32*cos(pi*t)**6)
        stations.append((b*t,0,0,w,w))
    def tibia(i,x,q,r):
        return V((.195,.089,.026))*(.88+.36*r+.37*sin(x*.8))*(.41 if i in (1,2,20) else 1.66 if i==4 else 1)
    lower.loft(SHELL,stations,tibia,n=14)
    if hind:
        for sign in (-1,1):
            for i in range(7):
                x=b*(.31+i*.094+.019*sign)
                h=.587+.042*i
                lower.tube(EDGE,[(x,sign*.14,.13),(x+.19,sign*.26,.319),
                         (x+.31,sign*.42,h*.71),(x+.647,sign*.55,h)],(.14,.113,.07,.009),7)
    for i in range(24 if hind else 12):
        x=rand.uniform(.13,b-.19)
        t=rand.uniform(-2.5,2.5)
        tuft(lower,rand,(x,radius*.76*cos(t),radius*.76*sin(t)),(.28,.244*cos(t),.237*sin(t)))
    lower.ball(JOINT,(b,0,0),(.382,.39,.372) if hind else (.195,.237,.216),12)
    shank=lower.finish('胫刺' if hind else '步足胫节',parent)
    foot=Paint()
    start=(0,0,0)
    length=(3.09,2.46,3.52)[j]
    for i,(t,z,r) in enumerate([(.352,-.109,.195),(.703,-.18,.152),(.898,-.184,.127)]):
        end=(length*t,0,z)
        foot.tube(JOINT if i!=1 else AMBER,[start,end],(r*1.12,r*.69),9)
        foot.ball(EDGE,start,(r*1.13,r,r),10)
        start=end
    for k in (-1,1):
        foot.tube(AMBER,[start,(length*.973,.159*k,-.16),(length,.241*k,-ankle.z-.016)],
                  (.084,.059,.022),7)
    tarsus=foot.finish('跗爪',parent)
    # Seat the claws against the actual irregular stone mesh, not a plane.
    yaw=rot(parent.rotation_euler.z,'Z')
    pose=rot((.456,1.89,2.82)[j]*s,'Z')
    clearance=10.
    for v in foot.v:
        point=yaw @ (ankle+pose @ V(v))
        hit=stone.ray_cast(V((point.x,point.y,4.)), -Z)[0]
        clearance=min(clearance,point.z-hit.z)
    ankle.z-=clearance+.007
    return s,j,hip,knee,ankle,a,b,femur,shank,tarsus

def aim(ob,pt,tip):
    x=(tip-pt).normalized()
    z=x.cross(Y).normalized()
    q=Matrix((x,z.cross(x),z)).transposed().to_quaternion()
    if ob.rotation_quaternion.dot(q)<0:q.negate()
    ob.rotation_mode='QUATERNION'
    ob.location=pt
    ob.rotation_quaternion=q

def key(ob,f):
    for k in ('location','rotation_quaternion' if ob.rotation_mode=='QUATERNION' else 'rotation_euler'):
        ob.keyframe_insert(k,frame=f)

def plant(parts,f,base,M,lift,spring):
    """Two-link IK: while singing, all tarsi keep their place on the stone."""
    s,j,hip,knee,ankle,a,b,femur,shank,tarsus=parts
    pos=base+M@(hip-5.62*Z)
    reach=[V((2.71,1.32*s,-4.16)),V((-3.06,.69*s,-4.14)),V((-16.2,1.46*s,-13.89))][j]
    release=smooth((lift-.65)/.35) if j==2 else smooth(1.63*lift)
    end=ankle.lerp(pos+M@reach,release)
    if (pos-end).length>a+b-.035:
        end=pos+(end-pos).normalized()*(a+b-.035)
    axis=(end-pos).normalized()
    span=(end-pos).length
    foot=end
    offset=(a*a+span*span-b*b)/max(.001,2*span)
    up=knee-hip
    perp=(up-axis*up.dot(axis)).normalized()
    hinge=pos+axis*offset+perp*sqrt(max(0,a*a-offset**2))
    aim(femur,pos,hinge)
    aim(shank,hinge,foot)
    tarsus.location=foot
    tarsus.rotation_euler=(0,.473*release,([.456,1.89,2.82][j]+.04*spring*release)*s)
    for ob in (femur,shank,tarsus):key(ob,f)

def animate(parent,stone):
    body=trunk(parent)
    head=face(body)
    palps=[palp(head,s) for s in (-1,1)]
    wings=[wing(body,s) for s in (-1,1)]
    for s in (-1,1):feeler(head,s)
    legs=[leg(parent,s,j,stone) for s in (-1,1) for j in range(3)]
    for frame in range(START,END+1):
        t=frame-START
        stroke=max(exp(-((t-k)/2.04)**2) for k in (4,13.4,23.21,32.4))
        spread=stroke*(.61+.39*sin(t*2.915+.4))
        singing=smooth((t+1)/3.7)*(1-smooth((t-34)/3))
        crouch=smooth((t-35.5)/3.5)*(1-smooth((t-39)/1.8))
        lift=smooth((t-38.95)/1.85)
        # A brief speed ramp keeps the thrust readable at 24 fps. The rear
        # ankles stay down through frame 4369; the front pair releases first.
        dt=min(.103,.00683*min(2,max(0,t-39))+max(0,t-41)/24.)
        base=V((-.625*crouch+.096*sin(.43*t)+895*dt,0,
                5.62+.24*stroke+.072*sin(t*.36)-1.035*crouch+1340*dt-4905*dt*dt))
        body.location=base
        body.rotation_euler=(.015*sin(t*.674),.016*cos(t*.272)+.025*stroke-.027*crouch-.258*lift,.023*sin(t*.46))
        M=body.rotation_euler.to_matrix()
        head.rotation_euler=(0,.068*cos(t*.32)-.028*crouch-.048*lift,-.103+.121*sin(t*.182+.74))
        key(body,frame)
        key(head,frame)
        for s,w,p in zip((-1,1),wings,palps):
            w.rotation_euler=(-s*.054*singing,.015+singing*(.536+.128*stroke+.107*spread),
                              -s*singing*(.046+.147*spread))
            p.rotation_euler=(0,.146*sin(t*.916+.56*s)-.135*crouch,s*.11*cos(.422*t))
            key(w,frame)
            key(p,frame)
        for limb in legs:plant(limb,frame,base,M,lift,crouch)


def ground(x,y):
    w=.57*sin(.129*x+.763*y)+.41*cos(.246*x-.326*y)+.24*cos(.721*x+.19*y)
    w+=.24*sin(2.15*x-.969*y)+.128*cos(2.18*x+1.43*y)+.117*sin(2.71*x)*cos(4.48*y)
    return w*(.092+.273*smooth(max((abs(x)-12)/11,(abs(y)-6)/9)))-.044

def step(parent):
    rand=Random(1918)
    p=Paint()
    rows=[]
    colors=[]
    # Finer grit near the plane of focus, soft bevel disappearing into moss.
    def coord(i):
        return i*.398+i**3*.000031
    for j in range(-58,60):
        row=[]
        for i in range(-78,79):
            x=coord(i)+rand.uniform(-.118,.118)
            y=coord(j)+rand.uniform(-.135,.135)
            moss=smooth((abs(x)-17+5*sin(.47*y)+6*cos(.417*x))/9)
            pigment=V((.149,.137,.119)).lerp(V((.085,.118,.029)),moss)
            z=ground(x,y)+rand.uniform(-.069,.069)
            z-=5*smooth(max((abs(x)-38)/7,(abs(y)-21)/8))
            fleck=rand.uniform(.71,1.25)+.216*sin(.89*x+1.13*y)+.11*cos(x-.11*y)
            colors.append(pigment*fleck*(1-.25*rand.random()))
            row.append((x,y,z))
        rows.append(row)
    p.patch(STONE,rows)
    p.tint(colors)
    rim=rows[0]+[r[-1] for r in rows[1:]]+rows[-1][-2::-1]+[r[0] for r in rows[-2:0:-1]]
    p.patch(DARK,[[(x,y,-24) for x,y,z in rim],rim],True)
    grit=[(.084,.079,.067),(.198,.191,.15),(.284,.257,.21),(.169,.091,.041)]
    for i in range(478):
        x=rand.uniform(-34,37)
        y=rand.uniform(-22,22)
        if abs(x)<14 and abs(y)<8:continue
        h=rand.uniform(.048,.268)
        p.ball(STONE,(x,y,ground(x,y)),(h*1.51,h,h*.79),7,rot(rand.uniform(-3,3),'Z'))
        p.tint([rand.choice(grit)]*28)
    mesh=p.finish('伏石',parent).data
    mesh.calc_loop_triangles()
    return BVHTree.FromPolygons(p.v,[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)

def petal(parent,at,angle,size,flutter=False):
    p=Paint()
    def leaf(u,v):
        notch=exp(-((v+.094)/.29)**2)
        x=12.3*u-.69*v*v*u-.615*notch*u**7
        y=(.172+4.97*sin(pi*u*.971)**.694*(.66+.62*u))*v
        z=.079+1.05*v*v*sin(pi*u*.927)+u**3*(.789+.302*sin(v*5.48))+.12*sin(12*v+1.4)*u*u
        wx=at[0]+size*(x*cos(angle)-y*sin(angle))
        wy=at[1]+size*(y*cos(angle)+x*sin(angle))
        z+=(ground(wx,wy)-ground(*at)+.146)*(1-.69*smooth((u-.43)/.44))/size
        return V((x,y,z))*size
    colors=[]
    rows=[]
    for j in range(57):
        row=[]
        for i in range(32):
            u,v=i/31,j/28-1
            row.append(leaf(u,v))
            c=V((.49,.091,.127)).lerp(V((.92,.714,.747)),smooth(1.22*u+.24*abs(v)))
            vein=sin(31*v+u*1.37)
            colors.append(c*(.96+.061*vein-.161*max(0.,vein)**9))
        rows.append(row)
    p.patch(LEAF,rows)
    p.tint(colors)
    for u,v,r in ((.596,.36,.82),(.733,.21,.31),(.472,-.346,.23)):
        a=leaf(u,v)+r*.45*Z
        p.ball(DEW,a,(r,r,r*.822),22)
    ob=p.finish('湿落英',parent)
    ob.location=(*at,ground(*at))
    ob.rotation_euler.z=angle
    if flutter:
        for dt,v in ((0,.006),(39,.006),(41,-.086),(43,.009),(44,-.038),(46,.004),(47,.001)):
            ob.rotation_euler.y=v
            ob.keyframe_insert('rotation_euler',frame=START+dt)

def bank(parent):
    p=Paint()
    rand=Random(73)
    for x0,y0,z0,n in [(-31,-8,0,14),(36,11,0,13),(-22,19,0,12),(42,-21,-2,9),
                       (-6,39,-19,63),(3,55,-20,36),(11,67,-22,53)]:
        for i in range(n):
            x=x0+rand.uniform(-1,1)*(31 if y0>32 else 3)
            y=y0+rand.uniform(-4,4)
            az=rand.uniform(-2.8,2.8)
            h=rand.uniform(14,57) if y0>32 else rand.uniform(2.7,17.8)
            size=rand.uniform(.72,1.43)*(.9 if h>11 else .5)
            length=h*rand.uniform(.426,1.21)
            if y0>32:length=min(length,(y-14.)/max(.05,-sin(az)))
            bend=rand.uniform(.083,.77)*h
            def blade(u,v):
                w=(.16+sin(pi*u**.877)**.67)*(1-.988*u**5)*size
                return V((x+cos(az)*length*u**1.63-sin(az)*v*w,
                          y+sin(az)*length*u**1.63+cos(az)*v*w,
                          z0-3.06+h*u-bend*u*u*u+.22*abs(v)*w))
            c=V((rand.uniform(.071,.168),rand.uniform(.102,.265),rand.uniform(.015,.061)))
            p.patch(LEAF,[[blade(j/12,v) for v in (-1,0,1)] for j in range(13)])
            p.tint([c*(.6+.58*j/12)*(1.27 if k==1 else 1.) for j in range(13) for k in range(3)])
            if rand.random()<.41:
                r=rand.uniform(.183,.682)
                a=blade(rand.uniform(.43,.956),.38)+r*.38*Z
                if x0!=-31:p.ball(DEW,a,(r,r,r*.83),10)
    grass=p.finish('阶草',parent)
    # A slight flex in the long blades, just after the stone is vacated.
    for dt,a in ((0,.006),(17,-.017),(37,.003),(41,.016),(44,-.026),(47,-.007)):
        grass.rotation_euler.y=a
        grass.keyframe_insert('rotation_euler',index=1,frame=START+dt)

def build():
    """Build only the insert. All motion is native F-curves and shape keys."""
    make_paints()
    stage=attach('促织 · 席前')
    stage.location=AT
    stage.scale=(.001,)*3
    stone=step(stage)
    bank(stage)
    petal(stage,(13.72,-5.08),.19,1.06,True)
    petal(stage,(-21.7,7.3),1.27,.67)
    root=attach('促织 · 鸣跳',stage)
    root.rotation_euler.z=-.138
    for f,z in ((START-1,-700.),(START,0.),(END,0.),(END+1,-700.)):
        root.location.z=z
        root.keyframe_insert("location",index=2,frame=f)
    animate(root,stone)
    return stage

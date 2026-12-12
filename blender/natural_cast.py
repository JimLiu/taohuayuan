"""Close-up modelling for the naturalistic edition of 桃花源记.

Install after importing cast, before making people. The face cage, facial
units, walk, wrist and jaw tracks keep their original indices and timing.
All extra colour uses the existing image slots. Lengths are metres, except
for the millimetre measurements in the portrait and hand studies.
"""
from math import pi, sin, cos, exp
from random import Random

import bpy
import numpy as np
from mathutils import Vector as V

import cast
import portraits

_TAU = 2*pi
_Parts = cast.Parts
_old_skin = cast.skin_tones
_old_layout = cast.scalp_layout
_old_fine = cast.fine_hair
_old_groom = cast.groom
_old_costume = cast.costume
_old_hands = cast.animate_hands
_old_mark = cast.stone_hand
_old_hat = cast.hat
_old_mask = portraits._mask
_old_look = cast.watch_mood
_old_reply = cast.reply_mood
_old_talk = cast.expression
_old_pose = cast.act_face
_old_refine = portraits.refine
_pending = {}


def _ramp(t):
    t = np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def _gauss(t):
    return np.exp(-t*t)


def _points(data):
    a = np.empty((len(data),3),dtype='f')
    data.foreach_get('co',a.ravel())
    return a


def _dye(mat,label):
    """Multiply a colour or a texture by a named per-vertex layer."""
    tree=mat.node_tree
    if tree.nodes.get(label):
        return
    tint=tree.nodes.new('ShaderNodeVertexColor')
    tint.name=tint.layer_name=label
    tint.location=(-538,629)
    dest=tree.nodes['Principled BSDF'].inputs['Base Color']
    node=tree.nodes.new('ShaderNodeMixRGB')
    node.blend_type='MULTIPLY'
    node.location=(-221,424)
    node.inputs[0].default_value=1.
    if dest.is_linked:
        tree.links.new(dest.links[0].from_socket,node.inputs[1])
    else:
        node.inputs[1].default_value=dest.default_value
    tree.links.new(tint.outputs[0],node.inputs[2])
    tree.links.new(node.outputs[0],dest)


def _colours(data,label,rgb):
    layer=data.color_attributes.new(name=label,type='FLOAT_COLOR',domain='POINT')
    rgba=np.ones((len(data.vertices),4),dtype='f')
    rgba[:,:3]=rgb
    layer.data.foreach_set('color',rgba.ravel())


def _mask(v):
    """Continue the curvature of the cheek around the outer ear and jaw."""
    x,y,z=(1000*v).T
    ear=_ramp((abs(x)-77.1)/2.7)*_ramp((-z-91.)/29.)*_ramp((z+183.)/17.)
    jaw=_ramp((abs(x)-43.)/14.)*_ramp((-z-143.)/12.)*_ramp((z+218.)/28.)*_ramp((-y-37.)/21.)
    return np.maximum.reduce((_old_mask(v), .96*ear, .743*jaw))


def _skin(obj,kind,skull,scholar):
    """The face and its colour are evaluated once in the bind pose.

    Forward is -Y. Depth of the eyelid folds and cheek veils is controlled
    in the same space as the underlying facial units. Keep the moving lids,
    holes, lip line, hair roots and lower neck clear of broad deformations.
    """
    _old_skin(obj,kind,skull,scholar)
    mesh=obj.data
    p=_points(mesh.vertices)
    rgb=np.empty((len(p),4),dtype='f')
    tone=mesh.color_attributes['毛根']
    tone.data.foreach_get('color',rgb.ravel())
    x,y,z=(1000*p).T
    old=kind=='elder'
    sailor=kind=='fisher'
    a=abs(x)
    senior=.74 if scholar else 1. if old else .58 if sailor else .25
    adult=kind not in ('woman','child')
    front=_ramp((-y-62.)/38.)*_ramp((z+215.)/44.)
    field=front*_ramp((z+176.)/15.)*_ramp((-z-39.)/28.)
    orbital={'elder':112.5,'fisher':110.1,'woman':98.6,'child':91.3}.get(kind,108.)
    if scholar:
        orbital=110.9
    # The raised rim lies just below the lower lid. The deeper trough runs
    # diagonally down and out from the inner corner, toward the cheekbone.
    dx=a-(27.6 if old or kind=="woman" else 26. if kind=="child" else 29.4)
    depth=-z-orbital
    rim=8.45-.009*(a-28.)**2-.069*dx
    trough=14.2+.183*dx-.016*(dx-1.5)**2+.8*np.sin(.29*x)
    lid=_gauss(dx/13.6)*_gauss((depth-rim)/2.5)
    crease=_gauss(dx/13.4)*_gauss((depth-trough)/2.2)
    eye_pad=_gauss(dx/17.)*_gauss((depth-10.)/7.5)
    temporal=_gauss((a-55.)/8.)*_gauss((z+95.)/22.)
    cheek=_gauss((a-43.)/17.)*_gauss((z+141.)/13.)
    hollow=_gauss((a-48.)/13.)*_gauss((z+159.-(a-38.)*.31)/15.)
    ala=_gauss((a-14.8)/4.7)*_gauss((z+157.)/6.1)
    h=(-z-145.)/38.
    fold_x=15.7+12.6*h+2.1*np.sin(pi*h)+.33*np.sin(.3*z)+.74*np.sign(x)
    fold=_gauss((a-fold_x)/2.15)*_gauss((h-.57)/.37)
    ridge=_gauss((a-fold_x-4.9)/4.4)*_gauss((h-.59)/.46)
    frown=_gauss((a-4.7+.125*(z+97.))/2.)*_gauss((z+91.)/9.)
    eye_area=_gauss(dx/12.7)*front
    top_crease=_gauss((depth+6.4-.012*dx*dx-.058*dx)/1.62)*eye_area
    upper_edge=_gauss((depth+2.16-.009*dx*dx-.055*dx)/1.1)*eye_area
    lower_edge=_gauss((depth-5.17+.009*dx*dx+.041*dx)/1.17)*eye_area
    eyelid=_gauss((depth+4.4-.011*dx*dx)/1.7)*eye_area
    # Give the pale lower orbital rim and the outer nasal wings a gradual
    # falloff into the underlying cheek, including the inner canthus.
    tear=_gauss((a-17.)/3.3)*_gauss((depth-2.9)/2.7)*front
    ala_rim=_gauss((a-15.6)/2.2)*_gauss((z+155.)/3.72)*front
    jaw=_gauss((a-54.)/13.)*_gauss((z+181.)/18.)*_ramp((-y-24.)/42.)
    chin=_gauss((z+193.)/7.)*_gauss(a/15.)*front
    # Round the lower outer quadrant of the lobule. The inner fold by
    # the tragus stays attached and the coiffure clears the upper helix.
    if kind!='child':
        size=66. if kind=='woman' else 70.5 if old else 71.4
        lower=_ramp((-z-(119. if kind=='woman' else 127.))/24.)
        lobe=lower*_ramp((a-size)/5.2)*_ramp((y+68.)/14.)
        p[:,2]+=.00414*lobe*_ramp((a-size-1.86)/4.18)
        p[:,0]-=.00395*np.sign(x)*lobe*lower
        taper=_ramp((-z-(132. if kind=='woman' else 146.))/10.)
        taper*=_ramp((a-size+7.3)/6.4)*_ramp((y+68.)/15.)
        p[:,0]-=.00417*np.sign(x)*taper
        inner=_gauss((a-size-.9)/3.96)*_gauss((z+151.)/7.)*_ramp((y+68.)/15.)
        p[:,2]-=.00081*inner
    if adult:
        # A slight asymmetry, narrower temples, and a receding plane under
        # the cheekbone. Moving the ears naively would unseat the tied hair.
        dy=senior*(.57*crease-.61*lid+.64*temporal-1.56*cheek
                   +1.86*hollow+.54*fold-.74*ridge+.42*frown)
        dy+=np.sign(x)*(.58*cheek-.34*hollow)
        dy+=.32*np.sin(.078*x+.11*z)*_gauss((z+76.)/17.)
        p[:,1]+=.001*(field*dy+.204*ala_rim+.174*top_crease-.115*eyelid)
        p[:,2]-=.001*jaw*senior
        p[:,0]+=.00083*np.sign(x)*jaw*senior
        # The blunt frontal nose is softened asymmetrically at the tip.
        bridge_surface=_gauss(a/12.)*_gauss((z+153.)/7.)*front
        p[:,1]+=.001*bridge_surface*(.43*np.tanh(x/4.)-.44)
        p[:,2]+=.00065*_gauss(a/8.)*_gauss((z+154.)/7.)*front
        side=_ramp((a-33.)/19.)*_ramp((-y-34.)/41.)
        p[:,0]+=.001*np.sign(x)*side*(.95*cheek-(.7+senior*1.03)*hollow)
        p[:,0]+=.00073*_gauss(a/17.)*_gauss((z+152.)/18.)*front
    # Centre the eye pair for the distance between the actors. The
    # original near-focus direction is retained on the smallest child.
    d=cast.portraits()
    first=len(d['male-old'])
    last=first+len(d['male-old-eye'])
    eye=slice(first,last)
    if kind!='child':
        p[eye,0]+=np.sign(x[eye])*(.00035 if old else .000466)
    mesh.vertices.foreach_set('co',p.ravel())
    mesh.update()

    # Outer corners of the exposed sclera sit under the upper lid. Keep
    # the brown iris clear of the warm ambient shadow.
    _dye(mesh.materials[1],'毛根')
    shadow=_ramp((z[eye]+orbital+3.65)/7.5)
    edge=_ramp((abs(dx[eye])-3.)/10.)
    rgb[eye,:3]=((1.-.4*shadow-.132*edge)[:,None]*(.952,.941,.922))
    eligible=np.ones(len(p),dtype=bool)
    # Refined edges and wrinkle supports are stored after the eye and brow
    # cages. Exclude only the eyeball vertices from the complexion pass.
    eligible[eye]=False
    def wash(mask,delta):
        rgb[:,:3]*=1.+(mask*eligible)[:,None]*np.asarray(delta)
    temple=front*_gauss((a-48.)/13.)*_gauss((z+108.)/18.)
    bridge=front*_gauss(x/10.)*_gauss((z+137.)/18.)
    tip=front*_gauss(x/11.)*_gauss((z+154.)/6.)
    brow=_gauss((a-28.)/24.)*_gauss((z+orbital-13.+.066*dx)/5.)
    neck=_ramp((-z-207.)/40.)*_ramp((-y+61.)/66.)
    ear=_ramp((a-63.)/14.)*_gauss((z+129.)/26.)
    wash(temple,(-.11,-.143,-.157))
    wash(ear,(.037,-.14,-.19))
    ear_tip=_gauss((a-74.)/6.1)*_gauss((z+145.)/13.)*_ramp((y+73.)/22.)
    wash(ear_tip,(.045,-.061,-.106))
    wash(neck,(-.173,-.137,-.123))
    wash(cheek*front,(.049,-.049,-.034))
    wash((ala+.71*tip)*front,(.016,-.112,-.123))
    wash(bridge,(.053,.043,.033))
    wash((.71*lid+.19*cheek)*field,(.081,.043,.035))
    wash(eye_pad*field*senior,(-.164,-.175,-.124))
    wash(.81*top_crease+.24*eyelid,(-.238,-.287,-.253))
    wash(upper_edge,(-.34,-.41,-.39))
    wash(lower_edge+tear,(-.054,-.23,-.22))
    wash(ala_rim,(-.133,-.203,-.185))
    wash(chin,(-.098,-.138,-.112))
    eyelash_root=_gauss((depth+2.3-.014*dx*dx-.05*dx)/.92)*eye_area
    wash(eyelash_root,(-.274,-.315,-.265))
    wash(field*senior*(.62*crease+fold+.31*frown),(-.16,-.171,-.154))
    wash(brow*field,(-.245,-.243,-.227))
    wing=front*_gauss((a-11.)/4.9)*_gauss((z+158.)/3.4)
    wash(wing,(-.147,-.201,-.247))
    arc=-orbital+10.88+.89*np.sin(.132*dx+.7)-.0091*dx*dx-.067*dx
    spool=_gauss((z-arc)/np.maximum(1.4,3.51-.037*dx))*_ramp((a-8.)/7.)*_ramp((53.-a)/12.)
    wash(spool*field,(-.351,-.311,-.29) if not old else (-.26,-.231,-.211))
    # Avoid overly pink lips on weathered male faces.
    lips=_gauss(a/19.)*_gauss((z+(185. if old else 181.))/6.)*front
    wash(lips,(-.157,-.051,-.049) if adult else (.047,-.028,-.01))
    # Uneven sun exposure over the temples, bridge and the high cheek.
    if adult:
        pores=(.43*np.sin(.61*x+.12*z)*np.cos(.64*z+.4*y)
               +.27*np.sin(.271*x+.267*z+.917*y)*np.sin(.251*y+.07*z)
               +.57*np.cos(.145*z+.23*x)*np.sin(.43*x-.519*z))
        wash(field*pores*senior,(.084,.103,.109))
        marks=field*_ramp((pores-.39)/.46)*(cheek+temporal+.33*bridge)
        wash(marks*senior,(-.19,-.285,-.245))
    if sailor or old or kind=='official':
        jawline=_gauss((z+185.-.021*a*a*.53)/13.)*_ramp((a-19.)/19.)
        scatter=_gauss((a-39.)/18.)*jawline*front
        beard=_gauss(a/36.)*_ramp((-z-190.)/16.)*_ramp((-y-57.)/32.)
        wash(scatter,(-.28,-.21,-.16) if sailor else (-.13,-.105,-.091))
        if sailor:
            wash(beard,(.166,.149,.132))
            wash(.68*field+.2*ear,(-.042,-.063,-.087))
        if old:
            wash(field,(-.014,-.044,-.043))
        shade=front*_ramp((a-8.)/17.)*_ramp((66.-a)/14.)*_gauss((z+186.-.009*a*a)/14.)
        wash(shade,(-.128,-.102,-.068))
    tone.data.foreach_set('color',np.clip(rgb,.112,1.32).ravel())
    links=_pending.pop(mesh.name,None)
    if links is not None:
        _welcome(obj,kind,links)


def _age_lines(part,scalp,uvs,tint,tex):
    """Barycentrically pin fine brow and canthus creases to the animated face."""
    shadow=cast.material('面容 · 皱纹',tuple(c*.651 for c in tint),tex+'.jpg','skin',.67)
    highlight=cast.material('面容 · 隆起 · 皱纹',tuple(c*1.13 for c in tint),tex+'.jpg','skin',.62)
    source=cast.portraits()
    ids=[]
    weights=[]
    uv=[]
    nv=len(part.v)
    nf=len(part.f)
    def crease(path,width,rim=False):
        line=[]
        for point in path:
            x,z=point
            hit=scalp.ray_cast((x*.001,-.21,z*.001),cast.Y,.169)[0]
            if hit is not None:
                line.append(point)
        if len(line)<4:
            return
        for mat,h in ((shadow,0.),(highlight,1.42)) if rim else ((shadow,0.),):
            points=[]
            for j,(x,z) in enumerate(line):
                t=j/(len(line)-1)
                direction=1 if line[-1][0]>line[0][0] else -1
                w=(.16+.84*sin(pi*t)**.73)*width*(1.+.145*sin(j*2.57))
                pair=[]
                for side in (direction,-direction):
                    px=x*.001
                    pz=.001*(z+(side-h)*w)
                    pt,_,idx,_=scalp.ray_cast((px,-.21,pz),cast.Y,.169)
                    face=source['faces'][idx]
                    q=np.asarray([part.v[i] for i in face])[:,[0,2]]
                    for corners in ([0,1,2],[2,3,0]):
                        b=np.linalg.solve(np.vstack((q[corners].T,np.ones(3))),[px,pz,1.])
                        if np.min(b)>-.001:
                            break
                    ids.append(face[corners])
                    weights.append(b)
                    uv.append(b@source['uv'][idx][corners])
                    pair.append(pt-cast.Y*.00016)
                points.append(pair)
            part.patch(mat,points)
    for j in range(3):
        path=[]
        for t in np.linspace(-1.,1.,29):
            x=t*(27.+5.7*j)-1.48*j
            z=-62.7-7.65*j-3.1*t*t+.5*cos(12*t+j)+.78*sin(6.2*t+.41*j)
            z+=.29*cos(27*t+3*j)+.14*sin(17*t+j)+.55*sin(3*t+.43*j)
            path.append((x,z))
        crease(path,.241+.036*j,j==1)
    for sign in (-1,1):
        for j in range(3):
            crease([(sign*(43.+(11.+1.7*j)*t),-114.-j*1.9+(5.1-4.6*j)*t+
                     .28*sin(t*8.+j)+.19*cos(17*t+1.98*sign))
                    for t in np.linspace(.02,1.,10)], .23+.013*j)
        crease([(sign*(18.7+22.5*t),-118.45-2.8*sin(2.89*t)+.59*t
                 +.17*cos(11.7*t+sign)) for t in np.linspace(0.,1.,16)],.184,True)
        crease([(sign*(16.+25.3*t),-120.1-4.1*sin(2.7*t)+.22*cos(13.7*t+sign))
                for t in np.linspace(0.,1.,14)],.221)
    uvs.append(np.asarray(uv,dtype='f')[np.asarray(part.f[nf:])-nv])
    return np.asarray(ids),np.asarray(weights,dtype='f')


def _fine(part,scalp,uvs,kind,lash_index,brow_index):
    # Curl the ends of the brows toward the brow bone. Reduce the width
    # of the darkest strokes; a veil in the skin provides their soft body.
    first=len(part.v)
    ids,weights=_old_fine(part,scalp,uvs,kind,lash_index,brow_index)
    v=np.asarray(part.v[first:]).reshape(-1,4,3)
    line=v[:,0::2]+v[:,1::2]
    middle=.5*line
    z=middle[:,0,2]
    width=np.linalg.norm(v[:,0]-v[:,1],axis=1)
    brow=(z>-.108)&(width>.00031)
    span=(v[:,0::2]-v[:,1::2])*.5
    span[brow]*=.607
    apex=middle[brow]
    # Shorter, more vertical hairs near the bridge; the far third lies
    # flatter and tapers into the temple instead of ending in a hard point.
    for j,(root,tip) in enumerate(apex):
        t=min(1.,max(0.,(abs(root[0])-.011)/.039))
        slope=.00064*sin(t*pi)-.00076*t*t
        p0,_,_,_=scalp.ray_cast((root[0],-.24,root[2]+slope),cast.Y,.18)
        dx,dz=tip[0]-root[0],tip[2]-root[2]
        u=root[0]+dx*(.655+.274*t)
        h=root[2]+slope+dz*(.74+.143*t)-.00041*t
        p1=scalp.ray_cast((u,-.24,h),cast.Y,.18)[0]
        if p0 is None or p1 is None:continue
        root[:]=p0-.00027*cast.Y
        tip[:]=p1-(.00046+.00013*sin(j*5.12))*cast.Y
    middle[brow]=apex
    middle[brow,0,1]-=.00011
    middle[brow,1,1]-=.000066
    v[:,0::2]=middle+span
    v[:,1::2]=middle-span
    part.v[first:]=v.reshape(-1,3).tolist()
    return ids,weights


def _layout(kind,scholar):
    centre,old=_old_layout(kind,scholar)
    def footprint(a):
        # A higher temple on one side, a ridge over the ear and a slightly
        # receding front on the elder. Negative values uncover the skin.
        t=(a+pi)%_TAU-pi
        temple=exp(-((abs(t)-.69)/.34)**2)
        if kind=='elder':
            offset=-.054*temple-.056*exp(-((t-.215)/.229)**2)-.027*cos(2*t)
            offset+=.026*exp(-((t+1.093)/.241)**2)
        elif kind=='fisher':
            offset=-.067*temple+.053*exp(-((t+.13)/.36)**2)-.023*exp(-((t-.36)/.26)**2)
        else:
            offset=.023*sin(3*t+.49)*max(0.,cos(t))
        return old(a)+offset+.011*sin(47*t)+.012*sin(58*t+.61)+.008*cos(111*t)
    return centre,footprint


def _whisker(mat):
    return mat.name.startswith(('武陵 · 须发','武陵 · 霜鬓','武陵 · 乌发'))


def _locks(kind,scalp,identity,scholar,parent):
    """Grow coarse locks and individual whiskers from the actual chin.

    A lock is a handful of filaments sharing the direction at the root.
    Neighbouring locks twist and separate toward the chin. Tapered,
    slightly arched ribbon sections are sufficient at this scale.
    """
    rng=Random('武陵 · '+identity+' · 短须')
    elder=kind=='elder'
    young=kind=='fisher'
    base=np.array((.116,.102,.085) if elder and not scholar else
                  (.084,.061,.041) if scholar else
                  (.067,.038,.022) if young else (.023,.014,.011))
    tones=[cast.material('须发 · '+identity+' · '+str(i),tuple(c*base),
                         surface='hair',rough=.737-.023*i)
           for i,c in enumerate((.21,.348,.46,.63,.81,.97,1.14,1.49,1.95))]
    beard=_Parts()
    moustache=_Parts()
    def follicle(x,z):
        pt,normal,_,_=scalp.ray_cast((x,-.215,z),cast.Y,.18)
        if pt is None or pt.y>-.066:
            return None
        if normal.y>0:
            normal=-normal
        return pt,normal
    def filament(part,shade,points,r,profile,angle):
        # Turn each strand slightly towards a different light direction.
        # Use a half-width profile to taper the tips without extra faces.
        axis=(points[-1]-points[0]).normalized()
        forward=V((sin(angle),-cos(angle),.09))
        side=forward.cross(axis).normalized()
        part.patch(tones[shade],[[p-side*(r*f),p+side*(r*f)] for p,f in zip(points,profile)])
    lip=-.185 if elder and not scholar else -.182 if scholar else -.181 if young else -.177
    # A soft break over the philtrum, with longer, downturned whiskers at
    # the corners. The outer lip has its own shorter, paler fringe.
    for i in range(647 if elder else 489):
        s=rng.choice((-1,1))
        t=rng.triangular(.009,1.04,.35) if i%3 else rng.uniform(.006,1.04)
        x=s*(.00019+.026*t)
        z=lip+.0132-.0107*t**1.72+rng.uniform(-.00663,.00592)*(.84+.27*t)
        hit=follicle(x,z)
        if not hit:
            continue
        root,normal=hit
        dx=s*(rng.uniform(-.00024,.00524)+.0021*t)
        length=(.00632+(.0198 if elder else .0098)*t*t)*rng.uniform(.387,1.04)
        if young:
            length*=.72
        curl=rng.uniform(-.0014,.0014)
        lift=rng.uniform(.0014,.0048)
        q=[]
        for f in (0.,.29,.63,1.):
            p=root+V((dx*f+curl*sin(f*pi),.00028-lift*f-.00196*sin(pi*f),
                      -length*f**1.1-.00062*sin(pi*f)))
            if 0.<f<1.:
                skin=follicle(p.x,p.z)
                if skin is not None:
                    p.y=min(p.y,skin[0].y-.00055)
            q.append(p)
        shade=rng.choice((0,0,1,1,1,2,2,2,3,4,5,6) if elder else (0,0,1,1,2,2,3,3,4))
        filament(moustache,shade,q,rng.uniform(.000091,.000169),(.33,1.,.75,.097),s*rng.uniform(-.61,1.18))
    # A few downy filaments bridge the two sides of the upper lip.
    tuft=Random(identity+' · 人中')
    for _ in range(64):
        x=tuft.uniform(-.0108,.0108)
        z=lip+tuft.uniform(.0082,.0161)
        hit=follicle(x,z)
        if hit is None:continue
        root,normal=hit
        r=tuft.uniform(.000076,.000135)
        side=1. if x>=0. else -1.
        d=V((side*tuft.uniform(-.00062,.0016),-.00192,tuft.uniform(-.00549,-.00266)))
        filament(moustache,tuft.randrange(2,6),
                 [root-.00024*normal,root+.45*d+.00121*normal,root+d],
                 r,(.41,1.,.13),tuft.uniform(-.65,.65))
    # Short hairs reaching across the jaw and sparse, upward fading growth
    # between the sideburns and the mouth. This is distinct from the longer
    # hanging beard, so the whole lower face never moves as one solid tuft.
    for i in range(2964 if young else 1560):
        s=rng.choice((-1,1))
        t=rng.uniform(.011,1.)
        x=s*t*.064
        z=lip-.019+.026*t**2.12+rng.uniform(-.014,.007+.016*t**3)
        if (t>.53 and rng.random()<(t-.43)*1.47) or (t<.36 and z>lip-.009):
            continue
        hit=follicle(x,z)
        if not hit:continue
        root,normal=hit
        angle=s*min(1.1,t+.08)
        signed=rng.uniform(-.00089,.00121)*s
        stretch=rng.uniform(.00177,.00696)*(1.-.613*t)
        direct=V((-.033*x+signed,-.00042,-stretch))
        tip=root+direct+normal*rng.uniform(.00057,.00196)
        ctrl=root+direct*.43+normal*.00113
        shade=rng.choice((1,2,2,2,3,3,4,5,6,7) if elder else (0,0,1,2,2,3,3,4))
        filament(beard,shade,[root-.00028*normal,ctrl,tip],rng.uniform(.000084,.000201),
                 (.53,1.,.11),angle+rng.uniform(-1.,1.))
    bundles=162 if elder else 106
    for j in range(bundles):
        side=rng.choice((-1,1))
        t=rng.random()**1.22
        chin=rng.uniform(-.0077,.0058)
        z0=lip-.022+.0154*t*t+chin
        lateral=.0345*t+.00071
        wave=rng.uniform(-.0024,.0024)
        turn=rng.uniform(-.102,.097)
        drift=rng.uniform(-.0031,.0031)
        shade=rng.choice((0,1,1,2,2,3,3,4,5,6) if elder else (0,0,1,2,2,3,4))
        if elder:
            target=.091*(1.-.62*t*t)+.008*sin(7*t+side)
            length=rng.uniform(.55,1.18)*target*(.62 if scholar else 1.)
        else:
            length=(.0129 if young else .021)*(1.-.582*t*t)*rng.uniform(.424,1.27)
        for k in range(9 if elder else 6):
            x=side*lateral+rng.uniform(-.004,.004)
            z=z0+rng.uniform(-.0035,.0035)
            hit=follicle(x,z)
            if hit is None:continue
            root,normal=hit
            run=length*rng.uniform(.606,1.124)
            dx=-x*(.29 if elder else .072)+turn*run+rng.uniform(-.0024,.0028)
            dy=(-.00391 if elder else -.00019)+drift+rng.uniform(-.0021,.0015)
            bends=rng.uniform(.00065,.0019)
            phase=rng.uniform(-pi,pi)
            curl=rng.uniform(-.0014,.0011)
            knots=(0.,.12,.337,.553,.777,1.) if elder else (0.,.27,.66,1.)
            profile=(.24,1.,.92,.8,.58,.071) if elder else (.29,1.,.78,.082)
            strand=[]
            for f in knots:
                sway=sin(pi*f)
                scale=min(1.,run/.042)
                p=root+V((dx*f+scale*(wave*sin(4.1*f)+bends*sin(15*f+phase)*sway),
                          .00047+dy*f-.0041*sway+scale*curl*sin(9*f),
                          -run*(.769*f+.231*f*f)))
                if 0.<f<.44:
                    h=follicle(p.x,p.z)
                    if h is not None:p.y=min(p.y,h[0].y-.00072)
                strand.append(p)
            light=shade if k<=4 else rng.randrange(9)
            filament(beard,light,strand,rng.uniform(.000088,.000273 if elder else .000186),
                     profile,side*rng.uniform(-.92,1.07))
    moustache.finish('鬓丝 · 唇上 · '+identity,parent)
    return beard.finish('胡须 · '+identity,parent)


def _fringe(kind,scalp,identity,scholar,parent):
    """Short broken wisps around the ear, flyaways along the crown."""
    rng=Random('鬓丝 · '+identity)
    centre,line=_layout(kind,scholar)
    elder=kind=='elder'
    pale=elder and not scholar
    base=np.array((.138,.121,.103) if pale else (.062,.042,.027) if scholar else (.027,.015,.009))
    palette=[cast.material('鬓丝 · '+identity+' · '+str(i),tuple(base*c),
                           surface='hair',rough=.65)
             for i,c in enumerate((.35,.56,.77,.98,1.34,1.74,2.49))]
    part=_Parts()
    def pin(t,h,r):
        direction=V((sin(t)*sin(h),-cos(t)*sin(h),cos(h)))
        p=scalp.ray_cast(centre,direction,.19)[0]
        return p+r*direction if p is not None else centre+(.085+r)*direction
    for sign in (-1,1):
        for j in range(256):
            t=rng.uniform(.04,1.34)
            temple=t>.84
            run=rng.uniform(.106,.316) if temple else rng.uniform(.095,.23)
            sink=rng.uniform(.056,.126) if temple else rng.uniform(.061,.125)
            swing=rng.uniform(.014,.135) if temple else rng.uniform(-.081,.071)
            slack=rng.uniform(.00038,.00219)
            shift=rng.uniform(-.052,.013)
            pts=[]
            for f in (0.,.24,.57,.81,1.):
                phi=(t+f*swing+shift*sin(pi*f))*sign
                angle=line(sign*t)-sink+run*f
                pts.append(pin(phi,angle,.00097*(1.-f)+slack*sin(f*pi)+.00017))
            radius=rng.uniform(.000066,.000143)
            shade=rng.choice((0,1,1,2,2,2,3,3,4,4,5,6)) if pale else rng.randrange(5)
            part.tube(palette[shade],pts,[radius*v for v in (.63,1.,.83,.46,.093)],3)
        for j in range(63):
            t=sign*rng.uniform(.06,2.62)
            start=line(t)-rng.uniform(.087,.192)
            run=rng.uniform(.35,.796)
            lift=rng.uniform(.005,.01)
            phase=rng.uniform(-.097,.096)
            pts=[]
            for f in np.linspace(0.,1.,7):
                h=start-run*f
                u=1.-h/line(t)
                rise=.00054+.0113*sin(min(1.,u)*2.394)**1.2
                phi=t+u*.284+phase*sin(pi*f)
                pts.append(pin(phi,h,rise+lift*sin(pi*f)*.69-.0042))
            width=rng.uniform(.000081,.000173)
            part.tube(palette[rng.randrange(1,7 if pale else 5)],pts,[width]*6+[width*.14],3)
    return part.finish('鬓丝 · 散发 · '+identity,parent)


def _groom(kind,parent,scalp,identity,scholar):
    label='鬓丝 · 散发 · '+identity
    beard=_old_groom(kind,parent,scalp,identity,scholar)
    if label in bpy.data.meshes:
        for prefix in ('散发 · ','唇上 · '):
            name='鬓丝 · '+prefix+identity
            if name in bpy.data.meshes:
                cast.attach(name,parent,bpy.data.meshes[name])
        return beard
    if kind in ('elder','fisher','man','woman'):
        _fringe(kind,scalp,identity,scholar,parent)
    if kind in ('elder','fisher','official'):
        if beard is None:
            return _locks(kind,scalp,identity,scholar,parent)
        name='鬓丝 · 唇上 · '+identity
        if name in bpy.data.meshes:
            cast.attach(name,parent,bpy.data.meshes[name])
    return beard


def _fold(v):
    """One continuous displacement field over tunic, lapels and stitching.

    Cross bias near the overlap, radiating pleats at the armpits, tighter
    gathers at the waistband. Ease to zero where the moving sleeve joins.
    """
    x,y,z=v.T
    a=np.abs(x)
    sign=np.sign(x)
    az=np.arctan2(x,-y)
    u=_ramp((-y-.038)/.052)*_ramp((.193-a)/.061)
    height=_ramp((z-.131)/.058)*_ramp((.536-z)/.059)
    arc=x-.684*(z-.36)+.009*np.sin(z*21.)
    diagonal=arc+.038*np.sin(z*7.+.29)
    # Compression below the front shoulder and a flat valley next to
    # each ridge. Vary the depth instead of repeating a corrugation.
    pinch=z+.52*a+.017*sign-.461+.016*np.sin(19.*a)
    flank=_ramp((a-.044)/.104)
    yoke=z-1.21*a-.247-.029*sign
    d=(.00232*np.sin(71.*pinch)*_gauss((pinch+.006)/.08)
       +.00215*np.sin(102.*yoke)*_gauss(yoke/.069))*flank
    d+=.00291*np.sin(72.*diagonal)*_gauss((diagonal-.032)/.078)*_gauss((z-.322)/.153)
    d+=.00163*np.sin(127.*arc+.8)*_gauss((arc-.106)/.055)
    d+=.0036*np.cos(31.*x+z*61.+.782*np.sin(x*30.))*_gauss((z-.211)/.063)
    d+=.00136*np.sin(z*114.+2.91*np.sin(az*6.1)+az*3.93)*_gauss((z-.251)/.137)
    depth=height*(u*d+.0038*np.sin(14.*az+z*18.)*_gauss((z-.186)/.072))
    return v+depth[:,None]*np.column_stack((np.sin(az),-np.cos(az),.14*np.sin(z*63.)))


def _lay_lapels(rows):
    """Seat the silk piping over the collar and lay the other edge down
    on the shoulder. Use one field for both ribbons and the folded cords.
    """
    v=np.asarray(rows).copy()
    x,y,z=np.moveaxis(v,2,0)
    a=np.arctan2(abs(x),-y)
    shoulder=_ramp((a-.584)/.536)*_ramp((z-.463)/.05)
    radius=np.maximum(.031,np.hypot(x,y))
    low=1.-_ramp((z-.517)/.019)
    pull=.0036*shoulder*low
    v[:,:,2]-=.00252*shoulder*low
    # The raised neckline sits higher at the nape. Ease the coloured
    # band over that roll, then turn the last silk sample back inside.
    c=np.cos(a)
    level=z+.007*c+.025*np.maximum(0.,c)**3
    envelope=.0816-.0143*_ramp((level-.539)/.038)
    cover=_ramp((a-.496)/.391)*_ramp((z-.518)/.019)
    seam=np.clip(envelope-radius,-.039,.028)
    offset=.5*(seam+np.sqrt(seam*seam+.000018))*cover
    if v.shape[1]==6:
        offset[:,0 if len(v)==51 else -1]=0.
    if v.shape[1] in (4,5):
        offset=offset.mean(1,keepdims=True)+.00083*cover
    v[:,:,:2]*=(1.+(offset-pull)/radius)[:,:,None]
    return v


def _between(a,loop=False):
    """Catmull-Rom midpoints only. Input rings remain exact."""
    pre=np.roll(a,1,axis=0)
    nxt=np.roll(a,-1,axis=0)
    end=np.roll(a,-2,axis=0)
    if not loop:
        pre[0]=a[0]
        end[-2]=a[-1]
    m=.5625*(a+nxt)-.0625*(pre+end)
    return np.stack((a,m),axis=1).reshape(-1,*a.shape[1:])[:2*len(a)-int(not loop)]


def _darts(part,rows,mat):
    """Backstitch following the bias of the existing trim on both sides."""
    points=np.asarray(rows)
    if len(rows)==51:
        points=points[:,::-1]
    rng=Random('细针'+str(len(rows)))
    for col,amount in ((3,.19),(6,.63)):
        centres=points[:,col]*(1.-amount)+points[:,col+1]*amount
        along=np.gradient(centres,axis=0)
        edge=points[:,col+1]-points[:,col]
        up=np.cross(edge,along)
        up/=np.maximum(1.e-9,np.linalg.norm(up,axis=1,keepdims=True))
        up*=np.sign((up*centres*np.array([1.,1.,.22])).sum(1))[:,None]
        track=np.linalg.norm(centres[1:]-centres[:-1],axis=1).cumsum()
        distance=np.r_[0.,track]
        step=.00592 if col==3 else .00662
        marks=[]
        for t in np.arange(.103,track[-1]-.005,step):
            length=rng.uniform(.0026,.00394)
            st=t+rng.uniform(-.00045,.00045)
            marks.extend([(st,.34),(st+length*.54,1.),(st+length,.36)])
        u,r=np.asarray(marks).T
        ix=np.clip(np.searchsorted(distance,u)-1,0,len(track)-1)
        w=((u-distance[ix])/np.maximum(1.e-8,distance[ix+1]-distance[ix]))[:,None]
        offset=(up[ix]*(1.-w)+up[ix+1]*w)*(.00053*r[:,None])
        line=centres[ix]*(1.-w)+centres[ix+1]*w+offset
        side=edge[ix]/np.maximum(1.e-8,np.linalg.norm(edge[ix],axis=1,keepdims=True))
        width=side*(.00049*r[:,None])
        for interval in np.stack((line-width,line+width),axis=1).reshape(-1,3,2,3):
            _Parts.patch(part,mat,interval)


def _gathers(rows):
    """Cut folds into a sleeve in the rotating coordinates of each ring."""
    p=np.asarray(rows)
    centre=p.mean(axis=1,keepdims=True)
    n=len(rows)
    t=(np.arange(n)-n+32)[:,None]
    phi=np.arange(p.shape[1])[None,:]*_TAU/p.shape[1]
    span=_ramp((t-2.)/5.)*_ramp((31.-t)/3.)
    a=phi+.134*np.cos(phi*4.+t*.036)
    crease=np.sin(1.31*t+2.41*np.sin(a))
    elbow=_gauss((t-17.)/8.3)
    fold=(.032*np.sin(4.*a-.21*t)+.017*np.cos(8.*a+.25*t))
    fold+=.026*np.cos(t*.63+np.sin(a))*np.sin(2.*a+t*.44)
    fold+=.031*crease*elbow
    # Raised diagonal wrinkles on the compressed elbow, continuing into
    # the back of the forearm. Never change either end of the join.
    factor=span*fold
    pose=p+(p-centre)*factor[:,:,None]
    smooth=_ramp((t-.5)/5.)*_ramp((31.-t)/2.)
    for _ in range(2):
        avg=.25*(np.roll(pose,1,axis=0)+np.roll(pose,-1,axis=0)+
                 np.roll(pose,1,axis=1)+np.roll(pose,-1,axis=1))
        pose+=.59*(avg-pose)*smooth[:,:,None]
    return pose


class _Cloth(_Parts):
    """Detail only the matching patch types. Moving parts retain vertex IDs."""
    def ball(self,mat,centre,radii,n=16,rot=None):
        if mat is None or mat.name!='武陵 · 釉质 · 牙':
            return super().ball(mat,centre,radii,n,rot)
        # Incisors follow the dental arch. Rounded rectangular edges leave
        # only a narrow seam between teeth when the speaker parts his lips.
        enamel=cast.material('面容 · 上齿',(.308,.247,.181),surface='skin',rough=.574)
        lead=min(1.,abs(centre.x)/.0185)
        width=.00402-.00027*lead
        tilt=33.*centre.x
        rows=[]
        for h,s in ((-.00474,.5),(-.00465,.889),(-.00426,.979),
                    (-.0033,1.),(.001,.994),(.0039,.84),(.005,.59)):
            pts=[]
            for t in cast.angles(16):
                c,d=cos(t),sin(t)
                x=s*width*np.sign(c)*abs(c)**.486
                y=s*.00272*np.sign(d)*abs(d)**.63
                y+=tilt*x+.00047*lead+.00032
                z=h+.00016*sin(centre.x*371.)+.00011*x/width
                pts.append(centre+V((x,y,z)))
            rows.append(pts)
        super().patch(enamel,rows,True,True)

    def tube(self,mat,points,radii,n=8):
        if (mat is not None and n==3 and isinstance(radii,(tuple,list)) and
                radii[-1] in (.000028,.000039,.000023) and _whisker(mat)):
            return
        if n==5 and len(points)==69 and mat is not None and mat.name=='武陵 · 素绢':
            return
        if mat is not None and n==4 and len(points)==4 and mat.name.startswith('武陵 · 稻草'):
            return  # interlaced bamboo strips in _hat instead
        if mat is not None and n==8 and len(points)==3 and mat.name=='武陵 · 竹节':
            # Match the shaft's fourteen radial samples so the small nodes
            # do not create dark saw teeth where they join the bamboo.
            radii=[radii[0]-.0005,radii[1]-.00136,radii[2]-.0005]
            n=14
        super().tube(mat,points,radii,n)

    def patch(self,mat,rows,loop=False,caps=False):
        n,m=len(rows),len(rows[0])
        name=mat.name if mat is not None else ''
        if n in (51,71) and m in (4,5,6,9) and name.startswith(
                ('武陵 · 领 · ','武陵 · 衣 · ','武陵 · 素绢')):
            rows=_lay_lapels(rows)
        if loop and (mat is None or name.startswith('武陵 · 衣 · ')):
            if (n,m)==(44,60):
                p=_between(np.asarray(rows))
                rows=_between(p.swapaxes(0,1),True).swapaxes(0,1)
            elif n in (32,37) and m==32:
                rows=_gathers(rows)
        if loop and (n,m)==(9,68) and name.startswith('武陵 · 衣襟'):
            # Lift the standing part behind the ear and set back the old
            # neck seam where the innermost folded layer turns over it.
            p=np.asarray(rows)
            h=np.arange(n)[:,None]
            edge=_gauss((h-3.)/3.2)
            front=_ramp((-p[:,:,1]+.007)/.053)
            p[:,:,2]+=edge*(.014*(1.-front)+.002*front)
            rows=p
        if not loop and (n,m)==(7,3) and name.startswith('武陵 · 陈草'):
            self._split(mat,rows)
            return
        super().patch(mat,rows,loop,caps)
        if m==9 and n in (51,71) and not loop and name.startswith('武陵 · 领 · '):
            dye=np.asarray(mat.diffuse_color[:3])
            thread=cast.material('麻布 · 明线 · '+name.split(' · ')[-1],
                                 tuple(np.minimum(.52,2.1*dye+.029)))
            _darts(self,rows,thread)

    def _split(self,mat,rows):
        """Split a bent straw at its tip, with a thinner fibre below it."""
        v=np.asarray(rows)
        mid=(v[:,0]+v[:,2])*.5
        ridge=v[:,1]-mid
        v[:,1]=mid+ridge*.51
        super().patch(mat,v)
        if len(self.v)%5==0:return
        t=np.arange(7)/6.
        a=float(v[1,0,1]*7913.)
        offset=(.42+.104*np.sin(a)+t*.28*np.cos(a*.619))[:,None]
        side=(v[:,2]-v[:,0])*.5
        strand=mid+side*offset+ridge*.71
        strand[:,2]-=t**4*(.011+.009*np.cos(6.*a))
        width=side*(.183-.145*t**2)[:,None]
        super().patch(mat,np.stack((strand-width,strand+width),axis=1))

    def finish(self,name,parent,smooth=True,sub=0):
        if name.startswith(('交领 · 束带','中衣 · ')):
            self.v=_fold(np.asarray(self.v)).tolist()
        obj=super().finish(name,parent,smooth,sub)
        if name in ('面容 · 乡人','面容 · 村妇') and hasattr(self,'bindings'):
            _pending[obj.data.name]=self.bindings
        return obj


def _costume(kind,pose,torso,skirt,variation,scholar=False):
    """Nested, crossed under-robe. The original outer lapels stay in place."""
    cloth=_old_costume(kind,pose,torso,skirt,variation,scholar)
    robe,trim,lower,tailor=cloth
    name='中衣 · '+robe.name.split(' · ')[-1]
    if name in bpy.data.meshes:
        cast.attach(name,torso,bpy.data.meshes[name])
        return cloth
    part=_Cloth()
    warm=np.array((.322,.269,.19))
    linen=.51*warm+.61*np.asarray(robe.diffuse_color[:3])
    linen*=.86
    inner=cast.material('衣褶 · '+name,tuple(linen))
    piping=cast.material('衣缘 · '+name,tuple(.829*linen))
    for sign in (-1,1):
        points=[(.561,1.73),(.558,1.35),(.554,.926),(.554,.651),
                (.550,.438),(.547,.311),(.539,.172),(.526,.0)]
        if sign>0:
            points.extend([(.504,-.083),(.48,-.145),(.453,-.219),(.431,-.294),(.409,-.376)])
        else:
            points.extend([(.502,-.071),(.491,-.105)])
        line=_between(_between(_between(np.asarray(points))))
        strips=[]
        for z,a in line:
            lift=.0049 if sign<0 else .0030+.00637*exp(-((z-.523)/.027)**2)
            fade=.017*_ramp((z-.549)/.014)
            fade+=.0078*_ramp((a-.677)/.39)
            if sign<0:fade+=.016*_ramp((.531-z)/.033)
            else:fade+=.021*_ramp((.439-z)/.027)
            row=[]
            for w in (-.019,-.017,-.015,-.013,-.01,-.005,.002,.007,.01,.0116,.0129,.015,.0165,.018):
                height=z+.417*w
                angle=(a-w*(.88/max(.093,.191-1.369*max(0.,z-.478))))*sign
                rise=lift+.00204*cos(w*164.)+.0016*exp(-((w-.01)/.0041)**2)+.0034*exp(-((z-.538)/.017)**2)
                rise-=.0052*min(1.,max(0.,(abs(w)-.013)/.002))
                v=tailor(angle,height,rise-fade)
                tuck=_ramp((abs(w)-.0129)/.0053)
                turn=_ramp((z-.506)/.043)
                high=.013+.006*exp(-((a-.246)/.49)**2)
                v.z+=high*_ramp((z-.488)/.064)-.0231*tuck*turn
                v.x*=1.-.041*tuck
                v.y*=1.-.106*tuck
                row.append(v)
            strips.append(row[::sign])
        part.patch(inner,strips)
        part.tube(piping,[row[8 if sign>0 else 5] for row in strips],.00108,6)
    part.finish(name,torso)
    return cloth


def _hand_map(kind):
    # Only the PNG has the full hand atlas. The smaller head maps
    # intentionally omit most of the pixels below the neckline.
    tex='middleage_lightskinned_male_diffuse2.png'
    tint={'fisher':(.392,.308,.264),'elder':(.491,.386,.321),
          'woman':(.629,.511,.437),'child':(.636,.527,.418)
          }.get(kind,(.557,.448,.371))
    mat=cast.material('掌心 · 近景 · '+cast.NAMES[kind],tint,tex,'skin',.59)
    _dye(mat,'手背')
    return mat


def _back_of_hand(open_hand):
    """Fields shared by the five wrist poses in the relaxed hand's space."""
    x,y,z=(1000*open_hand).T
    thumb=_ramp((y-36.)/13.)
    back=_ramp((7.+.34*np.maximum(x-99.,0.)-z)/6.)*(1.-thumb)
    tendon=np.zeros(len(x))
    knuckles=np.zeros(len(x))
    fold=np.zeros(len(x))
    nail=np.zeros(len(x))
    # Landmarks on the dorsal surface of the MakeHuman finger rays.
    for i,(bx,by,joint,end,tip,ty) in enumerate(((84.,-27.,104.,118.,130.,-37.),
                (91.,-11.,117.,137.,157.,-18.),(94.,7.,126.,149.,174.,9.),
                (92.,26.,116.,136.,161.,39.))):
        slope=(ty-by)/(tip-bx)
        ray=by+(x-bx)*slope
        base=by*(.67+.33*x/90.)+.72*np.sin(x*.11+i)
        tendon+=_gauss((y-base)/4.2)*_gauss((x-58.)/28.)
        off=_gauss((y-ray)/7.1)
        knuckles+=_gauss((x-bx)/9.)*_gauss((y-by)/7.6)
        knuckles+=off*(.76*_gauss((x-joint)/5.8)+.43*_gauss((x-end)/4.))
        fold+=off*(.76*_gauss((x-joint+2.4)/1.65)+.48*_gauss((x-joint-2.5)/1.55))
        nail+=_gauss((x-tip+5.8)/5.9)*_gauss((y-ty)/4.79)
    wrist=_gauss((x-5.)/11.)*(.49+.51*np.sin(y*.23))
    dye=(1.-back[:,None]*(.11*fold+.14*wrist)[:,None])*np.ones((len(x),3))
    dye*=(1.+(knuckles*back)[:,None]*np.array((.018,-.128,-.153)))
    dye*=(1.+(tendon*back)[:,None]*np.array((-.082,-.025,-.017)))
    dye*=(1.+(nail*back)[:,None]*np.array((.082,.103,.128)))
    dye*=(1.+_ramp((22.-x)/51.)[:,None]*np.array((-.244,-.229,-.213)))
    return dye,back*(.924*knuckles+.52*tendon-.38*fold),back


def _hands(root,kind,tracks,period):
    _old_hands(root,kind,tracks,period)
    source=cast.hand_meshes()
    for shape,side,*_ in tracks[0]:
        name='掌指 · '+cast.NAMES[kind]+('左' if side>0 else '右')+' · '+shape
        data=bpy.data.meshes[name]
        if data.color_attributes.get('手背'):
            continue
        # Keep the relief away from the finger pads that meet the props.
        # Smooth the exposed knuckles on the nearest hands only.
        high=kind in ('fisher','elder')
        mesh=cast.stone_topology() if high else source
        dye,bump,dorsal=_back_of_hand(mesh['open'])
        if high:
            v=_points(data.vertices)
            faces=source['quads']
            edges=np.unique(np.sort(np.stack((faces,np.roll(faces,-1,axis=1)),axis=-1).reshape(-1,2),axis=1),axis=0)
            centres=v[faces].mean(1)
            midpoint=v[edges].mean(1)
            values=np.vstack((v,midpoint,centres))
            # Rounded profile on the back only. The order and UVs of all
            # edge and face samples match the insert's subdivision stencil.
            pairs=mesh['quads']
            seam=np.stack((pairs,np.roll(pairs,-1,axis=1)),axis=2).reshape(-1,2)
            degree=np.bincount(seam[:,0],minlength=len(values))
            for _ in range(2):
                mean=np.zeros_like(values)
                np.add.at(mean,seam[:,0],values[seam[:,1]])
                delta=mean/np.maximum(1,degree)[:,None]-values
                distance=np.maximum(1.e-7,np.linalg.norm(delta,axis=1))
                easing=np.minimum(.53,.00052/distance)*dorsal
                values+=delta*easing[:,None]
            if shape=='grip':
                # Oppose the thumb to the index finger over the stave.
                # Rotate about the carpometacarpal joint of the baked pose.
                x,y,z=(mesh['open']*1000.).T
                thumb=(_ramp((y-32.)/12.)*_ramp((x-39.)/31.)
                       *_ramp((.079-values[:,0])/.015)*_ramp((z-7.)/13.))
                a=thumb*(.525 if side<0 else .549)
                px=values[:,0]-.049
                pz=side*values[:,2]-.029
                values[:,0]=.049+px*np.cos(a)+pz*np.sin(a)
                values[:,2]=side*(.029-px*np.sin(a)+pz*np.cos(a))
            data.clear_geometry()
            data.from_pydata(values.tolist(),[],pairs[:,::side].tolist())
            layer=data.uv_layers.new(name='掌纹')
            layer.data.foreach_set('uv',mesh['uv'][:,::side,:].astype('f').ravel())
            data.polygons.foreach_set('use_smooth',np.ones(len(pairs),dtype=bool))
            data.update()
            normal=np.empty((len(values),3),dtype='f')
            data.vertices.foreach_get('normal',normal.ravel())
            values+=normal*(.00126*bump[:,None])
            data.vertices.foreach_set('co',values.ravel())
        data.materials[0]=_hand_map(kind)
        _colours(data,'手背',dye)
        data.update()


def _leave_mark(parent=None,release=4940):
    root=_old_mark(parent,release)
    hand=next(c for c in root.children if c.name.startswith('留记 · 松手'))
    data=hand.data
    data.materials[0]=_hand_map('fisher')
    _colours(data,'手背',_back_of_hand(cast.stone_topology()['open'])[0])
    return root


def _hat(parent):
    """Woven bamboo over the fitted cone. Two sets of actual split canes
    cross one another, passing over then under on alternate picks."""
    cap=_old_hat(parent)
    label='斗笠 · 斜纹竹篾'
    if label in bpy.data.meshes:
        cast.attach(label,parent,bpy.data.meshes[label])
        return cap
    rng=Random(2316)
    straw=cast.straw()
    loom=_Parts()
    n,m=158,48
    spacing=.283/m
    def thread(col,row,dz):
        r=.024+row*spacing
        t=_TAU*col/n+.181*(r/.31)+.006*sin(9*r+col*.4)
        return (.91*r*cos(t),.91*r*sin(t)-.035,
                .102-.53*r+.004*sin(t*6)*r/.3+.00236+dz)
    # Weft follows the contour of the crown. The small alternating rise
    # catches the sun even at a glancing angle from beneath the brim.
    for i in range(n):
        w=rng.uniform(.331,.48)
        points=[]
        for j in range(m+1):
            h=.00106*(-1)**(i+j)
            points.append([thread(i-w,j,h),thread(i+w,j,h)])
        loom.patch(rng.choice(straw[1:]),points)
    for j in range(m):
        w=rng.uniform(.33,.466)
        points=[]
        for i in range(n+1):
            h=-.00106*(-1)**(i+j)
            points.append([thread(i%n,j+w,h),thread(i%n,j-w,h)])
        loom.patch(rng.choice((straw[1],straw[2],straw[2],straw[3])),points)
    # Ribs and thin lashing turns under the hat, rolled edging and the
    # weathered thread that holds the rim closed.
    for i in range(32):
        a=_TAU*i/32
        bottom=[]
        for r in (.071,.124,.203,.259,.306):
            h=.102-.53*r+.004*sin(6*a)*r/.3-.00086
            bottom.append((.91*r*cos(a),.91*r*sin(a)-.035,h))
        loom.tube(straw[rng.choice((0,1,1))],bottom,.00124,4)
    for r in (.123,.243,.302):
        rings=[(.91*r*cos(t),.91*r*sin(t)-.035,.102-.53*r+.004*sin(6*t)*r/.3-.0016)
               for t in (*cast.angles(104),0.)]
        loom.tube(straw[0],rings,.0014,4)
    for j in range(122):
        a=_TAU*(j+rng.uniform(-.12,.11))/122.
        rounds=[]
        for t in (*cast.angles(7),0.):
            r=.307+.0061*cos(t)
            p=a+.003*cos(t+.54)
            rounds.append((.91*r*cos(p),.91*r*sin(p)-.035,
                       .102-.53*.307+.004*sin(p*6)+.0041+.0052*sin(t)))
        loom.tube(straw[rng.choice((0,1,1,2))],rounds,.00081,4)
    loom.finish(label,parent)
    return cap


def _pulse(time,beat,start,end,cycle):
    dt=(time-beat+.5*cycle)%cycle-.5*cycle
    return exp(-(dt/(start if dt<0 else end))**2)


def _lift(weights,label,x):
    weights[label]=max(0.,weights.get(label,0.)+x)


def _breath(weights,t,cycle):
    """Small refixations during the existing holds. Never override a blink."""
    u=t*_TAU/cycle
    drift=.013*sin(5.*u+.8)+.012*sin(3.*u-.31)
    for side in ('Left','Right'):
        if weights.get('eyeBlink'+side,0.)>.039:
            continue
        direct='eyeLookOut'+side if 'eyeLookOut'+side in weights else 'eyeLookIn'+side
        weights[direct]=min(.653,max(.0,weights.get(direct,0.)+drift))
        _lift(weights,'eyeLookUp'+side,.018*(1.+cos(7.*u+.2)))
    return weights


def _look(t):
    # A breath of surprise gives way to a half smile as the trees pass.
    w=_old_look(t)
    interest=_pulse(t,802,15.,9.,96)
    smile=_pulse(t,811,11.,18.,96)
    w['browInnerUp']+=.112*interest
    for side,amount in (('Left',1.),('Right',.731)):
        _lift(w,'browOuterUp'+side,.142*interest*amount)
        _lift(w,'mouthSmile'+side,.229*smile*amount)
        _lift(w,'cheekSquint'+side,.084*smile*amount)
        _lift(w,'eyeSquint'+side,.043*smile)
        _lift(w,'eyeLookUp'+side,.133*interest)
    return _breath(w,t,96)


def _reply(t):
    w=_old_reply(t)
    smile=_pulse(t,3136,16.,23.,128)
    for side,amount in (('Left',.77),('Right',1.)):
        _lift(w,'browOuterUp'+side,.086*smile*amount)
        _lift(w,'mouthSmile'+side,.221*smile*amount)
        _lift(w,'cheekSquint'+side,.124*smile*amount)
        _lift(w,'eyeSquint'+side,.089*smile)
    return _breath(w,t,128)


def _talk(kind,t):
    w=_old_talk(kind,t)
    elder=kind=='elder'
    cycle=cast.EXCHANGE
    surprise=_pulse(t,3433 if elder else 3807,12.,16.,cycle)
    sadness=_pulse(t,4143 if elder else 4123,19.,24.,cycle)
    fondness=_pulse(t,3429 if elder else 3828,17.,23.,cycle)
    if elder:
        _lift(w,'browInnerUp',.204*sadness+.113*surprise)
    for side,amount in (('Left',.796),('Right',1.)):
        asymmetry=amount if elder else 1.772-amount
        _lift(w,'browOuterUp'+side,.194*surprise*asymmetry)
        _lift(w,'browDown'+side,.135*sadness*amount)
        _lift(w,'mouthSmile'+side,(.143 if elder else .184)*fondness*asymmetry)
        _lift(w,'mouthFrown'+side,(.105 if elder else .062)*sadness*amount)
        _lift(w,'cheekSquint'+side,.096*fondness*asymmetry)
        _lift(w,'eyeSquint'+side,.073*sadness*asymmetry)
        _lift(w,'eyeWide'+side,-.071*sadness)
    return _breath(w,t,cycle)


def _pose(kind,obj,beard,creases,reaction):
    _old_pose(kind,obj,beard,creases,reaction)
    # Follow the upper lip as it spreads and purses. The original chin
    # pivot still follows the jaw independently.
    lip=next((c for c in obj.parent.children if c.name.startswith('鬓丝 · 唇上 · ')),None)
    if lip is None:return
    base=_points(obj.data.vertices)[:len(cast.portraits()['male-old'])]
    x,y,z=base.T
    height=-.176 if kind=='elder' else -.172
    mask=(y<-.105)&(abs(x)<.023)&(abs(z-height)<.0045)
    if not mask.any():return
    origins=base[mask]
    dx=origins[:,0]
    for j,b in enumerate(obj.data.shape_keys.key_blocks):
        delta=_points(b.data)[:len(base)][mask]-origins
        movement=delta.mean(0)
        lip.location=movement*.82
        lip.scale.x=1.+float(dx@delta[:,0]/(dx@dx))*.61
        lip.keyframe_insert('location',frame=1+2*j)
        lip.keyframe_insert('scale',frame=1+2*j)
    cast.repeat(lip,True)


def _refine(part,uv,source,bindings):
    # Relax the corner of the jaw and nasal wings on the control cage.
    # Apply this before inserting the shared edge and interior samples.
    count=len(source['male-old'])
    p=np.asarray(part.v[:count],dtype=float)
    x,y,z=(1000.*p).T
    jaw=_gauss((abs(x)-54.)/14.)*_gauss((z+179.)/18.)*_ramp((-y-25.)/42.)
    ala=_gauss((abs(x)-14.8)/4.7)*_gauss((z+157.)/6.1)*_ramp((-y-81.)/25.)
    nose=_gauss(x/8.6)*_gauss((z+153.)/6.3)*_ramp((-y-111.)/13.)
    face=source['faces'].astype('i')
    src=face.ravel()
    dst=np.roll(face,1,axis=1).ravel()
    lobe=_ramp((abs(x)-68.)/11.)*_ramp((-z-133.)/13.)*_ramp((y+72.)/34.)
    taper=_gauss((abs(x)-31.)/22.)*_gauss((z+206.)/11.)*_ramp((-y-50.)/41.)
    amount=(.37*jaw+.163*ala+.19*nose+.28*lobe+.193*taper)[:,None]
    for _ in range(2):
        d=p[dst]-p[src]
        w=1./np.maximum(.0003,np.linalg.norm(d,axis=1))
        accum=np.zeros_like(p)
        np.add.at(accum,src,d*w[:,None])
        mass=np.bincount(src,weights=w,minlength=count)
        p+=amount*accum/np.maximum(1.,mass[:,None])
    part.v[:count]=p.tolist()
    result=_old_refine(part,uv,source,bindings)
    part.bindings=result
    return result


def _welcome(obj,kind,bindings):
    """A small, staggered eye and mouth response from the two at the gate.
    Reuse these heads across background actors with the same identity.
    """
    male=kind=='man'
    cycle,steps=(102,34) if male else (111,37)
    v=_points(obj.data.vertices)
    ids,weights=bindings
    n=len(v)-len(ids)
    units=cast.expressions()
    def poses():
        for i in range(steps+1):
            t=3*i
            blink=_pulse(t,3054 if male else 3093,1.73,3.11,cycle)
            pleasure=_pulse(t,3072 if male else 3082,21.,22.,cycle)
            address=_pulse(t,3068 if male else 3085,7.,15.,cycle)
            call=(_pulse(t,3063,5.,4.,cycle)+.71*_pulse(t,3074,3.,5.,cycle)) if male else .0
            gaze=-.203 if male else .211
            gaze+=.116*_pulse(t,3088,4.,11.,cycle)
            w={'jawOpen':.082*call,'browInnerUp':.15*address,
               'mouthPucker':.056*call,'mouthFunnel':.089*call}
            for side,k in (('Left',.94),('Right',.72)):
                look='eyeLookIn' if (gaze<0)==(side=='Left') else 'eyeLookOut'
                w.update({'eyeBlink'+side:(.689 if male else .646)*blink,
                          look+side:abs(gaze)*(1.-blink),
                          'eyeLookDown'+side:.101*(1.-blink),
                          'browOuterUp'+side:.237*address*k,
                          'mouthSmile'+side:(.465 if male else .471)*pleasure*k,
                          'cheekSquint'+side:.221*pleasure*k,
                          'eyeSquint'+side:.078*pleasure})
            delta=np.zeros_like(v[:n])
            for unit,value in w.items():
                delta+=units[unit]*value
            posed=v.copy()
            posed[:n]+=delta
            posed[n:]+=(delta[ids]*weights[:,:,None]).sum(1)
            yield posed
    cast.loop_keys(obj,poses(),cycle,'相迎 · 顾盼')


def install():
    """Enable this portrait treatment for subsequent cast.person() calls."""
    if cast.Parts is _Cloth:
        return
    cast.Parts=_Cloth
    cast.costume=_costume
    cast.hat=_hat
    cast.animate_hands=_hands
    cast.stone_hand=_leave_mark
    cast.skin_tones=_skin
    cast.fine_hair=_fine
    cast.age_lines=_age_lines
    cast.groom=_groom
    cast.scalp_layout=_layout
    portraits._mask=_mask
    portraits.refine=_refine
    cast.watch_mood=_look
    cast.reply_mood=_reply
    cast.expression=_talk
    cast.act_face=_pose

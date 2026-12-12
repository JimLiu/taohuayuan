"""柳汀四时 · Leaf emergence, flowering, senescence and a bare crown.

Prepare AFTER the spring island has been planted. No global material changes
or frame handlers. Local loops and the seasonal vertex palette are saved in
the blend. The Metal cache takes the same absolute keys, spring albedo and
two stable, per-leaf UV values (leaf-drop order and autumn colour family).
"""
from math import cos, sin, pi, tau
from random import Random
import numpy as np
import bpy
from mathutils import Vector as V

from cast import loop_keys
import islet_grove as grove
from seasons import weather

YEAR='柳汀四时 · '
SILK=YEAR+'透光花叶 · '
Z=V((0,0,1))
# A hold at either solstice, with more than one sample on the rise and fall.
STEPS=24
WOODY={'榆叶','灌叶','藤叶'}
LOW={'地被','莎草','水草','浮叶'}
SPECIES={'榆冠':'榆叶','灌丛':'灌叶','藤叶':'藤叶','蕨叶':'地被','野花':'春花',
         '莎草':'莎草','水草':'水草','浮叶':'浮叶'}
PALETTE=np.array(((.432,.014,.008),(.947,.123,.012),(1.,.369,.026),
                  (.844,.653,.081)),dtype='f')


def _ease(a):
    x=np.clip(a,0.,1.)
    return x*x*(3.-2.*x)


def _read(seq,attr,columns,kind='f'):
    data=np.empty((len(seq),columns),dtype=kind)
    seq.foreach_get(attr,data.ravel())
    return data


def _arrays(mesh):
    xyz=_read(mesh.vertices,'co',3)
    ids=_read(mesh.loops,'vertex_index',1,'i').reshape(-1,3)
    rgb=_read(mesh.color_attributes['春色'].data,'color',4)[:,:3]
    return xyz,ids,rgb


def _components(faces,n):
    """The grove writes a complete leaf, tube or petal before the next one.
    Find disjoint intervals from the triangle edges without a BVH or welding."""
    reach=np.arange(n,dtype='i')
    np.maximum.at(reach,faces.min(axis=1),faces.max(axis=1))
    ends=np.flatnonzero(np.maximum.accumulate(reach)==np.arange(n))+1
    sizes=np.diff(ends,prepend=0)
    starts=ends-sizes
    component=np.repeat(np.arange(len(starts)),sizes)
    return starts,sizes,component


def _select(faces,mask):
    """Remap the triangles of whole, disconnected plant components."""
    remap=np.cumsum(mask,dtype='i')-1
    return remap[faces[mask[faces[:,0]]]]


def _uvs(xyz,starts,component,rng,seed):
    # Local weathering is correlated across a shoot. Individual blades retain
    # enough variation to avoid a uniform orange mass at the autumn equinox.
    x,y,z=xyz[starts].T
    shift=.47*cos(seed*.673)
    f=.144*np.sin(3.64*x+1.47*y+seed)+.108*np.sin(4.23*z+1.91*y+shift)
    h=.443+.296*np.cos(seed*1.617)+f+.172*rng.normal(0.,.826,len(x))
    ranks=rng.uniform(0.,1.,len(x))
    hues=np.stack((ranks,np.clip(h,.011,.989)),axis=-1)
    return hues[component].astype('f')


def _material(label):
    """Animate only the layers in the local shader; the source stays green."""
    if label in ('新梢霜','木梢'):
        name=YEAR+label
        if mat:=bpy.data.materials.get(name):return mat
        mat=bpy.data.materials.new(name)
        mat.use_nodes=True
        bs=mat.node_tree.nodes['Principled BSDF']
        vc=mat.node_tree.nodes.new('ShaderNodeVertexColor')
        vc.layer_name='春色'
        vc.location=(-450,260)
        mat.node_tree.links.new(vc.outputs[0],bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value=.626 if label=='新梢霜' else .812
        return mat
    if mat:=bpy.data.materials.get(SILK+label):return mat
    mat=grove._paint('榆冠').copy()
    mat.name=SILK+label
    if label in ('春花','夏花'):return mat
    tree=mat.node_tree
    source=next(n for n in tree.nodes if n.type=='VERTEX_COLOR')
    sockets=[ln.to_socket for ln in source.outputs[0].links]
    source.location=(-1470,487)
    col=source.outputs[0]
    for j,channel in enumerate(('夏色','秋色','冬色')):
        tint=tree.nodes.new('ShaderNodeVertexColor')
        tint.layer_name=channel
        tint.location=(-1470+285*j,114-170*j)
        mix=tree.nodes.new('ShaderNodeMixRGB')
        mix.label=channel
        mix.location=(-1200+285*j,415-74*j)
        tree.links.new(col,mix.inputs[1])
        tree.links.new(tint.outputs[0],mix.inputs[2])
        col=mix.outputs[0]
        for t,w in weather.KEYS:
            # Buds emerging through the last snow are already green.
            if w[0] and w[3]:
                frost=w[3]**4
                w=(1.-frost,0.,0.,frost)
            denom=sum(w[:j+2])
            mix.inputs[0].default_value=w[j+1]/denom if denom>1.e-6 else float(j==0)
            mix.inputs[0].keyframe_insert('default_value',frame=1+round(t*weather.FPS))
    for socket in sockets:tree.links.new(col,socket)
    return mat


def _tints(label,c,uv):
    yield '春色',c
    if label not in WOODY|LOW:return
    yield '夏色',c*np.array((.59,.824,.88))+np.array((.001,.009,.011))
    v=uv[:,1:2]*3
    idx=np.minimum(v.astype('i'),2)
    autumn=PALETTE[idx[:,0]]*(1.-(v-idx))+PALETTE[idx[:,0]+1]*(v-idx)
    g=c[:,1:2]
    autumn*=.41+.65*np.clip(g*2.14,0.,1.)
    if label in LOW:
        autumn=autumn*.26+.74*np.array((.513,.358,.081))*(.37+.77*g)
    yield '秋色',autumn
    yield '冬色',autumn*np.array((.46,.631,.86))+np.array((.038,.03,.028))


def _set_geometry(obj,label,xyz,faces,rgb,uv):
    old=obj.data
    data=bpy.data.meshes.new(YEAR+label)
    count=len(xyz)
    data.vertices.add(count)
    data.vertices.foreach_set('co',np.asarray(xyz,dtype='f').ravel())
    data.loops.add(faces.size)
    data.loops.foreach_set('vertex_index',np.asarray(faces,dtype='i').ravel())
    data.polygons.add(len(faces))
    data.polygons.foreach_set('loop_start',np.arange(0,faces.size,3,dtype='i'))
    data.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    data.update()
    rgba=np.ones((count,4),'f')
    for layer,colors in _tints(label,rgb,uv):
        attr=data.color_attributes.new(layer,'BYTE_COLOR','POINT')
        rgba[:,:3]=colors
        attr.data.foreach_set('color',rgba.ravel())
    if uv is not None:
        data.uv_layers.new(name='落序与秋色').uv.foreach_set('vector',uv[faces].ravel())
    data.materials.append(_material(label))
    obj.data=data
    if old and old.users==0:bpy.data.meshes.remove(old)


def _child(parent,label):
    data=bpy.data.meshes.new('芽点')
    ob=bpy.data.objects.new(YEAR+label,data)
    parent.users_collection[0].objects.link(ob)
    ob.parent=parent
    return ob


def _year_wind(obj):
    """Retime 24fps breezes and ripples to 60fps, closing on the first pose."""
    ad=obj.animation_data
    if not ad or not ad.action:return
    group=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    for curve in group.fcurves:
        for mod in curve.modifiers:
            if mod.type!='FNGENERATOR':continue
            cycles=max(1,round(24*mod.phase_multiplier*weather.DURATION/tau))
            mod.phase_multiplier=tau*cycles/weather.FRAMES
        if '荇叶轻波' not in obj.name:continue
        keys=curve.keyframe_points
        period=keys[-1].co.x-keys[0].co.x
        cycles=max(1,round(weather.DURATION*24/period))
        stretch=weather.FRAMES/(period*cycles)
        for k in keys:
            k.co.x=1.+(k.co.x-1.)*stretch
        curve.update()


def _grow(ob,xyz,root,rank,label,steps=STEPS):
    """Grow about actual petioles/soil contacts. A hidden blade is smaller
    than its bud; even in midwinter its triangles keep a positive area."""
    rank=rank.reshape(-1,1)
    delta=xyz-root
    def poses():
        for i in range(steps+1):
            sp,su,au,wi=weather.weights(weather.DURATION*i/steps)
            spread=_ease((.153+.718*rank-wi+.141)/.282)
            if label in WOODY:
                residue={'榆叶':.02,'灌叶':.072,'藤叶':.081}[label]
                keep=np.where(rank>1.-residue,.502,0.)
                scale=spread*(1.+su*.115-au*.072)+keep*(1.-spread)
            elif label=='春花':
                scale=_ease((sp+su*rank*.487-.13)*1.606)
            elif label=='夏花':
                scale=_ease((su+.061*au-.105-.32*rank)*1.88)
            elif label=='新梢霜':
                scale=_ease((wi-.306-rank*.284)*2.61)
            elif label=='浮叶':
                scale=spread*(1.+.107*su-.372*au)
            elif label=='水草':
                scale=1.+su*.157-.089*au-wi*(.21+.512*rank)
            else:
                scale=1.+su*.16-.131*au-wi*(.397+.553*rank)
            scale=.003+.997*scale
            p=root+delta*scale
            if label in WOODY:
                # Petiole droop as the blade loosens, followed by a curl
                # towards the spur. No motion on the supporting branch.
                curl=np.minimum(0.,scale*(scale-1.))
                p[:,2]+=curl[:,0]*(.68*np.abs(delta[:,0])+.59*np.abs(delta[:,1]))
            yield p
    loop_keys(ob,poses(),weather.FRAMES,'四时 · '+label)


class _Seasonal(grove._Brush):
    def __init__(self):
        super().__init__()
        self.bases=[]
        self.order=[]

    def pin(self,p,rank):
        n=len(self.v)-len(self.bases)
        self.bases.extend([p]*n)
        self.order.extend([rank]*n)

    def attach(self,ob,label):
        if not self.v:return
        xyz=np.asarray(self.v,dtype='f')
        rank=np.asarray(self.order,dtype='f')
        target=_child(ob,label)
        _set_geometry(target,label,xyz,np.asarray(self.f,dtype='i'),np.asarray(self.c,dtype='f'),None)
        _grow(target,xyz,np.asarray(self.bases,dtype='f'),rank,label,16)


def _ice(mesh,points,radii,rng):
    """An interrupted narrow line of rime on the upper, windward bark."""
    rank=rng.random()
    if len(points)==3:
        p,q,r=points
        a,b,c=radii
        points=(p,p.lerp(q,.37),q,q.lerp(r,.745),r)
        radii=(a,.61*a+.39*b,b,.27*b+.73*c,c)
    for k,(p,r) in enumerate(zip(points,radii)):
        tangent=(points[min(k+1,len(points)-1)]-points[max(0,k-1)]).normalized()
        side=tangent.cross(Z).normalized()
        up=side.cross(tangent)
        t=k/(len(points)-1)
        width=(.75*r+.0024)*(.37+.81*sin(pi*t))*rng.uniform(.88,1.1)
        depth=(.35*r+.0035)*(.15+.96*sin(pi*t))
        crest=p+up*(r*.861)
        mesh.put(crest-side*width,(.542,.652,.754))
        mesh.put(crest+up*depth,(.936,.977,1.))
        mesh.put(crest+side*width,(.733,.816,.867))
        if k:mesh.rows(len(mesh.v)-6,3)
        mesh.pin(p,rank)


def _winter(ob,label,xyz,starts,sizes,rng):
    """Build the supporting winter tracery from the original terminal shoots.
    No arbitrary world-space dots: each new twig begins inside the parent."""
    frost=_Seasonal()
    twig=grove._Brush()
    for first,length in zip(starts,sizes):
        sides={12:4,15:5,32:8,30:6}.get(length)
        if not sides:continue
        points=xyz[first:first+length].reshape(-1,sides,3)
        axis=points.mean(axis=1)
        radii=np.linalg.norm(points-axis[:,None,:],axis=2).mean(axis=1)
        u=(axis[-1]-axis[0])
        vertical=abs(u[2])/max(.001,np.linalg.norm(u))
        path=list(map(V,axis))
        is_tree=label=='榆叶'
        if vertical<.92 and rng.random()<(.75 if is_tree else .442):
            _ice(frost,path,radii,rng)
        if length!=12 or rng.random()>(.922 if is_tree else .361):
            continue
        vec=V(u).normalized()
        side=Z.cross(vec).normalized()
        sign=rng.choice((-1.,1.))
        for i in range(2 if is_tree else 1):
            p=path[-2].lerp(path[-1],rng.uniform(.101,.833))
            d=(vec*.716+side*sign*rng.uniform(.482,.824)+Z*rng.uniform(.264,.873)).normalized()
            size=rng.uniform(.094,.24) if is_tree else rng.uniform(.057,.139)
            q=p+d*size
            mid=p.lerp(q,.51)+Z*rng.uniform(-.023,.015)+side*sign*.013
            twig.twig([p,mid,q],(.0044,.0028,.0012),V((.168,.069,.026)),4)
            twig.twig([q-d*.005,q+d*.002,q+d*.013],(.0014,.0052,.00071),
                      V((.312,.068,.025)),4)
            sign*=-1.
    frost.attach(ob,'新梢霜')
    return twig


def _crown(ob,label,xyz,faces,c,rng,seed):
    starts,sizes,comp=_components(faces,len(xyz))
    leaf=sizes[comp]==8
    if not leaf.any():raise ValueError('Missing petioles on '+ob.name)
    uv=_uvs(xyz,starts,comp,rng,seed)[leaf]
    positions=xyz[leaf]
    roots=xyz[starts[comp[leaf]]]
    leaves=_child(ob,label)
    _set_geometry(leaves,label,positions,_select(faces,leaf),c[leaf],uv)
    _grow(leaves,positions,roots,uv[:,0],label)
    wood,tri,dyed=xyz[~leaf],_select(faces,~leaf),c[~leaf]
    if label!='藤叶':
        twig=_winter(ob,label,xyz,starts,sizes,Random(73832+seed))
        if twig.v:
            tri=np.concatenate((tri,len(wood)+np.asarray(twig.f,dtype='i')))
            wood=np.concatenate((wood,np.asarray(twig.v,dtype='f')))
            dyed=np.concatenate((dyed,np.asarray(twig.c,dtype='f')))
    _set_geometry(ob,'木梢',wood,tri,dyed,None)


def _lily(mesh,water,radius,rng):
    """Three whorls of pointed, cupped petals surrounding an ochre disk."""
    rand=rng.uniform
    rank=rng.random()
    direction=grove._unit(rand(0,tau))
    base=water-Z*.019
    q=water+direction*.043+Z*rand(.046,.111)
    mesh.twig([base,water,q],[.0047,.0039,.0029],V((.107,.187,.029)),6)
    axis=(Z+direction*.242).normalized()
    side=axis.orthogonal().normalized()
    front=axis.cross(side)
    rose=V((1.,.159,.356)).lerp(V((.991,.649,.783)),rank)
    center=V((1.,.837,.593))
    phase=rand(0,tau)
    for i,(count,length,h) in enumerate(((9,1.,.325),(7,.771,.683),(6,.469,.892))):
        for j in range(count):
            a=tau*j/count+phase+2.41*i+rand(-.057,.061)
            d=side*cos(a)+front*sin(a)
            across=axis.cross(d)
            width=rand(.203,.297)*radius*(1.-.12*i)
            lengthwise=length*radius*rand(.89,1.15)
            rise=h*radius*rand(.81,1.19)
            k=mesh.put(q+axis*.004,center)
            for t,w in ((.316,.71),(.68,1.)):
                p=q+d*(lengthwise*t)+axis*(rise*(.59*t+.41*t*t))
                tint=center.lerp(rose,t*(1.-.17*i))
                mesh.put(p+across*(w*width)+axis*.0061,tint)
                mesh.put(p,tint.lerp(center,.61))
                mesh.put(p-across*(w*width)+axis*.0056,tint)
            mesh.put(q+d*lengthwise+axis*rise,rose)
            mesh.f.extend(((k,k+2,k+1),(k,k+3,k+2),(k+4,k+5,k+7),(k+5,k+6,k+7)))
            mesh.rows(k+1,3)
    for i in range(13):
        a=i*grove.GOLDEN
        d=side*cos(a)+front*sin(a)
        tip=q+d*rand(.005,.024)+axis*rand(.016,.033)
        mesh.twig([q,tip,tip+axis*.0057],[.002,.0048,.001],
                  V((1.,rand(.298,.589),.032)),4)
    mesh.pin(base,rank)


def _rafts(ob,xyz,starts,sizes,seed,blooms):
    rng=Random(2497+seed)
    summer=_Seasonal()
    choices=[]
    for i,(first,n) in enumerate(zip(starts,sizes)):
        if n!=67 or (i+1<len(sizes) and sizes[i+1]!=67):continue
        p=V(xyz[first])
        radius=np.linalg.norm(xyz[first:first+n]-xyz[first],axis=1).max()
        choices.append((radius*rng.uniform(.774,1.115),p))
    # Patches overlap in projection. Check even the neighbouring rafts in
    # world space, with room for their independent drift on the pond.
    placed=0
    for r,p in sorted(choices,key=lambda e:-e[0]):
        if placed>=max(1,len(choices)//5):break
        center=p+ob.location
        if any((center-x).length<.594 for x in blooms):continue
        blooms.append(center)
        placed+=1
        _lily(summer,p,min(.112,.73*r),rng)
    summer.attach(ob,'夏花')


def _iris(mesh,p,rank,rng):
    """Three upright standards and three drooping, yellow-throated falls."""
    direction=grove._unit(rng.uniform(0,tau))
    top=p+direction*rng.uniform(.023,.161)+Z*rng.uniform(.439,.658)
    mid=p.lerp(top,.621)+direction*.044
    mesh.twig([p,mid,top],[.0056,.004,.0029],grove.MID,4)
    mesh.leaf(mid,direction+Z*1.66,.221,.128,grove.MID,.01,-.197)
    violet=V((.201,.139,.716)).lerp(V((.71,.691,.992)),rank)
    gold=V((1.,.493,.044))
    phase=rng.uniform(0,tau)
    for k in range(6):
        axis=grove._unit(phase+k*pi/3)
        side=Z.cross(axis)
        for j in range(6):
            t=j/5
            if k%2:
                c=top+axis*(.038*t+.021*sin(pi*t))+Z*(.081*t)
                pigment=violet.lerp(V((.976,.909,1.)),.61*(1.-t))
            else:
                c=top+axis*(.056*t+.029*sin(pi*.77*t))+Z*(.024*sin(pi*t)-.031*t*t)
                pigment=violet
            for u in (-1,0,1):
                width=.003+.028*sin(pi*t)**.67
                tint=gold if k%2==0 and not u and j in (1,2) else pigment
                mesh.put(c-side*width*u+Z*(abs(u)*.007),tint*(1. if u else .91))
            if j:mesh.rows(len(mesh.v)-6,3)
    mesh.pin(p,rank)


def _reed_flowers(ob,xyz,starts,sizes,seed,stones):
    rng=Random(1331+seed)
    if rng.random()<.371:return
    flowers=_Seasonal()
    centers=[]
    candidates=list(starts[sizes==8])
    rng.shuffle(candidates)
    for k in candidates:
        p=V((xyz[k]+xyz[k+1])*.5)
        world=p+ob.location
        if world.z<grove.ford.WATER-.114:continue
        if any((p-o).length<.121 for o in centers):continue
        if stones:
            rock=stones.ray_cast(world+Z,-Z)[0]
            if rock and rock.z>world.z+.124:continue
        centers.append(p)
        _iris(flowers,p,rng.random(),rng)
        if len(centers)==3:break
    flowers.attach(ob,'夏花')


def _ground(ob,label,xyz,faces,c,rng,seed,blooms):
    starts,sizes,comp=_components(faces,len(xyz))
    uv=_uvs(xyz,starts,comp,rng,seed)
    # Stems have three sides on land and four between floating pads.
    # A flower's nine-point central disc comes after a seven-point petal.
    # Keep it with its own flower as the stem withdraws into the ground.
    begin={'春花':(6,9),'浮叶':(67,12),'地被':(27,)}.get(label)
    if label=='浮叶':_rafts(ob,xyz,starts,sizes,seed,blooms)
    if begin:
        stems=np.isin(sizes,begin)
        if label=='春花':
            stems[1:] &= sizes[:-1]!=7
        ids=np.flatnonzero(stems)
        groups=np.cumsum(stems)-1
        if len(ids)==0 or groups.min()<0:raise ValueError('Missing basal ring on '+ob.name)
        base=starts[ids[groups[comp]]]
    else:
        base=starts[comp]
    roots=xyz[base]
    rank=uv[base,0]
    if label=='浮叶' and np.any(sizes==12):
        # A few spring flowers share the motion of the floating leaves, but
        # close before summer lilies take their place. Keep the petals out of
        # the reed palette when the leaves turn ochre.
        pads=sizes[comp]==67
        flower=_child(ob,'春花')
        _set_geometry(flower,'春花',xyz[~pads],_select(faces,~pads),c[~pads],None)
        _grow(flower,xyz[~pads],roots[~pads],rank[~pads],'春花',16)
        xyz,faces,c,uv=xyz[pads],_select(faces,pads),c[pads],uv[pads]
        roots,rank=roots[pads],rank[pads]
    _set_geometry(ob,label,xyz,faces,c,uv)
    _grow(ob,xyz,roots,rank,label,16)


def prepare():
    """Run once after islet_grove.build(), before animation and mesh export."""
    scene=bpy.context.scene
    if scene.get('柳汀草木'):return
    original=[obj for obj in scene.objects if obj.type=='MESH'
              and obj.name.startswith(grove.PREFIX) and obj.data.materials]
    if not original:raise ValueError('Build the spring grove before canopy.prepare()')
    stones=grove._outcrops()
    blooms=[]
    for i,ob in enumerate(original):
        _year_wind(ob)
        name=ob.data.materials[0].name
        label=SPECIES.get(name.split(' · ')[-1])
        if not label:continue
        xyz,faces,c=_arrays(ob.data)
        rng=np.random.default_rng(57407+97*i)
        if label=='水草':
            starts,sizes,_=_components(faces,len(xyz))
            _reed_flowers(ob,xyz,starts,sizes,i,stones)
        if label in WOODY:_crown(ob,label,xyz,faces,c,rng,i)
        else:_ground(ob,label,xyz,faces,c,rng,i,blooms)
    scene['柳汀草木']=True
    scene.frame_set(1)

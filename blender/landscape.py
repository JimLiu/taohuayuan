"""Wooded hills running from the lower stream around the upland basin.

A non-uniform heightfield preserves the silhouette at the river without
spending millions of vertices on the horizon.  All trees are mesh instances,
including the trees in the distance, so their shadows and parallax survive
edits to the cameras.  Horizontal and vertical units are metres.
"""
from math import sin, cos, pi, tau
from random import Random
import numpy as np
import bpy
from mathutils import Vector
import terrain as t

def _blend(x):
    y=np.clip(x,0.,1.)
    return y*y*(3.-2.*y)

def _noise(x,y,k):
    # Gradient noise on a rotated lattice. Hash the lattice, not camera UVs.
    fx=x*.858+y*.514
    fy=y*.858-x*.514
    ix=np.floor(fx)
    iy=np.floor(fy)
    f,g=fx-ix,fy-iy
    def corner(a,b):
        h=np.sin((ix+a)*127.1+(iy+b)*311.7+k*29.53)*43758.5453
        angle=tau*(h-np.floor(h))
        return (f-a)*np.cos(angle)+(g-b)*np.sin(angle)
    a,b=_blend(f),_blend(g)
    return 1.42*((1.-b)*((1.-a)*corner(0,0)+a*corner(1,0))+b*((1.-a)*corner(0,1)+a*corner(1,1)))

def ground(x,y):
    # The inhabited valley is broad and nearly level. The meandering stream
    # outside it sits in a narrower valley eroded into the same foothills.
    hollow=np.hypot(x*1.05,(y-130)*.97)-78
    stream=np.maximum.reduce([abs(x-3*np.sin(y*.083))-24.,y-47.,-y-132.])
    distance=np.minimum(hollow,stream)
    f1=_noise(x*.009,y*.012,1)
    f2=_noise(x*.021,y*.017,7)
    f3=_noise(x*.039,y*.044,13)
    high=_noise(x*.102,y*.103,16)+.48*_noise(x*.26,y*.29,21)
    # Three staggered hill chains, each with a different saddle height.
    bent=distance+25*f1+6*f2+2.5*f3
    shoulder=np.exp(-((bent-34)/33.)**2)*(14.+8.*f1+5.4*f2)
    fore=np.exp(-((bent-143+38*np.sin(.021*x))/67.)**2)*(31.+20*_noise(x*.008,y*.006,39)+11*f1)
    far=np.exp(-((bent-364-73*np.cos(.009*x))/155.)**2)*(69.+39*_noise(x*.004,y*.005,31)+14*f1)
    highland=np.exp(-((bent-648)/170.)**2)*(112.+48*_noise(x*.0023,y*.0046,44))
    relief=shoulder+fore+far+highland+2.34*f3+2.78*f2+.84*high
    z=-3+_blend((distance+7+4*f2)/34.)*(6+relief)
    # The prefecture and Nanyang are separate sets behind the western ridge.
    town=np.maximum(abs(x+137)-36,abs(y-120)-26)
    z=np.minimum(z,np.maximum(town*.68,-5.))
    return np.maximum(-6,z)

def _patch(label,x,y,z,mat):
    rows,columns=x.shape
    pts=np.stack((x,y,z),axis=-1).reshape((-1,3)).astype('f')
    k=np.arange(rows*columns,dtype='i').reshape(rows,columns)[:-1,:-1].ravel()
    indices=np.stack([k,k+1,k+1+columns,k+columns],axis=-1).astype('i')
    mesh=bpy.data.meshes.new(label)
    mesh.vertices.add(len(pts))
    mesh.vertices.foreach_set('co',pts.ravel())
    mesh.loops.add(indices.size)
    mesh.loops.foreach_set('vertex_index',indices.ravel())
    mesh.polygons.add(len(indices))
    mesh.polygons.foreach_set('loop_start',np.arange(0,indices.size,4,dtype='i'))
    mesh.polygons.foreach_set('use_smooth',np.ones(len(indices),dtype=bool))
    mesh.update()
    mesh.materials.append(mat)
    return t.place(label,mesh,(0,0,0))

def _leaf_cloud(proto, col, rng, detail, border=False):
    """A small broadleaf tree or pine. Clustered crowns and outer leaf fans."""
    verts=[];faces=[];ids=[]
    rnd=rng.uniform
    needle=proto%4==0
    fold=bpy.context.scene.get('willow_landing',False)
    h=rnd(4.65,7.7) if not needle else rnd(7.3,10.6)
    lean=rnd(-.065,.065)
    def stem(a,b,r):
        ring=4 if detail==0 else 6
        i=len(verts)
        for p,w in ((a,r),(b,.4*r)):
            for j in range(ring):
                angle=tau*j/ring
                verts.append((p[0]+w*cos(angle),p[1]+w*sin(angle),p[2]))
        for j in range(ring):
            k=(j+1)%ring
            faces.append((i+j,i+k,i+k+ring,i+j+ring))
            ids.append(0)
    def cluster(x,y,z,r,w,level):
        ry=r*rnd(.69,1.24)
        nlat=4+detail
        nlon=6+2*detail
        start=len(verts)
        for a in range(nlat+1):
            v=(a/nlat-.5)*pi
            for b in range(nlon):
                ang=(b+.24*(a%2)+rnd(-.18,.18))*tau/nlon
                radius=cos(v)*rnd(.72,1.18)
                p=(x+cos(ang)*radius*r,y+sin(ang)*radius*ry,z+(sin(v)+rnd(-.13,.13))*w)
                verts.append(p)
                if a:
                    i=start+a*nlon+b
                    j=start+a*nlon+(b+1)%nlon
                    faces.append((i-nlon,j-nlon,j,i))
                    ids.append(max(1,min(5,2+level+int(a/nlat*1.8)+rng.choice([-1,0,0,1]))))
        # Irregular sprays reach past the core of the crown. Each contains
        # interleaved upward and downward leaf planes to avoid billboard edges.
        for k in range(37 if border else 71 if detail else 8):
            ang=k*2.399963
            th=rnd(-.66,1.54)
            vz=sin(th)
            dx=cos(ang)*cos(th);dy=sin(ang)*cos(th)
            p=Vector((x+dx*r,y+dy*ry,z+vz*w))
            v=Vector((dx,dy,vz))*(r*rnd(.18,.43))
            d=Vector((-sin(ang),cos(ang),rnd(-.48,.46)))*rnd(.095,.221)*r
            k=len(verts)
            rise=r*rnd(.06,.235)
            if fold:
                # Same vertex order and random draws. Curl the fan around the
                # crown so the outer tips stop catching light like pyramids.
                tilt=sin(ang*3.13+th*.71)
                up=v.cross(d).normalized()
                tip=p+v*(.219+.117*tilt)+d*.126-up*(.194*r)
                ridge=p+up*(rise*.107)+v*.456-d*.124
                verts.extend((p-v*.557+up*(.182*r),p+d*.961+v*.052,
                              tip,p-d*(1.01+.18*tilt)+v*.12,ridge))
            else:
                verts.extend([p-v,p+d,p+v*.85,p-d,p+Vector((0.,0.,rise))])
            faces.extend([(k,k+4,k+1),(k+1,k+4,k+2),(k+2,k+4,k+3),(k+3,k+4,k)])
            m=max(1,min(5,3+level+int(vz*1.6)+rng.choice([-1,0,0,1])))
            ids.extend([m,m,min(m+1,5),m])
    stem((0,0,-1.15),(h*lean,0,h*.86),.145)
    count=14 if border else 19 if detail else 11
    for j in range(count):
        a=j*2.39996+rnd(-.35,.35)
        t0=j/(count-1)
        z=h*(.39+.565*t0+rnd(-.089,.05))
        size=(1.-t0)**.68 if needle else (1.-t0**3)**.62
        r=rnd(.139,.306)*h*size*(.81 if needle else 1.23)
        x,y=z*lean+r*cos(a),r*sin(a)
        width=h*rnd(.115,.198)*(1.06-.39*t0 if needle else 1.06)
        stem((z*.7*lean,0,z*.7),(x,y,z),.049)
        cluster(x,y,z,width,width*(.78 if not needle else .67),int(t0*1.83))
    m=t.mesh('远林 • 树冠',verts,faces,col,True,ids)
    bpy.context.scene.collection.objects.unlink(m)
    return m

def _scatter(prototype,locations,rng,short=False,edge=None):
    if not len(locations):return
    # Generate all orientations before choosing the tree density. This
    # keeps every other ridge stable if the detail boundary shifts.
    attrs={}
    for label in ['转向','树径']:
        if label=='转向':
            arr=[(rng.uniform(-.09,.09),rng.uniform(-.09,.09),rng.random()*tau) for _ in locations]
        else:
            arr=[]
            for x,y,z in locations:
                s=rng.uniform(.65,1.42)*(.61 if short else 1.)
                if not short:s*=1.+.62*min(1,max(0,(abs(y-100)+abs(x)-135)/278.))
                arr.append((s,s,s*rng.uniform(.74,1.19)))
        attrs[label]=np.asarray(arr,'f')
    loc=np.asarray(locations,'f')
    if edge is None:
        _group(prototype,loc,attrs)
        return
    x,y,_=loc.T
    visible=(((x-71)/18.)**2+((y-191)/37.)**2<1.)
    for tree,mask in ((prototype,~visible),(edge,visible)):
        if mask.any():_group(tree,loc[mask],{k:v[mask] for k,v in attrs.items()})

def _group(prototype,locations,attrs):
    mesh=bpy.data.meshes.new('林下根点')
    mesh.from_pydata(locations.tolist(),[],[])
    mesh.update()
    root=t.place('山林 • '+prototype.name,mesh,(0,0,0))
    for label,arr in attrs.items():
        attr=mesh.attributes.new(label,'FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',arr.ravel())
    graph=bpy.data.node_groups.new('山林 • 依坡就势','GeometryNodeTree')
    graph.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    graph.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    root.modifiers.new('林地','NODES').node_group=graph
    def node(n,x,y):
        a=graph.nodes.new(n)
        a.location=x,y
        return a
    link=graph.links.new
    pts=node('NodeGroupInput',-340,300)
    inst=node('GeometryNodeInstanceOnPoints',0,300)
    src=node('GeometryNodeObjectInfo',-340,176)
    src.inputs['Object'].default_value=prototype
    src.inputs['As Instance'].default_value=True
    link(src.outputs['Geometry'],inst.inputs['Instance'])
    link(pts.outputs['Geometry'],inst.inputs['Points'])
    for i,(key,port) in enumerate([('树径','Scale'),('转向','Rotation')]):
        attr=node('GeometryNodeInputNamedAttribute',-340,-112-170*i)
        attr.data_type='FLOAT_VECTOR'
        attr.inputs['Name'].default_value=key
        link(attr.outputs['Attribute'],inst.inputs[port])
    out=node('NodeGroupOutput',320,300)
    link(inst.outputs[0],out.inputs['Geometry'])

def _fringe():
    # Drift across the boundary between the farm and the distant canopy,
    # leaving the lane and the crowns of the ridges visible.
    gen=np.random.default_rng(4403)
    out=[]
    for x0,x1,y0,y1 in [(44,68,184,210),(65,88,148,183)]:
        x,y=np.meshgrid(np.arange(x0,x1,2.18),np.arange(y0,y1,2.18))
        x+=gen.uniform(-.97,.97,x.shape)
        y+=gen.uniform(-.97,.97,y.shape)
        z=ground(x,y)
        on=(z>.45)&(gen.random(z.shape)<.756+.33*_noise(.167*x,.13*y,31))
        out.extend(np.column_stack((x[on],y[on],z[on]-.27)).tolist())
    for cx,cy,n in [(-27,169,11),(-9,174,8),(7,178,9),(-17,183,7)]:
        for _ in range(n):
            x,y=gen.normal((cx,cy),(3.3,2.58))
            if abs(x)>3.82:
                out.append((x,y,-.195))
    return out

def woods(positions,near=False):
    rng=Random(6411+near)
    under=_fringe() if near and bpy.context.scene.get('willow_landing') else []
    fold=bpy.context.scene.get('willow_landing')
    if under:
        # Short trees on the steep east gully obscure a pale strip of
        # exposed soil but retain the saddle above it.
        band=[(74.90,156.50),(74.08,158.96),(74.88,160.74),(73.86,162.17),
              (74.58,163.61),(73.25,164.85),(74.90,165.47),(73.85,166.61),
              (75.12,167.93),(74.20,169.53)]
        xs,ys=np.asarray(band).T
        add=np.column_stack((xs,ys,ground(xs,ys)-.27)).tolist()
    palettes=[(.049,.123,.043),(.086,.155,.039),(.065,.126,.077),(.134,.18,.045),(.043,.097,.046),(.11,.168,.071)]
    trunk=t.material('山林 • 皮',(.071,.042,.024))
    for j,c in enumerate(palettes):
        leaves=[t.material('山林 • 叶簇',tuple(v*s for v in c),.93) for s in [.26,.49,.73,.94,1.27]]
        obj=_leaf_cloud(j,[trunk]+leaves,rng,int(near))
        edge=_leaf_cloud(j,[trunk]+leaves,Random(1481+j),1,True) if fold and not near else None
        _scatter(obj,positions[j::len(palettes)],rng,near,edge)
        if under:
            _scatter(obj,under[j::len(palettes)],Random(3272+j),True)
            _scatter(obj,add[j::len(palettes)],Random(4771+j),True)

def hills():
    def side(rate):
        return np.r_[np.linspace(0,102,126,endpoint=False),np.linspace(102,240,85,endpoint=False),
                     np.linspace(240,466,92,endpoint=False),np.linspace(466,920,83)]*rate
    sx,sy=side(1.),side(1.21)
    x,y=np.meshgrid(np.r_[-sx[:0:-1],sx],np.r_[-sy[:0:-1],sy]+61)
    elevation=ground(x,y)
    _patch('武陵 • 低丘与重峦',x,y,elevation,t.hill_mat())
    gen=np.random.default_rng(2219)
    sites=[]
    # Near crowns are denser and more detailed, while foreshortening lets
    # distant slopes use wider spacing. The two rings overlap without a seam.
    for inner,outer,step in [(0,125,3.48),(125,242,4.62),(242,399,6.68)]:
        wx,wy=np.meshgrid(np.arange(-outer,outer,step),np.arange(-outer,outer,step))
        wx+=gen.uniform(0,step,wx.shape)
        wy+=gen.uniform(0,step,wy.shape)
        ring=np.hypot(wx,wy)
        wy+=107
        z=ground(wx,wy)
        mask=(ring>inner)&(ring<outer)&(z>-.74)&(gen.random(z.shape)>.09)
        mask&=((wy>64)|(wy<39)|(abs(wx)>47))&((wy>72)|(abs(wx)>23)|(wy<42))
        mask&=(wx> -88)|(wy<80)|(wy>161)|(wx< -188)
        mask&=((wy>204)|(wy<58)|(abs(wx)>60))&((wy>41)|(abs(wx)>21))
        mask&=(wy> -143)
        pts=np.column_stack((wx[mask],wy[mask],z[mask]-.23))
        sites.extend(pts.tolist())
    woods(sites)

def _cape(x,v):
    # Over the entire 22 m walk the cap sits above the navigable tube.
    pattern=t.fb(x*.044,v*1.84,3.)
    little=t.fb(x*.17,v*4.,19.)
    split=max(0.,1.-abs(x+1.7)/14.)
    h=10.6-4.31*split+3.14*cos(.216*x-2.)+4.64*pattern+1.73*little
    low=3.68+3.8*v
    y=42.3+v*23.64+.386*little+.875*pattern
    return x,y,low+max(2.6,h)*max(.0,sin(v*pi))**.61+.49*little+.41*pattern

def passage(shell,stone,fine=False):
    """Weathered lips of the same passage, including a continuous ridge above."""
    dark=t.soil('cliff_side',4.1,(.81,.997,.884),.63)
    cap=t.soil('forest_leaves_02',3.2,(.62,.78,.50),.4)
    t.grid('山梁 • 分水岭',316,95,lambda u,v:_cape(128*(u-.5),v),cap)
    for out in (False,True):
        facing=1 if out else -1
        def wall(x,z):
            _,upper,h=_cape(x,int(out))
            v=max(0.,min(1.,z/h))
            natural=t.fb(x*.22,z*.61,1.2)+.46*t.fb(x*.64,z*1.61,16.)+.13*t.fb(x*2.74,z*3.16,33.)
            bank=(1.-v)*(2.7+2.18*t.fb(x*.212,z*.13,39.))
            y=upper+facing*(bank+natural)*min(1.,(1-v)*3.2)
            return x,y,z
        def lip(u,v):
            start=Vector(shell(u,float(out)))
            a=tau*u
            end=Vector(wall(t.rim(start.y)+7.32*cos(a),t.path_z(start.y)+1.1+6.34*sin(a)))
            q=start.lerp(end,v)
            d=sin(pi*v)**.44
            shift=t.fb(q.x*1.13,q.z*1.35,6.5)+.55*t.fb(q.x*2.7,q.z*2.5,11.)
            q.x+=d*(.19*shift+.23*sin(q.z*2.14))
            q.y+=d*facing*(.27+.58*shift)
            q.z+=d*.17*shift
            return q
        t.grid('天光 • 洞缘',164 if fine else 82,78 if fine else 45,lip,stone)
        for side in (-1,1):
            def face(u,v):
                x=side*(3.35+60.65*u)
                h=_cape(x,int(out))[2]
                return wall(x,-1.7+(1.7+h)*v)
            t.grid('岩隙 • 石壁',220,40,face,dark)
        # Join the portal rim and crown above the eye-line.
        def brow(u,v):
            x=(u-.5)*8.3
            h=_cape(x,int(out))[2]
            fracture=.65+.492*t.fb(x*1.34,v*.74,1.29)
            if fine:
                fracture+=.068*t.fb(x*4.81,v*2.43,2.17)+.024*t.fb(x*10.16,v*3.43,4.43)
            return wall(x,h-(1-v)*fracture)
        t.grid('泉脉 • 眉石',218 if fine else 46,23 if fine else 9,brow,stone)

def escarpment(orchard):
    rng=Random(6742); uniform=rng.uniform
    points=[]
    for i in range(725):
        x=uniform(-51.,51.)
        v=uniform(.027,.996)
        X,y,z=_cape(x,v)
        points.append((X,y,z-.27))
    for side in [-1,1]:
        for i in range(380):
            y=uniform(-119,43)
            x=t.creek(y)+side*uniform(15.4,32.1)
            if abs(x-t.creek(y))<t.width(y)+10.:continue
            points.append((x,y,t.shore(x,y)-.22))
    woods(points,True)
    # Root mats respond to gravity, even on the vertical entrance.
    for end in [0,1]:
        for i in range(18):
            x=uniform(-6,6)
            a=-1 if not end else 1
            y=_cape(x,end)[1]+a*uniform(.03,.64)
            z=_cape(x,end)[2]+uniform(-.46,.18)
            for k in range(3):
                t.scan(rng.choice(('shrub_03','fern_02')),(x+uniform(-.31,.31),y,z),uniform(1.2,2.64))

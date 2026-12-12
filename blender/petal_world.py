"""绮春 • Softly modelled companion edition, on the original 248 second timeline.

All changes are opt-in in a fresh Blender process. Hills, rocks, wildflowers,
the cast and the orchard are real meshes. The two editions share blocking.
"""
import bpy
import numpy as np
from math import cos,sin,tau,pi,sqrt
from mathutils import Vector as V
from random import Random
import landscape
import terrain
import re

# A rolling rim of separate broad mounds. The points used to root the forest
# are sampled from this function too, including the slopes behind the creek.
def hills(x,y):
    valley=np.hypot(x*1.045,(y-130)*.97)-78
    river=np.maximum.reduce([abs(x-3*np.sin(y*.083))-24.,y-47.,-y-132.])
    d=np.minimum(valley,river)
    q=landscape._noise
    roll=q(.009*x,.008*y,1)
    soft=q(.014*x,.012*y,39)
    near=9.+5.7*np.sin(.053*x+.039*y+1.4*roll)+4.6*roll
    z=near*np.exp(-((d-31.+13*soft)/33.)**2)
    for t,h,w,a in ((101,29,45,.018),(204,53,58,.0165),(376,98,92,.0107),(660,159,155,.008)):
        u=np.cos(a*x*2.17+soft)*.52+np.sin(a*y*2.43-roll)*.48
        top=h*(.78+.34*u+.27*soft+.086*np.sin((x+y)*a*4.))
        z+=top*np.exp(-((d-t+roll*w*.68)/w)**2)
    z=-3.+landscape._blend((d+7.+4.*soft)/31.)*(6.+z)
    town=np.maximum(abs(x+137)-36,abs(y-120)-26)
    return np.maximum(-6.,np.minimum(z,np.maximum(.68*town,-5.)))


def color(rgb):
    v=np.array(list(bytes.fromhex(rgb)))/255.
    return tuple(np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4).tolist())


def smoothmat(label,tone,r=.65):
    name='绮春 · '+label
    return bpy.data.materials.get(name) or terrain.material(name,color(tone),r)


# A small loft builder for irregular, rounded volumes. It welds the longitude
# seam and caps both poles. Materials can be changed at each latitude.
class Sculpture:
    def __init__(self):
        self.v=[];self.f=[];self.ids=[];self.materials=[]

    def loft(self,material,fn,steps=13,rings=7):
        if material not in self.materials:self.materials.append(material)
        k=len(self.v)
        start=len(self.f)
        self.v.append(fn(-pi*.5,0))
        for j in range(1,rings):
            h=(j/rings-.5)*pi
            for i in range(steps):
                self.v.append(fn(h,tau*i/steps))
        end=len(self.v)
        self.v.append(fn(pi*.5,0))
        for i in range(steps):
            nxt=(i+1)%steps
            self.f.append((k,k+1+nxt,k+1+i))
            for j in range(rings-2):
                a=k+1+j*steps+i
                b=k+1+j*steps+nxt
                self.f.append((a,b,b+steps,a+steps))
            self.f.append((end-steps+i,end-steps+nxt,end))
        self.ids.extend([self.materials.index(material)]*(len(self.f)-start))

    def leaf(self,material,a,b,width,thickness,normal=(0,0,1),curve=0.,n=7,m=5):
        a,b=V(a),V(b)
        v=(b-a).normalized()
        u=V(normal).cross(v).normalized()
        if u.length<.1:u=v.orthogonal().normalized()
        h=v.cross(u).normalized()
        def patch(t,r):
            s=(1+sin(t))*.5
            return a.lerp(b,s)+(u*(cos(r)*width*(.68+.42*s))
                +h*(sin(r)*thickness+curve*cos(t)))*cos(t)
        self.loft(material,patch,n,m)

    def build(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.v,[],self.f)
        for mat in self.materials:mesh.materials.append(mat)
        mesh.polygons.foreach_set('use_smooth',np.ones(len(self.f),dtype=bool))
        mesh.polygons.foreach_set('material_index',np.array(self.ids,dtype='i'))
        mesh.update()
        return mesh


def stone(key,center,ext,seed):
    # Slope the flanks rather than using a perfect ellipsoid. Two broad
    # worn facets meet near the crown and flow down to a flat wet foot.
    rng=Random(seed)
    tint=rng.choice(['C68659','CB977A','9C8476','E0B071','AB7771','858C8D','B8967F'])
    body=smoothmat('旧石 · '+tint,tint,.58)
    cover=smoothmat('石上 · 青苔','A7BB51' if seed%3 else '87BB67')
    x,y,z=center
    w,d,h=ext
    lean=rng.uniform(-.19,.24)
    shift=rng.uniform(-.14,.16)
    def surface(t,a):
        u=cos(t)**.83 if abs(t)<pi*.5 else 0.
        v=sin(t)
        radius=u*(.952+.039*sin(3*a+seed*.05+v)+.031*sin(4*a-.6+2*v)-.152*v)
        return x+w*(radius*cos(a)+lean*v),y+d*(radius*sin(a)+shift*v),z+h*(v+.075*u*cos(2.*a+.4)+.078*u*sin(a))
    s=Sculpture()
    s.loft(body,surface,23,14)
    if key.startswith('rock_moss') and seed%4:
        def mantle(t,a):
            edge=.56+.21*sin(3*a+seed)+.125*sin(4*a+.9)
            h0=edge+(pi*.5-edge)*(1.+sin(t))*.5
            p=V(surface(h0,a))
            v=V(((p.x-x)/w,(p.y-y)/d,(p.z-z)/h)).normalized()
            return p+v*(min(w,d,h)*(.016+.04*sin(h0)**2))
        # A rounded cap ends below the rim inside the stone.
        def cap(t,a):
            if t<-.69:
                return V(center).lerp(mantle(-pi*.5,a),max(0.,(t+pi*.5)/(.5*pi-.69))**.58)
            return mantle((t+.69)*pi/(.5*pi+.69)-.5*pi,a)
        s.loft(cover,cap,22,12)
    return s.build('溪畔 · 磨圆的石头')


def undergrowth(key,center,ext,seed):
    rng=Random(seed)
    plant=Sculpture()
    tones=('2E9572','94C552','3DA660','C0D956','468C67','5DA74D')
    leaves=[smoothmat('春草 · 叶 '+c,c) for c in tones]
    w,d,h=ext
    radius=min(.52,(w+d)*.43)
    top=min(.84,max(.65*radius,1.73*h))
    base=V((0,0,-.016))
    for i in range(13):
        t=i/13
        a=2.39996*i+seed
        outward=V((cos(a),sin(a),0))
        side=radius*(.16+.99*t)*rng.uniform(.7,1.11)
        tip=outward*side+V((0,0,top*(1.-.73*t)*rng.uniform(.81,1.09)))
        plant.leaf(rng.choice(leaves[1:5] if i<6 else leaves),base+outward*side*.06,tip,
                   radius*rng.uniform(.13,.27),radius*.058,curve=side*rng.uniform(.09,.28))
    if seed%5!=1:
        flowers=('FF7C49','FFF2D0','FDC338','FFE8DC')
        butter=smoothmat('花粉','FFB02F',.49)
        for j in range(2+seed%3):
            a=2.5*j+seed*.4
            u=V((cos(a),sin(a),0));v=V((-sin(a),cos(a),0))
            c=radius*u*rng.uniform(.25,.78)+V((0,0,top*rng.uniform(.78,1.29)))
            r=min(.052,max(.016,.142*radius))
            head=(u*.7+V((0,0,1))).normalized()
            plant.leaf(leaves[0],base,c,r*.092,r*.092,curve=r*.51,m=6)
            tone=flowers[(seed+j)%4]
            petal=smoothmat('花冠 '+tone,tone)
            for k in range(5):
                u0=cos(tau*k/5)*v+sin(tau*k/5)*head.cross(v)
                plant.leaf(petal,c-u0*(.02*r),c+u0*r+head*(.23*r),.371*r,.142*r,head,-.049*r,n=7,m=5)
            plant.leaf(butter,c-.12*r*head,c+.282*r*head,r*.318,r*.29,v)
    return plant.build('岸草 · 春荑')


def rocks_and_shrubs():
    # Preserve every support transform, including those along the cave.
    # Mesh bounds are taken from source geometry in object units.
    new={}
    for ob in list(bpy.data.objects):
        if ob.type!='MESH' or not ob.data.materials:continue
        if not ob.data.materials[0]:continue
        label=ob.data.materials[0].name
        rock=label.startswith(('rock_','stone_'))
        if not (rock or label.startswith(('fern_','shrub_'))):continue
        data=ob.data
        if data not in new:
            v=np.empty((len(data.vertices),3),dtype=np.float32)
            data.vertices.foreach_get('co',v.ravel())
            a,b=v.min(axis=0),v.max(axis=0)
            new[data]=(stone if rock else undergrowth)(label,(a+b)/2,(b-a)/2,191+len(new)*29)
        ob.data=new[data]


# sRGB swatches. Keep the robe's turnover, collar and trim distinct at a distance.
dress={
 '武陵渔人':('17747C','1C414F','F9D887'), '乡人':('628AA3','345D73','F5DEAD'),
 '乡人1':('CC7749','9B4337','FFF3D9'), '乡人2':('347A9B','225565','FCE4AD'),
 '垂髫':('E9643E','A93E32','FFE88A'), '垂髫1':('54C4B3','296772','FFE895'),
 '垂髫2':('ED9A33','BE562D','FFE8B3'), '村妇':('E37468','AD4741','FFEEB7'),
 '村妇1':('4DAEA4','216972','FFE3AA'), '村妇2':('BB6380','834748','FFF2CC'),
 '村老':('CAB286','687562','FFEDC5'), '访客':('5E8098','3C5D60','F7DAB8'),
 '郡吏':('994350','542D45','FBC679'), '随行小吏':('AA5534','614342','FFE49A')
}
ware={'白灰':'FFEDC5','旧石':'B09079','黄泥':'E8AF6B','土坯':'EAC687','陈草':'D88A45',
 '木胎':'BC6540','梁木':'955134','朽木':'9E5C42','旧竹':'AC6839','杉皮':'AE6344',
 '芦秆':'DE9854','箍绳':'E7A85E','麻布':'FBE2BE','青瓷':'3EAFA8','釉下纹':'1C777C',
 '陶釉':'DA6B3C','冬葵':'68B640','谷粒':'F8C641','绢帛':'D5EAC9','灯纱':'FFE487',
 '酱汁':'6D2A20','酒':'EC8F22','铁':'524D67','浅青釉':'9AD8C5','墨':'363947',
 '朱漆':'D1392E','黑灰':'514345','漆':'813F32','瓦当':'7D4833','黑陶':'4A4352',
 '稻草':'FDA848','火泥':'DD8852','榆木':'C27843','苔石':'927773','茶':'CE702F',
 '砂石':'C2937C','灰瓦':'D0693F','青瓦':'BE5331','内墙':'E8B683','靛蓝':'276D77',
 '熟铜':'BA7032','陶土':'BD6739','鸡皮':'E47727','切肉':'F8AF79','熟肉':'AF552E',
 '鸡皮焦边':'B5471F','姜丝':'FFDB5A','黍饭':'FFF2D3','葱叶':'87C34F','青梅':'92B948'}
earth={'mossy_rock':'547366','cliff_side':'729C82','forest_ground_04':'98C45A',
 'forest_leaves_02':'6BAB64','dry_river_pebbles':'CC9055','brown_mud_leaves_01':'AE6031',
 'ganges_river_pebbles':'DFB371','lichen_rock':'958377','泥灰':'F5C676','行迹':'F5C37E','田埂':'9FBE56'}
accents={'静水':'409AA4','缁带':'BB4431','木簪':'BD6C35','靛染':'215467','行縢':'DFBB85',
 '鞋底':'4A3838','素绢':'FFF4D4','竹篙':'CC773E','竹节':'995938','席缘':'C26744'}


def recolor(material):
    if not material.use_nodes or material.name.startswith('绮春'):return
    bs=material.node_tree.nodes.get('Principled BSDF')
    if bs is None:return
    name=re.sub(r'\.\d+$','',material.name)
    label=name.split('·')[-1].strip()
    tone=None
    if name.startswith('土石'):
        tone=earth.get(name.split('•')[-1].strip())
    elif name.startswith('远岫'):tone='47A7A4'
    elif name.startswith('武陵'):
        if label in dress and any(tag in name for tag in ['衣','领']):
            idx=2 if '领' in name else 1 if '襟' in name else 0
            tone=dress[label][idx]
        elif '掌心' in name:tone='F6B083'
        elif '杉木' in name:
            swatches=('8B4739','924733','884536','B95331','AC5C40') if '浸水' in name else ('BE6534','E09843','A54D34','C16A39','D47D3B')
            tone=swatches[int(name[-1])%5 if name[-1].isdigit() else 0]
        elif '稻草' in name or '陈草' in name:
            tone=('F9C36D','E19C46','F9B549','D78328')[int(name[-1])%4] if name[-1].isdigit() else 'F9B549'
        else:tone=accents.get(label)
    elif name.startswith('桃源·'):tone=ware.get(label)
    elif name.startswith('山木') or name.startswith('dead_tree') or name.startswith('root_cluster'):tone='8D523F'
    elif name.startswith(('竹','禾苗','春草')):
        c=bs.inputs[0].default_value
        if c[0]>c[1]*1.28 and c[0]>.43:tone='FFB922'
        else:
            ix=min(5,max(0,round((c[1]-.06)*12)))
            tone=('297C5D','629E4D','7DB547','A2CC48','B7D64F','DEDB60')[ix]
            if name.startswith('竹'):tone=('227669','448C59','71BA56','8DC856','A6C44F','DEDD6B')[ix]
    if not tone:return
    for attr in ['Base Color','Normal','Roughness','Metallic']:
        for link in list(bs.inputs[attr].links):material.node_tree.links.remove(link)
    rgb=color(tone)
    material.diffuse_color=(*rgb,1.)
    bs.inputs[0].default_value=(*rgb,1.)
    bs.inputs['Roughness'].default_value=.31 if any(z in name for z in ['青瓷','铜','釉','漆']) else .64
    bs.inputs['Metallic'].default_value=.48 if '铜' in name else 0.


def install():
    landscape.ground=hills
    import petal_garden
    petal_garden.install()
    import petal_cast,petal_homes,petal_creatures,petal_pets
    petal_cast.install()
    petal_homes.install()
    petal_creatures.install()
    petal_pets.install()


def finish(scene):
    rocks_and_shrubs()
    for mat in list(bpy.data.materials):recolor(mat)
    scene.name='桃花源记 • 绮春'
    scene['petal_style']=True
    scene.world.color=(.43,.61,.72)
    for mark in scene.timeline_markers:
        cam=mark.camera
        if not cam:continue
        data=cam.data
        # Reserve strong subject separation for the bird, faces and flowers.
        # Keep the reveal of fields and skyline legible.
        aperture=data.dof.aperture_fstop
        if mark.name.endswith(('忆先世','甚异之','叹惋','问讯','具答之','黄发垂髫')):
            aperture=max(1.46,aperture*.61)
        elif mark.name.endswith(('桃蕊','余韵','枝头黄腹山雀','泽蛙','促织')):
            aperture=max(2.64,aperture*.71)
        elif mark.name.endswith(('逢林','捕鱼','桃源全景','豁然开朗','四山环抱')):
            aperture=aperture*.69
        else:aperture=max(1.68,aperture*.78)
        data.dof.aperture_fstop=aperture
    # Discard only the unreferenced source meshes generated in this process.
    for mesh in list(bpy.data.meshes):
        if mesh.users==0:bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        if mat.users==0:bpy.data.materials.remove(mat)
    bpy.context.view_layer.update()

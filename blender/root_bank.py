"""桑竹 · The small wet bank holding the eastern pond tree.

This is a separate mud shelf along the field edge. The tree, the songbird's
perch and the rice planting remain in their original world coordinates.
"""
from math import cos, exp, hypot, sin, tau
from random import Random

import bpy
from mathutils import Vector as V

import basin
import ford
import islet_grove as grove
from hamlet import Part

TREE_X,TREE_Y=-14.,97.
LABEL='东岸 · '


def _edge(y):
    # West edge of basin.fields()'s first bed on the left of the lane.
    return basin.lane(y)-13.61


def _slope(x,y):
    d=_edge(y)-x
    v=y-TREE_Y
    u=d-.559+.091*v
    r=hypot(u/.977,(v+.054*cos(5.32*d))/1.386)
    r+=.042*sin(5.21*v+1.54*d)-.031*cos(11.2*d-4.85*v)
    shelf=.057+.078*exp(-7.1*d*d)+.012*cos(6.97*d+2.*v)+.019*sin(7.6*v-.75*d)
    shelf-=.253*ford._smooth((r-.542)/.566)+1.08*ford._smooth((r-1.028)/.476)
    # A narrow strip of soft earth joins the shelf to the sloping bund.
    lip=.198+.027*cos(5.38*v)-.69*d-.57*d*d
    lip-=1.44*ford._smooth((abs(v)-1.61)/.865)
    return max(shelf,lip)+.006*sin(24.*x-12.*y)


def _ground():
    soil=Part(144)
    width=27
    for j in range(65):
        y=TREE_Y-2.5+5.*j/64
        edge=_edge(y)
        for i in range(width):
            x=edge-2.217*(1.-i/(width-1.))
            z=_slope(x,y)
            n=soil.loop([(x,y,z)])[0]
            ford._watermark(soil,n,.852+.131*cos(x*4.57+y*3.3)+.083*sin(y*7.6))
            if i and j:
                name='苔石·浅滩' if z<-.102 else '苔石·土岸'
                soil.face((n-width-1,n-width,n,n-1),name,smooth=True)
    return ford._mesh(soil,LABEL+'湿土',False)


def _ledge():
    stones=Part(48711)
    wet='苔石·水际'
    # Ford's boulders keep a no-rock lane beside the island. Model this
    # separate bank relative to its tree, then place the whole patch.
    def rock(x,y,*args):
        ford._boulder(stones,x-TREE_X,y-TREE_Y,*args)
    for spec in ((-14.471,96.091,-.26,.373,.255,.419,-.625,wet),
                 (-14.761,96.211,-.264,.216,.223,.344,.57,wet),
                 (-14.818,97.454,-.302,.271,.392,.464,.974,wet),
                 (-14.673,97.675,-.271,.272,.236,.471,-.474,wet),
                 (-14.37,98.048,-.257,.218,.165,.318,.087,wet),
                 (-13.64,95.763,-.306,.254,.191,.361,-.139,wet),
                 (-14.628,95.926,-.292,.283,.147,.31,-.217,wet)):
        rock(*spec)
    rand=stones.rand.uniform
    for x,y in ((-14.448,96.045),(-14.972,96.87),(-14.72,97.563),
                (-14.116,98.412),(-13.794,95.73)):
        for j in range(7):
            a=rand(0.,tau)
            u=x+rand(.096,.368)*cos(a)
            v=y+rand(.146,.359)*sin(a)
            z=_slope(u,v)
            if z<ford.WATER-.081:continue
            r=rand(.054,.183)
            rock(u,v,z-r*.763,r,r*.722,r*1.284,a,wet)
    stones.verts=[(x+TREE_X,y+TREE_Y,z) for x,y,z in stones.verts]
    return ford._mesh(stones,LABEL+'浅滩石',False)


def _sedge(shore):
    from mathutils.bvhtree import BVHTree
    mesh=shore.data
    bvh=BVHTree.FromPolygons([v.co for v in mesh.vertices],[f.vertices[:] for f in mesh.polygons])
    rng=Random(6041)
    rand=rng.uniform
    # Each tuft rotates around its own roots so the wind never pries an
    # entire strip of plants off the edge of the bank.
    for j,(d,v,h) in enumerate(((.119,-1.854,.193),(.272,-1.529,.393),
            (.49,-1.018,.272),(.775,-.699,.337),(1.31,-.399,.526),
            (1.025,.718,.312),(.396,1.117,.446),(.19,1.843,.279))):
        y=TREE_Y+v
        x=_edge(y)-d
        patch=grove._Brush()
        seeds=[]
        for k in range(38):
            a=rand(0.,tau)
            r=rand(.0,.271)
            u,w=x+cos(a)*r,y+sin(a)*r*1.37
            z=_slope(u,w)
            if u>_edge(w)-.094 or z<ford.WATER-.027 or hypot(u-TREE_X,w-TREE_Y)<.46:continue
            p=V((u,w,z))
            hit=bvh.ray_cast(p+grove.Z,-grove.Z)[0]
            if hit and hit.z>z+.02:continue
            p.z-=.061
            if not seeds:
                grove._tuft(patch,p,3.36,h*.935,h,rng,10)
            grove._grass(patch,rng,p,rand(.57,1.11)*h,rng.randint(6,11),k%4==0)
            seeds.append(p)
            if len(seeds)>=9:break
        if not seeds:continue
        if j in (2,3,6):
            for k in range(4):
                grove._frond(patch,rng,seeds[0],rand(2.35,5.291),rand(.233,.461))
        # Short wiry blades creep beyond the tall seed heads.
        for k in range(33):
            w=y+rand(-.332,.332)
            u=_edge(w)-rand(.047,.775)
            z=_slope(u,w)
            if z<ford.WATER+.017 or hypot(u-TREE_X,w-TREE_Y)<.447:continue
            p=V((u,w,z))
            hit=bvh.ray_cast(p+grove.Z,-grove.Z)[0]
            if hit and hit.z>z+.024:continue
            if (p-seeds[0]).length>.51:continue
            p.z-=.048
            grove._grass(patch,rng,p,rand(.122,.215),7)
        name='根隙莎草 '+str(j+1)
        obj=patch.finish(name,grove._paint('水草'),sum(seeds,V())/len(seeds),None,.071)
        obj.data.name=obj.name=LABEL+name
        yield obj


def build():
    if not bpy.context.scene.get('willow_landing'):return []
    soil=_ground()
    rocks=_ledge()
    return [soil,rocks,*_sedge(rocks)]

"""柳汀 · camera study and schools of fish around the landing in the real pond."""
from math import cos,sin,pi


def orbit(t):
    """Approach along a short arc on the south side. 36 mm gate."""
    from mathutils import Vector
    sweep=t+.12*t*(1.-t)*(2.*t-1.)
    angle=.13+.426*sweep
    pitch=.647-.055*sweep
    reach=37.76-.68*t
    aim=Vector((-26.205+.218*t,96.973+.064*t,2.227-.028*t))
    pos=aim+reach*Vector((sin(angle)*cos(pitch),-cos(angle)*cos(pitch),sin(pitch)))
    return pos,aim


def study():
    p,a=orbit(0.)
    q,b=orbit(1.)
    return tuple(p),tuple(q),tuple(a),tuple(b),72,1.18


def shoal(prototypes):
    """Below the eaves the littoral fish sweep past the edge of the rock.
    Each copy inherits the original tail, gill and fin animation.
    """
    import bpy, fish
    from mathutils import Vector
    out=[]
    source=[prototypes[i] for i in [0,1,3,2,4]]
    for j,(fs,x0,y0,z0,l,pace,phase) in enumerate((
        (3,-25.21,93.66,.129,.503,.361,1.12),
        (1,-25.55,94.04,.171,.361,.322,2.59),
        (3,-26.47,93.71,.205,.382,.371,1.51),
        (4,-27.15,94.24,.157,.4,.336,1.92),
        (0,-28.49,94.54,.191,.52,.347,.86),
        (2,-27.71,93.66,.19,.339,.327,2.16),
        (4,-24.14,93.44,.22,.296,.274,-1.29),
    )):
        ob=bpy.data.objects.new('汀前 · 银鳞',source[fs].data)
        bpy.context.scene.collection.objects.link(ob)
        ob.scale=(l,l,l*(1.07 if fs==3 else 1.))
        def flow(f):
            t=(f-2064)/24.
            u=(t if t<5. else 5.+2.89*sin(.346*(t-5.))) if t>=0 else t/(1.-t*.146)
            x=x0+pace*u+.052*sin(2.*t+phase)
            y=y0+.041*(x+25.9)**2+.121*sin(1.193*t+phase)-.353*(1.-cos(.346*max(0.,t-5.)))
            z=-.13-z0+.021*sin(1.29*t+phase)
            return Vector((x,y,z))
        def act(f):
            return fish._pose(flow,f,.092*sin(f*.44+phase),1.5)
        fish._key(ob,range(1480,5953,3),act)
        out.append(ob)
    return out

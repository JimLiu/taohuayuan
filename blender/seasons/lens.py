"""柳汀四时 · One unbroken, periodic 60 fps travelling shot.

The physical lens stays fixed. All changes in scale are movements of the
camera. The orbit speeds up over the narrower sides of the island.
"""
from math import sin, cos, tau
from mathutils import Vector
from seasons.weather import DURATION

LENS=72.
STOP=1.21

def camera_at(t):
    phi=tau*t/DURATION
    yaw=.127 + phi - .059*sin(2*phi) + .032*sin(phi)
    pitch=.433-.012*cos(phi)+.071*sin(phi)**2-.032*sin(2*phi)
    distance=34.43+.59*cos(phi-.92)+.52*sin(3*phi-.6)+4.18*sin(yaw-.12)**4
    focus=Vector((-26.15+.129*sin(phi),97.335-.171*cos(phi),1.974+.06*cos(phi)+.045*sin(phi)))
    axis=Vector((sin(yaw)*cos(pitch),-cos(yaw)*cos(pitch),sin(pitch)))
    return focus+distance*axis,focus

"""柳汀四时 · One continuous year on an interval of 38 seconds.

Frames are one-based. A wrap back to early spring leaves no jump at the seam.
"""
FPS=60
DURATION=38
FRAMES=FPS*DURATION
# Seconds, previous season, next season. Held phases leave time for individual
# movement (birds, fish, leaves, snow) to be legible between transitions.
TRANSITIONS=((5.65,10.42,0,1),(13.55,18.51,1,2),(21.39,26.61,2,3),(29.65,35.65,3,0))

def ramp(a,b,t):
    u=min(1.,max(0.,(t-a)/(b-a)))
    return u*u*(3.-2.*u)

def weights(t):
    w=[1.,0.,0.,0.]
    for a,b,before,after in TRANSITIONS:
        if t<a: break
        value=ramp(a,b,t)
        w[before]=1.-value
        w[after]=value
    return tuple(w)

def keytimes():
    stamps={0.,(FRAMES-1)/FPS}
    for a,b,*_ in TRANSITIONS:
        for j in range(17):
            stamps.add(round(FPS*(a+(b-a)*j/16))/FPS)
    return sorted(stamps)

KEYS=[(s,weights(s)) for s in keytimes()]

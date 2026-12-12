"""Solid, rounded distant crowns for the optional 绮春 edition.

This module is loaded by the web packer outside Blender. The real branch,
petal and blossom geometry is kept for closer views. Collapsing every tiny
connected component to a tetrahedron makes a spiky skyline; instead, fit
continuous forms to groups of neighbouring pads for the last LOD only.
"""
import numpy as np


def _sphere(n):
    """Three staggered rings. Follow the short diagonal across each band."""
    coords = [(0.,0.,-1.)]
    for j in range(3):
        z = (j-1)*.70710678
        a = (np.arange(n)+.5*(j%2))*(2.*np.pi/n)
        r = np.sqrt(1.-z*z)
        coords.extend(zip(r*np.cos(a),r*np.sin(a),np.full(n,z)))
    coords.append((0.,0.,1.))
    faces = []
    for i in range(n):
        a,b = i+1,(i+1)%n+1
        faces.extend(((0,b,a), (a,b,a+n), (b,b+n,a+n),
                      (a+n,b+n,b+n+n), (a+n,b+n+n,a+n+n),
                      (a+n+n,b+n+n,3*n+1)))
    return np.asarray(coords),np.asarray(faces)


def _shell(points, colors, sample, n, size, upright=False):
    """Fit anisotropic rounded shells, with locally painted shadow and sun."""
    unit,faces = _sphere(n)
    if upright:
        # Tilt the tessellation, not the whole crown, so the silhouettes
        # vary as the camera moves around the stand of trees.
        angle = .34
        cs,sn = np.cos(angle),np.sin(angle)
        unit = unit@np.array([[cs,0,sn],[0,1,0],[-sn,0,cs]])
    center = points.mean(0)
    basis = np.eye(3)
    if not upright:
        # Rotate into two principal axes of the source pads. The third axis
        # is reconstructed explicitly to give a right-handed surface.
        _,basis = np.linalg.eigh(np.cov(points.T))
        basis[:,2] = np.cross(basis[:,0],basis[:,1])
    p = (points-center)@basis
    low,high = p.min(0),p.max(0)
    shift = (high+low)*.5
    half = np.maximum((high-low)*.5,1e-5)
    # A broad shoulder can lean beyond its supporting ellipsoid. Preserve
    # part of that asymmetry without introducing little spikes.
    support = (unit@((p-shift)/half).T).max(1)
    radial = np.clip(1.+.42*(support-1.),.92,1.102)*size
    xyz = (unit*radial[:,None]*half+shift)@basis.T+center
    norm = (unit/half)@basis.T
    norm /= np.linalg.norm(norm,axis=1,keepdims=True)
    # Interpolate the actual base and tip pigments of the source. Adjacent
    # overlapping pads remain distinct even under flat ambient lighting.
    vertical = .5+.5*norm[:,2:3]
    c = colors.mean(0)
    top = colors[points[:,2]>=center[2]].mean(0)
    rgb = c+(top-c)*(vertical-.5)*3.
    v = np.empty(len(unit),dtype=sample.dtype)
    v[:] = sample
    v['pos'],v['normal'] = xyz,norm
    v['albedo'] = np.clip(rgb,0,1)
    v['uv'] = 0.
    return v[faces]


def _groups(pos,n):
    # Begin at the crown and cover the farthest remaining fork each time.
    # Lloyd relaxation keeps the horizontal span of asymmetric crowns.
    means = pos[[pos[:,2].argmax()]]
    for _ in range(1,n):
        dist = np.sum((pos[:,None]-means)**2,axis=2).min(1)
        means = np.vstack((means,pos[dist.argmax()]))
    for _ in range(5):
        group = np.sum((pos[:,None]-means)**2,axis=2).argmin(1)
        means = np.vstack([pos[group==j].mean(0) for j in np.unique(group)])
    return group


def _orchard(tris):
    # petal_garden._cloud produces 30 triangles in each polar fan. Use
    # complete pairs, leaving the decorative blossom and bud islands out.
    pos = tris['pos'][:,0]
    runs = np.r_[0,np.flatnonzero((pos[1:]!=pos[:-1]).any(1))+1,len(tris)]
    for sides,rows in [(30,15),(19,9)]:
        poles = runs[:-1][np.diff(runs)==sides]
        count = 2*sides*(rows-1)
        if len(poles)==84 and np.all(poles[1::2]-poles[::2]==count-sides):
            break
    else:return None
    samples = tris[poles[::2,None]+np.arange(count),1]
    group = _groups(samples['pos'].mean(1),9)
    out = []
    for j in np.unique(group):
        q = samples[group==j].reshape(-1)
        out.append(_shell(q['pos'],q['albedo'],q[0],8,1.037))
    result = np.concatenate(out)
    # The discarded blossoms and leaf tips were lighter than the base pad.
    # Return their small contribution to the average crown colour.
    c = result['albedo']
    pink = c[:,:,0].mean() > c[:,:,1].mean()
    c *= (1.042,1.088,1.064) if pink else (1.091,1.055,1.021)
    np.clip(c,0,1,out=c)
    return result


def _hill(tris):
    if len(tris) not in (130,178):
        return None
    # Each hillside tree is a single batch. Keep the original trunk base
    # and let it taper into the crown without exposing an open cut.
    base = tris[:5,2].copy()
    tip = tris[15,0].copy()
    tip['albedo'] = base['albedo'].mean(0)
    bole = np.stack((base,np.roll(base,-1),np.repeat(tip,5)),axis=1)
    canopy = tris[20:].reshape(-1)
    leaves = _shell(canopy['pos'],canopy['albedo'],canopy[0],6,1.039,True)
    return np.concatenate((bole,leaves))


def simplify(tris,name):
    """Return replacement far triangles only, or None for ordinary packing."""
    if name=='绮春 · 山林':
        return _hill(tris)
    if name=='绮春 · 透光花叶' and len(tris)>15000:
        return _orchard(tris)
    return None

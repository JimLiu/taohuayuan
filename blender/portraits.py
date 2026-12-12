"""Round the exposed forehead, temples and cheekbones before facial posing.

Called in cast.face after the brow hairs and wrinkles, before Parts.finish.
Existing vertex numbers are the contract with expressions.npz. Append only,
and bind the new samples just like the hairs so every renderer gets identical
positions without an evaluated subdivision modifier.
"""
import numpy as np
from mathutils.bvhtree import BVHTree


def _mask(v):
    """Feather the treatment away from the hairline, ears and mobile features."""
    def ramp(x):
        t = np.clip(x, 0., 1.)
        return t*t*(3.-2.*t)

    x, y, z = (v*1000.).T
    x = abs(x)
    forehead = ramp((z+93.)/9.) * ramp((-z-39.)/20.)
    temple = ramp((x-55.)/7.) * ramp((z+144.)/22.) * ramp((-z-49.)/20.)
    cheek = ramp((x-43.)/10.) * ramp((-z-125.)/15.) * ramp((z+170.)/16.)
    strength = np.maximum.reduce((forehead, temple, cheek))*ramp((-y-70.)/25.)
    return np.where(strength > .055, strength, 0.)


def _normals(v, quads):
    a, b, c, d = v[quads].transpose(1, 0, 2)
    cross = np.cross(c-a, d-b)
    n = np.zeros_like(v)
    np.add.at(n, quads, cross[:, None])
    return n/np.maximum(1.e-12, np.linalg.norm(n, axis=1)[:, None])


def _rounded(v, quads, edges, amount):
    """Damp sharp changes of curvature without sliding texture coordinates."""
    a, b = edges.T
    for _ in range(2):
        n = _normals(v, quads)
        d = v[b]-v[a]
        w = 1./np.maximum(.001, np.linalg.norm(d, axis=1))
        flow = np.zeros_like(v)
        np.add.at(flow, a, d*w[:, None])
        np.add.at(flow, b, -d*w[:, None])
        mass = np.bincount(edges.ravel(), weights=w.repeat(2), minlength=len(v))
        step = (flow*n).sum(1)/np.maximum(mass, 1.)
        v += n*(amount*np.clip(.49*step, -.00056, .00056))[:, None]

    # Midpoint of a cubic Hermite edge with tangents projected onto the
    # incident vertex tangent planes. Adjacent faces share this sample.
    n = _normals(v, quads)
    d = v[b]-v[a]
    def normal_part(i):
        return n[i]*(n[i]*d).sum(1)[:, None]

    bulge = (normal_part(b)-normal_part(a))*.125
    scale = np.maximum(amount[a], amount[b])
    scale *= np.minimum(1., .00065/np.maximum(np.linalg.norm(bulge, axis=1), 1.e-10))
    return bulge*scale[:, None]


def _rebind(part, n, ids, weights, triangles, parents, coords, face, uv, line):
    """Re-seat the fine wrinkle ribbons at the original 0.16 mm clearance.

    Each child triangle knows its coordinates in the parent quad. Compose
    those with the new barycentric coordinates so the ribbon stays attached
    through a raised brow and the fastest blink. Leave the lashes alone.
    """
    ribbons = np.asarray(part.f)[line]
    tree = BVHTree.FromPolygons(part.v, triangles, all_triangles=True)
    line_uv = np.empty((len(part.v), 2))
    line_uv[ribbons] = uv[line]
    for i in np.unique(ribbons):
        x, y, z = part.v[i]
        p, _, j, _ = tree.ray_cast((x, -.24, z), (0., 1., 0.), .18)
        if p is None or abs(p.y-y) > .003:
            continue
        tri = np.array([part.v[k] for k in triangles[j]])
        a = np.vstack((tri[:, (0, 2)].T, np.ones(3)))
        bary = np.linalg.solve(a, [x, z, 1.])
        ids[i-n] = face[parents[j]]
        weights[i-n] = bary @ coords[j]
        line_uv[i] = weights[i-n] @ uv[parents[j]]
        part.v[i] = (x, p.y-.00016, z)
    uv[line] = line_uv[ribbons]


def refine(part, uv, source, attachments):
    """Update cast.Parts and its loop UVs. Return indices/weights for act_face."""
    face = source['faces'].astype(np.int32)
    count = int(face.max())+1
    v = np.asarray(part.v[:count], dtype=float)
    start = len(part.v)
    n = start-len(attachments[0])
    ids, weights = (np.pad(a, ((0, 0), (0, 1))) for a in attachments)
    # The four fitted heads share a topology but have different proportions.
    # Work in the same canonical cage even on the much smaller child.
    amount = _mask(source['male-old'][:, [0, 2, 1]] * [.1, -.1, .1])
    # Preserve the fitted shape under each actual eyebrow root. Its three
    # anchors are on the skin, while the lash roots live on a separate mesh.
    line = np.isin(part.idx, [i for i, m in enumerate(part.m) if m.name.endswith(' · 皱纹')])
    hair = (ids[:, 0] < count)
    if line.any():
        ribbons = np.asarray(part.f)[line]
        hair[ribbons.ravel()-n] = False
    amount[ids[hair, :3]] = 0.

    pairs = np.stack((face, np.roll(face, -1, axis=1)), axis=2)
    edges, inverse = np.unique(np.sort(pairs.reshape(-1, 2), axis=1),
                               axis=0, return_inverse=True)
    inverse = inverse.reshape(face.shape)
    split = amount[edges].max(1) > 0.
    active = split[inverse].any(1)
    if line.any():
        # Fix the triangulation under the crow's feet as well. Otherwise
        # Blender can flip a quad diagonal when the lids move and cover the
        # ribbon even though its original three anchors never changed.
        supports = np.unique(ids[ribbons.ravel()-n, :3])
        active |= np.isin(face, supports).sum(1) >= 2
    bulge = _rounded(v, face, edges, amount)
    part.v[:count] = v.tolist()
    midpoint = v[edges].mean(axis=1)+bulge
    centres = v[face[active]].mean(axis=1) + .5*bulge[inverse[active]].sum(1)
    part.v.extend(midpoint[split].tolist())
    part.v.extend(centres.tolist())

    # Append a two-point edge or a four-point centre after all existing
    # attachments. No new weight references another generated vertex.
    new = np.pad(edges[split], ((0, 0), (0, 2)))
    ids = np.vstack((ids, new, face[active]))
    weights = np.vstack((weights, np.tile((.5, .5, 0., 0.), (len(new), 1)),
                         np.full((len(centres), 4), .25))).astype(np.float32)
    mid = np.full(len(edges), -1, dtype=int)
    mid[split] = start + np.arange(len(new))
    corner = np.eye(4)
    stencils = np.vstack((corner, .5*(corner+np.roll(corner, -1, axis=0)),
                          [.25, .25, .25, .25]))
    triangles, local, parents = [], [], []
    for k, j in enumerate(np.flatnonzero(active)):
        points = [*face[j], *mid[inverse[j]], start+len(new)+k]
        def add(a, b, c):
            triangles.append((points[a], points[b], points[c]))
            local.append((a, b, c))
            parents.append(j)
        # Fan around a shared centre at the boundary. Inside, join two
        # adjacent midpoints to avoid long, narrow triangles at a corner.
        for i in range(4):
            prev, curr = 4+(i-1)%4, 4+i
            if points[prev] >= 0 and points[curr] >= 0:
                add(prev, i, curr)
                add(prev, curr, 8)
            elif points[prev] >= 0:
                add(prev, i, 8)
            elif points[curr] >= 0:
                add(i, curr, 8)
            if points[curr] < 0:
                add(i, (i+1)%4, 8)
    coords = stencils[np.asarray(local)]
    loops = np.concatenate(uv)
    if line.any():
        _rebind(part, n, ids, weights, triangles, parents, coords, face, loops, line)
    # Store per-corner UVs, including both sides of every texture seam.
    child_uv = coords @ loops[parents]
    uv[:] = [u.reshape(-1, 2) for u in (loops[:len(face)][~active], child_uv, loops[len(face):])]
    part.f[:len(face)] = face[~active].tolist()+triangles
    part.idx[:len(face)] = [0]*(len(face)-len(centres)+len(triangles))
    return ids, weights

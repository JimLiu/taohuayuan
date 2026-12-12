"""Geometric levels of detail for the orchard meshes exported by Blender.

All positions stay in the object's space, including the pivoted branch groups.
Input is the triangle array from export_mesh. Mixed wood/flower meshes must be
split by the caller before simplification. No Blender or SciPy dependency.

The coarse crown triangles represent groups of neighbouring flowers or leaves.
Their normal, orientation, surface area and colour come from the actual plants.
The corner coordinates in [1,4] let src/live/bloom.glsl scallop the outline.
The close-up spray and free petals instead retain their original curved grids.
"""
import numpy as np


def _unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def _grid_indices(rows, cols, nr, nc, wrap=False):
    """Reconnect chosen samples of the original pairs of Blender triangles."""
    r = np.rint(np.linspace(0, rows, nr + 1)).astype(int)
    c = np.rint(np.linspace(0, cols, nc + 1)).astype(int)
    # Each cell has corners A B C / C D A. Store one corner address per
    # sample, using the adjacent cell only on the final row or column.
    corners = (np.minimum(r, rows-1)[:, None] * cols + np.minimum(c, cols-1)) * 6
    # Wrapped tubes run around a ring first, along its axis second. Open
    # grids run down the blade first and across its width second.
    corners[-1, :] += 4 if wrap else 1
    corners[:, -1] += 1 if wrap else 4
    corners[-1, -1] -= 3
    if wrap:
        corners[:, -1] = corners[:, 0]
    a, b = corners[:-1, :-1], corners[1:, :-1]
    c, d = corners[1:, 1:], corners[:-1, 1:]
    if wrap:
        b, d = d, b
    return np.stack((a,b,c,c,d,a), axis=-1).reshape(-1, 3)


def _resample(t, rows, cols, resolution, wrap=False):
    idx = _grid_indices(rows, cols, *resolution, wrap=wrap)
    return t.reshape(-1, rows*cols*6)[:, idx].reshape(-1, 3)


def _petal(tris):
    # At a distance almost all the silhouette lies between the poles.
    # A fan keeps both shoulders, the centre crease and the base pigment
    # where a 2 x 2 grid would collapse to a diamond.
    grid = tris.reshape(21,32,6)
    samples = np.empty((22,33),dtype=tris.dtype)
    samples[:-1,:-1] = grid[:,:,0]
    samples[-1,:-1] = grid[-1,:,1]
    samples[:-1,-1] = grid[:,-1,4]
    samples[-1,-1] = grid[-1,-1,2]
    rim = samples[[0,5,11,16,21,16,11,5],[16,0,0,0,16,32,32,32]]
    fan = np.empty((8,3),dtype=tris.dtype)
    fan[:,0] = samples[10,16]
    fan[:,1] = rim
    fan[:,2] = np.roll(rim,-1)
    return [_resample(tris,21,32,(8,8)),_resample(tris,21,32,(8,2)),fan]


def _spray(tris):
    """Read orchard._macro, _bud and _leaf(detail=True) in template order.

    A flower starts with two solid-colour calyx/receptacle rings, a bud with
    a single ring. The first petal of the hero flower has its own animated
    object. It must not be filled in a second time on the stationary mesh.
    """
    rgb = tris['albedo'][:, 0]
    edges = np.r_[0, np.flatnonzero((rgb[1:] != rgb[:-1]).any(1))+1, len(rgb)]
    run = np.diff(edges)
    flowers, buds, leaves = [], [], []
    i = 0
    while i < len(tris):
        j = edges.searchsorted(i)
        if j >= len(run):
            return None
        if run[j] == 16 and j+2 < len(run) and run[j+1] == 24:
            n = 4 if run[j+2] == 10 else 5
            size = 40 + 50 + 1344*n + 27*60 + 50
            flowers.append((tris[i:i+size], n))
        elif run[j] == 18:
            size = 18 + 15*38*2 + 50
            buds.append(tris[i:i+size])
        elif run[j] <= 5 and rgb[i, 1] > rgb[i, 0]:
            size = 22*10*2
            leaves.append(tris[i:i+size])
        else:
            return None
        i += size
    if i != len(tris) or not flowers:
        return None

    result = []
    for level in range(3):
        parts = []
        for flower, n in flowers:
            # Preserve the entire central bloom at the macro focus mark.
            if n == 4 and level == 0:
                parts.append(flower)
                continue
            close = np.linalg.norm(flower['pos'][0, 0]) < .102
            resolution = ((11,12) if close else (7,8), (4,4), (2,2))[level]
            if level < 2:
                parts.append(flower[:40])
            p = 40
            if n == 4:
                p += 10
            grids = flower[p:p+n*1354].reshape(n,1354,3)
            parts.append(_resample(grids[:,:1344],21,32,resolution))
            if level == 0:
                parts.append(grids[:,1344:].reshape(-1,3))
            if level == 0 or (level == 1 and close):
                # Keep the stamen spiral and paired pollen grains. The
                # central stigma remains at its full length on every flower.
                stride = (2 if close else 4) if level == 0 else 7
                stamens = flower[-1670:-50].reshape(27,60,3)[::stride]
                parts.append(_resample(stamens[:,:32],4,4,(2,4),True))
                parts.append(stamens[:,32:].reshape(-1,3))
                parts.append(flower[-50:])
        if buds:
            source = np.stack(buds)
            parts.append(_resample(source[:,18:-50],15,38,((6,12),(3,7),(2,4))[level],True))
            if level < 2:
                parts.append(source[:,:18].reshape(-1,3))
            if level == 0:
                parts.append(source[:,-50:].reshape(-1,3))
        if leaves:
            parts.append(_resample(np.stack(leaves),22,10,((9,6),(4,2),(2,2))[level]))
        result.append(np.concatenate(parts))
    # At the very tips of the macro petals adjacent samples are only a
    # few micrometres apart. Omit triangles whose corners coincide in the
    # shared 16-bit position range used by pack.encode for all three LODs.
    low = np.minimum.reduce([lod['pos'].min((0,1)) for lod in result])
    high = np.maximum.reduce([lod['pos'].max((0,1)) for lod in result])
    step = 65535./np.maximum(high-low,1.e-7)
    for i, lod in enumerate(result):
        p = np.rint((lod['pos']-low)*step).astype(np.int64)
        cross = np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        result[i] = lod[np.any(cross,axis=1)]
    return result


def _parts(tris):
    """Recover complete corollas, including interleaved shoots and leaves."""
    p = tris['pos'][:, 0]
    runs = np.r_[0, np.flatnonzero((p[1:] != p[:-1]).any(1))+1, len(p)]
    sizes = np.diff(runs)
    starts = runs[:-1][(sizes == 20) | (sizes == 30)]
    if not len(starts):
        # Green trees consist exclusively of six-row curved leaf grids.
        if len(tris) % 24 or len(tris) < 24000:
            return None
        c = tris['albedo'][::24,0]
        if np.any(c[:, 0] > c[:, 1]):
            return None
        return None, tris.reshape(-1,24,3), False
    flexible = bool(np.any(sizes == 30))
    width = 40 if flexible else 23
    if starts[-1]+width > len(tris) or np.any(np.diff(starts) < width):
        return None
    # One prototype can be inserted between two varieties of flower.
    valid = np.ones(len(tris), dtype=bool)
    valid[starts[:,None] + np.arange(width)] = False
    if valid.sum() % 12:
        return None
    flowers = tris[~valid].reshape(-1,width,3)
    blades = tris[valid].reshape(-1,12,3)
    return flowers, blades, flexible


def _cluster(points, number, level):
    """Balanced spatial splits along each group's longest local extent."""
    n = len(points)
    group = np.zeros(n, dtype=np.int32)
    need = np.array([number])
    idx = np.arange(n)
    if level:
        # Give sparse, exposed spurs more of the budget than dense cores.
        cells = np.floor(points / (.29 if level == 1 else .54)).astype(np.int32)
        _, vox, population = np.unique(cells, axis=0, return_inverse=True, return_counts=True)
        density = (4 + population[vox])**-.47
    while len(need) < number:
        # Number of items on each side is proportional to its final budget.
        low = np.full((len(need),3), np.inf, dtype='f')
        high = -low
        np.minimum.at(low,group,points)
        np.maximum.at(high,group,points)
        axis = (high-low).argmax(1)
        order = np.lexsort((points[idx,axis[group]],group))
        size = np.bincount(group)
        left = (need+1)//2
        start = size.cumsum()-size
        if level:
            accum = np.r_[0., density[order].cumsum()]
            goal = accum[start] + (accum[start+size]-accum[start]) * left/need
            split = np.clip(accum.searchsorted(goal), start+left, start+size-need+left)
        else:
            split = (size*left+need//2)//need + start
        first = np.cumsum(need>1) - (need>1)
        groups = group[order]
        group[order] = groups + first[groups] + (idx >= split[groups])
        need = np.column_stack((left, need-left)).ravel()
        need = need[need>0]
    return group


def _samples(source, blossom):
    """Per-flower projected area, colour, centre and growing axis."""
    p = source['pos']
    if blossom:
        # First vertex is the eye, first vertex of the calyx the stem end.
        end = 30 if source.shape[1] == 40 else 20
        normal = _unit(p[:,0,0] - p[:,end,0])
        anchor = p[:,0,0]
        direction = p[:,end//10,1] - anchor
        source, p = source[:,:end], p[:,:end]
    else:
        anchor = p[:,0,0]
        direction = p[:,-1,0] - anchor
        normal = _unit(source['normal'][:,source.shape[1]//2,0])
    area = .5 * np.linalg.norm(np.cross(p[:,:,1]-p[:,:,0],p[:,:,2]-p[:,:,0]),axis=2)
    total = area.sum(1,keepdims=True)
    weight = area/np.maximum(total,1e-12)
    def mean(values):
        return np.einsum('ij,ijk->ik',weight,values.mean(2))
    return .76*mean(p) + .24*anchor, total[:,0], normal, direction, mean(source['albedo'])


def _cards(source, samples, blossom, number, level, rng):
    """Make one world-space bent petal/leaf patch per spatial cluster."""
    pos, area, normals, tangents, colors = samples
    n = min(len(pos), max(1,number))
    group = _cluster(pos,n,level)
    mass = np.bincount(group,area)
    weights = area/mass[group]
    def average(x):
        return np.column_stack([np.bincount(group,y*weights) for y in x.T])
    center = average(pos)
    color = average(colors)
    # Keep a real attachment and orientation, biased towards larger flowers
    # near the cluster centre. Trim long jumps across neighbouring shoots.
    dist = np.linalg.norm(pos-center[group],axis=1)
    score = dist/np.sqrt(area) + rng.uniform(0,.64,len(pos))
    best = np.full(n,np.inf)
    np.minimum.at(best,group,score)
    picks = np.empty(n,dtype=int)
    winners = score == best[group]
    picks[group[winners]] = np.flatnonzero(winners)
    stretch = np.zeros(n)
    normal = normals[picks]
    tip = _unit(tangents[picks])
    if level:
        # Use a principal axis of the cluster when flowers follow a spine.
        rays = pos - center[group]
        axis = tip
        for _ in range(3):
            projection = np.einsum('ij,ij->i', rays, axis[group])
            axis = _unit(average(rays * projection[:,None]))
        axial = np.einsum('ij,ij->i', rays, axis[group])
        spread = np.sqrt(np.bincount(group, axial*axial*weights))
        across = np.linalg.norm(rays - axial[:,None]*axis[group],axis=1)
        width = np.sqrt(np.bincount(group, across*across*weights))
        stretch = np.clip(2.7*(spread-.75*width)/np.sqrt(mass)-.19,0.,1.)
        tip = _unit(tip*(1.-stretch[:,None]) + axis*stretch[:,None])
        normal = _unit(normal-tip*(normal*tip).sum(1)[:,None])
    delta = pos[picks]-center
    center += delta*np.clip(.24+np.linalg.norm(delta,axis=1)/np.sqrt(mass),.24,.94)[:,None]
    cross = _unit(np.cross(tip,normal))
    tip = _unit(np.cross(normal,cross))

    # Match surface area after the procedural rim cut-out. The authored
    # petals overlap near the flower eye, so full area would overfill it.
    cover = (.56,.628,.711)[level] if blossom else (.607,.65,.765)[level]
    area2 = 2*mass/cover
    aspect = (.91 if blossom else 1.44)*rng.uniform(.82,1.22,n)
    aspect *= 1. + (1.07 if blossom else .77)*stretch
    w = np.sqrt(area2/aspect)[:,None]
    h = w*aspect[:,None]
    skew = rng.uniform(-.105,.105,n)[:,None]
    left = -.5*cross*w - tip*h/3
    right = .5*cross*w - tip*h/3
    upper = tip*h*(2/3) + cross*w*skew
    if not blossom and level==0:
        # One intact blade per attachment at arm's length. Its lower edge
        # is centred on a true stem node even if two leaves were merged.
        base = source['pos'][picks,0,0]
        center = base + tip*h/3
    corners = np.stack((left,right,upper),axis=1)
    result = np.zeros((n,3),dtype=source.dtype)
    result['pos'] = center[:,None,:] + corners
    result['normal'] = _unit(normal[:,None,:] - (.65 if blossom else -.72)*_unit(corners))
    # Keep sun/shade variation even when a distant patch covers many shoots.
    tint = color*.72 + colors[picks]*.28
    light = rng.uniform(.86,1.14,(n,3,1))
    if blossom:
        # Compensate for pigment lost to overlap and the darker eyes.
        tint *= ((1.0,1.053,1.076),(1.023,1.094,1.106),(1.036,1.108,1.124))[level]
    result['albedo'] = np.clip(tint[:,None,:]*light,0,1)
    result['material'] = source[0,0,0]['material']
    result['uv'] = np.array([[.0625,.0625],[.9375,.0625],[.0625,.9375]]) + [1 if blossom else 2,1+level]
    if level < 2 and (blossom or level==1):
        # A particularly dense tuft carries several small silhouettes.
        # Keep the sparser, terminal flower or leaf at its natural scale.
        relative = mass / np.mean(area)
        probability = np.clip((relative - (1 if not level else 6)) * (.34 if not level else .056),0.,.78)
        denser = (rng.random(n) < probability) & (np.bincount(group)>1)
        result['uv'][denser,:,1] += 1.
    return result


def simplify(tris, names, count, mesh_id):
    """Return [near, mid, far] arrays in the original dtype, or None."""
    if not len(tris):
        return None
    material = int(tris['material'][0,0])
    name = names[material]
    if '桃源 · 透光花叶' not in name or np.any(tris['material'][:,0] != material):
        return None
    if '花蕊' in name:
        if len(tris) == 1344:
            # Projected independently, the loose petal is only ~100 px in
            # radius during the macro shot, while the rest is at near LOD.
            return [tris.copy(),tris.copy(),_resample(tris,21,32,(10,10))]
        return _spray(tris)
    if len(tris) == 1344 and count > 1:
        return _petal(tris)
    # The yellow meadow flowers and floating petals use the same material.
    if len(tris) < 1200:
        return None
    parsed = _parts(tris)
    if parsed is None:
        return None
    flowers, leaves, flexible = parsed
    rng = np.random.default_rng(int(mesh_id))
    parts = [[],[],[]]
    if flowers is None:
        budgets = (9190,1100,112)
    else:
        # Wind-rigged trees have 48 groups and 16–18k flowers per tree.
        ratio = len(flowers)/17100 if flexible else 1.
        samples = _samples(flowers,True)
        for i,b in enumerate((8650,1120,141)):
            parts[i].append(_cards(flowers,samples,True,round(b*ratio),i,rng))
        budgets = (620,78,7)
    if len(leaves):
        samples = _samples(leaves,False)
        for i,b in enumerate(budgets):
            k = round(b*len(leaves)/2610) if flexible else b
            if k:
                parts[i].append(_cards(leaves,samples,False,k,i,rng))
    return [np.concatenate(level) for level in parts]


def _wood_sweeps(tris, starts, rows, sides, rings, parent=None):
    """Read the parallel-transport rings in orchard._Wood.stem.

    A branch is followed by the twigs it bears and each twig by its shoots.
    Project the first ring of every child onto its own simplified parent;
    the object-space pivot of independently swaying groups is unchanged.
    """
    idx = starts[:,None,None] + 2*np.arange(rows*sides).reshape(1,rows,sides)
    rings_3d = tris[idx,0]
    top = tris[idx[:,-1:]+1,2]
    vertices = np.concatenate((rings_3d,top),axis=1)[:,rings]
    pos = vertices['pos']
    path = pos.mean(2)
    radius = np.linalg.norm(pos-path[:,:,None],axis=-1).mean(2)
    reference = _unit(pos[:,:,0]-path)
    if parent is not None:
        parent_starts, parent_path = parent
        owner = parent_starts.searchsorted(starts)-1
        line = parent_path[owner]
        a = line[:,:-1]
        length = line[:,1:]-a
        q = ((path[:,:1]-a)*length).sum(2) / np.maximum((length*length).sum(2),1e-12)
        attach = a + np.clip(q,0.,1.)[:,:,None]*length
        nearest = np.argmin(np.linalg.norm(attach-path[:,:1],axis=2),axis=1)
        path[:,0] = attach[np.arange(len(path)),nearest]
    d = np.gradient(path,axis=1)
    around = _unit(np.cross(d,reference))
    radial = _unit(np.cross(around,d))
    seam = vertices['uv'][:,:,0,0]
    period = sides*(vertices['uv'][:,:,1,0]-seam)
    return path,radius,radial,around,seam,period,vertices[:,:,0]


def _wood_surface(sweep, sides=0, crossed=True):
    """Closed-section limbs or tapered strips across the original sweep.

    Twigs are only millimetres across. Two intersecting strips leave a
    silhouette even when one is edge-on. A terminal shoot can taper to a
    single triangle. Use actual UV tile length, not generated coordinates.
    """
    path, radius, radial, around, seam, period, sample = sweep
    def rings(axis, normal, uv):
        result = np.repeat(sample[:,:,None], len(uv), axis=2)
        result['pos'] = path[:,:,None] + radius[:,:,None,None]*axis
        result['normal'] = normal
        result['uv'][:,:,:,0] = seam[:,:,None]+period[:,:,None]*uv
        return result

    def faces(v, taper):
        a,b = v[:,:-1,:-1],v[:,:-1,1:]
        c,d = v[:,1:,1:],v[:,1:,:-1]
        f = np.stack((a,b,c,a,c,d),axis=-1).reshape(len(v),-1,3)
        return f[:,:-1] if taper else f

    if sides:
        u = np.linspace(0.,1.,sides+1)
        angle = u[:,None]*(2*np.pi)
        directions = radial[:,:,None]*np.cos(angle) + around[:,:,None]*np.sin(angle)
        factor = 1.17 if sides == 3 else 1.09
        return faces(rings(directions*factor,directions,u),False).reshape(-1,3)
    out = []
    for side,front in ((radial,-around),(around,radial))[:2 if crossed else 1]:
        offsets = side[:,:,None]*np.array([[-1.],[1.]])
        normal = _unit(front[:,:,None] + .62*offsets)
        # Broaden a single unpaired ribbon slightly to preserve its average
        # projected width. A tapered triangle has exactly one common tip.
        v = rings(offsets*(1.26 if crossed else 1.82),normal,np.array([0.,.5]))
        v['pos'][:,-1] = path[:,-1,None]
        v['normal'][:,-1] = front[:,-1,None]
        out.append(faces(v,True).reshape(-1,3))
    return np.concatenate(out)


def simplify_twigs(tris):
    """Simplify a pure bark batch. Leave voxel-unioned trunks to meshopt."""
    if len(tris)<24 or len(tris)%2:
        return None
    uv = tris['uv'].reshape(-1,6,2)
    u,v = uv[:,:,0],uv[:,:,1]
    if not np.all((v[:,0]==v[:,1]) & (v[:,2]==v[:,5]) &
                  (u[:,0]==u[:,5]) & (u[:,1]==u[:,2])):
        return None
    # Vertical UV changes within a primitive are continuous. Each new stem
    # gets a fresh random offset, including stems of the same cross-section.
    starts = np.r_[0,np.flatnonzero((v[1:,0]!=v[:-1,0]) &
                                    (v[1:,0]!=v[:-1,2]))+1,len(uv)]*2
    size = np.diff(starts)
    def where(n):
        return starts[:-1][size==n]
    kinds = set(size)
    if kinds == {10,126,300}:
        # The freestanding macro branch retains every stem at close range.
        out = [tris.copy()]
        for level in (1,2):
            main = _wood_sweeps(tris,where(300),15,10,
                                range(16) if level==1 else [0,3,5,7,9,12,15])
            side = _wood_sweeps(tris,where(126),9,7,
                                [0,2,4,6,8,9] if level==1 else [0,4,9])
            spur = _wood_sweeps(tris,where(10),1,5,[0,1])
            out.append(np.concatenate((_wood_surface(main,5 if level==1 else 3),
                                       _wood_surface(side,3 if level==1 else 0),
                                       _wood_surface(spur,crossed=level==1))))
        return out
    if kinds not in ({24,40,98},{24,40}):
        return None
    limbs,twigs,shoots = where(98),where(40),where(24)
    result = []
    for level in range(3):
        parts = []
        parent = None
        if len(limbs):
            rings = ([0,2,4,6,7],[0,4,7],[0,7])[level]
            limb = _wood_sweeps(tris,limbs,7,7,rings)
            parts.append(_wood_surface(limb,3 if level==0 else 0))
            parent = limbs,limb[0]
        if level<2 or not len(limbs):
            twig = _wood_sweeps(tris,twigs,5,4,[0,3,5] if level==0 else [0,5],parent)
            parts.append(_wood_surface(twig))
            if level<2:
                # At middle distance keep only the terminal bearing shoot.
                use = shoots if level==0 else shoots[~np.isin(shoots+24,shoots)]
                tips = _wood_sweeps(tris,use,4,3,[0,4],(twigs,twig[0]))
                parts.append(_wood_surface(tips,crossed=False))
        result.append(np.concatenate(parts))
    return result


def _forest_fans(center, radii, leaves, number, rng):
    """Subdivide a measured crown into angled, overlapping leaf sprays.

    Directions are distributed over the ellipsoid in object space. The
    coarsest model uses pairs of perpendicular blades, not camera billboards.
    The lobed boundary lies entirely inside the supporting triangle.
    """
    count = len(center)
    n = count*number
    c = np.repeat(center,number,axis=0)
    extent = np.repeat(radii,number,axis=0)
    k = np.tile(np.arange(number),count)
    angle = k*2.3999632 + np.repeat(rng.uniform(0.,6.283,count),number)
    z = (k+.5)*2./number-1.
    radial = np.sqrt(1.-z*z)
    outward = np.column_stack((np.cos(angle)*radial,np.sin(angle)*radial,z))
    side = np.column_stack((-np.sin(angle),np.cos(angle),np.zeros(n)))
    if number == 2:
        # Do not leave an edge-on gap in a distant tree seen from the side.
        angle = angle - k*(2.3999632-np.pi*.5)
        outward = _unit(np.column_stack((np.cos(angle),np.sin(angle),z*.74)))
        side = np.column_stack((-np.sin(angle),np.cos(angle),np.zeros(n)))
    normal = _unit(outward + rng.normal(0.,.33 if number>2 else .083,(n,3)))
    axis = _unit(np.cross(normal,side))
    side = _unit(np.cross(axis,normal))
    spin = rng.uniform(-2.,2.,(n,1))
    u = side*np.cos(spin) + axis*np.sin(spin)
    v = axis*np.cos(spin) - side*np.sin(spin)
    # Each subcluster fills the area uncovered by its neighbours. Vary
    # their size independently to avoid a mechanically regular outline.
    radius = {2:1.19,3:1.13,5:.934,9:.738,17:.572}[number]
    size = radius*rng.uniform(.88,1.14,(n,1))
    offset = outward * max(.13,1.032-.584*radius)
    origin = c + extent*offset
    shape = np.array([[-1.734375,-1.],[1.734375,-1.],[0.,2.]],dtype='f')
    corners = u[:,None,:]*shape[None,:,0:1] + v[:,None,:]*shape[None,:,1:2]
    # Keep local contrast and the brighter upper growth of each crown.
    light = np.repeat(leaves['albedo'],number,axis=0)
    hue = rng.uniform(.79,1.22,(n,1))
    colour = light*hue*np.clip(1.+.27*z[:,None],.61,1.37)
    result = np.zeros((n,3),dtype=leaves.dtype)
    result['pos'] = origin[:,None,:] + corners*(size*extent)[:,None]
    shade = _unit(outward/extent + np.array([0.,0.,.67]))
    result['normal'] = _unit(shade[:,None,:] + corners*.59)
    result['albedo'] = colour[:,None,:]*np.clip(1.+.28*corners[:,:,2:],.56,1.49)
    result['material'] = np.repeat(leaves['material'],number)[:,None]
    result['uv'] = (3.5,3.375 if number==2 else 1.375) + shape*.25
    return result


def simplify_woods(tris):
    """Canopy and supporting wood in a landscape._leaf_cloud model."""
    if len(tris)==976:
        n,sides,shell = 11,4,48
    elif len(tris)==7156:
        n,sides,shell = 19,6,80
    else:
        return None
    bark = sides*2
    layers = tris[bark:].reshape(n,-1,3)
    stems = layers[:,:bark]
    if np.any(stems['material']!=tris[0,0]['material']):
        return None
    # The end ring of each stem is the local centre of one cloud. The shell
    # describes the full x/y/z radii even on an asymmetric or leaning pine.
    ends = stems['pos'][:,::2,2]
    center = ends.mean(1)
    body = layers[:,bark:bark+shell]
    radius = np.ptp(body['pos'],axis=(1,2))*.52
    leaves = body[:,shell//2,0].copy()
    leaves['albedo'] = layers[:,bark:]['albedo'].mean(axis=(1,2))
    rng = np.random.default_rng(tris['pos'][0,2,2].view(np.uint32))
    stems = _wood_sweeps(tris,bark+np.arange(n)*layers.shape[1],1,sides,[0,1])
    bole = _wood_sweeps(tris,np.array([0]),1,sides,[0,1])
    out = []
    for level in range(3):
        parts = [tris[:bark] if level==0 else _wood_surface(bole)]
        if level < 2:
            parts.append(_wood_surface(stems,crossed=level==0))
            per = (17,5)[level] if n==11 else (9,3)[level]
            parts.append(_forest_fans(center,radius,leaves,per,rng))
        else:
            # Only a few pixels separate the clouds on the far slopes.
            # Keep their profile and spacing by merging nearby branch tips.
            g = _cluster(center,8 if n==11 else 9,0)
            ids = np.unique(g,return_index=True)[1]
            proxy = leaves[ids].copy()
            low = np.full((len(ids),3),np.inf)
            high = -low
            np.minimum.at(low,g,center-radius)
            np.maximum.at(high,g,center+radius)
            parts.append(_forest_fans((low+high)*.5,(high-low)*.487,proxy,2,rng))
        out.append(np.concatenate(parts))
    return out


def _bamboo_blades(blades,level):
    """Lance-shaped leaves following the original culm and petiole."""
    p = blades['pos']
    start,tip = p[:,0,0],p[:,1,1]
    side = (p[:,0,1]-p[:,1,2])*.5
    bend = (p[:,0,1]+p[:,1,2])*.5 - (.57*start+.43*tip)
    direction = tip-start + .56*bend
    samples = blades[:,0,0]
    if level == 1:
        direction *= 1.25
        side *= 2.27
    n = _unit(np.cross(side,direction))
    unit = _unit(direction)
    span = side*1.68
    result = np.repeat(samples[:,None],3,axis=1)
    result['pos'] = np.stack((start-span,start+span,start+direction),axis=1)
    result['normal'] = _unit(np.stack((n-.57*unit-.31*_unit(side),
                                       n-.57*unit+.31*_unit(side),n+.69*unit),axis=1))
    result['albedo'] *= np.array([.75,.87,1.23])[None,:,None]
    result['uv'] = np.array([[.0625,.0625],[.9375,.0625],[.0625,.9375]]) + (2.,1.)
    return result


def _bamboo_sprays(leaves,twig_path):
    # Project a full terminal spray onto its original support and the
    # average hanging direction. The top edge remains a continuous stem.
    a,b = twig_path[:,0],twig_path[:,1]
    hang = (leaves['pos'][:,:,1,1]-leaves['pos'][:,:,0,0]).mean(1)
    c = b + hang*1.35
    n = _unit(np.cross(a-b,c-b))
    result = np.repeat(leaves[:,0,0,0][:,None],3,axis=1)
    result['pos'] = np.stack((b,a,c),axis=1)
    result['uv'] = np.array([[3.0625,2.0625],[3.9375,2.0625],[3.0625,2.9375]])
    result['albedo'] = leaves['albedo'][:,:,0,0].mean(1)[:,None]*np.array([1.,.71,1.26])[None,:,None]
    result['normal'] = _unit(n[:,None]+np.array([0.,.13,.46])[None,:,None]*_unit(c-b)[:,None])
    return result


def simplify_bamboo(tris):
    """Recognise basin.bamboo by its rings and groups of eleven blades."""
    if not len(tris):
        return None
    material = tris['material'][:,0]
    wood = material[0]
    def starts(mask):
        return np.flatnonzero(mask & ~np.r_[False,mask[:-1]])
    nodes = starts(material==wood+1)
    sprays = starts(material>wood+1)
    if (len(nodes)<2 or not len(sprays) or len(sprays)%5 or
        np.count_nonzero(material>wood+1)!=22*len(sprays) or
        nodes[0]!=14 or sprays[0]<28 or sprays[-1]+22>len(tris)):
        return None
    # The two possible Blender diagonals both retain A,B on the first
    # triangle and C,D on the last. Keep complete leaf primitives.
    leaves = tris[sprays[:,None]+np.arange(22)].reshape(-1,11,2,3)
    culm = _wood_sweeps(tris,nodes-14,1,7,[0,1])
    limb = _wood_sweeps(tris,sprays[::5]-28,1,7,[0,1])
    frond = _wood_sweeps(tris,sprays-14,1,7,[0,1])
    collars = _wood_sweeps(tris,nodes,1,7,[0,1])
    full = [_wood_surface(culm,4),_wood_surface(collars,4),
            _wood_surface(limb),_wood_surface(frond,crossed=False),
            _bamboo_blades(leaves.reshape(-1,2,3),0)]
    # All nodes are on the same growing axis. At distance the silhouette
    # of the culm is preserved by its first and last rings.
    straight = tuple(np.concatenate((x[:1,:1],x[-1:,-1:]),axis=1) for x in culm)
    med = [_wood_surface(straight,4),_wood_surface(limb,crossed=False),
           _wood_surface(frond,crossed=False),
           _bamboo_blades(leaves[:,::3].reshape(-1,2,3),1)]
    far = [_wood_surface(straight),_wood_surface(limb,crossed=False),
           _bamboo_sprays(leaves,frond[0])]
    return [np.concatenate(lod) for lod in (full,med,far)]

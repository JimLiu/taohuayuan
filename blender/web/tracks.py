"""Random-access animation for the WebGL player, from a complete Metal bake.

All record fields are little-endian, padded to four bytes. A tape is a matrix
with one row per pose. Separate byte planes of each channel's temporal deltas
are cheap for gzip. The browser undoes this once, in place, before playback.
"""
from hashlib import blake2b
from itertools import combinations_with_replacement
from pathlib import Path
from struct import pack, unpack
import numpy as np


class Writer:
    def __init__(self, fp):
        self.fp = fp

    def header(self, *values):
        self.fp.write(pack(f'<{len(values)}I', *values))

    def data(self, values, dtype):
        data = np.ascontiguousarray(values, dtype=dtype)
        self.fp.write(data)
        self.fp.write(bytes(-data.nbytes % 4))

    def tape(self, rows):
        a = rows.reshape(len(rows), -1)
        delta = np.diff(a, axis=0, prepend=np.zeros_like(a[:1]))
        planes = delta.T.copy().view('u1').reshape(-1, len(rows), a.itemsize)
        self.data(planes.transpose(2, 0, 1), 'u1')


def _digest(*arrays):
    key = blake2b(digest_size=16)
    for a in arrays:
        key.update(np.ascontiguousarray(a))
    return key.digest()


def _unique(a):
    """Retain first occurrence order, including for non-adjacent loops."""
    data = np.ascontiguousarray(a).reshape(len(a), -1)
    _, first, index = np.unique(data.view(f'V{data.strides[0]}').ravel(),
                                return_index=True, return_inverse=True)
    order = first.argsort()
    return first[order], order.argsort()[index.ravel()]


def _waves(out, ids, motion):
    """Fit repeated fork motion in anim.bin (not the separate breeze field).

    boughs.py keys four sine waves in axis-angle space. Degrees two and
    three include their sum and difference frequencies after conversion to
    matrices. Recheck every coefficient fit against *all* original frames.
    Unrelated motions, or an edited branch, use ordinary pose tables.
    """
    speeds = (172, 322, 500, 727)  # hundredths of a radian per second
    signs = speeds + tuple(-x for x in speeds)
    frames = len(motion)
    t = np.arange(1, frames+1, dtype=np.float64)[:, None]
    pending = np.ones(len(ids), dtype=bool)
    candidates = np.arange(len(ids))
    freqs = set()
    for order in (1, 2, 3):
        freqs.update(abs(sum(c)) for c in combinations_with_replacement(signs, order))
        omega = np.array(sorted(freqs - {0}), dtype='d') / 2400
        theta = t * omega
        basis = np.column_stack((np.ones(frames), np.sin(theta), np.cos(theta)))
        if order == 1:
            # Screen cheaply on a small, deterministic sample of the timeline.
            ix = np.linspace(0, frames-1, min(179, frames), dtype=int)
            x = motion[ix].reshape(len(ix), -1).astype('d')
            x -= x.mean(axis=0)
            b = basis[ix]
            delta = x - b @ (np.linalg.pinv(b) @ x)

            def energy(y):
                return np.sum(y.reshape(len(ix), -1, 12)**2, axis=(0, 2))

            power = energy(x)
            candidates = np.flatnonzero((power > 1e-4) & (energy(delta) < .015 * power))
            continue
        proj = np.linalg.pinv(basis)
        for start in range(0, len(candidates), 40):
            ix = candidates[start:start+40]
            x = motion[:, ix, :].astype('d').reshape(frames, -1)
            coeff = proj @ x
            centre = coeff[0].astype('<f4')
            step = np.maximum(np.abs(coeff[1:]).max(axis=0) / 32767, 1e-14).astype('<f4')
            q = np.rint(coeff[1:] / step).astype('<i2')
            error = (basis[:, 1:] @ q * step + centre - x).reshape(frames, len(ix), 12)
            accept = np.max(np.abs(error), axis=(0, 2)) < 6e-5
            pending[ix[accept]] = False
            if np.any(accept):
                out.header(accept.sum(), len(omega))
                out.data(omega, '<f8')
                out.data(ids[ix[accept]], '<u4')
                for data in (centre, step):
                    out.data(data.reshape(-1, 12)[accept], '<f4')
                out.data(q.T.reshape(len(ix), 12, -1)[accept], '<i2')
        candidates = candidates[pending[candidates]]
        if not len(candidates):
            break
    out.header(0)
    return np.flatnonzero(pending)


def _rotation(a):
    """Fold uniform positive scale into quaternion length. Keep shear and
    nonuniform scales as full 3x3 matrices. The row order here and in JS is
    the source's flattened column order, so no transpose is required.
    """
    r = a[:, :9].reshape(-1, 3, 3).astype('d')
    g = r @ r.transpose(0, 2, 1)
    scale = g[:, 0, 0]
    if (np.all(scale > 0) and
            np.all(np.abs(g - scale[:, None, None]*np.eye(3)) <= 3e-6*scale[:, None, None])
            and np.all(np.linalg.det(r) > 0)):
        x, y, z = (r / np.sqrt(scale)[:, None, None]).transpose(1, 2, 0)
        # Choose the longest column of 4*q*q^T. This stays well-conditioned
        # for 180 degree rotations where the scalar component vanishes.
        xx, xy, xz = x
        yx, yy, yz = y
        zx, zy, zz = z
        m = np.array([[1+xx+yy+zz, zy-yz, xz-zx, yx-xy],
                      [zy-yz, 1+xx-yy-zz, xy+yx, xz+zx],
                      [xz-zx, xy+yx, 1-xx+yy-zz, yz+zy],
                      [yx-xy, xz+zx, yz+zy, 1-xx-yy+zz]])
        q = m.transpose(2, 0, 1)[np.arange(len(a)), m.diagonal().argmax(axis=1)]
        q *= (scale**.25 / np.linalg.norm(q, axis=1))[:, None]
        # Pick equivalent signs continuously to keep deltas small.
        q[1:] *= np.cumprod(np.where((q[:-1]*q[1:]).sum(axis=1) < 0, -1, 1))[:, None]
    else:
        q = a[:, :9]
    step = np.float32(max(np.max(np.abs(q)) / 32767, 1e-14))
    return step, np.rint(q / step).astype('<i2')


def _rigids(out, cache):
    raw = np.memmap(cache / 'anim.bin', mode='r', dtype='<u4')
    count = int(raw[0])
    frames = ((len(raw)-1) // (13*count) if count else
              (cache / 'cameras.bin').stat().st_size // 128)
    if len(raw) != 1 + frames * count * 13 or not 0 < frames <= 65535:
        raise ValueError('Invalid animation dimensions')
    a = raw[1:].reshape(frames, count, 13)
    ids = a[0, :, 0]
    if len(np.unique(ids)) != count or not np.all(a[:, :, 0] == ids):
        raise ValueError('Animation requires a complete cache, not a review subset')
    cuts = [int(x) for x in (cache / 'cuts.txt').read_text().split()]
    out.header(frames, len(cuts))
    out.data(cuts, '<u4')
    values = a[:, :, 1:].view('<f4')
    if count and frames >= 256:
        live = _waves(out, ids, values)
    else:
        out.header(0)
        live = range(count)
    seen = {}
    out.header(len(live))
    for j in live:
        motion = np.ascontiguousarray(values[:, j, :])
        key = _digest(motion)
        if key in seen:
            out.header(ids[j], seen[key])
            continue
        seen[key] = ids[j]
        out.header(ids[j], ids[j])
        # Trim holds before encoding. Repeated poses inside the moving part
        # (e.g. walks and breathing) share a table, not more keyframes.
        changed = np.flatnonzero(np.any(motion[1:] != motion[:-1], axis=1))
        start = changed[0] if changed.size else 0
        end = changed[-1]+2 if changed.size else 1
        motion = motion[start:end]
        first, lookup = _unique(motion)
        poses = motion[first]
        step, q = _rotation(poses)
        out.header(start, len(lookup), len(poses), q.shape[1])
        out.data([step], '<f4')
        if len(poses) != len(lookup):
            out.tape(lookup.astype('<u2')[:, None])
        out.tape(q)
        # Z includes intentional hides several hundred metres underground.
        out.tape(np.rint(poses[:, 9:] * 65536).astype('<i4'))


def _positions(out, p):
    """Small face gestures share a few independent deformations. Retain a
    basis only when it saves space and its worst-case residual is tiny.
    """
    x = p.reshape(len(p), -1).astype('d')
    centre = x.mean(axis=0)
    delta = x - centre
    if len(p) >= 10:
        _, vec = np.linalg.eigh(delta @ delta.T)
        k = min(16, len(p)//3)
        weights = vec[:, -k:][:, ::-1]
        shapes = weights.T @ delta
        # Choose the smallest table whose discarded tail stays below 4 µm.
        bound = np.max(np.abs(weights), axis=0) * np.max(np.abs(shapes), axis=1)
        rank = int(np.count_nonzero(bound > 1e-6))
        rank = max(1, rank)
        if np.max(np.abs(delta - weights[:, :rank] @ shapes[:rank])) < 4e-6:
            step = np.maximum(np.max(np.abs(shapes[:rank]), axis=1) / 32767, 1e-14)
            q = np.rint(shapes[:rank] / step[:, None]).astype('<i2')
            coeff = (weights[:, :rank] * step).astype('<f4')
            if np.max(np.abs(coeff.astype('d') @ q - delta)) < 8e-6:
                out.header(rank)
                out.data(centre, '<f4')
                out.data(coeff, '<f4')
                out.data(q.T, '<i2')
                return
    # Complex motion (clothing, fins) is cheaper as sampled coordinates.
    lo = p.min(axis=(0, 1))
    span = p.max(axis=(0, 1)) - lo
    step = np.maximum(span/65534, min(6e-5, float(span.max())*4e-5))
    step = np.maximum(step, 1e-9)
    out.header(0)
    out.data(lo, '<f4')
    out.data(step, '<f4')
    out.tape(np.rint((p - lo) / step).astype('<u2'))


def _morphs(out, cache, indices):
    seen = {}
    with (cache/'morph.bin').open('rb') as pos, (cache/'morph-normal.bin').open('rb') as nrm:
        total, = unpack('<I', pos.read(4))
        for _ in range(total):
            mesh, steps, period, corners = unpack('<4I', pos.read(16))
            if not 0 < steps <= 65535 or not period:
                raise ValueError(f'Invalid animation period for mesh {mesh}')
            size = steps * corners * 3
            if mesh not in indices:
                pos.seek(size*4, 1)
                nrm.seek(size, 1)
                continue
            idx = np.asarray(indices[mesh]).ravel()
            if not len(idx) or idx.dtype.kind not in 'iu' or idx.min() < 0 or idx.max() >= corners:
                raise ValueError(f'Bad corner indices for morph mesh {mesh}')
            # Canonical corner order improves spatial locality and makes
            # identical walks reusable even across different material IDs.
            order = np.argsort(idx)
            p = np.fromfile(pos, '<f4', size).reshape(steps, corners, 3)[:, idx[order]].copy()
            n = np.fromfile(nrm, 'i1', size).reshape(steps, corners, 3)[:, idx[order]].copy()
            key = steps, period, len(idx), _digest(p, n)
            ref = seen.setdefault(key, mesh)
            out.header(mesh, ref, len(idx))
            out.data(order, '<u2' if len(idx) <= 65536 else '<u4')
            if ref != mesh:
                continue
            first, lookup = _unique(np.concatenate([p.view('u1'), n.view('u1')], axis=2))
            out.header(steps, period, len(first))
            if len(first) < steps:
                out.data(lookup, '<u2')
            _positions(out, p[first])
            # The Metal source normals are signed bytes. Keep their precision.
            out.tape(n[first])
    out.header(0xffffffff)


def write(cache: Path, dest: Path, indices: dict[int, np.ndarray]):
    """Write only tracks.bin. Mesh IDs and instance IDs are never renumbered."""
    with (dest/'tracks.bin').open('wb') as fp:
        fp.write(b'TRK1')
        out = Writer(fp)
        _rigids(out, cache)
        _morphs(out, cache, indices)

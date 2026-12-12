"""Export object-space shape keys in exactly the corner order of tri.bin.

The animation in cast.py consists of absolute keys with a linear eval_time
track. Washing in hamlet.py uses relative keys driven by two oscillations.
Neither requires advancing Blender's clock or rebuilding the dependency graph.
"""
from pathlib import Path
from struct import pack
import numpy as np


def positions(block):
    xyz = np.empty((len(block.data), 3), dtype='<f4')
    block.data.foreach_get('co', xyz.ravel())
    return xyz


def curves(keys):
    ad = keys.animation_data
    if ad is None or ad.action is None:
        return {}
    strip = ad.action.layers[0].strips[0]
    return {c.data_path: c for c in strip.channelbag(ad.action_slot).fcurves}


def absolute_samples(keys, anim):
    """Return the exact period, excluding the duplicate pose at the end."""
    track = anim['eval_time']
    cycle = round(track.keyframe_points[-1].co.x - track.keyframe_points[0].co.x)
    poses = [positions(b) for b in keys.key_blocks]
    steps = len(poses) - 1
    if min(cycle, steps) < 1:
        raise ValueError(f'Empty morph track: {keys.name}')
    if steps >= 10:
        return cycle, poses[:-1]
    # Densify the slow breathing poses. Blender KEY_CARDINAL uses c = .71.
    result = []
    for i in range(steps):
        a, b, c, d = poses[max(0,i-1)], poses[i], poses[i+1], poses[min(steps,i+2)]
        result.extend((b, .5*(b+c) + .08875*(b+c-a-d)))
    return cycle, result


def cloth_samples(keys, anim):
    """Wrap a short interval of the two quasi-periodic gusts in a seamless loop."""
    base = positions(keys.reference_key)
    deltas = [(anim[b.path_from_id('value')], positions(b)-positions(b.relative_key))
              for b in keys.key_blocks[1:] if not b.mute and b.path_from_id('value') in anim]
    # Three short gusts, two long ones. Close their residual offset gradually.
    cycle, steps = 159, 16
    samples = []
    for j in range(steps):
        s = j/steps
        xyz = base.copy()
        for curve, delta in deltas:
            offset = curve.evaluate(cycle + 1)-curve.evaluate(1)
            weight = curve.evaluate(1+cycle*s) - s*offset
            xyz += delta * np.clip(weight, 0., 1.)
        samples.append(xyz)
    return cycle, samples


class Morphs:
    """Write one record per deforming mesh, reused by all of its instances."""
    def __init__(self, directory):
        self.path = Path(directory) / 'morph.bin'
        self.normals = Path(directory) / 'morph-normal.bin'
        self.normals.write_bytes(b'')
        self.seen = set()
        self.path.write_bytes(pack('<I', 0))

    def add(self, obj, mesh_id, depsgraph):
        if mesh_id in self.seen or obj.type != 'MESH':
            return
        keys = obj.data.shape_keys
        if not keys:
            return
        anim = curves(keys)
        if not anim or ('eval_time' not in anim and not keys.use_relative):
            return
        mesh = obj.evaluated_get(depsgraph).data
        if len(mesh.vertices) != len(keys.reference_key.data):
            raise ValueError(f'Animated mesh topology changed: {obj.name}')
        mesh.calc_loop_triangles()
        corners = np.empty(len(mesh.loop_triangles)*3, dtype=np.int32)
        mesh.loop_triangles.foreach_get('vertices', corners)
        cycle, frames = (cloth_samples if keys.use_relative else absolute_samples)(keys, anim)
        # Use the evaluated topology for each deformation. At grazing angles
        # a static normal map leaves hands and moving sleeves visibly faceted.
        smooth = np.empty(len(mesh.polygons),dtype=bool)
        polys = np.empty(len(mesh.loop_triangles),dtype='i')
        mesh.polygons.foreach_get('use_smooth',smooth)
        mesh.loop_triangles.foreach_get('polygon_index',polys)
        flat = ~smooth[polys]
        with self.path.open('ab') as f, self.normals.open('ab') as normal_out:
            f.write(pack('<4I', mesh_id, len(frames), cycle, len(corners)))
            for frame in frames:
                points = frame[corners]
                points.tofile(f)
                a,b,c = points.reshape((-1,3,3)).transpose((1,0,2))
                fn = np.cross(b-a,c-a)
                # Weight by triangle area and accumulate on each shared vertex.
                vn = np.asarray([np.bincount(corners,weights=n.repeat(3),minlength=len(frame))
                                 for n in fn.T], dtype='f').T
                n = vn[corners]
                if np.any(flat):
                    n.reshape((-1,3,3))[flat] = fn[flat,None,:]
                n /= np.maximum(1.e-15,np.linalg.norm(n,axis=1,keepdims=True))
                np.rint(n*127.).astype(np.int8).tofile(normal_out)
        self.seen.add(mesh_id)

    def finish(self):
        with self.path.open('r+b') as f:
            f.write(pack('<I', len(self.seen)))

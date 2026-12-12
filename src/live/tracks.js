// TRK1 is written by blender/web/tracks.py. Keep the sampled matrices and
// morphs quantized in the transport buffer, even when seeking out of order.
const decoded = new WeakSet()

class Reader {
  constructor(buffer) {
    this.buffer = buffer
    this.ready = decoded.has(buffer)
    this.offset = 0
    this.view = new DataView(buffer)
    this.scratch = new ArrayBuffer(0)
  }

  uint() {
    const n = this.view.getUint32(this.offset, true)
    this.offset += 4
    return n
  }

  take(Type, length) {
    const data = new Type(this.buffer, this.offset, length)
    this.offset += (data.byteLength + 3) & ~3
    return data
  }

  // Invert byte shuffling, cumulative differences and the time/channel
  // transpose once. Only one tape at a time needs temporary storage.
  tape(Type, rows, cols) {
    const count = rows * cols
    const target = this.take(Type, count)
    if (this.ready) return target
    const bytes = new Uint8Array(this.buffer, target.byteOffset, target.byteLength)
    if (this.scratch.byteLength < bytes.length) {
      this.scratch = new ArrayBuffer(2 ** Math.ceil(Math.log2(bytes.length)))
    }
    const tmp = new Type(this.scratch, 0, count)
    let k = 0
    for (let i = 0; i < cols; ++i) {
      let sum = 0
      for (let j = i; j < count; j += cols, ++k) {
        let d = bytes[k]
        if (Type.BYTES_PER_ELEMENT >= 2) d |= bytes[count + k] << 8
        if (Type.BYTES_PER_ELEMENT === 4) {
          d |= (bytes[2 * count + k] << 16) | (bytes[3 * count + k] << 24)
        }
        sum = (sum + d) | 0
        tmp[j] = sum
      }
    }
    target.set(tmp)
    return target
  }
}

function readWaves(input) {
  const groups = []
  for (let count = input.uint(); count; count = input.uint()) {
    const size = input.uint()
    const omega = new Float64Array(size)
    for (let i = 0; i < size; ++i) {
      omega[i] = input.view.getFloat64(input.offset, true)
      input.offset += 8
    }
    groups.push({
      omega, basis: new Float64Array(2 * size),
      ids: input.take(Uint32Array, count),
      centre: input.take(Float32Array, 12 * count),
      step: input.take(Float32Array, 12 * count),
      q: input.take(Int16Array, 12 * count * 2 * size)
    })
  }
  return groups
}

function readPoses(input) {
  const count = input.uint()
  const poses = []
  const copies = []
  for (let i = 0; i < count; ++i) {
    const id = input.uint()
    const ref = input.uint()
    if (ref !== id) {
      copies.push(id * 12, ref * 12)
      continue
    }
    const start = input.uint()
    const span = input.uint()
    const n = input.uint()
    const width = input.uint()
    const step = input.take(Float32Array, 1)[0]
    const lookup = span === n ? null : input.tape(Uint16Array, span, 1)
    poses.push({
      offset: 12 * id, start, last: span - 1, lookup, step, width,
      rot: input.tape(Int16Array, n, width),
      xyz: input.tape(Int32Array, n, 3)
    })
  }
  return { poses, copies }
}

function readShapes(input) {
  const data = new Map()
  for (let id = input.uint(); id !== 0xffffffff; id = input.uint()) {
    const ref = input.uint()
    const count = input.uint()
    // Output vertex for each corner in canonical order.
    const order = input.take(count <= 65536 ? Uint16Array : Uint32Array, count)
    if (id !== ref) {
      data.set(id, { ...data.get(ref), order })
      continue
    }
    const steps = input.uint()
    const period = input.uint()
    const n = input.uint()
    const lookup = steps === n ? null : input.take(Uint16Array, steps)
    const rank = input.uint()
    const size = 3 * count
    const origin = input.take(Float32Array, rank ? size : 3)
    const scale = input.take(Float32Array, rank ? rank * n : 3)
    const points = rank ? input.take(Int16Array, rank * size) : input.tape(Uint16Array, n, size)
    const normals = input.tape(Int8Array, n, size)
    data.set(id, { order, steps, period, lookup, rank, size, origin, scale,
      points, normals, weights: new Float64Array(rank) })
  }
  return data
}

// Evaluate both discrete source frames, then interpolate the *matrices*.
// This matches the renderer even for frames with very fast motion.
function waveFrame(group, f, t, dst) {
  const { omega, basis, ids, centre, step, q } = group
  for (let j = 0; j < omega.length; ++j) {
    const theta = omega[j] * (f + 1)
    const s = Math.sin(theta)
    const c = Math.cos(theta)
    basis[j] = t ? s + t * (Math.sin(theta + omega[j]) - s) : s
    basis[omega.length + j] = t ? c + t * (Math.cos(theta + omega[j]) - c) : c
  }
  let k = 0
  for (let i = 0; i < ids.length; ++i) {
    const offset = ids[i] * 12
    for (let j = 0; j < 12; ++j, ++k) {
      let sum = 0
      if (step[k] > 1.1e-14) {
        const start = k * basis.length
        // Quadratic and cubic fits contain 40 and 128 coefficients.
        for (let b = 0; b < basis.length; b += 4) {
          sum += q[start + b] * basis[b] + q[start + b + 1] * basis[b + 1]
               + q[start + b + 2] * basis[b + 2] + q[start + b + 3] * basis[b + 3]
        }
      }
      dst[offset + j] = centre[k] + step[k] * sum
    }
  }
}

// Unnormalized quaternions carry uniform scale in their squared length.
function quaternion(q, i, step, dst, p) {
  const w = q[i] * step
  const x = q[i + 1] * step
  const y = q[i + 2] * step
  const z = q[i + 3] * step
  dst[p]     = w * w + x * x - y * y - z * z
  dst[p + 1] = 2 * (x * y - w * z)
  dst[p + 2] = 2 * (x * z + w * y)
  dst[p + 3] = 2 * (x * y + w * z)
  dst[p + 4] = w * w - x * x + y * y - z * z
  dst[p + 5] = 2 * (y * z - w * x)
  dst[p + 6] = 2 * (x * z - w * y)
  dst[p + 7] = 2 * (y * z + w * x)
  dst[p + 8] = w * w - x * x - y * y + z * z
}

function poseFrame(track, frame, dst, temp) {
  const { offset, start, last, lookup, step, width, rot, xyz } = track
  const f = Math.min(last, Math.max(0, frame - start))
  const i = f | 0
  const t = f - i
  const a = lookup ? lookup[i] : i
  const b = t ? (lookup ? lookup[i + 1] : i + 1) : a
  if (width === 4) {
    quaternion(rot, 4 * a, step, dst, offset)
    if (a !== b) {
      quaternion(rot, 4 * b, step, temp, 0)
      for (let j = 0; j < 9; ++j) dst[offset + j] += t * (temp[j] - dst[offset + j])
    }
  } else {
    for (let j = 0; j < 9; ++j) {
      const base = rot[9 * a + j]
      dst[offset + j] = (base + t * (rot[9 * b + j] - base)) * step
    }
  }
  for (let j = 0; j < 3; ++j) {
    const base = xyz[3 * a + j]
    dst[offset + j + 9] = (base + t * (xyz[3 * b + j] - base)) / 65536
  }
}

function shapeFrame(shape, frame, dst, normal) {
  const { period, steps, lookup, rank, size, points, normals, order, origin, scale, weights } = shape
  const step = (frame % period) * steps / period
  const i = step | 0
  const j = (i + 1) % steps
  const t = step - i
  const a = lookup ? lookup[i] : i
  const b = lookup ? lookup[j] : j
  for (let k = 0; k < rank; ++k) {
    const w = scale[a * rank + k]
    weights[k] = w + t * (scale[b * rank + k] - w)
  }
  const start = size * a
  const end = size * b
  const f0 = (1 - t) / 127
  const f1 = t / 127
  // Keep face weights out of the hot loop for ordinary sampled vertices.
  if (rank) {
    for (let row = 0, v = 0, k = 0; row < order.length; ++row) {
      const offset = 3 * order[row]
      for (let axis = 0; axis < 3; ++axis, ++v) {
        let p = origin[v]
        for (let j = 0; j < rank; ++j) p += points[k++] * weights[j]
        dst[offset + axis] = p
        normal[offset + axis] = f0 * normals[start + v] + f1 * normals[end + v]
      }
    }
    return
  }
  const x = origin[0], y = origin[1], z = origin[2]
  const sx = scale[0], sy = scale[1], sz = scale[2]
  for (let row = 0, u = start, w = end; row < order.length; ++row, u += 3, w += 3) {
    const offset = 3 * order[row]
    const px = points[u], py = points[u + 1], pz = points[u + 2]
    dst[offset] = x + sx * (px + t * (points[w] - px))
    dst[offset + 1] = y + sy * (py + t * (points[w + 1] - py))
    dst[offset + 2] = z + sz * (pz + t * (points[w + 2] - pz))
    normal[offset] = f0 * normals[u] + f1 * normals[w]
    normal[offset + 1] = f0 * normals[u + 1] + f1 * normals[w + 1]
    normal[offset + 2] = f0 * normals[u + 2] + f1 * normals[w + 2]
  }
}

/**
 * Take ownership of an uncompressed tracks.bin ArrayBuffer. Decoding mutates
 * the buffer in place. Output arrays stay caller-owned and can be reused.
 * All methods are stateless with respect to time, including at shot cuts.
 */
export function readTracks(buffer) {
  const input = new Reader(buffer)
  if (input.uint() !== 0x314b5254) throw new Error('Unsupported Blender animation data')
  const frames = input.uint()
  const cuts = new Uint8Array(frames + 1)
  for (let n = input.uint(); n > 0; --n) cuts[input.uint() - 1] = 1
  const groups = readWaves(input)
  const { poses, copies } = readPoses(input)
  const shapes = readShapes(input)
  if (input.offset !== buffer.byteLength) throw new Error('Invalid Blender animation length')
  input.scratch = null
  decoded.add(buffer) // Reinitializing WebGL with the same buffer is safe.
  const temp = new Float64Array(9)

  function time(frame) {
    const f = Math.min(frames - 1, Math.max(0, frame - 1))
    return cuts[(f | 0) + 1] ? (f | 0) : f
  }

  function animate(frame, matrices) {
    const f = time(frame)
    const i = f | 0
    for (const group of groups) waveFrame(group, i, f - i, matrices)
    for (const pose of poses) poseFrame(pose, f, matrices, temp)
    for (let k = 0; k < copies.length; k += 2) {
      const to = copies[k]
      const from = copies[k + 1]
      for (let j = 0; j < 12; ++j) matrices[to + j] = matrices[from + j]
    }
  }

  function deform(frame, meshId, positions, normals) {
    const shape = shapes.get(meshId)
    if (shape) shapeFrame(shape, time(frame), positions, normals)
  }

  return { animate, deform, morphIds: new Set(shapes.keys()) }
}

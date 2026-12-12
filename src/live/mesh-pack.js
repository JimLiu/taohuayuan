// Reversible transport for blender/web/pack.py's 56-byte header, packed
// 20-byte vertices and three aligned index lists. Only the body is folded.
// A record can cross a download boundary. Transform the complete buffer once.
export const transportVersion = 'mesh-gzip-v1'

function* transform(buffer, decode) {
  const bytes = new Uint8Array(buffer)
  const view = new DataView(buffer)
  let scratch = new Uint8Array()
  let pos = 0

  function* transpose(count, stride) {
    const size = count * stride
    if (scratch.length < size) scratch = new Uint8Array(2 ** Math.ceil(Math.log2(size)))
    scratch.set(bytes.subarray(pos, pos + size))
    for (let j = 0; j < stride; ++j) {
      const start = count * j
      if (decode) {
        for (let i = 0, k = pos+j; i < count; ++i, k += stride) bytes[k] = scratch[start+i]
      } else {
        for (let i = 0, k = j; i < count; ++i, k += stride) bytes[pos+start+i] = scratch[k]
      }
      if (count >= 32768) yield
    }
  }

  function delta(words, offset, stride) {
    let last = 0
    if (decode) {
      for (let i = offset; i < words.length; i += stride) {
        const z = words[i]
        last = (last + ((z >>> 1) ^ -(z & 1))) | 0
        words[i] = last
      }
    } else {
      const sign = 32 - 8 * words.BYTES_PER_ELEMENT
      for (let i = offset; i < words.length; i += stride) {
        const x = words[i]
        const d = ((x - last) << sign) >> sign
        words[i] = (d << 1) ^ (d >> 31)
        last = x
      }
    }
  }

  while (pos < bytes.length) {
    if (pos + 56 > bytes.length) throw Error('网格头不完整')
    const Index = (view.getUint32(pos+4, true) & 2) ? Uint32Array : Uint16Array
    const width = Index.BYTES_PER_ELEMENT
    const n = view.getUint32(pos+8, true)
    let count = 0
    for (let j = 12; j <= 20; j += 4) {
      const len = view.getUint32(pos+j, true)
      count += len + (width === 2 ? (len & 1) : 0)
    }
    pos += 56
    if (pos + 20*n + width*count > bytes.length) throw Error('网格数据不完整')
    if (decode) yield* transpose(n, 20)
    // Use the exact bit patterns, including both half-precision UV fields.
    const vertex = new Uint16Array(buffer, pos, n*10)
    for (const j of [0,1,2,8,9]) {
      delta(vertex, j, 10)
      if (n >= 32768) yield
    }
    if (!decode) yield* transpose(n, 20)
    pos += 20*n
    if (decode) yield* transpose(count, width)
    delta(new Index(buffer, pos, count), 0, 1)
    if (!decode) yield* transpose(count, width)
    pos += width*count
    yield
  }
}

// The build runs synchronously and verifies the reverse operation.
export function meshPack(buffer, decode = false) {
  const task = transform(buffer, decode)
  while (!task.next().done) { /* exhaust the transform */ }
}

// Give input, painting and concurrent downloads regular turns, including on
// older engines without scheduler.yield(). No second full geometry buffer.
export async function unpackMeshes(buffer, signal) {
  const task = transform(buffer, true)
  while (true) {
    if (signal.aborted) throw signal.reason
    const end = performance.now() + 5
    do {
      if (task.next().done) return
    } while (performance.now() < end)
    if (globalThis.scheduler?.yield) await globalThis.scheduler.yield()
    else await new Promise(resolve => setTimeout(resolve, 0))
  }
}

// Straight-alpha RGBA. The 1280x288 patch sits at (320,792) in a 1080p image.
// Optional arguments: first frame (1-based) and number of frames to stream.
globalThis.window = {}
await import('../../film/ink.js')
const first = Number(process.argv[2] ?? 1)
const count = Number(process.argv[3] ?? (5953 - first))
if (!Number.isInteger(first) || !Number.isInteger(count) || first < 1 || count < 1 || first+count > 5953) {
  throw Error('Expected a 1-based range within frames 1..5952')
}
if (process.stdout.isTTY) throw Error('Pipe the RGBA stream to ffmpeg or a file')

const stride = 1280 * 4
const patch = Buffer.alloc(stride * 288)
const target = {
  width: 1920, height: 1080, clientWidth: 1920,
  getContext: () => ({
    clearRect() { patch.fill(0) },
    createImageData(width, height) {
      return { width, height, data:new Uint8ClampedArray(width*height*4) }
    },
    putImageData({width, height, data}, x, y) {
      x -= 320
      y -= 792
      if (x < 0 || y < 0 || x+width > 1280 || y+height > 288) {
        throw Error('The ink falls outside the overlay area')
      }
      const source = Buffer.from(data.buffer)
      for (let row = 0; row < height; ++row) {
        source.copy(patch, stride*(y+row)+4*x, row*width*4, (row+1)*width*4)
      }
    }
  })
}
const ink = window.WulingInk(target)
for (let frame = first; frame < first + count; ++frame) {
  ink.draw((frame - 1) / 24)
  // A write callback guarantees that reuse cannot modify a queued frame.
  await new Promise((resolve,reject) => process.stdout.write(patch, err => err ? reject(err) : resolve()))
}

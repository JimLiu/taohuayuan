// Shared, synchronous raster compositor for <canvas> and the RGBA movie pipe.
// 'lines' holds [SRT ID, complete phrase, fade-in start, fade-out end,
//                [spoken start, spoken end, ...] for the Han glyphs].
function makeLettering(lines, alphabet, side, source) {
  const ease = x => x <= 0 ? 0 : x >= 1 ? 1 : x*x*(3-2*x)
  const punctuation = { '，':.41, '。':.44, '、':.33, '：':.37, '“':.38, '”':.38 }
  let atlas

  function unpack() {
    const bytes = atob(source)
    atlas = new Uint8Array(alphabet.length * side * side)
    let p = 0
    for (let i = 0; i < bytes.length; ++i) {
      const n = bytes.charCodeAt(i)
      if (n < 64) atlas[p++] = Math.round(n * 255 / 63)
      else if (n < 128) {
        atlas.fill(255, p, p+n-63)
        p += n-63
      } else p += n-127
    }
    source = ''
    if (p !== atlas.length) throw Error('字幕字形不完整')
  }

  // Area-filter the brush contours at the actual pixel size. Do this only
  // when a new glyph first appears, never during its colour animation.
  function print(letter, n) {
    const origin = alphabet.indexOf(letter) * side * side
    const span = side / n
    const temp = new Float32Array(n * side)
    const shape = new Uint8Array(n * n)
    for (let i = 0; i < n; ++i) {
      const lo = i * span
      const hi = Math.min(side, (i+1) * span)
      for (let k = Math.floor(lo); k < hi; ++k) {
        const w = (Math.min(hi, k+1)-Math.max(lo, k)) / span
        for (let j = 0; j < side; ++j) temp[j*n+i] += atlas[origin+j*side+k] * w
      }
    }
    const density = .94 - .19*ease((38-n)/26)
    for (let i = 0; i < n; ++i) {
      const lo = i * span
      const hi = Math.min(side, (i+1) * span)
      for (let j = 0; j < n; ++j) {
        let value = 0
        for (let k = Math.floor(lo); k < hi; ++k) {
          value += temp[k*n+j] * (Math.min(hi, k+1) - Math.max(lo, k))
        }
        shape[i*n+j] = Math.round(255 * Math.min(1, value / (255 * span))**density)
      }
    }
    return shape
  }

  // Separable blur using transposed rows. The halo follows the lettering
  // rather than imposing a visible subtitle rectangle on the photography.
  function blur(src, tmp, dst, width, height, radius) {
    const r = Math.max(1, Math.round(radius))
    const scale = 1 / (2*r+1)
    function pass(input, output, w, h) {
      for (let y = 0; y < h; ++y) {
        let sum = 0
        const begin = y*w
        for (let x = 0; x < r; ++x) sum += input[begin+x]
        for (let x = 0; x < w; ++x) {
          if (x+r < w) sum += input[begin+x+r]
          if (x > r) sum -= input[begin+x-r-1]
          output[x*h+y] = sum * scale
        }
      }
    }
    pass(src, tmp, width, height)
    pass(tmp, dst, height, width)
  }

  function letterPixels(mask, n, x, y, width, field) {
    let count = 0
    for (const a of mask) if (a) ++count
    const pixels = new Int32Array(count)
    const ink = new Float32Array(count)
    const edge = new Float32Array(count)
    const grain = new Float32Array(count)
    for (let j = 0, k = 0; j < n; ++j) {
      for (let i = 0; i < n; ++i) {
        const a = mask[j*n+i]
        if (!a) continue
        const at = (y+j)*width+x+i
        field[at] = a / 255
        // Fixed fibres stay attached to the strokes while scrubbing or
        // pausing. Only the front of the wet wash changes with time.
        const seed = Math.imul(at ^ (at >>> 9), 0x9e3779b1)
        const fibre = (seed >>> 24)/255 - .5
        pixels[k] = 4*at
        ink[k] = a/255
        edge[k] = (.39*i + .57*j) / n + fibre*.092 + .037*Math.sin(32*j/n)
        grain[k] = j/n + .27*fibre
        ++k
      }
    }
    return { pixels, ink, edge, grain }
  }

  function compose(canvas, context, line, cache) {
    const [id, text, start, end, spoken] = line
    const w = canvas.width, h = canvas.height
    const css = canvas.clientWidth || w
    const wide = id === 40 || id === 11
    const night = id >= 22 && id <= 29
    const step = wide ? 1.15 : 1.057
    const letters = [...text]
    const advances = letters.map(c => punctuation[c] || step)
    const length = advances.reduce((a,b) => a+b, 0)
    // Single-line title safe area also covers a narrow phone in portrait.
    // Bound by *one* long-line width on portrait screens. Short phrases
    // must not suddenly expand each time the number of characters changes.
    let em = Math.min(.0615*w, Math.max(.055*h, Math.min(20, css*.066)*w/css))
    if (wide) em *= 1.04
    const n = Math.max(1, Math.round(Math.min(em, .90*w/(length+.85), .095*h)))
    if (cache.size !== n) {
      cache.size = n
      cache.tiles.clear()
    }
    const width = Math.min(w, Math.ceil((length + 3.8)*n))
    const height = Math.min(h, Math.ceil(4.1*n))
    const x = Math.round((w-width)/2)
    const y = Math.max(0, Math.min(h - height, Math.round((h>w ? .835 : .875)*h - height/2)))
    const image = context.createImageData(width, height)
    const base = new Uint8ClampedArray(image.data.length)
    const field = new Float32Array(width*height)
    const glyphs = []
    // Optically hang the final stop outside the centred Han run.
    let pen = (width - (length - advances[advances.length-1]*.66)*n)/2
    let cursor = 0
    for (let i = 0; i < letters.length; ++i) {
      const c = letters[i]
      const a = advances[i]*n
      if (!cache.tiles.has(c)) cache.tiles.set(c, print(c, n))
      const left = Math.round(pen + (a-n)/2)
      const top = Math.round((height-n)/2)
      const glyph = letterPixels(cache.tiles.get(c), n, left, top, width, field)
      if (!punctuation[c]) {
        glyph.from = spoken[cursor++]
        glyph.to = spoken[cursor++]
      }
      glyph.progress = (i+.5)/letters.length
      glyphs.push(glyph)
      pen += a
    }

    const soft = new Float32Array(field.length)
    const tight = new Float32Array(field.length)
    const scratch = new Float32Array(field.length)
    blur(field, scratch, tight, width, height, .044*n)
    blur(tight, scratch, tight, width, height, .033*n)
    blur(field, scratch, soft, width, height, .16*n)
    blur(soft, scratch, soft, width, height, .175*n)
    const shadow = Math.round(.031*n)
    const level = night ? .135 : id === 9 || id === 10 ? .16 : .235
    const ground = night ? [21, 13, 9] : [11, 20, 18]
    const mist = new Float32Array(width)
    for (let u = 0; u < width; ++u) {
      const dist = Math.max(0, Math.abs(u-width/2)/n - length*.5 + .45)
      mist[u] = level * Math.exp(-.91*dist*dist)
    }
    for (let v = 0, p = 0; v < height; ++v) {
      const dy = (v-height/2)/n - .06
      const wash = Math.exp(-1.37*dy*dy)
      for (let u = 0; u < width; ++u, ++p) {
        const i = Math.max(0, p - shadow*width)
        const contact = Math.min(.82, 1.22*tight[i]+.66*soft[i])
        const a = 1 - (1-contact)*(1-mist[u]*wash)
        base[4*p] = ground[0]
        base[4*p+1] = ground[1]
        base[4*p+2] = ground[2]
        base[4*p+3] = 255*a
      }
    }
    const up = Math.min(id === 40 ? .72 : .47, Math.max(.16, spoken[0] - start + .10))
    const down = Math.min(id === 40 ? .90 : .49, Math.max(.155, end - spoken[spoken.length-1] + .08))
    return { image, base, glyphs, ground, x, y, start, end, up, down, night,
      wash:new Float32Array(width), length:length*n }
  }

  function paint(layer, time) {
    const { image, base, glyphs, ground, start, end, up, down, night } = layer
    const data = image.data
    const entering = (time - start) / up
    const leaving = (end - time) / down
    const fade = ease(entering) * ease(leaving)
    data.set(base)
    if (entering < 1) {
      // Let the soft contact shadow arrive with the ink, including on a
      // bright patch of water. No dark silhouette ahead of a letter.
      const { wash, length } = layer
      for (let x = 0; x < image.width; ++x) {
        const progress = Math.max(0, Math.min(1, .5 + (x-image.width/2)/length))
        wash[x] = fade * (.16 + .84*ease((entering-.5*progress)*3.16-.41))
      }
      for (let y = 0, k = 3; y < image.height; ++y) {
        for (let x = 0; x < image.width; ++x, k += 4) data[k] *= wash[x]
      }
    } else if (fade < 1) {
      for (let k = 3; k < data.length; k += 4) data[k] *= fade
    }
    for (const g of glyphs) {
      const { from, to, pixels, ink, edge, grain } = g
      // A broad, warm glint travels through the voiced syllables. In the
      // pauses even a long word returns to warm white without hanging.
      const voiced = from !== undefined
      const stop = voiced ? Math.max(from+.11, Math.min(to, from+.73)) : 0
      const warmth = voiced ? ease((time-from+.20)/.28) * ease((stop+.26-time)/.31) : 0
      const amount = voiced ? .956 + .039*ease((time-from+.27)/.48) : .97
      const sweep = (entering-.5*g.progress) * 3.16
      const tip = voiced ? (time-from+.1)/(stop-from+.2) : 0
      const red = night ? 249 : 255
      const green = night ? 243 : 251
      const blue = night ? 220 : 233
      for (let j = 0; j < pixels.length; ++j) {
        const p = pixels[j]
        const brushed = entering < 1 ? .16+.84*ease(sweep-.86*edge[j]) : 1
        const a = amount*ink[j]
        const b = a + (1-a)*base[p+3]/255
        const f = a / b
        const tone = grain[j]
        const gold = warmth * (.85 + .24*Math.max(0, 1 - 4*(tip-edge[j])**2))
        data[p] = ground[0] + f*(red + 4*gold - 5*tone - ground[0])
        data[p+1] = ground[1] + f*(green - 27*gold - 16*tone - ground[1])
        data[p+2] = ground[2] + f*(blue - 69*gold - 24*tone - ground[2])
        data[p+3] = fade*brushed*b*255
      }
    }
  }

  return function WulingInk(canvas) {
    if (!atlas) unpack()
    const context = canvas.getContext('2d')
    const cache = { tiles:new Map(), size:0 }
    let width = 0, height = 0, css = 0, row, layer, previous
    function clear() {
      if (layer) context.clearRect(layer.x, layer.y, layer.image.width, layer.image.height)
      layer = row = previous = undefined
    }
    function draw(seconds) {
      if (width !== canvas.width || height !== canvas.height || css !== canvas.clientWidth) {
        clear()
        width = canvas.width
        height = canvas.height
        css = canvas.clientWidth
      }
      if (width < 32 || height < 16 || !Number.isFinite(seconds)) return clear()
      if (previous === seconds) return
      if (!row || seconds < row[2] || seconds >= row[3]) {
        if (row) clear()
        for (const q of lines) {
          if (seconds < q[2]) return
          if (seconds < q[3]) {
            row = q
            layer = compose(canvas, context, row, cache)
            break
          }
        }
      }
      if (!layer) return
      paint(layer, seconds)
      context.putImageData(layer.image, layer.x, layer.y)
      previous = seconds
    }
    return { draw, clear }
  }
}

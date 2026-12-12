// Run from any directory with Node and a Swift toolchain on macOS.
// The generated file contains no external URLs, network or font requests.
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { strict as assert } from 'node:assert'
import { NARRATION } from '../../src/story/narration.js'
import { CHAPTERS } from '../../src/story/chapters.js'

const path = name => fileURLToPath(new URL(name, import.meta.url))
const read = name => readFileSync(path(name), 'utf8')
const han = c => /\p{Script=Han}/u.test(c)
const seconds = stamp => {
  const [h, m, s] = stamp.replace(',', '.').split(':').map(Number)
  return 3600*h + 60*m + s
}
const cues = read('./reading.srt').trim().split(/\r?\n\r?\n/).map((block, i) => {
  const [id, span, ...words] = block.split(/\r?\n/)
  const [start, end] = span.split(' --> ').map(seconds)
  assert.equal(+id, i + 1)
  return { id: +id, start, end, text: words.join('') }
})
const text = cues.map(q => q.text).join('')
assert.equal(cues.length, 40)
assert.equal(text, CHAPTERS.map(c => c.orig).join(''))
const times = NARRATION.flatMap(ch => ch.chars)
assert.equal(times.length, [...text].filter(han).length)

// A few word boundaries in the transcript include a long musical rest.
// Set the visible end of those syllables by ear. Values are seconds in
// the supplied, trimmed reading. Leave the independent SRT track intact.
const accents = {
  1: { 1:[4.49,4.78], 2:[4.78,5.06], 3:[5.06,5.48], 4:[6.98,7.36], 5:[7.36,7.66], 6:[7.66,8.13] },
  2: { 3:[14.70,15.02], 4:[15.02,15.31], 5:[15.31,15.56], 6:[15.56,15.94] },
  3: { 4:[20.08,20.47] },
  5: { 4:[34.05,34.46] },
  6: { 0:[40.4,40.8], 1:[40.8,41.16], 4:[43.56,43.82], 5:[43.82,44.05], 6:[44.05,44.26], 7:[44.26,44.68] },
  7: { 0:[47.44,47.75], 1:[47.75,48.03], 2:[48.03,48.40], 3:[48.40,48.96] },
  9: { 3:[60.12,60.39], 4:[60.39,60.67], 5:[60.67,61.12] },
  16: { 4:[117.75,118.03], 5:[118.03,118.24], 6:[118.24,118.52] },
  22: { 1:[143.12,143.54] },
  25: { 4:[159.52,159.94] },
  26: { 4:[162.79,163.08] },
  27: { 1:[167.04,167.40] },
  30: { 4:[186.91,187.32], 5:[188.65,189.10] },
  35: { 3:[216.16,216.52] },
  36: { 1:[219.04,219.45], 2:[220.87,221.28] },
  38: { 5:[231.11,231.53] },
  39: { 0:[233.53,233.98], 1:[233.98,234.44] },
  40: { 0:[239.83,240.32], 1:[241.08,241.4], 2:[241.4,241.9], 3:[241.9,242.37] }
}

// Split only at pronounced phrase breaks. Marks closing a clause travel
// with it, the opening quotation mark travels with the speaker's words.
const breaks = { 1:[5], 4:[5,10], 5:[6], 19:[5], 27:[10], 30:[6] }
let cursor = 0
const lines = []
for (const {id, start, end, text} of cues) {
  let startIndex = 0, word = 0
  for (const stop of [...(breaks[id] || []), text.length]) {
    const part = text.slice(startIndex, stop)
    const words = [...part].filter(han)
    const marks = words.map(() => {
      const raw = times[cursor++]
      const mark = accents[id]?.[word]
      ++word
      return mark || raw
    })
    const begin = startIndex ? marks[0][0] : start
    const last = marks.at(-1)[1]
    const finish = stop === text.length ? Math.min(end, last + .56) : last + .35
    lines.push({ id, text:part, begin, finish, marks })
    startIndex = stop
  }
}
assert.equal(lines.map(q => q.text).join(''), text)
assert.equal(cursor, times.length)
const fixed = n => Math.round(n*1000)/1000
for (let i = 0; i < lines.length; ++i) {
  const q = lines[i]
  const prev = lines[i-1]
  const last = q.marks.at(-1)[1]
  q.start = q.begin - (q.id === 40 ? .56 : .38)
  q.end = q.finish + (q.id === 40 ? .67 : .17)
  if (prev && prev.end > q.start) {
    const stop = prev.marks.at(-1)[1]
    prev.end = q.start = fixed(Math.min(q.begin - .04, (stop + q.begin) / 2))
  }
  assert(q.start < q.marks[0][0] && last <= q.end, q.text)
  for (const [j,[a,b]] of q.marks.entries()) {
    assert(b > a && (!j || a >= q.marks[j-1][1]), q.text)
  }
}
const script = lines.map(q => [q.id, q.text, fixed(q.start), fixed(q.end), q.marks.flat()])
const glyphs = [...new Set(text)].join('')
const size = 160
const temp = mkdtempSync(join(tmpdir(), 'wuling-lettering-'))
let pixels
try {
  pixels = execFileSync('swift', [
    '-module-cache-path', temp, path('glyphs.swift'), path('MaShanZheng-Regular.ttf'), String(size), glyphs
  ], { maxBuffer: 16 << 20 })
} finally {
  rmSync(temp, {recursive:true, force:true})
}
assert.equal(pixels.length, glyphs.length*size*size)
// Two lengths for clear and solid runs, six bits for fractional coverage.
const runs = []
for (let i = 0; i < pixels.length;) {
  const x = pixels[i++]
  if (x === 0 || x === 255) {
    const start = i - 1
    const limit = start + (x ? 64 : 128)
    while (i < limit && pixels[i] === x) ++i
    runs.push((x ? 64 : 128) + i - start - 1)
  } else {
    runs.push(Math.round(x*63/255))
  }
}
const encoded = Buffer.from(runs).toString('base64')
const contents = `// Generated by blender/lettering/build.mjs. The lettering is from Ma Shan Zheng.
/*
${read('OFL.txt').trim()}
*/
;(function () {
'use strict'
${read('player.js').trim()}

const lines = [
${script.map(row=>'  '+JSON.stringify(row)).join(',\n')}
]
window.WulingInk = makeLettering(lines, ${JSON.stringify(glyphs)}, ${size}, '${encoded}')
})()
`
writeFileSync(path('../../film/ink.js'), contents)
console.log(`${cues.length} cues, ${lines.length} phrases, ${cursor} characters, ${glyphs.length} unique glyphs, ${Buffer.byteLength(contents)} bytes`)

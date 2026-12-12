// Publish HTTP scene books from the portable script books. Parse only the
// literal wrappers emitted by pack.py. Never import or evaluate scene data.
import {createHash} from 'node:crypto'
import {mkdirSync, mkdtempSync, readFileSync, realpathSync, renameSync, rmSync, writeFileSync} from 'node:fs'
import {isAbsolute, join} from 'node:path'
import {gunzipSync, gzipSync} from 'node:zlib'
import {meshPack, transportVersion} from '../../src/live/mesh-pack.js'

const groups = ['world','textures','geometry','tracks']
const blockSize = 4 * 1024 * 1024
const prefix = 'window.WulingManifest='
const sha = bytes => createHash('sha256').update(bytes).digest()

function readBook(input, name) {
  const src = readFileSync(join(input,name), 'utf8').trim()
  if (!src.startsWith(prefix) || !src.endsWith(';')) throw Error('Invalid book ' + name)
  const book = JSON.parse(src.slice(prefix.length, -1))
  if (Object.keys(book).length !== groups.length) throw Error('Unexpected groups in ' + name)
  for (const kind of groups) {
    if (!Array.isArray(book[kind]) || !book[kind].length) throw Error('Missing ' + kind + ' in ' + name)
    for (const [i,part] of book[kind].entries()) {
      if (!Array.isArray(part) || part.length !== 2) throw Error('Invalid entry in ' + name)
      const [file,n] = part
      if (typeof file !== 'string' || !file.startsWith(kind + '-' + i + '-') ||
          !/^\w+-\d+-[0-9a-f]{14}\.js$/.test(file) || !Number.isInteger(n) || n < 1 || n > blockSize) {
        throw Error('Invalid ' + kind + ' entry ' + i + ' in ' + name)
      }
    }
  }
  return book
}

function readBlock(input, [file,n]) {
  const src = readFileSync(join(input,file), 'utf8').trim()
  const header = 'window.WulingData("' + file + '","'
  if (!src.startsWith(header) || !src.endsWith('");')) throw Error('Invalid wrapper ' + file)
  const encoded = src.slice(header.length, -3)
  const zip = Buffer.from(encoded, 'base64')
  const hash = sha(zip).toString('hex').slice(0,14)
  if (zip.toString('base64') !== encoded || !file.endsWith('-' + hash + '.js')) {
    throw Error('Invalid data or hash ' + file)
  }
  const data = gunzipSync(zip, {maxOutputLength:n})
  if (data.length !== n) throw Error('Wrong original length ' + file)
  return {zip,data}
}

function publishGroup(input, stage, kind, parts) {
  const before = createHash('sha256'), after = createHash('sha256')
  const result = []
  // Non-geometry records already have the required gzip encoding. Preserve
  // those compressed bytes, processing just one block at a time.
  const bytes = parts.reduce((total,[,n]) => total + n, 0)
  const geometry = kind === 'geometry' ? Buffer.from(new ArrayBuffer(bytes)) : null
  function write(zip, n) {
    const hash = sha(zip)
    const file = kind + '-' + result.length + '-' + hash.toString('hex').slice(0,20) + '.bin'
    writeFileSync(join(stage,file), zip)
    result.push([file,n,zip.length,hash.toString('base64')])
  }
  let at = 0
  for (const part of parts) {
    const {zip,data} = readBlock(input,part)
    before.update(data)
    if (geometry) data.copy(geometry,at)
    else write(zip,data.length)
    at += data.length
  }
  if (geometry) {
    meshPack(geometry.buffer)
    for (let pos = 0; pos < bytes; pos += blockSize) {
      const piece = geometry.subarray(pos, pos + blockSize)
      write(gzipSync(piece,{level:5}),piece.length)
    }
  }
  // Verify the files actually written. Reuse the transport buffer for
  // reassembly so build memory is bounded by the largest geometry book.
  at = 0
  for (const [file,n,size,hash] of result) {
    const zip = readFileSync(join(stage,file))
    if (zip.length !== size || sha(zip).toString('base64') !== hash) throw Error('Corrupt output ' + file)
    const data = gunzipSync(zip,{maxOutputLength:n})
    if (data.length !== n) throw Error('Wrong output length ' + file)
    if (geometry) data.copy(geometry,at)
    else after.update(data)
    at += n
  }
  if (geometry) {
    meshPack(geometry.buffer,true)
    after.update(geometry)
  }
  if (at !== bytes || !before.digest().equals(after.digest())) throw Error('Round trip failed for ' + kind)
  return result
}

export function writeTransport(input, dest) {
  if (!isAbsolute(input) || !isAbsolute(dest)) throw Error('Expected absolute scene directories')
  mkdirSync(dest, {recursive:true})
  if (realpathSync(input) === realpathSync(dest)) throw Error('Refusing to overwrite the portable scene')
  const stage = mkdtempSync(join(dest,'.transport-'))
  const books = ['manifest.js','spring.js']
  const files = new Map()
  try {
    for (const name of books) {
      const original = readBook(input,name)
      const book = {transport:transportVersion}
      for (const kind of groups) {
        book[kind] = publishGroup(input,stage,kind,original[kind])
        for (const [file,,size] of book[kind]) files.set(file,size)
      }
      writeFileSync(join(stage,name), prefix + JSON.stringify(book) + ';\n')
    }
    // Make all immutable chunks available before either manifest references them.
    for (const name of [...files.keys(), ...books]) renameSync(join(stage,name),join(dest,name))
    return {blocks:files.size, bytes:[...files.values()].reduce((sum,n) => sum+n, 0)}
  } finally {
    rmSync(stage, {recursive:true,force:true})
  }
}

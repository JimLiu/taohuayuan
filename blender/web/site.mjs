// Pages always receives the Vite build and an explicit list of browser assets.
// No directory copy from the local render folder, even on a developer machine.
import {copyFileSync, mkdirSync, readFileSync, readdirSync, writeFileSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {writeTransport} from './transport.mjs';

const root = fileURLToPath(new URL('../../',import.meta.url));
const release = join(root, 'dist');
const input = join(root, 'film');
const destination = join(release, 'film');
const files = [
  'index.html', '3d.html', 'chapters.js', 'ink.js',
  'runtime/reading.m4a', 'runtime/petal.m4a', 'runtime/rain.m4a',
  'runtime/entry.jpg', 'runtime/modu.jpg', 'runtime/petal.jpg', 'runtime/rain-poster.jpg',
  'runtime/live.css', 'runtime/wuling.js'
];
for (const name of files) {
  const path = join(destination, name);
  mkdirSync(dirname(path), {recursive:true});
  copyFileSync(join(input, name), path);
}
copyFileSync(join(input,'cover.jpg'),join(release,'cover.jpg'));
const {blocks, bytes} = writeTransport(join(input,'scene'),join(destination,'scene'));
console.log('3D scenes:', blocks, 'verified blocks,', (bytes/1048576).toFixed(2), 'MiB');

// Preserve previously shared links on both the old loopback server and Pages.
for (const [name, to] of [
  ['3d.html','./film/3d.html'], ['classic.html','./legacy/v1/'],
  ['film/classic/index.html','../../legacy/v1/']
]) {
  const path = join(release, name);
  mkdirSync(dirname(path), {recursive:true});
  writeFileSync(path, '<!doctype html><html lang="zh-CN"><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width, initial-scale=1"><title>桃源漫游</title>' +
    '<script>location.replace("' + to + '" + location.search + location.hash)</script>' +
    '<a href="' + to + '">进入漫游</a></html>\n');
}

// Verify the final publish tree, including anything Vite might have emitted.
const media = /\.(?:mp4|mov|webm|mkv|avi|m4v|m3u8|m4s|flv|mpg|mpeg|ogv)(?=$|[?#"'$\s)<>\x60])/i;
for (const file of readdirSync(release, {recursive:true, withFileTypes:true})) {
  if (file.isDirectory()) continue;
  if (!file.isFile() || media.test(file.name)) throw Error('Unexpected file: ' + file.name);
  if (!/\.(?:js|html|css|json|svg)$/i.test(file.name)) continue;
  const body = readFileSync(join(file.parentPath,file.name),'utf8');
  if (media.test(body) || /<video\b/i.test(body)) throw Error('Unexpected media link: ' + file.name);
}

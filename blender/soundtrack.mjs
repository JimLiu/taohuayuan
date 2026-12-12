// Usage: node blender/soundtrack.mjs silent.mp4 movie.mp4 [movie.srt] [ambient.m4a] [cover.jpg]
// The default version includes the sound design. The unmodified reading
// remains accessible as a separate AAC stream. Neither is re-encoded here.
import { execFileSync } from 'node:child_process';
import {
  closeSync, existsSync, fstatSync, mkdirSync, mkdtempSync, openSync,
  readSync, rmSync, writeFileSync, writeSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, parse, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { CHAPTERS } from '../src/story/chapters.js';
import { AUDIO, NARRATION } from '../src/story/narration.js';

const ms = seconds => Math.round(seconds * 1000);
const timestamp = t => new Date(t).toISOString().slice(11, 23).replace('.', ',');
const probe = path => JSON.parse(execFileSync('ffprobe', [
  '-v', 'error', '-show_streams', '-show_chapters', '-of', 'json', path,
], { encoding: 'utf8' }));

// Number of spoken characters before each editorial cut. Punctuation stays
// with the preceding phrase. Keep the long pause before 豁然开朗 clear.
const splits = {
  开朗: [5], 种作: [6], 问讯: [6],
  避秦: [8, 17], 叹惋: [5, 14], 停数日: [12],
  志之: [5], 遂迷: [8, 12], 子骥: [9, 15],
};

function makeSrt() {
  const lines = [];
  for (const [i, { name, orig }] of CHAPTERS.entries()) {
    const { cue, chars } = NARRATION[i];
    if (!orig && !cue) continue;
    const glyphs = [...orig.matchAll(/\p{L}/gu)];
    if (!cue || chars.length !== glyphs.length) throw Error(`原文与朗读标记不一致 · ${name}`);
    let start = 0;
    for (const end of [...(splits[name] ?? []), glyphs.length]) {
      const text = orig.slice(glyphs[start].index, glyphs[end]?.index);
      const from = ms(start === 0 ? cue[0] : chars[start][0]);
      const stop = ms(end === glyphs.length ? cue[1] : chars[end - 1][1]);
      const next = ms((chars[end]?.[0] ?? NARRATION[i + 1]?.t0 ?? AUDIO.duration));
      const to = Math.min(next, stop + 280);
      if (to <= from || from < (lines.at(-1)?.to ?? 0)) throw Error(`字幕时间异常 · ${text}`);
      lines.push({ from, to, text });
      start = end;
    }
  }
  return lines.map(({from, to, text}, i) =>
    `${i + 1}\n${timestamp(from)} --> ${timestamp(to)}\n${text}\n`
  ).join('\n');
}

function makeChapters(duration) {
  return ';FFMETADATA1\ntitle=桃花源记\n' + CHAPTERS.map(({name}, i) => {
    const begin = ms(NARRATION[i].t0);
    const end = ms(NARRATION[i + 1]?.t0 ?? duration);
    return `[CHAPTER]\nTIMEBASE=1/1000\nSTART=${begin}\nEND=${end}\ntitle=${name}\n`;
  }).join('');
}

// Some FFmpeg MP4 muxers enable the first subtitle even with -disposition 0.
// In that case clear only track_enabled in the subtitle's tkhd box. Walk
// bounded atom headers instead of scanning or buffering the 4K video payload.
function disableSubtitle(path, id) {
  const fd = openSync(path, 'r+');
  const header = Buffer.alloc(32);
  function visit(start, limit) {
    for (let p = start; p + 8 <= limit;) {
      const bytes = readSync(fd, header, 0, header.length, p);
      if (bytes < 8) throw Error('MP4 头部被截断');
      let size = header.readUInt32BE();
      const type = header.toString('ascii', 4, 8);
      const offset = size === 1 ? 16 : 8;
      if (size === 1) size = Number(header.readBigUInt64BE(8));
      if (size === 0) size = limit - p;
      if (size < offset || p + size > limit) throw Error('MP4 封装长度异常');
      if (type === 'moov' || type === 'trak') {
        if (visit(p + offset, p + size)) return true;
      } else if (type === 'tkhd') {
        if (size < offset + 24 || readSync(fd, header, 0, 24, p + offset) !== 24) {
          throw Error('MP4 轨道头部被截断');
        }
        if (header.readUInt32BE(header[0] === 1 ? 20 : 12) === id) {
          header[3] &= 0xfe;
          writeSync(fd, header, 3, 1, p + offset + 3);
          return true;
        }
      }
      p += size;
    }
    return false;
  }
  try {
    if (!visit(0, fstatSync(fd).size)) throw Error('未找到 MP4 字幕轨道');
  } finally {
    closeSync(fd);
  }
}

function audioHash(file,channel=0) {
  return execFileSync('ffmpeg', ['-nostdin','-v','error','-i',file,
    '-map','0:a:'+channel,'-c:a','copy','-f','hash','-hash','sha256','-'], {encoding:'utf8'}).trim();
}

function mux(input, output, sidecar, mix, art) {
  if (!input || !output) throw Error('用法  node blender/soundtrack.mjs 无声.mp4 成片.mp4 [原文.srt]');
  const silent = resolve(input);
  const movie = resolve(output);
  const original = fileURLToPath(AUDIO.src);
  const ambience = mix && resolve(mix);
  const cover = art && resolve(art);
  if (cover && probe(cover).streams[0]?.codec_name !== 'mjpeg') {
    throw Error('请用 JPEG 静态封面。');
  }
  if (ambience) {
    const a = probe(ambience).streams.find(s => s.codec_type === 'audio');
    if (a?.codec_name !== 'aac' || a.channels !== 2 || Number(a.start_time) !== 0 ||
        Math.abs(Number(a.duration) - 248) > .001) throw Error('混音须为从零开始的 248 秒立体声 AAC。');
  }
  const srt = sidecar ? resolve(sidecar) : join(dirname(movie), parse(movie).name + '.srt');
  if (!/\.mp4$/i.test(movie) || !/\.srt$/i.test(srt)) throw Error('请使用 .mp4 和 .srt 输出文件名');
  if (existsSync(movie) || existsSync(srt)) throw Error('成片或字幕文件已存在，请另选输出路径。');
  const v = probe(silent).streams.find(stream => stream.codec_type === 'video');
  if (!v || Number(v.nb_frames) !== 5952 || v.avg_frame_rate !== '24/1' ||
      Math.abs(Number(v.duration) - 248) > 0.001 || Number(v.start_time) !== 0) {
    throw Error('无声视频须从零起始，24 fps，共 5952 帧，248 秒。');
  }
  if (CHAPTERS.length !== 28 || CHAPTERS.length !== NARRATION.length) {
    throw Error('章节与朗读标记不一致');
  }

  const subtitles = makeSrt();
  mkdirSync(dirname(movie), {recursive: true});
  mkdirSync(dirname(srt), {recursive: true});
  const dir = mkdtempSync(join(tmpdir(), 'taohuayuan-audio-'));
  const cues = join(dir, 'original.srt');
  const chapters = join(dir, 'chapters.txt');
  try {
    writeFileSync(cues, subtitles);
    writeFileSync(chapters, makeChapters(Number(v.duration)));
    execFileSync('ffmpeg', [
      '-nostdin', '-hide_banner', '-loglevel', 'error', '-n',
      '-i', silent, '-i', original, '-i', cues,
      '-f', 'ffmetadata', '-i', chapters,
      ...(ambience ? ['-i',ambience] : []),
      ...(cover ? ['-i',cover] : []),
      '-map', '0:v:0', ...(ambience ? ['-map','4:a:0'] : []), '-map', '1:a:0', '-map', '2:s:0',
      ...(cover ? ['-map',ambience ? '5:v:0' : '4:v:0'] : []),
      '-map_metadata', '3', '-map_chapters', '3',
      '-c:v', 'copy', '-c:a', 'copy', '-c:s', 'mov_text',
      ...(cover ? ['-disposition:v:1','attached_pic','-metadata','artist=宝玉'] : []),
      '-metadata:s:a:0','language=zho','-disposition:a:0','default',
      '-metadata:s:a:0', ambience ? 'handler_name=朗读与自然声' : 'handler_name=李立宏朗读',
      ...(ambience ? ['-metadata:s:a:1','language=zho','-metadata:s:a:1',
        'handler_name=李立宏朗读 · 原录音','-disposition:a:1','0'] : []),
      '-metadata:s:s:0', 'language=zho', '-metadata:s:s:0', 'handler_name=简体中文 · 原文',
      // Exact common clock for 24 fps, 48 kHz, 44.1 kHz and millisecond
      // chapters. An automatic clock including the microsecond subtitle
      // stream can overflow the duration field of QuickTime text samples.
      '-disposition:s:0', '0', '-movie_timescale','7056000','-movflags', '+faststart', movie,
    ], {stdio: 'inherit'});
    let outputInfo = probe(movie);
    const subtitle = outputInfo.streams.find(s => s.codec_type === 'subtitle');
    if (subtitle?.disposition.default) {
      disableSubtitle(movie, Number(subtitle.id));
      outputInfo = probe(movie);
    }
    const video = outputInfo.streams.find(s => s.codec_type === 'video' && !s.disposition.attached_pic);
    const poster = outputInfo.streams.find(s => s.disposition.attached_pic);
    if (cover && poster?.codec_name !== 'mjpeg') throw Error('未写入内嵌封面');
    const tracks = outputInfo.streams.filter(s => s.codec_type === 'audio');
    const sub = outputInfo.streams.find(s => s.codec_type === 'subtitle');
    if (video.nb_frames !== v.nb_frames || video.codec_name !== v.codec_name ||
        tracks.length !== (ambience ? 2 : 1) ||
        tracks.some((a,i) => a.codec_name !== 'aac' || a.disposition.default !== Number(i===0) ||
               Number(a.start_time)!==0 || Math.abs(Number(a.duration)-248)>.042) ||
        audioHash(movie,tracks.length-1)!==audioHash(original) ||
        (ambience && audioHash(movie)!==audioHash(ambience)) || sub.codec_name !== 'mov_text' ||
        sub.disposition.default || sub.disposition.forced ||
        outputInfo.chapters.length !== CHAPTERS.length ||
        outputInfo.chapters.some((ch,i)=>ms(+ch.start_time)!==ms(NARRATION[i].t0) ||
            ms(+ch.end_time)!==ms(NARRATION[i+1]?.t0??248) || ch.tags?.title!==CHAPTERS[i].name))
      throw Error('合成后音视频、字幕轨道或章节校验未通过。');
    writeFileSync(srt, subtitles, {flag: 'wx'});
    console.log(`${video.width} × ${video.height} · ${video.nb_frames} 帧 · ${outputInfo.chapters.length} 幕\n${movie}\n${srt}`);
  } finally {
    rmSync(dir, {recursive: true, force: true});
  }
}

mux(...process.argv.slice(2));

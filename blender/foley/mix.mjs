// Usage: node blender/foley/mix.mjs <baked scene folder> [output folder]
// Local 48 kHz stereo mix, with a separate lossless effects stem for Blender.
// Only the ambience version is mixed. soundtrack.mjs always muxes an additional
// bit-transparent stream of the original reading from src/assets/audio.
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import { hoof } from './steps.mjs';
import { AUDIO } from '../../src/story/narration.js';

if (!process.argv[2]) throw Error('请先提供完整的 Blender 缓存目录');
const cache = resolve(process.argv[2]), out = resolve(process.argv[3] || cache);
const base = fileURLToPath(new URL('.', import.meta.url));
const hz = 48000, fps = 24;
const sample = s => Math.round(s*hz);
const db = d => 10 ** (d/20);
mkdirSync(out, {recursive:true});
const clips = new Map(), ledger = [];
function decode(name){
  if (clips.has(name)) return clips.get(name);
  if(name.startsWith('hoof-')) return hoof(Number(name.slice(5)),hz);
  const path = name==='reading' ? fileURLToPath(AUDIO.src) : join(base,name+'.flac');
  const buf = execFileSync('ffmpeg',['-v','error','-nostdin','-i',path,'-vn','-f','f32le',
                                    '-ar',String(hz),'-ac','2','-'],{maxBuffer:200*1024*1024});
  const samples = new Float32Array(buf.buffer,buf.byteOffset,buf.length/4);
  clips.set(name,samples);
  return samples;
}
function output(name,data){
  const format = name.endsWith('.flac') ? ['-c:a','flac','-sample_fmt','s32','-compression_level','6'] :
    ['-c:a','aac','-b:a','224k','-movflags','+faststart'];
  let peak = 0;
  for(const x of data) peak=Math.max(Math.abs(x),peak);
  if(!Number.isFinite(peak) || peak>=.98)throw Error(name+' 过载或有非法采样值 '+peak);
  console.log(name,(data.length/(2*hz)).toFixed(3),'s',(20*Math.log10(peak)).toFixed(2),'dBFS');
  execFileSync('ffmpeg',['-nostdin','-v','error','-y','-f','f32le','-ar',String(hz),
             '-ac','2','-i','-',...format,join(out,name)],{input:data});
}
function track(name){
  const main=name==='main';
  const frames=main ? null : readFileSync(join(cache,name+'.txt'),'utf8').trim().split(/\s+/).map(Number);
  const n=main?5952:frames.length;
  const samples=new Float32Array(n*(hz/fps)*2);
  function time(f){
    const frame=main?f-1:frames.indexOf(f);
    if(frame<0)throw Error('镜头内找不到帧 '+f);
    return frame/fps;
  }
  function put(clip,t,gainDb,settings={}){
    const {from=0,pan=0,rate=1,fade=.029,tail=fade,toPan=pan,duration=1e5}=settings;
    const source=decode(clip);
    const gain=db(gainDb);
    const offset=sample(from),start=sample(t);
    const len=Math.min(sample(duration),Math.floor((source.length/2-1-offset)/rate));
    const a=Math.max(1,sample(fade)), b=Math.max(1,sample(tail));
    if(len<=0||offset<0||rate<=0 || start>=samples.length/2)throw Error('音效范围无效 '+clip+' '+t);
    ledger.push({track:name,clip,at:+t.toFixed(5),seconds:+(len/hz).toFixed(5),gainDb,from,rate,pan,toPan});
    for(let j=Math.max(0,-start),limit=Math.min(len,samples.length/2-start); j<limit; ++j){
      const w=Math.min(1,j/a,(len-j-1)/b);
      const v=gain*(w===1?1:Math.sin(Math.PI*.5*w));
      const p=pan+(toPan-pan)*j/len;
      const u=offset+j*rate,k=Math.floor(u),h=u-k;
      const idx=(start+j)*2;
      samples[idx]+=v*Math.sqrt(1-p)*(source[k*2]*(1-h)+source[k*2+2]*h);
      samples[idx+1]+=v*Math.sqrt(1+p)*(source[k*2+1]*(1-h)+source[k*2+3]*h);
    }
  }
  function bed(clip,begin,stop,gainDb,seed=0,edge=1.22){
    let at=begin,c=0,fade=edge;
    // A new performance each pass. Rotate trim, azimuth and speed so a
    // foreground water bubble never falls in the same place as on the repeat.
    while(at<stop){
      const rate=[1,.937,1.053,.961,.905,1.024][(seed+c)%6];
      const from=((seed+c)*1.354)%2.12;
      const duration=Math.min(stop-at,(decode(clip).length/(2*hz)-from-.01)/rate);
      const isLast=at+duration>=stop-.00001;
      const tail=isLast?edge:Math.min(2.38,duration*.28,(stop-at-duration)*.7+.49);
      const pan=.19*Math.sin(seed+c*2.03);
      put(clip,at,gainDb+.77*Math.sin(c*5.3),{duration,fade,tail,rate,from,pan,toPan:-pan});
      if(isLast)break;
      at+=duration-tail;
      fade=tail;
      ++c;
    }
  }
  function finish(dB=0){
    const gain=db(dB);
    const end=samples.length/2;
    const intro=sample(main?.61:.057),outro=sample(main?1.48:.21);
    for(let i=0;i<end;++i){
      const g=gain*Math.min(1,i/intro,(end-i-1)/outro);
      const peak=Math.max(Math.abs(samples[2*i]),Math.abs(samples[2*i+1]))*g;
      const headroom=peak<=.66?1:(.66+.126*Math.tanh((peak-.66)/.126))/peak;
      samples[2*i]*=g*headroom;
      samples[2*i+1]*=g*headroom;
    }
    if(main){
      output('effects.flac',samples);
      const voice=decode('reading');
      for(let i=0;i<Math.min(samples.length,voice.length);++i)samples[i]+=voice[i];
      output('ambient.m4a',samples);
    }else{
      output(name+'.flac',samples);
      output(name+'.m4a',samples);
    }
  }
  return {time,put,bed,finish};
}
function waterContacts(m,short=false){
  const {put,time}=m;
  const marks=readFileSync(join(cache,'impacts.bin'));
  const frames=[];
  for(let i=0;i<marks.length;i+=16)frames.push(marks.readFloatLE(i+12));
  if(frames.filter(f=>f<2694||f>=2858).sort((a,b)=>a-b).join()!=='239,251,2143,2155,2240')throw Error('请复核入水时间和声画剪接');
  const level=short?0:-9.7;
  put('breach',time(239)-.12,level+1,{pan:-.37,toPan:.07,fade:.009});
  put('splash',time(251)-.10,level-1.1,{pan:.28,fade:.012});
  if(!short){
    put('breach',time(2143)-.108,-13.1,{rate:1.12,pan:-.25});
    put('splash',time(2155)-.098,-14.6,{rate:1.07,pan:-.13});
  }
  put('peck',time(2212)-.13,level-5.2,{from:.126,pan:-.18,duration:.21,fade:.028,tail:.084});
  put('plop',time(2240)-.09,level-1.4,{pan:.16,toPan:.09,fade:.011});
  put('drop',time(2240)+.105,level-5.5,{pan:.2,rate:1.16});
}
function farm(m,short=false){
  const {put,time}=m;
  const level=short?0:-10.65;
  // Keep the dogs on the far side of the lane. The focus and clearest
  // transients are on the grain, beaks and two exchanges of wingbeats.
  const courtyard=readFileSync(join(cache,'cuts.txt'),'utf8').trim().split(/\s+/).includes('2571');
  if(courtyard){
    for(const [f,pan,rate,from,dB] of [[2576,-.31,.76,.436,-7.8],
        [2582,.16,.89,.134,-9.2],[2587,.23,.845,.343,-7.6],
        [2615,.27,.927,.17,-7.2],[2620,-.18,.716,.165,-4.12],
        [2622,-.085,.912,.45,-6.9]]){
      put('peck',time(f)-.032,level+dB-8.3,{pan:-.46+.26*pan,rate,from,fade:.01,tail:.06,duration:.16/rate});
    }
  }
  put('hens',time(2583)-.63,level-3.1,{from:1.5,pan:.19,toPan:-.34,tail:.58,duration:5.71});
  for(const [f,pan,rate] of [[2583,-.29,1.07],[2589,-.21,.97],[2598,.22,1.2],[2678,.4,.95],[2691,.44,1.21]]){
    const accent = f === 2583 || f === 2598;
    put('peck',time(f)-.105/rate,level+(accent ? -.5 : -4.6),{from:.156,duration:.222/rate,pan,rate,tail:.046});
  }
  put('cluck',time(courtyard ? 2608 : 2602)-.137,level-5,{pan:courtyard?.31:-.29,rate:.94});
  put('flutter',time(2631)-.537,level+.5,{from:.31,pan:-.26,toPan:.17,rate:1.1,tail:.061});
  put('flutter',time(2655)-.683,level+1,{from:.27,pan:.24,toPan:-.19,rate:.932,tail:.073});
  // Two bill taps, then staggered soft earth transients under the feet.
  for (const [f,pan,rate] of [[2632,-.054,1.64],[2655,.093,1.47]]) {
    put('peck',time(f)-.104/rate,level-5.8,{from:.156,duration:.169/rate,pan,rate,fade:.006,tail:.028});
  }
  for (const [f,pan,rate] of [[2639,-.23,.71],[2640,.25,.84],[2661,.12,.639]]) {
    put('peck',time(f)-.042,level-6.6,{from:.436,duration:.149,pan,rate,fade:.014,tail:.067});
  }
  put('cluck',time(2662)-.15,level-5.9,{pan:.47,rate:1.1});
  put('bark',time(2644)-.059,level-(short?9.1:7.3),{pan:-.31,rate:.87,fade:.004});
  if(!short)put('rooster_b',time(2658),-21.45,{pan:.56,rate:.987});
  // A diagonal trot on dirt. The shoe and the claw sounds come from separate
  // positions in the dry-grass recording. The source is not a dog recording.
  for(let i=0;i<12;i++){
    const f=[4439,4445,4451,4457,4461,4467,4473,4479,4485,4490,4494,4508][i];
    const r=.89+.24*Math.sin(i*5.63);
    put('peck',time(f)-.035,level-12.3-1.78*Math.sin(i*1.42),{
      from:i%3===0?.224:i%3===1?.472:.13,duration:.114/r,pan:-.4+.14*(i%5),fade:.013,tail:.046,rate:r});
  }
  put('bark_b',time(4506)-.11,level-8.7,{rate:1.02,pan:.21,fade:.005});
  put('hens',time(4522),level-5.6,{from:3.73,duration:2.74,pan:-.44,rate:.96,fade:.41,tail:.57});
  const callRate=short?1.124:1;
  put('rooster',time(4568)-.46/callRate,level-(short?4.2:7.6),{
    pan:.07,fade:.029,tail:short?.115:.42,rate:callRate,duration:short?1.93:1e5});
}
function forest(m,short=false){
  const {time,put}=m;
  put('birds',time(2551)-.83,short?-3.7:-17.1,{from:3.545,pan:.07,fade:.18,tail:.57,duration:short?1.93:2.22});
  put('cricket',time(4329),short?-.6:-14.2,{pan:-.163});
  put('peck',time(4370)-.094,short?-7.6:-19.3,{from:.48,rate:1.15,duration:.224,pan:.091,fade:.047,tail:.078});
}
function poles(m,short=false){
  const data=readFileSync(join(cache,'pole.bin'));
  if(data.length!==5952*12)throw Error('竹篙入水数据缺失');
  let i=0;
  for(let f=2;f<=5952;f++){
    const z=data.readFloatLE(12*(f-1)+8),prev=data.readFloatLE(12*(f-2)+8);
    if(!(z<0 && prev>=0 && prev<1))continue;
    if(short&&f!==546&&f!==715)continue;
    const b=i++%2===1;
    const rate=[1,1.032,.914,1.086][i%4];
    const g=short?-1:(f<=201||f>=950||f===211?-19:-13.6);
    const immersion=m.time(f)-(1-prev/(prev-z))/fps;
    m.put(b?'oar_b':'oar',immersion-(b?.12:.16)/rate,
      g-(b?4.2:0),{rate,pan:f>=4806&&f<4924?-.26:.19});
  }
}
// The harrow and each weight-bearing hoof share Blender's splash markers.
// A soft splash reaches the surface ahead of the low, wet tread in the mud.
function tillage(m){
  const cuts=readFileSync(join(cache,'cuts.txt'),'utf8').trim().split(/\s+/).map(Number);
  if(!cuts.includes(2805))return;
  const impacts=readFileSync(join(cache,'impacts.bin'));
  const marks=[];
  for(let i=0;i<impacts.length;i+=16){
    const f=impacts.readFloatLE(i+12);
    if(f>=2694 && f<2858) marks.push({f,strength:impacts.readFloatLE(i+8)});
  }
  const {put,time}=m;
  const hooves=marks.filter(a=>a.strength>.32).sort((a,b)=>a.f-b.f);
  const spikes=marks.filter(a=>a.strength<=.32).sort((a,b)=>a.f-b.f);
  if(hooves.length!==13||spikes.length!==8)throw Error('请复核水牛和木耙的声画同步');
  const follow=f=>f<2760?0:f<2805?-9:-6;
  for(const [i,{f,strength}] of hooves.entries()){
    const pan=f<2760 ? [-.23,.18,-.17,.21][i%4] : .33;
    const gain=-15.4 + 20*Math.log10(strength) + follow(f);
    const rate=[.736,.848,.801,.68,.751,.878,.726][i%7];
    const oar=i%3!==1, onset=oar?.144:.192;
    put(oar?'oar_b':'oar',time(f)-onset/rate,gain-1.5,{rate,pan,fade:.049,duration:.49/rate,tail:.248});
    put('peck',time(f+3)-.069,gain+1.5,{from:.138+(i%3)*.083,rate:.48+(i%4)*.037,
        pan,fade:.029,duration:.291,tail:.13});
    if(i%3!==0)put('drop',time(f+4)-.063,gain-6.8,{pan,rate:.71+.217*Math.sin(3.39*i),tail:.116});
  }
  put('lapping',time(2694)-.095,-16.89,{pan:.33,toPan:.17,from:1.61,rate:.698,duration:3.49,fade:.24,tail:.74});
  put('lapping',time(2760)-.23,-25.9,{pan:.46,toPan:.35,from:3.92,rate:.708,duration:3.65,fade:.55,tail:1.38});
  for(const [i,{f,strength}] of spikes.entries()){
    put('peck',time(f)-.025,-21+follow(f)+20*Math.log10(strength/.26),
      {from:.163+.039*(i%3),pan:f>=2760?.43:.32,rate:.467+.05*(i%4),fade:.12,tail:.34,duration:.72});
  }
  // A free animal carries the flautist on the lane outside the pass.
  // These are four independent contacts on dry earth, not paddy splashes.
  if(cuts.includes(1873)){
    const hooves=readFileSync(join(cache,'pasture.txt'),'utf8').trim().split(/\s+/).map(Number);
    if(hooves.length<10||!hooves.every((f,i)=>f>=1591&&f<2017&&(!i||f>hooves[i-1])))throw Error('请复核牧归蹄音');
    for(const [i,f] of hooves.entries()){
      const near=Math.min(1,Math.max(0,(f-1795)/108));
      const pan=.16-.29*near+.114*Math.sin(i*1.583);
      const gain=-32.1+16.7*near+.96*Math.cos(i*2.663);
      const rate=.472+.063*Math.sin(i*2.751)+.078*(i%2);
      const footDb = -39.8+16.1*near+(i%4<2?.84:-.69)+.67*Math.sin(i*1.023);
      put('hoof-'+i,time(f)-.003,footDb,{pan,fade:.003,tail:.057});
      put('peck',time(f)-.059/rate,gain+1.31*near,{from:.203,pan,rate,fade:.025,duration:.308,tail:.139});
      put('peck',time(f)-.009,gain-6.88,{from:.433,pan,rate:rate*1.28,fade:.012,duration:.172,tail:.069});
    }
    put('reed',time(1859),-15.85,{pan:.105,toPan:-.145,fade:.027,tail:.37});
  }
}
function score(){
  const m=track('main'),{bed,put,time}=m;
  bed('stream',0,54.1,-10.4,0,1.95);
  bed('lapping',10.7,24,-11.6,1,.83);
  bed('lapping',27.3,39.4,-10.3,2,1.25);
  bed('leaves',5,21.5,-12,1,2.11);
  put('leaves',19.295,-6.3,{fade:2.2,tail:1.67,pan:-.24,toPan:.28});
  bed('leaves',31,54.3,-12.8,2,1.89);
  put('birds',20.23,-21.1,{rate:.91,pan:-.53,fade:1.45,tail:1.12});
  bed('lapping',44.7,57.5,-13.6,4,1.69);
  put('drop',58.38,-14.2,{rate:.85,pan:.45});
  put('drop',60.94,-19.2,{rate:.73,pan:-.38});
  bed('leaves',63.9,117.9,-11,2,1.17);
  bed('village',65.12,93.8,-15.7,3,2.41);
  bed('river',82,94.47,-17.7,0,1.6);
  bed('lapping',84.4,94.28,-14.6,5,1.88);
  put('frogs',90.5,-15.7,{pan:-.32,fade:.54,tail:.83});
  bed('village',93.7,132.62,-17.9,1,1.9);
  put('rooster_b',99.62,-24.8,{pan:-.43,rate:.9});
  bed('leaves',116.2,134,-13,3,1.74);
  put('hens',117,-21.9,{pan:-.35,rate:1.04,fade:1.01,tail:1.57});
  bed('village',131.1,149.65,-23.8,5,1.18);
  bed('leaves',136,158.79,-13.6,0,1.56);
  bed('village',147.6,158.4,-16.2,4,1.34);
  bed('leaves',157,176,-17.8,4,2.3);
  bed('village',163.82,175.86,-24.5,0,2.05);
  bed('night',174.62,182.69,-16.2,2,.82);
  put('river',174.54,-24.5,{duration:6.41,fade:1.53,tail:2.35});
  bed('village',182.11,193,-16.5,0,.81);
  bed('leaves',182.21,194.9,-11.7,5,1.84);
  bed('stream',195.5,207.9,-10.7,3,1.54);
  bed('lapping',197.75,206.36,-13,2,1.83);
  bed('leaves',206.29,225.27,-11.7,3,1.09);
  bed('stream',211.41,225,-12.1,1,1.2);
  bed('lapping',211.62,218.41,-13.1,4,1.4);
  bed('leaves',224,240.16,-18.1,2,1.46);
  bed('stream',237.95,248,-9.5,2,1.77);
  bed('leaves',237,248,-9.6,0,2);
  waterContacts(m);poles(m);forest(m);farm(m);tillage(m);
  m.finish(1.85);
}
function animalReel(){
  const m=track('jiquan');
  m.bed('village',0,12,-8.2,2,.37);
  m.bed('leaves',0,12,-3.4,3,.39);
  farm(m,true);
  m.finish(7.55);
}
function springReel(){
  const m=track('xichun'),{time,bed,put}=m;
  bed('stream',0,15.1,.9,0,1.47);
  bed('lapping',1.97,6,-.13,1,.68);
  const lift=6.71-9.71;
  put('leaves',lift,-1.48,{fade:.52,tail:1.31,pan:-.24,toPan:.22});
  bed('lapping',time(678)-.31,time(2191)+.31,.26,0,.69);
  put('river',time(2191)-.63,-7.8,{from:1,duration:3.71,fade:.71,tail:.64});
  put('frogs',time(2191)-.29,-7.2,{pan:-.28,duration:2.76,fade:.47,tail:.64});
  bed('village',time(2531)-1.16,time(4329)+.3,-5.7,1,.64);
  bed('night',time(4329)-.35,18,-5.63,0,.33);
  waterContacts(m,true);poles(m,true);forest(m,true);
  m.finish(7.02);
}
score();
animalReel();
springReel();
writeFileSync(join(out,'sound-cues.json'),JSON.stringify(ledger,null,2)+'\n');

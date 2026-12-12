import {startGL} from './device.js';
import {startGPU} from './native.js';
import {loadWorld} from './load.js';

const $=q=>document.querySelector(q);
const audio=$('#sound'),bar=$('#time'),toc=$('#chapters'),prefs=$('#preferences');
let canvas=$('#world');
const url=new URLSearchParams(location.search);
const editions={real:'武陵春',petal:'绮春',ink:'墨渡',rain:'听雨'};
const mixes={real:'reading',ink:'reading',petal:'petal',rain:'rain'};
async function soundAt(edition,time){
  const track='runtime/'+mixes[edition]+'.m4a?v=13';
  if(audio.getAttribute('src')===track&&audio.readyState>=1)return;
  await new Promise((resolve,reject)=>{
    const clean=()=>{
      audio.removeEventListener('loadedmetadata',ok);
      audio.removeEventListener('error',bad);
    };
    function ok(){clean();audio.currentTime=clamp(time,0,audio.duration);resolve()}
    function bad(){clean();reject(Error('朗读音轨未能载入，请重新加载。'))}
    audio.addEventListener('loadedmetadata',ok);
    audio.addEventListener('error',bad);
    audio.src=track;
  });
}
const choices=[...document.querySelectorAll('[data-look]')];
let style=choices.some(el=>el.dataset.look===url.get('style')&&!el.hidden)?url.get('style'):'real';
const inkCanvas=$('#ink'), ink=window.WulingInk(inkCanvas);
const focus=()=>({x:0,y:0,yaw:0,pitch:0,zoom:1});
const pad=n=>String(n).padStart(2,'0');
const stamp=t=>pad(Math.floor(t/60))+':'+pad(Math.floor(t%60));
const clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const levels=[
  {width:896,detail:.39},{width:1152,detail:.56},{width:1440,detail:.74},
  {width:1664,detail:1.0},{width:1920,detail:1.21},{width:2400,detail:1.51}
];
const settings={light:1,high:4,ultra:5};
let auto=innerWidth<720?1:3,quality='auto',fps=0;
let engine,visible=true,dirty=true,resume=false,quiet,current=-1,stats;
let move=focus(),preview=false,last=0,elapsed=0,reads=0,success=0,busy=0;
const fingers=new Map();
try{
  const q=localStorage.getItem('wuling-quality');
  if(Object.hasOwn(settings,q))quality=q;
}catch{}
const active=()=>levels[settings[quality]??auto];
function refreshLevel(){
  for(const el of prefs.querySelectorAll('[data-level]')){
    const on=el.dataset.level===quality;
    el.classList.toggle('now',on);el.setAttribute('aria-pressed',on);
    if(on)$('#quality').textContent='画质 · '+el.querySelector('b').textContent;
  }
  if(!engine)return;
  $('#engine').textContent=engine.name+'　·　'+canvas.width+' × '+canvas.height+(fps?'　·　'+Math.round(fps)+' 帧/秒':'');
}
// Ignore the first frames after a seek, page switch, or quality change. Drop
// detail before the viewer notices sustained judder. Raise it more slowly.
function sampleRate(now){
  const dt=now-last;
  last=now;
  if(dt<3||dt>350||document.hidden||audio.paused)return;
  elapsed+=dt;reads++;
  if(elapsed<760)return;
  fps=1000*reads/elapsed;elapsed=reads=0;
  if(quality!=='auto')return;
  const prev=auto;
  if(fps<34&&auto>0){auto=Math.max(0,auto-(fps<21?2:1));success=0}
  else if(fps>=55&&auto<4){if(++success>=6){auto++;success=0}}
  else success=0;
  if(prev!==auto){last=0;dirty=true}
}
function reset(){move=focus();dirty=true}
function wake(){
  document.body.classList.remove('idle');
  clearTimeout(quiet);
  if(!audio.paused)quiet=setTimeout(()=>document.body.classList.add('idle'),2600);
}
function buttons(){
  $('#go').textContent=!audio.paused?'暂停':audio.ended?'重播':preview?'从头朗读':audio.currentTime<.1?'开始朗读':'继续朗读';
  $('#audio').textContent=audio.muted?'开声':'静音';
  $('#audio').setAttribute('aria-pressed',audio.muted);
  $('#sub').setAttribute('aria-pressed',visible);
  $('#sub').textContent=visible?'字幕':'无字幕';
  $('#hint').hidden=!preview;
}
async function play(){
  if(!engine)return;
  if(preview||audio.ended||audio.currentTime>=247.99)seek(0);
  try{await audio.play()}catch(e){
    if(e.name!=='AbortError'){audio.pause();buttons()}
  }
}
function toggle(){audio.paused?play():audio.pause()}
function seek(t){
  preview=false;last=elapsed=reads=0;
  audio.currentTime=clamp(Number(t)||0,0,247.999);
  reset();wake();buttons();
}
$('#go').onclick=toggle;$('#reset').onclick=reset;
$('#audio').onclick=()=>{audio.muted=!audio.muted;buttons()};
$('#sub').onclick=()=>{visible=!visible;dirty=true;buttons()};
$('#full').hidden=!document.fullscreenEnabled;
$('#full').onclick=async()=>{
  if(!document.fullscreenEnabled)return;
  if(document.fullscreenElement)await document.exitFullscreen();
  else await document.documentElement.requestFullscreen();
};
document.addEventListener('fullscreenchange',()=>{
  $('#full').setAttribute('aria-label',document.fullscreenElement?'退出全屏':'全屏');
});
audio.onplay=audio.onpause=audio.onended=()=>{buttons();wake();last=0};
audio.onseeked=()=>{dirty=true};
bar.oninput=()=>seek(bar.value);
document.querySelectorAll('[data-t]').forEach(el=>el.onclick=()=>{seek(el.dataset.t);play()});
function enter(menu){
  resume=!audio.paused;audio.pause();menu.showModal();
}
$('#toc').onclick=()=>{
  const i=viewingSections.findLastIndex(row=>row[0]<=audio.currentTime+.0001);
  [...$('nav').children].forEach((el,k)=>el.classList.toggle('now',k===i));
  enter(toc);
  $('nav .now')?.scrollIntoView({block:'center'});
};
viewingSections.forEach(([t,label,body])=>{
  const el=document.createElement('button');el.textContent=stamp(t)+'　'+(body||label);
  el.onclick=()=>{resume=false;toc.close();seek(t);play()};
  $('nav').appendChild(el);
});
$('#quality').onclick=()=>{refreshLevel();enter(prefs)};
prefs.querySelectorAll('[data-level]').forEach(el=>el.onclick=()=>{
  quality=el.dataset.level;
  try{localStorage.setItem('wuling-quality',quality)}catch{}
  last=elapsed=reads=success=0;dirty=true;refreshLevel();prefs.close();
});
for(const modal of [prefs,toc]){
  modal.querySelector('.close').onclick=()=>modal.close();
  modal.onclose=()=>{if(resume)play();resume=false};
  modal.onclick=e=>{if(e.clientX<modal.getBoundingClientRect().left)modal.close()};
}
const zoomBy=k=>{move.zoom=clamp(move.zoom*k,.15,2.84);dirty=true};
function controls(){
  canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId);
    fingers.set(e.pointerId,[e.clientX,e.clientY,e.shiftKey||e.button===2]);
    $('#hint').hidden=true;
  };
  canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=e=>fingers.delete(e.pointerId);
  canvas.oncontextmenu=e=>e.preventDefault();
  canvas.onpointermove=e=>{
    const p=fingers.get(e.pointerId);
    if(!p)return;
    const x=(e.clientX-p[0])/canvas.clientWidth,y=(e.clientY-p[1])/canvas.clientHeight;
    if(fingers.size>1){
      const q=[...fingers.values()].find(v=>v!==p);
      const d=Math.hypot(p[0]-q[0],p[1]-q[1]),n=Math.hypot(e.clientX-q[0],e.clientY-q[1]);
      if(d>3&&n>3)zoomBy(d/n);
      move.x-=x*.19;move.y+=y*.16;
    }else if(p[2]){move.x-=x*.38;move.y+=y*.32}
    else{move.yaw-=x*3.4;move.pitch=clamp(move.pitch+y*1.62,-2.05,2.05)}
    p[0]=e.clientX;p[1]=e.clientY;dirty=true;
  };
  canvas.ondblclick=reset;
  canvas.onwheel=e=>{e.preventDefault();zoomBy(Math.exp(e.deltaY*.001*(e.deltaMode===1?18:1)))};
}
window.addEventListener('resize',()=>dirty=true);
for(const n of ['pointermove','pointerdown','wheel','keydown'])document.addEventListener(n,wake,{passive:true});
document.addEventListener('keydown',e=>{
  if(toc.open||prefs.open||e.altKey||e.metaKey||e.ctrlKey||!engine)return;
  if(e.code==='Space'){e.preventDefault();toggle()}
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();seek(audio.currentTime+(e.key==='ArrowLeft'?-5:5))}
  const key=e.key.toLowerCase();
  if(key==='r')reset();
  if(key==='h')document.body.classList.toggle('idle');
  if(key==='c')$('#sub').click();
  if(key==='f')$('#full').click();
  if(key==='m')$('#audio').click();
  if('wasd'.includes(key)){
    move.x+=key==='a'?-.04:key==='d'?.04:0;
    move.y+=key==='w'?.04:key==='s'?-.04:0;
    dirty=true;
  }
});
document.addEventListener('visibilitychange',()=>{last=0;dirty=true});
function draw(now){
  const t=audio.currentTime;
  if(dirty||current!==t){
    sampleRate(now);
    const n=Math.floor(t*24)+1,prior=Math.floor(current*24)+1;
    if(current>=0&&n>prior)for(const cut of engine.world.raw.cuts)if(cut>prior&&cut<=n){reset();break}
    current=t;dirty=false;
    const level=active();
    move.detail=level.detail;
    const widthLimit=clamp(Number(url.get('width'))||level.width,320,3840);
    stats=engine.frame(t,move,widthLimit);
    bar.value=t;
    const label=stamp(t)+' / 04:08';
    if($('#stamp').textContent!==label){$('#stamp').textContent=label;bar.setAttribute('aria-valuetext',label)}
    const line=visible&&captions.find(row=>row[0]<=t&&row[1]>t);
    const text=line?line[2]:'';
    if($('#captions').textContent!==text)$('#captions').textContent=text;
    const sw=canvas.clientWidth,sh=canvas.clientHeight;
    const ratio=Math.min(devicePixelRatio||1,2160/Math.max(sw,sh));
    const iw=Math.round(sw*ratio),ih=Math.round(sh*ratio);
    if(inkCanvas.width!==iw||inkCanvas.height!==ih){inkCanvas.width=iw;inkCanvas.height=ih}
    if(visible)ink.draw(t);else ink.clear();
  }
  busy=requestAnimationFrame(draw);
}
function progress(p){
  $('progress').value=p;
  $('#progress').textContent=(p<.76?'铺开山林与村舍':'准备镜头与动作')+'　'+Math.round(p*100)+'%';
}
function failed(e){
  audio.pause();releaseEngine();
  $('#loader').hidden=false;
  document.body.dataset.ready='error';
  $('#progress').textContent=String(e.message).slice(0,240);$('#retry').hidden=false;console.error(e);
}
function releaseEngine(){
  cancelAnimationFrame(busy);
  fingers.clear();
  // WebGPU and WebGL must acquire distinct canvases. Detach before device
  // destruction so a late context-lost event can't invalidate the next view.
  const fresh=canvas.cloneNode(false);
  canvas.replaceWith(fresh);canvas=fresh;
  engine?.device?.destroy();
  engine?.gl?.getExtension('WEBGL_lose_context')?.loseContext();
  engine=null;
  current=-1;dirty=true;
}
async function start(source,native){
  engine=await (native?startGPU:startGL)(canvas,source,progress);
  dirty=true;buttons();refreshLevel();
  draw(performance.now());
  const error=engine.gl?.getError();
  if(error)throw Error('WebGL '+error);
  if(engine.device){
    await engine.device.queue.onSubmittedWorkDone();
    if(engine.warnings.length)throw Error(engine.warnings[0]);
  }
  const target=canvas;
  const lost=()=>{if(target===canvas)failed(Error('图形设备暂不可用，请重新加载。'))};
  if(engine.gl)canvas.addEventListener('webglcontextlost',lost);
  if(engine.device)engine.device.lost.then(info=>{if(info.reason!=='destroyed')lost()});
  controls();
}
function title(){
  const label=editions[style]+'　·　实时 3D';
  document.title='桃花源记 · '+label;
  document.body.dataset.style=style;
  $('#brand').textContent=label;
  const home=location.protocol==='file:'?'../index.html':'../';
  $('#back').href=$('.loader-back').href=home+'?style='+style;
  if(location.protocol==='file:'){
    $('#retry').href='../index.html';
    $('#retry').textContent='返回版本总览';
  }
  canvas.setAttribute('aria-label',editions[style]+'三维场景，拖动环顾，滚轮推拉');
  choices.forEach(el=>el.setAttribute('aria-pressed',el.dataset.look===style));
}
function setAddress(){
  const here=new URL(location.href);
  here.searchParams.set('style',style);
  if(preview)here.searchParams.delete('t');
  else here.searchParams.set('t',audio.currentTime.toFixed(3));
  if(visible)here.searchParams.delete('sub');else here.searchParams.set('sub','0');
  if(audio.muted)here.searchParams.set('muted','1');else here.searchParams.delete('muted');
  try{history.replaceState(null,'',here.href)}catch{}
}
let changing=false;
async function switchEdition(next){
  if(next===style||changing||!engine)return;
  changing=true;
  const playing=!audio.paused;
  audio.pause();releaseEngine();
  last=elapsed=reads=fps=success=0;
  $('#loader').hidden=false;$('#retry').hidden=true;
  document.body.dataset.ready='loading';
  style=next;
  setAddress();
  if(url.has('check'))delete window.inspector;
  await init(true);
  changing=false;
  if(playing&&document.body.dataset.ready==='yes')await play();
}
for(const el of choices)el.onclick=()=>switchEdition(el.dataset.look);
async function init(switching=false){
  try{
    title();progress(0);
    canvas.dataset.style=style;
    const native=Boolean(navigator.gpu)&&url.get('gpu')!=='gl';
    // Avoid downloading a large scene on devices with no usable renderer.
    if(!native&&!canvas.getContext('webgl2',{powerPreference:'high-performance',antialias:false,alpha:false})){
      throw Error('浏览器尚未启用图形加速，请打开 WebGL 2 后重试。');
    }
    const [source]=await Promise.all([
      loadWorld(document.body.dataset.folder,p=>progress(p*.83),style),
      soundAt(style,audio.currentTime)
    ]);
    if(!switching){
      audio.muted=url.get('muted')==='1';visible=url.get('sub')!=='0';
      seek(url.has('t')?url.get('t'):20.5);
      preview=!url.has('t');
    }
    try{
      await start(source,native);
    }catch(e){
      if(!native||url.get('gpu')==='native')throw e;
      console.warn('WebGPU',e);
      releaseEngine();
      // A device may fail at first submission, after successful setup.
      // Keep the already decoded book for one WebGL attempt.
      await start(source,false);
    }
    $('#loader').hidden=true;
    document.body.dataset.engine=engine.name;
    document.body.dataset.ready='yes';
    if(url.has('check'))window.inspector={engine,seek,style,stats:()=>({...stats,fps,auto,quality})};
  }catch(e){failed(e)}
}
init();

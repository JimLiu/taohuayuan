// Compare the freestanding C++ pose evaluator against Three.js playback.
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
globalThis.window={};
const {Scene}=await import('../../src/live/scene.js');
const [cli,cache,...frames]=process.argv.slice(2);
if(!frames.length)throw Error('Usage: node check.mjs <pose binary> <cache> <frame> ...');
const raw={};
for(const k of ['geometry','world','tracks'])raw[k]=new Uint8Array(readFileSync(join(cache,k+'.bin'))).buffer;
const scene=new Scene(raw);
const eps=0.00012;
for(const f of frames) {
  const src=execFileSync(cli,[cache,f],{maxBuffer:128*1024*1024});
  const p=new Float32Array(src.buffer,src.byteOffset,src.length/4);
  scene.update((Number(f)-1)/24,16/9,{zoom:1,yaw:0,pitch:0,x:0,y:0});
  let cursor=0;
  function diff(arr){
    let high=0;
    for(let i=0;i<arr.length;i++)high=Math.max(high,Math.abs(arr[i]-p[cursor++]));
    return high;
  }
  const matrix=diff(scene.m);
  let position=0,normal=0;
  for(const o of scene.items.slice().sort((a,b)=>a.id-b.id)){
    if(!scene.tracks.morphIds.has(o.id))continue;
    scene.tracks.deform(+f,o.id,...o.arrays);
    position=Math.max(position,diff(o.arrays[0]));
    normal=Math.max(normal,diff(o.arrays[1]));
  }
  console.log('Frame',f,'max matrix / morph / normal error',matrix,position,normal);
  if(cursor!==p.length || !(matrix<=eps && position<.00001 && normal<.000001))throw Error('Motion test failed');
}

// Persistent binary pipe to the simplifier already distributed with three.js.
// Each job contains Float32 xyz and indexed triangles in little-endian order.
import { readSync,writeSync } from 'node:fs';
import { MeshoptSimplifier as opt } from '../../node_modules/three/examples/jsm/libs/meshopt_simplifier.module.js';
await opt.ready;
function read(a){
  const b=Buffer.from(a.buffer,a.byteOffset,a.byteLength);
  for(let i=0;i<b.length;){
    const n=readSync(0,b,i,b.length-i);
    if(!n){if(i)throw new Error('truncated input');return false}
    i+=n;
  }
  return a;
}
function send(a){
  const b=Buffer.from(a.buffer,a.byteOffset,a.byteLength);
  for(let i=0;i<b.length;)i+=writeSync(1,b,i,b.length-i);
}
for(;;){
  const job=read(new Uint32Array(6));
  if(!job)break;
  const [n,k,hi,mid,lo,mode]=job;
  const xyz=read(new Float32Array(3*n));
  const triangles=read(new Uint32Array(k));
  let last=triangles;
  for(const [i,count] of [hi,mid,lo].entries()){
    const target=Math.max(9,3*count);
    if(target>=last.length*.97){
      send(new Uint32Array([0]));
      continue;
    }
    const error=[.027,.102,.24][i];
    let out;
    if(mode===3){
      // Woven stems and patches are disconnected structures. Respect the
      // topology of each remaining strip instead of welding neighbours.
      [out]=opt.simplify(last,xyz,3,target,error,['Prune','Permissive']);
    }else{
      const flags=mode===1?['LockBorder','RegularizeLight']:mode===2?['Prune']:['Prune','Permissive'];
      [out]=opt.simplify(last,xyz,3,target,error,flags);
    }
    if(mode===0 && (out.length>target*1.65 || out.length<6)){
      const [coarse]=opt.simplifySloppy(triangles,xyz,3,null,target,.26);
      if(coarse.length>Math.min(6,target-1))out=coarse;
    }
    if(out.length<3 || out.length>=last.length*.98 || (mode===3 && out.length<target*.25)){
      send(new Uint32Array([0]));
      continue;
    }
    send(new Uint32Array([out.length]));
    send(out);
    last=out;
  }
}

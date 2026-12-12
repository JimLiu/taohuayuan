import moduleBytes from './brush-module.js';

const prepared=new WeakMap();

// A shared book can switch between ink and natural colours. Hold only the
// packed RGBA word from each 20-byte vertex for the trip back, not the mesh.
export function restorePalette(items,geometry){
  const colours=prepared.get(geometry);
  if(!colours)return;
  let at=0;
  for(const {n,vertices} of items){
    const words=new Uint32Array(vertices.buffer,vertices.byteOffset,n*5);
    for(let i=3;i<words.length;i+=5)words[i]=colours[at++];
  }
  prepared.delete(geometry);
}
let compiled;

function studio(){
  if(!globalThis.WebAssembly)throw Error('C++ 版本需要 WebAssembly');
  if(!compiled){
    const bytes=Uint8Array.from(atob(moduleBytes),ch=>ch.charCodeAt(0));
    compiled=new WebAssembly.Module(bytes);
  }
  return new WebAssembly.Instance(compiled,{}).exports;
}

// Share only the 24 optical and lighting values with C++.
// The unmodified lens data remains available on the next cut or style switch.
export function openRain(){
  const stage=studio(),ptr=stage.__heap_base.value;
  if(ptr+112>stage.memory.buffer.byteLength)stage.memory.grow(1);
  const lens=new Float32Array(stage.memory.buffer,ptr,24);
  const weather=new Float32Array(stage.memory.buffer,ptr+96,4);
  return (camera,time,result)=>{
    lens.set(camera.subarray(0,24));
    stage.weather(ptr,time,ptr+96);
    camera.set(lens);
    result.set(weather);
  };
}

// Each view owns one WASM heap. It holds the small set of animated transforms
// and one mesh at a time, never a second copy of the whole 3D environment.
export function openBrush(scene,buffer){
  const stage=studio();
  const {memory}=stage;
  let next=stage.__heap_base.value;
  function allocate(size){
    const base=next;next+=Math.ceil(size/16)*16;
    if(next>memory.buffer.byteLength)memory.grow(Math.ceil((next-memory.buffer.byteLength)/65536));
    return base;
  }
  function copy(src){
    const start=allocate(src.byteLength);
    new Uint8Array(memory.buffer,start,src.byteLength).set(new Uint8Array(src.buffer,src.byteOffset,src.byteLength));
    return start;
  }

  const {raw,m,items}=scene;
  const mat=copy(raw.material);
  const rest=copy(raw.rest),wind=copy(raw.breeze),petals=copy(raw.petal);
  const lens=allocate(128),poses=allocate(m.byteLength);
  if(!prepared.has(buffer)){
    const capacity=32768;
    const batch=allocate(capacity*20);
    const scratch=new Uint8Array(memory.buffer,batch,capacity*20);
    const colours=new Uint32Array(items.reduce((total,item)=>total+item.n,0));
    let at=0;
    for(const {n,vertices,offset,extent} of items){
      const words=new Uint32Array(vertices.buffer,vertices.byteOffset,n*5);
      for(let i=3;i<words.length;i+=5)colours[at++]=words[i];
      for(let i=0;i<n;i+=capacity){
        const count=Math.min(n-i,capacity);
        const chunk=vertices.subarray(i*20,(i+count)*20);
        scratch.set(chunk);
        if(stage.paint(batch,count,mat,raw.material.length/4,...offset,...extent)!==0)throw Error('水墨材质编号错误');
        chunk.set(scratch.subarray(0,chunk.length));
      }
    }
    prepared.set(buffer,colours);
  }
  const v=new Float32Array(memory.buffer,lens,32);
  const matrices=new Float32Array(memory.buffer,poses,m.length);
  return function conduct(camera,seconds){
    v.set(camera);
    matrices.set(m);
    if(stage.conduct(lens,seconds,poses,rest,m.length/12,wind,raw.breeze.length/4,petals)!==0)
      throw Error('水墨版的林木数据不完整');
    camera.set(v);
    m.set(matrices);
  };
}

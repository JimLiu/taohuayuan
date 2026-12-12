import {transportVersion,unpackMeshes} from './mesh-pack.js';

// The original Blender books use regular scripts so file:// still works.
// Published books retain the same entry scripts but store gzip bytes directly.
const callbacks = new Map();
window.WulingData = (name,payload) => callbacks.get(name)?.(payload);
function script(file,id) {
  return new Promise((resolve,reject)=>{
    const el=document.createElement('script');
    let bytes;
    if(id)callbacks.set(id,data=>{bytes=data});
    function clean(){ callbacks.delete(id); el.remove(); }
    el.async=true;
    el.onload=()=>{
      clean();
      if(id&&!bytes)reject(Error('三维数据不完整 · '+id));
      else resolve(bytes);
    };
    el.onerror=()=>{clean();reject(Error('没有找到三维场景 · '+file))};
    el.src=file;
    document.head.appendChild(el);
  });
}

function base64(data){
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(data);
  const s=atob(data), out=new Uint8Array(s.length);
  for(let i=0;i<s.length;i++)out[i]=s.charCodeAt(i);
  return out;
}

async function binary(url,wire,hash,signal){
  // Content-addressed URLs can reuse even an expired HTTP cache entry.
  // If a transfer was interrupted or cached incorrectly, retry it once.
  for(let attempt=0;attempt<2;attempt++){
    try{
      const response=await fetch(url,{
        signal,integrity:'sha256-'+hash,cache:attempt?'reload':'force-cache'
      });
      if(!response.ok)throw Error('HTTP '+response.status);
      const zip=await response.blob();
      if(zip.size!==wire)throw Error('文件长度错误');
      return zip;
    }catch(e){
      if(signal.aborted)throw e;
      if(attempt)throw Error('未能载入三维数据 · '+url+' · '+e.message);
    }
  }
}

async function unpack(part,folder,dest,signal){
  const {name,wire,hash}=part;
  const url=folder+'/'+name;
  const zip=hash?await binary(url,wire,hash,signal):new Blob([base64(await script(url,name))]);
  const stream=zip.stream().pipeThrough(new DecompressionStream('gzip'),{signal});
  const reader=stream.getReader();
  // Inflate straight into the destination. Never allocate a second complete
  // scene, or even an uncompressed 4 MiB response per concurrent download.
  let cursor=0;
  for(;;){
    const {value,done}=await reader.read();
    if(done)break;
    if(value.length>dest.length-cursor)throw Error('三维数据超出长度 · '+name);
    dest.set(value,cursor);
    cursor+=value.length;
  }
  if(cursor!==dest.length)throw Error('三维数据不完整 · '+name);
}

// Reuse the last loaded real-world book across lens changes. The alternate
// animated cast is a different set of meshes. Keep at most one book and
// release the CPU geometry on compact or memory-constrained devices.
let recent;
export async function loadWorld(folder,progress,style='real') {
  if(!window.DecompressionStream)throw Error('浏览器不支持本地解压');
  const key=folder+(style==='petal'?'/spring.js':'/manifest.js');
  if(recent?.key===key){
    progress(1,'ready');
    return {...recent.scene,style};
  }
  recent=null;
  window.WulingManifest=null;
  await script(key+'?v=13');
  const books=window.WulingManifest;
  const packed=books?.transport===transportVersion;
  if(books?.transport!==undefined&&!packed)throw Error('三维数据版本不兼容，请刷新页面');
  if(packed&&location.protocol==='file:')throw Error('请通过网站打开此版本，或使用原始离线场景');
  const filePattern=packed?/^\w+-\d+-[0-9a-f]{20}\.bin$/:/^\w+-\d+-[0-9a-f]{14}\.js$/;
  const tasks=[], scene={style};
  let total=0,done=0;
  for(const key of ['world','textures','geometry','tracks']){
    const parts=books?.[key];
    if(!Array.isArray(parts)||!parts.length)throw Error('缺少三维模型或动作');
    let n=0;
    for(const [i,part] of parts.entries()){
      if(!Array.isArray(part)||part.length!==(packed?4:2))throw Error('三维数据清单不完整');
      const [name,size,wire,hash]=part;
      if(typeof name!=='string'||!name.startsWith(key+'-'+i+'-')||!filePattern.test(name)||
         !Number.isInteger(size)||size<1||size>4194304||
         (packed&&(!Number.isInteger(wire)||wire<1||typeof hash!=='string'||!/^[A-Za-z0-9+/]{43}=$/.test(hash)))){
        throw Error('三维数据清单异常 · '+key);
      }
      tasks.push({name,size,wire,hash,key,at:n});
      n+=size;
    }
    scene[key]=new ArrayBuffer(n);
    total+=n;
  }
  const controller=new AbortController();
  let geometryLeft=books.geometry.length;
  async function reader(){
    let part;
    while(!controller.signal.aborted&&(part=tasks.shift())){
      const {key,size,at}=part;
      await unpack(part,folder,new Uint8Array(scene[key],at,size),controller.signal);
      // Restore geometry only once per download, while the other readers
      // continue fetching animation tapes. The two backends share this result.
      if(packed&&key==='geometry'&&--geometryLeft===0){
        await unpackMeshes(scene.geometry,controller.signal);
      }
      if(controller.signal.aborted)return;
      done+=size;
      progress(done/total,key);
    }
  }
  try{
    await Promise.all([reader(),reader(),reader()]);
  }catch(e){
    controller.abort();
    throw e;
  }
  if(style!=='petal'&&matchMedia('(pointer:fine)').matches&&
    (navigator.deviceMemory??8)>=8&&total<512*1024*1024)recent={key,scene};
  return scene;
}

export function readWorld(data){
  const dv=new DataView(data);
  let offset=0;
  const table=(type=Float32Array)=>{
    const bytes=dv.getUint32(offset,true);
    const start=offset+4;
    offset=start+bytes;
    return new type(data,start,bytes/4);
  };
  const material=table(), inst=table(), cam=table(), breeze=table(), poles=table(), impacts=table(), petal=table();
  const cuts=new Set(new Uint32Array(data,offset));
  const breezeInt=new Uint32Array(data,breeze.byteOffset,breeze.length);
  const fields=new Uint32Array(data,petal.byteOffset,2);
  const count=inst.length/16;
  const byMesh=[], real=new Uint32Array(data,inst.byteOffset,inst.length);
  const rest=new Float32Array(count*12);
  for(let i=0;i<count;i++){
    const id=real[i*16+15];
    (byMesh[id]??=[]).push(i);
    rest.set(inst.subarray(i*16,i*16+12),i*12);
  }
  return {material,rest,cam,cuts,breeze,breezeInt,fields,petal,byMesh,poles,impacts};
}

export function mapLayers(src){
  const view=new DataView(src);
  const items=[];
  let offset=0;
  while(offset<src.byteLength){
    const n=view.getUint32(offset,true),alpha=view.getUint32(offset+4,true);
    items.push(new Blob([new Uint8Array(src,offset+8,n)],{type:alpha?'image/png':'image/jpeg'}));
    offset+=n+8;
  }
  return items;
}
export async function loadMaps(gl,src){
  const items=mapLayers(src);
  const tex=gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D_ARRAY,tex);
  gl.texStorage3D(gl.TEXTURE_2D_ARRAY,10,gl.SRGB8_ALPHA8,768,768,Math.max(1,items.length));
  gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D_ARRAY,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
  for(let j=0;j<items.length;j+=5){
    const images=await Promise.all(items.slice(j,j+5).map(b=>createImageBitmap(b,{premultiplyAlpha:'none', colorSpaceConversion:'none'})));
    for(let i=0;i<images.length;i++){
      const bitmap=images[i];
      gl.texSubImage3D(gl.TEXTURE_2D_ARRAY,0,0,0,j+i,768,768,1,gl.RGBA,gl.UNSIGNED_BYTE,bitmap);
      bitmap.close();
    }
  }
  gl.generateMipmap(gl.TEXTURE_2D_ARRAY);
  return tex;
}

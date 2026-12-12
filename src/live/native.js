// WebGPU uses the same assets and sampled lens as the WebGL2 renderer. Each
// mesh has one base vertex and three index ranges. Across thousands of model
// instances, changing the lens never requires re-uploading static geometry.
import { Matrix4 } from 'three';
import { Scene } from './scene.js';
import { mapLayers } from './load.js';
import vertex from './vertex.wgsl?raw';
import {palette} from './palette.js';
import fragments from './art.wgsl?raw';

const depthRemap=new Matrix4().set(1,0,0,0, 0,1,0,0, 0,0,.5,.5, 0,0,0,1);
const projection=m=>depthRemap.clone().multiply(m);
const colorFormat='rgba16float',depthFormat='depth32float';
const kernel=`
  struct Blit {
    @builtin(position) clip: vec4f,
    @location(0) st: vec2f,
  }
  @vertex fn main(@builtin(vertex_index) i:u32) -> Blit {
    let st=vec2f(f32((i<<1u)&2u),f32(i&2u));
    return Blit(vec4f(st*vec2f(2.,-2.)+vec2f(-1.,1.),0.,1.),st);
  }
  @group(0) @binding(0) var source:texture_2d<f32>;
  @group(0) @binding(1) var filterTex:sampler;
  @fragment fn downsample(i:Blit) -> @location(0) vec4f {
    return textureSample(source,filterTex,i.st);
  }`;

async function atlas(device,bytes){
  const layers=mapLayers(bytes);
  const imgFormat='rgba8unorm-srgb';
  const levels=10;
  const array=device.createTexture({
    label:'染料与纹理',size:[768,768,Math.max(1,layers.length)],format:imgFormat,mipLevelCount:levels,
    usage:GPUTextureUsage.TEXTURE_BINDING|GPUTextureUsage.COPY_DST|GPUTextureUsage.RENDER_ATTACHMENT
  });
  const module=device.createShaderModule({code:kernel});
  const pipeline=await device.createRenderPipelineAsync({
    layout:'auto',vertex:{module,entryPoint:'main'},
    fragment:{module,entryPoint:'downsample',targets:[{format:imgFormat}]}
  });
  const sampling=device.createSampler({magFilter:'linear',minFilter:'linear'});
  const view=(layer,level)=>array.createView({dimension:'2d',baseArrayLayer:layer,
                      arrayLayerCount:1,baseMipLevel:level,mipLevelCount:1});
  for(let b=0;b<layers.length;b+=6){
    const images=await Promise.all(layers.slice(b,b+6).map(blob=>createImageBitmap(blob,
      {premultiplyAlpha:'none',colorSpaceConversion:'none'})));
    const encoder=device.createCommandEncoder();
    for(const [j,img] of images.entries()){
      const layer=b+j;
      device.queue.copyExternalImageToTexture({source:img},{texture:array,origin:[0,0,layer]},[768,768]);
      img.close();
      let last=view(layer,0);
      for(let m=1;m<levels;m++){
        const next=view(layer,m);
        const pass=encoder.beginRenderPass({colorAttachments:[{view:next,loadOp:'clear',storeOp:'store'}]});
        pass.setPipeline(pipeline);
        pass.setBindGroup(0,device.createBindGroup({layout:pipeline.getBindGroupLayout(0),entries:[
          {binding:0,resource:last},{binding:1,resource:sampling}
        ]}));
        pass.draw(3);pass.end();
        last=next;
      }
    }
    device.queue.submit([encoder.finish()]);
  }
  return array.createView({dimension:'2d-array'});
}

function resources(d) {
  const {VERTEX:V,FRAGMENT:F}=GPUShaderStage;
  const layout=entries=>d.createBindGroupLayout({entries:entries.map(([visibility,spec],binding)=>({binding,visibility,...spec}))});
  const read={buffer:{type:'read-only-storage'}},depth={texture:{sampleType:'depth'}};
  const scene=layout([[F|V,{buffer:{type:'uniform'}}],[V,read],[V,read],[V,read],
    [F,{texture:{viewDimension:'2d-array'}}],[F,{sampler:{}}]]);
  const light=layout([[F,depth],[F,{sampler:{type:'comparison'}}]]);
  const plate=layout([[F,{texture:{}}],[F,{texture:{}}],[F,depth],[F,{sampler:{}}]]);
  const group=(layout,items)=>d.createBindGroup({layout,entries:items.map((resource,binding)=>({resource,binding}))});
  const clamp=d.createSampler({magFilter:'linear',minFilter:'linear'});
  const wrap=d.createSampler({magFilter:'linear',minFilter:'linear',mipmapFilter:'linear',
    addressModeU:'repeat',addressModeV:'repeat'});
  const compare=d.createSampler({compare:'less-equal',magFilter:'linear',minFilter:'linear'});
  return {scene,light,plate,group,wrap,compare,clamp};
}

async function pipelines(d,b,format,style) {
  const module=d.createShaderModule({label:'武陵春 · 水光与材质',code:'const QICHUN = '+(style==='petal')+';\nconst INK = '+(style==='ink')+';\nconst RAIN = '+(style==='rain')+';\n'+vertex+'\n'+fragments+'\n'+palette});
  const info=await module.getCompilationInfo();
  const errors=info.messages.filter(m=>m.type==='error');
  if(errors.length)throw Error(errors.map(e=>e.lineNum+' '+e.message).join('\n'));
  const packed=[{arrayStride:20,attributes:[
    {shaderLocation:0,format:'uint16x4',offset:0},
    {shaderLocation:1,format:'snorm8x4',offset:8},
    {shaderLocation:2,format:'unorm8x4',offset:12},
    {shaderLocation:3,format:'float16x2',offset:16},
  ]}];
  const make=(id,groups,screen=false,z=true)=>{
    const output=id==='finish'?format:colorFormat;
    return d.createRenderPipelineAsync({
      label:id,layout:d.createPipelineLayout({bindGroupLayouts:groups}),
      vertex:{module,entryPoint:screen?'screen':'vertex',buffers:screen?[]:packed},
      fragment:{module,entryPoint:id,targets:id==='shade'?[]:[{format:output}]},
      depthStencil:z?{format:depthFormat,depthCompare:'less-equal',depthWriteEnabled:!screen}:undefined,
      primitive:{topology:'triangle-list',cullMode:'none'}
    });
  };
  const common=[b.scene,b.light],layers=[...common,b.plate];
  const [shade,paint,sky,river,grade]=await Promise.all([
    make('shade',[b.scene]),make('paint',common),make('dome',common,true),
    make('water',layers),make('finish',layers,true,false)
  ]);
  return {shade,paint,sky,river,grade};
}

function geometry(device,world) {
  let nv=0,ni=0,nf=0;
  for(const item of world.items){
    item.baseVertex=nv;
    nv+=item.n;
    item.baseIndex=ni;
    ni+=item.indices.byteLength/(item.long?4:2);
    item.deformOffset=item.morph?nf+1:0;
    if(item.morph)nf+=item.n*6;
  }
  const vert=device.createBuffer({size:nv*20,usage:GPUBufferUsage.VERTEX,mappedAtCreation:true});
  const elem=device.createBuffer({size:ni*4,usage:GPUBufferUsage.INDEX,mappedAtCreation:true});
  const vertices=new Uint8Array(vert.getMappedRange());
  const indices=new Uint32Array(elem.getMappedRange());
  for(const item of world.items){
    const {long,indices:index}=item;
    const Index=long?Uint32Array:Uint16Array;
    vertices.set(item.vertices,item.baseVertex*20);
    indices.set(new Index(index.buffer,index.byteOffset,index.byteLength/(long?4:2)),item.baseIndex);
    for(const range of item.ranges)range.start=item.baseIndex+range.at/(long?4:2);
    item.vertices=item.indices=null;
  }
  elem.unmap();vert.unmap();
  const storage=size=>device.createBuffer({size:Math.max(16,size),usage:GPUBufferUsage.STORAGE|GPUBufferUsage.COPY_DST});
  const shape=storage(nf*4), materials=storage(world.raw.material.byteLength);
  device.queue.writeBuffer(materials,0,world.raw.material);
  const poses=new Float32Array(nf);
  world.uploadShape=o=>{
    const [pos,norm]=o.arrays;
    const offset=o.deformOffset-1;
    for(let i=0,j=offset;i<pos.length;i+=3,j+=6){
      poses[j]=pos[i];poses[j+1]=pos[i+1];poses[j+2]=pos[i+2];
      poses[j+3]=norm[i];poses[j+4]=norm[i+1];poses[j+5]=norm[i+2];
    }
    device.queue.writeBuffer(shape,offset*4,poses,offset,o.n*6);
  };
  const data=new Float32Array(world.capacity*20);
  function layer(tex,b) {
    const camera=device.createBuffer({size:544,usage:GPUBufferUsage.UNIFORM|GPUBufferUsage.COPY_DST});
    const models=storage(data.byteLength);
    const bind=b.group(b.scene,[...[camera,models,materials,shape].map(buffer=>({buffer})),tex,b.wrap]);
    return {camera,models,bind};
  }
  function draw(pass,layer,mode,water=false){
    const {draws,cursor}=world.gather(mode,water);
    if(!cursor)return;
    const {mtx}=world;
    pass.setVertexBuffer(0,vert);
    pass.setIndexBuffer(elem,'uint32');
    for(const {o,count,first,range} of draws){
      for(let j=first;j<first+count;j++){
        const k=j*20;
        for(let r=0;r<12;r++)data[k+r]=mtx[j*12+r];
        data[k+12]=o.offset[0];data[k+13]=o.offset[1];data[k+14]=o.offset[2];
        data[k+15]=o.baseVertex;
        data[k+16]=o.extent[0];data[k+17]=o.extent[1];data[k+18]=o.extent[2];
        data[k+19]=o.deformOffset;
      }
      pass.drawIndexed(range.len,count,range.start,o.baseVertex,first);
    }
    device.queue.writeBuffer(layer.models,0,data,0,cursor/12*20);
  }
  return {draw,layer};
}

function target(device,width,height,depthOnly=false) {
  const size=[width,height];
  const make=format=>device.createTexture({size,format,usage:GPUTextureUsage.COPY_SRC|
    GPUTextureUsage.COPY_DST|GPUTextureUsage.TEXTURE_BINDING|GPUTextureUsage.RENDER_ATTACHMENT});
  const color=depthOnly?null:make(colorFormat);
  const depth=make(depthFormat);
  const rgb=color?.createView(),z=depth.createView();
  function pass(encoder,loadOp='clear'){
    return encoder.beginRenderPass({
      colorAttachments:rgb?[{view:rgb,loadOp,storeOp:'store'}]:[],
      depthStencilAttachment:{view:z,depthLoadOp:loadOp,depthStoreOp:'store',depthClearValue:1}
    });
  }
  function copy(encoder,dest) {
    encoder.copyTextureToTexture({texture:color},{texture:dest.color},size);
    encoder.copyTextureToTexture({texture:depth},{texture:dest.depth},size);
  }
  return {color,depth,rgb,z,pass,copy,dispose(){color?.destroy();depth.destroy()}};
}
function renderLoop(canvas,ctx,d,tex,program,b,world){
  const size=world.shadowSize;
  const shadow=target(d,size,size,true);
  const shadowGroup=b.group(b.light,[shadow.z,b.compare]);
  const mesh=geometry(d,world);
  const layers=Array.from({length:4},()=>mesh.layer(tex,b));
  const uniform=new Float32Array(136);
  let width=0,height=0,base,wet,mirror,post,postWet;
  function resize(w,h) {
    if(w===width&&h===height)return;
    width=w;height=h;
    canvas.width=w;canvas.height=h;
    base?.dispose();wet?.dispose();mirror?.dispose();
    base=target(d,w,h);
    wet=target(d,w,h);
    mirror=target(d,Math.ceil(w*.53),Math.ceil(h*.53));
    post=b.group(b.plate,[mirror.rgb,base.rgb,base.z,b.clamp]);
    postWet=b.group(b.plate,[mirror.rgb,wet.rgb,wet.z,b.clamp]);
  }
  function setScene(pass,mode){
    const {v}=world;
    const matrix=projection(mode===1?world.light:mode===2?world.mirror:world.vp);
    uniform.set(matrix.elements,0);
    uniform.set(projection(world.light).elements,16);
    uniform.set(matrix.invert().elements,32);
    (mode===2?world.mirrorEye:world.eye).toArray(uniform,48);
    uniform[51]=world.time;
    uniform.set(v.subarray(16,24),52);
    uniform.set(v.subarray(28,32),60);
    uniform.set([v[3],world.focus,v[11],v[15],width,height,...world.depth,world.plane,2*world.span/size,mode,size],64);
    uniform.set(world.waves,76);
    uniform.set(world.weather,116);
    uniform.set(world.soles,120);
    const layer=layers[mode];
    d.queue.writeBuffer(layer.camera,0,uniform);
    pass.setBindGroup(0,layer.bind);
    if(mode!==1)pass.setBindGroup(1,shadowGroup);
    return layer;
  }
  function background(encoder,target,mode) {
    const pass=target.pass(encoder);
    const layer=setScene(pass,mode);
    pass.setPipeline(program.sky);pass.draw(3);
    pass.setPipeline(program.paint);
    mesh.draw(pass,layer,mode);
    pass.end();
  }
  return (seconds,control,widthLimit=1600)=>{
    const w=Math.max(1,canvas.clientWidth),h=Math.max(1,canvas.clientHeight);
    const ratio=Math.min(devicePixelRatio||1,widthLimit/Math.max(w,h));
    resize(Math.max(16,Math.round(w*ratio)),Math.max(16,Math.round(h*ratio)));
    world.update(seconds,w/h,control);
    const encoder=d.createCommandEncoder({label:'武陵春 · 一帧'});
    const sun=shadow.pass(encoder);
    const sunCam=setScene(sun,1);
    sun.setPipeline(program.shade);
    mesh.draw(sun,sunCam,1);
    sun.end();
    if(world.overWater)background(encoder,mirror,2);
    background(encoder,base,0);
    if(world.overWater){
      base.copy(encoder,wet);
      const waves=wet.pass(encoder,'load');
      const main=setScene(waves,3);
      waves.setBindGroup(2,post);
      waves.setPipeline(program.river);mesh.draw(waves,main,0,true);
      waves.end();
    }
    const out=encoder.beginRenderPass({colorAttachments:[{
      view:ctx.getCurrentTexture().createView(),loadOp:'clear',storeOp:'store'
    }]});
    out.setPipeline(program.grade);
    out.setBindGroup(0,layers[0].bind);
    out.setBindGroup(1,shadowGroup);
    out.setBindGroup(2,world.overWater?postWet:post);
    out.draw(3);
    out.end();
    d.queue.submit([encoder.finish()]);
    return {faces:world.faces,calls:world.batches,eye:world.eye.toArray()};
  };
}

export async function startGPU(canvas,source,progress) {
  const adapter=await navigator.gpu.requestAdapter({powerPreference:'high-performance'});
  if(!adapter || adapter.info?.isFallbackAdapter)throw Error('没有可用的 WebGPU 硬件');
  const d=await adapter.requestDevice();
  try{
    const warnings=[];
    d.onuncapturederror=e=>{
      if(warnings.length<3){warnings.push(e.error.message);console.error(e.error.message)}
    };
    d.pushErrorScope('validation');
    const fmt=navigator.gpu.getPreferredCanvasFormat();
    const b=resources(d);
    const [pipeline,tex]=await Promise.all([pipelines(d,b,fmt,source.style),atlas(d,source.textures)]);
    progress(.91,'textures');
    const world=new Scene(source);
    const ctx=canvas.getContext('webgpu');
    if(!ctx)throw Error('浏览器无法建立 WebGPU 画布');
    ctx.configure({device:d,format:fmt,alphaMode:'opaque'});
    const frame=renderLoop(canvas,ctx,d,tex,pipeline,b,world);
    const error=await d.popErrorScope();
    if(error)throw Error(error.message);
    progress(1,'done');
    return {world,device:d,frame,name:'WebGPU',warnings};
  }catch(e){
    d.destroy();
    throw e;
  }
}

import {loadMaps} from './load.js';
import {World} from './world.js';
import vert from './world.vert?raw';
import {glPalette} from './palette.js';
import common from './common.glsl?raw';
import flowers from './bloom.glsl?raw';
import paint from './paint.frag?raw';
import water from './water.frag?raw';
import finish from './finish.frag?raw';
const header='#version 300 es\nprecision highp float;\nprecision highp int;\n';
const screen='out vec2 st;void main(){st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*st-1.,1.,1.);}';
const sky='in vec2 st;out vec4 frag;uniform mat4 inv;void main(){vec4 pos=inv*vec4(st*2.-1.,.7,1.);frag=vec4(sky(normalize(pos.xyz/pos.w-eye)),1.);}';
const shadow='in vec2 uv;in vec4 layer;void main(){if((abs(layer.z-1.)<.4||abs(layer.z-4.)<.4||abs(layer.z-19.)<.4)&&discardBloom(uv))discard;if(abs(layer.z-6.)<.4&&layer.w>.5&&texture(maps,vec3(uv.x,1.-uv.y,layer.w-1.)).a<.38)discard;}';
function program(g,v,f){
  const p=g.createProgram();
  for(const [mode,text] of [[g.VERTEX_SHADER,v],[g.FRAGMENT_SHADER,common.replace('/*PALETTE*/',glPalette)+flowers+f]]){
    const shader=g.createShader(mode);
    const style=g.canvas.dataset.style;
    g.shaderSource(shader,header+'const bool QICHUN = '+(style==='petal')+';\nconst bool INK = '+(style==='ink')+';\nconst bool RAIN = '+(style==='rain')+';\n'+text);
    g.compileShader(shader);
    if(!g.getShaderParameter(shader,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(shader));
    g.attachShader(p,shader);
    g.deleteShader(shader);
  }
  g.linkProgram(p);
  if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));
  const attrs={id:p};
  for(let j=0;j<g.getProgramParameter(p,g.ACTIVE_UNIFORMS);j++){
    const name=g.getActiveUniform(p,j).name;
    attrs[name.split('[')[0]]=g.getUniformLocation(p,name);
  }
  return new Proxy(attrs,{get:(o,k)=>o[k]??null});
}
function target(g,w,h,depthOnly,hdr){
  const fb=g.createFramebuffer();g.bindFramebuffer(g.FRAMEBUFFER,fb);
  function add(internal,bind,sample){
    const obj=g.createTexture();
    g.bindTexture(g.TEXTURE_2D,obj);
    g.texStorage2D(g.TEXTURE_2D,1,internal,w,h);
    for(const side of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,side,sample);
    for(const side of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,side,g.CLAMP_TO_EDGE);
    g.framebufferTexture2D(g.FRAMEBUFFER,bind,g.TEXTURE_2D,obj,0);
    return obj;
  }
  const color=depthOnly?null:add(hdr?g.RGBA16F:g.RGBA8,g.COLOR_ATTACHMENT0,g.LINEAR);
  const depth=add(g.DEPTH_COMPONENT24,g.DEPTH_ATTACHMENT,depthOnly?g.LINEAR:g.NEAREST);
  if(depthOnly){
    g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_MODE,g.COMPARE_REF_TO_TEXTURE);
    g.drawBuffers([g.NONE]);g.readBuffer(g.NONE);
  }
  if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('浏览器未能建立深度缓冲区');
  return {fb,w,h,color,depth,free:()=>{g.deleteFramebuffer(fb);g.deleteTexture(depth);if(color)g.deleteTexture(color)}};
}
export async function startGL(canvas,source,progress){
  const g=canvas.getContext('webgl2',{powerPreference:'high-performance',antialias:false,alpha:false,preserveDrawingBuffer:false});
  if(!g)throw Error('浏览器尚未启用 WebGL 2');
  const hdr=!!g.getExtension('EXT_color_buffer_float');
  const lit=program(g,vert,paint),sun=program(g,vert,shadow),river=program(g,vert,water);
  const grade=program(g,screen,finish),dome=program(g,screen,sky);
  const atlas=await loadMaps(g,source.textures);
  progress(.91,'textures');
  const world=new World(g,source);
  const shade=target(g,2048,2048,true,false);
  let base,wet,mirror;
  const bind=(slot,tex,loc,kind=g.TEXTURE_2D)=>{
    if(loc===null)return;
    g.activeTexture(g.TEXTURE0+slot);g.bindTexture(kind,tex);g.uniform1i(loc,slot);
  };
  function use(p,pass){
    const {v}=world;
    g.useProgram(p.id);
    bind(0,world.material,p.materials);bind(1,world.table,p.matrices);
    bind(2,atlas,p.maps,g.TEXTURE_2D_ARRAY);bind(3,shade.depth,p.shadows);
    g.uniformMatrix4fv(p.shadowMatrix,false,world.light.elements);
    g.uniform1f(p.time,world.time);
    if(p.weather)g.uniform4fv(p.weather,world.weather);
    if(p.soles)g.uniform4fv(p.soles,world.soles);
    g.uniform1f(p.eps,2*world.span/shade.w);
    g.uniform1f(p.plane,world.plane);
    g.uniform1i(p.pass,pass);
    g.uniform2f(p.resolution,base.w,base.h);
    g.uniform2fv(p.zrange,world.depth);
    g.uniform3fv(p.eye,(pass===2?world.mirrorEye:world.eye).toArray());
    g.uniform4fv(p.sun,v,16,4);g.uniform4fv(p.light,v,20,4);
  }
  function set(t){
    g.bindFramebuffer(g.FRAMEBUFFER,t?.fb??null);
    g.viewport(0,0,t?.w??canvas.width,t?.h??canvas.height);
    g.clear(g.DEPTH_BUFFER_BIT|g.COLOR_BUFFER_BIT);
  }
  function drawBackground(t,pass){
    set(t);
    use(dome,pass);
    g.uniformMatrix4fv(dome.inv,false,(pass===2?world.mirror:world.vp).clone().invert().elements);
    g.disable(g.DEPTH_TEST);g.drawArrays(g.TRIANGLES,0,3);
    g.enable(g.DEPTH_TEST);use(lit,pass);world.draw(lit,pass);
  }
  function frame(seconds,control,widthLimit=1600){
    const cssW=canvas.clientWidth,cssH=canvas.clientHeight;
    const aspect=cssW/cssH;
    const dpr=Math.min(window.devicePixelRatio||1,widthLimit/Math.max(cssW,cssH));
    const w=Math.max(16,Math.round(cssW*dpr)),h=Math.max(16,Math.round(cssH*dpr));
    if(!base||w!==base.w||h!==base.h){
      canvas.width=w;canvas.height=h;
      if(base){base.free();wet.free();mirror.free()}
      base=target(g,w,h,false,hdr);
      wet=target(g,w,h,false,hdr);
      mirror=target(g,Math.ceil(w*.51),Math.ceil(h*.51),false,hdr);
    }
    world.update(seconds,aspect,control);
    const {v,overWater}=world;
    g.enable(g.DEPTH_TEST);g.depthFunc(g.LEQUAL);
    set(shade);use(sun,1);world.draw(sun,1);
    if(overWater)drawBackground(mirror,2);
    drawBackground(base,0);
    if(overWater){
      g.bindFramebuffer(g.READ_FRAMEBUFFER,base.fb);
      g.bindFramebuffer(g.DRAW_FRAMEBUFFER,wet.fb);
      g.blitFramebuffer(0,0,w,h,0,0,w,h,g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT,g.NEAREST);
      g.bindFramebuffer(g.FRAMEBUFFER,wet.fb);
      use(river,0);
      bind(4,mirror.color,river.reflection);bind(5,base.color,river.baseMap);bind(6,base.depth,river.underneath);
      g.uniform4fv(river.boat,v,28,4);
      g.uniform4fv(river.taps,world.waves);
      world.draw(river,0,true);
    }
    set(null);g.disable(g.DEPTH_TEST);use(grade,0);
    const result=overWater?wet:base;
    bind(4,result.color,grade.plate);bind(5,result.depth,grade.zmap);
    if(grade.inv)g.uniformMatrix4fv(grade.inv,false,world.vp.clone().invert().elements);
    g.uniform4f(grade.lens,v[3],world.focus,v[11],v[15]);
    g.drawArrays(g.TRIANGLES,0,3);
    return {faces:world.faces,calls:world.batches,eye:world.eye.toArray()};
  }
  progress(1,'done');
  return {frame,world,gl:g,name:'WebGL 2'};
}

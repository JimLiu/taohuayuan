import {Matrix4,Vector3,Frustum} from 'three';
import {readTracks} from './tracks.js';
import {readWorld} from './load.js';
import {openBrush,openRain,restorePalette} from './brush.js';
const UP=new Vector3(0,0,1);
const sin=Math.sin,cos=Math.cos;
const vec=(...v)=>new Vector3(...v);


// Retain one compact description of the meshes. Both back ends use the same
// visibility decisions, lens, animation, water contacts and quantization.
function readMeshes(data,owners){
  const items=[];
  let at=0;
  while(at<data.byteLength){
    const [id,flags,n,a,b,c,kind,tag]=new Uint32Array(data,at,8);
    const [x,y,z,s,t,u]=new Float32Array(data,at+32,6);
    const morph=!!(flags&1),long=!!(flags&2);
    at+=56;

    const vertices=new Uint8Array(data,at,20*n);
    const arrays=morph?[new Float32Array(n*3),new Float32Array(n*3)]:[];
    at+=20*n;
    const ranges=[],base=at;
    for(const len of [a,b,c]){
      ranges.push(len?{at:at-base,len}:ranges.at(-1));
      at+=long?4*len:2*(len+(len%2));
    }

    const indices=new Uint8Array(data,base,at-base);
    const ids=owners[id];
    if(!ids)continue;
    const bins=[0,1,2].map(()=>new Int32Array(ids.length));

    items.push({id,kind,tag,vertices,indices,long,n,ranges,ids,bins,sizes:[0,0,0],morph,arrays,
      x:x+s*.5,y:y+t*.5,z:z+u*.5,r:Math.hypot(s,t,u)*.5*(morph?1.34:1),
      offset:[x,y,z],extent:[s/65535,t/65535,u/65535],stamp:0});
  }
  if(at!==data.byteLength)throw Error('网格长度异常');
  return items;
}

function vegetation(w,m,t){
  const {rest:r,breeze:q,breezeInt:b,petal:f,fields}=w;
  for(let i=0;i<q.length;i+=4){
    const k=b[i]*12,p=q[i+2],v=q[i+3],a=q[i+1];
    const g=a*(.68*sin(p+t*1.72)+.32*cos(v+t*3.22)+.19*sin(t*5+.8*p));
    const e=-.38*g+.1862*a*sin(2.47*t+.37*v-p);
    const sx=sin(e),cx=cos(e),sy=sin(g),cy=cos(g);
    for(let j=k;j<k+9;j+=3){
      const z=r[j+1]*sx+r[j+2]*cx;
      m[j]=r[j]*cy+z*sy;
      m[j+1]=r[j+1]*cx-r[j+2]*sx;
      m[j+2]=-r[j]*sy+z*cy;
    }
  }
  for(let j=0;j<fields[1];j++){
    const k=6+j*7,i=(fields[0]+j)*12;
    const a=f[k+2]+f[k+3]*t,h=a-Math.floor(a),tilt=f[k+4]+f[k+5]*t;
    const wave=t*1.3+f[k+1]*.255;
    const r=Math.max(.00001,f[k+6]*Math.min(1,32*Math.min(h,1-h)));
    const y=sin(tilt),x=sin(y),z=sin(wave),X=cos(y),Y=cos(tilt),Z=cos(wave);
    m[i]=r*Y*Z;m[i+1]=r*Y*z;m[i+2]=-r*y;
    m[i+3]=r*(Z*y*x-X*z);m[i+4]=r*(z*y*x+X*Z);m[i+5]=r*Y*x;
    m[i+6]=r*(Z*y*X+z*x);m[i+7]=r*(z*y*X-Z*x);m[i+8]=r*Y*X;
    m[i+9]=f[2]+f[k]+z+y*.119+h*1.42;m[i+10]=f[3]+f[k+1]+h*.89;m[i+11]=f[4]+(1-h)*f[5];
  }
}


export class Scene {
  constructor(data){
    this.detail=1;
    this.raw=readWorld(data.world);
    this.m=this.raw.rest.slice();
    this.tracks=readTracks(data.tracks);
    this.items=readMeshes(data.geometry,this.raw.byMesh);
    if(data.style!=='ink')restorePalette(this.items,data.geometry);
    this.conduct=data.style==='ink'?openBrush(this,data.geometry):null;
    this.soles=new Float32Array(16);
    this.footprints=[];
    if(data.style==='ink'){
      // Only the ink pass distinguishes the horn from the lane pigment.
      // Do not mutate the shared world when the viewer changes styles.
      this.raw.material=this.raw.material.slice();
      for(const item of this.items)if(item.tag&1){
        const mat=new DataView(item.vertices.buffer,item.vertices.byteOffset).getUint16(6,true);
        this.raw.material[4*mat+2]=30;
        this.footprints.push(...item.ids);
      }
    }
    this.weather=new Float32Array(4);
    this.weatherAt=data.style==='rain'?openRain():null;
    this.capacity=this.items.reduce((tot,o)=>tot+o.ids.length,0);
    this.rows=Math.ceil(this.capacity/512);
    this.mtx=new Float32Array(this.rows*512*12);
    this.waves=new Float32Array(40);
    this.shadowSize=2048;
  }
  update(seconds,aspect,control){
    const {cam,cuts}=this.raw;
    const frame=Math.max(1,Math.min(5952,seconds*24+1));
    const f=Math.floor(frame),a=(f-1)*32;
    const t=f===5952||cuts.has(f+1)?0:frame-f;
    const v=cam.slice(a,a+32);
    if(t)for(let j=0;j<32;j++)v[j]+=(cam[a+32+j]-v[j])*t;
    this.tick=f+t;
    this.detail=control.detail??.85;
    this.time=frame/24;
    this.v=v;
    this.tracks.animate(this.tick,this.m);
    if(this.conduct)this.conduct(v,this.time);
    else vegetation(this.raw,this.m,this.time);
    if(this.weatherAt)this.weatherAt(v,this.tick/24,this.weather);
    for(let i=0;i<Math.min(4,this.footprints.length);i++){
      const pos=this.footprints[i]*12+9;
      this.soles.set(this.m.subarray(pos,pos+3),4*i);
      this.soles[4*i+3]=Number(this.m[pos+2]>-1);
    }
    const forward=vec().fromArray(v,4).normalize();
    const pos=vec().fromArray(v);
    const aim=pos.clone().addScaledVector(forward,v[7]);
    const dir=pos.clone().sub(aim);
    const length=dir.length()*control.zoom;
    const phi=Math.max(-1.51,Math.min(1.51,Math.asin(dir.z/dir.length())+control.pitch));
    const th=Math.atan2(dir.y,dir.x)+control.yaw;
    dir.set(cos(phi)*cos(th),cos(phi)*sin(th),sin(phi));
    const right=vec().crossVectors(UP,dir).normalize(),up=vec().crossVectors(dir,right);
    aim.addScaledVector(right,control.x*v[7]).addScaledVector(up,control.y*v[7]);
    pos.copy(aim).addScaledVector(dir,length);
    this.eye=pos; this.aim=aim;
    this.sun=vec().fromArray(v,16).normalize();
    this.focus=length;
    const near=Math.max(.008,Math.min(.075,length*.027)),far=1720;
    this.depth=[near,far];
    const halfWidth=near*18/v[3]*Math.max(1,aspect/(this.weatherAt?2:16/9));
    const halfHeight=halfWidth/aspect;
    const P=new Matrix4().makePerspective(-halfWidth,halfWidth,halfHeight,-halfHeight,near,far);
    const R=new Matrix4().makeBasis(right,up,dir).setPosition(pos).invert();
    this.vp=P.multiply(R);
    const paddy=f>=2694&&f<2858;
    this.plane=paddy?.119:pos.y>65?-.13:0;
    this.mirror=this.vp.clone().multiply(new Matrix4().makeScale(1,1,-1).setPosition(0,0,2*this.plane));
    this.mirrorEye=pos.clone();this.mirrorEye.z=2*this.plane-pos.z;
    const span=Math.max(2.2,Math.min(85,length*1.388+1.54));
    const sunPos=aim.clone().addScaledVector(this.sun,142);
    const S=new Matrix4().lookAt(sunPos,aim,UP).setPosition(sunPos).invert();
    const size=span*2/this.shadowSize;
    for(const k of [12,13])S.elements[k]=Math.round(S.elements[k]/size)*size;
    this.light=new Matrix4().makeOrthographic(-span,span,span,-span,1,390).multiply(S);
    this.span=span;
    this.batches=0;this.faces=0;
    this.overWater=paddy||pos.x> -70 && (pos.y<46||pos.y>=62&&pos.y<112&&(pos.y<103||aim.y<104||pos.x< -5));
    if(this.overWater)this.waterHits();
  }

  waterHits(){
    const {waves,raw}=this;
    waves.fill(0);
    const marks=raw.impacts;
    // Compact the live window. The film can have dozens of impacts,
    // while only eight can overlap. Reserve the last two slots for the pole.
    let slot=0;
    for(let i=0;i<marks.length&&slot<32;i+=4){
      const age=(this.tick-marks[i+3])/24;
      if(age<0||age>=1.65)continue;
      waves[slot++]=marks[i];
      waves[slot++]=marks[i+1]-(marks[i+1]<50?.134*age:0);
      waves[slot++]=marks[i+2];
      waves[slot++]=age;
    }
    for(let j=0;j<2;j++){
      const i=Math.max(0,Math.floor(this.tick)-1-j*5)*3;
      if(raw.poles[i+2]<.01)waves.set([raw.poles[i],raw.poles[i+1],.58,.09+.19*j],32+j*4);
    }
  }
  gather(pass,water=false){
    const {m,mtx,eye,v}=this;
    const shadow=pass===1,mirror=pass===2;
    const matrix=shadow?this.light:mirror?this.mirror:this.vp;
    const planes=new Frustum().setFromProjectionMatrix(matrix).planes;
    const draws=[];
    let cursor=0;
    const eco=this.detail<.74;
    const screen=(shadow?570:mirror?565:1380)*v[3]/36*this.detail;
    const south=eye.y<54 && eye.x> -80;
    const interior=eye.x< -80;
    const clip=shadow?this.span*2.1:mirror?68:140;
    for(const o of this.items){
      if((o.kind===2)!==water)continue;
      const {ids,x,y,z,r,bins,sizes,kind}=o;
      if(shadow&&(kind===3||kind===19||r>86&&kind===9))continue;
      if(kind===3&&interior)continue;
      if(kind===9&&r>86&&(south&&y>90&&!mirror||!south&&y<0||interior||mirror))continue;
      if(interior&&kind===19)continue;
      if(mirror&&kind===18&&this.plane<=0)continue;
      sizes[0]=sizes[1]=sizes[2]=0;
      instance:for(let j=0;j<ids.length;j++){
        const id=ids[j]*12;
        if(m[id+11]<-200)continue;
        const X=m[id]*x+m[id+3]*y+m[id+6]*z+m[id+9];
        const Y=m[id+1]*x+m[id+4]*y+m[id+7]*z+m[id+10];
        const Z=m[id+2]*x+m[id+5]*y+m[id+8]*z+m[id+11];
        const radius=r*Math.sqrt(Math.max(m[id]**2+m[id+1]**2+m[id+2]**2,m[id+3]**2+m[id+4]**2+m[id+5]**2,m[id+6]**2+m[id+7]**2+m[id+8]**2));
        if(radius<.0001 || mirror&&Z+radius<this.plane)continue;
        for(let k=0;k<6;k++){
          const p=planes[k],n=p.normal;
          if(n.x*X+n.y*Y+n.z*Z+p.constant < -radius)continue instance;
        }
        if(!water){
          if(interior&&X-radius>-75||!interior&&X+radius<-80&&Y>85&&Y<148&&radius<14)continue;
          if(south&&Y-radius>64&&kind!==19&&kind!==3)continue;
          if(!south&&Y+radius<38&&kind!==19&&kind!==3)continue;
        }
        const d=Math.sqrt((X-eye.x)**2+(Y-eye.y)**2+(Z-eye.z)**2);
        const px=screen*radius/Math.max(.014,d);
        if(px<(shadow?1.45:mirror?1.14:.68))continue;
        const reach=mirror&&!eco&&(kind===1||kind===7)?105:clip;
        if(d-radius>reach && kind!==3 && kind!==19)continue;
        if(mirror&&kind===4&&d>35+radius)continue;
        if(kind===19&&d>265+radius)continue;
        if(shadow&&kind===4&&d>Math.min(13,this.focus+6)+radius)continue;
        if(kind===18&&d>18+radius)continue;
        if(eco&&kind===4&&radius<2&&d>25+3*radius)continue;
        if(o.kind===4&&radius<1.5&&d>52+radius*3)continue;
        const important=o.morph||kind>=22||kind===5||kind===18;
        const foliage=kind===1&&r>2&&ids.length>3;
        const projected=px*(important?1.51:kind===4?.73:foliage?.76:1.);
        // Keep small strands of the same portrait at the same LOD.
        const hair=kind===25||!!(o.tag&1)||(kind===10&&px>r*350);
        const lod=shadow||mirror?(projected>210?1:2):hair||projected>243?0:projected>66?1:2;
        bins[lod][sizes[lod]++]=id;
      }
      if(sizes[0]+sizes[1]+sizes[2]===0)continue;
      if(o.morph&&o.stamp!==this.tick){
        this.tracks.deform(this.tick,o.id,o.arrays[0],o.arrays[1]);

        this.uploadShape(o);
        o.stamp=this.tick;
      }
      for(let lod=0;lod<3;lod++){
        const count=sizes[lod];
        if(!count)continue;
        const range=o.ranges[lod];
        draws.push({o,count,first:cursor/12,range});
        this.batches++;this.faces+=range.len/3*count;
        for(let j=0;j<count;j++){
          const start=bins[lod][j];
          for(let k=0;k<12;k++)mtx[cursor++]=m[start+k];
        }
      }
    }

    return {draws,matrix,cursor};
  }
}

(function(){function*e(e,t){let n=new Uint8Array(e),r=new DataView(e),i=new Uint8Array,a=0;function*o(e,r){let o=e*r;i.length<o&&(i=new Uint8Array(2**Math.ceil(Math.log2(o)))),i.set(n.subarray(a,a+o));for(let o=0;o<r;++o){let s=e*o;if(t)for(let t=0,c=a+o;t<e;++t,c+=r)n[c]=i[s+t];else for(let t=0,c=o;t<e;++t,c+=r)n[a+s+t]=i[c];e>=32768&&(yield)}}function s(e,n,r){let i=0;if(t)for(let t=n;t<e.length;t+=r){let n=e[t];i=i+(n>>>1^-(n&1))|0,e[t]=i}else{let t=32-8*e.BYTES_PER_ELEMENT;for(let a=n;a<e.length;a+=r){let n=e[a],r=n-i<<t>>t;e[a]=r<<1^r>>31,i=n}}}for(;a<n.length;){if(a+56>n.length)throw Error(`网格头不完整`);let i=r.getUint32(a+4,!0)&2?Uint32Array:Uint16Array,c=i.BYTES_PER_ELEMENT,l=r.getUint32(a+8,!0),u=0;for(let e=12;e<=20;e+=4){let t=r.getUint32(a+e,!0);u+=t+(c===2?t&1:0)}if(a+=56,a+20*l+c*u>n.length)throw Error(`网格数据不完整`);t&&(yield*o(l,20));let d=new Uint16Array(e,a,l*10);for(let e of[0,1,2,8,9])s(d,e,10),l>=32768&&(yield);t||(yield*o(l,20)),a+=20*l,t&&(yield*o(u,c)),s(new i(e,a,u),0,1),t||(yield*o(u,c)),a+=c*u,yield}}async function t(t,n){let r=e(t,!0);for(;;){if(n.aborted)throw n.reason;let e=performance.now()+5;do if(r.next().done)return;while(performance.now()<e);globalThis.scheduler?.yield?await globalThis.scheduler.yield():await new Promise(e=>setTimeout(e,0))}}var n=new Map;window.WulingData=(e,t)=>n.get(e)?.(t);function r(e,t){return new Promise((r,i)=>{let a=document.createElement(`script`),o;t&&n.set(t,e=>{o=e});function s(){n.delete(t),a.remove()}a.async=!0,a.onload=()=>{s(),t&&!o?i(Error(`三维数据不完整 · `+t)):r(o)},a.onerror=()=>{s(),i(Error(`没有找到三维场景 · `+e))},a.src=e,document.head.appendChild(a)})}function i(e){if(Uint8Array.fromBase64)return Uint8Array.fromBase64(e);let t=atob(e),n=new Uint8Array(t.length);for(let e=0;e<t.length;e++)n[e]=t.charCodeAt(e);return n}async function a(e,t,n,r){for(let i=0;i<2;i++)try{let a=await fetch(e,{signal:r,integrity:`sha256-`+n,cache:i?`reload`:`force-cache`});if(!a.ok)throw Error(`HTTP `+a.status);let o=await a.blob();if(o.size!==t)throw Error(`文件长度错误`);return o}catch(t){if(r.aborted)throw t;if(i)throw Error(`未能载入三维数据 · `+e+` · `+t.message)}}async function o(e,t,n,o){let{name:s,wire:c,hash:l}=e,u=t+`/`+s,d=(l?await a(u,c,l,o):new Blob([i(await r(u,s))])).stream().pipeThrough(new DecompressionStream(`gzip`),{signal:o}).getReader(),f=0;for(;;){let{value:e,done:t}=await d.read();if(t)break;if(e.length>n.length-f)throw Error(`三维数据超出长度 · `+s);n.set(e,f),f+=e.length}if(f!==n.length)throw Error(`三维数据不完整 · `+s)}var s;async function c(e,n,i=`real`){if(!window.DecompressionStream)throw Error(`浏览器不支持本地解压`);let a=e+(i===`petal`?`/spring.js`:`/manifest.js`);if(s?.key===a)return n(1,`ready`),{...s.scene,style:i};s=null,window.WulingManifest=null,await r(a+`?v=13`);let c=window.WulingManifest,l=c?.transport===`mesh-gzip-v1`;if(c?.transport!==void 0&&!l)throw Error(`三维数据版本不兼容，请刷新页面`);if(l&&location.protocol===`file:`)throw Error(`请通过网站打开此版本，或使用原始离线场景`);let u=l?/^\w+-\d+-[0-9a-f]{20}\.bin$/:/^\w+-\d+-[0-9a-f]{14}\.js$/,d=[],f={style:i},p=0,m=0;for(let e of[`world`,`textures`,`geometry`,`tracks`]){let t=c?.[e];if(!Array.isArray(t)||!t.length)throw Error(`缺少三维模型或动作`);let n=0;for(let[r,i]of t.entries()){if(!Array.isArray(i)||i.length!==(l?4:2))throw Error(`三维数据清单不完整`);let[t,a,o,s]=i;if(typeof t!=`string`||!t.startsWith(e+`-`+r+`-`)||!u.test(t)||!Number.isInteger(a)||a<1||a>4194304||l&&(!Number.isInteger(o)||o<1||typeof s!=`string`||!/^[A-Za-z0-9+/]{43}=$/.test(s)))throw Error(`三维数据清单异常 · `+e);d.push({name:t,size:a,wire:o,hash:s,key:e,at:n}),n+=a}f[e]=new ArrayBuffer(n),p+=n}let h=new AbortController,g=c.geometry.length;async function _(){let r;for(;!h.signal.aborted&&(r=d.shift());){let{key:i,size:a,at:s}=r;if(await o(r,e,new Uint8Array(f[i],s,a),h.signal),l&&i===`geometry`&&--g===0&&await t(f.geometry,h.signal),h.signal.aborted)return;m+=a,n(m/p,i)}}try{await Promise.all([_(),_(),_()])}catch(e){throw h.abort(),e}return i!==`petal`&&matchMedia(`(pointer:fine)`).matches&&(navigator.deviceMemory??8)>=8&&p<536870912&&(s={key:a,scene:f}),f}function l(e){let t=new DataView(e),n=0,r=(r=Float32Array)=>{let i=t.getUint32(n,!0),a=n+4;return n=a+i,new r(e,a,i/4)},i=r(),a=r(),o=r(),s=r(),c=r(),l=r(),u=r(),d=new Set(new Uint32Array(e,n)),f=new Uint32Array(e,s.byteOffset,s.length),p=new Uint32Array(e,u.byteOffset,2),m=a.length/16,h=[],g=new Uint32Array(e,a.byteOffset,a.length),_=new Float32Array(m*12);for(let e=0;e<m;e++){let t=g[e*16+15];(h[t]??=[]).push(e),_.set(a.subarray(e*16,e*16+12),e*12)}return{material:i,rest:_,cam:o,cuts:d,breeze:s,breezeInt:f,fields:p,petal:u,byMesh:h,poles:c,impacts:l}}function u(e){let t=new DataView(e),n=[],r=0;for(;r<e.byteLength;){let i=t.getUint32(r,!0),a=t.getUint32(r+4,!0);n.push(new Blob([new Uint8Array(e,r+8,i)],{type:a?`image/png`:`image/jpeg`})),r+=i+8}return n}async function d(e,t){let n=u(t),r=e.createTexture();e.bindTexture(e.TEXTURE_2D_ARRAY,r),e.texStorage3D(e.TEXTURE_2D_ARRAY,10,e.SRGB8_ALPHA8,768,768,Math.max(1,n.length)),e.texParameteri(e.TEXTURE_2D_ARRAY,e.TEXTURE_MIN_FILTER,e.LINEAR_MIPMAP_LINEAR),e.texParameteri(e.TEXTURE_2D_ARRAY,e.TEXTURE_MAG_FILTER,e.LINEAR);for(let t=0;t<n.length;t+=5){let r=await Promise.all(n.slice(t,t+5).map(e=>createImageBitmap(e,{premultiplyAlpha:`none`,colorSpaceConversion:`none`})));for(let n=0;n<r.length;n++){let i=r[n];e.texSubImage3D(e.TEXTURE_2D_ARRAY,0,0,0,t+n,768,768,1,e.RGBA,e.UNSIGNED_BYTE,i),i.close()}}return e.generateMipmap(e.TEXTURE_2D_ARRAY),r}var f=1e3,p=1001,m=1002,h=1006,g=1008,_=1009,v=1023,y=2300,b=2301,x=2302,S=2303,C=2400,w=2401,T=2402,E=`srgb`,D=`srgb-linear`,O=`linear`,k=`srgb`,A=2e3;function ee(e){return ArrayBuffer.isView(e)&&!(e instanceof DataView)}function te(e){return document.createElementNS(`http://www.w3.org/1999/xhtml`,e)}var ne={};function re(e){let t=e[0];if(typeof t==`string`&&t.startsWith(`TSL:`)){let t=e[1];t&&t.isStackTrace?e[0]+=` `+t.getLocation():e[1]=`Stack trace not available. Enable "THREE.Node.captureStackTrace" to capture stack traces.`}return e}function j(...e){e=re(e);let t=`THREE.`+e.shift();{let n=e[0];n&&n.isStackTrace?console.warn(n.getError(t)):console.warn(t,...e)}}function M(...e){e=re(e);let t=`THREE.`+e.shift();{let n=e[0];n&&n.isStackTrace?console.error(n.getError(t)):console.error(t,...e)}}function ie(...e){let t=e.join(` `);t in ne||(ne[t]=!0,j(...e))}var ae=class{addEventListener(e,t){this._listeners===void 0&&(this._listeners={});let n=this._listeners;n[e]===void 0&&(n[e]=[]),n[e].indexOf(t)===-1&&n[e].push(t)}hasEventListener(e,t){let n=this._listeners;return n!==void 0&&n[e]!==void 0&&n[e].indexOf(t)!==-1}removeEventListener(e,t){let n=this._listeners;if(n===void 0)return;let r=n[e];if(r!==void 0){let e=r.indexOf(t);e!==-1&&r.splice(e,1)}}dispatchEvent(e){let t=this._listeners;if(t===void 0)return;let n=t[e.type];if(n!==void 0){e.target=this;let t=n.slice(0);for(let n=0,r=t.length;n<r;n++)t[n].call(this,e);e.target=null}}},N=`00.01.02.03.04.05.06.07.08.09.0a.0b.0c.0d.0e.0f.10.11.12.13.14.15.16.17.18.19.1a.1b.1c.1d.1e.1f.20.21.22.23.24.25.26.27.28.29.2a.2b.2c.2d.2e.2f.30.31.32.33.34.35.36.37.38.39.3a.3b.3c.3d.3e.3f.40.41.42.43.44.45.46.47.48.49.4a.4b.4c.4d.4e.4f.50.51.52.53.54.55.56.57.58.59.5a.5b.5c.5d.5e.5f.60.61.62.63.64.65.66.67.68.69.6a.6b.6c.6d.6e.6f.70.71.72.73.74.75.76.77.78.79.7a.7b.7c.7d.7e.7f.80.81.82.83.84.85.86.87.88.89.8a.8b.8c.8d.8e.8f.90.91.92.93.94.95.96.97.98.99.9a.9b.9c.9d.9e.9f.a0.a1.a2.a3.a4.a5.a6.a7.a8.a9.aa.ab.ac.ad.ae.af.b0.b1.b2.b3.b4.b5.b6.b7.b8.b9.ba.bb.bc.bd.be.bf.c0.c1.c2.c3.c4.c5.c6.c7.c8.c9.ca.cb.cc.cd.ce.cf.d0.d1.d2.d3.d4.d5.d6.d7.d8.d9.da.db.dc.dd.de.df.e0.e1.e2.e3.e4.e5.e6.e7.e8.e9.ea.eb.ec.ed.ee.ef.f0.f1.f2.f3.f4.f5.f6.f7.f8.f9.fa.fb.fc.fd.fe.ff`.split(`.`);function oe(){let e=Math.random()*4294967295|0,t=Math.random()*4294967295|0,n=Math.random()*4294967295|0,r=Math.random()*4294967295|0;return(N[e&255]+N[e>>8&255]+N[e>>16&255]+N[e>>24&255]+`-`+N[t&255]+N[t>>8&255]+`-`+N[t>>16&15|64]+N[t>>24&255]+`-`+N[n&63|128]+N[n>>8&255]+`-`+N[n>>16&255]+N[n>>24&255]+N[r&255]+N[r>>8&255]+N[r>>16&255]+N[r>>24&255]).toLowerCase()}function P(e,t,n){return Math.max(t,Math.min(n,e))}function se(e,t){return(e%t+t)%t}function ce(e,t,n){return(1-n)*e+n*t}var le=class e{static{e.prototype.isVector2=!0}constructor(e=0,t=0){this.x=e,this.y=t}get width(){return this.x}set width(e){this.x=e}get height(){return this.y}set height(e){this.y=e}set(e,t){return this.x=e,this.y=t,this}setScalar(e){return this.x=e,this.y=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setComponent(e,t){switch(e){case 0:this.x=t;break;case 1:this.y=t;break;default:throw Error(`THREE.Vector2: index is out of range: `+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;default:throw Error(`THREE.Vector2: index is out of range: `+e)}}clone(){return new this.constructor(this.x,this.y)}copy(e){return this.x=e.x,this.y=e.y,this}add(e){return this.x+=e.x,this.y+=e.y,this}addScalar(e){return this.x+=e,this.y+=e,this}addVectors(e,t){return this.x=e.x+t.x,this.y=e.y+t.y,this}addScaledVector(e,t){return this.x+=e.x*t,this.y+=e.y*t,this}sub(e){return this.x-=e.x,this.y-=e.y,this}subScalar(e){return this.x-=e,this.y-=e,this}subVectors(e,t){return this.x=e.x-t.x,this.y=e.y-t.y,this}multiply(e){return this.x*=e.x,this.y*=e.y,this}multiplyScalar(e){return this.x*=e,this.y*=e,this}divide(e){return this.x/=e.x,this.y/=e.y,this}divideScalar(e){return this.multiplyScalar(1/e)}applyMatrix3(e){let t=this.x,n=this.y,r=e.elements;return this.x=r[0]*t+r[3]*n+r[6],this.y=r[1]*t+r[4]*n+r[7],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this}clamp(e,t){return this.x=P(this.x,e.x,t.x),this.y=P(this.y,e.y,t.y),this}clampScalar(e,t){return this.x=P(this.x,e,t),this.y=P(this.y,e,t),this}clampLength(e,t){let n=this.length();return this.divideScalar(n||1).multiplyScalar(P(n,e,t))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this}negate(){return this.x=-this.x,this.y=-this.y,this}dot(e){return this.x*e.x+this.y*e.y}cross(e){return this.x*e.y-this.y*e.x}lengthSq(){return this.x*this.x+this.y*this.y}length(){return Math.sqrt(this.x*this.x+this.y*this.y)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)}normalize(){return this.divideScalar(this.length()||1)}angle(){return Math.atan2(-this.y,-this.x)+Math.PI}angleTo(e){let t=Math.sqrt(this.lengthSq()*e.lengthSq());if(t===0)return Math.PI/2;let n=this.dot(e)/t;return Math.acos(P(n,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){let t=this.x-e.x,n=this.y-e.y;return t*t+n*n}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,t){return this.x+=(e.x-this.x)*t,this.y+=(e.y-this.y)*t,this}lerpVectors(e,t,n){return this.x=e.x+(t.x-e.x)*n,this.y=e.y+(t.y-e.y)*n,this}equals(e){return e.x===this.x&&e.y===this.y}fromArray(e,t=0){return this.x=e[t],this.y=e[t+1],this}toArray(e=[],t=0){return e[t]=this.x,e[t+1]=this.y,e}fromBufferAttribute(e,t){return this.x=e.getX(t),this.y=e.getY(t),this}rotateAround(e,t){let n=Math.cos(t),r=Math.sin(t),i=this.x-e.x,a=this.y-e.y;return this.x=i*n-a*r+e.x,this.y=i*r+a*n+e.y,this}random(){return this.x=Math.random(),this.y=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y}},ue=class{constructor(e=0,t=0,n=0,r=1){this.isQuaternion=!0,this._x=e,this._y=t,this._z=n,this._w=r}static slerpFlat(e,t,n,r,i,a,o){let s=n[r+0],c=n[r+1],l=n[r+2],u=n[r+3],d=i[a+0],f=i[a+1],p=i[a+2],m=i[a+3];if(u!==m||s!==d||c!==f||l!==p){let e=s*d+c*f+l*p+u*m;e<0&&(d=-d,f=-f,p=-p,m=-m,e=-e);let t=1-o;if(e<.9995){let n=Math.acos(e),r=Math.sin(n);t=Math.sin(t*n)/r,o=Math.sin(o*n)/r,s=s*t+d*o,c=c*t+f*o,l=l*t+p*o,u=u*t+m*o}else{s=s*t+d*o,c=c*t+f*o,l=l*t+p*o,u=u*t+m*o;let e=1/Math.sqrt(s*s+c*c+l*l+u*u);s*=e,c*=e,l*=e,u*=e}}e[t]=s,e[t+1]=c,e[t+2]=l,e[t+3]=u}static multiplyQuaternionsFlat(e,t,n,r,i,a){let o=n[r],s=n[r+1],c=n[r+2],l=n[r+3],u=i[a],d=i[a+1],f=i[a+2],p=i[a+3];return e[t]=o*p+l*u+s*f-c*d,e[t+1]=s*p+l*d+c*u-o*f,e[t+2]=c*p+l*f+o*d-s*u,e[t+3]=l*p-o*u-s*d-c*f,e}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get w(){return this._w}set w(e){this._w=e,this._onChangeCallback()}set(e,t,n,r){return this._x=e,this._y=t,this._z=n,this._w=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._w)}copy(e){return this._x=e.x,this._y=e.y,this._z=e.z,this._w=e.w,this._onChangeCallback(),this}setFromEuler(e,t=!0){let n=e._x,r=e._y,i=e._z,a=e._order,o=Math.cos,s=Math.sin,c=o(n/2),l=o(r/2),u=o(i/2),d=s(n/2),f=s(r/2),p=s(i/2);switch(a){case`XYZ`:this._x=d*l*u+c*f*p,this._y=c*f*u-d*l*p,this._z=c*l*p+d*f*u,this._w=c*l*u-d*f*p;break;case`YXZ`:this._x=d*l*u+c*f*p,this._y=c*f*u-d*l*p,this._z=c*l*p-d*f*u,this._w=c*l*u+d*f*p;break;case`ZXY`:this._x=d*l*u-c*f*p,this._y=c*f*u+d*l*p,this._z=c*l*p+d*f*u,this._w=c*l*u-d*f*p;break;case`ZYX`:this._x=d*l*u-c*f*p,this._y=c*f*u+d*l*p,this._z=c*l*p-d*f*u,this._w=c*l*u+d*f*p;break;case`YZX`:this._x=d*l*u+c*f*p,this._y=c*f*u+d*l*p,this._z=c*l*p-d*f*u,this._w=c*l*u-d*f*p;break;case`XZY`:this._x=d*l*u-c*f*p,this._y=c*f*u-d*l*p,this._z=c*l*p+d*f*u,this._w=c*l*u+d*f*p;break;default:j(`Quaternion: .setFromEuler() encountered an unknown order: `+a)}return t===!0&&this._onChangeCallback(),this}setFromAxisAngle(e,t){let n=t/2,r=Math.sin(n);return this._x=e.x*r,this._y=e.y*r,this._z=e.z*r,this._w=Math.cos(n),this._onChangeCallback(),this}setFromRotationMatrix(e){let t=e.elements,n=t[0],r=t[4],i=t[8],a=t[1],o=t[5],s=t[9],c=t[2],l=t[6],u=t[10],d=n+o+u;if(d>0){let e=.5/Math.sqrt(d+1);this._w=.25/e,this._x=(l-s)*e,this._y=(i-c)*e,this._z=(a-r)*e}else if(n>o&&n>u){let e=2*Math.sqrt(1+n-o-u);this._w=(l-s)/e,this._x=.25*e,this._y=(r+a)/e,this._z=(i+c)/e}else if(o>u){let e=2*Math.sqrt(1+o-n-u);this._w=(i-c)/e,this._x=(r+a)/e,this._y=.25*e,this._z=(s+l)/e}else{let e=2*Math.sqrt(1+u-n-o);this._w=(a-r)/e,this._x=(i+c)/e,this._y=(s+l)/e,this._z=.25*e}return this._onChangeCallback(),this}setFromUnitVectors(e,t){let n=e.dot(t)+1;return n<1e-8?(n=0,Math.abs(e.x)>Math.abs(e.z)?(this._x=-e.y,this._y=e.x,this._z=0,this._w=n):(this._x=0,this._y=-e.z,this._z=e.y,this._w=n)):(this._x=e.y*t.z-e.z*t.y,this._y=e.z*t.x-e.x*t.z,this._z=e.x*t.y-e.y*t.x,this._w=n),this.normalize()}angleTo(e){return 2*Math.acos(Math.abs(P(this.dot(e),-1,1)))}rotateTowards(e,t){let n=this.angleTo(e);if(n===0)return this;let r=Math.min(1,t/n);return this.slerp(e,r),this}identity(){return this.set(0,0,0,1)}invert(){return this.conjugate()}conjugate(){return this._x*=-1,this._y*=-1,this._z*=-1,this._onChangeCallback(),this}dot(e){return this._x*e._x+this._y*e._y+this._z*e._z+this._w*e._w}lengthSq(){return this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w}length(){return Math.sqrt(this._x*this._x+this._y*this._y+this._z*this._z+this._w*this._w)}normalize(){let e=this.length();return e===0?(this._x=0,this._y=0,this._z=0,this._w=1):(e=1/e,this._x*=e,this._y*=e,this._z*=e,this._w*=e),this._onChangeCallback(),this}multiply(e){return this.multiplyQuaternions(this,e)}premultiply(e){return this.multiplyQuaternions(e,this)}multiplyQuaternions(e,t){let n=e._x,r=e._y,i=e._z,a=e._w,o=t._x,s=t._y,c=t._z,l=t._w;return this._x=n*l+a*o+r*c-i*s,this._y=r*l+a*s+i*o-n*c,this._z=i*l+a*c+n*s-r*o,this._w=a*l-n*o-r*s-i*c,this._onChangeCallback(),this}slerp(e,t){let n=e._x,r=e._y,i=e._z,a=e._w,o=this.dot(e);o<0&&(n=-n,r=-r,i=-i,a=-a,o=-o);let s=1-t;if(o<.9995){let e=Math.acos(o),c=Math.sin(e);s=Math.sin(s*e)/c,t=Math.sin(t*e)/c,this._x=this._x*s+n*t,this._y=this._y*s+r*t,this._z=this._z*s+i*t,this._w=this._w*s+a*t,this._onChangeCallback()}else this._x=this._x*s+n*t,this._y=this._y*s+r*t,this._z=this._z*s+i*t,this._w=this._w*s+a*t,this.normalize();return this}slerpQuaternions(e,t,n){return this.copy(e).slerp(t,n)}random(){let e=2*Math.PI*Math.random(),t=2*Math.PI*Math.random(),n=Math.random(),r=Math.sqrt(1-n),i=Math.sqrt(n);return this.set(r*Math.sin(e),r*Math.cos(e),i*Math.sin(t),i*Math.cos(t))}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._w===this._w}fromArray(e,t=0){return this._x=e[t],this._y=e[t+1],this._z=e[t+2],this._w=e[t+3],this._onChangeCallback(),this}toArray(e=[],t=0){return e[t]=this._x,e[t+1]=this._y,e[t+2]=this._z,e[t+3]=this._w,e}fromBufferAttribute(e,t){return this._x=e.getX(t),this._y=e.getY(t),this._z=e.getZ(t),this._w=e.getW(t),this._onChangeCallback(),this}toJSON(){return this.toArray()}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._w}},F=class e{static{e.prototype.isVector3=!0}constructor(e=0,t=0,n=0){this.x=e,this.y=t,this.z=n}set(e,t,n){return n===void 0&&(n=this.z),this.x=e,this.y=t,this.z=n,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setComponent(e,t){switch(e){case 0:this.x=t;break;case 1:this.y=t;break;case 2:this.z=t;break;default:throw Error(`THREE.Vector3: index is out of range: `+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;default:throw Error(`THREE.Vector3: index is out of range: `+e)}}clone(){return new this.constructor(this.x,this.y,this.z)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this}addVectors(e,t){return this.x=e.x+t.x,this.y=e.y+t.y,this.z=e.z+t.z,this}addScaledVector(e,t){return this.x+=e.x*t,this.y+=e.y*t,this.z+=e.z*t,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this}subVectors(e,t){return this.x=e.x-t.x,this.y=e.y-t.y,this.z=e.z-t.z,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this}multiplyVectors(e,t){return this.x=e.x*t.x,this.y=e.y*t.y,this.z=e.z*t.z,this}applyEuler(e){return this.applyQuaternion(fe.setFromEuler(e))}applyAxisAngle(e,t){return this.applyQuaternion(fe.setFromAxisAngle(e,t))}applyMatrix3(e){let t=this.x,n=this.y,r=this.z,i=e.elements;return this.x=i[0]*t+i[3]*n+i[6]*r,this.y=i[1]*t+i[4]*n+i[7]*r,this.z=i[2]*t+i[5]*n+i[8]*r,this}applyNormalMatrix(e){return this.applyMatrix3(e).normalize()}applyMatrix4(e){let t=this.x,n=this.y,r=this.z,i=e.elements,a=1/(i[3]*t+i[7]*n+i[11]*r+i[15]);return this.x=(i[0]*t+i[4]*n+i[8]*r+i[12])*a,this.y=(i[1]*t+i[5]*n+i[9]*r+i[13])*a,this.z=(i[2]*t+i[6]*n+i[10]*r+i[14])*a,this}applyQuaternion(e){let t=this.x,n=this.y,r=this.z,i=e.x,a=e.y,o=e.z,s=e.w,c=2*(a*r-o*n),l=2*(o*t-i*r),u=2*(i*n-a*t);return this.x=t+s*c+a*u-o*l,this.y=n+s*l+o*c-i*u,this.z=r+s*u+i*l-a*c,this}project(e){return this.applyMatrix4(e.matrixWorldInverse).applyMatrix4(e.projectionMatrix)}unproject(e){return this.applyMatrix4(e.projectionMatrixInverse).applyMatrix4(e.matrixWorld)}transformDirection(e){let t=this.x,n=this.y,r=this.z,i=e.elements;return this.x=i[0]*t+i[4]*n+i[8]*r,this.y=i[1]*t+i[5]*n+i[9]*r,this.z=i[2]*t+i[6]*n+i[10]*r,this.normalize()}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this}divideScalar(e){return this.multiplyScalar(1/e)}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this}clamp(e,t){return this.x=P(this.x,e.x,t.x),this.y=P(this.y,e.y,t.y),this.z=P(this.z,e.z,t.z),this}clampScalar(e,t){return this.x=P(this.x,e,t),this.y=P(this.y,e,t),this.z=P(this.z,e,t),this}clampLength(e,t){let n=this.length();return this.divideScalar(n||1).multiplyScalar(P(n,e,t))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,t){return this.x+=(e.x-this.x)*t,this.y+=(e.y-this.y)*t,this.z+=(e.z-this.z)*t,this}lerpVectors(e,t,n){return this.x=e.x+(t.x-e.x)*n,this.y=e.y+(t.y-e.y)*n,this.z=e.z+(t.z-e.z)*n,this}cross(e){return this.crossVectors(this,e)}crossVectors(e,t){let n=e.x,r=e.y,i=e.z,a=t.x,o=t.y,s=t.z;return this.x=r*s-i*o,this.y=i*a-n*s,this.z=n*o-r*a,this}projectOnVector(e){let t=e.lengthSq();if(t===0)return this.set(0,0,0);let n=e.dot(this)/t;return this.copy(e).multiplyScalar(n)}projectOnPlane(e){return de.copy(this).projectOnVector(e),this.sub(de)}reflect(e){return this.sub(de.copy(e).multiplyScalar(2*this.dot(e)))}angleTo(e){let t=Math.sqrt(this.lengthSq()*e.lengthSq());if(t===0)return Math.PI/2;let n=this.dot(e)/t;return Math.acos(P(n,-1,1))}distanceTo(e){return Math.sqrt(this.distanceToSquared(e))}distanceToSquared(e){let t=this.x-e.x,n=this.y-e.y,r=this.z-e.z;return t*t+n*n+r*r}manhattanDistanceTo(e){return Math.abs(this.x-e.x)+Math.abs(this.y-e.y)+Math.abs(this.z-e.z)}setFromSpherical(e){return this.setFromSphericalCoords(e.radius,e.phi,e.theta)}setFromSphericalCoords(e,t,n){let r=Math.sin(t)*e;return this.x=r*Math.sin(n),this.y=Math.cos(t)*e,this.z=r*Math.cos(n),this}setFromCylindrical(e){return this.setFromCylindricalCoords(e.radius,e.theta,e.y)}setFromCylindricalCoords(e,t,n){return this.x=e*Math.sin(t),this.y=n,this.z=e*Math.cos(t),this}setFromMatrixPosition(e){let t=e.elements;return this.x=t[12],this.y=t[13],this.z=t[14],this}setFromMatrixScale(e){let t=this.setFromMatrixColumn(e,0).length(),n=this.setFromMatrixColumn(e,1).length(),r=this.setFromMatrixColumn(e,2).length();return this.x=t,this.y=n,this.z=r,this}setFromMatrixColumn(e,t){return this.fromArray(e.elements,t*4)}setFromMatrix3Column(e,t){return this.fromArray(e.elements,t*3)}setFromEuler(e){return this.x=e._x,this.y=e._y,this.z=e._z,this}setFromColor(e){return this.x=e.r,this.y=e.g,this.z=e.b,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z}fromArray(e,t=0){return this.x=e[t],this.y=e[t+1],this.z=e[t+2],this}toArray(e=[],t=0){return e[t]=this.x,e[t+1]=this.y,e[t+2]=this.z,e}fromBufferAttribute(e,t){return this.x=e.getX(t),this.y=e.getY(t),this.z=e.getZ(t),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this}randomDirection(){let e=Math.random()*Math.PI*2,t=Math.random()*2-1,n=Math.sqrt(1-t*t);return this.x=n*Math.cos(e),this.y=t,this.z=n*Math.sin(e),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z}},de=new F,fe=new ue,pe=class e{static{e.prototype.isMatrix3=!0}constructor(e,t,n,r,i,a,o,s,c){this.elements=[1,0,0,0,1,0,0,0,1],e!==void 0&&this.set(e,t,n,r,i,a,o,s,c)}set(e,t,n,r,i,a,o,s,c){let l=this.elements;return l[0]=e,l[1]=r,l[2]=o,l[3]=t,l[4]=i,l[5]=s,l[6]=n,l[7]=a,l[8]=c,this}identity(){return this.set(1,0,0,0,1,0,0,0,1),this}copy(e){let t=this.elements,n=e.elements;return t[0]=n[0],t[1]=n[1],t[2]=n[2],t[3]=n[3],t[4]=n[4],t[5]=n[5],t[6]=n[6],t[7]=n[7],t[8]=n[8],this}extractBasis(e,t,n){return e.setFromMatrix3Column(this,0),t.setFromMatrix3Column(this,1),n.setFromMatrix3Column(this,2),this}setFromMatrix4(e){let t=e.elements;return this.set(t[0],t[4],t[8],t[1],t[5],t[9],t[2],t[6],t[10]),this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,t){let n=e.elements,r=t.elements,i=this.elements,a=n[0],o=n[3],s=n[6],c=n[1],l=n[4],u=n[7],d=n[2],f=n[5],p=n[8],m=r[0],h=r[3],g=r[6],_=r[1],v=r[4],y=r[7],b=r[2],x=r[5],S=r[8];return i[0]=a*m+o*_+s*b,i[3]=a*h+o*v+s*x,i[6]=a*g+o*y+s*S,i[1]=c*m+l*_+u*b,i[4]=c*h+l*v+u*x,i[7]=c*g+l*y+u*S,i[2]=d*m+f*_+p*b,i[5]=d*h+f*v+p*x,i[8]=d*g+f*y+p*S,this}multiplyScalar(e){let t=this.elements;return t[0]*=e,t[3]*=e,t[6]*=e,t[1]*=e,t[4]*=e,t[7]*=e,t[2]*=e,t[5]*=e,t[8]*=e,this}determinant(){let e=this.elements,t=e[0],n=e[1],r=e[2],i=e[3],a=e[4],o=e[5],s=e[6],c=e[7],l=e[8];return t*a*l-t*o*c-n*i*l+n*o*s+r*i*c-r*a*s}invert(){let e=this.elements,t=e[0],n=e[1],r=e[2],i=e[3],a=e[4],o=e[5],s=e[6],c=e[7],l=e[8],u=l*a-o*c,d=o*s-l*i,f=c*i-a*s,p=t*u+n*d+r*f;if(p===0)return this.set(0,0,0,0,0,0,0,0,0);let m=1/p;return e[0]=u*m,e[1]=(r*c-l*n)*m,e[2]=(o*n-r*a)*m,e[3]=d*m,e[4]=(l*t-r*s)*m,e[5]=(r*i-o*t)*m,e[6]=f*m,e[7]=(n*s-c*t)*m,e[8]=(a*t-n*i)*m,this}transpose(){let e,t=this.elements;return e=t[1],t[1]=t[3],t[3]=e,e=t[2],t[2]=t[6],t[6]=e,e=t[5],t[5]=t[7],t[7]=e,this}getNormalMatrix(e){return this.setFromMatrix4(e).invert().transpose()}transposeIntoArray(e){let t=this.elements;return e[0]=t[0],e[1]=t[3],e[2]=t[6],e[3]=t[1],e[4]=t[4],e[5]=t[7],e[6]=t[2],e[7]=t[5],e[8]=t[8],this}setUvTransform(e,t,n,r,i,a,o){let s=Math.cos(i),c=Math.sin(i);return this.set(n*s,n*c,-n*(s*a+c*o)+a+e,-r*c,r*s,-r*(-c*a+s*o)+o+t,0,0,1),this}scale(e,t){return ie(`Matrix3: .scale() is deprecated. Use .makeScale() instead.`),this.premultiply(me.makeScale(e,t)),this}rotate(e){return ie(`Matrix3: .rotate() is deprecated. Use .makeRotation() instead.`),this.premultiply(me.makeRotation(-e)),this}translate(e,t){return ie(`Matrix3: .translate() is deprecated. Use .makeTranslation() instead.`),this.premultiply(me.makeTranslation(e,t)),this}makeTranslation(e,t){return e.isVector2?this.set(1,0,e.x,0,1,e.y,0,0,1):this.set(1,0,e,0,1,t,0,0,1),this}makeRotation(e){let t=Math.cos(e),n=Math.sin(e);return this.set(t,-n,0,n,t,0,0,0,1),this}makeScale(e,t){return this.set(e,0,0,0,t,0,0,0,1),this}equals(e){let t=this.elements,n=e.elements;for(let e=0;e<9;e++)if(t[e]!==n[e])return!1;return!0}fromArray(e,t=0){for(let n=0;n<9;n++)this.elements[n]=e[n+t];return this}toArray(e=[],t=0){let n=this.elements;return e[t]=n[0],e[t+1]=n[1],e[t+2]=n[2],e[t+3]=n[3],e[t+4]=n[4],e[t+5]=n[5],e[t+6]=n[6],e[t+7]=n[7],e[t+8]=n[8],e}clone(){return new this.constructor().fromArray(this.elements)}},me=new pe,he=new pe().set(.4123908,.3575843,.1804808,.212639,.7151687,.0721923,.0193308,.1191948,.9505322),ge=new pe().set(3.2409699,-1.5373832,-.4986108,-.9692436,1.8759675,.0415551,.0556301,-.203977,1.0569715);function _e(){let e={enabled:!0,workingColorSpace:D,spaces:{},convert:function(e,t,n){return this.enabled===!1||t===n||!t||!n?e:(this.spaces[t].transfer===`srgb`&&(e.r=ve(e.r),e.g=ve(e.g),e.b=ve(e.b)),this.spaces[t].primaries!==this.spaces[n].primaries&&(e.applyMatrix3(this.spaces[t].toXYZ),e.applyMatrix3(this.spaces[n].fromXYZ)),this.spaces[n].transfer===`srgb`&&(e.r=ye(e.r),e.g=ye(e.g),e.b=ye(e.b)),e)},workingToColorSpace:function(e,t){return this.convert(e,this.workingColorSpace,t)},colorSpaceToWorking:function(e,t){return this.convert(e,t,this.workingColorSpace)},getPrimaries:function(e){return this.spaces[e].primaries},getTransfer:function(e){return e===``?O:this.spaces[e].transfer},getToneMappingMode:function(e){return this.spaces[e].outputColorSpaceConfig.toneMappingMode||`standard`},getLuminanceCoefficients:function(e,t=this.workingColorSpace){return e.fromArray(this.spaces[t].luminanceCoefficients)},define:function(e){Object.assign(this.spaces,e)},_getMatrix:function(e,t,n){return e.copy(this.spaces[t].toXYZ).multiply(this.spaces[n].fromXYZ)},_getDrawingBufferColorSpace:function(e){return this.spaces[e].outputColorSpaceConfig.drawingBufferColorSpace},_getUnpackColorSpace:function(e=this.workingColorSpace){return this.spaces[e].workingColorSpaceConfig.unpackColorSpace},fromWorkingColorSpace:function(t,n){return ie(`ColorManagement: .fromWorkingColorSpace() has been renamed to .workingToColorSpace().`),e.workingToColorSpace(t,n)},toWorkingColorSpace:function(t,n){return ie(`ColorManagement: .toWorkingColorSpace() has been renamed to .colorSpaceToWorking().`),e.colorSpaceToWorking(t,n)}},t=[.64,.33,.3,.6,.15,.06],n=[.2126,.7152,.0722],r=[.3127,.329];return e.define({[D]:{primaries:t,whitePoint:r,transfer:O,toXYZ:he,fromXYZ:ge,luminanceCoefficients:n,workingColorSpaceConfig:{unpackColorSpace:E},outputColorSpaceConfig:{drawingBufferColorSpace:E}},[E]:{primaries:t,whitePoint:r,transfer:k,toXYZ:he,fromXYZ:ge,luminanceCoefficients:n,outputColorSpaceConfig:{drawingBufferColorSpace:E}}}),e}var I=_e();function ve(e){return e<.04045?e*.0773993808:(e*.9478672986+.0521327014)**2.4}function ye(e){return e<.0031308?e*12.92:1.055*e**.41666-.055}var be,xe=class{static getDataURL(e,t=`image/png`){if(/^data:/i.test(e.src)||typeof HTMLCanvasElement>`u`)return e.src;let n;if(e instanceof HTMLCanvasElement)n=e;else{be===void 0&&(be=te(`canvas`)),be.width=e.width,be.height=e.height;let t=be.getContext(`2d`);e instanceof ImageData?t.putImageData(e,0,0):t.drawImage(e,0,0,e.width,e.height),n=be}return n.toDataURL(t)}static sRGBToLinear(e){if(typeof HTMLImageElement<`u`&&e instanceof HTMLImageElement||typeof HTMLCanvasElement<`u`&&e instanceof HTMLCanvasElement||typeof ImageBitmap<`u`&&e instanceof ImageBitmap){let t=te(`canvas`);t.width=e.width,t.height=e.height;let n=t.getContext(`2d`);n.drawImage(e,0,0,e.width,e.height);let r=n.getImageData(0,0,e.width,e.height),i=r.data;for(let e=0;e<i.length;e++)i[e]=ve(i[e]/255)*255;return n.putImageData(r,0,0),t}if(e.data){let t=e.data.slice(0);for(let e=0;e<t.length;e++)t instanceof Uint8Array||t instanceof Uint8ClampedArray?t[e]=Math.floor(ve(t[e]/255)*255):t[e]=ve(t[e]);return{data:t,width:e.width,height:e.height}}return j(`ImageUtils.sRGBToLinear(): Unsupported image type. No color space conversion applied.`),e}},Se=0,Ce=class{constructor(e=null){this.isTextureSource=!0,Object.defineProperty(this,"id",{value:Se++}),this.uuid=oe(),this.data=e,this.dataReady=!0,this.version=0}getSize(e){let t=this.data;return typeof HTMLVideoElement<`u`&&t instanceof HTMLVideoElement?e.set(t.videoWidth,t.videoHeight,0):typeof VideoFrame<`u`&&t instanceof VideoFrame?e.set(t.displayWidth,t.displayHeight,0):t===null?e.set(0,0,0):e.set(t.width,t.height,t.depth||0),e}set needsUpdate(e){e===!0&&this.version++}toJSON(e){let t=e===void 0||typeof e==`string`;if(!t&&e.images[this.uuid]!==void 0)return e.images[this.uuid];let n={uuid:this.uuid,url:``},r=this.data;if(r!==null){let e;if(Array.isArray(r)){e=[];for(let t=0,n=r.length;t<n;t++)r[t].isDataTexture?e.push(we(r[t].image)):e.push(we(r[t]))}else e=we(r);n.url=e}return t||(e.images[this.uuid]=n),n}};function we(e){return typeof HTMLImageElement<`u`&&e instanceof HTMLImageElement||typeof HTMLCanvasElement<`u`&&e instanceof HTMLCanvasElement||typeof ImageBitmap<`u`&&e instanceof ImageBitmap?xe.getDataURL(e):e.data?{data:Array.from(e.data),width:e.width,height:e.height,type:e.data.constructor.name}:(j(`Texture: Unable to serialize Texture.`),{})}var Te=0,Ee=new F,De=class e extends ae{constructor(t=e.DEFAULT_IMAGE,n=e.DEFAULT_MAPPING,r=p,i=p,a=h,o=g,s=v,c=_,l=e.DEFAULT_ANISOTROPY,u=``){super(),this.isTexture=!0,Object.defineProperty(this,"id",{value:Te++}),this.uuid=oe(),this.name=``,this.source=new Ce(t),this.mipmaps=[],this.mapping=n,this.channel=0,this.wrapS=r,this.wrapT=i,this.magFilter=a,this.minFilter=o,this.anisotropy=l,this.format=s,this.internalFormat=null,this.type=c,this.offset=new le(0,0),this.repeat=new le(1,1),this.center=new le(0,0),this.rotation=0,this.matrixAutoUpdate=!0,this.matrix=new pe,this.generateMipmaps=!0,this.premultiplyAlpha=!1,this.flipY=!0,this.unpackAlignment=4,this.colorSpace=u,this.userData={},this.updateRanges=[],this.version=0,this.onUpdate=null,this.renderTarget=null,this.isRenderTargetTexture=!1,this.isArrayTexture=!!(t&&t.depth&&t.depth>1),this.pmremVersion=0,this.normalized=!1}get width(){return this.source.getSize(Ee).x}get height(){return this.source.getSize(Ee).y}get depth(){return this.source.getSize(Ee).z}get image(){return this.source.data}set image(e){this.source.data=e}updateMatrix(){this.matrix.setUvTransform(this.offset.x,this.offset.y,this.repeat.x,this.repeat.y,this.rotation,this.center.x,this.center.y)}addUpdateRange(e,t){this.updateRanges.push({start:e,count:t})}clearUpdateRanges(){this.updateRanges.length=0}clone(){return new this.constructor().copy(this)}copy(e){return this.name=e.name,this.source=e.source,this.mipmaps=e.mipmaps.slice(0),this.mapping=e.mapping,this.channel=e.channel,this.wrapS=e.wrapS,this.wrapT=e.wrapT,this.magFilter=e.magFilter,this.minFilter=e.minFilter,this.anisotropy=e.anisotropy,this.format=e.format,this.internalFormat=e.internalFormat,this.type=e.type,this.normalized=e.normalized,this.offset.copy(e.offset),this.repeat.copy(e.repeat),this.center.copy(e.center),this.rotation=e.rotation,this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrix.copy(e.matrix),this.generateMipmaps=e.generateMipmaps,this.premultiplyAlpha=e.premultiplyAlpha,this.flipY=e.flipY,this.unpackAlignment=e.unpackAlignment,this.colorSpace=e.colorSpace,this.renderTarget=e.renderTarget,this.isRenderTargetTexture=e.isRenderTargetTexture,this.isArrayTexture=e.isArrayTexture,this.userData=JSON.parse(JSON.stringify(e.userData)),this.needsUpdate=!0,this}setValues(e){for(let t in e){let n=e[t];if(n===void 0){j(`Texture.setValues(): parameter '${t}' has value of undefined.`);continue}let r=this[t];if(r===void 0){j(`Texture.setValues(): property '${t}' does not exist.`);continue}r&&n&&r.isVector2&&n.isVector2||r&&n&&r.isVector3&&n.isVector3||r&&n&&r.isMatrix3&&n.isMatrix3?r.copy(n):this[t]=n}}toJSON(e){let t=e===void 0||typeof e==`string`;if(!t&&e.textures[this.uuid]!==void 0)return e.textures[this.uuid];let n={metadata:{version:4.7,type:`Texture`,generator:`Texture.toJSON`},uuid:this.uuid,name:this.name,image:this.source.toJSON(e).uuid,mapping:this.mapping,channel:this.channel,repeat:[this.repeat.x,this.repeat.y],offset:[this.offset.x,this.offset.y],center:[this.center.x,this.center.y],rotation:this.rotation,wrap:[this.wrapS,this.wrapT],format:this.format,internalFormat:this.internalFormat,type:this.type,normalized:this.normalized,colorSpace:this.colorSpace,minFilter:this.minFilter,magFilter:this.magFilter,anisotropy:this.anisotropy,flipY:this.flipY,generateMipmaps:this.generateMipmaps,premultiplyAlpha:this.premultiplyAlpha,unpackAlignment:this.unpackAlignment};return Object.keys(this.userData).length>0&&(n.userData=this.userData),t||(e.textures[this.uuid]=n),n}dispose(){this.dispatchEvent({type:`dispose`})}transformUv(e){if(this.mapping!==300)return e;if(e.applyMatrix3(this.matrix),e.x<0||e.x>1)switch(this.wrapS){case f:e.x-=Math.floor(e.x);break;case p:e.x=e.x<0?0:1;break;case m:Math.abs(Math.floor(e.x)%2)===1?e.x=Math.ceil(e.x)-e.x:e.x-=Math.floor(e.x)}if(e.y<0||e.y>1)switch(this.wrapT){case f:e.y-=Math.floor(e.y);break;case p:e.y=e.y<0?0:1;break;case m:Math.abs(Math.floor(e.y)%2)===1?e.y=Math.ceil(e.y)-e.y:e.y-=Math.floor(e.y)}return this.flipY&&(e.y=1-e.y),e}set needsUpdate(e){e===!0&&(this.version++,this.source.needsUpdate=!0)}set needsPMREMUpdate(e){e===!0&&this.pmremVersion++}};De.DEFAULT_IMAGE=null,De.DEFAULT_MAPPING=300,De.DEFAULT_ANISOTROPY=1,class e{static{e.prototype.isVector4=!0}constructor(e=0,t=0,n=0,r=1){this.x=e,this.y=t,this.z=n,this.w=r}get width(){return this.z}set width(e){this.z=e}get height(){return this.w}set height(e){this.w=e}set(e,t,n,r){return this.x=e,this.y=t,this.z=n,this.w=r,this}setScalar(e){return this.x=e,this.y=e,this.z=e,this.w=e,this}setX(e){return this.x=e,this}setY(e){return this.y=e,this}setZ(e){return this.z=e,this}setW(e){return this.w=e,this}setComponent(e,t){switch(e){case 0:this.x=t;break;case 1:this.y=t;break;case 2:this.z=t;break;case 3:this.w=t;break;default:throw Error(`THREE.Vector4: index is out of range: `+e)}return this}getComponent(e){switch(e){case 0:return this.x;case 1:return this.y;case 2:return this.z;case 3:return this.w;default:throw Error(`THREE.Vector4: index is out of range: `+e)}}clone(){return new this.constructor(this.x,this.y,this.z,this.w)}copy(e){return this.x=e.x,this.y=e.y,this.z=e.z,this.w=e.w===void 0?1:e.w,this}add(e){return this.x+=e.x,this.y+=e.y,this.z+=e.z,this.w+=e.w,this}addScalar(e){return this.x+=e,this.y+=e,this.z+=e,this.w+=e,this}addVectors(e,t){return this.x=e.x+t.x,this.y=e.y+t.y,this.z=e.z+t.z,this.w=e.w+t.w,this}addScaledVector(e,t){return this.x+=e.x*t,this.y+=e.y*t,this.z+=e.z*t,this.w+=e.w*t,this}sub(e){return this.x-=e.x,this.y-=e.y,this.z-=e.z,this.w-=e.w,this}subScalar(e){return this.x-=e,this.y-=e,this.z-=e,this.w-=e,this}subVectors(e,t){return this.x=e.x-t.x,this.y=e.y-t.y,this.z=e.z-t.z,this.w=e.w-t.w,this}multiply(e){return this.x*=e.x,this.y*=e.y,this.z*=e.z,this.w*=e.w,this}multiplyScalar(e){return this.x*=e,this.y*=e,this.z*=e,this.w*=e,this}applyMatrix4(e){let t=this.x,n=this.y,r=this.z,i=this.w,a=e.elements;return this.x=a[0]*t+a[4]*n+a[8]*r+a[12]*i,this.y=a[1]*t+a[5]*n+a[9]*r+a[13]*i,this.z=a[2]*t+a[6]*n+a[10]*r+a[14]*i,this.w=a[3]*t+a[7]*n+a[11]*r+a[15]*i,this}divide(e){return this.x/=e.x,this.y/=e.y,this.z/=e.z,this.w/=e.w,this}divideScalar(e){return this.multiplyScalar(1/e)}setAxisAngleFromQuaternion(e){this.w=2*Math.acos(e.w);let t=Math.sqrt(1-e.w*e.w);return t<1e-4?(this.x=1,this.y=0,this.z=0):(this.x=e.x/t,this.y=e.y/t,this.z=e.z/t),this}setAxisAngleFromRotationMatrix(e){let t,n,r,i,a=.01,o=.1,s=e.elements,c=s[0],l=s[4],u=s[8],d=s[1],f=s[5],p=s[9],m=s[2],h=s[6],g=s[10];if(Math.abs(l-d)<a&&Math.abs(u-m)<a&&Math.abs(p-h)<a){if(Math.abs(l+d)<o&&Math.abs(u+m)<o&&Math.abs(p+h)<o&&Math.abs(c+f+g-3)<o)return this.set(1,0,0,0),this;t=Math.PI;let e=(c+1)/2,s=(f+1)/2,_=(g+1)/2,v=(l+d)/4,y=(u+m)/4,b=(p+h)/4;return e>s&&e>_?e<a?(n=0,r=.707106781,i=.707106781):(n=Math.sqrt(e),r=v/n,i=y/n):s>_?s<a?(n=.707106781,r=0,i=.707106781):(r=Math.sqrt(s),n=v/r,i=b/r):_<a?(n=.707106781,r=.707106781,i=0):(i=Math.sqrt(_),n=y/i,r=b/i),this.set(n,r,i,t),this}let _=Math.sqrt((h-p)*(h-p)+(u-m)*(u-m)+(d-l)*(d-l));return Math.abs(_)<.001&&(_=1),this.x=(h-p)/_,this.y=(u-m)/_,this.z=(d-l)/_,this.w=Math.acos((c+f+g-1)/2),this}setFromMatrixPosition(e){let t=e.elements;return this.x=t[12],this.y=t[13],this.z=t[14],this.w=t[15],this}min(e){return this.x=Math.min(this.x,e.x),this.y=Math.min(this.y,e.y),this.z=Math.min(this.z,e.z),this.w=Math.min(this.w,e.w),this}max(e){return this.x=Math.max(this.x,e.x),this.y=Math.max(this.y,e.y),this.z=Math.max(this.z,e.z),this.w=Math.max(this.w,e.w),this}clamp(e,t){return this.x=P(this.x,e.x,t.x),this.y=P(this.y,e.y,t.y),this.z=P(this.z,e.z,t.z),this.w=P(this.w,e.w,t.w),this}clampScalar(e,t){return this.x=P(this.x,e,t),this.y=P(this.y,e,t),this.z=P(this.z,e,t),this.w=P(this.w,e,t),this}clampLength(e,t){let n=this.length();return this.divideScalar(n||1).multiplyScalar(P(n,e,t))}floor(){return this.x=Math.floor(this.x),this.y=Math.floor(this.y),this.z=Math.floor(this.z),this.w=Math.floor(this.w),this}ceil(){return this.x=Math.ceil(this.x),this.y=Math.ceil(this.y),this.z=Math.ceil(this.z),this.w=Math.ceil(this.w),this}round(){return this.x=Math.round(this.x),this.y=Math.round(this.y),this.z=Math.round(this.z),this.w=Math.round(this.w),this}roundToZero(){return this.x=Math.trunc(this.x),this.y=Math.trunc(this.y),this.z=Math.trunc(this.z),this.w=Math.trunc(this.w),this}negate(){return this.x=-this.x,this.y=-this.y,this.z=-this.z,this.w=-this.w,this}dot(e){return this.x*e.x+this.y*e.y+this.z*e.z+this.w*e.w}lengthSq(){return this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w}length(){return Math.sqrt(this.x*this.x+this.y*this.y+this.z*this.z+this.w*this.w)}manhattanLength(){return Math.abs(this.x)+Math.abs(this.y)+Math.abs(this.z)+Math.abs(this.w)}normalize(){return this.divideScalar(this.length()||1)}setLength(e){return this.normalize().multiplyScalar(e)}lerp(e,t){return this.x+=(e.x-this.x)*t,this.y+=(e.y-this.y)*t,this.z+=(e.z-this.z)*t,this.w+=(e.w-this.w)*t,this}lerpVectors(e,t,n){return this.x=e.x+(t.x-e.x)*n,this.y=e.y+(t.y-e.y)*n,this.z=e.z+(t.z-e.z)*n,this.w=e.w+(t.w-e.w)*n,this}equals(e){return e.x===this.x&&e.y===this.y&&e.z===this.z&&e.w===this.w}fromArray(e,t=0){return this.x=e[t],this.y=e[t+1],this.z=e[t+2],this.w=e[t+3],this}toArray(e=[],t=0){return e[t]=this.x,e[t+1]=this.y,e[t+2]=this.z,e[t+3]=this.w,e}fromBufferAttribute(e,t){return this.x=e.getX(t),this.y=e.getY(t),this.z=e.getZ(t),this.w=e.getW(t),this}random(){return this.x=Math.random(),this.y=Math.random(),this.z=Math.random(),this.w=Math.random(),this}*[Symbol.iterator](){yield this.x,yield this.y,yield this.z,yield this.w}};var L=class e{static{e.prototype.isMatrix4=!0}constructor(e,t,n,r,i,a,o,s,c,l,u,d,f,p,m,h){this.elements=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],e!==void 0&&this.set(e,t,n,r,i,a,o,s,c,l,u,d,f,p,m,h)}set(e,t,n,r,i,a,o,s,c,l,u,d,f,p,m,h){let g=this.elements;return g[0]=e,g[4]=t,g[8]=n,g[12]=r,g[1]=i,g[5]=a,g[9]=o,g[13]=s,g[2]=c,g[6]=l,g[10]=u,g[14]=d,g[3]=f,g[7]=p,g[11]=m,g[15]=h,this}identity(){return this.set(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1),this}clone(){return new e().fromArray(this.elements)}copy(e){let t=this.elements,n=e.elements;return t[0]=n[0],t[1]=n[1],t[2]=n[2],t[3]=n[3],t[4]=n[4],t[5]=n[5],t[6]=n[6],t[7]=n[7],t[8]=n[8],t[9]=n[9],t[10]=n[10],t[11]=n[11],t[12]=n[12],t[13]=n[13],t[14]=n[14],t[15]=n[15],this}copyPosition(e){let t=this.elements,n=e.elements;return t[12]=n[12],t[13]=n[13],t[14]=n[14],this}setFromMatrix3(e){let t=e.elements;return this.set(t[0],t[3],t[6],0,t[1],t[4],t[7],0,t[2],t[5],t[8],0,0,0,0,1),this}extractBasis(e,t,n){return this.determinantAffine()===0?(e.set(1,0,0),t.set(0,1,0),n.set(0,0,1),this):(e.setFromMatrixColumn(this,0),t.setFromMatrixColumn(this,1),n.setFromMatrixColumn(this,2),this)}makeBasis(e,t,n){return this.set(e.x,t.x,n.x,0,e.y,t.y,n.y,0,e.z,t.z,n.z,0,0,0,0,1),this}extractRotation(e){if(e.determinantAffine()===0)return this.identity();let t=this.elements,n=e.elements,r=1/Oe.setFromMatrixColumn(e,0).length(),i=1/Oe.setFromMatrixColumn(e,1).length(),a=1/Oe.setFromMatrixColumn(e,2).length();return t[0]=n[0]*r,t[1]=n[1]*r,t[2]=n[2]*r,t[3]=0,t[4]=n[4]*i,t[5]=n[5]*i,t[6]=n[6]*i,t[7]=0,t[8]=n[8]*a,t[9]=n[9]*a,t[10]=n[10]*a,t[11]=0,t[12]=0,t[13]=0,t[14]=0,t[15]=1,this}makeRotationFromEuler(e){let t=this.elements,n=e.x,r=e.y,i=e.z,a=Math.cos(n),o=Math.sin(n),s=Math.cos(r),c=Math.sin(r),l=Math.cos(i),u=Math.sin(i);if(e.order===`XYZ`){let e=a*l,n=a*u,r=o*l,i=o*u;t[0]=s*l,t[4]=-s*u,t[8]=c,t[1]=n+r*c,t[5]=e-i*c,t[9]=-o*s,t[2]=i-e*c,t[6]=r+n*c,t[10]=a*s}else if(e.order===`YXZ`){let e=s*l,n=s*u,r=c*l,i=c*u;t[0]=e+i*o,t[4]=r*o-n,t[8]=a*c,t[1]=a*u,t[5]=a*l,t[9]=-o,t[2]=n*o-r,t[6]=i+e*o,t[10]=a*s}else if(e.order===`ZXY`){let e=s*l,n=s*u,r=c*l,i=c*u;t[0]=e-i*o,t[4]=-a*u,t[8]=r+n*o,t[1]=n+r*o,t[5]=a*l,t[9]=i-e*o,t[2]=-a*c,t[6]=o,t[10]=a*s}else if(e.order===`ZYX`){let e=a*l,n=a*u,r=o*l,i=o*u;t[0]=s*l,t[4]=r*c-n,t[8]=e*c+i,t[1]=s*u,t[5]=i*c+e,t[9]=n*c-r,t[2]=-c,t[6]=o*s,t[10]=a*s}else if(e.order===`YZX`){let e=a*s,n=a*c,r=o*s,i=o*c;t[0]=s*l,t[4]=i-e*u,t[8]=r*u+n,t[1]=u,t[5]=a*l,t[9]=-o*l,t[2]=-c*l,t[6]=n*u+r,t[10]=e-i*u}else if(e.order===`XZY`){let e=a*s,n=a*c,r=o*s,i=o*c;t[0]=s*l,t[4]=-u,t[8]=c*l,t[1]=e*u+i,t[5]=a*l,t[9]=n*u-r,t[2]=r*u-n,t[6]=o*l,t[10]=i*u+e}return t[3]=0,t[7]=0,t[11]=0,t[12]=0,t[13]=0,t[14]=0,t[15]=1,this}makeRotationFromQuaternion(e){return this.compose(ke,e,Ae)}lookAt(e,t,n){let r=this.elements;return z.subVectors(e,t),z.lengthSq()===0&&(z.z=1),z.normalize(),je.crossVectors(n,z),je.lengthSq()===0&&(Math.abs(n.z)===1?z.x+=1e-4:z.z+=1e-4,z.normalize(),je.crossVectors(n,z)),je.normalize(),Me.crossVectors(z,je),r[0]=je.x,r[4]=Me.x,r[8]=z.x,r[1]=je.y,r[5]=Me.y,r[9]=z.y,r[2]=je.z,r[6]=Me.z,r[10]=z.z,this}multiply(e){return this.multiplyMatrices(this,e)}premultiply(e){return this.multiplyMatrices(e,this)}multiplyMatrices(e,t){let n=e.elements,r=t.elements,i=this.elements,a=n[0],o=n[4],s=n[8],c=n[12],l=n[1],u=n[5],d=n[9],f=n[13],p=n[2],m=n[6],h=n[10],g=n[14],_=n[3],v=n[7],y=n[11],b=n[15],x=r[0],S=r[4],C=r[8],w=r[12],T=r[1],E=r[5],D=r[9],O=r[13],k=r[2],A=r[6],ee=r[10],te=r[14],ne=r[3],re=r[7],j=r[11],M=r[15];return i[0]=a*x+o*T+s*k+c*ne,i[4]=a*S+o*E+s*A+c*re,i[8]=a*C+o*D+s*ee+c*j,i[12]=a*w+o*O+s*te+c*M,i[1]=l*x+u*T+d*k+f*ne,i[5]=l*S+u*E+d*A+f*re,i[9]=l*C+u*D+d*ee+f*j,i[13]=l*w+u*O+d*te+f*M,i[2]=p*x+m*T+h*k+g*ne,i[6]=p*S+m*E+h*A+g*re,i[10]=p*C+m*D+h*ee+g*j,i[14]=p*w+m*O+h*te+g*M,i[3]=_*x+v*T+y*k+b*ne,i[7]=_*S+v*E+y*A+b*re,i[11]=_*C+v*D+y*ee+b*j,i[15]=_*w+v*O+y*te+b*M,this}multiplyScalar(e){let t=this.elements;return t[0]*=e,t[4]*=e,t[8]*=e,t[12]*=e,t[1]*=e,t[5]*=e,t[9]*=e,t[13]*=e,t[2]*=e,t[6]*=e,t[10]*=e,t[14]*=e,t[3]*=e,t[7]*=e,t[11]*=e,t[15]*=e,this}determinant(){let e=this.elements,t=e[0],n=e[4],r=e[8],i=e[12],a=e[1],o=e[5],s=e[9],c=e[13],l=e[2],u=e[6],d=e[10],f=e[14],p=e[3],m=e[7],h=e[11],g=e[15],_=s*f-c*d,v=o*f-c*u,y=o*d-s*u,b=a*f-c*l,x=a*d-s*l,S=a*u-o*l;return t*(m*_-h*v+g*y)-n*(p*_-h*b+g*x)+r*(p*v-m*b+g*S)-i*(p*y-m*x+h*S)}determinantAffine(){let e=this.elements,t=e[0],n=e[4],r=e[8],i=e[1],a=e[5],o=e[9],s=e[2],c=e[6],l=e[10];return t*(a*l-o*c)-n*(i*l-o*s)+r*(i*c-a*s)}transpose(){let e=this.elements,t;return t=e[1],e[1]=e[4],e[4]=t,t=e[2],e[2]=e[8],e[8]=t,t=e[6],e[6]=e[9],e[9]=t,t=e[3],e[3]=e[12],e[12]=t,t=e[7],e[7]=e[13],e[13]=t,t=e[11],e[11]=e[14],e[14]=t,this}setPosition(e,t,n){let r=this.elements;return e.isVector3?(r[12]=e.x,r[13]=e.y,r[14]=e.z):(r[12]=e,r[13]=t,r[14]=n),this}invert(){let e=this.elements,t=e[0],n=e[1],r=e[2],i=e[3],a=e[4],o=e[5],s=e[6],c=e[7],l=e[8],u=e[9],d=e[10],f=e[11],p=e[12],m=e[13],h=e[14],g=e[15],_=t*o-n*a,v=t*s-r*a,y=t*c-i*a,b=n*s-r*o,x=n*c-i*o,S=r*c-i*s,C=l*m-u*p,w=l*h-d*p,T=l*g-f*p,E=u*h-d*m,D=u*g-f*m,O=d*g-f*h,k=_*O-v*D+y*E+b*T-x*w+S*C;if(k===0)return this.set(0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0);let A=1/k;return e[0]=(o*O-s*D+c*E)*A,e[1]=(r*D-n*O-i*E)*A,e[2]=(m*S-h*x+g*b)*A,e[3]=(d*x-u*S-f*b)*A,e[4]=(s*T-a*O-c*w)*A,e[5]=(t*O-r*T+i*w)*A,e[6]=(h*y-p*S-g*v)*A,e[7]=(l*S-d*y+f*v)*A,e[8]=(a*D-o*T+c*C)*A,e[9]=(n*T-t*D-i*C)*A,e[10]=(p*x-m*y+g*_)*A,e[11]=(u*y-l*x-f*_)*A,e[12]=(o*w-a*E-s*C)*A,e[13]=(t*E-n*w+r*C)*A,e[14]=(m*v-p*b-h*_)*A,e[15]=(l*b-u*v+d*_)*A,this}scale(e){let t=this.elements,n=e.x,r=e.y,i=e.z;return t[0]*=n,t[4]*=r,t[8]*=i,t[1]*=n,t[5]*=r,t[9]*=i,t[2]*=n,t[6]*=r,t[10]*=i,t[3]*=n,t[7]*=r,t[11]*=i,this}getMaxScaleOnAxis(){let e=this.elements,t=e[0]*e[0]+e[1]*e[1]+e[2]*e[2],n=e[4]*e[4]+e[5]*e[5]+e[6]*e[6],r=e[8]*e[8]+e[9]*e[9]+e[10]*e[10];return Math.sqrt(Math.max(t,n,r))}makeTranslation(e,t,n){return e.isVector3?this.set(1,0,0,e.x,0,1,0,e.y,0,0,1,e.z,0,0,0,1):this.set(1,0,0,e,0,1,0,t,0,0,1,n,0,0,0,1),this}makeRotationX(e){let t=Math.cos(e),n=Math.sin(e);return this.set(1,0,0,0,0,t,-n,0,0,n,t,0,0,0,0,1),this}makeRotationY(e){let t=Math.cos(e),n=Math.sin(e);return this.set(t,0,n,0,0,1,0,0,-n,0,t,0,0,0,0,1),this}makeRotationZ(e){let t=Math.cos(e),n=Math.sin(e);return this.set(t,-n,0,0,n,t,0,0,0,0,1,0,0,0,0,1),this}makeRotationAxis(e,t){let n=Math.cos(t),r=Math.sin(t),i=1-n,a=e.x,o=e.y,s=e.z,c=i*a,l=i*o;return this.set(c*a+n,c*o-r*s,c*s+r*o,0,c*o+r*s,l*o+n,l*s-r*a,0,c*s-r*o,l*s+r*a,i*s*s+n,0,0,0,0,1),this}makeScale(e,t,n){return this.set(e,0,0,0,0,t,0,0,0,0,n,0,0,0,0,1),this}makeShear(e,t,n,r,i,a){return this.set(1,n,i,0,e,1,a,0,t,r,1,0,0,0,0,1),this}compose(e,t,n){let r=this.elements,i=t._x,a=t._y,o=t._z,s=t._w,c=i+i,l=a+a,u=o+o,d=i*c,f=i*l,p=i*u,m=a*l,h=a*u,g=o*u,_=s*c,v=s*l,y=s*u,b=n.x,x=n.y,S=n.z;return r[0]=(1-(m+g))*b,r[1]=(f+y)*b,r[2]=(p-v)*b,r[3]=0,r[4]=(f-y)*x,r[5]=(1-(d+g))*x,r[6]=(h+_)*x,r[7]=0,r[8]=(p+v)*S,r[9]=(h-_)*S,r[10]=(1-(d+m))*S,r[11]=0,r[12]=e.x,r[13]=e.y,r[14]=e.z,r[15]=1,this}decompose(e,t,n){let r=this.elements;e.x=r[12],e.y=r[13],e.z=r[14];let i=this.determinantAffine();if(i===0)return n.set(1,1,1),t.identity(),this;let a=Oe.set(r[0],r[1],r[2]).length(),o=Oe.set(r[4],r[5],r[6]).length(),s=Oe.set(r[8],r[9],r[10]).length();i<0&&(a=-a),R.copy(this);let c=1/a,l=1/o,u=1/s;return R.elements[0]*=c,R.elements[1]*=c,R.elements[2]*=c,R.elements[4]*=l,R.elements[5]*=l,R.elements[6]*=l,R.elements[8]*=u,R.elements[9]*=u,R.elements[10]*=u,t.setFromRotationMatrix(R),n.x=a,n.y=o,n.z=s,this}makePerspective(e,t,n,r,i,a,o=A,s=!1){let c=this.elements,l=2*i/(t-e),u=2*i/(n-r),d=(t+e)/(t-e),f=(n+r)/(n-r),p,m;if(s)p=i/(a-i),m=a*i/(a-i);else if(o===2e3)p=-(a+i)/(a-i),m=-2*a*i/(a-i);else if(o===2001)p=-a/(a-i),m=-a*i/(a-i);else throw Error(`THREE.Matrix4.makePerspective(): Invalid coordinate system: `+o);return c[0]=l,c[4]=0,c[8]=d,c[12]=0,c[1]=0,c[5]=u,c[9]=f,c[13]=0,c[2]=0,c[6]=0,c[10]=p,c[14]=m,c[3]=0,c[7]=0,c[11]=-1,c[15]=0,this}makeOrthographic(e,t,n,r,i,a,o=A,s=!1){let c=this.elements,l=2/(t-e),u=2/(n-r),d=-(t+e)/(t-e),f=-(n+r)/(n-r),p,m;if(s)p=1/(a-i),m=a/(a-i);else if(o===2e3)p=-2/(a-i),m=-(a+i)/(a-i);else if(o===2001)p=-1/(a-i),m=-i/(a-i);else throw Error(`THREE.Matrix4.makeOrthographic(): Invalid coordinate system: `+o);return c[0]=l,c[4]=0,c[8]=0,c[12]=d,c[1]=0,c[5]=u,c[9]=0,c[13]=f,c[2]=0,c[6]=0,c[10]=p,c[14]=m,c[3]=0,c[7]=0,c[11]=0,c[15]=1,this}equals(e){let t=this.elements,n=e.elements;for(let e=0;e<16;e++)if(t[e]!==n[e])return!1;return!0}fromArray(e,t=0){for(let n=0;n<16;n++)this.elements[n]=e[n+t];return this}toArray(e=[],t=0){let n=this.elements;return e[t]=n[0],e[t+1]=n[1],e[t+2]=n[2],e[t+3]=n[3],e[t+4]=n[4],e[t+5]=n[5],e[t+6]=n[6],e[t+7]=n[7],e[t+8]=n[8],e[t+9]=n[9],e[t+10]=n[10],e[t+11]=n[11],e[t+12]=n[12],e[t+13]=n[13],e[t+14]=n[14],e[t+15]=n[15],e}},Oe=new F,R=new L,ke=new F(0,0,0),Ae=new F(1,1,1),je=new F,Me=new F,z=new F,Ne=new L,Pe=new ue,Fe=class e{constructor(t=0,n=0,r=0,i=e.DEFAULT_ORDER){this.isEuler=!0,this._x=t,this._y=n,this._z=r,this._order=i}get x(){return this._x}set x(e){this._x=e,this._onChangeCallback()}get y(){return this._y}set y(e){this._y=e,this._onChangeCallback()}get z(){return this._z}set z(e){this._z=e,this._onChangeCallback()}get order(){return this._order}set order(e){this._order=e,this._onChangeCallback()}set(e,t,n,r=this._order){return this._x=e,this._y=t,this._z=n,this._order=r,this._onChangeCallback(),this}clone(){return new this.constructor(this._x,this._y,this._z,this._order)}copy(e){return this._x=e._x,this._y=e._y,this._z=e._z,this._order=e._order,this._onChangeCallback(),this}setFromRotationMatrix(e,t=this._order,n=!0){let r=e.elements,i=r[0],a=r[4],o=r[8],s=r[1],c=r[5],l=r[9],u=r[2],d=r[6],f=r[10];switch(t){case`XYZ`:this._y=Math.asin(P(o,-1,1)),Math.abs(o)<.9999999?(this._x=Math.atan2(-l,f),this._z=Math.atan2(-a,i)):(this._x=Math.atan2(d,c),this._z=0);break;case`YXZ`:this._x=Math.asin(-P(l,-1,1)),Math.abs(l)<.9999999?(this._y=Math.atan2(o,f),this._z=Math.atan2(s,c)):(this._y=Math.atan2(-u,i),this._z=0);break;case`ZXY`:this._x=Math.asin(P(d,-1,1)),Math.abs(d)<.9999999?(this._y=Math.atan2(-u,f),this._z=Math.atan2(-a,c)):(this._y=0,this._z=Math.atan2(s,i));break;case`ZYX`:this._y=Math.asin(-P(u,-1,1)),Math.abs(u)<.9999999?(this._x=Math.atan2(d,f),this._z=Math.atan2(s,i)):(this._x=0,this._z=Math.atan2(-a,c));break;case`YZX`:this._z=Math.asin(P(s,-1,1)),Math.abs(s)<.9999999?(this._x=Math.atan2(-l,c),this._y=Math.atan2(-u,i)):(this._x=0,this._y=Math.atan2(o,f));break;case`XZY`:this._z=Math.asin(-P(a,-1,1)),Math.abs(a)<.9999999?(this._x=Math.atan2(d,c),this._y=Math.atan2(o,i)):(this._x=Math.atan2(-l,f),this._y=0);break;default:j(`Euler: .setFromRotationMatrix() encountered an unknown order: `+t)}return this._order=t,n===!0&&this._onChangeCallback(),this}setFromQuaternion(e,t,n){return Ne.makeRotationFromQuaternion(e),this.setFromRotationMatrix(Ne,t,n)}setFromVector3(e,t=this._order){return this.set(e.x,e.y,e.z,t)}reorder(e){return Pe.setFromEuler(this),this.setFromQuaternion(Pe,e)}equals(e){return e._x===this._x&&e._y===this._y&&e._z===this._z&&e._order===this._order}fromArray(e){return this._x=e[0],this._y=e[1],this._z=e[2],e[3]!==void 0&&(this._order=e[3]),this._onChangeCallback(),this}toArray(e=[],t=0){return e[t]=this._x,e[t+1]=this._y,e[t+2]=this._z,e[t+3]=this._order,e}_onChange(e){return this._onChangeCallback=e,this}_onChangeCallback(){}*[Symbol.iterator](){yield this._x,yield this._y,yield this._z,yield this._order}};Fe.DEFAULT_ORDER=`XYZ`;var Ie=class{constructor(){this.mask=1}set(e){this.mask=(1<<e|0)>>>0}enable(e){this.mask|=1<<e|0}enableAll(){this.mask=-1}toggle(e){this.mask^=1<<e|0}disable(e){this.mask&=~(1<<e|0)}disableAll(){this.mask=0}test(e){return(this.mask&e.mask)!==0}isEnabled(e){return!!(this.mask&(1<<e|0))}},Le=0,Re=new F,ze=new ue,Be=new L,Ve=new F,He=new F,Ue=new F,We=new ue,Ge=new F(1,0,0),Ke=new F(0,1,0),qe=new F(0,0,1),Je={type:`added`},Ye={type:`removed`},Xe={type:`childadded`,child:null},Ze={type:`childremoved`,child:null},Qe=class e extends ae{constructor(){super(),this.isObject3D=!0,Object.defineProperty(this,"id",{value:Le++}),this.uuid=oe(),this.name=``,this.type=`Object3D`,this.parent=null,this.children=[],this.up=e.DEFAULT_UP.clone();let t=new F,n=new Fe,r=new ue,i=new F(1,1,1);function a(){r.setFromEuler(n,!1)}function o(){n.setFromQuaternion(r,void 0,!1)}n._onChange(a),r._onChange(o),Object.defineProperties(this,{position:{configurable:!0,enumerable:!0,value:t},rotation:{configurable:!0,enumerable:!0,value:n},quaternion:{configurable:!0,enumerable:!0,value:r},scale:{configurable:!0,enumerable:!0,value:i},modelViewMatrix:{value:new L},normalMatrix:{value:new pe}}),this.matrix=new L,this.matrixWorld=new L,this.matrixAutoUpdate=e.DEFAULT_MATRIX_AUTO_UPDATE,this.matrixWorldAutoUpdate=e.DEFAULT_MATRIX_WORLD_AUTO_UPDATE,this.matrixWorldNeedsUpdate=!1,this.layers=new Ie,this.visible=!0,this.castShadow=!1,this.receiveShadow=!1,this.frustumCulled=!0,this.renderOrder=0,this.animations=[],this.customDepthMaterial=void 0,this.customDistanceMaterial=void 0,this.static=!1,this.userData={},this.pivot=null}onBeforeShadow(){}onAfterShadow(){}onBeforeRender(){}onAfterRender(){}applyMatrix4(e){this.matrixAutoUpdate&&this.updateMatrix(),this.matrix.premultiply(e),this.matrix.decompose(this.position,this.quaternion,this.scale)}applyQuaternion(e){return this.quaternion.premultiply(e),this}setRotationFromAxisAngle(e,t){this.quaternion.setFromAxisAngle(e,t)}setRotationFromEuler(e){this.quaternion.setFromEuler(e,!0)}setRotationFromMatrix(e){this.quaternion.setFromRotationMatrix(e)}setRotationFromQuaternion(e){this.quaternion.copy(e)}rotateOnAxis(e,t){return ze.setFromAxisAngle(e,t),this.quaternion.multiply(ze),this}rotateOnWorldAxis(e,t){return ze.setFromAxisAngle(e,t),this.quaternion.premultiply(ze),this}rotateX(e){return this.rotateOnAxis(Ge,e)}rotateY(e){return this.rotateOnAxis(Ke,e)}rotateZ(e){return this.rotateOnAxis(qe,e)}translateOnAxis(e,t){return Re.copy(e).applyQuaternion(this.quaternion),this.position.add(Re.multiplyScalar(t)),this}translateX(e){return this.translateOnAxis(Ge,e)}translateY(e){return this.translateOnAxis(Ke,e)}translateZ(e){return this.translateOnAxis(qe,e)}localToWorld(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(this.matrixWorld)}worldToLocal(e){return this.updateWorldMatrix(!0,!1),e.applyMatrix4(Be.copy(this.matrixWorld).invert())}lookAt(e,t,n){e.isVector3?Ve.copy(e):Ve.set(e,t,n);let r=this.parent;this.updateWorldMatrix(!0,!1),He.setFromMatrixPosition(this.matrixWorld),this.isCamera||this.isLight?Be.lookAt(He,Ve,this.up):Be.lookAt(Ve,He,this.up),this.quaternion.setFromRotationMatrix(Be),r&&(Be.extractRotation(r.matrixWorld),ze.setFromRotationMatrix(Be),this.quaternion.premultiply(ze.invert()))}add(e){if(arguments.length>1){for(let e=0;e<arguments.length;e++)this.add(arguments[e]);return this}return e===this?(M(`Object3D.add: object can't be added as a child of itself.`,e),this):(e&&e.isObject3D?(e.removeFromParent(),e.parent=this,this.children.push(e),e.dispatchEvent(Je),Xe.child=e,this.dispatchEvent(Xe),Xe.child=null):M(`Object3D.add: object not an instance of THREE.Object3D.`,e),this)}remove(e){if(arguments.length>1){for(let e=0;e<arguments.length;e++)this.remove(arguments[e]);return this}let t=this.children.indexOf(e);return t!==-1&&(e.parent=null,this.children.splice(t,1),e.dispatchEvent(Ye),Ze.child=e,this.dispatchEvent(Ze),Ze.child=null),this}removeFromParent(){let e=this.parent;return e!==null&&e.remove(this),this}clear(){return this.remove(...this.children)}attach(e){return this.updateWorldMatrix(!0,!1),Be.copy(this.matrixWorld).invert(),e.parent!==null&&(e.parent.updateWorldMatrix(!0,!1),Be.multiply(e.parent.matrixWorld)),e.applyMatrix4(Be),e.removeFromParent(),e.parent=this,this.children.push(e),e.updateWorldMatrix(!1,!0),e.dispatchEvent(Je),Xe.child=e,this.dispatchEvent(Xe),Xe.child=null,this}getObjectById(e){return this.getObjectByProperty(`id`,e)}getObjectByName(e){return this.getObjectByProperty(`name`,e)}getObjectByProperty(e,t){if(this[e]===t)return this;for(let n=0,r=this.children.length;n<r;n++){let r=this.children[n].getObjectByProperty(e,t);if(r!==void 0)return r}}getObjectsByProperty(e,t,n=[]){this[e]===t&&n.push(this);let r=this.children;for(let i=0,a=r.length;i<a;i++)r[i].getObjectsByProperty(e,t,n);return n}getWorldPosition(e){return this.updateWorldMatrix(!0,!1),e.setFromMatrixPosition(this.matrixWorld)}getWorldQuaternion(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(He,e,Ue),e}getWorldScale(e){return this.updateWorldMatrix(!0,!1),this.matrixWorld.decompose(He,We,e),e}getWorldDirection(e){this.updateWorldMatrix(!0,!1);let t=this.matrixWorld.elements;return e.set(t[8],t[9],t[10]).normalize()}raycast(){}intersectsFrustum(){}traverse(e){e(this);let t=this.children;for(let n=0,r=t.length;n<r;n++)t[n].traverse(e)}traverseVisible(e){if(this.visible===!1)return;e(this);let t=this.children;for(let n=0,r=t.length;n<r;n++)t[n].traverseVisible(e)}traverseAncestors(e){let t=this.parent;t!==null&&(e(t),t.traverseAncestors(e))}updateMatrix(){this.matrix.compose(this.position,this.quaternion,this.scale);let e=this.pivot;if(e!==null){let t=e.x,n=e.y,r=e.z,i=this.matrix.elements;i[12]+=t-i[0]*t-i[4]*n-i[8]*r,i[13]+=n-i[1]*t-i[5]*n-i[9]*r,i[14]+=r-i[2]*t-i[6]*n-i[10]*r}this.matrixWorldNeedsUpdate=!0}updateMatrixWorld(e){this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||e)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,e=!0);let t=this.children;for(let n=0,r=t.length;n<r;n++)t[n].updateMatrixWorld(e)}updateWorldMatrix(e,t,n=!1){let r=this.parent;if(e===!0&&r!==null&&r.updateWorldMatrix(!0,!1),this.matrixAutoUpdate&&this.updateMatrix(),(this.matrixWorldNeedsUpdate||n)&&(this.matrixWorldAutoUpdate===!0&&(this.parent===null?this.matrixWorld.copy(this.matrix):this.matrixWorld.multiplyMatrices(this.parent.matrixWorld,this.matrix)),this.matrixWorldNeedsUpdate=!1,n=!0),t===!0){let e=this.children;for(let t=0,r=e.length;t<r;t++)e[t].updateWorldMatrix(!1,!0,n)}}toJSON(e){let t=e===void 0||typeof e==`string`,n={};t&&(e={geometries:{},materials:{},textures:{},images:{},shapes:{},skeletons:{},animations:{},nodes:{}},n.metadata={version:4.7,type:`Object`,generator:`Object3D.toJSON`});let r={};r.uuid=this.uuid,r.type=this.type,r.name=this.name,r.castShadow=this.castShadow,r.receiveShadow=this.receiveShadow,r.visible=this.visible,r.frustumCulled=this.frustumCulled,r.renderOrder=this.renderOrder,r.static=this.static,r.matrixAutoUpdate=this.matrixAutoUpdate,Object.keys(this.userData).length>0&&(r.userData=this.userData),r.layers=this.layers.mask,r.matrix=this.matrix.toArray(),r.up=this.up.toArray(),this.pivot!==null&&(r.pivot=this.pivot.toArray()),this.morphTargetDictionary!==void 0&&(r.morphTargetDictionary=Object.assign({},this.morphTargetDictionary)),this.morphTargetInfluences!==void 0&&(r.morphTargetInfluences=this.morphTargetInfluences.slice()),this.isInstancedMesh&&(r.type=`InstancedMesh`,r.count=this.count,r.instanceMatrix=this.instanceMatrix.toJSON(),this.instanceColor!==null&&(r.instanceColor=this.instanceColor.toJSON())),this.isBatchedMesh&&(r.type=`BatchedMesh`,r.perObjectFrustumCulled=this.perObjectFrustumCulled,r.sortObjects=this.sortObjects,r.drawRanges=this._drawRanges,r.reservedRanges=this._reservedRanges,r.geometryInfo=this._geometryInfo.map(e=>({...e,boundingBox:e.boundingBox?e.boundingBox.toJSON():void 0,boundingSphere:e.boundingSphere?e.boundingSphere.toJSON():void 0})),r.instanceInfo=this._instanceInfo.map(e=>({...e})),r.availableInstanceIds=this._availableInstanceIds.slice(),r.availableGeometryIds=this._availableGeometryIds.slice(),r.nextIndexStart=this._nextIndexStart,r.nextVertexStart=this._nextVertexStart,r.geometryCount=this._geometryCount,r.maxInstanceCount=this._maxInstanceCount,r.maxVertexCount=this._maxVertexCount,r.maxIndexCount=this._maxIndexCount,r.geometryInitialized=this._geometryInitialized,r.matricesTexture=this._matricesTexture.toJSON(e),r.indirectTexture=this._indirectTexture.toJSON(e),this._colorsTexture!==null&&(r.colorsTexture=this._colorsTexture.toJSON(e)),this.boundingSphere!==null&&(r.boundingSphere=this.boundingSphere.toJSON()),this.boundingBox!==null&&(r.boundingBox=this.boundingBox.toJSON()));function i(t,n){return t[n.uuid]===void 0&&(t[n.uuid]=n.toJSON(e)),n.uuid}if(this.isScene)this.background&&(this.background.isColor?r.background=this.background.toJSON():this.background.isTexture&&(r.background=this.background.toJSON(e).uuid)),this.environment&&this.environment.isTexture&&this.environment.isRenderTargetTexture!==!0&&(r.environment=this.environment.toJSON(e).uuid);else if(this.isMesh||this.isLine||this.isPoints){r.geometry=i(e.geometries,this.geometry);let t=this.geometry.parameters;if(t!==void 0&&t.shapes!==void 0){let n=t.shapes;if(Array.isArray(n))for(let t=0,r=n.length;t<r;t++){let r=n[t];i(e.shapes,r)}else i(e.shapes,n)}}if(this.isSkinnedMesh&&(r.bindMode=this.bindMode,r.bindMatrix=this.bindMatrix.toArray(),this.skeleton!==void 0&&(i(e.skeletons,this.skeleton),r.skeleton=this.skeleton.uuid)),this.material!==void 0){if(Array.isArray(this.material)){let t=[];for(let n=0,r=this.material.length;n<r;n++)t.push(i(e.materials,this.material[n]));r.material=t}else r.material=i(e.materials,this.material)}if(this.children.length>0){r.children=[];for(let t=0;t<this.children.length;t++)r.children.push(this.children[t].toJSON(e).object)}if(this.animations.length>0){r.animations=[];for(let t=0;t<this.animations.length;t++){let n=this.animations[t];r.animations.push(i(e.animations,n))}}if(t){let t=a(e.geometries),r=a(e.materials),i=a(e.textures),o=a(e.images),s=a(e.shapes),c=a(e.skeletons),l=a(e.animations),u=a(e.nodes);t.length>0&&(n.geometries=t),r.length>0&&(n.materials=r),i.length>0&&(n.textures=i),o.length>0&&(n.images=o),s.length>0&&(n.shapes=s),c.length>0&&(n.skeletons=c),l.length>0&&(n.animations=l),u.length>0&&(n.nodes=u)}return n.object=r,n;function a(e){let t=[];for(let n in e){let r=e[n];delete r.metadata,t.push(r)}return t}}clone(e){return new this.constructor().copy(this,e)}copy(e,t=!0){if(this.name=e.name,this.up.copy(e.up),this.position.copy(e.position),this.rotation.order=e.rotation.order,this.quaternion.copy(e.quaternion),this.scale.copy(e.scale),this.pivot=e.pivot===null?null:e.pivot.clone(),this.matrix.copy(e.matrix),this.matrixWorld.copy(e.matrixWorld),this.matrixAutoUpdate=e.matrixAutoUpdate,this.matrixWorldAutoUpdate=e.matrixWorldAutoUpdate,this.matrixWorldNeedsUpdate=e.matrixWorldNeedsUpdate,this.layers.mask=e.layers.mask,this.visible=e.visible,this.castShadow=e.castShadow,this.receiveShadow=e.receiveShadow,this.frustumCulled=e.frustumCulled,this.renderOrder=e.renderOrder,this.static=e.static,this.animations=e.animations.slice(),this.userData=JSON.parse(JSON.stringify(e.userData)),t===!0)for(let t=0;t<e.children.length;t++){let n=e.children[t];this.add(n.clone())}return this}dispose(){this.dispatchEvent({type:`dispose`})}};Qe.DEFAULT_UP=new F(0,1,0),Qe.DEFAULT_MATRIX_AUTO_UPDATE=!0,Qe.DEFAULT_MATRIX_WORLD_AUTO_UPDATE=!0;var $e={aliceblue:15792383,antiquewhite:16444375,aqua:65535,aquamarine:8388564,azure:15794175,beige:16119260,bisque:16770244,black:0,blanchedalmond:16772045,blue:255,blueviolet:9055202,brown:10824234,burlywood:14596231,cadetblue:6266528,chartreuse:8388352,chocolate:13789470,coral:16744272,cornflowerblue:6591981,cornsilk:16775388,crimson:14423100,cyan:65535,darkblue:139,darkcyan:35723,darkgoldenrod:12092939,darkgray:11119017,darkgreen:25600,darkgrey:11119017,darkkhaki:12433259,darkmagenta:9109643,darkolivegreen:5597999,darkorange:16747520,darkorchid:10040012,darkred:9109504,darksalmon:15308410,darkseagreen:9419919,darkslateblue:4734347,darkslategray:3100495,darkslategrey:3100495,darkturquoise:52945,darkviolet:9699539,deeppink:16716947,deepskyblue:49151,dimgray:6908265,dimgrey:6908265,dodgerblue:2003199,firebrick:11674146,floralwhite:16775920,forestgreen:2263842,fuchsia:16711935,gainsboro:14474460,ghostwhite:16316671,gold:16766720,goldenrod:14329120,gray:8421504,green:32768,greenyellow:11403055,grey:8421504,honeydew:15794160,hotpink:16738740,indianred:13458524,indigo:4915330,ivory:16777200,khaki:15787660,lavender:15132410,lavenderblush:16773365,lawngreen:8190976,lemonchiffon:16775885,lightblue:11393254,lightcoral:15761536,lightcyan:14745599,lightgoldenrodyellow:16448210,lightgray:13882323,lightgreen:9498256,lightgrey:13882323,lightpink:16758465,lightsalmon:16752762,lightseagreen:2142890,lightskyblue:8900346,lightslategray:7833753,lightslategrey:7833753,lightsteelblue:11584734,lightyellow:16777184,lime:65280,limegreen:3329330,linen:16445670,magenta:16711935,maroon:8388608,mediumaquamarine:6737322,mediumblue:205,mediumorchid:12211667,mediumpurple:9662683,mediumseagreen:3978097,mediumslateblue:8087790,mediumspringgreen:64154,mediumturquoise:4772300,mediumvioletred:13047173,midnightblue:1644912,mintcream:16121850,mistyrose:16770273,moccasin:16770229,navajowhite:16768685,navy:128,oldlace:16643558,olive:8421376,olivedrab:7048739,orange:16753920,orangered:16729344,orchid:14315734,palegoldenrod:15657130,palegreen:10025880,paleturquoise:11529966,palevioletred:14381203,papayawhip:16773077,peachpuff:16767673,peru:13468991,pink:16761035,plum:14524637,powderblue:11591910,purple:8388736,rebeccapurple:6697881,red:16711680,rosybrown:12357519,royalblue:4286945,saddlebrown:9127187,salmon:16416882,sandybrown:16032864,seagreen:3050327,seashell:16774638,sienna:10506797,silver:12632256,skyblue:8900331,slateblue:6970061,slategray:7372944,slategrey:7372944,snow:16775930,springgreen:65407,steelblue:4620980,tan:13808780,teal:32896,thistle:14204888,tomato:16737095,turquoise:4251856,violet:15631086,wheat:16113331,white:16777215,whitesmoke:16119285,yellow:16776960,yellowgreen:10145074},et={h:0,s:0,l:0},tt={h:0,s:0,l:0};function nt(e,t,n){return n<0&&(n+=1),n>1&&--n,n<1/6?e+(t-e)*6*n:n<1/2?t:n<2/3?e+(t-e)*6*(2/3-n):e}var rt=class{constructor(e,t,n){return this.isColor=!0,this.r=1,this.g=1,this.b=1,this.set(e,t,n)}set(e,t,n){if(t===void 0&&n===void 0){let t=e;t&&t.isColor?this.copy(t):typeof t==`number`?this.setHex(t):typeof t==`string`&&this.setStyle(t)}else this.setRGB(e,t,n);return this}setScalar(e){return this.r=e,this.g=e,this.b=e,this}setHex(e,t=E){return e=Math.floor(e),this.r=(e>>16&255)/255,this.g=(e>>8&255)/255,this.b=(e&255)/255,I.colorSpaceToWorking(this,t),this}setRGB(e,t,n,r=I.workingColorSpace){return this.r=e,this.g=t,this.b=n,I.colorSpaceToWorking(this,r),this}setHSL(e,t,n,r=I.workingColorSpace){if(e=se(e,1),t=P(t,0,1),n=P(n,0,1),t===0)this.r=this.g=this.b=n;else{let r=n<=.5?n*(1+t):n+t-n*t,i=2*n-r;this.r=nt(i,r,e+1/3),this.g=nt(i,r,e),this.b=nt(i,r,e-1/3)}return I.colorSpaceToWorking(this,r),this}setStyle(e,t=E){function n(t){t!==void 0&&parseFloat(t)<1&&j(`Color: Alpha component of `+e+` will be ignored.`)}let r;if(r=/^(\w+)\(([^\)]*)\)/.exec(e)){let i,a=r[1],o=r[2];switch(a){case`rgb`:case`rgba`:if(i=/^\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(o))return n(i[4]),this.setRGB(Math.min(255,parseInt(i[1],10))/255,Math.min(255,parseInt(i[2],10))/255,Math.min(255,parseInt(i[3],10))/255,t);if(i=/^\s*(\d+)\%\s*,\s*(\d+)\%\s*,\s*(\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(o))return n(i[4]),this.setRGB(Math.min(100,parseInt(i[1],10))/100,Math.min(100,parseInt(i[2],10))/100,Math.min(100,parseInt(i[3],10))/100,t);break;case`hsl`:case`hsla`:if(i=/^\s*(\d*\.?\d+)\s*,\s*(\d*\.?\d+)\%\s*,\s*(\d*\.?\d+)\%\s*(?:,\s*(\d*\.?\d+)\s*)?$/.exec(o))return n(i[4]),this.setHSL(parseFloat(i[1])/360,parseFloat(i[2])/100,parseFloat(i[3])/100,t);break;default:j(`Color: Unknown color model `+e)}}else if(r=/^\#([A-Fa-f\d]+)$/.exec(e)){let n=r[1],i=n.length;if(i===3)return this.setRGB(parseInt(n.charAt(0),16)/15,parseInt(n.charAt(1),16)/15,parseInt(n.charAt(2),16)/15,t);if(i===6)return this.setHex(parseInt(n,16),t);j(`Color: Invalid hex color `+e)}else if(e&&e.length>0)return this.setColorName(e,t);return this}setColorName(e,t=E){let n=$e[e.toLowerCase()];return n===void 0?j(`Color: Unknown color `+e):this.setHex(n,t),this}clone(){return new this.constructor(this.r,this.g,this.b)}copy(e){return this.r=e.r,this.g=e.g,this.b=e.b,this}copySRGBToLinear(e){return this.r=ve(e.r),this.g=ve(e.g),this.b=ve(e.b),this}copyLinearToSRGB(e){return this.r=ye(e.r),this.g=ye(e.g),this.b=ye(e.b),this}convertSRGBToLinear(){return this.copySRGBToLinear(this),this}convertLinearToSRGB(){return this.copyLinearToSRGB(this),this}getHex(e=E){return I.workingToColorSpace(B.copy(this),e),Math.round(P(B.r*255,0,255))*65536+Math.round(P(B.g*255,0,255))*256+Math.round(P(B.b*255,0,255))}getHexString(e=E){return(`000000`+this.getHex(e).toString(16)).slice(-6)}getHSL(e,t=I.workingColorSpace){I.workingToColorSpace(B.copy(this),t);let n=B.r,r=B.g,i=B.b,a=Math.max(n,r,i),o=Math.min(n,r,i),s,c,l=(o+a)/2;if(o===a)s=0,c=0;else{let e=a-o;switch(c=l<=.5?e/(a+o):e/(2-a-o),a){case n:s=(r-i)/e+(r<i?6:0);break;case r:s=(i-n)/e+2;break;case i:s=(n-r)/e+4}s/=6}return e.h=s,e.s=c,e.l=l,e}getRGB(e,t=I.workingColorSpace){return I.workingToColorSpace(B.copy(this),t),e.r=B.r,e.g=B.g,e.b=B.b,e}getStyle(e=E){I.workingToColorSpace(B.copy(this),e);let t=B.r,n=B.g,r=B.b;return e===`srgb`?`rgb(${Math.round(t*255)},${Math.round(n*255)},${Math.round(r*255)})`:`color(${e} ${t.toFixed(3)} ${n.toFixed(3)} ${r.toFixed(3)})`}offsetHSL(e,t,n){return this.getHSL(et),this.setHSL(et.h+e,et.s+t,et.l+n)}add(e){return this.r+=e.r,this.g+=e.g,this.b+=e.b,this}addColors(e,t){return this.r=e.r+t.r,this.g=e.g+t.g,this.b=e.b+t.b,this}addScalar(e){return this.r+=e,this.g+=e,this.b+=e,this}sub(e){return this.r=Math.max(0,this.r-e.r),this.g=Math.max(0,this.g-e.g),this.b=Math.max(0,this.b-e.b),this}multiply(e){return this.r*=e.r,this.g*=e.g,this.b*=e.b,this}multiplyScalar(e){return this.r*=e,this.g*=e,this.b*=e,this}lerp(e,t){return this.r+=(e.r-this.r)*t,this.g+=(e.g-this.g)*t,this.b+=(e.b-this.b)*t,this}lerpColors(e,t,n){return this.r=e.r+(t.r-e.r)*n,this.g=e.g+(t.g-e.g)*n,this.b=e.b+(t.b-e.b)*n,this}lerpHSL(e,t){this.getHSL(et),e.getHSL(tt);let n=ce(et.h,tt.h,t),r=ce(et.s,tt.s,t),i=ce(et.l,tt.l,t);return this.setHSL(n,r,i),this}setFromVector3(e){return this.r=e.x,this.g=e.y,this.b=e.z,this}applyMatrix3(e){let t=this.r,n=this.g,r=this.b,i=e.elements;return this.r=i[0]*t+i[3]*n+i[6]*r,this.g=i[1]*t+i[4]*n+i[7]*r,this.b=i[2]*t+i[5]*n+i[8]*r,this}equals(e){return e.r===this.r&&e.g===this.g&&e.b===this.b}fromArray(e,t=0){return this.r=e[t],this.g=e[t+1],this.b=e[t+2],this}toArray(e=[],t=0){return e[t]=this.r,e[t+1]=this.g,e[t+2]=this.b,e}fromBufferAttribute(e,t){return this.r=e.getX(t),this.g=e.getY(t),this.b=e.getZ(t),this}toJSON(){return this.getHex()}*[Symbol.iterator](){yield this.r,yield this.g,yield this.b}},B=new rt;rt.NAMES=$e;var it=class{constructor(e=new F(1/0,1/0,1/0),t=new F(-1/0,-1/0,-1/0)){this.isBox3=!0,this.min=e,this.max=t}set(e,t){return this.min.copy(e),this.max.copy(t),this}setFromArray(e){this.makeEmpty();for(let t=0,n=e.length;t<n;t+=3)this.expandByPoint(V.fromArray(e,t));return this}setFromBufferAttribute(e){this.makeEmpty();for(let t=0,n=e.count;t<n;t++)this.expandByPoint(V.fromBufferAttribute(e,t));return this}setFromPoints(e){this.makeEmpty();for(let t=0,n=e.length;t<n;t++)this.expandByPoint(e[t]);return this}setFromCenterAndSize(e,t){let n=V.copy(t).multiplyScalar(.5);return this.min.copy(e).sub(n),this.max.copy(e).add(n),this}setFromObject(e,t=!1){return this.makeEmpty(),this.expandByObject(e,t)}clone(){return new this.constructor().copy(this)}copy(e){return this.min.copy(e.min),this.max.copy(e.max),this}makeEmpty(){return this.min.x=this.min.y=this.min.z=1/0,this.max.x=this.max.y=this.max.z=-1/0,this}isEmpty(){return this.max.x<this.min.x||this.max.y<this.min.y||this.max.z<this.min.z}getCenter(e){return this.isEmpty()?e.set(0,0,0):e.addVectors(this.min,this.max).multiplyScalar(.5)}getSize(e){return this.isEmpty()?e.set(0,0,0):e.subVectors(this.max,this.min)}expandByPoint(e){return this.min.min(e),this.max.max(e),this}expandByVector(e){return this.min.sub(e),this.max.add(e),this}expandByScalar(e){return this.min.addScalar(-e),this.max.addScalar(e),this}expandByObject(e,t=!1){e.updateWorldMatrix(!1,!1);let n=e.geometry;if(n!==void 0){let r=n.getAttribute(`position`);if(t===!0&&r!==void 0&&e.isInstancedMesh!==!0)for(let t=0,n=r.count;t<n;t++)e.isMesh===!0?e.getVertexPosition(t,V):V.fromBufferAttribute(r,t),V.applyMatrix4(e.matrixWorld),this.expandByPoint(V);else e.boundingBox===void 0?(n.boundingBox===null&&n.computeBoundingBox(),ot.copy(n.boundingBox)):(e.boundingBox===null&&e.computeBoundingBox(),ot.copy(e.boundingBox)),ot.applyMatrix4(e.matrixWorld),this.union(ot)}let r=e.children;for(let e=0,n=r.length;e<n;e++)this.expandByObject(r[e],t);return this}containsPoint(e){return e.x>=this.min.x&&e.x<=this.max.x&&e.y>=this.min.y&&e.y<=this.max.y&&e.z>=this.min.z&&e.z<=this.max.z}containsBox(e){return this.min.x<=e.min.x&&e.max.x<=this.max.x&&this.min.y<=e.min.y&&e.max.y<=this.max.y&&this.min.z<=e.min.z&&e.max.z<=this.max.z}getParameter(e,t){return t.set((e.x-this.min.x)/(this.max.x-this.min.x),(e.y-this.min.y)/(this.max.y-this.min.y),(e.z-this.min.z)/(this.max.z-this.min.z))}intersectsBox(e){return e.max.x>=this.min.x&&e.min.x<=this.max.x&&e.max.y>=this.min.y&&e.min.y<=this.max.y&&e.max.z>=this.min.z&&e.min.z<=this.max.z}intersectsSphere(e){return this.clampPoint(e.center,V),V.distanceToSquared(e.center)<=e.radius*e.radius}intersectsPlane(e){let t,n;return e.normal.x>0?(t=e.normal.x*this.min.x,n=e.normal.x*this.max.x):(t=e.normal.x*this.max.x,n=e.normal.x*this.min.x),e.normal.y>0?(t+=e.normal.y*this.min.y,n+=e.normal.y*this.max.y):(t+=e.normal.y*this.max.y,n+=e.normal.y*this.min.y),e.normal.z>0?(t+=e.normal.z*this.min.z,n+=e.normal.z*this.max.z):(t+=e.normal.z*this.max.z,n+=e.normal.z*this.min.z),t<=-e.constant&&n>=-e.constant}intersectsTriangle(e){if(this.isEmpty())return!1;this.getCenter(pt),mt.subVectors(this.max,pt),st.subVectors(e.a,pt),ct.subVectors(e.b,pt),lt.subVectors(e.c,pt),ut.subVectors(ct,st),dt.subVectors(lt,ct),ft.subVectors(st,lt);let t=[0,-ut.z,ut.y,0,-dt.z,dt.y,0,-ft.z,ft.y,ut.z,0,-ut.x,dt.z,0,-dt.x,ft.z,0,-ft.x,-ut.y,ut.x,0,-dt.y,dt.x,0,-ft.y,ft.x,0];return!_t(t,st,ct,lt,mt)||(t=[1,0,0,0,1,0,0,0,1],!_t(t,st,ct,lt,mt))?!1:(ht.crossVectors(ut,dt),t=[ht.x,ht.y,ht.z],_t(t,st,ct,lt,mt))}clampPoint(e,t){return t.copy(e).clamp(this.min,this.max)}distanceToPoint(e){return this.clampPoint(e,V).distanceTo(e)}getBoundingSphere(e){return this.isEmpty()?e.makeEmpty():(this.getCenter(e.center),e.radius=this.getSize(V).length()*.5),e}intersect(e){return this.min.max(e.min),this.max.min(e.max),this.isEmpty()&&this.makeEmpty(),this}union(e){return this.min.min(e.min),this.max.max(e.max),this}applyMatrix4(e){return this.isEmpty()?this:(at[0].set(this.min.x,this.min.y,this.min.z).applyMatrix4(e),at[1].set(this.min.x,this.min.y,this.max.z).applyMatrix4(e),at[2].set(this.min.x,this.max.y,this.min.z).applyMatrix4(e),at[3].set(this.min.x,this.max.y,this.max.z).applyMatrix4(e),at[4].set(this.max.x,this.min.y,this.min.z).applyMatrix4(e),at[5].set(this.max.x,this.min.y,this.max.z).applyMatrix4(e),at[6].set(this.max.x,this.max.y,this.min.z).applyMatrix4(e),at[7].set(this.max.x,this.max.y,this.max.z).applyMatrix4(e),this.setFromPoints(at),this)}translate(e){return this.min.add(e),this.max.add(e),this}equals(e){return e.min.equals(this.min)&&e.max.equals(this.max)}toJSON(){return{min:this.min.toArray(),max:this.max.toArray()}}fromJSON(e){return this.min.fromArray(e.min),this.max.fromArray(e.max),this}},at=[new F,new F,new F,new F,new F,new F,new F,new F],V=new F,ot=new it,st=new F,ct=new F,lt=new F,ut=new F,dt=new F,ft=new F,pt=new F,mt=new F,ht=new F,gt=new F;function _t(e,t,n,r,i){for(let a=0,o=e.length-3;a<=o;a+=3){gt.fromArray(e,a);let o=i.x*Math.abs(gt.x)+i.y*Math.abs(gt.y)+i.z*Math.abs(gt.z),s=t.dot(gt),c=n.dot(gt),l=r.dot(gt);if(Math.max(-Math.max(s,c,l),Math.min(s,c,l))>o)return!1}return!0}var vt=new it,yt=new F,bt=new F,xt=class{constructor(e=new F,t=-1){this.isSphere=!0,this.center=e,this.radius=t}set(e,t){return this.center.copy(e),this.radius=t,this}setFromPoints(e,t){let n=this.center;t===void 0?vt.setFromPoints(e).getCenter(n):n.copy(t);let r=0;for(let t=0,i=e.length;t<i;t++)r=Math.max(r,n.distanceToSquared(e[t]));return this.radius=Math.sqrt(r),this}copy(e){return this.center.copy(e.center),this.radius=e.radius,this}isEmpty(){return this.radius<0}makeEmpty(){return this.center.set(0,0,0),this.radius=-1,this}containsPoint(e){return e.distanceToSquared(this.center)<=this.radius*this.radius}distanceToPoint(e){return e.distanceTo(this.center)-this.radius}intersectsSphere(e){let t=this.radius+e.radius;return e.center.distanceToSquared(this.center)<=t*t}intersectsBox(e){return e.intersectsSphere(this)}intersectsPlane(e){return Math.abs(e.distanceToPoint(this.center))<=this.radius}clampPoint(e,t){let n=this.center.distanceToSquared(e);return t.copy(e),n>this.radius*this.radius&&(t.sub(this.center).normalize(),t.multiplyScalar(this.radius).add(this.center)),t}getBoundingBox(e){return this.isEmpty()?(e.makeEmpty(),e):(e.set(this.center,this.center),e.expandByScalar(this.radius),e)}applyMatrix4(e){return this.center.applyMatrix4(e),this.radius*=e.getMaxScaleOnAxis(),this}translate(e){return this.center.add(e),this}expandByPoint(e){if(this.isEmpty())return this.center.copy(e),this.radius=0,this;yt.subVectors(e,this.center);let t=yt.lengthSq();if(t>this.radius*this.radius){let e=Math.sqrt(t),n=(e-this.radius)*.5;this.center.addScaledVector(yt,n/e),this.radius+=n}return this}union(e){return e.isEmpty()?this:this.isEmpty()?(this.copy(e),this):(this.center.equals(e.center)===!0?this.radius=Math.max(this.radius,e.radius):(bt.subVectors(e.center,this.center).setLength(e.radius),this.expandByPoint(yt.copy(e.center).add(bt)),this.expandByPoint(yt.copy(e.center).sub(bt))),this)}equals(e){return e.center.equals(this.center)&&e.radius===this.radius}clone(){return new this.constructor().copy(this)}toJSON(){return{radius:this.radius,center:this.center.toArray()}}fromJSON(e){return this.radius=e.radius,this.center.fromArray(e.center),this}},St=new F,Ct=new F,wt=new pe,Tt=class{constructor(e=new F(1,0,0),t=0){this.isPlane=!0,this.normal=e,this.constant=t}set(e,t){return this.normal.copy(e),this.constant=t,this}setComponents(e,t,n,r){return this.normal.set(e,t,n),this.constant=r,this}setFromNormalAndCoplanarPoint(e,t){return this.normal.copy(e),this.constant=-t.dot(this.normal),this}setFromCoplanarPoints(e,t,n){let r=St.subVectors(n,t).cross(Ct.subVectors(e,t)).normalize();return this.setFromNormalAndCoplanarPoint(r,e),this}copy(e){return this.normal.copy(e.normal),this.constant=e.constant,this}normalize(){let e=1/this.normal.length();return this.normal.multiplyScalar(e),this.constant*=e,this}negate(){return this.constant*=-1,this.normal.negate(),this}distanceToPoint(e){return this.normal.dot(e)+this.constant}distanceToSphere(e){return this.distanceToPoint(e.center)-e.radius}projectPoint(e,t){return t.copy(e).addScaledVector(this.normal,-this.distanceToPoint(e))}intersectLine(e,t,n=!0){let r=e.delta(St),i=this.normal.dot(r);if(i===0)return this.distanceToPoint(e.start)===0?t.copy(e.start):null;let a=-(e.start.dot(this.normal)+this.constant)/i;return n===!0&&(a<0||a>1)?null:t.copy(e.start).addScaledVector(r,a)}intersectsLine(e){let t=this.distanceToPoint(e.start),n=this.distanceToPoint(e.end);return t<0&&n>0||n<0&&t>0}intersectsBox(e){return e.intersectsPlane(this)}intersectsSphere(e){return e.intersectsPlane(this)}coplanarPoint(e){return e.copy(this.normal).multiplyScalar(-this.constant)}applyMatrix4(e,t){let n=t||wt.getNormalMatrix(e),r=this.coplanarPoint(St).applyMatrix4(e),i=this.normal.applyMatrix3(n).normalize();return this.constant=-r.dot(i),this}translate(e){return this.constant-=e.dot(this.normal),this}equals(e){return e.normal.equals(this.normal)&&e.constant===this.constant}clone(){return new this.constructor().copy(this)}toJSON(){return{normal:this.normal.toArray(),constant:this.constant}}fromJSON(e){return this.normal.fromArray(e.normal),this.constant=e.constant,this}},Et=new xt,Dt=new le(.5,.5),Ot=new F,kt=class{constructor(e=new Tt,t=new Tt,n=new Tt,r=new Tt,i=new Tt,a=new Tt){this.planes=[e,t,n,r,i,a]}set(e,t,n,r,i,a){let o=this.planes;return o[0].copy(e),o[1].copy(t),o[2].copy(n),o[3].copy(r),o[4].copy(i),o[5].copy(a),this}copy(e){let t=this.planes;for(let n=0;n<6;n++)t[n].copy(e.planes[n]);return this}setFromProjectionMatrix(e,t=A,n=!1){let r=this.planes,i=e.elements,a=i[0],o=i[1],s=i[2],c=i[3],l=i[4],u=i[5],d=i[6],f=i[7],p=i[8],m=i[9],h=i[10],g=i[11],_=i[12],v=i[13],y=i[14],b=i[15];if(r[0].setComponents(c-a,f-l,g-p,b-_).normalize(),r[1].setComponents(c+a,f+l,g+p,b+_).normalize(),r[2].setComponents(c+o,f+u,g+m,b+v).normalize(),r[3].setComponents(c-o,f-u,g-m,b-v).normalize(),n)r[4].setComponents(s,d,h,y).normalize(),r[5].setComponents(c-s,f-d,g-h,b-y).normalize();else if(r[4].setComponents(c-s,f-d,g-h,b-y).normalize(),t===2e3)r[5].setComponents(c+s,f+d,g+h,b+y).normalize();else if(t===2001)r[5].setComponents(s,d,h,y).normalize();else throw Error(`THREE.Frustum.setFromProjectionMatrix(): Invalid coordinate system: `+t);return this}intersectsObject(e){if(e.boundingSphere!==void 0)e.boundingSphere===null&&e.computeBoundingSphere(),Et.copy(e.boundingSphere).applyMatrix4(e.matrixWorld);else{let t=e.geometry;t.boundingSphere===null&&t.computeBoundingSphere(),Et.copy(t.boundingSphere).applyMatrix4(e.matrixWorld)}return this.intersectsSphere(Et)}intersectsSprite(e){return Et.center.set(0,0,0),Et.radius=.7071067811865476+Dt.distanceTo(e.center),Et.applyMatrix4(e.matrixWorld),this.intersectsSphere(Et)}intersectsSphere(e){let t=this.planes,n=e.center,r=-e.radius;for(let e=0;e<6;e++)if(t[e].distanceToPoint(n)<r)return!1;return!0}intersectsBox(e){let t=this.planes;for(let n=0;n<6;n++){let r=t[n];if(Ot.x=r.normal.x>0?e.max.x:e.min.x,Ot.y=r.normal.y>0?e.max.y:e.min.y,Ot.z=r.normal.z>0?e.max.z:e.min.z,r.distanceToPoint(Ot)<0)return!1}return!0}containsPoint(e){let t=this.planes;for(let n=0;n<6;n++)if(t[n].distanceToPoint(e)<0)return!1;return!0}clone(){return new this.constructor().copy(this)}};function At(e,t){return!e||e.constructor===t?e:typeof t.BYTES_PER_ELEMENT==`number`?new t(e):Array.prototype.slice.call(e)}function jt(e){return e!==void 0&&e.inTangents!==void 0&&e.outTangents!==void 0}var Mt=class{constructor(e,t,n,r){this.parameterPositions=e,this._cachedIndex=0,this.resultBuffer=r===void 0?new t.constructor(n):r,this.sampleValues=t,this.valueSize=n,this.settings=null,this.DefaultSettings_={}}evaluate(e){let t=this.parameterPositions,n=this._cachedIndex,r=t[n],i=t[n-1];validate_interval:{seek:{let a;linear_scan:{forward_scan:if(!(e<r)){for(let a=n+2;;){if(r===void 0){if(e<i)break forward_scan;return n=t.length,this._cachedIndex=n,this.copySampleValue_(n-1)}if(n===a)break;if(i=r,r=t[++n],e<r)break seek}a=t.length;break linear_scan}if(!(e>=i)){let o=t[1];e<o&&(n=2,i=o);for(let a=n-2;;){if(i===void 0)return this._cachedIndex=0,this.copySampleValue_(0);if(n===a)break;if(r=i,i=t[--n-1],e>=i)break seek}a=n,n=0;break linear_scan}break validate_interval}for(;n<a;){let r=n+a>>>1;e<t[r]?a=r:n=r+1}if(r=t[n],i=t[n-1],i===void 0)return this._cachedIndex=0,this.copySampleValue_(0);if(r===void 0)return n=t.length,this._cachedIndex=n,this.copySampleValue_(n-1)}this._cachedIndex=n,this.intervalChanged_(n,i,r)}return this.interpolate_(n,i,e,r)}getSettings_(){return this.settings||this.DefaultSettings_}copySampleValue_(e){let t=this.resultBuffer,n=this.sampleValues,r=this.valueSize,i=e*r;for(let e=0;e!==r;++e)t[e]=n[i+e];return t}interpolate_(){throw Error(`THREE.Interpolant: Call to abstract method.`)}intervalChanged_(){}},Nt=class extends Mt{constructor(e,t,n,r){super(e,t,n,r),this._weightPrev=-0,this._offsetPrev=-0,this._weightNext=-0,this._offsetNext=-0,this.DefaultSettings_={endingStart:C,endingEnd:C}}intervalChanged_(e,t,n){let r=this.parameterPositions,i=e-2,a=e+1,o=r[i],s=r[a];if(o===void 0)switch(this.getSettings_().endingStart){case w:i=e,o=2*t-n;break;case T:i=r.length-2,o=t+r[i]-r[i+1];break;default:i=e,o=n}if(s===void 0)switch(this.getSettings_().endingEnd){case w:a=e,s=2*n-t;break;case T:a=1,s=n+r[1]-r[0];break;default:a=e-1,s=t}let c=(n-t)*.5,l=this.valueSize;this._weightPrev=c/(t-o),this._weightNext=c/(s-n),this._offsetPrev=i*l,this._offsetNext=a*l}interpolate_(e,t,n,r){let i=this.resultBuffer,a=this.sampleValues,o=this.valueSize,s=e*o,c=s-o,l=this._offsetPrev,u=this._offsetNext,d=this._weightPrev,f=this._weightNext,p=(n-t)/(r-t),m=p*p,h=m*p,g=-d*h+2*d*m-d*p,_=(1+d)*h+(-1.5-2*d)*m+(-.5+d)*p+1,v=(-1-f)*h+(1.5+f)*m+.5*p,y=f*h-f*m;for(let e=0;e!==o;++e)i[e]=g*a[l+e]+_*a[c+e]+v*a[s+e]+y*a[u+e];return i}},Pt=class extends Mt{constructor(e,t,n,r){super(e,t,n,r)}interpolate_(e,t,n,r){let i=this.resultBuffer,a=this.sampleValues,o=this.valueSize,s=e*o,c=s-o,l=(n-t)/(r-t),u=1-l;for(let e=0;e!==o;++e)i[e]=a[c+e]*u+a[s+e]*l;return i}},Ft=class extends Mt{constructor(e,t,n,r){super(e,t,n,r)}interpolate_(e){return this.copySampleValue_(e-1)}},It=class extends Mt{interpolate_(e,t,n,r){let i=this.resultBuffer,a=this.sampleValues,o=this.valueSize,s=e*o,c=s-o,l=this.inTangents,u=this.outTangents;if(!l||!u){let e=(n-t)/(r-t),l=1-e;for(let t=0;t!==o;++t)i[t]=a[c+t]*l+a[s+t]*e;return i}let d=o*2,f=e-1;for(let p=0;p!==o;++p){let o=a[c+p],m=a[s+p],h=f*d+p*2,g=u[h],_=u[h+1],v=e*d+p*2,y=l[v],b=l[v+1],x=zt(n,t,g,y,r);i[p]=Lt(x,o,_,b,m)}return i}};function Lt(e,t,n,r,i){let a=1-e;return a*a*a*t+3*a*a*e*n+3*a*e*e*r+e*e*e*i}function Rt(e,t,n,r,i){let a=1-e;return 3*a*a*(n-t)+6*a*e*(r-n)+3*e*e*(i-r)}function zt(e,t,n,r,i){let a=(e-t)/(i-t);for(let o=0;o<8;o++){let o=Lt(a,t,n,r,i)-e;if(Math.abs(o)<1e-10)break;let s=Rt(a,t,n,r,i);if(Math.abs(s)<1e-10)break;a=Math.max(0,Math.min(1,a-o/s))}return a}var H=class{constructor(e,t,n,r){if(e===void 0)throw Error(`THREE.KeyframeTrack: track name is undefined`);if(t===void 0||t.length===0)throw Error(`THREE.KeyframeTrack: no keyframes in track named `+e);this.name=e,this.times=At(t,this.TimeBufferType),this.values=At(n,this.ValueBufferType),this.setInterpolation(r||this.DefaultInterpolation)}static toJSON(e){let t=e.constructor,n;if(t.toJSON!==this.toJSON)n=t.toJSON(e);else{n={name:e.name,times:At(e.times,Array),values:At(e.values,Array)};let t=e.getInterpolation();t!==e.DefaultInterpolation&&(n.interpolation=t),jt(e.settings)&&(n.settings={inTangents:At(e.settings.inTangents,Array),outTangents:At(e.settings.outTangents,Array)})}return n.type=e.ValueTypeName,n}InterpolantFactoryMethodDiscrete(e){return new Ft(this.times,this.values,this.getValueSize(),e)}InterpolantFactoryMethodLinear(e){return new Pt(this.times,this.values,this.getValueSize(),e)}InterpolantFactoryMethodSmooth(e){return new Nt(this.times,this.values,this.getValueSize(),e)}InterpolantFactoryMethodBezier(e){let t=new It(this.times,this.values,this.getValueSize(),e);return this.settings&&(t.inTangents=this.settings.inTangents,t.outTangents=this.settings.outTangents),t}setInterpolation(e){let t;switch(e){case y:t=this.InterpolantFactoryMethodDiscrete;break;case b:t=this.InterpolantFactoryMethodLinear;break;case x:t=this.InterpolantFactoryMethodSmooth;break;case S:t=this.InterpolantFactoryMethodBezier}if(t===void 0){let t=`unsupported interpolation for `+this.ValueTypeName+` keyframe track named `+this.name;if(this.createInterpolant===void 0){if(e!==this.DefaultInterpolation)this.setInterpolation(this.DefaultInterpolation);else throw Error(t)}return j(`KeyframeTrack:`,t),this}return this.createInterpolant=t,this}getInterpolation(){switch(this.createInterpolant){case this.InterpolantFactoryMethodDiscrete:return y;case this.InterpolantFactoryMethodLinear:return b;case this.InterpolantFactoryMethodSmooth:return x;case this.InterpolantFactoryMethodBezier:return S}}getValueSize(){return this.values.length/this.times.length}shift(e){if(e!==0){let t=this.times;for(let n=0,r=t.length;n!==r;++n)t[n]+=e}return this}scale(e){if(e!==1){let t=this.times;for(let n=0,r=t.length;n!==r;++n)t[n]*=e;jt(this.settings)&&(Bt(this.settings.inTangents,e),Bt(this.settings.outTangents,e))}return this}trim(e,t){let n=this.times,r=n.length,i=0,a=r-1;for(;i!==r&&n[i]<e;)++i;for(;a!==-1&&n[a]>t;)--a;if(++a,i!==0||a!==r){i>=a&&(a=Math.max(a,1),i=a-1);let e=this.getValueSize();this.times=n.slice(i,a),this.values=this.values.slice(i*e,a*e)}return this}validate(){let e=!0,t=this.getValueSize();t-Math.floor(t)!==0&&(M(`KeyframeTrack: Invalid value size in track.`,this),e=!1);let n=this.times,r=this.values,i=n.length;i===0&&(M(`KeyframeTrack: Track is empty.`,this),e=!1);let a=null;for(let t=0;t!==i;t++){let r=n[t];if(typeof r==`number`&&isNaN(r)){M(`KeyframeTrack: Time is not a valid number.`,this,t,r),e=!1;break}if(a!==null&&a>r){M(`KeyframeTrack: Out of order keys.`,this,t,r,a),e=!1;break}a=r}if(r!==void 0&&ee(r))for(let t=0,n=r.length;t!==n;++t){let n=r[t];if(isNaN(n)){M(`KeyframeTrack: Value is not a valid number.`,this,t,n),e=!1;break}}return e}optimize(){let e=this.times.slice(),t=this.values.slice(),n=this.getValueSize(),r=this.getInterpolation()===x,i=e.length-1,a=1;for(let o=1;o<i;++o){let i=!1,s=e[o];if(s!==e[o+1]&&(o!==1||s!==e[0])){if(r)i=!0;else{let e=o*n,r=e-n,a=e+n;for(let o=0;o!==n;++o){let n=t[e+o];if(n!==t[r+o]||n!==t[a+o]){i=!0;break}}}}if(i){if(o!==a){e[a]=e[o];let r=o*n,i=a*n;for(let e=0;e!==n;++e)t[i+e]=t[r+e]}++a}}if(i>0){e[a]=e[i];for(let e=i*n,r=a*n,o=0;o!==n;++o)t[r+o]=t[e+o];++a}return a===e.length?(this.times=e,this.values=t):(this.times=e.slice(0,a),this.values=t.slice(0,a*n)),this}clone(){let e=this.times.slice(),t=this.values.slice(),n=this.constructor,r=new n(this.name,e,t);return r.createInterpolant=this.createInterpolant,jt(this.settings)&&(r.settings={inTangents:this.settings.inTangents.slice(),outTangents:this.settings.outTangents.slice()}),r}};function Bt(e,t){for(let n=0,r=e.length;n!==r;n+=2)e[n]*=t}H.prototype.ValueTypeName=``,H.prototype.TimeBufferType=Float32Array,H.prototype.ValueBufferType=Float32Array,H.prototype.DefaultInterpolation=b;var Vt=class extends H{constructor(e,t,n){super(e,t,n)}};Vt.prototype.ValueTypeName=`bool`,Vt.prototype.ValueBufferType=Array,Vt.prototype.DefaultInterpolation=y,Vt.prototype.InterpolantFactoryMethodLinear=void 0,Vt.prototype.InterpolantFactoryMethodSmooth=void 0;var Ht=class extends H{constructor(e,t,n,r){super(e,t,n,r)}};Ht.prototype.ValueTypeName=`color`;var Ut=class extends H{constructor(e,t,n,r){super(e,t,n,r)}};Ut.prototype.ValueTypeName=`number`;var Wt=class extends Mt{constructor(e,t,n,r){super(e,t,n,r)}interpolate_(e,t,n,r){let i=this.resultBuffer,a=this.sampleValues,o=this.valueSize,s=(n-t)/(r-t),c=e*o;for(let e=c+o;c!==e;c+=4)ue.slerpFlat(i,0,a,c-o,a,c,s);return i}},Gt=class extends H{constructor(e,t,n,r){super(e,t,n,r)}InterpolantFactoryMethodLinear(e){return new Wt(this.times,this.values,this.getValueSize(),e)}};Gt.prototype.ValueTypeName=`quaternion`,Gt.prototype.InterpolantFactoryMethodSmooth=void 0;var Kt=class extends H{constructor(e,t,n){super(e,t,n)}};Kt.prototype.ValueTypeName=`string`,Kt.prototype.ValueBufferType=Array,Kt.prototype.DefaultInterpolation=y,Kt.prototype.InterpolantFactoryMethodLinear=void 0,Kt.prototype.InterpolantFactoryMethodSmooth=void 0;var qt=class extends H{constructor(e,t,n,r){super(e,t,n,r)}};qt.prototype.ValueTypeName=`vector`;var Jt=`\\[\\]\\.:\\/`,Yt=RegExp(`[\\[\\]\\.:\\/]`,`g`),Xt=`[^\\[\\]\\.:\\/]`,Zt=`[^`+Jt.replace(`\\.`,``)+`]`,Qt=`((?:WC+[\\/:])*)`.replace(`WC`,Xt),$t=`(WCOD+)?`.replace(`WCOD`,Zt),en=`(?:\\.(WC+)(?:\\[(.+)\\])?)?`.replace(`WC`,Xt),tn=`\\.(WC+)(?:\\[(.+)\\])?`.replace(`WC`,Xt),nn=RegExp(`^`+Qt+$t+en+tn+`$`),rn=[`material`,`materials`,`bones`,`map`],an=class{constructor(e,t,n){let r=n||U.parseTrackName(t);this._targetGroup=e,this._bindings=e.subscribe_(t,r)}getValue(e,t){this.bind();let n=this._targetGroup.nCachedObjects_,r=this._bindings[n];r!==void 0&&r.getValue(e,t)}setValue(e,t){let n=this._bindings;for(let r=this._targetGroup.nCachedObjects_,i=n.length;r!==i;++r)n[r].setValue(e,t)}bind(){let e=this._bindings;for(let t=this._targetGroup.nCachedObjects_,n=e.length;t!==n;++t)e[t].bind()}unbind(){let e=this._bindings;for(let t=this._targetGroup.nCachedObjects_,n=e.length;t!==n;++t)e[t].unbind()}},U=class e{constructor(t,n,r){this.path=n,this.parsedPath=r||e.parseTrackName(n),this.node=e.findNode(t,this.parsedPath.nodeName),this.rootNode=t,this.getValue=this._getValue_unbound,this.setValue=this._setValue_unbound}static create(t,n,r){return t&&t.isAnimationObjectGroup?new e.Composite(t,n,r):new e(t,n,r)}static sanitizeNodeName(e){return e.replace(/\s/g,`_`).replace(Yt,``)}static parseTrackName(e){let t=nn.exec(e);if(t===null)throw Error(`THREE.PropertyBinding: Cannot parse trackName: `+e);let n={nodeName:t[2],objectName:t[3],objectIndex:t[4],propertyName:t[5],propertyIndex:t[6]},r=n.nodeName&&n.nodeName.lastIndexOf(`.`);if(r!==void 0&&r!==-1){let e=n.nodeName.substring(r+1);rn.indexOf(e)!==-1&&(n.nodeName=n.nodeName.substring(0,r),n.objectName=e)}if(n.propertyName===null||n.propertyName.length===0)throw Error(`THREE.PropertyBinding: can not parse propertyName from trackName: `+e);return n}static findNode(e,t){if(t===void 0||t===``||t===`.`||t===-1||t===e.name||t===e.uuid)return e;if(e.skeleton){let n=e.skeleton.getBoneByName(t);if(n!==void 0)return n}if(e.children){let n=function(e){for(let r=0;r<e.length;r++){let i=e[r];if(i.name===t||i.uuid===t)return i;let a=n(i.children);if(a)return a}return null},r=n(e.children);if(r)return r}return null}_getValue_unavailable(){}_setValue_unavailable(){}_getValue_direct(e,t){e[t]=this.targetObject[this.propertyName]}_getValue_array(e,t){let n=this.resolvedProperty;for(let r=0,i=n.length;r!==i;++r)e[t++]=n[r]}_getValue_arrayElement(e,t){e[t]=this.resolvedProperty[this.propertyIndex]}_getValue_toArray(e,t){this.resolvedProperty.toArray(e,t)}_setValue_direct(e,t){this.targetObject[this.propertyName]=e[t]}_setValue_direct_setNeedsUpdate(e,t){this.targetObject[this.propertyName]=e[t],this.targetObject.needsUpdate=!0}_setValue_direct_setMatrixWorldNeedsUpdate(e,t){this.targetObject[this.propertyName]=e[t],this.targetObject.matrixWorldNeedsUpdate=!0}_setValue_array(e,t){let n=this.resolvedProperty;for(let r=0,i=n.length;r!==i;++r)n[r]=e[t++]}_setValue_array_setNeedsUpdate(e,t){let n=this.resolvedProperty;for(let r=0,i=n.length;r!==i;++r)n[r]=e[t++];this.targetObject.needsUpdate=!0}_setValue_array_setMatrixWorldNeedsUpdate(e,t){let n=this.resolvedProperty;for(let r=0,i=n.length;r!==i;++r)n[r]=e[t++];this.targetObject.matrixWorldNeedsUpdate=!0}_setValue_arrayElement(e,t){this.resolvedProperty[this.propertyIndex]=e[t]}_setValue_arrayElement_setNeedsUpdate(e,t){this.resolvedProperty[this.propertyIndex]=e[t],this.targetObject.needsUpdate=!0}_setValue_arrayElement_setMatrixWorldNeedsUpdate(e,t){this.resolvedProperty[this.propertyIndex]=e[t],this.targetObject.matrixWorldNeedsUpdate=!0}_setValue_fromArray(e,t){this.resolvedProperty.fromArray(e,t)}_setValue_fromArray_setNeedsUpdate(e,t){this.resolvedProperty.fromArray(e,t),this.targetObject.needsUpdate=!0}_setValue_fromArray_setMatrixWorldNeedsUpdate(e,t){this.resolvedProperty.fromArray(e,t),this.targetObject.matrixWorldNeedsUpdate=!0}_getValue_unbound(e,t){this.bind(),this.getValue(e,t)}_setValue_unbound(e,t){this.bind(),this.setValue(e,t)}bind(){let t=this.node,n=this.parsedPath,r=n.objectName,i=n.propertyName,a=n.propertyIndex;if(t||(t=e.findNode(this.rootNode,n.nodeName),this.node=t),this.getValue=this._getValue_unavailable,this.setValue=this._setValue_unavailable,!t){j(`PropertyBinding: No target node found for track: `+this.path+`.`);return}if(r){let e=n.objectIndex;switch(r){case`materials`:if(!t.material){M(`PropertyBinding: Can not bind to material as node does not have a material.`,this);return}if(!t.material.materials){M(`PropertyBinding: Can not bind to material.materials as node.material does not have a materials array.`,this);return}t=t.material.materials;break;case`bones`:if(!t.skeleton){M(`PropertyBinding: Can not bind to bones as node does not have a skeleton.`,this);return}t=t.skeleton.bones;for(let n=0;n<t.length;n++)if(t[n].name===e){e=n;break}break;case`map`:if(`map`in t){t=t.map;break}if(!t.material){M(`PropertyBinding: Can not bind to material as node does not have a material.`,this);return}if(!t.material.map){M(`PropertyBinding: Can not bind to material.map as node.material does not have a map.`,this);return}t=t.material.map;break;default:if(t[r]===void 0){M(`PropertyBinding: Can not bind to objectName of node undefined.`,this);return}t=t[r]}if(e!==void 0){if(t[e]===void 0){M(`PropertyBinding: Trying to bind to objectIndex of objectName, but is undefined.`,this,t);return}t=t[e]}}let o=t[i];if(o===void 0){let e=n.nodeName;M(`PropertyBinding: Trying to update property for track: `+e+`.`+i+` but it wasn't found.`,t);return}let s=this.Versioning.None;this.targetObject=t,t.isMaterial===!0?s=this.Versioning.NeedsUpdate:t.isObject3D===!0&&(s=this.Versioning.MatrixWorldNeedsUpdate);let c=this.BindingType.Direct;if(a!==void 0){if(i===`morphTargetInfluences`){if(!t.geometry){M(`PropertyBinding: Can not bind to morphTargetInfluences because node does not have a geometry.`,this);return}if(!t.geometry.morphAttributes){M(`PropertyBinding: Can not bind to morphTargetInfluences because node does not have a geometry.morphAttributes.`,this);return}t.morphTargetDictionary[a]!==void 0&&(a=t.morphTargetDictionary[a])}c=this.BindingType.ArrayElement,this.resolvedProperty=o,this.propertyIndex=a}else o.fromArray!==void 0&&o.toArray!==void 0?(c=this.BindingType.HasFromToArray,this.resolvedProperty=o):Array.isArray(o)?(c=this.BindingType.EntireArray,this.resolvedProperty=o):this.propertyName=i;this.getValue=this.GetterByBindingType[c],this.setValue=this.SetterByBindingTypeAndVersioning[c][s]}unbind(){this.node=null,this.getValue=this._getValue_unbound,this.setValue=this._setValue_unbound}};U.Composite=an,U.prototype.BindingType={Direct:0,EntireArray:1,ArrayElement:2,HasFromToArray:3},U.prototype.Versioning={None:0,NeedsUpdate:1,MatrixWorldNeedsUpdate:2},U.prototype.GetterByBindingType=[U.prototype._getValue_direct,U.prototype._getValue_array,U.prototype._getValue_arrayElement,U.prototype._getValue_toArray],U.prototype.SetterByBindingTypeAndVersioning=[[U.prototype._setValue_direct,U.prototype._setValue_direct_setNeedsUpdate,U.prototype._setValue_direct_setMatrixWorldNeedsUpdate],[U.prototype._setValue_array,U.prototype._setValue_array_setNeedsUpdate,U.prototype._setValue_array_setMatrixWorldNeedsUpdate],[U.prototype._setValue_arrayElement,U.prototype._setValue_arrayElement_setNeedsUpdate,U.prototype._setValue_arrayElement_setMatrixWorldNeedsUpdate],[U.prototype._setValue_fromArray,U.prototype._setValue_fromArray_setNeedsUpdate,U.prototype._setValue_fromArray_setMatrixWorldNeedsUpdate]],class e{static{e.prototype.isMatrix2=!0}constructor(e,t,n,r){this.elements=[1,0,0,1],e!==void 0&&this.set(e,t,n,r)}identity(){return this.set(1,0,0,1),this}fromArray(e,t=0){for(let n=0;n<4;n++)this.elements[n]=e[n+t];return this}set(e,t,n,r){let i=this.elements;return i[0]=e,i[2]=t,i[1]=n,i[3]=r,this}},typeof __THREE_DEVTOOLS__<`u`&&__THREE_DEVTOOLS__.dispatchEvent(new CustomEvent(`register`,{detail:{revision:`186`}})),typeof window<`u`&&(window.__THREE__?j(`WARNING: Multiple instances of Three.js being imported.`):window.__THREE__=`186`);var on=new WeakSet,sn=class{constructor(e){this.buffer=e,this.ready=on.has(e),this.offset=0,this.view=new DataView(e),this.scratch=new ArrayBuffer(0)}uint(){let e=this.view.getUint32(this.offset,!0);return this.offset+=4,e}take(e,t){let n=new e(this.buffer,this.offset,t);return this.offset+=n.byteLength+3&-4,n}tape(e,t,n){let r=t*n,i=this.take(e,r);if(this.ready)return i;let a=new Uint8Array(this.buffer,i.byteOffset,i.byteLength);this.scratch.byteLength<a.length&&(this.scratch=new ArrayBuffer(2**Math.ceil(Math.log2(a.length))));let o=new e(this.scratch,0,r),s=0;for(let t=0;t<n;++t){let i=0;for(let c=t;c<r;c+=n,++s){let t=a[s];e.BYTES_PER_ELEMENT>=2&&(t|=a[r+s]<<8),e.BYTES_PER_ELEMENT===4&&(t|=a[2*r+s]<<16|a[3*r+s]<<24),i=i+t|0,o[c]=i}}return i.set(o),i}};function cn(e){let t=[];for(let n=e.uint();n;n=e.uint()){let r=e.uint(),i=new Float64Array(r);for(let t=0;t<r;++t)i[t]=e.view.getFloat64(e.offset,!0),e.offset+=8;t.push({omega:i,basis:new Float64Array(2*r),ids:e.take(Uint32Array,n),centre:e.take(Float32Array,12*n),step:e.take(Float32Array,12*n),q:e.take(Int16Array,12*n*2*r)})}return t}function ln(e){let t=e.uint(),n=[],r=[];for(let i=0;i<t;++i){let t=e.uint(),i=e.uint();if(i!==t){r.push(t*12,i*12);continue}let a=e.uint(),o=e.uint(),s=e.uint(),c=e.uint(),l=e.take(Float32Array,1)[0],u=o===s?null:e.tape(Uint16Array,o,1);n.push({offset:12*t,start:a,last:o-1,lookup:u,step:l,width:c,rot:e.tape(Int16Array,s,c),xyz:e.tape(Int32Array,s,3)})}return{poses:n,copies:r}}function un(e){let t=new Map;for(let n=e.uint();n!==4294967295;n=e.uint()){let r=e.uint(),i=e.uint(),a=e.take(i<=65536?Uint16Array:Uint32Array,i);if(n!==r){t.set(n,{...t.get(r),order:a});continue}let o=e.uint(),s=e.uint(),c=e.uint(),l=o===c?null:e.take(Uint16Array,o),u=e.uint(),d=3*i,f=e.take(Float32Array,u?d:3),p=e.take(Float32Array,u?u*c:3),m=u?e.take(Int16Array,u*d):e.tape(Uint16Array,c,d),h=e.tape(Int8Array,c,d);t.set(n,{order:a,steps:o,period:s,lookup:l,rank:u,size:d,origin:f,scale:p,points:m,normals:h,weights:new Float64Array(u)})}return t}function dn(e,t,n,r){let{omega:i,basis:a,ids:o,centre:s,step:c,q:l}=e;for(let e=0;e<i.length;++e){let r=i[e]*(t+1),o=Math.sin(r),s=Math.cos(r);a[e]=n?o+n*(Math.sin(r+i[e])-o):o,a[i.length+e]=n?s+n*(Math.cos(r+i[e])-s):s}let u=0;for(let e=0;e<o.length;++e){let t=o[e]*12;for(let e=0;e<12;++e,++u){let n=0;if(c[u]>11e-15){let e=u*a.length;for(let t=0;t<a.length;t+=4)n+=l[e+t]*a[t]+l[e+t+1]*a[t+1]+l[e+t+2]*a[t+2]+l[e+t+3]*a[t+3]}r[t+e]=s[u]+c[u]*n}}}function fn(e,t,n,r,i){let a=e[t]*n,o=e[t+1]*n,s=e[t+2]*n,c=e[t+3]*n;r[i]=a*a+o*o-s*s-c*c,r[i+1]=2*(o*s-a*c),r[i+2]=2*(o*c+a*s),r[i+3]=2*(o*s+a*c),r[i+4]=a*a-o*o+s*s-c*c,r[i+5]=2*(s*c-a*o),r[i+6]=2*(o*c-a*s),r[i+7]=2*(s*c+a*o),r[i+8]=a*a-o*o-s*s+c*c}function pn(e,t,n,r){let{offset:i,start:a,last:o,lookup:s,step:c,width:l,rot:u,xyz:d}=e,f=Math.min(o,Math.max(0,t-a)),p=f|0,m=f-p,h=s?s[p]:p,g=m?s?s[p+1]:p+1:h;if(l===4){if(fn(u,4*h,c,n,i),h!==g){fn(u,4*g,c,r,0);for(let e=0;e<9;++e)n[i+e]+=m*(r[e]-n[i+e])}}else for(let e=0;e<9;++e){let t=u[9*h+e];n[i+e]=(t+m*(u[9*g+e]-t))*c}for(let e=0;e<3;++e){let t=d[3*h+e];n[i+e+9]=(t+m*(d[3*g+e]-t))/65536}}function mn(e,t,n,r){let{period:i,steps:a,lookup:o,rank:s,size:c,points:l,normals:u,order:d,origin:f,scale:p,weights:m}=e,h=t%i*a/i,g=h|0,_=(g+1)%a,v=h-g,y=o?o[g]:g,b=o?o[_]:_;for(let e=0;e<s;++e){let t=p[y*s+e];m[e]=t+v*(p[b*s+e]-t)}let x=c*y,S=c*b,C=(1-v)/127,w=v/127;if(s){for(let e=0,t=0,i=0;e<d.length;++e){let a=3*d[e];for(let e=0;e<3;++e,++t){let o=f[t];for(let e=0;e<s;++e)o+=l[i++]*m[e];n[a+e]=o,r[a+e]=C*u[x+t]+w*u[S+t]}}return}let T=f[0],E=f[1],D=f[2],O=p[0],k=p[1],A=p[2];for(let e=0,t=x,i=S;e<d.length;++e,t+=3,i+=3){let a=3*d[e],o=l[t],s=l[t+1],c=l[t+2];n[a]=T+O*(o+v*(l[i]-o)),n[a+1]=E+k*(s+v*(l[i+1]-s)),n[a+2]=D+A*(c+v*(l[i+2]-c)),r[a]=C*u[t]+w*u[i],r[a+1]=C*u[t+1]+w*u[i+1],r[a+2]=C*u[t+2]+w*u[i+2]}}function hn(e){let t=new sn(e);if(t.uint()!==827019860)throw Error(`Unsupported Blender animation data`);let n=t.uint(),r=new Uint8Array(n+1);for(let e=t.uint();e>0;--e)r[t.uint()-1]=1;let i=cn(t),{poses:a,copies:o}=ln(t),s=un(t);if(t.offset!==e.byteLength)throw Error(`Invalid Blender animation length`);t.scratch=null,on.add(e);let c=new Float64Array(9);function l(e){let t=Math.min(n-1,Math.max(0,e-1));return r[(t|0)+1]?t|0:t}function u(e,t){let n=l(e),r=n|0;for(let e of i)dn(e,r,n-r,t);for(let e of a)pn(e,n,t,c);for(let e=0;e<o.length;e+=2){let n=o[e],r=o[e+1];for(let e=0;e<12;++e)t[n+e]=t[r+e]}}function d(e,t,n,r){let i=s.get(t);i&&mn(i,l(e),n,r)}return{animate:u,deform:d,morphIds:new Set(s.keys())}}var gn=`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`,_n=new WeakMap;function vn(e,t){let n=_n.get(t);if(!n)return;let r=0;for(let{n:t,vertices:i}of e){let e=new Uint32Array(i.buffer,i.byteOffset,t*5);for(let t=3;t<e.length;t+=5)e[t]=n[r++]}_n.delete(t)}var yn;function bn(){if(!globalThis.WebAssembly)throw Error(`C++ 版本需要 WebAssembly`);if(!yn){let e=Uint8Array.from(atob(gn),e=>e.charCodeAt(0));yn=new WebAssembly.Module(e)}return new WebAssembly.Instance(yn,{}).exports}function xn(){let e=bn(),t=e.__heap_base.value;t+112>e.memory.buffer.byteLength&&e.memory.grow(1);let n=new Float32Array(e.memory.buffer,t,24),r=new Float32Array(e.memory.buffer,t+96,4);return(i,a,o)=>{n.set(i.subarray(0,24)),e.weather(t,a,t+96),i.set(n),o.set(r)}}function Sn(e,t){let n=bn(),{memory:r}=n,i=n.__heap_base.value;function a(e){let t=i;return i+=Math.ceil(e/16)*16,i>r.buffer.byteLength&&r.grow(Math.ceil((i-r.buffer.byteLength)/65536)),t}function o(e){let t=a(e.byteLength);return new Uint8Array(r.buffer,t,e.byteLength).set(new Uint8Array(e.buffer,e.byteOffset,e.byteLength)),t}let{raw:s,m:c,items:l}=e,u=o(s.material),d=o(s.rest),f=o(s.breeze),p=o(s.petal),m=a(128),h=a(c.byteLength);if(!_n.has(t)){let e=32768,i=a(e*20),o=new Uint8Array(r.buffer,i,e*20),c=new Uint32Array(l.reduce((e,t)=>e+t.n,0)),d=0;for(let{n:t,vertices:r,offset:a,extent:f}of l){let l=new Uint32Array(r.buffer,r.byteOffset,t*5);for(let e=3;e<l.length;e+=5)c[d++]=l[e];for(let c=0;c<t;c+=e){let l=Math.min(t-c,e),d=r.subarray(c*20,(c+l)*20);if(o.set(d),n.paint(i,l,u,s.material.length/4,...a,...f)!==0)throw Error(`水墨材质编号错误`);d.set(o.subarray(0,d.length))}}_n.set(t,c)}let g=new Float32Array(r.buffer,m,32),_=new Float32Array(r.buffer,h,c.length);return function(e,t){if(g.set(e),_.set(c),n.conduct(m,t,h,d,c.length/12,f,s.breeze.length/4,p)!==0)throw Error(`水墨版的林木数据不完整`);e.set(g),c.set(_)}}var Cn=new F(0,0,1),W=Math.sin,G=Math.cos,wn=(...e)=>new F(...e);function Tn(e,t){let n=[],r=0;for(;r<e.byteLength;){let[i,a,o,s,c,l,u,d]=new Uint32Array(e,r,8),[f,p,m,h,g,_]=new Float32Array(e,r+32,6),v=!!(a&1),y=!!(a&2);r+=56;let b=new Uint8Array(e,r,20*o),x=v?[new Float32Array(o*3),new Float32Array(o*3)]:[];r+=20*o;let S=[],C=r;for(let e of[s,c,l])S.push(e?{at:r-C,len:e}:S.at(-1)),r+=y?4*e:2*(e+e%2);let w=new Uint8Array(e,C,r-C),T=t[i];if(!T)continue;let E=[0,1,2].map(()=>new Int32Array(T.length));n.push({id:i,kind:u,tag:d,vertices:b,indices:w,long:y,n:o,ranges:S,ids:T,bins:E,sizes:[0,0,0],morph:v,arrays:x,x:f+h*.5,y:p+g*.5,z:m+_*.5,r:Math.hypot(h,g,_)*.5*(v?1.34:1),offset:[f,p,m],extent:[h/65535,g/65535,_/65535],stamp:0})}if(r!==e.byteLength)throw Error(`网格长度异常`);return n}function En(e,t,n){let{rest:r,breeze:i,breezeInt:a,petal:o,fields:s}=e;for(let e=0;e<i.length;e+=4){let o=a[e]*12,s=i[e+2],c=i[e+3],l=i[e+1],u=l*(.68*W(s+n*1.72)+.32*G(c+n*3.22)+.19*W(n*5+.8*s)),d=-.38*u+.1862*l*W(2.47*n+.37*c-s),f=W(d),p=G(d),m=W(u),h=G(u);for(let e=o;e<o+9;e+=3){let n=r[e+1]*f+r[e+2]*p;t[e]=r[e]*h+n*m,t[e+1]=r[e+1]*p-r[e+2]*f,t[e+2]=-r[e]*m+n*h}}for(let e=0;e<s[1];e++){let r=6+e*7,i=(s[0]+e)*12,a=o[r+2]+o[r+3]*n,c=a-Math.floor(a),l=o[r+4]+o[r+5]*n,u=n*1.3+o[r+1]*.255,d=Math.max(1e-5,o[r+6]*Math.min(1,32*Math.min(c,1-c))),f=W(l),p=W(f),m=W(u),h=G(f),g=G(l),_=G(u);t[i]=d*g*_,t[i+1]=d*g*m,t[i+2]=-d*f,t[i+3]=d*(_*f*p-h*m),t[i+4]=d*(m*f*p+h*_),t[i+5]=d*g*p,t[i+6]=d*(_*f*h+m*p),t[i+7]=d*(m*f*h-_*p),t[i+8]=d*g*h,t[i+9]=o[2]+o[r]+m+f*.119+c*1.42,t[i+10]=o[3]+o[r+1]+c*.89,t[i+11]=o[4]+(1-c)*o[5]}}var Dn=class{constructor(e){if(this.detail=1,this.raw=l(e.world),this.m=this.raw.rest.slice(),this.tracks=hn(e.tracks),this.items=Tn(e.geometry,this.raw.byMesh),e.style!==`ink`&&vn(this.items,e.geometry),this.conduct=e.style===`ink`?Sn(this,e.geometry):null,this.soles=new Float32Array(16),this.footprints=[],e.style===`ink`){this.raw.material=this.raw.material.slice();for(let e of this.items)if(e.tag&1){let t=new DataView(e.vertices.buffer,e.vertices.byteOffset).getUint16(6,!0);this.raw.material[4*t+2]=30,this.footprints.push(...e.ids)}}this.weather=new Float32Array(4),this.weatherAt=e.style===`rain`?xn():null,this.capacity=this.items.reduce((e,t)=>e+t.ids.length,0),this.rows=Math.ceil(this.capacity/512),this.mtx=new Float32Array(this.rows*512*12),this.waves=new Float32Array(40),this.shadowSize=2048}update(e,t,n){let{cam:r,cuts:i}=this.raw,a=Math.max(1,Math.min(5952,e*24+1)),o=Math.floor(a),s=(o-1)*32,c=o===5952||i.has(o+1)?0:a-o,l=r.slice(s,s+32);if(c)for(let e=0;e<32;e++)l[e]+=(r[s+32+e]-l[e])*c;this.tick=o+c,this.detail=n.detail??.85,this.time=a/24,this.v=l,this.tracks.animate(this.tick,this.m),this.conduct?this.conduct(l,this.time):En(this.raw,this.m,this.time),this.weatherAt&&this.weatherAt(l,this.tick/24,this.weather);for(let e=0;e<Math.min(4,this.footprints.length);e++){let t=this.footprints[e]*12+9;this.soles.set(this.m.subarray(t,t+3),4*e),this.soles[4*e+3]=Number(this.m[t+2]>-1)}let u=wn().fromArray(l,4).normalize(),d=wn().fromArray(l),f=d.clone().addScaledVector(u,l[7]),p=d.clone().sub(f),m=p.length()*n.zoom,h=Math.max(-1.51,Math.min(1.51,Math.asin(p.z/p.length())+n.pitch)),g=Math.atan2(p.y,p.x)+n.yaw;p.set(G(h)*G(g),G(h)*W(g),W(h));let _=wn().crossVectors(Cn,p).normalize(),v=wn().crossVectors(p,_);f.addScaledVector(_,n.x*l[7]).addScaledVector(v,n.y*l[7]),d.copy(f).addScaledVector(p,m),this.eye=d,this.aim=f,this.sun=wn().fromArray(l,16).normalize(),this.focus=m;let y=Math.max(.008,Math.min(.075,m*.027)),b=1720;this.depth=[y,b];let x=y*18/l[3]*Math.max(1,t/(this.weatherAt?2:16/9)),S=x/t,C=new L().makePerspective(-x,x,S,-S,y,b),w=new L().makeBasis(_,v,p).setPosition(d).invert();this.vp=C.multiply(w);let T=o>=2694&&o<2858;this.plane=T?.119:d.y>65?-.13:0,this.mirror=this.vp.clone().multiply(new L().makeScale(1,1,-1).setPosition(0,0,2*this.plane)),this.mirrorEye=d.clone(),this.mirrorEye.z=2*this.plane-d.z;let E=Math.max(2.2,Math.min(85,m*1.388+1.54)),D=f.clone().addScaledVector(this.sun,142),O=new L().lookAt(D,f,Cn).setPosition(D).invert(),k=E*2/this.shadowSize;for(let e of[12,13])O.elements[e]=Math.round(O.elements[e]/k)*k;this.light=new L().makeOrthographic(-E,E,E,-E,1,390).multiply(O),this.span=E,this.batches=0,this.faces=0,this.overWater=T||d.x>-70&&(d.y<46||d.y>=62&&d.y<112&&(d.y<103||f.y<104||d.x<-5)),this.overWater&&this.waterHits()}waterHits(){let{waves:e,raw:t}=this;e.fill(0);let n=t.impacts,r=0;for(let t=0;t<n.length&&r<32;t+=4){let i=(this.tick-n[t+3])/24;i<0||i>=1.65||(e[r++]=n[t],e[r++]=n[t+1]-(n[t+1]<50?.134*i:0),e[r++]=n[t+2],e[r++]=i)}for(let n=0;n<2;n++){let r=Math.max(0,Math.floor(this.tick)-1-n*5)*3;t.poles[r+2]<.01&&e.set([t.poles[r],t.poles[r+1],.58,.09+.19*n],32+n*4)}}gather(e,t=!1){let{m:n,mtx:r,eye:i,v:a}=this,o=e===1,s=e===2,c=o?this.light:s?this.mirror:this.vp,l=new kt().setFromProjectionMatrix(c).planes,u=[],d=0,f=this.detail<.74,p=(o?570:s?565:1380)*a[3]/36*this.detail,m=i.y<54&&i.x>-80,h=i.x<-80,g=o?this.span*2.1:s?68:140;for(let e of this.items){if(e.kind===2!==t)continue;let{ids:a,x:c,y:_,z:v,r:y,bins:b,sizes:x,kind:S}=e;if(!(o&&(S===3||S===19||y>86&&S===9))&&!(S===3&&h)&&!(S===9&&y>86&&(m&&_>90&&!s||!m&&_<0||h||s))&&!(h&&S===19)&&!(s&&S===18&&this.plane<=0)){x[0]=x[1]=x[2]=0;instance:for(let r=0;r<a.length;r++){let u=a[r]*12;if(n[u+11]<-200)continue;let d=n[u]*c+n[u+3]*_+n[u+6]*v+n[u+9],C=n[u+1]*c+n[u+4]*_+n[u+7]*v+n[u+10],w=n[u+2]*c+n[u+5]*_+n[u+8]*v+n[u+11],T=y*Math.sqrt(Math.max(n[u]**2+n[u+1]**2+n[u+2]**2,n[u+3]**2+n[u+4]**2+n[u+5]**2,n[u+6]**2+n[u+7]**2+n[u+8]**2));if(T<1e-4||s&&w+T<this.plane)continue;for(let e=0;e<6;e++){let t=l[e],n=t.normal;if(n.x*d+n.y*C+n.z*w+t.constant<-T)continue instance}if(!t&&(h&&d-T>-75||!h&&d+T<-80&&C>85&&C<148&&T<14||m&&C-T>64&&S!==19&&S!==3||!m&&C+T<38&&S!==19&&S!==3))continue;let E=Math.sqrt((d-i.x)**2+(C-i.y)**2+(w-i.z)**2),D=p*T/Math.max(.014,E);if(D<(o?1.45:s?1.14:.68))continue;let O=s&&!f&&(S===1||S===7)?105:g;if(E-T>O&&S!==3&&S!==19||s&&S===4&&E>35+T||S===19&&E>265+T||o&&S===4&&E>Math.min(13,this.focus+6)+T||S===18&&E>18+T||f&&S===4&&T<2&&E>25+3*T||e.kind===4&&T<1.5&&E>52+T*3)continue;let k=e.morph||S>=22||S===5||S===18,A=S===1&&y>2&&a.length>3,ee=D*(k?1.51:S===4?.73:A?.76:1),te=S===25||!!(e.tag&1)||S===10&&D>y*350,ne=o||s?ee>210?1:2:te||ee>243?0:ee>66?1:2;b[ne][x[ne]++]=u}if(x[0]+x[1]+x[2]!==0){e.morph&&e.stamp!==this.tick&&(this.tracks.deform(this.tick,e.id,e.arrays[0],e.arrays[1]),this.uploadShape(e),e.stamp=this.tick);for(let t=0;t<3;t++){let i=x[t];if(!i)continue;let a=e.ranges[t];u.push({o:e,count:i,first:d/12,range:a}),this.batches++,this.faces+=a.len/3*i;for(let e=0;e<i;e++){let i=b[t][e];for(let e=0;e<12;e++)r[d++]=n[i+e]}}}}}return{draws:u,matrix:c,cursor:d}}};function On(e,t,n,r=e.STATIC_DRAW){let i=e.createBuffer();return e.bindBuffer(t,i),e.bufferData(t,n,r),i}function kn(e,t){let n=(t,n,r,i,a,o)=>{e.enableVertexAttribArray(t),e.vertexAttribPointer(t,n,r,i,a,o)};for(let r of t){let{vertices:t,indices:i,n:a,morph:o}=r,s=e.createVertexArray();e.bindVertexArray(s),On(e,e.ARRAY_BUFFER,t),n(0,4,e.UNSIGNED_SHORT,!1,20,0),n(1,4,e.BYTE,!0,20,8),n(2,4,e.UNSIGNED_BYTE,!0,20,12),n(3,2,e.HALF_FLOAT,!1,20,16);let c=[];if(o)for(let t=0;t<2;t++)c.push(On(e,e.ARRAY_BUFFER,12*a,e.DYNAMIC_DRAW)),n(4+t,3,e.FLOAT,!1,12,0);On(e,e.ELEMENT_ARRAY_BUFFER,i),r.buffers=c,r.type=r.long?e.UNSIGNED_INT:e.UNSIGNED_SHORT,r.vao=s,r.indices=r.vertices=null}e.bindVertexArray(null)}var An=class extends Dn{constructor(e,t){super(t),this.gl=e,kn(e,this.items),this.table=e.createTexture(),e.bindTexture(e.TEXTURE_2D,this.table),e.texStorage2D(e.TEXTURE_2D,1,e.RGBA32F,1536,this.rows),e.texParameteri(e.TEXTURE_2D,e.TEXTURE_MIN_FILTER,e.NEAREST),e.texParameteri(e.TEXTURE_2D,e.TEXTURE_MAG_FILTER,e.NEAREST),this.material=e.createTexture(),e.bindTexture(e.TEXTURE_2D,this.material),e.texImage2D(e.TEXTURE_2D,0,e.RGBA32F,this.raw.material.length/4,1,0,e.RGBA,e.FLOAT,this.raw.material),e.texParameteri(e.TEXTURE_2D,e.TEXTURE_MIN_FILTER,e.NEAREST),e.texParameteri(e.TEXTURE_2D,e.TEXTURE_MAG_FILTER,e.NEAREST)}uploadShape(e){let{gl:t}=this;for(let n=0;n<2;n++)t.bindBuffer(t.ARRAY_BUFFER,e.buffers[n]),t.bufferSubData(t.ARRAY_BUFFER,0,e.arrays[n])}draw(e,t,n=!1){let{gl:r,mtx:i}=this,{draws:a,matrix:o,cursor:s}=this.gather(t,n);if(s){r.activeTexture(r.TEXTURE1),r.bindTexture(r.TEXTURE_2D,this.table),r.texSubImage2D(r.TEXTURE_2D,0,0,0,1536,Math.ceil(s/6144),r.RGBA,r.FLOAT,i),r.uniformMatrix4fv(e.vp,!1,o.elements);for(let{o:t,count:n,first:i,range:o}of a)r.bindVertexArray(t.vao),r.uniform4f(e.origin,...t.offset,i),r.uniform4f(e.stepSize,...t.extent,+t.morph),r.drawElementsInstanced(r.TRIANGLES,o.len,t.type,o.at,n);r.bindVertexArray(null)}}},jn=`layout(location=0) in vec4 coord;
layout(location=1) in vec4 nrm;
layout(location=2) in vec4 tint;
layout(location=3) in vec2 rawUV;
layout(location=4) in vec3 moved;
layout(location=5) in vec3 flex;
uniform vec4 origin,stepSize;
uniform highp sampler2D matrices,materials;
uniform mat4 vp;
out vec3 P,N,albedo,local;
out vec2 uv;
out vec4 layer;
void main(){
  int id=int(origin.w)+gl_InstanceID;
  ivec2 k=ivec2(3*(id%512),id/512);
  vec4 a=texelFetch(matrices,k,0);
  vec4 b=texelFetch(matrices,k+ivec2(1,0),0);
  vec4 c=texelFetch(matrices,k+ivec2(2,0),0);
  mat3 m=mat3(a.xyz,vec3(a.w,b.xy),vec3(b.zw,c.x));
  local=stepSize.w>.5?moved:origin.xyz+stepSize.xyz*coord.xyz;
  vec3 normal=stepSize.w>.5?flex:nrm.xyz;
  P=m*local+c.yzw;
  N=m*(normal/max(vec3(1.e-18),vec3(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2]))));
  layer=texelFetch(materials,ivec2(int(coord.w),0),0);
  albedo=tint.rgb*tint.rgb;
  uv=rawUV;
  gl_Position=vp*vec4(P,1.);
}
`,Mn=`// Both live back-ends use the same metre-scale wake and gravity waves.
// Return slope in xy and the coverage of small bubbles in z.
fn wavelet(at: vec2f, dir: vec2f, k: f32, gain: f32) -> vec2f {
    return dir*gain*cos(dot(at,dir)*k-sqrt(9.81*k+.000072*k*k*k)*u.eye.w);
}

fn currentAt(pos: vec3f, craft: vec4f) -> vec3f {
    let t: f32 = u.eye.w;
    let cur: vec2f = pos.xy+vec2f(.032,.09)*t;
    let eddy: vec2f = cur*vec2f(.66,.8)+vec2f(-.068,.054)*t;
    let shift: vec2f = vec2f(noise2(eddy+vec2f(4.36)),noise2(eddy.yx-vec2f(2.71)))-vec2f(.5);
    var q: vec2f = cur+.067*vec2f(noise2(cur*.87+vec2f(.12*t)),noise2(cur*.81-vec2f(.06*t)));
    let stream: bool = pos.y<55.;
    var crossed: f32 = 0.;
    if(stream){
        let cell: vec2f = cur*.291+vec2f(-.028,.017)*t;
        let curl: vec2f = vec2f(noise2(cell+vec2f(1.54)),noise2(cell.yx+vec2f(17.16)))-vec2f(.5);
        q+=.541*curl+.274*shift;
        crossed=.223+.777*smoothstep(.237,.769,noise2(cur*.394+2.97*curl+.47*shift));
    }
    var s: vec2f = wavelet(q,vec2f(.77,-.638),6.4,.013)+wavelet(q,vec2f(-.92,-.392),9.67,.011)
            +wavelet(q+.178*shift,vec2f(.162,-.987),18.22,.015-.013*crossed)
            +wavelet(q,vec2f(-.37,.929),30.3,.014)+wavelet(q,vec2f(.934,.36),42.13,.0082)
            +wavelet(q,vec2f(-.588,-.809),69.42,.0082);
    if(stream){
        s+=wavelet(q-.25*shift,vec2f(-.578,-.816),15.27,.0117*crossed);
    }else{s*=.51;}
    s*=.4+.81*noise2(cur*.89+vec2f(t*.092,0.));
    if(pos.z< -.101){s*=.68;}
    if(QICHUN){s*=.72;}
    var foam: f32 = 0.;
    if(stream && craft.z> -4.){
        let r: vec2f = pos.xy-craft.xy;
        let axis: vec2f = vec2f(cos(craft.w),sin(craft.w));
        let back: vec2f = vec2f(axis.y,-axis.x);
        let x: f32 = abs(dot(r,axis));
        let aft: f32 = dot(r,back);
        if(x<4. && aft> -4. && aft<10.){
            let warp: f32 = (noise2(pos.xy*1.45+vec2f(.08,.03)*t)-.5)*.065*smoothstep(0.,3.,aft);
            let a: f32 = x-.62-.339*(aft+1.7)+warp;
            let b: f32 = x-.42-.241*(aft-1.87)-.84*warp;
            let train: f32 = .115*cos(21.*a-.54*sin(t*2.14))*exp(-2.22*abs(a)-.18*abs(aft))*(1.-smoothstep(1.3,3.8,-aft))
                        +.143*cos(28.*b+.49*sin(t*1.32))*exp(-2.2*abs(b)-.215*abs(2.-aft))*smoothstep(1.,2.5,aft);
            var wake: vec2f = vec2f(sign(dot(r,axis)),.29)*train;
            wake+=.085*vec2f(noise2(pos.xy*18.+vec2f(.53*t))-.5,sin(8.*x-15.*aft-6.*t))
                 *(1.-smoothstep(0.,1.03,x))*exp(-.62*abs(aft-2.42));
            s+=(axis*wake.x-back*wake.y)*(1.-smoothstep(7.5,10.,aft));
            let w: f32 = x-.23*aft-.075;
            let f: f32 = exp(-sq(w/(.052+.049*max(0.,aft)))-.38*abs(aft-2.));
            foam+=smoothstep(.4,2.,aft)*f*smoothstep(.29,.93,noise2(r*46.6-vec2f(t)))*.74;
            // Cast.hull uses this exact section. Follow its bob and roll.
            if(abs(aft)<2.32 && x<.839 && !QICHUN){
                let j: f32 = abs(aft)/2.6;
                let lo: f32 = -.23+.458*pow(j,3.15);
                let hi: f32 = .349+.276*pow(j,2.35);
                let depth: f32 = pos.z-craft.z+.011*aft*sin(t*1.87)+.027*dot(r,axis)*sin(t*2.3)-lo;
                let width: f32 = (.705-.527*pow(j,2.63))*(.66+.34*sqrt(sat(depth/(hi-lo))));
                let wet: f32 = exp(-sq((x-width-.022)/.044))*smoothstep(-.011,.053,depth);
                let bubbles: f32 = noise2(pos.xy*69.+t*vec2f(-1.87,1.08));
                let head: f32 = smoothstep(.21,1.938,-aft);
                foam+=wet*(.128+.208*head)*smoothstep(.44,.82,bubbles);
                s+=wet*(.064+.176*bubbles)*(-axis*sign(dot(r,axis))+back*head*.51);
            }
        }
    }
    return vec3f(s,foam);
}

// 听雨 · the same optical controls drive WebGPU and WebGL.
// Weather stores rainfall, residual wetness, warm backlight and shelter.
fn stormSky(d: vec3f) -> vec3f {
    let wet: f32 = u.weather.x;
    let amber: f32 = u.weather.z;
    let az: f32 = sat(dot(d,u.sun.xyz));
    let h: f32 = sat(d.z);
    let q: vec2f = d.xy*((.813+.717*h)/max(.066,h+.012))+u.eye.w*vec2f(.0116,-.0042);
    let a: f32 = fbm(q*1.592+vec2f(.32*fbm(q*.981)));
    let b: f32 = fbm(q*3.218+vec2f(2.*a)+vec2f(.013,-.006)*u.eye.w);
    let layer: f32 = smoothstep(.28,.823,.58*a+.42*b);
    let grey: vec3f = mix(vec3f(.233,.353,.458),vec3f(.582,.749,.787),exp(-h*3.71));
    let pearl: vec3f = mix(vec3f(.119,.287,.491),vec3f(2.08,1.551,.869),exp(-h*5.19));
    let cloud: vec3f = mix(vec3f(.88,1.02,1.071),vec3f(2.19,1.765,1.267),amber);
    let field: vec3f = mix(mix(grey,pearl,amber),cloud,layer*(1.-wet*.37))*(1.-.37*wet);
    let shaft: f32 = .063*pow(az,3.)+.141*pow(az,27.)+.49*pow(az,156.);
    let disc: f32 = 5.8*pow(az,1806.)+15.*smoothstep(.99975,.999974,az);
    return field*u.light.w*1.42+(shaft+disc)*u.sun.w*u.light.rgb*(1.-.815*layer)*(1.-.877*wet);
}

fn rainAir(c: vec3f, p: vec3f, d: vec3f, dist: f32) -> vec3f {
    let wet: f32 = u.weather.x;
    let az: f32 = sat(dot(d,u.sun.xyz));
    let ray: vec3f = p-d*dist*.55;
    let low: f32 = exp(-.171*max(0.,.5*ray.z+.5*p.z));
    var extinction: f32 = max(0.,dist-.55)*(.00151+.0082*wet+.0027*low);
    if(dist>5.){
        let g: f32 = fbm(ray.xy*.057+vec2f(.036,-.023)*u.eye.w);
        extinction+=smoothstep(7.,85.,dist)*(.09+.31*low)*smoothstep(.34,.968,g)*(.38+.96*wet);
        if(u.eye.w>=218.64 && u.eye.w<224.438){
            extinction+=max(0.,dist-2.31)*(.023+.107*low)*smoothstep(218.64,223.79,u.eye.w)*(.311+g);
        }
    }
    if(u.eye.w>240.48){extinction*=1.-.248*smoothstep(240.48,243.82,u.eye.w);}
    if(u.weather.w>.8 && dist<17.){extinction*=.29;}
    let air: vec3f = mix(vec3f(.256,.457,.551),vec3f(.617,.737,.78),u.weather.z);
    let flare: vec3f = u.light.rgb*u.sun.w*(.021+.29*pow(az,4.3)+.23*pow(az,21.));
    return mix(c,air*u.light.w+flare,1.-exp(-extinction));
}

fn stormCoat(c: vec3f, p: vec3f, d: vec3f, n: vec3f, k: i32, vis: f32) -> vec3f {
    if(k==14 || k==15){return c*vec3f(1.321,1.09,.718);}
    let nv: f32 = sat(dot(n,-d));
    var absorb: f32 = .97;
    if(k==5){absorb=.079;}
    if(k==18 || k==27 || k==28){absorb=.36;}
    let damp: f32 = u.weather.y*absorb*(1.-.868*u.weather.w);
    let coat: f32 = damp*(.163+.837*smoothstep(-.39,.94,n.z))*(.32+.68*vis);
    let glint: f32 = pow(sat(dot(n,normalize(u.sun.xyz-d))),134.);
    let edge: f32 = 1.-nv;
    var rainColor: vec3f = c*(1.-damp*.235)+u.sun.w*u.light.rgb*(glint*coat*vis*.301);
    if(coat>.055 && reflect(d,n).z>.01){
        let tint: vec3f = mix(vec3f(.272,.531,.681),vec3f(.906,.713,.485),u.weather.z*.59);
        var sheen: f32 = .023+.92*sq(sq(edge))*edge;
        if(n.z>.721 && p.z<.98){
            let tex: vec2f = p.xy*3.7+n.xy*.61;
            sheen+=.091*smoothstep(.429,.741,noise2(tex)+.15*noise2(tex*5.67));
        }
        rainColor+=tint*u.light.w*coat*sheen;
    }
    if(k==5){rainColor+=vec3f(.136,.052,.023)*(.161+.52*u.weather.z+.24*u.weather.w)*pow(edge,2.74);}
    return rainColor;
}

// Stable arithmetic hashes, including on GPUs with reduced trig precision.
fn showersSeed(q: vec2f) -> vec3f {
    var r: vec3f = fract(q.xyx*vec3f(.1031,.11369,.13787));
    r+=vec3f(dot(r,r.yzx+vec3f(23.031)));
    return fract((r.xxy+r.yzz)*r.zyx);
}
fn showersRing(p: vec2f, rate: f32, drift: f32) -> vec2f {
    let q: vec2f = p*rate+vec2f(drift,3.1*drift);
    let cell: vec2f = floor(q);
    let a: vec3f = showersSeed(cell);
    let clock: f32 = u.eye.w*(1.37+.71*a.x)+a.y;
    let b: vec3f = showersSeed(cell+floor(clock)*vec2f(.471,1.38));
    if(b.z>u.weather.x){return vec2f(0.);}
    let phase: f32 = fract(clock);
    let v: vec2f = fract(q)-vec2f(.31)-.38*b.xy;
    let r: f32 = length(v);
    let front: f32 = r-.327*phase;
    let amp: f32 = smoothstep(0.,.061,phase)*(1.-smoothstep(.293,.946,phase))*(1.-smoothstep(.224,.308,r));
    return v/max(.007,r)*cos(front*133.)*exp(-sq(front*18.73))*amp*.077;
}
fn rainRipples(p: vec2f, dist: f32) -> vec2f {
    if(u.weather.x<.022 || dist>24.){return vec2f(0.);}
    return (showersRing(p,1.312,2.03)+showersRing(p,2.106,3.354))*(1.-smoothstep(7.,24.,dist));
}

// A sheared 3D lattice, in metres. Each layer is intersected by the
// actual viewing ray. The depth buffer terminates the rain at the boat,
// leaves, people or river. The shutter traces only a short part of a fall.
fn rainLayer(origin: vec2f, dir: vec2f, z: f32, extent: f32, lensData: vec4f, width: f32) -> f32 {
    if(abs(dir.y)<.087){return 0.;}
    let stepDir: f32 = sign(dir.y);
    let first: f32 = floor(origin.y*.86+.5*stepDir);
    let gate: f32 = lensData.x*.0005/max(1.,lensData.z);
    var total: f32 = 0.;
    for(var k: i32 = 0; k<10; k++){
        let layer: f32 = first+f32(k)*stepDir;
        let dist: f32 = (layer/.86-origin.y)/dir.y;
        if(dist>extent+.023 || dist>17.5){break;}
        if(dist<.19){continue;}
        let x: f32 = (origin.x+dist*dir.x)*3.14;
        let cell: vec2f = vec2f(floor(x),layer);
        let curve: vec3f = showersSeed(cell);
        let h: f32 = u.eye.z+z*dist+(5.62+2.13*curve.x)*u.eye.w+3.61*curve.y;
        let b: vec3f = showersSeed(cell+floor(h)*vec2f(1.712,.5491));
        if(b.z>.127+.693*u.weather.x){continue;}
        let across: f32 = (fract(x)-.128-.744*b.x)/3.14;
        let radius: f32 = .00118+.00121*curve.z;
        let blur: f32 = gate*abs(1.-dist/lensData.y)*.618;
        let w: f32 = radius+blur+25.1*dist/(lensData.x*width);
        if(abs(across)>w*2.11){continue;}
        let dv: f32 = fract(h)-.204-.574*b.y;
        let height: f32 = .047+.036*b.z+.62*blur;
        total+=exp(-sq(across/w)*1.77-sq(dv/height)*1.41)*(radius/w)*smoothstep(.16,.71,dist)*(1.-smoothstep(7.,17.5,dist));
    }
    return total*smoothstep(.087,.39,abs(dir.y));
}
fn showers(c: vec3f, ray: vec3f, extent: f32, lensData: vec4f, width: f32) -> vec3f {
    if(u.weather.x<.008 || extent<.214){return c;}
    let lean: vec2f = vec2f(.121,.033);
    let origin: vec2f = u.eye.xy+u.eye.z*lean;
    let dir: vec2f = ray.xy+ray.z*lean;
    let nearRain: f32 = rainLayer(origin,dir,ray.z,extent,lensData,width);
    let crossRain: f32 = rainLayer(origin.yx+vec2f(3.9,8.22),dir.yx,ray.z,extent,lensData,width);
    let backlit: f32 = pow(sat(dot(ray,u.sun.xyz)),7.);
    let bright: vec3f = vec3f(.622,.822,1.)*(.117+u.light.w*.819)+backlit*u.light.rgb*.59;
    return mix(c,bright,sat((nearRain+crossRain)*(.397+.64*u.weather.x)));
}
fn rainGrade(c: vec3f) -> vec3f {
    let luma: vec3f = vec3f(.2126,.7152,.0722);
    let y: f32 = dot(c,luma);
    let night: f32 = 1.-smoothstep(.085,.54,u.light.w);
    let gold: f32 = smoothstep(.169,1.14,y);
    let green: f32 = smoothstep(.02,.24,c.g-c.r)*smoothstep(.01,.118,c.g-c.b);
    let neutral: f32 = 1.-smoothstep(.03,.38,c.r-c.b);
    var tint: vec3f = mix(vec3f(.71,.948,1.149),vec3f(.914,1.001,1.021),smoothstep(.012,.192,y));
    tint=mix(tint,vec3f(1.206,1.021,.723),sat(gold*.61+u.weather.z*.63+.133*night));
    var rgb: vec3f = max(vec3f(0.),c*tint*mix(vec3f(1.),vec3f(.519,.887,1.071),u.weather.x*neutral*.35));
    rgb=mix(rgb,vec3f(dot(rgb,luma)),green*.316+.056*u.weather.x);
    let linearY: f32 = dot(rgb,luma);
    rgb=rgb*(1.65*rgb+vec3f(.039))/(rgb*(1.74*rgb+vec3f(.69))+vec3f(.132));
    rgb=mix(rgb,vec3f(dot(rgb,luma)),.075+.16*smoothstep(.35,2.75,linearY));
    rgb=mix(rgb,smoothstep(vec3f(0.),vec3f(1.),rgb),.18);
    rgb=pow(max(vec3f(0.),rgb),vec3f(.472));
    return rgb+vec3f(.018,.039,.049)*(vec3f(1.)-rgb);
}

// Palette and light functions shared by the WebGPU and WebGL fragment stages.
// The WebGL build maps typed signatures to GLSL. Avoid implicit vector splats.
// 墨渡. The C++ brush has already assigned pigments to individual vertices.
// Here every stroke is anchored to the lit 3D surface. The only screen-space
// layers are dry paper, depth-sensitive outlines and a soft brush bleed.
fn paperBase() -> vec3f {
    return vec3f(.971,.945,.857);
}
fn inkSky(d: vec3f) -> vec3f {
    let ray: vec2f = d.xy / max(.09,d.z+.18);
    let mist: f32 = fbm(ray*vec2f(.72,1.53)+vec2f(.009,-.0043)*u.eye.w);
    return paperBase()-vec3f(.177,.114,.039)*(.231+sat(d.z)*.23)*smoothstep(.11,.72,mist);
}
fn inkAir(color: vec3f, p: vec3f, dist: f32) -> vec3f {
    let nightFog: f32 = 1.-smoothstep(.14,4.67,u.sun.w);
    let swirl: vec2f = p.xy*.052+vec2f(.047,-.0081)*u.eye.w;
    let valley: f32 = smoothstep(.28,.69,fbm(swirl+vec2f(.003,.121)*p.z));
    let curl: f32 = (.56+1.03*valley)*exp(-.075*max(.0,p.z));
    let wet: f32 = .012+.00179*nightFog+.0043*curl;
    let wash: f32 = max(0.,dist-2.)*(.195+.733*smoothstep(4.,59.,dist))*wet;
    var air: f32 = 1.-exp(-wash);
    if(u.eye.w>218.64 && u.eye.w<224.438 && p.y<10.){
        air=1.-(1.-air)*exp(-(.04+.15*curl)*smoothstep(218.65,224.2,u.eye.w)*max(.0,dist-2.));
    }
    return mix(color,paperBase()+vec3f(-.021,-.011,.006)*valley,air);
}
fn inkSubject(alb: vec3f, pos: vec3f, n: vec3f, d: vec3f, layer: vec4f,
              lamps: vec3f, vis: f32, localPos: vec3f) -> vec3f {
    let k: i32 = i32(layer.z+.5);
    let day: f32 = smoothstep(.072,.56,u.light.w);
    let q: vec2f = localPos.xy+localPos.zz*vec2f(-.261,.664);
    let v: f32 = sat(-dot(n,d));
    let nd: f32 = dot(n,u.sun.xyz);
    let brush: f32 = fbm(q*vec2f(7.21,1.72)+vec2f(1.103,2.11)*localPos.z);
    let key: f32 = .36+.216*n.z+.51*nd*vis+.197*vis;
    let cut: f32 = sat(key+.12*(brush-.5));
    let value: f32 = .137*smoothstep(.221,.266,cut)+.17*smoothstep(.53,.624,cut)+.142*smoothstep(.771,.858,cut)+.551*cut;
    let dry: f32 = .28*brush+.72*noise2(q*vec2f(18.41,5.14)+vec2f(.923,.061)*brush);
    var c: vec3f = sqrt(max(vec3f(0.),alb));
    if(k==25){
        let y: f32 = dot(c,vec3f(.239,.666,.095));
        let dark: vec3f = mix(vec3f(.017,.027,.031),vec3f(.269,.132,.051),smoothstep(.085,.313,y));
        let spec: f32 = pow(sat(dot(n,normalize(vec3f(-.34,-.21,.86)-d))),65.);
        return mix(dark,paperBase()*1.43,max(spec,smoothstep(.307,.571,y)));
    }
    if(k==30){
        let cleft: f32 = 1.-smoothstep(.004,.011,abs(localPos.x));
        let horn: f32 = smoothstep(.004,.101,localPos.z)*(.36+.61*v)*(.74+.26*vis);
        return mix(vec3f(.066,.091,.091),vec3f(.437,.382,.297),horn)*(1.-.68*cleft);
    }
    if(k==19 || k==3) {
        let face: vec2f = pos.xy*vec2f(.132,.188)+pos.zz*vec2f(.0183,.094);
        let smoke: f32 = fbm(face);
        let ledge: f32 = fbm(face*vec2f(7.8,2.03)+vec2f(1.71*smoke));
        let stones: f32 = .154+.57*smoke+.298*ledge+.09*nd;
        if(k==3){return mix(vec3f(.121,.202,.229),paperBase(),sat(stones));}
        return mix(vec3f(.073,.165,.17),vec3f(.619,.714,.641),sat(.21*value+.71*smoke+.21*ledge-.163));
    }
    if(k==9 || k==7 || k==17){
        c=mix(c,vec3f(dot(c,vec3f(.237,.666,.097))),.392);
        c+=vec3f(.069,.095,.118)+vec3f(.093*brush);
    }
    var pigment: vec3f = mix(c*vec3f(.58,.661,.682),c*vec3f(1.14,1.11,1.022),value);
    var water: f32 = .058+.167*value;
    if(k==1 || k==4){
        if(c.x>1.1*c.y){
            pigment=c*(.884+.193*value);
            water=.078+.203*brush;
        }else{
            pigment=mix(pigment,pigment*vec3f(1.14,1.,.862),key*.57);
            water=.036+.242*dry;
        }
    }
    if(k==5){
        let facial: f32 = dot(c,vec3f(.33,.562,.108));
        let earth: vec3f = mix(c,vec3f(facial*1.08,facial,facial*.96),.413);
        pigment=mix(earth*vec3f(.967,.93,.901),earth*vec3f(1.149,1.14,1.096),value);
        water=.06+.16*value;
    }
    if(k==6 || k==10){water=.009+.074*value;}
    if(k==8 || k==17 || k==18 || k==16){
        pigment*=.951+.105*dry;
    }
    let rim: f32 = 1.-smoothstep(.01,.208,v+.027*brush);
    var color: vec3f = mix(pigment,paperBase(),water);
    var line: f32 = 1.;
    if(k==1 || k==4 || k==19){line=.238;}
    if(k==5){line=.659;}
    color=mix(color,vec3f(.046,.078,.094),line*rim*(.352+.28*dry));
    if(k==9 || k==16 || k==17 || k==7 || k==0 || k==4){
        let grey: f32 = dot(color,vec3f(.239,.666,.095));
        let brush2: f32 = noise2(q*vec2f(1.714,1.514)+vec2f(.113*brush,0.));
        var density: f32 = sat(1.31*grey-.109+.086*dry+.217*brush2-.143);
        if(k==9){density=sat(.073+1.074*density+.114*(brush2-.49));}
        if(k==16){density=sat(.091+1.092*density+.091*(brush2-.49));}
        if(k==7){density=sat(.961*density-.117);}
        var opacity: f32 = .757;
        if(k==4){density=sat(density+.059);opacity=.607;}
        if(k==0){opacity=.387;}
        let glaze: vec3f = mix(vec3f(.033,.061,.075),paperBase(),density);
        color=mix(color,glaze,opacity);
    }
    if(k==1 && c.x>1.1*c.y){
        color=mix(color,vec3f(.71,.118,.118),.335*smoothstep(.514,.78,brush));
    }
    if(pos.y>42. && pos.y<65. && abs(pos.x)<3.22){
        let gorge: f32 = smoothstep(42.,47.,pos.y)*(1.-smoothstep(58.,65.,pos.y));
        color=mix(color,vec3f(.023,.062,.08),gorge*(.52-.216*value+.12*(dry-.5)));
    }
    if(u.soles[0].w>0. && n.z>.42 && pos.z<.23 && pos.y>78. && pos.y<91.){
        var contact: f32 = 0.;
        for(var foot: i32 = 0; foot<4; foot++){
            let delta: vec3f = pos-u.soles[foot].xyz;
            if(abs(delta.x)>.35 || abs(delta.y)>.44){continue;}
            let scale: f32 = 1.+max(0.,-delta.z)*4.5;
            let r2: f32 = (sq(delta.x/.116)+sq((delta.y-.015)/.172))/sq(scale);
            let trace: f32 = smoothstep(-.105,-.005,delta.z)*(1.-smoothstep(.012,.065,delta.z));
            contact=max(contact,trace*(.74*exp(-1.07*r2)+.23*exp(-.31*r2)));
        }
        color=mix(color,vec3f(.056,.076,.071),contact*(.86+.125*brush));
    }
    let warm: f32 = sat(.8*lamps.r-.17*lamps.b);
    if(k==14 || k==15){return vec3f(1.,.738,.29);}
    if(k==20 || k==21 || k==22 || k==27){return mix(color,paperBase(),.771);}
    return mix(color,vec3f(1.23,.831,.359),(.083+.86*(1.-day))*warm);
}
fn inkWater(p: vec3f, n: vec3f, base: vec3f, mirror: vec3f, depth: f32, angle: f32, lit: f32, foam: f32) -> vec3f {
    let t: f32 = u.eye.w;
    let flow: vec2f = p.xy+vec2f(-.031,.109)*t;
    let bend: f32 = fbm(flow*.794+n.xy);
    let pen: f32 = noise2(vec2f(.51,16.22)*flow+vec2f(2.19,1.81)*bend+n.xy*12.);
    let jade: vec3f = mix(vec3f(.167,.441,.457),vec3f(.859,.917,.829),.263+.165*lit+.595*bend);
    let reflected: vec3f = mix(jade,mirror,.342+.367*sq(1.-angle));
    var color: vec3f = mix(reflected,base,.88*exp(-2.73*depth));
    color=mix(color,paperBase(),sat(.731*smoothstep(.847,.943,pen)+foam*1.6));
    return color-vec3f(.109,.093,.08)*(1.-smoothstep(.062,.168,pen));
}
// The alpha channel of an opaque colour pass stores local ink retention.
// Water, petals and grass take far softer lines than wood or a dark collar.
fn inkEdge(k: i32) -> f32 {
    if(k==1 || k==4 || k==19){return .372;}
    if(k==5){return .79;}
    return 1.;
}
fn inkPrint(color: vec3f, q: vec2f, occlusion: f32, seam: f32, span: f32, pen: f32, blur: f32) -> vec3f {
    let uv: vec2f = q*vec2f(.671,1.54);
    let dry: f32 = noise2(uv);
    let fibre: f32 = noise2(uv*vec2f(.113,1.31))+dry-.996;
    let mottle: f32 = fbm(.017*q);
    let soft: f32 = max(.61*(1.-pen),smoothstep(.38,3.48,blur));
    let mark: f32 = sat(.3*seam+.06*occlusion)*pen*(1.-.62*soft);
    let night: f32 = 1.-smoothstep(.077,.487,u.light.w);
    let wash: f32 = .428+.417*smoothstep(.28,.71,mottle)+.142*dry;
    var rgb: vec3f = mix(color,vec3f(.025,.057,.073),mark*wash*exp(-span*.026));
    let y: f32 = dot(rgb,vec3f(.239,.666,.095));
    rgb=mix(rgb,paperBase(),smoothstep(.22,.901,y)*(.079+.116*soft)*(.5+.5*dry));
    rgb*=1.-.229*(1.-smoothstep(.093,.348,y));
    rgb=mix(rgb,paperBase(),.063*smoothstep(.45,.58,y));
    let flame: f32 = smoothstep(.265,.571,rgb.r-rgb.b);
    let nocturne: vec3f = rgb*vec3f(.28,.384,.49)+vec3f(.012,.037,.097);
    rgb=mix(rgb,nocturne,night*(1.-.97*flame));
    rgb+=vec3f(.026*fibre+.032*(mottle-.51));
    return clamp(rgb,vec3f(.027),vec3f(1.));
}

fn studioSky(ray: vec3f) -> vec3f {
    if(RAIN){return stormSky(ray);}
    if(INK){return inkSky(ray);}
    let sunward: f32 = sat(dot(ray,u.sun.xyz));
    let h: f32 = sat(ray.z);
    let daylight: f32 = smoothstep(.072,.5,u.light.w);
    let t: f32 = u.eye.w;
    if(QICHUN){
        let a: vec3f = mix(vec3f(1.84,1.28,.69),vec3f(.32,1.04,1.51),smoothstep(.015,.49,h));
        let uv: vec2f = ray.xy/max(.09,h+.064)+vec2f(.005*t,.3);
        let cloud: f32 = smoothstep(.52,.846,fbm(uv*.67))*smoothstep(.09,.26,h);
        let skyTint: vec3f = mix(a,vec3f(2.24,2.07,1.81),cloud*.89);
        return skyTint*daylight*(.76+.19*u.light.w) + vec3f(.026,.053,.119)*(1.-daylight)
             +u.light.rgb*u.sun.w*(.27*pow(sunward,15.)+2.7*pow(sunward,428.));
    }
    let skyTint: vec3f = mix(vec3f(1.056,1.24,1.47),vec3f(.088,.236,.559),1.-exp(-4.4*h));
    let q: vec2f = ray.xy*2.31/max(.08,h+.018)+vec2f(.0152,-.0067)*t;
    let airFlow: vec2f = vec2f(fbm(q*.82-vec2f(3.3)),fbm(q*.74+vec2f(16.2)))-vec2f(.5);
    let detail: f32 = fbm(q*4.6-.73*airFlow+vec2f(-.003*t,7.3));
    let base: f32 = .84*fbm(q*1.05+airFlow*.92+vec2f(13.2))+.16*detail;
    let fog: f32 = sat(1.-u.sun.w*.23);
    let cover: f32 = smoothstep(.41,.752,base+fog*.122)*smoothstep(.025,.255,h);
    let white: vec3f = mix(vec3f(.92,1.36,2.31),vec3f(2.81,2.84,2.87),.38+.62*sunward);
    let tint: vec3f = mix(skyTint*(1.-.23*fog),white*(.68+.86*detail),cover*.89);
    return tint*u.light.w*(.73+.67*daylight)+u.light.rgb*u.sun.w*
        (.008+.035*pow(sunward,6.)+.32*pow(sunward,68.)+8.4*pow(sunward,1121.))*(1.-.71*cover);
}

fn springHaze(color: vec3f, p: vec3f, d: vec3f, dist: f32) -> vec3f {
    let rainy: f32 = sat(1.-u.sun.w*.217);
    var fog: f32 = max(0.,dist-3.)*(.0035+.007*rainy)*(.18+.82*smoothstep(11.,89.,dist));
    var air: vec3f = mix(vec3f(.389,.924,1.16),vec3f(1.34,1.15,.88),smoothstep(92.,479.,dist));
    air *= u.light.w*1.34;
    air += u.light.rgb*u.sun.w*(.018+.076*pow(sat(dot(d,u.sun.xyz)),3.));
    if(u.eye.w>218.64 && u.eye.w<224.438 && p.y<10.){
        let t: f32 = smoothstep(218.69,224.2,u.eye.w);
        fog += t*.101*max(0.,dist-1.2)*(.34+1.18*fbm((p.xy-.36*d.xy*dist)*.077+vec2f(-.113,.041)*u.eye.w));
    }
    return mix(air,color,exp(-fog));
}

fn springSubject(alb: vec3f, p: vec3f, n: vec3f, d: vec3f, layer: vec4f,
                 lamps: vec3f, vis: f32, localPos: vec3f) -> vec3f {
    let k: i32 = i32(layer.z+.5);
    let day: f32 = smoothstep(.04,.46,u.light.w);
    let nd: f32 = dot(n,u.sun.xyz);
    let nv: f32 = sat(-dot(n,d));
    var c: vec3f = max(vec3f(.0002),alb);
    if(k==3 || k==19){
        var teal: vec3f = vec3f(.054,.418,.483);
        if(k==19){teal=mix(vec3f(.042,.346,.322),c,.094);}
        return teal*(.78+.122*n.z+.171*nd+.072*sin(.19*p.z+.042*p.x))*u.light.w*1.43;
    }
    if(k==4){c*=.69+.29*smoothstep(.0,.32,localPos.z);}
    if(k==7){c*=.96+.09*noise2(localPos.xz*vec2f(16.,142.));}
    if(k==18 || k==26 || k==23 || k==24){
        c=pow(c,vec3f(.81))*1.11;
        if(k==18){c*=1.21;}
    }
    let sunlight: vec3f = u.light.rgb*u.sun.w;
    let edge: f32 = sq(1.-nv);
    var diff: f32 = sat((nd+.102)/1.102);
    if(k==1 || k==4){diff=.036+.805*sat(nd)+.118*sat(-nd);}
    var fill: vec3f = mix(vec3f(.35,.232,.198),vec3f(.98,1.133,1.31),.5+.5*n.z)*u.light.w;
    fill *= (.45+.39*vis);
    if(abs(p.x)<6.4 && p.y>39. && p.y<66. && p.z<9.){fill*=.32;}
    if(p.x< -90.){fill*=.61;}
    let key: vec3f = normalize(vec3f(-.68,-.51,.71));
    let face: f32 = sat(dot(n,normalize(vec3f(-.71,.49,.69))));
    var lights: vec3f = sunlight*(.263*vis*diff)+fill+lamps;
    if(k==5){
        lights+=u.light.w*vec3f(.91,.61,.483)*(.19+.31*sat(dot(n,key)));
        lights+=sunlight*.053*sat(-nd)*vis;
    }
    var result: vec3f = vec3f(1.16,.784,.393)*(.03+.263*sat(nd+.09)+.29*face)*day*edge;
    if(k==8 || k==17 || k==10 || k==18 || k==5 || k==26){
        let lift: f32 = pow(sat(dot(n,normalize(key-d))),33.);
        lights+=vec3f(.937,.95,1.07)*(.194*day*sat(dot(n,key)));
        result+=vec3f(1.,.86,.67)*(.055*lift+.27*face*edge)*day;
    }
    if(k==6 || k==25 || k==11 || k==12 || layer.x<.24){
        let r: vec3f = reflect(d,n);
        let spot: f32 = pow(sat(dot(n,normalize(vec3f(-.62,-.53,.46)-d))),137.);
        result+=min(vec3f(1.28),studioSky(r))*(.3+.7*smoothstep(-.1,.54,r.z))*(.028+.251*edge)*(1.-layer.x);
        result+=spot*vec3f(1.,.941,.799)*day*.65;
    }
    if(k==27 || k==22){return mix(vec3f(.15,.64,.83)*u.light.w,studioSky(reflect(d,n)),.31+.53*edge);}
    if(k==20 || k==21){
        let t: f32 = noise2(p.xz*vec2f(24.,31.)+vec2f(0.,9.*u.eye.w));
        return mix(vec3f(.037,.464,.591),vec3f(1.03,1.22,1.33),smoothstep(.17,.85,t))*(.5+.75*u.light.w);
    }
    var emission: f32 = max(0.,layer.y);
    if(k==14){emission*=.02+.91*(1.-smoothstep(.11,.56,u.light.w));}
    if(k==15){emission=(.89+.15*sin(23.*u.eye.w))*max(2.,emission);}
    return c*(lights+vec3f(emission))+result;
}

fn studioWater(p: vec3f, d: vec3f, n: vec3f, base: vec3f, mirror: vec3f, depth: f32,
               angle: f32, fresnel: f32, lit: f32, foam: f32) -> vec3f {
    let t: f32 = u.eye.w;
    if(INK){return inkWater(p,n,base,mirror,depth,angle,lit,foam);}
    let river: bool = p.y<55.;
    let shine: f32 = pow(sat(dot(reflect(d,n),u.sun.xyz)),1560.);
    let direct: vec3f = u.sun.w*u.light.rgb*lit;
    if(QICHUN){
        let xy: vec2f = p.xy+vec2f(.004,.12)*t;
        let warp: vec2f = xy*vec2f(1.27,6.5)+vec2f(.23*noise2(xy+vec2f(.07*t)));
        let caustic: f32 = noise2(warp*.64+vec2f(t*.19,-t*.17));
        var blue: vec3f = vec3f(.061,.508,.54);
        if(river){blue=vec3f(.038,.486,.717);}
        var water: vec3f = blue*(vec3f(u.light.w*1.13)+.081*direct)*(.822+.253*noise2(xy*.4));
        water=mix(water,base*vec3f(1.14,1.03,1.17),.89*exp(-1.65*depth));
        let pale: f32 = 1.-smoothstep(.037,.207,depth);
        water+=vec3f(1.42,1.31,1.18)*(.19*pale+.74*smoothstep(.884,.997,caustic))*u.light.w;
        let ratio: f32 = .056+.59*fresnel+.141*sq(1.-angle);
        var rgb: vec3f = mix(water,mirror,ratio)+direct*min(2.4,shine*4.24);
        rgb+=vec3f(.78,.903,1.)*smoothstep(.788,.95,caustic)*(.13+.61*lit)*u.light.w;
        return mix(rgb,vec3f(1.47,1.47,1.43)*u.light.w,min(.89,foam*1.39));
    }
    let pool: bool = !river && p.z< -.101;
    let distanceMask: f32 = smoothstep(3.,10.7,length(p-u.eye.xyz));
    let vein: f32 = fbm(.181*p.xy+vec2f(-.017,.007)*t);
    var tint: vec3f = mix(vec3f(.041,.069,.062),vec3f(.104,.134,.072),vein);
    var loss: vec3f = vec3f(3.02,1.92,2.38);
    if(river){
        tint=mix(vec3f(.0077,.072,.101),vec3f(.014,.197,.212),vein);
        loss=vec3f(2.68,1.78,1.66);
    }
    if(pool){
        let gyre: vec2f = vec2f(p.x*.38+p.y*.13,p.y*.21-p.x*.07);
        let swell: f32 = fbm(gyre*.73+vec2f(-.023,.009)*t+vec2f(vein));
        tint=mix(vec3f(.004,.019,.068),vec3f(.006,.124,.186),smoothstep(.27,.821,.42*vein+.58*swell));
    }
    let deep: vec3f = tint*(vec3f(u.light.w*.66)+direct*.123);
    let sunLine: vec2f = p.xy*3.12+vec2f(vein*4.8+t*.126);
    let caustic: f32 = pow(1.-abs((noise2(sunLine)+noise2(1.37*sunLine+vec2f(t*.186)))*.5-.49),14.);
    let wet: vec3f = base*vec3f(.72,.92,.981)*(.97+.43*caustic*lit);
    let pond: vec3f = mix(deep,wet,exp(-loss*depth));
    var ratio: f32 = (fresnel+(1.-fresnel)*(.012+.028*sq(1.-angle)))*mix(.78,1.,distanceMask);
    var refl: vec3f = mirror;
    if(river || pool){refl*=mix(vec3f(1.),vec3f(1.26,1.5,1.78),smoothstep(.19,.74,angle)*distanceMask);}
    if(pool){ratio+=.016*distanceMask*(1.-ratio);refl*=vec3f(.81,.915,1.13);}
    let kink: f32 = noise2(p.xy*vec2f(42.,73.)+n.xy*4.-vec2f(.25,.48)*t);
    let glint: f32 = smoothstep(.886,.976,kink)*smoothstep(.026,.063,length(n.xy));
    var rgb: vec3f = mix(pond*vec3f(.97,.978,1.095),refl,ratio)+direct*min(3.,shine*5.3);
    rgb+=vec3f(.84,.924,1.)*glint*lit*u.light.w*.62;
    return mix(rgb,vec3f(.643,.75,.807)*(u.light.w*.64+.133*lit*u.sun.w),min(.71,foam*1.15));
}

fn studioGrade(c: vec3f, radius2: f32, ev: f32, obscured: f32) -> vec3f {
    let base: vec3f = c*exp2(ev)*(1.-.032*obscured);
    if(RAIN){return rainGrade(base*(1.045-.411*radius2));}
    if(QICHUN){
        let sceneColor: vec3f = max(vec3f(0.),base*(1.044-radius2*.271)-vec3f(.006,.005,.004));
        var rgb: vec3f = vec3f(1.)-exp(-sceneColor*1.286);
        rgb*=vec3f(.841)+.159*smoothstep(vec3f(.013),vec3f(.4),sceneColor);
        let l: f32 = dot(rgb,vec3f(.2126,.7152,.0722));
        rgb=mix(vec3f(l),rgb,1.093-.117*smoothstep(.68,1.05,l));
        rgb*=mix(vec3f(.913,.992,1.079),vec3f(1.052,1.,.952),smoothstep(.014,.62,l));
        let veil: vec3f = vec3f(.049,.038,.058);
        return pow(clamp(rgb,vec3f(0.),vec3f(1.)),vec3f(.454))*(vec3f(1.)-veil)+veil;
    }
    let day: f32 = smoothstep(.08,.56,u.light.w);
    let signal: vec3f = base*(.957-radius2*.457)*(1.+day*.108);
    let luma: vec3f = vec3f(.2126,.7152,.0722);
    let l: f32 = dot(signal,luma);
    var rgb: vec3f = signal+vec3f(.002,.004,.008)*smoothstep(.009,.081,l)*(1.-smoothstep(.123,.58,l))*day;
    rgb*=mix(vec3f(.91,.998,1.082),vec3f(1.024,1.014,.97),smoothstep(.04,.43,l));
    rgb=rgb*(1.65*rgb+vec3f(.039))/(rgb*(1.74*rgb+vec3f(.69))+vec3f(.132));
    rgb=mix(rgb,vec3f(dot(rgb,luma)),.041+.16*smoothstep(.35,2.75,l));
    rgb=mix(rgb,smoothstep(vec3f(.0),vec3f(1.),rgb),.122*day);
    rgb*=mix(vec3f(.986,1.005,1.043),vec3f(1.029,1.004,.977),smoothstep(.032,.63,dot(rgb,luma)));
    let veil: vec3f = vec3f(.025,.031,.047);
    return pow(max(rgb,vec3f(0.)),vec3f(.462))*(vec3f(1.)-veil)+veil;
}
`,Nn=/(\w+):\s*(\w+)/g,Pn=Mn,Fn=Mn.replace(/fn\s+(\w+)\(([^)]*)\)\s*->\s*(\w+)\s*\{/g,(e,t,n,r)=>r+` `+t+`(`+n.replace(Nn,`$2 $1`)+`){`).replace(/\b(?:var|let) (\w+): (\w+) =/g,`$2 $1 =`).replace(/\bvec(\d)f\b/g,`vec$1`).replace(/\bf32\b/g,`float`).replace(/\bi32\b/g,`int`).replaceAll(`u.eye.w`,`time`).replaceAll(`u.eye`,`eye`).replaceAll(`u.weather`,`weather`).replaceAll(`u.soles`,`soles`).replaceAll(`u.light`,`light`).replaceAll(`u.sun`,`sun`),In=`uniform vec4 sun,light,weather;
uniform vec3 eye;
uniform vec4 soles[4];
uniform float time,plane;
uniform mat4 shadowMatrix;
uniform highp sampler2DShadow shadows;
uniform highp sampler2DArray maps;
uniform vec2 resolution,zrange;
float sat(float x){return clamp(x,0.,1.);}
float sq(float x){return x*x;}
float noise2(vec2 a){
  vec2 i=floor(a),f=fract(a);f=f*f*(3.-2.*f);
  vec4 s=i.xyxy+vec4(0.,0.,1.,1.);
  s=mod(s,289.);s=(s*34.+1.)*s;
  vec4 n=mod(s.xzxz+s.yyww,289.);n=fract(n*(34.*n+1.)/41.);
  return mix(mix(n.x,n.y,f.x),mix(n.z,n.w,f.x),f.y);
}
float fbm(vec2 p){return .59*noise2(p)+.27*noise2(p*2.4)+.14*noise2(p*5.31);}
float distanceZ(float z){return zrange.x*zrange.y/(zrange.y-z*(zrange.y-zrange.x));}
/*PALETTE*/
vec3 sky(vec3 ray){return studioSky(ray);}
vec3 haze(vec3 color,vec3 pos,vec3 d,float len){
  if(RAIN)return rainAir(color,pos,d,len);
  if(INK)return inkAir(color,pos,len);
  if(QICHUN)return springHaze(color,pos,d,len);
  float damp=sat(1.-sun.w*.215);
  float density=.0022+damp*.0091;
  float fog=max(0.,len-1.62)*density*(.141+.859*smoothstep(18.,114.,len));
  fog*=.65+.35*exp(-.038*max(0.,pos.z));
  if(len>37.)fog+=smoothstep(38.,167.,len)*(.09+.43*fbm(pos.xy*.016+vec2(.005,-.002)*time))*exp(-.058*max(0.,pos.z));
  if(time>218.64&&time<224.43&&pos.y<10.)
    fog+=smoothstep(218.69,224.2,time)*(1.-.273*(1.-smoothstep(14.,30.,len))*(1.-smoothstep(221.8,223.8,time)))*.089*max(0.,len-1.2)*(.44+1.08*fbm((pos.xy-.41*d.xy*len)*.089+vec2(-.113,.041)*time));
  fog*=1.-.67*(1.-smoothstep(10.,28.,length(pos.xy-vec2(-25.6,97.9))))*smoothstep(23.,40.,len);
  vec3 air=vec3(.423,.678,.99)*light.w+light.rgb*sun.w*(.021+.21*pow(sat(dot(d,sun.xyz)),3.2));
  if(pos.x> -65.&&(pos.y<38.||pos.y>67.)){
    float veil=min(44.,max(0.,len-2.))*(.000105+.00039*sat(dot(d,sun.xyz)))*(.42+.32*exp(-.14*max(0.,pos.z)));
    color+=veil*light.rgb*sun.w;
  }
  return mix(color,air,1.-exp(-fog));
}
uniform float eps;
float shadeLight(vec3 p,vec3 n){
  vec3 q=(shadowMatrix*vec4(p+n*eps*.87,1.)).xyz*.5+.5;
  if(any(lessThan(q,vec3(.001)))||any(greaterThan(q,vec3(.999))))return 1.;
  q.z-=eps*(.0028+.0024*(1.-abs(dot(n,sun.xyz))));
  vec2 delta=vec2(.61/2048.,.29/2048.);
  return .25*(texture(shadows,q+vec3(delta,0.))+texture(shadows,q-vec3(delta,0.))+
              texture(shadows,q+vec3(delta.y,-delta.x,0.))+texture(shadows,q-vec3(delta.y,-delta.x,0.)));
}
`,Ln=`// Matching blender/web/canopy.py. No camera-facing geometry. UV 0,0 is
// reserved for unmodified geometry such as the real macro blossoms.
vec2 bloomCell(vec2 uv) {
    vec2 p = (fract(uv) - .0625) * (8.0/7.0);
    if (uv.y > 2.0 && uv.x < 3.0) {
        p *= uv.y > 3.0 ? 4.0 : 2.0;
        vec2 k = floor(p);
        p = fract(p);
        bool flipCell = p.x + p.y > 1.0;
        if (flipCell) p = 1.0-p;
        // The asymmetric lean belongs to the petals. Offsetting a folded
        // leaf this way would lop off its pointed tip at the cell boundary.
        if (uv.x < 2.0) {
            vec2 skew = fract(k*vec2(.61,.34) + k.yx*vec2(.29,.57)) - .5;
            p += skew * vec2(.19,.16) * (1.6 - 2.4*p.y) * (flipCell ? -1.0 : 1.0);
        }
    }
    return vec2(p.x + .5*p.y - .5,p.y);
}

float petalAxis(vec2 p) {
    return max(p.y, max(dot(p,vec2(.951057,.309017)),dot(p,vec2(.587785,-.809017))));
}

float forestGrain(vec2 p) {
    vec2 q = floor(mat2(34.7,-13.65,13.65,34.7)*p);
    return fract(dot(q,vec2(.06177,.7721))*(.6366+dot(q,vec2(.09374,.1291))));
}

bool discardBloom(vec2 uv) {
    if (uv.x < 1.0 || uv.y < 1.0) return false;
    if (uv.x > 3.0 && (uv.y < 2.0 || uv.y > 3.0)) {
        // Encoded, object-space boughs. The far hills have a cheaper
        // boundary and no subpixel pinholes to sparkle under movement.
        vec2 p = (fract(uv)-vec2(.5,.375))*4.;
        float rr = dot(p,p);
        if (rr > 1.) return true;
        if (uv.y > 3.) return rr > .66+.126*forestGrain(p);
        float grain = forestGrain(p);
        float tuft = noise2(p*4.6+vec2(3.49,2.82));
        return rr > .19+.85*tuft+.20*grain || (grain<.106 && tuft<.51);
    }
    if (uv.x > 3.0) {
        // A distant bamboo spray is a tapered row of curved blades on
        // a single twig. Coordinates run back from its outermost node.
        vec2 f = (fract(uv)-.0625)*(8.0/7.0);
        if (f.y < .024) return false;
        float d = f.y/max(.01,1.-f.x);
        float blade = abs(fract(6.35*(f.x+.112*f.y*f.y))-.5);
        return blade > 1.08*d*(1.-d);
    }
    vec2 p = bloomCell(uv);
    if (uv.x > 2.0) {
        float u = p.y*(1.-p.y);
        float arch = .023*u*(1.4-3.*p.y);
        return abs(p.x-arch) > u*(.14+1.61*(1.-p.y));
    }
    p = vec2(abs(p.x),.8660254*(p.y-.3333333)+.022);
    float s = petalAxis(p);
    return dot(p,p) - s*s + .56*(s-.145)*(s-.145) > .0125;
}

vec3 colorBloom(vec2 uv, vec3 rgb) {
    if (uv.x < 1.0 || uv.y < 1.0) return rgb;
    if (uv.x > 3.0 && (uv.y < 2.0 || uv.y > 3.0)) {
        if (uv.y > 3.) return rgb;
        vec2 p = (fract(uv)-vec2(.5,.375))*4.;
        return rgb*(.681-.182*dot(p,p)+.283*forestGrain(p)
                    +.306*noise2(p*4.6+vec2(3.49,2.82)));
    }
    // From afar the blades share the darker, downward-facing normal of
    // the supporting spray. Match the mean light of the separate leaves.
    if (uv.x > 3.0) return rgb*1.2;
    vec2 p = bloomCell(uv);
    if (uv.x > 2.0) {
        float x = abs(p.x);
        float rib = max(0.,1.-71.*x);
        float lateral = abs(fract(6.8*p.y-1.74*x-3.1*x*x)-.5);
        float vein = .09*max(0.,1.-12.*lateral);
        float tint = .897 + .392*p.y - .36*x + .119*p.x + .238*rib + vein;
        return rgb*tint*vec3(1.087,.989,.924);
    }
    p = vec2(abs(p.x),.8660254*(p.y-.3333333)+.022);
    float s = petalAxis(p), r = dot(p,p);
    float eye = max(0.,1.-r*25.);
    float ridge = 1.078 - min(.29,19.*(r-s*s));
    vec3 silk = rgb * (vec3(1.045,1.20,1.15) - eye*vec3(.18,.842,.716));
    return mix(silk*ridge,vec3(.74,.292,.064),max(0.,1.-r*870.));
}
`,Rn=`in vec3 P,N,albedo,local;
in vec2 uv;
in vec4 layer;
out vec4 frag;
uniform int pass;
vec3 lamp(vec3 pos,vec3 n,vec3 color,float size){
  vec3 v=pos-P;
  return color*(.33+.67*sat(dot(normalize(v),n)))/(.01+size*size+dot(v,v));
}
vec3 interior(vec3 n){
  vec3 c=vec3(0);
  float night=1.-smoothstep(.065,.54,light.w);
  if(P.x< -140.){
    c+=lamp(vec3(-151.548,119.917,.835),n,vec3(1.,.437,.083)*.221*(1.-smoothstep(5678.,5693.,time*24.)),.07);
    c+=lamp(vec3(-149.3,119.18,2.1),n,vec3(.67,.79,1.15)*2.2,1.51);
  }else if(P.x< -90.)c+=lamp(vec3(-113.8,116.4,4.),n,vec3(1.,.834,.681)*5.,1.6);
  else if(P.y>38.&&P.y<67.&&abs(P.x+.3)<5.5&&P.z<8.1){
    c+=lamp(vec3(1.5,39.34,2.67),n,vec3(.724,.904,1.)*2.64,2.);
    c+=lamp(vec3(-.3,48.4,2.75),n,vec3(.65,.42,.196)*2.,3.8);
    c+=lamp(vec3(-.24,62.17,5.4),n,vec3(.43,.715,1.04)*3.1,2.5);
  }else if(P.y>108.&&P.y<160.){
    c+=lamp(vec3(-9.16,119.65,2.36),n,vec3(1.,.82,.595)*(.25+light.w*3.24),1.45);
    if(night>.001){
      float flutter=night*(1.+.045*sin(23.*time)+.025*sin(42.1*time));
      c+=lamp(vec3(-7.533,121.065,.622),n,vec3(1.,.418,.089)*flutter*.41,.085);
      c+=lamp(vec3(-7.62,120.31,1.32),n,vec3(1.,.518,.175)*night*.78,.78);
      c+=lamp(vec3(-6.4,122.96,2.09),n,vec3(.55,.706,.94)*night*2.1,1.4);
      c+=lamp(vec3(6.759,120.642,2.23),n,vec3(1.,.391,.101)*.75*flutter,.42);
      c+=lamp(vec3(5.11,123.14,1.43),n,vec3(1.,.316,.063)*.39*flutter,.31);
    }
  }
  return c;
}
void main(){
  if(pass==2&&P.z<plane)discard;
  int k=int(layer.z+.5);
  if((k==1||k==19||k==4)&&discardBloom(uv))discard;
  vec3 d=P-eye;
  float dist=length(d);
  d/=max(.00001,dist);
  vec3 norm=normalize(N);
  vec3 n=dot(d,norm)>0.?-norm:norm;
  vec3 c=albedo;
  float rough=layer.x;
  if(layer.w>0.){
    float index=layer.w-1.;
    vec2 st=vec2(uv.x,1.-uv.y);
    if(layer.y<0.){
      vec3 v=P*(-layer.y);
      vec3 w=pow(abs(n),vec3(6.));w/=max(.0001,w.x+w.y+w.z);
      c*=w.x*texture(maps,vec3(v.y,-v.z,index)).rgb+
         w.y*texture(maps,vec3(v.x,-v.z,index)).rgb+
         w.z*texture(maps,vec3(v.x,-v.y,index)).rgb;
    }else{
      vec4 tex=texture(maps,vec3(st,index));
      if(tex.a<.38)discard;
      c*=tex.rgb;
    }
  }
  vec2 q=local.xy+local.zz*vec2(.393,.822);
  bool leaf=k==1||k==4||k==19;
  if(INK){
    vec3 field=inkSubject(c,P,n,d,layer,interior(n),shadeLight(P,n),local);
    float airLength=pass==2?dist*sat((P.z-plane)/max(.001,P.z-eye.z)):dist;
    frag=vec4(inkAir(field,P,airLength),inkEdge(int(layer.z+.5)));
    return;
  }
  if(QICHUN){
    if(leaf)c=colorBloom(uv,c);
    vec3 field=springSubject(c,P,n,d,layer,interior(n),shadeLight(P,n),local);
    float airLength=pass==2?dist*sat((P.z-plane)/max(.001,P.z-eye.z)):dist;
    frag=vec4(springHaze(field,P,d,airLength),1.);
    return;
  }
  bool skin=k==5;
  if(k==1)c=colorBloom(uv,c)*(c.r>c.g*1.12?vec3(.97,.756,.839):vec3(.82,.84,.77));
  if(k==19||k==4)c=colorBloom(uv,c);
  if(k==4)c*=mix(vec3(.52,.61,.56),vec3(1.04,1.,.89),fbm(P.xy*.61))*(.61+.39*smoothstep(0.,.28,local.z));
  if(k==3)c=mix(vec3(.017,.042,.024),vec3(.12,.161,.081),fbm(q*.089))*(.61+.8*noise2(q*.88));
  if(k==8)c*=.71+.38*fbm(uv*72.)+.12*sin(uv.x*921.+17.*noise2(uv*33.));
  if(k==9){
    float wet=1.-smoothstep(.014,.22,P.z+.064*(noise2(q*.86)-.41));
    if(abs(P.x)<14.&&P.y<47.||P.x< -11.&&P.y>84.&&P.y<110.){c*=1.-.27*wet;rough=mix(rough,.29,wet);}
  }
  if(k==16)c*=.66+.53*fbm(q*3.1)+.14*noise2(q*231.);
  if(k==17||k==18||k==10)c*=.72+.48*noise2(q*vec2(236.,47.));
  if(k==26)c*=.65+.54*fbm(q*1.04);
  if(k==20||k==21){
    float foam=noise2(P.xz*31.+vec2(0.,time*3.8));
    c=mix(vec3(.049,.123,.11),vec3(.396,.539,.476),k==21?1.:foam*.66);
  }
  float nd=dot(n,sun.xyz),nv=sat(-dot(n,d));
  bool flower=k==1&&c.r>c.g*1.12;
  float diffuse=leaf?.072+.69*sat(nd)+(flower?.62:.45)*sat(-nd):skin?sat((nd+.31)/1.31):sat(nd);
  float vis=shadeLight(P,n);
  if(flower)c*=mix(vec3(1.12,.98,.98),vec3(.88,.78,.81),smoothstep(.25,.88,vis));
  vec2 shadowXY=P.xy-P.z*sun.xy/max(.43,sun.z)+vec2(-.48,.253)*time;
  float passing=smoothstep(.54,.72,fbm(shadowXY*.043));
  vec3 direct=light.rgb*sun.w*.3183*vis*mix(1.,1.33-.46*passing,smoothstep(.35,.64,light.w));
  vec3 indirect=mix(vec3(.237,.196,.144),vec3(.67,.789,.941),.5+.5*n.z)*light.w;
  indirect*=leaf?.85:mix(.72,1.,vis);
  if(k==19||k==3)indirect*=.71;
  if(skin){
    vec3 key=P.y<118.?vec3(.59,.67,.48):vec3(-.68,-.56,.51);
    indirect+=(vec3(.132,.083,.055)+vec3(.381,.301,.241)*sat(dot(n,key)))*light.w;
    if(P.y>118.&&P.x> -13.)indirect+=vec3(.18,.214,.28)*light.w*sat(dot(n,normalize(vec3(-5.96,122.62,2.12)-P)));
  }
  if(P.y>38.&&P.y<66.&&abs(P.x)<6.&&P.z<8.)indirect*=.39;
  if(P.y>86.&&P.x> -48.&&P.z<5.){
    float side=sat(dot(n,normalize(vec3(.43,-.86,.32))));
    float shore=1.-smoothstep(4.,7.3,length(P.xy-vec2(-25.73,97.8)));
    indirect+=(vec3(.239,.321,.478)*light.w+vec3(.51,.46,.351)*side*sun.w*.126)*shore;
    indirect+=vec3(.162,.135,.097)*light.w*(.33+.67*side)*smoothstep(106.,111.,P.y);
  }
  vec3 result=c*(indirect+direct*diffuse+interior(n));
  float spec=pow(sat(dot(n,normalize(sun.xyz-d))),mix(243.,12.,rough));
  result+=direct*spec*(leaf?.014:.013+.108*sq(1.-rough));
  if(k==6||k==25||k==23||k==26){
    float scale=k==25?1.21:k==23?.63:k==26?.23:.8;
    result+=scale*light.w*vec3(.82,.91,1.)*pow(sat(dot(n,normalize(vec3(-.45,-.6,.74)-d))),k==25?221.:95.);
  }
  if(k==8||k==10||k==18||skin)result+=vec3(.86,.91,1.)*light.w*.046*pow(1.-nv,3.);
  if(k==27||k==22)result=mix(vec3(.26,.41,.4)*light.w,sky(reflect(d,n)),.2+.8*sq(1.-nv))+direct*spec*.6;
  if(k==14)result+=c*(.02+.91*(1.-smoothstep(.11,.56,light.w)))*layer.y;
  else if(k==15)result+=c*(.89+.15*sin(23.*time))*max(2.,layer.y);
  else result+=c*max(0.,layer.y);
  if(RAIN)result=stormCoat(result,P,d,n,k,vis);
  float airDist=pass==2?dist*sat((P.z-plane)/max(.001,P.z-eye.z)):dist;
  frag=vec4(haze(result,P,d,airDist),1.);
}
`,zn=`in vec3 P;
out vec4 frag;
uniform sampler2D reflection,baseMap,underneath;
uniform vec4 boat,taps[10];
void main(){
  vec3 d=normalize(P-eye);
  vec2 uv=gl_FragCoord.xy/resolution;
  vec3 flow=currentAt(P,boat);
  vec2 slope=flow.xy;
  float foam=flow.z;
  for(int i=0;i<10;i++){
    vec4 tap=taps[i];if(tap.z<=0.)continue;
    vec2 r=P.xy-tap.xy;
    float dist=length(r),dt=tap.w;
    float ring=dist-.63*dt+.018*(noise2(P.xy*9.-dt*.08)-.5);
    float a=tap.z*(1.-smoothstep(.57,1.63,dt));
    float h=.31*cos(61.*ring)*exp(-sq(ring/(.058+.088*dt)));
    slope+=r/max(.006,dist)*a*h/(1.+2.23*dt);
    foam+=a*noise2(P.xy*113.+dt*4.)*exp(-14.*abs(dist-.028)-5.82*dt);
  }

  if(RAIN)slope+=rainRipples(P.xy,length(eye-P));
  vec3 n=normalize(vec3(-slope,1.));
  float angle=sat(dot(-d,n));
  float F=.022+.978*pow(1.-angle,5.);
  vec2 delta=vec2(-slope.x,slope.y)*vec2(.19,.36);
  vec3 refl=texture(reflection,clamp(uv+delta,.001,.999)).rgb;
  vec2 refr=clamp(uv-delta*.39,.001,.999);
  float here=distanceZ(gl_FragCoord.z),back=distanceZ(texture(underneath,refr).r);
  if(back<here){refr=uv;back=distanceZ(texture(underneath,uv).r);}
  float depth=clamp((back-here)*max(.37,angle),0.,4.);
  vec3 stone=texture(baseMap,refr).rgb;
  float shade=shadeLight(P,n);
  vec3 rgb=studioWater(P,d,n,stone,refl,depth,angle,F,shade,foam);
  frag=vec4(haze(rgb,P,d,length(eye-P)),INK?.36:1.);
}
`,Bn=`uniform sampler2D plate,zmap;
uniform vec4 lens;
uniform mat4 inv;
in vec2 st;
out vec4 frag;
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
void main(){
  float z=distanceZ(texture(zmap,st).r);
  vec4 src=texture(plate,st);
  vec3 c=src.rgb;
  float size=sq(.001*lens.x)/max(.01,lens.z*(lens.y-.001*lens.x))*abs(1.-lens.y/z)*resolution.x/.072;
  float radius=clamp(.683+.72*size,.76,9.);
  if(INK)radius=clamp(.7+.46*size+.54*(1.-src.a),.77,4.);
  float weight=1.,ao=0.,edge=0.;
  float zone=clamp(.12*z,.008,.25);
  for(int k=0;k<12;k++){
    float a=float(k)*2.39996;
    vec2 v=vec2(cos(a),sin(a))*sqrt(float(k+1)/12.)/resolution;
    vec2 u=st+v*radius;
    float z1=distanceZ(texture(zmap,u).r);
    if(INK){
      float farther=distanceZ(texture(zmap,st+v*clamp(.00076*resolution.x,1.08,2.6)).r);
      edge+=smoothstep(.028,.154,(farther-z)/z);
    }
    float w=1.-.91*smoothstep(.02,.14,abs(z-z1)/z);
    c+=texture(plate,u).rgb*w;weight+=w;
    float dd=z-distanceZ(texture(zmap,st+v*10.).r);
    ao+=smoothstep(zone*.06,zone*.36,dd)*(1.-smoothstep(zone,zone*3.,dd));
  }
  if(INK){frag=vec4(inkPrint(c/weight,vec2(st.x,1.-st.y)*resolution,ao,edge,z,src.a,size*1920./resolution.x),1.);return;}
  vec3 result=c/weight;
  if(RAIN && weather.x>.008){
    vec4 pos=inv*vec4(st*2.-1.,.7,1.);
    vec4 axis=inv*vec4(0.,0.,.7,1.);
    vec3 ray=normalize(pos.xyz/pos.w-eye);
    vec3 front=normalize(axis.xyz/axis.w-eye);
    result=showers(result,ray,z/max(.1,dot(front,ray)),lens,resolution.x);
  }
  frag=vec4(studioGrade(result,dot(st-.5,st-.5),lens.w,ao),1.);
}
`,Vn=`out vec2 st;void main(){st=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*st-1.,1.,1.);}`,Hn=`in vec2 st;out vec4 frag;uniform mat4 inv;void main(){vec4 pos=inv*vec4(st*2.-1.,.7,1.);frag=vec4(sky(normalize(pos.xyz/pos.w-eye)),1.);}`,Un=`in vec2 uv;in vec4 layer;void main(){if((abs(layer.z-1.)<.4||abs(layer.z-4.)<.4||abs(layer.z-19.)<.4)&&discardBloom(uv))discard;if(abs(layer.z-6.)<.4&&layer.w>.5&&texture(maps,vec3(uv.x,1.-uv.y,layer.w-1.)).a<.38)discard;}`;function Wn(e,t,n){let r=e.createProgram();for(let[i,a]of[[e.VERTEX_SHADER,t],[e.FRAGMENT_SHADER,In.replace(`/*PALETTE*/`,Fn)+Ln+n]]){let t=e.createShader(i),n=e.canvas.dataset.style;if(e.shaderSource(t,`#version 300 es
precision highp float;
precision highp int;
const bool QICHUN = `+(n===`petal`)+`;
const bool INK = `+(n===`ink`)+`;
const bool RAIN = `+(n===`rain`)+`;
`+a),e.compileShader(t),!e.getShaderParameter(t,e.COMPILE_STATUS))throw Error(e.getShaderInfoLog(t));e.attachShader(r,t),e.deleteShader(t)}if(e.linkProgram(r),!e.getProgramParameter(r,e.LINK_STATUS))throw Error(e.getProgramInfoLog(r));let i={id:r};for(let t=0;t<e.getProgramParameter(r,e.ACTIVE_UNIFORMS);t++){let n=e.getActiveUniform(r,t).name;i[n.split(`[`)[0]]=e.getUniformLocation(r,n)}return new Proxy(i,{get:(e,t)=>e[t]??null})}function Gn(e,t,n,r,i){let a=e.createFramebuffer();e.bindFramebuffer(e.FRAMEBUFFER,a);function o(r,i,a){let o=e.createTexture();e.bindTexture(e.TEXTURE_2D,o),e.texStorage2D(e.TEXTURE_2D,1,r,t,n);for(let t of[e.TEXTURE_MIN_FILTER,e.TEXTURE_MAG_FILTER])e.texParameteri(e.TEXTURE_2D,t,a);for(let t of[e.TEXTURE_WRAP_S,e.TEXTURE_WRAP_T])e.texParameteri(e.TEXTURE_2D,t,e.CLAMP_TO_EDGE);return e.framebufferTexture2D(e.FRAMEBUFFER,i,e.TEXTURE_2D,o,0),o}let s=r?null:o(i?e.RGBA16F:e.RGBA8,e.COLOR_ATTACHMENT0,e.LINEAR),c=o(e.DEPTH_COMPONENT24,e.DEPTH_ATTACHMENT,r?e.LINEAR:e.NEAREST);if(r&&(e.texParameteri(e.TEXTURE_2D,e.TEXTURE_COMPARE_MODE,e.COMPARE_REF_TO_TEXTURE),e.drawBuffers([e.NONE]),e.readBuffer(e.NONE)),e.checkFramebufferStatus(e.FRAMEBUFFER)!==e.FRAMEBUFFER_COMPLETE)throw Error(`浏览器未能建立深度缓冲区`);return{fb:a,w:t,h:n,color:s,depth:c,free:()=>{e.deleteFramebuffer(a),e.deleteTexture(c),s&&e.deleteTexture(s)}}}async function Kn(e,t,n){let r=e.getContext(`webgl2`,{powerPreference:`high-performance`,antialias:!1,alpha:!1,preserveDrawingBuffer:!1});if(!r)throw Error(`浏览器尚未启用 WebGL 2`);let i=!!r.getExtension(`EXT_color_buffer_float`),a=Wn(r,jn,Rn),o=Wn(r,jn,Un),s=Wn(r,jn,zn),c=Wn(r,Vn,Bn),l=Wn(r,Vn,Hn),u=await d(r,t.textures);n(.91,`textures`);let f=new An(r,t),p=Gn(r,2048,2048,!0,!1),m,h,g,_=(e,t,n,i=r.TEXTURE_2D)=>{n!==null&&(r.activeTexture(r.TEXTURE0+e),r.bindTexture(i,t),r.uniform1i(n,e))};function v(e,t){let{v:n}=f;r.useProgram(e.id),_(0,f.material,e.materials),_(1,f.table,e.matrices),_(2,u,e.maps,r.TEXTURE_2D_ARRAY),_(3,p.depth,e.shadows),r.uniformMatrix4fv(e.shadowMatrix,!1,f.light.elements),r.uniform1f(e.time,f.time),e.weather&&r.uniform4fv(e.weather,f.weather),e.soles&&r.uniform4fv(e.soles,f.soles),r.uniform1f(e.eps,2*f.span/p.w),r.uniform1f(e.plane,f.plane),r.uniform1i(e.pass,t),r.uniform2f(e.resolution,m.w,m.h),r.uniform2fv(e.zrange,f.depth),r.uniform3fv(e.eye,(t===2?f.mirrorEye:f.eye).toArray()),r.uniform4fv(e.sun,n,16,4),r.uniform4fv(e.light,n,20,4)}function y(t){r.bindFramebuffer(r.FRAMEBUFFER,t?.fb??null),r.viewport(0,0,t?.w??e.width,t?.h??e.height),r.clear(r.DEPTH_BUFFER_BIT|r.COLOR_BUFFER_BIT)}function b(e,t){y(e),v(l,t),r.uniformMatrix4fv(l.inv,!1,(t===2?f.mirror:f.vp).clone().invert().elements),r.disable(r.DEPTH_TEST),r.drawArrays(r.TRIANGLES,0,3),r.enable(r.DEPTH_TEST),v(a,t),f.draw(a,t)}function x(t,n,a=1600){let l=e.clientWidth,u=e.clientHeight,d=l/u,x=Math.min(window.devicePixelRatio||1,a/Math.max(l,u)),S=Math.max(16,Math.round(l*x)),C=Math.max(16,Math.round(u*x));(!m||S!==m.w||C!==m.h)&&(e.width=S,e.height=C,m&&(m.free(),h.free(),g.free()),m=Gn(r,S,C,!1,i),h=Gn(r,S,C,!1,i),g=Gn(r,Math.ceil(S*.51),Math.ceil(C*.51),!1,i)),f.update(t,d,n);let{v:w,overWater:T}=f;r.enable(r.DEPTH_TEST),r.depthFunc(r.LEQUAL),y(p),v(o,1),f.draw(o,1),T&&b(g,2),b(m,0),T&&(r.bindFramebuffer(r.READ_FRAMEBUFFER,m.fb),r.bindFramebuffer(r.DRAW_FRAMEBUFFER,h.fb),r.blitFramebuffer(0,0,S,C,0,0,S,C,r.COLOR_BUFFER_BIT|r.DEPTH_BUFFER_BIT,r.NEAREST),r.bindFramebuffer(r.FRAMEBUFFER,h.fb),v(s,0),_(4,g.color,s.reflection),_(5,m.color,s.baseMap),_(6,m.depth,s.underneath),r.uniform4fv(s.boat,w,28,4),r.uniform4fv(s.taps,f.waves),f.draw(s,0,!0)),y(null),r.disable(r.DEPTH_TEST),v(c,0);let E=T?h:m;return _(4,E.color,c.plate),_(5,E.depth,c.zmap),c.inv&&r.uniformMatrix4fv(c.inv,!1,f.vp.clone().invert().elements),r.uniform4f(c.lens,w[3],f.focus,w[11],w[15]),r.drawArrays(r.TRIANGLES,0,3),{faces:f.faces,calls:f.batches,eye:f.eye.toArray()}}return n(1,`done`),{frame:x,world:f,gl:r,name:`WebGL 2`}}var qn=`// Camera block. All matrices have depth in [0,1], y up, Z is world up.
struct Scene {
    vp: mat4x4f,
    shadowMatrix: mat4x4f,
    inv: mat4x4f,
    eye: vec4f,
    sun: vec4f,
    light: vec4f,
    boat: vec4f,
    lens: vec4f,
    viewport: vec4f,
    other: vec4f,
    taps: array<vec4f,10>,
    weather: vec4f,
    soles: array<vec4f,4>,
}
struct Model {
    a: vec4f, b: vec4f, c: vec4f,
    origin: vec4f, extent: vec4f,
}
struct Varying {
    @builtin(position) clip: vec4f,
    @location(0) P: vec3f,
    @location(1) N: vec3f,
    @location(2) albedo: vec3f,
    @location(3) local: vec3f,
    @location(4) uv: vec2f,
    @location(5) @interpolate(flat) layer: vec4f,
}
struct Quad {
    @builtin(position) clip: vec4f,
    @location(0) st: vec2f,
}
@group(0) @binding(0) var<uniform> u: Scene;
@group(0) @binding(1) var<storage,read> model: array<Model>;
@group(0) @binding(2) var<storage,read> materials: array<vec4f>;
@group(0) @binding(3) var<storage,read> steps: array<f32>;
@group(0) @binding(4) var maps: texture_2d_array<f32>;
@group(0) @binding(5) var linearSampler: sampler;
@group(1) @binding(0) var shadows: texture_depth_2d;
@group(1) @binding(1) var comparison: sampler_comparison;
@group(2) @binding(0) var reflection: texture_2d<f32>;
@group(2) @binding(1) var baseMap: texture_2d<f32>;
@group(2) @binding(2) var underneath: texture_depth_2d;
@group(2) @binding(3) var clamped: sampler;

@vertex fn vertex(
    @location(0) coord: vec4u,
    @location(1) nrm: vec4f,
    @location(2) tint: vec4f,
    @location(3) rawUV: vec2f,
    @builtin(vertex_index) v: u32,
    @builtin(instance_index) instance: u32
) -> Varying {
    let o = model[instance];
    let m = mat3x3f(o.a.xyz, vec3f(o.a.w,o.b.xy), vec3f(o.b.zw,o.c.x));
    var local = o.origin.xyz + o.extent.xyz * vec3f(coord.xyz);
    var normal = nrm.xyz;
    if (o.extent.w >= 1.) {
        let j = (v-u32(o.origin.w))*6u + u32(o.extent.w)-1u;
        local = vec3f(steps[j],steps[j+1u],steps[j+2u]);
        normal = vec3f(steps[j+3u],steps[j+4u],steps[j+5u]);
    }
    let p = m*local+o.c.yzw;
    let n = m*(normal/max(vec3f(1e-18),vec3f(dot(m[0],m[0]),dot(m[1],m[1]),dot(m[2],m[2]))));
    return Varying(u.vp*vec4f(p,1.),p,n,tint.rgb*tint.rgb,local,rawUV,materials[coord.w]);
}

@vertex fn screen(@builtin(vertex_index) id: u32) -> Quad {
    let st = vec2f(f32((id<<1u)&2u), f32(id&2u));
    return Quad(vec4f(st*vec2f(2.,-2.)+vec2f(-1.,1.),1.,1.), st);
}
`,Jn=`// Fragment stages for the live Blender scene. Inputs are supplied by the
// vertex module. Colours remain linear until the final photographic pass.
fn sat(x: f32) -> f32 { return clamp(x, 0., 1.); }
fn sq(x: f32) -> f32 { return x*x; }
fn unit3(v: vec3f) -> vec3f { return v * inverseSqrt(max(1e-18, dot(v,v))); }

fn wrap289(a: vec4f) -> vec4f {
    // The lattice must wrap the same way on both banks, including x < 0.
    return a - floor(a / 289.) * 289.;
}

fn noise2(a: vec2f) -> f32 {
    let cell = floor(a);
    let t = fract(a);
    let f = t*t*(vec2f(3.) - 2.*t);
    var s = wrap289(cell.xyxy + vec4f(0., 0., 1., 1.));
    s = (s*34. + vec4f(1.))*s;
    var n = wrap289(s.xzxz + s.yyww);
    n = fract(n * (34.*n + vec4f(1.)) / 41.);
    return mix(mix(n.x, n.y, f.x), mix(n.z, n.w, f.x), f.y);
}

fn fbm(p: vec2f) -> f32 {
    return .59*noise2(p) + .27*noise2(p*2.4) + .14*noise2(p*5.31);
}

fn distanceZ(z: f32) -> f32 {
    let near = u.viewport.z;
    let far = u.viewport.w;
    return near*far / (far - z*(far-near));
}

fn readDepth(uv: vec2f) -> f32 {
    let pixel = clamp(vec2i(uv * u.viewport.xy), vec2i(0), vec2i(u.viewport.xy)-vec2i(1));
    return distanceZ(textureLoad(underneath, pixel, 0));
}

fn sky(ray: vec3f) -> vec3f {
    return studioSky(ray);
}
@fragment fn dome(i: Quad) -> @location(0) vec4f {
    let xy = i.st * vec2f(2., -2.) + vec2f(-1., 1.);
    let pos = u.inv * vec4f(xy, .85, 1.);
    return vec4f(sky(unit3(pos.xyz/pos.w - u.eye.xyz)), 1.);
}

fn haze(color: vec3f, p: vec3f, d: vec3f, dist: f32) -> vec3f {
    let time = u.eye.w;
    if(RAIN){return rainAir(color,p,d,dist);}
    if(INK){return inkAir(color,p,dist);}
    if(QICHUN){return springHaze(color,p,d,dist);}
    let density = .0022 + sat(1.-u.sun.w*.215)*.0091;
    var fog = max(0., dist-1.62) * density * (.141 + .859*smoothstep(18.,114.,dist));
    fog *= .65+.35*exp(-.038*max(0.,p.z));
    if (dist > 38.) {
        fog += smoothstep(38.,167.,dist) * (.09 + .43*fbm(p.xy*.016 + vec2f(.005,-.002)*time))
             * exp(-.058*max(0.,p.z));
    }
    if (time > 218.64 && time < 224.43 && p.y < 10.) {
        fog += smoothstep(218.69,224.2,time)*(1.-.273*(1.-smoothstep(14.,30.,dist))*(1.-smoothstep(221.8,223.8,time)))*.089*max(0.,dist-1.2)
             * (.44 + 1.08*fbm((p.xy-.41*d.xy*dist)*.089 + vec2f(-.113,.041)*time));
    }
    fog*=1.-.67*(1.-smoothstep(10.,28.,length(p.xy-vec2f(-25.6,97.9))))*smoothstep(23.,40.,dist);
    let air = vec3f(.423,.678,.99)*u.light.w +
              u.light.rgb*u.sun.w*(.021 + .21*pow(sat(dot(d,u.sun.xyz)),3.2));
    let grazing = sat(dot(d,u.sun.xyz));
    let veil = min(44.,max(0.,dist-2.)) * (.000105+.00039*grazing)
             * (.42+.32*exp(-.14*max(0.,p.z)));
    let warm = select(0.,veil, p.x > -65. && (p.y < 38. || p.y > 67.));
    return mix(air, color + warm*u.light.rgb*u.sun.w, exp(-fog));
}

fn shadeLight(p: vec3f, n: vec3f) -> f32 {
    let eps = u.other.y;
    // Orthographic shadow camera. Its clip z already spans [0,1]. Screen
    // space and sampled render targets both use a top-left origin.
    let clip = u.shadowMatrix * vec4f(p + n*(eps*.87), 1.);
    let uv = clip.xy * vec2f(.5,-.5) + vec2f(.5);
    if (any(uv < vec2f(.001)) || any(uv > vec2f(.999)) || clip.z < .001 || clip.z > .999) {
        return 1.;
    }
    let z = clip.z - eps*(.0028 + .0024*(1.-abs(dot(n,u.sun.xyz))));
    let a = vec2f(.61, -.29) / u.other.w;
    let b = vec2f(-a.y, a.x);
    return .25 * (textureSampleCompareLevel(shadows, comparison, uv+a, z)
                + textureSampleCompareLevel(shadows, comparison, uv-a, z)
                + textureSampleCompareLevel(shadows, comparison, uv+b, z)
                + textureSampleCompareLevel(shadows, comparison, uv-b, z));
}

// Tagged canopy UVs come from blender/web/canopy.py. The shadow map and
// the colour pass must cut exactly the same petals and leaves.
fn bloomCell(uv: vec2f) -> vec2f {
    var p = (fract(uv) - vec2f(.0625)) * (8./7.);
    if (uv.y > 2. && uv.x < 3.) {
        p *= select(2., 4., uv.y > 3.);
        let k = floor(p);
        p = fract(p);
        let flipCell = p.x + p.y > 1.;
        if (flipCell) { p = vec2f(1.)-p; }
        // Offset folded blossoms only. The leaf tip stays on the stem.
        if (uv.x < 2.) {
            let skew = fract(k*vec2f(.61,.34) + k.yx*vec2f(.29,.57)) - vec2f(.5);
            p += skew * vec2f(.19,.16) * (1.6 - 2.4*p.y) * select(1., -1., flipCell);
        }
    }
    return vec2f(p.x+.5*p.y-.5, p.y);
}

fn petalAxis(p: vec2f) -> f32 {
    return max(p.y, max(dot(p,vec2f(.951057,.309017)), dot(p,vec2f(.587785,-.809017))));
}

fn forestGrain(p: vec2f) -> f32 {
    let q = floor(mat2x2f(34.7,-13.65,13.65,34.7) * p);
    return fract(dot(q,vec2f(.06177,.7721))*(.6366+dot(q,vec2f(.09374,.1291))));
}

fn isFoliage(k: i32) -> bool {
    return k == 1 || k == 4 || k == 19;
}

fn discardBloom(uv: vec2f) -> bool {
    if (uv.x < 1. || uv.y < 1.) { return false; }
    if (uv.x > 3.) {
        if (uv.y < 2. || uv.y > 3.) {
            let bough = (fract(uv) - vec2f(.5,.375))*4.;
            let rr = dot(bough,bough);
            if (rr > 1.) { return true; }
            let grain = forestGrain(bough);
            if (uv.y > 3.) { return rr > .66+.126*grain; }
            let tuft = noise2(bough*4.6+vec2f(3.49,2.82));
            return rr > .19+.85*tuft+.20*grain || (grain < .106 && tuft < .51);
        }
        // A bamboo spray is a row of curved blades on one narrow twig.
        let f = (fract(uv)-vec2f(.0625))*(8./7.);
        if (f.y < .024) { return false; }
        let d = f.y/max(.01,1.-f.x);
        let blade = abs(fract(6.35*(f.x+.112*f.y*f.y))-.5);
        return blade > 1.08*d*(1.-d);
    }
    var p = bloomCell(uv);
    if (uv.x > 2.) {
        let area = p.y*(1.-p.y);
        let arch = .023*area*(1.4-3.*p.y);
        return abs(p.x-arch) > area*(.14+1.61*(1.-p.y));
    }
    p = vec2f(abs(p.x), .8660254*(p.y-.3333333)+.022);
    let s = petalAxis(p);
    return dot(p,p) - s*s + .56*sq(s-.145) > .0125;
}

fn colorBloom(uv: vec2f, rgb: vec3f) -> vec3f {
    if (uv.x < 1. || uv.y < 1.) { return rgb; }
    if (uv.x > 3.) {
        if (uv.y >= 3.) { return rgb; }
        if (uv.y >= 2.) { return rgb*1.2; }
        let bough = (fract(uv)-vec2f(.5,.375))*4.;
        return rgb*(.681-.182*dot(bough,bough)+.283*forestGrain(bough)
                         +.306*noise2(bough*4.6+vec2f(3.49,2.82)));
    }
    var p = bloomCell(uv);
    if (uv.x > 2.) {
        let x = abs(p.x);
        let rib = max(0.,1.-71.*x);
        let lateral = abs(fract(6.8*p.y-1.74*x-3.1*x*x)-.5);
        let vein = .09*max(0.,1.-12.*lateral);
        let tint = .897 + .392*p.y - .36*x + .119*p.x + .238*rib + vein;
        return rgb*tint*vec3f(1.087,.989,.924);
    }
    p = vec2f(abs(p.x), .8660254*(p.y-.3333333)+.022);
    let s = petalAxis(p);
    let r = dot(p,p);
    let core = max(0.,1.-r*25.);
    let ridge = 1.078 - min(.29,19.*(r-s*s));
    let silk = rgb * (vec3f(1.045,1.20,1.15) - core*vec3f(.18,.842,.716));
    return mix(silk*ridge, vec3f(.74,.292,.064), max(0.,1.-r*870.));
}

@fragment fn shade(i: Varying) {
    let uv = vec2f(i.uv.x, 1.-i.uv.y);
    let dx = dpdx(uv);
    let dy = dpdy(uv);
    if (isFoliage(i32(i.layer.z+.5)) && discardBloom(i.uv)) { discard; }
    if (abs(i.layer.z-6.) < .4 && i.layer.w > .5) {
        let alpha = textureSampleGrad(maps, linearSampler, uv, i32(i.layer.w)-1, dx, dy).a;
        if (alpha < .38) { discard; }
    }
}

fn lamp(v: vec3f, n: vec3f, color: vec3f, size: f32) -> vec3f {
    let r2 = dot(v,v);
    let cosine = sat(dot(v,n) * inverseSqrt(max(1e-18,r2)));
    return color * ((.33 + .67*cosine) / (.01 + size*size + r2));
}

fn interior(p: vec3f, n: vec3f) -> vec3f {
    let time = u.eye.w;
    var c = vec3f(0.);
    if (p.x < -140.) {
        c += lamp(vec3f(-151.548,119.917,.835)-p, n, vec3f(1.,.437,.083)*.221*
                  (1.-smoothstep(5678.,5693.,time*24.)), .07);
        c += lamp(vec3f(-149.3,119.18,2.1)-p, n, vec3f(.67,.79,1.15)*2.2, 1.51);
    } else if (p.x < -90.) {
        c += lamp(vec3f(-113.8,116.4,4.)-p, n, vec3f(1.,.834,.681)*5., 1.6);
    } else if (p.y > 38. && p.y < 67. && abs(p.x+.3) < 5.5 && p.z < 8.1) {
        c += lamp(vec3f(1.5,39.34,2.67)-p, n, vec3f(.724,.904,1.)*2.64, 2.);
        c += lamp(vec3f(-.3,48.4,2.75)-p, n, vec3f(.65,.42,.196)*2., 3.8);
        c += lamp(vec3f(-.24,62.17,5.4)-p, n, vec3f(.43,.715,1.04)*3.1, 2.5);
    } else if (p.y > 108. && p.y < 160.) {
        let night = 1.-smoothstep(.065,.54,u.light.w);
        c += lamp(vec3f(-9.16,119.65,2.36)-p, n, vec3f(1.,.82,.595)*(.25+u.light.w*3.24), 1.45);
        if (night > .001) {
            let flutter = night*(1.+.045*sin(23.*time)+.025*sin(42.1*time));
            c += lamp(vec3f(-7.533,121.065,.622)-p, n, vec3f(1.,.418,.089)*flutter*.41, .085);
            c += lamp(vec3f(-7.62,120.31,1.32)-p, n, vec3f(1.,.518,.175)*night*.78, .78);
            c += lamp(vec3f(-6.4,122.96,2.09)-p, n, vec3f(.55,.706,.94)*night*2.1, 1.4);
            c += lamp(vec3f(6.759,120.642,2.23)-p, n, vec3f(1.,.391,.101)*.75*flutter, .42);
            c += lamp(vec3f(5.11,123.14,1.43)-p, n, vec3f(1.,.316,.063)*.39*flutter, .31);
        }
    }
    return c;
}

@fragment fn paint(i: Varying) -> @location(0) vec4f {
    let p = i.P;
    let k = i32(i.layer.z+.5);
    let st = vec2f(i.uv.x, 1.-i.uv.y);
    // Derivatives are defined across the entire quad, before either discard
    // or per-material control flow. Explicit gradients retain mip filtering.
    let dx = dpdx(st);
    let dy = dpdy(st);
    let px = dpdx(p);
    let py = dpdy(p);
    if (u.other.z == 2. && p.z < u.other.x) { discard; }
    let leaf = isFoliage(k);
    if (leaf && discardBloom(i.uv)) { discard; }

    let ray = p-u.eye.xyz;
    let dist = length(ray);
    let d = ray / max(.00001,dist);
    let norm = unit3(i.N);
    let n = select(norm, -norm, dot(d,norm)>0.);
    var c = i.albedo;
    var rough = i.layer.x;
    if (i.layer.w > 0.) {
        let index = i32(i.layer.w)-1;
        if (i.layer.y < 0.) {
            // World-space triplanar rock textures. n^6 without a vector pow.
            let factor = vec3f(-i.layer.y, i.layer.y, i.layer.y);
            let v = p*factor;
            let gx = px*factor;
            let gy = py*factor;
            let n2 = n*n;
            let n6 = n2*n2*n2;
            let w = n6 / max(.0001,n6.x+n6.y+n6.z);
            c *= w.x*textureSampleGrad(maps, linearSampler, vec2f(-v.y,v.z), index, vec2f(-gx.y,gx.z), vec2f(-gy.y,gy.z)).rgb
               + w.y*textureSampleGrad(maps, linearSampler, v.xz, index, gx.xz, gy.xz).rgb
               + w.z*textureSampleGrad(maps, linearSampler, v.xy, index, gx.xy, gy.xy).rgb;
        } else {
            let tex = textureSampleGrad(maps, linearSampler, st, index, dx, dy);
            if (tex.a < .38) { discard; }
            c *= tex.rgb;
        }
    }

    if(INK){
        let field=inkSubject(c,p,n,d,i.layer,interior(p,n),shadeLight(p,n),i.local);
        let airLength=select(dist,dist*sat((p.z-u.other.x)/max(.001,p.z-u.eye.z)),u.other.z==2.);
        return vec4f(inkAir(field,p,airLength),inkEdge(i32(i.layer.z+.5)));
    }
    if(QICHUN){
        if(leaf){c=colorBloom(i.uv,c);}
        let field=springSubject(c,p,n,d,i.layer,interior(p,n),shadeLight(p,n),i.local);
        let airLength=select(dist,dist*sat((p.z-u.other.x)/max(.001,p.z-u.eye.z)),u.other.z==2.);
        return vec4f(springHaze(field,p,d,airLength),1.);
    }
    let q = i.local.xy + i.local.zz*vec2f(.393,.822);
    let skin = k == 5;
    switch k {
        case 1: {
            c = colorBloom(i.uv,c) * select(vec3f(.82,.84,.77), vec3f(.97,.756,.839), c.r > c.g*1.12);
        }
        case 4: {
            c = colorBloom(i.uv,c);
            c *= mix(vec3f(.52,.61,.56), vec3f(1.04,1.,.89), fbm(p.xy*.61)) *
                 (.61+.39*smoothstep(0.,.28,i.local.z));
        }
        case 19: { c = colorBloom(i.uv,c); }
        case 3: {
            c = mix(vec3f(.017,.042,.024), vec3f(.12,.161,.081), fbm(q*.089)) * (.61+.8*noise2(q*.88));
        }
        case 8: {
            c *= .71 + .38*fbm(i.uv*72.) + .12*sin(i.uv.x*921.+17.*noise2(i.uv*33.));
        }
        case 9: {
            if ((abs(p.x)<14. && p.y<47.) || (p.x < -11. && p.y>84. && p.y<110.)) {
                let wet = 1. - smoothstep(.014,.22,p.z+.064*(noise2(q*.86)-.41));
                c *= 1.-.27*wet;
                rough = mix(rough,.29,wet);
            }
        }
        case 16: { c *= .66+.53*fbm(q*3.1)+.14*noise2(q*231.); }
        case 17, 18, 10: { c *= .72+.48*noise2(q*vec2f(236.,47.)); }
        case 26: { c *= .65+.54*fbm(q*1.04); }
        case 20, 21: {
            var foam = 1.;
            if (k == 20) { foam = .66*noise2(p.xz*31. + vec2f(0.,u.eye.w*3.8)); }
            c = mix(vec3f(.049,.123,.11), vec3f(.396,.539,.476), foam);
        }
        default: {}
    }

    let nd = dot(n,u.sun.xyz);
    let nv = sat(-dot(n,d));
    let flower = k==1 && c.r>c.g*1.12;
    let transmit = select(.45,.62,flower);
    let diffuse = select(select(sat(nd), sat((nd+.31)/1.31), skin),
                         .072+.69*sat(nd)+transmit*sat(-nd), leaf);
    let vis = shadeLight(p,n);
    if (flower) {
        c *= mix(vec3f(1.12,.98,.98),vec3f(.88,.78,.81),smoothstep(.25,.88,vis));
    }
    let shadowXY = p.xy-p.z*u.sun.xy/max(.43,u.sun.z)+vec2f(-.48,.253)*u.eye.w;
    let passing = smoothstep(.54,.72,fbm(shadowXY*.043));
    let direct = u.light.rgb * (u.sun.w*.3183*vis)*mix(1.,1.33-.46*passing,smoothstep(.35,.64,u.light.w));
    var indirect = mix(vec3f(.237,.196,.144), vec3f(.67,.789,.941), .5+.5*n.z)*u.light.w;
    indirect *= select(mix(.72,1.,vis), .85, leaf);
    if (k == 19 || k == 3) { indirect *= .71; }
    if (skin) {
        let key = select(vec3f(-.68,-.56,.51),vec3f(.59,.67,.48),p.y<118.);
        indirect += (vec3f(.132,.083,.055)+vec3f(.381,.301,.241)*sat(dot(n,key)))*u.light.w;
        if (p.y>118. && p.x> -13.) {
            let edge=unit3(vec3f(-5.96,122.62,2.12)-p);
            indirect += vec3f(.18,.214,.28)*u.light.w*sat(dot(n,edge));
        }
    }
    if (p.y > 38. && p.y < 66. && abs(p.x) < 6. && p.z < 8.) { indirect *= .39; }
    if (p.y>86. && p.x> -48. && p.z<5.){
        let side = sat(dot(n,normalize(vec3f(.43,-.86,.32))));
        let shore = 1.-smoothstep(4.,7.3,length(p.xy-vec2f(-25.73,97.8)));
        indirect += (vec3f(.239,.321,.478)*u.light.w + vec3f(.51,.46,.351)*side*u.sun.w*.126)*shore;
        indirect += vec3f(.162,.135,.097)*u.light.w*(.33+.67*side)*smoothstep(106.,111.,p.y);
    }
    var result = c * (indirect + direct*diffuse + interior(p,n));
    let spec = pow(sat(dot(n,unit3(u.sun.xyz-d))), mix(243.,12.,rough));
    result += direct * spec * select(.013+.108*sq(1.-rough), .014, leaf);
    if (k == 6 || k == 25 || k == 23 || k == 26) {
        let scale = select(select(select(.8,.23,k==26),.63,k==23),1.21,k==25);
        let catchlight = sat(dot(n,unit3(vec3f(-.45,-.6,.74)-d)));
        result += scale*u.light.w*vec3f(.82,.91,1.)*pow(catchlight,select(95.,221.,k==25));
    }
    if (k == 8 || k == 10 || k == 18 || skin) {
        result += vec3f(.86,.91,1.)*u.light.w*.046*sq(1.-nv)*(1.-nv);
    }
    if (k == 27 || k == 22) {
        result = mix(vec3f(.26,.41,.4)*u.light.w, sky(reflect(d,n)), .2+.8*sq(1.-nv)) + direct*spec*.6;
    }
    if (k == 14) { result += c*(.02+.91*(1.-smoothstep(.11,.56,u.light.w)))*i.layer.y; }
    else if (k == 15) { result += c*(.89+.15*sin(23.*u.eye.w))*max(2.,i.layer.y); }
    else { result += c*max(0.,i.layer.y); }
    if(RAIN){result=stormCoat(result,p,d,n,k,vis);}
    // The mirror ray only travels through air between the surface and
    // the reflected object. 'water' accounts for the other segment.
    let airDist = select(dist,dist*sat((p.z-u.other.x)/max(.001,p.z-u.eye.z)),u.other.z==2.);
    return vec4f(haze(result,p,d,airDist),1.);
}

@fragment fn water(i: Varying) -> @location(0) vec4f {
    let p = i.P;
    let time = u.eye.w;
    let boat = u.boat;
    let ray = p - u.eye.xyz;
    let dist = length(ray);
    let d = ray / max(.00001, dist);
    let uv = i.clip.xy / u.viewport.xy;
    let flow = currentAt(p,boat);
    var slope = flow.xy;
    var foam = flow.z;
    for (var j = 0u; j < 10u; j++) {
        let tap = u.taps[j];
        let dt = tap.w;
        if (tap.z <= 0. || dt >= 1.63) { continue; }
        let r = p.xy-tap.xy;
        let r2 = dot(r,r);
        // At the end of the tap lifetime the wavefront is still within
        // 1.03 m. Omit only the negligible outer tail of the Gaussian.
        if (r2 > 3.61) { continue; }
        let radius = sqrt(r2);
        let ring = radius - .63*dt + .018*(noise2(p.xy*9.-vec2f(dt*.08))-.5);
        let a = tap.z*(1.-smoothstep(.57,1.63,dt));
        let h = .31*cos(61.*ring)*exp(-sq(ring/(.058+.088*dt)));
        slope += r/max(.006,radius)*a*h/(1.+2.23*dt);
        foam += a*noise2(p.xy*113.+vec2f(dt*4.))*exp(-14.*abs(radius-.028)-5.82*dt);
    }
    if(RAIN){slope+=rainRipples(p.xy,dist);}
    let n = unit3(vec3f(-slope,1.));
    let angle = sat(dot(-d,n));
    let edge = 1.-angle;
    let fresnel = .022+.978*sq(sq(edge))*edge;
    // Both captures have their first row at the top. The mirror view
    // already flips world Z, so only the displacement's Y sign changes.
    let delta = -slope*vec2f(.19,.36);
    let reflectedUV = clamp(uv+delta, vec2f(.001), vec2f(.999));
    let reflected = textureSampleLevel(reflection,clamped,reflectedUV,0.).rgb;
    var refr = clamp(uv-delta*.39, vec2f(.001), vec2f(.999));
    let here = distanceZ(i.clip.z);
    var back = readDepth(refr);
    if (back < here) {
        refr = uv;
        back = readDepth(uv);
    }
    let depth = clamp((back-here)*max(.37,angle),0.,4.);
    let stone = textureSampleLevel(baseMap,clamped,refr,0.).rgb;
    let vis = shadeLight(p,n);
    let rgb = studioWater(p,d,n,stone,reflected,depth,angle,fresnel,vis,foam);
    return vec4f(haze(rgb,p,d,dist),select(1.,.36,INK));
}

fn lum(c: vec3f) -> f32 { return dot(c,vec3f(.2126,.7152,.0722)); }

// Precomputed 12-point golden-angle spiral, with screen Y reversed.
// The depth-aware focus kernel and contact occlusion share the same taps.
const aperture = array<vec2f,12>(
    vec2f(.28867513, 0.),
    vec2f(-.30102869, -.27576873),
    vec2f(.04370964, .49808580),
    vec2f(.35128678, -.45818220),
    vec2f(-.63563127, .11242575),
    vec2f(.59661896, .37953368),
    vec2f(-.19826177, -.73758091),
    vec2f(-.37634539, .72459010),
    vec2f(.81348378, -.29705915),
    vec2f(-.84379806, -.34833628),
    vec2f(.40577364, .86718765),
    vec2f(.29931776, -.95415349),
);

@fragment fn finish(i: Quad) -> @location(0) vec4f {
    let st = i.st;
    let z = readDepth(st);
    let source = textureSampleLevel(baseMap,clamped,st,0.);
    var c = source.rgb;
    let lens = u.lens;
    let focal = .001*lens.x;
    let size = sq(focal)/max(.01,lens.z*(lens.y-focal))*abs(1.-lens.y/z)*u.viewport.x/.072;
    let radius = select(clamp(.683+.72*size,.76,9.),clamp(.7+.46*size+.54*(1.-source.a),.77,4.),INK);
    let zone = clamp(.12*z,.008,.25);
    let invSize = vec2f(1.) / u.viewport.xy;
    let invZ = 1./z;
    var weight = 1.;
    var ao = 0.;
    var edge = 0.;
    for (var k = 0u; k < 12u; k++) {
        let v = aperture[k]*invSize;
        let sampleUV = st + v*radius;
        let z1 = readDepth(sampleUV);
        if(INK){
            let farther = readDepth(st+v*clamp(.00076*u.viewport.x,1.08,2.6));
            edge+=smoothstep(.028,.154,(farther-z)*invZ);
        }
        let w = 1.-.91*smoothstep(.02,.14,abs(z-z1)*invZ);
        c += textureSampleLevel(baseMap,clamped,sampleUV,0.).rgb*w;
        weight += w;
        let dd = z-readDepth(st+v*10.);
        ao += smoothstep(zone*.06,zone*.36,dd)*(1.-smoothstep(zone,zone*3.,dd));
    }
    if(INK){return vec4f(inkPrint(c/weight,st*u.viewport.xy,ao,edge,z,source.a,size*1920./u.viewport.x),1.);}
    let center = st-vec2f(.5);
    var plate = c/weight;
    if(RAIN && u.weather.x>.008){
        let pos = u.inv * vec4f(center*vec2f(2.,-2.),.85,1.);
        let axis = u.inv * vec4f(0.,0.,.85,1.);
        let ray = unit3(pos.xyz/pos.w-u.eye.xyz);
        let front = unit3(axis.xyz/axis.w-u.eye.xyz);
        plate=showers(plate,ray,z/max(.1,dot(front,ray)),lens,u.viewport.x);
    }
    return vec4f(studioGrade(plate,dot(center,center),lens.w,ao),1.);

}
`,Yn=new L().set(1,0,0,0,0,1,0,0,0,0,.5,.5,0,0,0,1),Xn=e=>Yn.clone().multiply(e),Zn=`rgba16float`,Qn=`depth32float`,$n=`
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
  }`;async function er(e,t){let n=u(t),r=`rgba8unorm-srgb`,i=e.createTexture({label:`染料与纹理`,size:[768,768,Math.max(1,n.length)],format:r,mipLevelCount:10,usage:GPUTextureUsage.TEXTURE_BINDING|GPUTextureUsage.COPY_DST|GPUTextureUsage.RENDER_ATTACHMENT}),a=e.createShaderModule({code:$n}),o=await e.createRenderPipelineAsync({layout:`auto`,vertex:{module:a,entryPoint:`main`},fragment:{module:a,entryPoint:`downsample`,targets:[{format:r}]}}),s=e.createSampler({magFilter:`linear`,minFilter:`linear`}),c=(e,t)=>i.createView({dimension:`2d`,baseArrayLayer:e,arrayLayerCount:1,baseMipLevel:t,mipLevelCount:1});for(let t=0;t<n.length;t+=6){let r=await Promise.all(n.slice(t,t+6).map(e=>createImageBitmap(e,{premultiplyAlpha:`none`,colorSpaceConversion:`none`}))),a=e.createCommandEncoder();for(let[n,l]of r.entries()){let r=t+n;e.queue.copyExternalImageToTexture({source:l},{texture:i,origin:[0,0,r]},[768,768]),l.close();let u=c(r,0);for(let t=1;t<10;t++){let n=c(r,t),i=a.beginRenderPass({colorAttachments:[{view:n,loadOp:`clear`,storeOp:`store`}]});i.setPipeline(o),i.setBindGroup(0,e.createBindGroup({layout:o.getBindGroupLayout(0),entries:[{binding:0,resource:u},{binding:1,resource:s}]})),i.draw(3),i.end(),u=n}}e.queue.submit([a.finish()])}return i.createView({dimension:`2d-array`})}function tr(e){let{VERTEX:t,FRAGMENT:n}=GPUShaderStage,r=t=>e.createBindGroupLayout({entries:t.map(([e,t],n)=>({binding:n,visibility:e,...t}))}),i={buffer:{type:`read-only-storage`}},a={texture:{sampleType:`depth`}},o=r([[n|t,{buffer:{type:`uniform`}}],[t,i],[t,i],[t,i],[n,{texture:{viewDimension:`2d-array`}}],[n,{sampler:{}}]]),s=r([[n,a],[n,{sampler:{type:`comparison`}}]]),c=r([[n,{texture:{}}],[n,{texture:{}}],[n,a],[n,{sampler:{}}]]),l=(t,n)=>e.createBindGroup({layout:t,entries:n.map((e,t)=>({resource:e,binding:t}))}),u=e.createSampler({magFilter:`linear`,minFilter:`linear`});return{scene:o,light:s,plate:c,group:l,wrap:e.createSampler({magFilter:`linear`,minFilter:`linear`,mipmapFilter:`linear`,addressModeU:`repeat`,addressModeV:`repeat`}),compare:e.createSampler({compare:`less-equal`,magFilter:`linear`,minFilter:`linear`}),clamp:u}}async function nr(e,t,n,r){let i=e.createShaderModule({label:`武陵春 · 水光与材质`,code:`const QICHUN = `+(r===`petal`)+`;
const INK = `+(r===`ink`)+`;
const RAIN = `+(r===`rain`)+`;
`+qn+`
`+Jn+`
`+Pn}),a=(await i.getCompilationInfo()).messages.filter(e=>e.type===`error`);if(a.length)throw Error(a.map(e=>e.lineNum+` `+e.message).join(`
`));let o=[{arrayStride:20,attributes:[{shaderLocation:0,format:`uint16x4`,offset:0},{shaderLocation:1,format:`snorm8x4`,offset:8},{shaderLocation:2,format:`unorm8x4`,offset:12},{shaderLocation:3,format:`float16x2`,offset:16}]}],s=(t,r,a=!1,s=!0)=>{let c=t===`finish`?n:Zn;return e.createRenderPipelineAsync({label:t,layout:e.createPipelineLayout({bindGroupLayouts:r}),vertex:{module:i,entryPoint:a?`screen`:`vertex`,buffers:a?[]:o},fragment:{module:i,entryPoint:t,targets:t===`shade`?[]:[{format:c}]},depthStencil:s?{format:Qn,depthCompare:`less-equal`,depthWriteEnabled:!a}:void 0,primitive:{topology:`triangle-list`,cullMode:`none`}})},c=[t.scene,t.light],l=[...c,t.plate],[u,d,f,p,m]=await Promise.all([s(`shade`,[t.scene]),s(`paint`,c),s(`dome`,c,!0),s(`water`,l),s(`finish`,l,!0,!1)]);return{shade:u,paint:d,sky:f,river:p,grade:m}}function rr(e,t){let n=0,r=0,i=0;for(let e of t.items)e.baseVertex=n,n+=e.n,e.baseIndex=r,r+=e.indices.byteLength/(e.long?4:2),e.deformOffset=e.morph?i+1:0,e.morph&&(i+=e.n*6);let a=e.createBuffer({size:n*20,usage:GPUBufferUsage.VERTEX,mappedAtCreation:!0}),o=e.createBuffer({size:r*4,usage:GPUBufferUsage.INDEX,mappedAtCreation:!0}),s=new Uint8Array(a.getMappedRange()),c=new Uint32Array(o.getMappedRange());for(let e of t.items){let{long:t,indices:n}=e,r=t?Uint32Array:Uint16Array;s.set(e.vertices,e.baseVertex*20),c.set(new r(n.buffer,n.byteOffset,n.byteLength/(t?4:2)),e.baseIndex);for(let n of e.ranges)n.start=e.baseIndex+n.at/(t?4:2);e.vertices=e.indices=null}o.unmap(),a.unmap();let l=t=>e.createBuffer({size:Math.max(16,t),usage:GPUBufferUsage.STORAGE|GPUBufferUsage.COPY_DST}),u=l(i*4),d=l(t.raw.material.byteLength);e.queue.writeBuffer(d,0,t.raw.material);let f=new Float32Array(i);t.uploadShape=t=>{let[n,r]=t.arrays,i=t.deformOffset-1;for(let e=0,t=i;e<n.length;e+=3,t+=6)f[t]=n[e],f[t+1]=n[e+1],f[t+2]=n[e+2],f[t+3]=r[e],f[t+4]=r[e+1],f[t+5]=r[e+2];e.queue.writeBuffer(u,i*4,f,i,t.n*6)};let p=new Float32Array(t.capacity*20);function m(t,n){let r=e.createBuffer({size:544,usage:GPUBufferUsage.UNIFORM|GPUBufferUsage.COPY_DST}),i=l(p.byteLength);return{camera:r,models:i,bind:n.group(n.scene,[...[r,i,d,u].map(e=>({buffer:e})),t,n.wrap])}}function h(n,r,i,s=!1){let{draws:c,cursor:l}=t.gather(i,s);if(!l)return;let{mtx:u}=t;n.setVertexBuffer(0,a),n.setIndexBuffer(o,`uint32`);for(let{o:e,count:t,first:r,range:i}of c){for(let n=r;n<r+t;n++){let t=n*20;for(let e=0;e<12;e++)p[t+e]=u[n*12+e];p[t+12]=e.offset[0],p[t+13]=e.offset[1],p[t+14]=e.offset[2],p[t+15]=e.baseVertex,p[t+16]=e.extent[0],p[t+17]=e.extent[1],p[t+18]=e.extent[2],p[t+19]=e.deformOffset}n.drawIndexed(i.len,t,i.start,e.baseVertex,r)}e.queue.writeBuffer(r.models,0,p,0,l/12*20)}return{draw:h,layer:m}}function ir(e,t,n,r=!1){let i=[t,n],a=t=>e.createTexture({size:i,format:t,usage:GPUTextureUsage.COPY_SRC|GPUTextureUsage.COPY_DST|GPUTextureUsage.TEXTURE_BINDING|GPUTextureUsage.RENDER_ATTACHMENT}),o=r?null:a(Zn),s=a(Qn),c=o?.createView(),l=s.createView();function u(e,t=`clear`){return e.beginRenderPass({colorAttachments:c?[{view:c,loadOp:t,storeOp:`store`}]:[],depthStencilAttachment:{view:l,depthLoadOp:t,depthStoreOp:`store`,depthClearValue:1}})}function d(e,t){e.copyTextureToTexture({texture:o},{texture:t.color},i),e.copyTextureToTexture({texture:s},{texture:t.depth},i)}return{color:o,depth:s,rgb:c,z:l,pass:u,copy:d,dispose(){o?.destroy(),s.destroy()}}}function ar(e,t,n,r,i,a,o){let s=o.shadowSize,c=ir(n,s,s,!0),l=a.group(a.light,[c.z,a.compare]),u=rr(n,o),d=Array.from({length:4},()=>u.layer(r,a)),f=new Float32Array(136),p=0,m=0,h,g,_,v,y;function b(t,r){(t!==p||r!==m)&&(p=t,m=r,e.width=t,e.height=r,h?.dispose(),g?.dispose(),_?.dispose(),h=ir(n,t,r),g=ir(n,t,r),_=ir(n,Math.ceil(t*.53),Math.ceil(r*.53)),v=a.group(a.plate,[_.rgb,h.rgb,h.z,a.clamp]),y=a.group(a.plate,[_.rgb,g.rgb,g.z,a.clamp]))}function x(e,t){let{v:r}=o,i=Xn(t===1?o.light:t===2?o.mirror:o.vp);f.set(i.elements,0),f.set(Xn(o.light).elements,16),f.set(i.invert().elements,32),(t===2?o.mirrorEye:o.eye).toArray(f,48),f[51]=o.time,f.set(r.subarray(16,24),52),f.set(r.subarray(28,32),60),f.set([r[3],o.focus,r[11],r[15],p,m,...o.depth,o.plane,2*o.span/s,t,s],64),f.set(o.waves,76),f.set(o.weather,116),f.set(o.soles,120);let a=d[t];return n.queue.writeBuffer(a.camera,0,f),e.setBindGroup(0,a.bind),t!==1&&e.setBindGroup(1,l),a}function S(e,t,n){let r=t.pass(e),a=x(r,n);r.setPipeline(i.sky),r.draw(3),r.setPipeline(i.paint),u.draw(r,a,n),r.end()}return(r,a,s=1600)=>{let f=Math.max(1,e.clientWidth),p=Math.max(1,e.clientHeight),m=Math.min(devicePixelRatio||1,s/Math.max(f,p));b(Math.max(16,Math.round(f*m)),Math.max(16,Math.round(p*m))),o.update(r,f/p,a);let C=n.createCommandEncoder({label:`武陵春 · 一帧`}),w=c.pass(C),T=x(w,1);if(w.setPipeline(i.shade),u.draw(w,T,1),w.end(),o.overWater&&S(C,_,2),S(C,h,0),o.overWater){h.copy(C,g);let e=g.pass(C,`load`),t=x(e,3);e.setBindGroup(2,v),e.setPipeline(i.river),u.draw(e,t,0,!0),e.end()}let E=C.beginRenderPass({colorAttachments:[{view:t.getCurrentTexture().createView(),loadOp:`clear`,storeOp:`store`}]});return E.setPipeline(i.grade),E.setBindGroup(0,d[0].bind),E.setBindGroup(1,l),E.setBindGroup(2,o.overWater?y:v),E.draw(3),E.end(),n.queue.submit([C.finish()]),{faces:o.faces,calls:o.batches,eye:o.eye.toArray()}}}async function or(e,t,n){let r=await navigator.gpu.requestAdapter({powerPreference:`high-performance`});if(!r||r.info?.isFallbackAdapter)throw Error(`没有可用的 WebGPU 硬件`);let i=await r.requestDevice();try{let r=[];i.onuncapturederror=e=>{r.length<3&&(r.push(e.error.message),console.error(e.error.message))},i.pushErrorScope(`validation`);let a=navigator.gpu.getPreferredCanvasFormat(),o=tr(i),[s,c]=await Promise.all([nr(i,o,a,t.style),er(i,t.textures)]);n(.91,`textures`);let l=new Dn(t),u=e.getContext(`webgpu`);if(!u)throw Error(`浏览器无法建立 WebGPU 画布`);u.configure({device:i,format:a,alphaMode:`opaque`});let d=ar(e,u,i,c,s,o,l),f=await i.popErrorScope();if(f)throw Error(f.message);return n(1,`done`),{world:l,device:i,frame:d,name:`WebGPU`,warnings:r}}catch(e){throw i.destroy(),e}}var K=e=>document.querySelector(e),q=K(`#sound`),sr=K(`#time`),cr=K(`#chapters`),lr=K(`#preferences`),J=K(`#world`),Y=new URLSearchParams(location.search),ur={real:`武陵春`,petal:`绮春`,ink:`墨渡`,rain:`听雨`},dr={real:`reading`,ink:`reading`,petal:`petal`,rain:`rain`};async function fr(e,t){let n=`runtime/`+dr[e]+`.m4a?v=13`;q.getAttribute(`src`)===n&&q.readyState>=1||await new Promise((e,r)=>{let i=()=>{q.removeEventListener(`loadedmetadata`,a),q.removeEventListener(`error`,o)};function a(){i(),q.currentTime=yr(t,0,q.duration),e()}function o(){i(),r(Error(`朗读音轨未能载入，请重新加载。`))}q.addEventListener(`loadedmetadata`,a),q.addEventListener(`error`,o),q.src=n})}var pr=[...document.querySelectorAll(`[data-look]`)],X=pr.some(e=>e.dataset.look===Y.get(`style`)&&!e.hidden)?Y.get(`style`):`real`,mr=K(`#ink`),hr=window.WulingInk(mr),gr=()=>({x:0,y:0,yaw:0,pitch:0,zoom:1}),_r=e=>String(e).padStart(2,`0`),vr=e=>_r(Math.floor(e/60))+`:`+_r(Math.floor(e%60)),yr=(e,t,n)=>Math.min(n,Math.max(t,e)),br=[{width:896,detail:.39},{width:1152,detail:.56},{width:1440,detail:.74},{width:1664,detail:1},{width:1920,detail:1.21},{width:2400,detail:1.51}],xr={light:1,high:4,ultra:5},Sr=innerWidth<720?1:3,Cr=`auto`,wr=0,Z,Tr=!0,Q=!0,Er=!1,Dr,Or=-1,kr,$=gr(),Ar=!1,jr=0,Mr=0,Nr=0,Pr=0,Fr=0,Ir=new Map;try{let e=localStorage.getItem(`wuling-quality`);Object.hasOwn(xr,e)&&(Cr=e)}catch{}var Lr=()=>br[xr[Cr]??Sr];function Rr(){for(let e of lr.querySelectorAll(`[data-level]`)){let t=e.dataset.level===Cr;e.classList.toggle(`now`,t),e.setAttribute(`aria-pressed`,t),t&&(K(`#quality`).textContent=`画质 · `+e.querySelector(`b`).textContent)}Z&&(K(`#engine`).textContent=Z.name+`　·　`+J.width+` × `+J.height+(wr?`　·　`+Math.round(wr)+` 帧/秒`:``))}function zr(e){let t=e-jr;if(jr=e,t<3||t>350||document.hidden||q.paused||(Mr+=t,Nr++,Mr<760)||(wr=1e3*Nr/Mr,Mr=Nr=0,Cr!==`auto`))return;let n=Sr;wr<34&&Sr>0?(Sr=Math.max(0,Sr-(wr<21?2:1)),Pr=0):wr>=55&&Sr<4?++Pr>=6&&(Sr++,Pr=0):Pr=0,n!==Sr&&(jr=0,Q=!0)}function Br(){$=gr(),Q=!0}function Vr(){document.body.classList.remove(`idle`),clearTimeout(Dr),q.paused||(Dr=setTimeout(()=>document.body.classList.add(`idle`),2600))}function Hr(){K(`#go`).textContent=q.paused?q.ended?`重播`:Ar?`从头朗读`:q.currentTime<.1?`开始朗读`:`继续朗读`:`暂停`,K(`#audio`).textContent=q.muted?`开声`:`静音`,K(`#audio`).setAttribute(`aria-pressed`,q.muted),K(`#sub`).setAttribute(`aria-pressed`,Tr),K(`#sub`).textContent=Tr?`字幕`:`无字幕`,K(`#hint`).hidden=!Ar}async function Ur(){if(Z){(Ar||q.ended||q.currentTime>=247.99)&&Gr(0);try{await q.play()}catch(e){e.name!==`AbortError`&&(q.pause(),Hr())}}}function Wr(){q.paused?Ur():q.pause()}function Gr(e){Ar=!1,jr=Mr=Nr=0,q.currentTime=yr(Number(e)||0,0,247.999),Br(),Vr(),Hr()}K(`#go`).onclick=Wr,K(`#reset`).onclick=Br,K(`#audio`).onclick=()=>{q.muted=!q.muted,Hr()},K(`#sub`).onclick=()=>{Tr=!Tr,Q=!0,Hr()},K(`#full`).hidden=!document.fullscreenEnabled,K(`#full`).onclick=async()=>{document.fullscreenEnabled&&(document.fullscreenElement?await document.exitFullscreen():await document.documentElement.requestFullscreen())},document.addEventListener(`fullscreenchange`,()=>{K(`#full`).setAttribute(`aria-label`,document.fullscreenElement?`退出全屏`:`全屏`)}),q.onplay=q.onpause=q.onended=()=>{Hr(),Vr(),jr=0},q.onseeked=()=>{Q=!0},sr.oninput=()=>Gr(sr.value),document.querySelectorAll(`[data-t]`).forEach(e=>e.onclick=()=>{Gr(e.dataset.t),Ur()});function Kr(e){Er=!q.paused,q.pause(),e.showModal()}K(`#toc`).onclick=()=>{let e=viewingSections.findLastIndex(e=>e[0]<=q.currentTime+1e-4);[...K(`nav`).children].forEach((t,n)=>t.classList.toggle(`now`,n===e)),Kr(cr),K(`nav .now`)?.scrollIntoView({block:`center`})},viewingSections.forEach(([e,t,n])=>{let r=document.createElement(`button`);r.textContent=vr(e)+`　`+(n||t),r.onclick=()=>{Er=!1,cr.close(),Gr(e),Ur()},K(`nav`).appendChild(r)}),K(`#quality`).onclick=()=>{Rr(),Kr(lr)},lr.querySelectorAll(`[data-level]`).forEach(e=>e.onclick=()=>{Cr=e.dataset.level;try{localStorage.setItem(`wuling-quality`,Cr)}catch{}jr=Mr=Nr=Pr=0,Q=!0,Rr(),lr.close()});for(let e of[lr,cr])e.querySelector(`.close`).onclick=()=>e.close(),e.onclose=()=>{Er&&Ur(),Er=!1},e.onclick=t=>{t.clientX<e.getBoundingClientRect().left&&e.close()};var qr=e=>{$.zoom=yr($.zoom*e,.15,2.84),Q=!0};function Jr(){J.onpointerdown=e=>{J.setPointerCapture(e.pointerId),Ir.set(e.pointerId,[e.clientX,e.clientY,e.shiftKey||e.button===2]),K(`#hint`).hidden=!0},J.onpointerup=J.onpointercancel=J.onlostpointercapture=e=>Ir.delete(e.pointerId),J.oncontextmenu=e=>e.preventDefault(),J.onpointermove=e=>{let t=Ir.get(e.pointerId);if(!t)return;let n=(e.clientX-t[0])/J.clientWidth,r=(e.clientY-t[1])/J.clientHeight;if(Ir.size>1){let i=[...Ir.values()].find(e=>e!==t),a=Math.hypot(t[0]-i[0],t[1]-i[1]),o=Math.hypot(e.clientX-i[0],e.clientY-i[1]);a>3&&o>3&&qr(a/o),$.x-=n*.19,$.y+=r*.16}else t[2]?($.x-=n*.38,$.y+=r*.32):($.yaw-=n*3.4,$.pitch=yr($.pitch+r*1.62,-2.05,2.05));t[0]=e.clientX,t[1]=e.clientY,Q=!0},J.ondblclick=Br,J.onwheel=e=>{e.preventDefault(),qr(Math.exp(e.deltaY*.001*(e.deltaMode===1?18:1)))}}window.addEventListener(`resize`,()=>Q=!0);for(let e of[`pointermove`,`pointerdown`,`wheel`,`keydown`])document.addEventListener(e,Vr,{passive:!0});document.addEventListener(`keydown`,e=>{if(cr.open||lr.open||e.altKey||e.metaKey||e.ctrlKey||!Z)return;e.code===`Space`&&(e.preventDefault(),Wr()),(e.key===`ArrowLeft`||e.key===`ArrowRight`)&&(e.preventDefault(),Gr(q.currentTime+(e.key===`ArrowLeft`?-5:5)));let t=e.key.toLowerCase();t===`r`&&Br(),t===`h`&&document.body.classList.toggle(`idle`),t===`c`&&K(`#sub`).click(),t===`f`&&K(`#full`).click(),t===`m`&&K(`#audio`).click(),`wasd`.includes(t)&&($.x+=t===`a`?-.04:t===`d`?.04:0,$.y+=t===`w`?.04:t===`s`?-.04:0,Q=!0)}),document.addEventListener(`visibilitychange`,()=>{jr=0,Q=!0});function Yr(e){let t=q.currentTime;if(Q||Or!==t){zr(e);let n=Math.floor(t*24)+1,r=Math.floor(Or*24)+1;if(Or>=0&&n>r){for(let e of Z.world.raw.cuts)if(e>r&&e<=n){Br();break}}Or=t,Q=!1;let i=Lr();$.detail=i.detail;let a=yr(Number(Y.get(`width`))||i.width,320,3840);kr=Z.frame(t,$,a),sr.value=t;let o=vr(t)+` / 04:08`;K(`#stamp`).textContent!==o&&(K(`#stamp`).textContent=o,sr.setAttribute(`aria-valuetext`,o));let s=Tr&&captions.find(e=>e[0]<=t&&e[1]>t),c=s?s[2]:``;K(`#captions`).textContent!==c&&(K(`#captions`).textContent=c);let l=J.clientWidth,u=J.clientHeight,d=Math.min(devicePixelRatio||1,2160/Math.max(l,u)),f=Math.round(l*d),p=Math.round(u*d);(mr.width!==f||mr.height!==p)&&(mr.width=f,mr.height=p),Tr?hr.draw(t):hr.clear()}Fr=requestAnimationFrame(Yr)}function Xr(e){K(`progress`).value=e,K(`#progress`).textContent=(e<.76?`铺开山林与村舍`:`准备镜头与动作`)+`　`+Math.round(e*100)+`%`}function Zr(e){q.pause(),Qr(),K(`#loader`).hidden=!1,document.body.dataset.ready=`error`,K(`#progress`).textContent=String(e.message).slice(0,240),K(`#retry`).hidden=!1,console.error(e)}function Qr(){cancelAnimationFrame(Fr),Ir.clear();let e=J.cloneNode(!1);J.replaceWith(e),J=e,Z?.device?.destroy(),Z?.gl?.getExtension(`WEBGL_lose_context`)?.loseContext(),Z=null,Or=-1,Q=!0}async function $r(e,t){Z=await(t?or:Kn)(J,e,Xr),Q=!0,Hr(),Rr(),Yr(performance.now());let n=Z.gl?.getError();if(n)throw Error(`WebGL `+n);if(Z.device&&(await Z.device.queue.onSubmittedWorkDone(),Z.warnings.length))throw Error(Z.warnings[0]);let r=J,i=()=>{r===J&&Zr(Error(`图形设备暂不可用，请重新加载。`))};Z.gl&&J.addEventListener(`webglcontextlost`,i),Z.device&&Z.device.lost.then(e=>{e.reason!==`destroyed`&&i()}),Jr()}function ei(){let e=ur[X]+`　·　实时 3D`;document.title=`桃花源记 · `+e,document.body.dataset.style=X,K(`#brand`).textContent=e;let t=location.protocol===`file:`?`../index.html`:`../`;K(`#back`).href=K(`.loader-back`).href=t+`?style=`+X,location.protocol===`file:`&&(K(`#retry`).href=`../index.html`,K(`#retry`).textContent=`返回版本总览`),J.setAttribute(`aria-label`,ur[X]+`三维场景，拖动环顾，滚轮推拉`),pr.forEach(e=>e.setAttribute(`aria-pressed`,e.dataset.look===X))}function ti(){let e=new URL(location.href);e.searchParams.set(`style`,X),Ar?e.searchParams.delete(`t`):e.searchParams.set(`t`,q.currentTime.toFixed(3)),Tr?e.searchParams.delete(`sub`):e.searchParams.set(`sub`,`0`),q.muted?e.searchParams.set(`muted`,`1`):e.searchParams.delete(`muted`);try{history.replaceState(null,``,e.href)}catch{}}var ni=!1;async function ri(e){if(e===X||ni||!Z)return;ni=!0;let t=!q.paused;q.pause(),Qr(),jr=Mr=Nr=wr=Pr=0,K(`#loader`).hidden=!1,K(`#retry`).hidden=!0,document.body.dataset.ready=`loading`,X=e,ti(),Y.has(`check`)&&delete window.inspector,await ii(!0),ni=!1,t&&document.body.dataset.ready===`yes`&&await Ur()}for(let e of pr)e.onclick=()=>ri(e.dataset.look);async function ii(e=!1){try{ei(),Xr(0),J.dataset.style=X;let t=!!navigator.gpu&&Y.get(`gpu`)!==`gl`;if(!t&&!J.getContext(`webgl2`,{powerPreference:`high-performance`,antialias:!1,alpha:!1}))throw Error(`浏览器尚未启用图形加速，请打开 WebGL 2 后重试。`);let[n]=await Promise.all([c(document.body.dataset.folder,e=>Xr(e*.83),X),fr(X,q.currentTime)]);e||(q.muted=Y.get(`muted`)===`1`,Tr=Y.get(`sub`)!==`0`,Gr(Y.has(`t`)?Y.get(`t`):20.5),Ar=!Y.has(`t`));try{await $r(n,t)}catch(e){if(!t||Y.get(`gpu`)===`native`)throw e;console.warn(`WebGPU`,e),Qr(),await $r(n,!1)}K(`#loader`).hidden=!0,document.body.dataset.engine=Z.name,document.body.dataset.ready=`yes`,Y.has(`check`)&&(window.inspector={engine:Z,seek:Gr,style:X,stats:()=>({...kr,fps:wr,auto:Sr,quality:Cr})})}catch(e){Zr(e)}}ii()})();
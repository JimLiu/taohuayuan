uniform vec4 sun,light,weather;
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

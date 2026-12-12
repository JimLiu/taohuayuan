in vec3 P;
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

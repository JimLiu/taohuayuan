in vec3 P,N,albedo,local;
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

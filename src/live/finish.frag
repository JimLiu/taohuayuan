uniform sampler2D plate,zmap;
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

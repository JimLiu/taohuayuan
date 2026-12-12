layout(location=0) in vec4 coord;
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

#include <metal_stdlib>
#ifndef LANES
#define LANES 1
#endif
#if LANES != 1 && LANES != 2 && LANES != 4 && LANES != 8
#error Invalid subpixel lane count
#endif
#include <metal_raytracing>
using namespace metal;
using namespace metal::raytracing;
struct Vtx { packed_float3 p, n; float2 uv; packed_float3 c; uint material; };
struct Inst {packed_float3 a,b,c,d;uint flags,mask,j,mesh;};
struct Params {float4 eye,fwd,right,up,sun,color,film,motion;
#ifdef RAIN_STYLE
    float4 weather;
#endif
};
struct Maps {array<texture2d<float>,192> im;};
struct Surface {float3 p,n,g,col,local;float2 fabric;float dist,r,e,spread;int kind;};
struct World {
    constant float4 *pole;
    instance_acceleration_structure scene;
    device const Vtx *v; device const uint2 *meshes; device const Inst *inst;
    device const float4 *mats;
    constant Maps *maps;
};
#ifdef PETAL_STYLE
// Alternate lens, atmosphere and surface response for the independently
// modelled animated edition. All callbacks receive the same world-space rays.
float3 springSky(float3,constant Params&);
float3 springMist(float3,float3,float3,float,constant Params&);
float3 springShade(thread const World&,thread Surface&,float3,constant Params&,float3,float2);
float3 springWater(float3,float3,float3,float3,float,float,float,float,float,float,constant Params&);
float3 springPrint(float3);
#elif defined(YEAR_STYLE)
float3 yearSky(float3,constant Params&);
float3 yearMist(float3,float3,float3,float,constant Params&);
void yearTint(thread Surface&,constant Params&);
float3 yearWater(thread const World&,thread Surface&,float3,constant Params&,float,float3);
float3 yearPrint(float3,constant Params&);
#elif defined(RAIN_STYLE)
float3 rainSky(float3,constant Params&);
float3 rainMist(float3,float3,float3,float,constant Params&);
float3 rainCoat(thread const World&,thread const Surface&,float3,float3,float3,float,float,constant Params&);
float2 rainWake(float2,float,constant Params&);
float3 rainVeil(float3,float3,float,float3,constant Params&);
float3 rainPrint(float3,constant Params&);
#endif
float rnd(float2 p){
    float3 h=fract(p.xyx*float3(.1031,.1030,.0973));
    h+=dot(h,h.yzx+33.33f);
    return fract((h.x+h.y)*h.z);
}
float noise(float2 p){
    float2 f=fract(p),i=floor(p);
    f=f*f*(3.-2.*f);
    return mix(mix(rnd(i),rnd(i+float2(1,0)),f.x),mix(rnd(i+float2(0,1)),rnd(i+1.),f.x),f.y);
}
float fbm(float2 p) {
    return noise(p)*.54+noise(p*2.03)*.25+noise(p*4.17)*.14+noise(p*8.37)*.07;
}
// Integrate a low density plume in world coordinates only in front of
// the first intersection. Each smoke column starts at a real stove.
float smoke(float3 origin,float3 d,float dist,float t,float3 stove,bool vapor=false){
    // Normalise both a cooking pot and a chimney to the same volume.
    float scale=vapor?.107:1.;
    float3 v=(origin-stove)/scale;
    float ray=-dot(v.xy,d.xy)/max(.002f,dot(d.xy,d.xy));
    if(ray<0.||ray>dist/scale+4.||length(v.xy+d.xy*ray)>4.2)return 0.;
    float sum=0.;
    t=t*(vapor?1.24:.83)+stove.x*2.7;
    for(int i=0;i<32;i++){
        float travel=ray+(i-13)*.139;
        if(travel>=dist/scale||travel<0.)continue;
        float3 p=v+d*travel;
        if(p.z<.0||p.z>6.6)continue;
        float h=p.z;
        float r=(vapor?.42:.155)+h*.19;
        float2 bend=float2(.069*h*h,.073*h);
        float2 eddy=float2(.48*sin(h*2.-t*1.18)+.22*sin(h*3.6-t*1.91),.4*sin(t*1.48-h*1.54));
        p.xy-=bend+eddy*r;
        if(dot(p.xy,p.xy)>r*r*6.)continue;
        float n=fbm(float2(1.62*p.x+p.y*.43,h*1.42-t*.83));
        float m=fbm(float2(1.98*p.y-.28*p.x,h*1.21-t*.70+1.41*n));
        p.xy+=1.52*r*(float2(n,m)-.5);
        float w=exp(-1.72*dot(p.xy,p.xy)/(r*r));
        float detail=smoothstep(.24,.72,n*.57+.43*m);
        sum+=w*(.23+1.15*detail)*smoothstep(.0,.39,h)*(1.-smoothstep(.38,6.44,h))/r;
    }
    return saturate(sum*(vapor?.019:.016));
}
// All radiance is linear. The pixel filter, lens, sun, sky and shutter have
// independent sample dimensions. No depth-of-field blur on the composited image.
constant float PI = 3.14159265;
float sq(float x){return x*x;}
float fifth(float x){return x*x*x*x*x;}
float3 safe(float3 v){return v*rsqrt(max(1.e-25f,dot(v,v)));}
float3 ortho(float3 n){return safe(cross(abs(n.z)<.94f?float3(0,0,1):float3(0,1,0),n));}
float3 frame3(float3 n,float2 v,float z){
    float3 t=ortho(n);
    return t*v.x+cross(n,t)*v.y+z*n;
}
float2 circle(float2 u){
    float a=u.y*2.*PI;
    return sqrt(u.x)*float2(cos(a),sin(a));
}
// Integer scrambling avoids loss of randomness at long focal lengths.
uint mixBits(uint i){
    i^=i>>16; i*=0x7feb352du; i^=i>>15; i*=0x846ca68bu; i^=i>>16;
    return i;
}
float2 decorrelate(uint bits){
    return (float2(bits & 65535u,bits>>16)+.5f)/65536.;
}
float3 air(float3 d,constant Params &u) {
#ifdef PETAL_STYLE
    return springSky(d,u);
#elif defined(YEAR_STYLE)
    return yearSky(d,u);
#elif defined(RAIN_STYLE)
    return rainSky(d,u);
#else
    float az=saturate(dot(d,u.sun.xyz));
    float height=saturate(d.z);
    float day=smoothstep(.12,.55,u.color.w);
    float3 zenith=float3(.088,.236,.559);
    float3 rim=float3(1.056,1.24,1.47);
    float3 sky=mix(rim,zenith,1.-exp(-4.4*height));
    float t=u.film.z;
    // Directional cloud cover on a high layer of air. Both the direct view
    // and the ray reflected in the water read the same moving hemisphere.
    float2 q=d.xy/max(.08f,height+.018)*2.31+float2(.0152,-.0067)*t;
    float2 curl=float2(fbm(q*.82-3.3),fbm(q*.74+16.2))-.5;
    float base=fbm(q*1.05+curl*.92+13.2);
    float detail=fbm(q*4.6-.73*curl+float2(-.003*t,7.3));
    float high=fbm(q*float2(1.28,5.1)+float2(t*.028,.7));
    float weather=saturate(1.-u.sun.w*.23);
    float density=base*.84+.16*detail+weather*.122;
    float veil=smoothstep(.16,.95,high)*.245;
    float clouds=(smoothstep(.45,.78,density)*.94+veil)*smoothstep(.025,.255,height);
    float silver=(.68+.86*detail)*(1.-.39*smoothstep(.613,.77,density));
    float3 white=mix(float3(.92,1.36,2.31),float3(2.81,2.84,2.87),.38+.62*az);
    sky=mix(sky*(1.-.23*weather),white*silver,saturate(clouds)*.94);
    return sky*u.color.w*(.73+.67*day)+u.color.rgb*u.sun.w*
      (.008+.035*powr(az,6.)+.32*powr(az,68.)+8.4*powr(az,1121.))*(1.-.71*clouds);
#endif
}
// Exponential aerial perspective, deepening near standing water and behind
// ridges. Integrate density from the actual ray origin, including reflections.
float3 mist(float3 c,float3 p,float3 d,float dist, constant Params &u){
#ifdef PETAL_STYLE
    return springMist(c,p,d,dist,u);
#elif defined(YEAR_STYLE)
    return yearMist(c,p,d,dist,u);
#elif defined(RAIN_STYLE)
    return rainMist(c,p,d,dist,u);
#else
    float z0=p.z-d.z*dist;
    float damp=saturate(1.-u.sun.w*.215);
    float ground=exp(-max(0.f,.5*(p.z+z0))*.124);
    float density=.00161+.00094*ground+damp*.0091;
    if(p.x< -80.)density*=.75;
    float depth=max(.0f,dist-1.62)*density*(.141+.859*smoothstep(18.,114.,dist));
    if(dist>38.){
        float2 pos=p.xy*.016+float2(u.film.z*.005,-u.film.z*.002);
        float vapor=smoothstep(.29,.77,fbm(pos));
        depth+=smoothstep(38.,167.,dist)*(.09+.43*vapor)*exp(-.073*max(0.f,p.z));
    }
    // As the route is lost, a bank of cold stream mist closes in at
    // real depth. Reflected and direct sightlines follow the same density.
    if(u.film.z>=218.64&&u.film.z<5386.5/24.&&p.y<10.){
        float strength=smoothstep(218.69,224.2,u.film.z);
        strength*=1.-.273*(1.-smoothstep(14.,30.,dist))*(1.-smoothstep(221.8,223.8,u.film.z));
        float2 mid=p.xy-.41*d.xy*dist;
        float2 shift=mid*.089+float2(-.113,.041)*u.film.z;
        float layer=.44+1.08*fbm(shift);
        depth+=strength*.104*max(0.f,dist-1.2)*layer*exp(-.105*max(.0f,.6*p.z+.4*z0));
    }
    float cosA=dot(d,u.sun.xyz);
    float3 light=float3(.423,.678,.99)*u.color.w+u.color.rgb*u.sun.w*(.018+.159*powr(saturate(cosA),3.2));
    float groundBank=exp(-.334*max(.0f,.7*p.z+.3*z0));
    if(dist>11.&&p.x> -75.){
        float2 x=p.xy-d.xy*dist*.49+float2(.11,-.039)*u.film.z;
        float band=smoothstep(.48,.74,fbm(x*.061));
        depth+=groundBank*band*smoothstep(12.,56.,dist)*.049;
    }
    // The air in the gap immediately above the open pond is clearer than
    // the valley behind it. Smooth edges keep long-lens passes continuous.
    float gap=1.-smoothstep(10.,28.,length(p.xy-float2(-25.6,97.9)));
    depth*=1.-.67*gap*smoothstep(23.,40.,dist);
    return mix(c,light,1.-exp(-depth));
#endif
}
constexpr sampler smp(coord::normalized,address::repeat,filter::linear,mip_filter::linear);
bool hit(thread const World &w,float3 o,float3 d,float size,uint mask,thread Surface &s,float far=1300.) {
    intersector<triangle_data,instancing> tracer;
    tracer.assume_geometry_type(geometry_type::triangle);
    tracer.force_opacity(forced_opacity::opaque);
    float near=.00022;
    for(int k=0;k<12;k++){
        auto h=tracer.intersect(ray(o,d,near,far),w.scene,mask);
        if(h.type==intersection_type::none)return false;
        Inst obj=w.inst[h.instance_id];
        uint id=(w.meshes[obj.mesh].x+h.primitive_id)*3;
        Vtx a=w.v[id], b=w.v[id+1], c=w.v[id+2];
        float2 bc=h.triangle_barycentric_coord;
        float f=1.-bc.x-bc.y;
        float4 m=w.mats[a.material];
        s.kind=int(m.z); s.e=max(.0f,m.y); s.r=m.x;
        s.p=o+d*h.distance;
        s.local=float3(a.p)*f+float3(b.p)*bc.x+float3(c.p)*bc.y;
        s.dist=h.distance;
        s.fabric=a.uv*f+b.uv*bc.x+c.uv*bc.y;
        s.spread=s.dist*size;
        s.col=float3(a.c)*f+float3(b.c)*bc.x+float3(c.c)*bc.y;
        float3 n=float3(a.n)*f+float3(b.n)*bc.x+float3(c.n)*bc.y;
        float3x3 r=float3x3(obj.a,obj.b,obj.c);
        n=safe(r*(n/max(float3(dot(r[0],r[0]),dot(r[1],r[1]),dot(r[2],r[2])),float3(1e-10))));
        float3 e1=r*(float3(b.p)-float3(a.p)),e2=r*(float3(c.p)-float3(a.p));
        float3 gn=safe(cross(e1,e2));
        if(dot(gn,d)>0)gn=-gn;
        if(dot(n,gn)<0.)n=-n;
        if(dot(n,n)<.5)n=gn;
        s.g=gn;
        if(m.w>0.&&m.y<0.){
            const uint map=uint(m.w)%64;
            float3 q=s.p*(-m.y);
            float3 weights=n*n;
            weights*=weights;
            weights/=max(.0001f,weights.x+weights.y+weights.z);
            float lod=max(.0f,log2(max(.5f,w.maps->im[map].get_width()*s.spread*(-m.y)))-.33);
            float3 tint=0.,arm=0.,dn=0.;
            for(int k=0;k<3;k++){
                if(weights[k]<.0005)continue;
                float2 uv=k==0?q.yz:k==1?q.xz:q.xy;
                uv.y=1.-uv.y;
                tint+=weights[k]*w.maps->im[map].sample(smp,uv,level(lod)).rgb;
                if(m.w>64.){
                    arm+=weights[k]*w.maps->im[map+128].sample(smp,uv,level(lod)).xyz;
                    float3 norm=w.maps->im[map+64].sample(smp,uv,level(lod)).xyz*2.-1.;
                    dn+=weights[k]*(k==0?float3(0.,norm.xy):k==1?float3(norm.x,0.,norm.y):float3(norm.xy,0.));
                }
            }
            s.col*=tint;
            if(m.w>64.){
                n=safe(n+.82*(dn-dot(n,dn)*n));
                s.col*=.53+.47*arm.r;
                s.r=clamp(.21*s.r+.79*arm.g,.17,.98);
            }
        }else if(m.w>0.){
            const uint map=uint(m.w)%64;
            float2 uv=s.fabric;
            const float2 st=float2(uv.x,1.-uv.y);
            float2 t1=b.uv-a.uv,t2=c.uv-a.uv;
            float det=t1.x*t2.y-t1.y*t2.x;
            float area=length(cross(e1,e2));
            float ratio=sqrt(abs(det)/max(1.e-12f,area));
            float footprint=float(w.maps->im[map].get_width())*s.spread*ratio;
            float lod=max(.0f,log2(max(.5f,footprint))-.31);
            float4 tex=w.maps->im[map].sample(smp,st,level(lod));
            if(tex.w<.38){near=h.distance+.00004;continue;}
            s.col*=tex.xyz/max(.40f,tex.w);
            if(m.w>64.&&abs(det)>1.e-10){
                float3 norm=w.maps->im[map+64].sample(smp,st,level(lod)).xyz*2.-1.;
                float3 arm=w.maps->im[map+128].sample(smp,st,level(lod)).xyz;
                float3 t=(e1*t2.y-e2*t1.y)*sign(det);
                t=safe(t-n*dot(t,n));
                float3 bt=cross(n,t)*sign(det*dot(cross(e1,e2),n));
                float scale=s.kind==9?.74:.53;
                n=safe(n*max(.56f,norm.z)+scale*(t*norm.x+bt*norm.y));
                s.col*=.58+.42*arm.r;
                s.r=clamp(.24*s.r+.76*arm.g,.18,.98);
            }
        }
        // Keep a smooth silhouette at glancing angles without lighting backfaces.
        s.n=safe(n-1.01*max(.0f,dot(n,d))*d);
        return true;
    }
    return false;
}
float shadow(thread const World &w,float3 p,float3 l,float far){
    intersector<triangle_data,instancing> tracer;
    tracer.assume_geometry_type(geometry_type::triangle);
    tracer.force_opacity(forced_opacity::opaque);
    float near=.00018;
    // Test the actual opacity of leaf, eyebrow and lash cards. A solid
    // shadow rectangle would hide the whites and catchlights of the eyes.
    for(int k=0;k<8;k++){
        auto h=tracer.intersect(ray(p,l,near,far),w.scene,1u);
        if(h.type==intersection_type::none)return 1.;
        Inst obj=w.inst[h.instance_id];
        uint id=(w.meshes[obj.mesh].x+h.primitive_id)*3;
        Vtx a=w.v[id];
        float4 m=w.mats[a.material];
        if(int(m.z)!=6||m.w<1.)return 0.;
        float2 bc=h.triangle_barycentric_coord;
        float2 st=a.uv*(1.-bc.x-bc.y)+w.v[id+1].uv*bc.x+w.v[id+2].uv*bc.y;
        if(w.maps->im[uint(m.w)%64].sample(smp,float2(st.x,1.-st.y),level(.0)).a>.38)return 0.;
        near=h.distance+.000045;
        if(near>=far)return 1.;
    }
    return 0.;
}
float3 shafts(thread const World &w,float3 p,float3 dir,float dist,float jitter,constant Params &u,uint lane,ushort slane){
    // Single scattering along a short primary ray. Occlusion is tested from
    // every sample to the sun, so shafts break against leaves and cave walls.
    if(u.sun.w<1.3||p.x< -65.||p.z>14.||dist<1.9)return float3(0.);
    float forward=saturate(dot(dir,u.sun.xyz));
    float falloff=smoothstep(-.34,.67,forward);
    float L=min(44.f,dist),step=L/24.;
    float sunlit=0.;
    // Adjacent lanes trace samples of the same pixel. Keep the original
    // summation order. Even a skipped shadow query contributes its zero.
    for(int base=0;base<24;base+=LANES){
        int j=base+lane;
        float3 q=p+(j+jitter)*step*dir;
        float term=0.f;
        if(!(q.z<-.24||q.z>17.)){
            float beam=shadow(w,q,u.sun.xyz,91.);
            float cloud=noise(q.xy*.133+u.film.z*.017);
            float low=.24+.76*exp(-max(.0f,q.z)*.21);
            term=beam*low*(.52+.82*cloud);
        }
        #pragma clang loop unroll(full)
        for(ushort k=0;k<LANES;k++)
            sunlit+=simd_shuffle(term,ushort(slane - lane + k));
    }
    float grove=smoothstep(-47.,-24.,p.y)*(1.-smoothstep(16.,34.,p.y));
    float warm=1.;
#ifndef PETAL_STYLE
    warm=.49+.31*grove+.31*smoothstep(38.,41.,p.y)*(1.-smoothstep(62.,66.,p.y));
#endif
    return u.color.rgb*u.sun.w*step*sunlit*(.00013+.00052*falloff*forward)*(1.+.54*grove)*warm;
}
float3 lift(thread const Surface &s,float3 dir){
    return s.p+s.g*copysign(clamp(.042*s.spread,.00021,.0021),dot(s.g,dir));
}
float3 paint(thread Surface &s){
    float3 c=s.col;
    float3 pos=s.local;
    float2 uv=pos.xy+float2(.393,.822)*pos.z;
    if(s.kind==3){
        float a=fbm(uv*.089);
        c=mix(float3(.017,.044,.026),float3(.102,.165,.07),saturate(1.95*a-.38));
        c*=.64+.78*fbm(uv*.83);
        if(s.g.z<.6)c=mix(c,float3(.106,.12,.093),smoothstep(.0,.56,.61-s.g.z)*.46);
    }else if(s.kind==1){
        bool pink=c.r>1.12*c.g;
        if(pink)c=mix(c,float3(.88,.42,.51),.025)*float3(.81,.72,.76);
        else c*=float3(.924,1.037,.811);
    }else if(s.kind==19 && c.g>c.r){
        // Distant foliage is clustered into overlapping sprays. Break up
        // the waxy, solid appearance of the interior volumes with shade
        // from tightly packed leaves, locked to the crown as it sways.
        float2 patch=pos.xy+float2(.614,-.812)*pos.z;
        float blocks=fbm(patch*2.85);
        float leaflets=noise((float2(patch.x-patch.y,patch.x+patch.y)) * 13.2);
        float fine=1.-smoothstep(.044,.18,s.spread);
        float fleck=smoothstep(.36,.727,.52*blocks+.48*leaflets);
        c*=mix(.78+.42*blocks,.46+.83*fleck+.21*blocks,fine);
        c*=mix(float3(.75,.90,1.),float3(1.21,1.04,.834),blocks);
    }else if(s.kind==4){
        float a=fbm(s.p.xy*.62);
        c*=mix(float3(.48,.58,.56),float3(1.12,1.,.93),a);
        if(pos.z<.8)c*=.56+.44*smoothstep(0.,.29,pos.z);
    }else if(s.kind==7){
        c*=.68+.53*fbm(float2(uv.x*3,uv.y*63))+.12*noise(uv*373.);
        if(s.p.y<41.&&abs(s.p.x)<16.)s.r=mix(.25,s.r,smoothstep(.0,.175,s.p.z));
    }else if(s.kind==8){
        // Local woven coordinates are stored before deformation. Small
        // wrinkles and threads disappear well before the pixel footprint.
        float2 q=any(abs(s.fabric)>0.f)?s.fabric:pos.xz+float2(.43,.25)*pos.y;
        float2 grain=q*float2(439.,514.);
        float warp=fbm(q*37.);
        float weave=1.-smoothstep(.00032,.00156,s.spread);
        float wrinkle=1.-smoothstep(.0009,.006,s.spread);
        float linen=sin(grain.x*6.28+2.*sin(grain.y*.051))*cos(grain.y*6.28+1.7*sin(grain.x*.047));
        float2 ripples=float2(.59*q.x+.83*q.y,.86*q.x-.52*q.y);
        float longFold=sin(164.*ripples.x+7.*warp)*sin(q.y*71.+3.8*noise(q*47.));
        float shortFold=sin(351.*ripples.x+9.*warp+q.y*73.)*cos(102.*ripples.y);
        float2 batch=float2(c.r*83.+c.g*7.,c.b*149.+c.g*53.);
        float dye=.821+.141*fbm(q*11.+batch)+.108*noise(q*175.)+.073*noise(q*497.);
        c*=dye*(1.+.049*longFold+.037*shortFold+.21*linen*weave);
        float3 f=float3(.028*shortFold,.042*linen*weave,.053*longFold+.028*shortFold);
        s.n=safe(s.n+wrinkle*(f-s.n*dot(s.n,f)));
        s.r=.77+.16*warp;
    }else if(s.kind==9){
        float mixin=fbm(uv*.8);
        c*=.71+.54*mixin;
        if(s.p.y<42&&abs(s.p.x)<18||s.p.x< -11.&&s.p.x> -33.&&s.p.y>84.&&s.p.y<110.){
            float wet=1.-smoothstep(.005,.26,s.p.z+.064*(mixin-.41));
            s.r=mix(s.r,.225,wet);
            c*=1.-.33*wet;
        }
        if(abs(s.p.x)<5.&&s.p.y>39.&&s.p.y<65.){
            float seam=saturate(1.6-abs(s.p.x-1.8)*1.46)*(1.-smoothstep(42.4,44.1,s.p.y));
            float wet=saturate(.27+.52*seam+.48*(mixin-.5)+.41*(noise(uv*5.3)-.42));
            s.r=mix(s.r,.138,wet);
            c*=mix(float3(.96,.89,.94),float3(.57,.62,.54),wet);
        }
    }else if(s.kind==10){
        // A paler head reveals the scalp fibres between the individual
        // hairs. Reduce their contrast to avoid cross-bands at the temples.
        float amount=.79-.485*smoothstep(.022,.065,c.r);
        c*=.98+amount*(noise(uv*float2(681.,139.))-.5);
    }else if(s.kind==13){
        float derm=fbm(uv*260.);
        c*=.67+.65*derm;
        s.r=.18+.28*derm;
    }else if(s.kind==16){
        float age=fbm(uv*3.1);
        c*=.46+.74*age+.25*fbm(uv*73.)+.104*noise(uv*324.);
        c*=mix(float3(.48,.51,.42),float3(1.),smoothstep(.04,.85,s.p.z+.64*(age-.52)));
    }else if(s.kind==17){
        c*=.61+.7*fbm(float2(uv.x*213.,uv.y*9.));
    }else if(s.kind==26){
        float2 g=s.local.xy+s.local.zz*float2(.63,.76);
        float pit=fbm(g*1.65);
        float speck=smoothstep(.61,.82,noise(g*.36));
        c*=.752+.38*pit-.42*speck;
        s.r=.253+.27*pit;
        float3 bump=float3(.116*(pit-.5),.124*(noise(g*1.28)-.5),.112*(noise(g*2.18)-.5));
        s.n=safe(s.n+bump-s.n*dot(s.n,bump));
    }else if(s.kind==28||s.kind==29){
        // Rest UVs cling to the heaving shoulder. Gloss is highest on the
        // wet muzzle and at the line where the shins have broken the water.
        float2 g=s.fabric;
        float spiral=fbm(g*7.2)-.54;
        float2 grain=float2(g.x+.38*g.y,g.y-.38*g.x+.018*spiral);
        float pit=noise(87.6*g);
        float hair=noise(grain*float2(57.,433.));
        float grainFit=1.-smoothstep(.002,.007,s.spread);
        float damp=s.kind==29?1.:(1.-smoothstep(.134,.347,s.p.z+.048*(pit-.5)+.063*spiral));
        float filament=(hair-.5)*grainFit;
        c*=((.89+.238*pit)+.31*filament+.235*spiral)*(1.-.33*damp);
        s.r=mix(.59+.16*spiral-.12*filament,.253+.093*pit,damp);
        float3 bump=float3(.066*(pit-.5),.076*(noise(g*92.3)-.5),.14*filament+.077*(noise(g*127.)-.5));
        s.n=safe(s.n+bump-s.n*dot(s.n,bump));
    }else if(s.kind==18){
        c*=.67+.59*noise(uv*float2(302.,56.));
    }else if(s.kind==0){
        c*=.65+.60*fbm(uv*18.)+.11*noise(uv*617.);
    }
    return max(.0002f,c);
}
// Disk light used for light bounced off a woven screen near the table.
float3 reflector(float3 to,float3 n,float3 color,float softness){
    float d2=dot(to,to);
    return color*(.092+.908*saturate((dot(n,safe(to))+.12)/1.12))/(d2+softness);
}
float3 lighting(thread Surface &s,constant Params &u,float3 d){
    float3 p=s.p,n=s.n;
    float night=1.-smoothstep(.065,.54,u.color.w);
    float3 E=0;
    if(p.x< -140.){
        float3 toLamp=float3(-151.548,119.917,.835)-p;
        float candle=(1.-smoothstep(5678.,5693.,u.film.z*24.))*(1.+.055*sin(23.*u.film.z));
        E+=reflector(toLamp,n,float3(1.,.437,.083)*.245*candle,.07);
        E+=reflector(float3(-149.3,119.18,2.1)-p,n,float3(.67,.79,1.15)*2.2,1.51);
    }else if(p.x< -90.){
        E+=reflector(float3(-113.8,116.4,4.)-p,n,float3(1.,.834,.681)*5.,1.6);
    }else if(p.y>38.&&p.y<67.&&abs(p.x+.3)<5.5&&p.z<8.1){
        E+=reflector(float3(1.5,39.34,2.67)-p,n,float3(.724,.904,1.)*2.64,2.);
        E+=reflector(float3(-.42,40.66,.52)-p,n,float3(.673,.519,.283)*.78,1.86);
        float3 warm=float3(-.3,48.4,2.75)-p;
        float3 cool=float3(-.24,62.17,5.4)-p;
        E+=reflector(warm,n,float3(.65,.42,.196)*2.,3.8)+reflector(cool,n,float3(.43,.715,1.04)*3.1,2.5);
        E+=reflector(float3(-.21,54.4,4.12)-p,n,float3(.28,.27,.24),5.6);
    }else if(p.y>110.&&p.y<160.){
        for(int i=0;i<2;i++){
            float3 q=float3(-7.6+(i==0?-.869:.869),123.404,2.23)-p;
            E+=reflector(q,n,float3(1.,.37,.084)*(.019+.69*night),.38);
        }
        float3 L=float3(-9.16,119.65,2.36)-p;
        E+=reflector(L,n,float3(1.,.82,.595)*(.25+u.color.w*3.24),1.45);
        // Table lamp, wick and bounce from the ground around the low table.
        float flare=1.+.045*sin(23.*u.film.z)+.023*sin(42.1*u.film.z);
        float flame=(u.film.z>4208.5/24.&&u.film.z<4376.5/24.)?1.:0.;
        if(night>0. && abs(p.x-5.7)<4. && abs(p.y-122.)<4.){
            E+=reflector(float3(6.759,120.642,2.23)-p,n,float3(1.,.391,.101)*(.75*night*flare),.42);
            E+=reflector(float3(5.11,123.14,1.43)-p,n,float3(1.,.316,.063)*(.244*night*flare),.31);
            E+=reflector(float3(3.38,120.12,2.83)-p,n,float3(.31,.47,1.)*(.61*night),1.42);
        }
        float3 toWick=float3(-7.533,121.065,.622)-p;
        E+=reflector(toWick,n,float3(1.,.418,.089)*night*flame*flare*.375,.085);
        E+=reflector(float3(-7.62,120.31,1.32)-p,n,float3(1.,.518,.175)*night*.68,.78);
        E+=reflector(float3(-6.4,122.96,2.09)-p,n,float3(.55,.706,.94)*(.64+.49*night),1.4);
        if(flame>0.&&(s.kind==11||s.kind==12||s.kind==13||s.kind==5)){
            float a=powr(saturate(dot(n,safe(safe(toWick)-d))),s.kind==11?112.f:42.f);
            E+=float3(.9,.58,.197)*a*night*flare*(s.kind==5?.245:1.24)/(.15+dot(toWick,toWick));
        }
    }
    return E;
}
float3 emit(thread Surface &s,float3 c,constant Params &u){
    if(s.kind==14)return c*(.026+.94*(1.-smoothstep(.11,.56,u.color.w)))*s.e;
    if(s.kind==15)return c*(.95+.11*sin(u.film.z*16.)+.06*cos(u.film.z*35.))*max(s.e,2.f);
    return c*s.e;
}
// A non-recursive next-event estimate from the second surface. Shadow rays
// stop at real geometry. A small residual hemisphere models further bounces.
float3 bounce(thread const World &w,thread Surface &s,float3 d,float3 l,constant Params &u){
#ifdef YEAR_STYLE
    yearTint(s,u);
#endif
    float3 c=s.col,n=s.n;
    bool thin=s.kind==1||s.kind==4||s.kind==19;
    float ln=dot(n,l);
    float incidence=thin?.085+.66*abs(ln):saturate(ln);
    float hemi=thin?.34:.31+.2*n.z;
    float lit=incidence>.002?shadow(w,lift(s,l),l,250.):0.;
    float3 E=incidence*lit*u.sun.w*(1./PI)*u.color.rgb+hemi*u.color.w*float3(.74,.85,1.04);
    if(s.p.y>114.&&s.p.y<130.&&s.p.x<0.&&s.p.x> -12.)E+=lighting(s,u,d);
    if(s.kind==3)c=mix(c,float3(.068,.13,.07),.83);
    return c*E+emit(s,c,u);
}
float3 shade(thread const World &w,thread Surface &s,float3 d,constant Params &u,float3 l,float2 hemi,float2 disk){
#ifdef PETAL_STYLE
    return springShade(w,s,d,u,l,hemi);
#else
#ifdef YEAR_STYLE
    bool leafChange=s.kind==30||s.kind==31;
    yearTint(s,u);
#endif
    float3 c=paint(s);
    if(s.kind==3){
        float2 q=s.p.xy+float2(.359,.417)*s.p.z;
        float belts=fbm(.218*q+.316*fbm(q*.62));
        float cover=smoothstep(.291,.62,belts)*smoothstep(.047,.158,c.g);
        c*=float3(.935,.956,.97)-float3(.306,.222,.151)*cover;
        // Dark understory beneath the mixed scrub on the back ridge.
        float hill=smoothstep(143.,161.,s.p.y)*smoothstep(57.,88.,s.dist);
        c*=mix(1.,.49+.34*belts,hill);
    }
    float3 p=s.p, n=s.n;
    bool leaf=s.kind==1||s.kind==4||s.kind==19;
    bool petal=s.kind==1&&s.col.r>s.col.g*1.12;
#ifdef YEAR_STYLE
    petal=petal&&!leafChange;
#endif
    if(petal){
        // Pink light passes more readily through the thin outer rim than
        // through the pigmented base. Preserve warm white tips in full sun.
        float rim=smoothstep(.24,.81,c.g);
        c*=mix(float3(1.09,.854,.981),float3(1.145,1.048,1.12),rim);
    }
    bool skin=s.kind==5;
    bool eye=s.kind==6&&s.r<.28;
    float nv=saturate(dot(n,-d));
    float nl=dot(n,l);
    float3 sun=u.color.rgb*u.sun.w*(1./PI);
    float3 H=safe(l-d);
    float3 F0=s.kind==12?c:float3(leaf?.013:skin?.023:.033);
    float3 F=mix(F0,float3(1),fifth(1.-saturate(dot(-d,H))));
    float nh=saturate(dot(n,H));
    float a2=sq(max(.045f,s.r*s.r));
    float D=a2/sq(max(.002f,nh*nh*(a2-1.)+1.));
    float denom=saturate(nl)*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2);
    float3 spec=F*min(9.f,.5*D/max(.06f,denom))*saturate(nl);
    float3 direct=max(0.f,nl)*c;
    if(leaf){
        float transmit=petal?.62:s.kind==19?.233:.45;
        direct=(.072+.69*saturate(nl)+transmit*saturate(-nl))*c;
        spec*=s.kind==19?.162:.74;
    }
    if(s.kind==17){
        direct+=c*float3(.27,.198,.098)*saturate(-nl);
        spec*=.34;
    }
    if(skin){
        direct=c*mix(saturate(nl),saturate((nl+.38)/1.38),float3(.97,.55,.36));
        spec*=.66;
    }
    // At the light terminator avoid silhouette facets casting shadows back
    // onto a smooth cheek or eyelid, with a millimetre-scale normal offset.
    float3 origin=skin?p+n*.00157+l*.00062:(s.kind==8?p+n*.00119+l*.00058:lift(s,l));
    float lit=(nl>-.03||leaf||skin||s.kind==17)?shadow(w,origin,l,300.):0.;
    float3 result=sun*(lit*(direct+spec));
    // Slow breaks in the cloud cover affect the landscape in world metres.
    float2 drift=float2(-.48,.253)*u.film.z;
    float2 shadowPoint=p.xy-p.z*l.xy/max(.43f,l.z)+drift;
    float sweep=fbm(shadowPoint*.043);
    float depth=smoothstep(9.,57.,s.dist);
    float bright=mix(1.32,1.49,depth)-(.46+.31*depth)*smoothstep(.54,.72,sweep);
    float outside=smoothstep(.35,.64,u.color.w)*smoothstep(-93.,-88.,p.x);
    result*=mix(1.f,bright,outside);
    if(skin&&outside>0.){
        // Overhead sun in the exposed field gets a little more diffusion
        // than sun filtered by the courtyard eaves or the woven hat.
        float openField=smoothstep(78.,82.,p.y)*(1.-smoothstep(92.,98.,p.y));
        result*=mix(1.f,.76f-.095f*openField*smoothstep(.1,.64,nl),outside);
    }

    float3 E=lighting(s,u,d);
    float3 up=n;
    if(leaf&&hemi.x<.38){
        up=-up;hemi.x*=1./.38;
    }else if(leaf)hemi.x=(hemi.x-.38)/.62;
    float2 cd=circle(hemi);
    float3 dir=frame3(up,cd,sqrt(saturate(1.-hemi.x)));
    float3 env=mix(float3(.235,.193,.161),float3(.655,.912,1.27),.5+.5*dir.z)*u.color.w;
    float3 indirect=env;
    Surface q;
    bool nearHit=hit(w,lift(s,dir),dir,.006,1u,q,13.);
    float ao=1.;
    if(nearHit){
        ao=smoothstep(.0,skin?.19:1.52,q.dist);
        indirect=mix(min(float3(1.7),bounce(w,q,dir,l,u)),env,.07+.75*smoothstep(.3,12.,q.dist));
    }
    // Retain a little diffuse fill behind foliage; cloth and skin retain soft
    // modelling from the sky rather than unshaded constant ambient colour.
    float3 ambient=mix(float3(.32,.254,.198),float3(.709,.89,1.05),.5+.5*n.z)*u.color.w;
    if(leaf)ambient=float3(.6,.69,.74)*u.color.w;
    float weight=leaf?.72:skin?.78:.82;
    // Short-range return from the lamp and a cool patch of skylight in
    // the grass below the step. Both are anchored to the world.
    if(abs(p.x+7.81)<.31 && abs(p.y-120.09)<.34 && p.z<.25 && u.color.w<.29){
        float3 bulb=float3(-7.721,120.19,.132)-p;
        float3 rim=float3(-7.91,120.08,.129)-p;
        float envelope=(1.-smoothstep(.115,.282,length(p-float3(-7.81,120.09,.05))))*
                       (1.-smoothstep(.083,.29,u.color.w));
        E+=envelope*reflector(bulb,n,float3(1.,.46,.13)*.032,.007);
        E+=envelope*reflector(rim,n,float3(.29,.55,.86)*.013,.009);
        float3 skyfill=float3(-7.852,119.98,.137)-p;
        E+=envelope*reflector(skyfill,n,float3(.34,.6,.93)*.009,.008);
        result+=.052*powr(saturate(dot(n,safe(safe(skyfill)-d))),s.r<.2?227.f:96.f)*float3(.58,.74,.947)*(1.-smoothstep(.17,.485,s.r))*envelope;
        float gloss=powr(saturate(dot(n,safe(safe(bulb)-d))),s.r<.2?205.f:78.f);
        result+=.5*gloss*float3(1.,.64,.24)*(1.-smoothstep(.17,.6,s.r))*envelope;
    }
    E*=.32+.68*ao;
    E+=mix(ambient*(.25+.75*ao),indirect,weight)*(.567+.301*ao);
    if(leaf){
        E+=float3(.06,.048,.042)*u.color.w;
        if(petal){
            E+=float3(.114,.072,.096)*u.sun.w*.146;
            result+=c*sun*lit*(.125+.15*powr(saturate(dot(d,l)),2.));
        }
    }
    // Narrow reflected skylight in silk, facial hair and the wet rim of the eye.
    if(s.kind==10||s.kind==18||s.kind==8){
        float sheen=(s.kind==8?.058:s.kind==10?.095:.053);
        result+=(.18+.82*ao)*float3(.83,.897,1.08)*u.color.w*sheen*powr(1.-nv,3.);
    }
    if(s.kind==11||s.kind==12||s.kind==13||eye||s.r<.27){
        float3 r=reflect(d,n);
        float3 sr=safe(r+frame3(r,disk,0)*s.r*s.r*.94);
        Surface other;
        float3 refl;
        if(hit(w,lift(s,sr),sr,.003,1u,other,24.))
            refl=bounce(w,other,sr,l,u);
        else refl=air(sr,u)*(.28+.72*smoothstep(-.2,.33,sr.z));
        float3 fr=mix(F0,float3(1),fifth(1.-nv))*(1.-.58*s.r);
        result+=min(float3(3.5),refl)*fr;
        if(s.kind==12)c*=.24;
        if(eye){
            // Rectangular sky opening above the reflected horizon. Centre
            // the soft source on the creek or on the sunlit courtyard.
            float3 a=p.y<60.?float3(-.9,.64,.65):p.y<118.?float3(.84,.12,.51):float3(-.73,-.83,.49);
            float3 h=safe(a*.49-d);
            float spot=saturate(dot(h,n));
            float edge=powr(spot,71.);
            float hot=powr(spot,416.);
            if(s.r>.19){
                float2 iris=s.fabric-(s.fabric.x+s.fabric.y>1.?float2(.705,.703):float2(.291,.289));
                float2 glint=(iris-float2(-.031,.021))/float2(.014,.011);
                float2 glint2=(iris-float2(-.053,.013))/float2(.007,.010);
                float warm=saturate(.41+u.color.w*.83);
                result+=float3(.91,.959,1.)*warm*(1.21*exp(-dot(glint,glint))+.38*exp(-dot(glint2,glint2)))*smoothstep(.12,.64,nv);
            }
            result+=float3(.816,.935,1.0)*(1.36*hot+.058*edge)*(.37+.81*u.color.w);
        }
    }
    // Diffuse return from the sunlit clay yard under the eaves and
    // from the water surface surrounding the detached landing.
    float country=smoothstep(76.,84.,p.y)*smoothstep(-54.,-41.,p.x);
    if(country>0. && p.z<6.4){
        float nearFord=1.-smoothstep(4.1,7.32,length(p.xy-float2(-25.73,97.8)));
        float shelter=1.-smoothstep(1.96,4.7,p.z);
        float avail=country*(.222+.778*ao)*(.91+.09*lit);
        float edge=saturate(dot(n,safe(float3(.44,-.837,.36))));
        float side=powr(edge,1.29);
        float garden=smoothstep(106.,111.,p.y)*(.18+.82*shelter);
        float undertone=saturate(dot(n,safe(float3(-.167,-.855,-.293))));
        E+=avail*garden*(float3(.224,.231,.25)*(.4+.6*side)*u.color.w+
               float3(.842,.541,.299)*(.12+.88*undertone)*u.sun.w*.049);
        E+=avail*nearFord*((float3(.254,.402,.56)*u.color.w)*(.418+.65*undertone)+
            float3(.61,.56,.432)*side*u.sun.w*.128)*(.38+.62*shelter);
        if(nearFord>.01 && p.z<1.18){
            float2 a=p.xy*.71+.222*p.z;
            float dim=.51+.36*noise(a*8.6+u.film.z*.58);
            E+=float3(.25,.415,.547)*dim*nearFord*avail*max(.2f,undertone)*u.color.w;
        }
    }
    if(skin||s.kind==10||eye){
        float frameBounce=exp(-.87*sq(p.y-121.87)-1.23*sq(p.x+7.87));
        E+=frameBounce*float3(.427,.381,.329)*u.color.w*(.28+.72*ao)*(.33+.67*saturate(-n.y));
        float3 key=safe(float3(-.68,-.56,.51));
        if(p.y<118.)key=safe(float3(.59,.67,.48));
        // The opening above the yard is broad, but the fringe, nose,
        // lower lip and eyebrows still occlude different parts of it.
        float3 gap=safe(key+frame3(key,disk,.0)*.534);
        float glance=saturate(dot(n,gap));
        float visible=glance>0.?shadow(w,p+n*.00117+gap*.00052,gap,.396):0.;
        float3 softbox=float3(1.,.859,.704)*(.098+.99*glance*(.08+.92*visible));
        E+=softbox*(.023+.67*u.color.w)*(.51+.49*ao);
        if(skin){
            c*=float3(1.046,1.036,1.035);
            // Separate warm penetration of the superficial tissue from
            // cool sky occlusion at the lids, nostrils and lower jaw.
            float turn=.5+.5*dot(n,key);
            E*=mix(float3(.69,.674,.658),float3(1.10,1.078,1.053),turn*turn);
            float below=1.-smoothstep(-.58,.18,n.z);
            E+=float3(.086,.044,.019)*u.color.w*below*(.17+.83*ao);
            E*=.739+.261*ao;
            E+=float3(.106,.044,.033)*glance*saturate(1.-visible)*u.color.w;
            // Soft, high sidelight and low return. These are in world
            // space, so facial planes turn through the light as heads move.
            if(p.y>118.&&p.x> -13.){
                float3 back=safe(mix(float3(-5.61,120.1,2.01),float3(-5.96,122.62,2.12),
                                     smoothstep(.16,.52,u.color.w))-p);
                E+=float3(.77,.827,1.0)*powr(saturate(dot(n,back)),1.4)*(.081+u.color.w*.723)*(.34+.66*ao);
                result+=float3(.067,.081,.093)*powr(saturate(dot(n,safe(back-d))),63.)*u.color.w;
            }
            if(p.y<60.){
                float3 sky=safe(float3(-.88,.43,.49));
                E+=float3(.78,.87,1.)*(.06+.41*saturate(dot(n,sky)))*(.32+.68*ao)*u.color.w;
            }
            float2 rest=any(abs(s.fabric)>0.f)?s.fabric:s.local.xz;
            float spot=noise(rest*245.9);
            float pore=fbm(rest*613.);
            float fade=1.-smoothstep(.00028,.00174,s.spread);
            c*=1.+fade*(.073*(spot-.45)+.124*(pore-.49));
            c*=1.+float3(.011,-.026,-.024)*smoothstep(.4,.78,noise(rest*47.));
            result+=float3(.099,.095,.084)*(.31+1.14*spot)*u.color.w*powr(saturate(dot(n,safe(key-d))),73.)*(.19+.81*visible);
            c*=1.+fade*(.045*(spot-.5)+.063*(pore-.49));
            result+=float3(.028,.021,.017)*powr(1.-nv,3.)*(.25+.66*ao)*u.color.w;
            E+=float3(.115,.074,.058)*u.color.w*(.33+.67*ao);
            result+=.025*u.color.w*powr(saturate(dot(n,safe(key-d))),36.);
            float2 uv=s.local.xy+s.local.zz*float2(.42,.71);
            float pores=fbm(uv*478.);
            c*=1.+(pores-.5)*.12*(1.-smoothstep(.001,.004,s.spread));
            // Forward-scattered light through thin ear and finger edges.
            if(nl<.25&&u.sun.w>1.5){
                float wrap=shadow(w,p+l*.007,l,99.)*saturate(.24-nl);
                result+=float3(.081,.021,.006)*wrap*u.sun.w*.54;
            }
        }
        if(eye)E+=.153;
        if(s.kind==10){
            float3 rim=safe(float3(-key.x,-key.y,.73));
            float glint=powr(saturate(dot(n,safe(rim-d))),24.);
            result+=float3(.039,.043,.052)*glint*(.17+.83*ao)*u.color.w;
        }
    }
    // A warm patch of sun on the path acts as a large bounce. The coat
    // keeps a soft backlit edge even as the animals enter the tree shade.
    if(s.kind==18 && p.y>110. && p.y<118. && p.z<1.6){
        float3 q=float3(.384,112.58,1.69)-p;
        float3 b=safe(q);
        float f=saturate(dot(n,b));
        float edge=powr(saturate(1.-nv),2.17);
        float sunset=smoothstep(.03,.684,u.color.w);
        float yard=(.35+.65*ao)*sunset*(.34+.66*(1.-lit));
        E+=yard*(float3(1.21,1.019,.782)*(.113+.459*f)+float3(.088,.118,.149));
        float rim=powr(saturate(dot(n,safe(float3(-.26,.91,.41)))),1.6);
        float paw=smoothstep(.015,.194,p.z);
        E*=mix(.68,1.,paw);
        result*=mix(.84,1.,paw);
        result+=yard*(float3(1.,.789,.47)*(.085*rim+.015)*edge+.0145*powr(f,8.));
    }
    if(s.kind==28||s.kind==29){
        float3 edge=float3(.718,.826,1.)*powr(1.-nv,2.63)*(.18+.82*ao)*u.color.w;
        result+=edge*(s.kind==29?.184:.113);
        float3 pale=safe(float3(.253,.272,.724));
        float reflected=powr(saturate(dot(reflect(d,n),pale)),7.5);
        result+=float3(.807,.889,1.)*reflected*(s.kind==29?.142:.043)*u.color.w*(.3+.7*ao);
        E+=float3(.085,.113,.122)*u.color.w*(.36+.64*ao);
    }
    if(s.kind==23||s.kind==24||s.kind==25||s.kind==26){
        float scale=s.kind==25?1.04:s.kind==23?.54:s.kind==26?.188:.087;
        float gloss=powr(saturate(dot(n,safe(safe(float3(-.45,-.6,.74))-d))),s.kind==25?255.f:96.f);
        result+=float3(.88,.94,1.)*u.color.w*scale*(gloss+.18*powr(1.-nv,3.));
        if(s.kind==24)E+=.31*sun*abs(nl)*lit;
        if(s.kind==26)E+=float3(.114,.181,.151)*u.color.w*(.4+.6*ao);
    }
    if(s.kind==27){
        float3 r=reflect(d,n);
        float refl=.025+.9*fifth(1.-nv);
        float3 outside=air(r,u);
        // Approximate refraction through a small bead by tracing the far
        // side of the lens. Low, sun-facing rims still catch a sharp glint.
        float3 transmitted=safe(mix(d,refract(d,n,.7502),1.62));
        float3 film=float3(.065,.134,.114)*(.4+.61*u.color.w);
        Surface back;
        if(hit(w,p+transmitted*.021,transmitted,.003,1u,back,9.)&&back.kind!=27)
            film=mix(film,bounce(w,back,transmitted,l,u),.53);
        else film=mix(film,air(transmitted,u),.19);
        result=mix(film,outside,refl);
        result+=float3(.57,.74,.78)*u.color.w*(.113+.19*max(n.z,0.));
        result+=sun*(21.*powr(saturate(dot(r,l)),113.)+.41*powr(saturate(n.z),14.))*lit;
        result+=float3(.47,.66,.77)*powr(saturate(dot(n,safe(float3(-.34,-.34,.47)-d))),41.);
        E=0.;
    }
    if(s.kind==22){
        // Refracted leaves and a compact sun glint on the beads of dew.
        float3 through=refract(d,n,.75);
        Surface blade;
        c=float3(.12,.143,.062);
        if(hit(w,p+through*.001,through,.002,1u,blade,.12))
            c=blade.col;
        result+=sun*lit*13.*powr(saturate(dot(reflect(d,n),l)),268.);
        result+=air(reflect(d,n),u)*(.022+.15*fifth(1.-nv));
        E*=.58;
    }
    if(s.kind==20||s.kind==21){
        // At the seep the interface is steeply sloping, so follow its actual
        // deformed normal instead of the horizontal wave field of the pool.
        float2 xy=float2(p.x*33.+p.y*21.,p.z*18.+u.film.z*27.);
        float foam=smoothstep(.45,.86,fbm(xy)*.86+.24*(1.-nv));
        if(s.kind==21)foam=.94;
        float3 through=refract(d,n,.7502);
        Surface back;
        float3 rock=float3(.018,.027,.019);
        if(hit(w,p+.092*through,through,.005,1u,back,2.8)&&back.kind!=20)
            rock=back.col*float3(.239,.274,.253)*u.color.w;
        float3 r=reflect(d,n);
        float3 env=air(r,u)*(.045+.43*smoothstep(-.1,.54,r.z));
        if(hit(w,p+r*.04,r,.006,1u,back,3.4))
            env=back.col*.29*u.color.w;
        float3 base=mix(rock,env,.067+.8*fifth(1.-nv));
        float bubbles=foam*(.29+.63*noise(xy*1.7));
        float3 froth=float3(.431,.486,.506)*u.color.w;
        result=mix(result*.087+base,froth,bubbles);
        result+=float3(.43,.49,.51)*powr(saturate(dot(n,safe(float3(-.27,-.48,.31)-d))),38.);
        E*=.06;
    }
    if(s.kind==3||s.kind==19){
        E*=float3(.713,.878,.981);
        result*=float3(.86,.95,1.09);
    }
    // A polarised strip of skylight on cuticles, the clear wood finish,
    // and weathered slates. Preserve texture inside the darkest canopies.
    float morning=smoothstep(.095,.58,u.color.w);
    if(leaf&&!petal){
        float3 backlit=powr(saturate(dot(l,d)),3.75)*float3(.274,.33,.113);
        float wax=powr(1.-nv,4.)*(.31+.69*saturate(n.z));
        wax*=s.kind==19?.215:1.;
        if(s.kind==19)backlit*=.49;
        result+=morning*float3(.118,.161,.18)*wax*(.23+.77*ao);
        E+=morning*(.15+.73*ao)*(float3(.049,.105,.073)+backlit*lit);
        result+=morning*c*float3(.292,.331,.121)*lit*saturate(-nl)*(s.kind==19?.364:1.);
    }
    if(s.kind==7||s.kind==16||s.kind==9||s.kind==17){
        float sky=saturate(reflect(d,n).z);
        float flake=.017+.076*sq(1.-nv);
        result+=float3(.41,.622,.927)*(flake*sky*morning*ao);
    }
    if(p.z<.24 && p.x> -5. && p.x<6. && p.y>109. && p.y<118. && s.kind!=18 && n.z>.35){
        // A patch of clear sky frames the gate in the courtyard. Ambient
        // light arriving through this opening is blocked by feet, hems and
        // bodies even when the sun itself is behind the trees.
        float3 axis=safe(float3(-.319,.205,1.));
        float3 toSky=frame3(axis,cd*.515,sqrt(saturate(1.-.265225*hemi.x)));
        float skyVis=shadow(w,lift(s,toSky),toSky,.89);
        float nearVis=nearHit?smoothstep(.0,.231,q.dist):1.;
        float fade=smoothstep(109.,110.,p.y)*(1.-smoothstep(117.,118.,p.y))*
            smoothstep(-5.,-4.,p.x)*(1.-smoothstep(5.,6.,p.x));
        E*=mix(1.,(.512+.488*skyVis)*(.61+.39*nearVis),fade);
    }
#ifdef YEAR_STYLE
    if(s.kind==32)result+=float3(.05,.116,.213)*(.14+.86*ao)+.128*powr(saturate(dot(n,H)),15.)*lit;
    if(s.kind==33)result+=float3(.47,.515,.59);
#endif
    result+=c*E+emit(s,c,u);
#ifdef RAIN_STYLE
    result=rainCoat(w,s,d,l,result,ao,lit,u);
#endif
    return mist(result,p,d,s.dist,u);
#endif
}
// Derivatives of a sum of gravity/capillary waves in metres. Phase follows
// the stream direction and wind rather than a scrolling tiled colour texture.
float2 ripple(float2 p,float time,float2 h,float k,float amp,float spread){
    // Gravity + surface tension in deep fresh water, k in radians per metre.
    float om=sqrt(9.81*k+.000072*k*k*k);
    return h*amp*cos(dot(p,h)*k-om*time)*(1.-smoothstep(.65,4.6,spread*k));
}
float2 surfaceSlope(float2 p,float t,float footprint,bool river){
    float2 cur=p+float2(.032,.09)*t;
    float2 q=cur+float2(noise(cur*.87+.12*t),noise(cur*.81-.06*t))*.066;
    float2 eddy=cur*float2(.66,.8)+float2(-.068,.054)*t;
    float2 shift=float2(noise(eddy+4.36),noise(eddy.yx-2.71))-.5;
    float2 longWave=normalize(float2(.162,-.987)+.28*shift);
    // Flow splits around gravel shelves. Swirl each packet at two scales
    // and let crests die away locally before the crosswind overtakes them.
    float crossing=0.;
    if(river){
        float2 cell=cur*.291+float2(-.028,.017)*t;
        float2 curl=float2(noise(cell+1.54),noise(cell.yx+17.16))-.5;
        float2 stir=cur*1.536+float2(.019,-.071)*t;
        float2 drift=float2(noise(stir-2.11),noise(stir.yx+4.37))-.5;
        q+=.561*curl+.293*shift+.132*drift;
        crossing=.223+.777*smoothstep(.237,.769,noise(stir*.249+2.97*curl+.47*shift));
        longWave=normalize(longWave+.554*curl+.319*drift);
    }
    float2 n=ripple(q,t,float2(.77,-.638),6.4,.013,footprint)
      +ripple(q,t,float2(-.92,-.392),9.67,.011,footprint)
      +longWave*cos(dot(q+.178*shift,float2(.162,-.987))*18.22-13.378*t)*mix(.015,.002,crossing)*
            (1.-smoothstep(.65,4.6,footprint*18.22))
      +ripple(q,t,float2(-.37,.929),30.3,.014,footprint)
      +ripple(q,t,float2(.934,.36),42.13,.0082,footprint)
      +ripple(q,t,float2(-.588,-.809),69.42,.0096,footprint)
      +ripple(q,t,float2(.212,-.977),112.4,.0082,footprint)
      +ripple(q,t,float2(.83,-.557),174.3,.0065,footprint)
      +ripple(q,t,float2(.16,.987),255.69,.003,footprint);
    n+=ripple(q+.067*shift,t,float2(.675,.738),36.91,.0067,footprint)
      +ripple(q,t,float2(-.44,-.898),152.8,.0058,footprint);
    if(river){
        n+=ripple(q-.25*shift,t,float2(-.578,-.816),15.27,.0117*crossing,footprint)
           +ripple(q.yx+.128*shift,t,float2(.855,.519),25.23,.0072*crossing,footprint).yx;
    }
    float gust=noise(cur*.61+float2(.097,-.053)*t);
    return n*(.378+.67*gust+.265*noise(cur*1.43+float2(t*.092,0.)))*(river?.955f:.67f);
}
float2 hullWave(float2 xy,constant Params &u){
    if(u.motion.z< -1.)return float2(0);
    float t=u.film.z;
    float2 v=xy-u.motion.xy;
    float c=cos(u.motion.w),s=sin(u.motion.w);
    float2 p=float2(dot(v,float2(c,s)),dot(v,float2(-s,c)));
    float x=abs(p.x),y=p.y;
    float a=(x-.62)+.339*(y-1.7);
    float b=(x-.42)+.241*(y+1.87);
    float warp=(noise(xy*1.45+float2(.08,.03)*t)-.5)*.065*smoothstep(0.,3.,-y);
    a+=warp;b-=.84*warp;
    float damp=exp(-.18*abs(y))*(1.-smoothstep(1.3,3.8,y));
    float train=.115*cos(21.*a-.54*sin(t*2.14))*exp(-2.22*abs(a))*damp
       +.143*cos(28.*b+.49*sin(t*1.32))*exp(-2.2*abs(b))*exp(-.215*abs(y+2.))*smoothstep(1.,2.5,-y);
    float2 n=float2(sign(p.x),.29)*train;
    float turbulence=noise(xy*18.+.53*t)-.5;
    n+=.085*float2(turbulence,sin(15.*y+8.*x-6.*t))*(1.-smoothstep(.0,1.03,x))*exp(-.62*abs(y+2.42));
    return float2(c*n.x-s*n.y,s*n.x+c*n.y);
}
float2 plunge(float2 p,float t,constant float4 *tracks,thread float &foam){
    float2 q=p-tracks[0].xy;
    float d=length(q);
    if(d>4.4)return float2(0.);
    float a=tracks[0].z;
    float2 slope=.105*a*cos(d*158.)*q/max(.005f,d)*exp(-9.9*d);
    foam+=a*(.45+.55*noise(p*139.+t*8.))*exp(-24.*abs(d-.03));
    for(int i=1;i<15;i++){
        float4 wave=tracks[i];
        if(wave.z<=0.)continue;
        float age=wave.w;
        float2 h=p-wave.xy;
        float r=length(h);
        float front=r-.47*age;
        float amount=smoothstep(.0,.044,age)*(1.-smoothstep(.47,1.13,age));
        float crest=exp(-sq(front/(.066+.112*age)));
        float phase=56.*r-23.49*age;
        slope+=h/max(.006f,r)*.113*wave.z*amount*crest*cos(phase)/(1.+3.6*age);
        foam+=wave.z*.27*exp(-14.*r-5.75*age)*noise(h*240.+t*4.2);
    }
    return slope;
}
float3 water(thread const World &w,thread Surface &s,float3 d,constant Params &u,float size,float3 l,float2 disk){
#ifdef YEAR_STYLE
    return yearWater(w,s,d,u,size,l);
#else
    float3 p=s.p;
    float time=u.film.z;
    bool creek=p.y<50.;
    float2 slope=surfaceSlope(p.xy,time,s.spread,creek);
#ifdef PETAL_STYLE
    bool pool=!creek&&p.x< -9.85&&p.y<106.&&p.y>87.;
#else
    bool pool=!creek&&p.z<-.104;
    if(pool){
        float2 ab=p.xy*float2(.28,.41)+time*float2(-.057,.059);
        float2 warp=float2(noise(ab),noise(ab.yx+8.7))-.5;
        // On the leeward pond capillary ripples arrive in patches. Bend
        // the phase, then add the returning wavelets from the stone bank.
        float2 w=p.xy+.36*warp;
        float2 g=w*2.173-time*float2(-.171,.141);
        float2 patch=float2(noise(g),noise(g.yx*1.36+11.21))-.5;
        float2 flow=w+.064*patch+.048*warp.yx;
        float gust=fbm(.773*w+patch*.43+time*float2(-.074,.139));
        slope=(.147+.23*gust)*slope+.004*warp+.006*patch;
        float2 rip=ripple(flow,time,float2(.817,.577),46.91,.0051,s.spread)
              +ripple(flow+.059*patch.yx,time,float2(-.714,.7),103.3,.0032,s.spread)
              +ripple(flow+.124*patch,time,float2(-.392,.92),74.7,.0036,s.spread)
              +ripple(flow.yx-.153*patch,time,float2(.943,.333),24.1,.0041,s.spread).yx;
        slope+=rip*(.12+1.21*smoothstep(.24,.76,gust));
    }
#endif
    float froth=0.;
    for(int j=15;j<23&&w.pole[j].z>.0;j++){
        float4 tap=w.pole[j];
        float2 q=p.xy-tap.xy;
        float r=length(q);
        if(r>1.44)continue;
        float age=tap.w;
        // Broken rings are advected by the surface current. Warp gently in
        // world space so the wave remains continuous across shutter samples.
        q-=age*(creek?float2(.049,.026):float2(.016,.008));
        r=length(q);
        float ripple=.018*(noise((p.xy-age*.027)*11.)-.5)+.035*(noise(p.xy*3.7)-.5);
        float ring=r-.63*age+ripple;
        float strength=tap.z*smoothstep(.0,.044,age)*(1.-smoothstep(.58,1.64,age));
        float radius=.058+.088*age;
        float crest=(.317*cos(61.*ring)*exp(-sq(ring/radius))+
                    .122*cos(93.*(r+ripple)-44.*age)*exp(-sq((ring+.099*age)/radius)))*
                    (.74+.51*noise(p.xy*14.-age*.175));
        slope+=q/max(.007f,r)*strength*crest/(1.+2.31*age);
        float spray=noise(p.xy*136.+age*4.2);
        float broken=smoothstep(.32,.79,spray*.73+.27*noise(p.xy*58.-age));
        froth+=strength*(.072+.97*broken)*exp(-16.8*abs(r-.039)-6.4*age);
        slope+=(spray-.5)*.34*q/max(.007f,r)*strength*exp(-13.6*r-3.29*age);
    }
    if(creek&&u.motion.z> -1.){
        slope+=hullWave(p.xy,u);
        slope+=plunge(p.xy,time,w.pole,froth);
        float2 side=float2(cos(u.motion.w),sin(u.motion.w));
        float2 v=p.xy-u.motion.xy;
        float x=abs(dot(v,side)),aft=dot(v,float2(side.y,-side.x));
        if(abs(aft)<2.32 && x<.839){
            // Follow the plank profile from cast.hull through heave, roll
            // and pitch. Only a few centimetres of wetted timber catch
            // this raised lip, with intermittent bubbles at the bow.
            float j=abs(aft)/2.6;
            float lo=-.23+.458*powr(j,3.15),hi=.349+.276*powr(j,2.35);
            float waterline=p.z-u.motion.z+.011*aft*sin(time*1.87)+.027*dot(v,side)*sin(time*2.3)-lo;
            float span=(.705-.527*powr(j,2.63))*(.66+.34*sqrt(saturate(waterline/(hi-lo))));
            float gap=x-span;
            float wet=exp(-sq((gap-.022)/.044))*smoothstep(-.011,.053,waterline);
            float2 flow=p.xy*69.+time*float2(-1.87,1.08);
            float bubbles=.71*noise(flow)+.29*noise(flow.yx*.44-.69*time);
            float head=smoothstep(.21,1.938,-aft);
            froth+=wet*(.128+.208*head)*smoothstep(.44,.82,bubbles);
            slope+=wet*(.064+.176*bubbles)*(-side*sign(dot(v,side))+float2(side.y,-side.x)*head*.51);
        }
        if(aft>1.3&&aft<9.&&x<2.5){
            float w0=noise(p.xy*97.-time*2.12);
            float w1=noise(p.xy*26.-time*.97);
            float tip=x-.216*(aft-1.)-.087;
            float wake=exp(-sq(tip/(.055+.057*aft))-.52*abs(aft-2.28));
            froth+=smoothstep(1.32,2.15,aft)*wake*smoothstep(.5,1.,.49*w0+.51*w1)*.84;
        }
    }
    if(creek&&p.y>38.){
        float2 at=p.xy-float2(1.58,39.93);
        float radius=length(at);
        slope+=at/max(.01f,radius)*.046*exp(-2.65*radius)*sin(radius*34.-time*11.);
    }
#ifdef PETAL_STYLE
    slope*=.72;
#elif defined(RAIN_STYLE)
    slope+=rainWake(p.xy,s.spread,u);
#endif
    float3 n=safe(float3(-slope,1.));
    float a=saturate(dot(-d,n));
    float3 r=reflect(d,n);r.z=abs(r.z);
    // Unpolarised Fresnel for air / fresh water, IOR 1.333.
    float ct=sqrt(.4375+.5625*a*a);
    float fresnel=.5*(sq((a-1.3333*ct)/(a+1.3333*ct))+sq((1.3333*a-ct)/(1.3333*a+ct)));
    Surface q;
    float3 sky;
    if(hit(w,p+float3(0,0,.001),r,size*2.,1u,q)){
        // The reflected path crosses the air twice.
        float3 reflected=bounce(w,q,r,l,u);
        if(q.kind==1)reflected*=1.24;
        if(q.kind>=23&&q.kind<=25)
            reflected+=float3(.14,.18,.164)*u.color.w*(.79+.31*q.col.g);
        sky=mist(reflected,q.p,r,q.dist,u);
    }else sky=air(r,u);
    float3 refr=refract(d,n,.7502);
    float depth=2.4;
    bool bottom=hit(w,p-float3(0,0,.001),refr,size*1.26,1u,q,6.);
    if(bottom)depth=q.dist;
    float lit=shadow(w,p+float3(0,0,.001),l,213.);
    // The suspended sediment in the rice plots is warmer than in the
    // open pond. Water over a shelf becomes pale only where it can see
    // the real bed. Small ripples focus light on the stones beneath.
    float vein=fbm(.181*p.xy+float2(-.017,.007)*time);
    float3 turbidity=creek?mix(float3(.0077,.072,.101),float3(.014,.197,.212),vein):
                             mix(float3(.041,.069,.062),float3(.104,.134,.072),vein);
    if(pool){
#ifdef PETAL_STYLE
        turbidity=mix(float3(.009,.049,.109),float3(.012,.146,.22),vein);
#else
        float2 gyre=float2(p.x*.38+p.y*.13,p.y*.21-p.x*.07);
        float swell=fbm(gyre*.73+float2(-.023,.009)*time+vein);
        vein=smoothstep(.27,.821,.42*vein+.58*swell);
        turbidity=mix(float3(.004,.019,.068),float3(.006,.124,.186),vein);
#endif
    }
    float3 pond=turbidity*(u.color.w*.66+lit*.123*u.sun.w*u.color.rgb);
    float shallow=.0;
    if(bottom){
        bool fish=q.kind>=23&&q.kind<=25;
        float3 transmission=exp(-(creek||pool?float3(2.68,1.78,1.66):float3(3.02,1.92,2.38))*depth);
#ifndef PETAL_STYLE
        if(pool&&!fish)transmission*=exp(-float3(1.37,1.55,1.27)*depth);
#endif
        float3 base=q.col*float3(.51,.68,.83)*u.color.w;
        float2 proj=q.p.xy+q.p.z*l.xy*.66;
        float2 wv=float2(noise(proj*1.41+.12*time),noise(proj.yx*1.69+4.6-.121*time));
        float2 waterline=proj*3.51+1.86*wv+.078*time;
        float a0=noise(waterline+.054*time);
        float a1=noise(waterline*1.312+float2(.083,-.27)*time+17.);
        float caustic=powr(1.-abs((a0+a1)*.5-.49),14.);
        float3 sunRay=-refract(-l,float3(0,0,1),.75);
        float vis=depth<=1.5?shadow(w,lift(q,sunRay),sunRay,140.):lit;
        float light=vis*u.sun.w*.223*(.39+.71*caustic+.33*caustic*caustic);
        base+=q.col*light*u.color.rgb*saturate(dot(q.n,sunRay));
        shallow=(1.-smoothstep(.0,.3,depth));
        if(fish){
            float flank=powr(saturate(dot(q.n,safe(l-refr))),68.);
            float mirror=powr(saturate(dot(q.n,safe(float3(-.55,.21,.83)-refr))),23.);
            float glitter=q.kind==24?.084:q.kind==25?1.31:.298;
            base+=float3(.82,.941,1.)*glitter*(flank*u.sun.w*vis+mirror*u.color.w);
            base+=q.col*u.color.w*float3(.298,.302,.297)*(.61+.71*caustic);
        }
        pond=mix(pond,base,transmission);
    }
    float shine=powr(saturate(dot(r,l)),2090.);
    float3 rgb=mix(pond,sky,fresnel)+u.sun.w*u.color.rgb*min(3.f,shine*5.5)*lit;
    rgb=mix(rgb,float3(.55,.641,.553)*(u.color.w*.68+.167*lit*u.sun.w),min(.61f,froth));
#ifndef PETAL_STYLE
    float waterLevel=creek||pool?1.f:0.f;
    float distanceMask=smoothstep(3.,10.7,s.dist);
    float optical=saturate(fresnel+(1.-fresnel)*(.012+.028*sq(1.-a))*(.51+.49*waterLevel));
    optical*=mix(.78,1.,distanceMask);
    float3 reflection=sky;
    reflection*=mix(float3(1.),float3(1.26,1.50,1.78),smoothstep(.19,.74,a)*waterLevel*distanceMask);
    if(pool){
        float body=smoothstep(3.6,12.,s.dist);
        optical+=body*(1.-optical)*.022;
        float3 inCloud=max(float3(0.),reflection-.66);
        reflection+=body*.19*inCloud;
        float shallowSky=smoothstep(.14,.78,a);
        reflection*=mix(float3(.94,1.,.992),float3(.81,.915,1.13),body*shallowSky);
    }
    float3 veil=pond*float3(.97,.978,1.095);
    rgb=mix(veil,reflection,optical);
    float kink=noise(p.xy*float2(42.,73.)+n.xy*4.-float2(.25,.48)*time);
    float flecks=smoothstep(.847,.976,kink)*smoothstep(.021,.057,length(slope));
    float spec=powr(saturate(dot(r,l)),2050.);
    float field=.055+.769*powr(saturate(dot(r,safe(float3(-.372,.571,.72)))),8.);
    float glitter=field*flecks*(1.01+4.56*waterLevel)*(.38+.62*distanceMask)*(1.-smoothstep(.021,.069,s.spread));
    if(pool){
        float fleck=noise(p.xy*float2(105.,173.)+time*.44+float2(29.)*slope);
        float sliver=smoothstep(.76,.96,fleck)*smoothstep(.88,.972,noise(p.xy*float2(9.,17.)+slope*7.3));
        glitter+=sliver*(1.24+1.22*field)*(1.-smoothstep(.024,.1,s.spread));
    }
    float edge=shallow*(1.-smoothstep(.19,.8,kink));
    rgb+=float3(.839,.924,1.)*glitter*lit*u.color.w*(.51+.49*vein);
    rgb+=u.sun.w*u.color.rgb*min(3.9f,spec*7.98)*lit;
    rgb+=float3(.054,.109,.11)*edge*u.color.w;
    rgb=mix(rgb,float3(.643,.75,.807)*(u.color.w*.64+.133*lit*u.sun.w),min(.71f,froth*1.15));
#endif
#ifdef PETAL_STYLE
    rgb=springWater(pond,sky,p,n,depth,a,fresnel,lit,froth,shine,u);
#endif
#ifdef RAIN_STYLE
    float4 skyMix=u.weather;
    float edgeRain=saturate(dot(-d,n));
    float glaze=(.051+.129*skyMix.x)*edgeRain*(1.-smoothstep(.33,.74,shallow));
    rgb=mix(rgb,sky,glaze);
    rgb+=float3(1.,.705,.338)*.048*skyMix.z*powr(saturate(dot(r,l)),22.);
#endif
    return mist(rgb,p,d,s.dist,u);
#endif
}

kernel void trace(instance_acceleration_structure scene [[buffer(0)]],device const Vtx *v [[buffer(1)]],
  device const uint2 *meshes [[buffer(2)]],device const Inst *inst [[buffer(3)]],device const float4 *mat [[buffer(4)]],
  constant Maps &maps [[buffer(5)]],device float4 *image [[buffer(6)]],constant Params &u [[buffer(7)]],
  constant uint2 &part [[buffer(8)]],constant float4 *pole [[buffer(9)]],
  constant uint &startRow [[buffer(10)]],uint2 localXY [[thread_position_in_grid]],ushort slane [[thread_index_in_simdgroup]]) {
    const uint lane=localXY.x % LANES;
    uint2 xy=uint2(localXY.x/LANES,localXY.y+startRow);
    World w={pole,scene,v,meshes,inst,mat,&maps};
    uint width=uint(u.film.x),samples=uint(u.film.w),index=xy.y*width+xy.x;
    float size=36./u.eye.w/width;
    float3 acc=0;
    float z=1300.;
    float2 off=float2(xy)+.5f-u.film.xy*.5;
#ifdef RAIN_STYLE
    if(abs(off.y)>=u.film.x*.25){
        if(!lane)image[index]=float4(0,0,0,1300.);
        return;
    }
#endif
    float3 axis=u.fwd.xyz+(u.right.xyz*off.x-u.up.xyz*off.y)*size;
    float aperture=u.eye.w*.0005/u.right.w;
    float2 pp=decorrelate(mixBits(index+721u));
    float2 lens=decorrelate(mixBits(index+1321u));
    float2 sun=decorrelate(mixBits(index+79u));
    float2 diffuse=decorrelate(mixBits(index+124971u));
    // Every lane for a pixel uses identical lens and pixel seeds. Interleave
    // the path index, then sum in exactly the original sample order.
    for(uint t=part.x;t<part.y;t+=LANES){
        uint i=t+lane;
        float a=float(i);
        float2 pixel=fract(pp+float2(.754877666,.569840291)*a)-.5;
        float2 hole=circle(fract(lens+float2(a*.8191725134,a*.6180339887)))*aperture;
        float2 light=circle(fract(sun+float2(.3983476,.328716)*a));
        float2 hemi=fract(diffuse+float2(.414213562,.732050808)*a);
        float3 o=u.eye.xyz+u.right.xyz*hole.x+u.up.xyz*hole.y;
        float3 d=safe(axis+u.right.xyz*(pixel.x*size-hole.x/u.fwd.w)+u.up.xyz*(pixel.y*size-hole.y/u.fwd.w));
#ifdef PETAL_STYLE
        float3 l=safe(u.sun.xyz+frame3(u.sun.xyz,light,0.)*.076);
#elif defined(RAIN_STYLE)
        float3 l=safe(u.sun.xyz+frame3(u.sun.xyz,light,0.)*(.036+.16*u.weather.x));
#else
        float3 l=safe(u.sun.xyz+frame3(u.sun.xyz,light,0.)*.026);
#endif
        Surface s;
        float3 color;
        if(hit(w,o,d,size,3u,s)){
            color=s.kind==2?water(w,s,d,u,size,l,light):shade(w,s,d,u,l,hemi,light);
            z=min(z,s.dist*dot(d,u.fwd.xyz));
        }else color=air(d,u);
        color=clamp(color,0.f,20.f);
#if LANES==1
        acc+=color;
#else
        #pragma clang loop unroll(full)
        for(ushort k=0;k<LANES;k++)
            acc+=simd_shuffle(color,ushort(slane - lane + k));
#endif
    }
#if LANES > 1
    #pragma clang loop unroll(full)
    for(ushort j=1;j<LANES;j*=2)
        z=min(z,simd_shuffle_xor(z,j));

#endif
    float3 rgb=acc/samples;
    float share=float(part.y-part.x)/samples;
    float3 dir=safe(axis);
    float depth=z/max(.1f,dot(dir,u.fwd.xyz));
    float jitter=fract(pp.x+.6180339*float(part.x)+.41421356*pp.y);
#ifndef YEAR_STYLE
    rgb+=shafts(w,u.eye.xyz,dir,depth,jitter,u,lane,slane)*share;
#endif
    // Only one writer per output pixel, also on the seasonal path without shafts.
    if(lane)return;
#ifndef YEAR_STYLE
    if(u.eye.y>65.&&u.eye.x> -65.){
        float gas=smoke(u.eye.xyz,dir,depth,u.film.z,float3(-10.75,122.22,.95))+
                  smoke(u.eye.xyz,dir,depth,u.film.z,float3(-21.37,119.49,.95))+
                  smoke(u.eye.xyz,dir,depth,u.film.z,float3(3.46,133.22,.95));
        rgb=mix(rgb,float3(.83,.86,.91)*u.color.w*share,saturate(gas));
        if(u.film.z>3227.5/24.&&u.film.z<182.35&&u.eye.y>113.){
            float steam=smoke(u.eye.xyz,dir,depth,u.film.z,float3(-7.933,120.728,u.film.z>=4208.5/24.?.493:.516),true);
            float night=(1.-smoothstep(.12,.48,u.color.w));
            float3 tint=float3(.843,.874,.938)*u.color.w+night*float3(.34,.18,.076);
            rgb=mix(rgb,tint*share,steam);
        }
    }
#endif
#ifdef RAIN_STYLE
    if(u.weather.x>.002)rgb=share*rainVeil(u.eye.xyz,dir,depth,rgb/share,u);
#endif
    if(part.x>0){float4 old=image[index]; rgb+=old.xyz; z=min(z,old.w);}
    image[index]=float4(rgb,z);
}
float Y(float3 c){return dot(c,float3(.2126,.7152,.0722));}
float3 tone(float3 c){
    // Filmic shoulder, gradual desaturation in luminous highlights.
    c=max(float3(.0),c);
    float3 f=c*(1.65*c+.039)/(c*(1.74*c+.69)+.132);
    return saturate(mix(f,float3(Y(f)),.055+.16*smoothstep(.35,2.75,Y(c))));
}
kernel void grade(device const float4 *image [[buffer(0)]],device uchar4 *out [[buffer(1)]],
  constant Params &u [[buffer(2)]],uint2 xy [[thread_position_in_grid]]){
    int2 dim=int2(u.film.xy);
    uint id=xy.y*dim.x+xy.x;
    float4 src=image[id];
    float2 uv=(float2(xy)+.5)/u.film.xy-.5;
#ifdef RAIN_STYLE
    if(abs(uv.y)*u.film.y>=u.film.x*.25){
        out[id]=uchar4(0,0,0,255);return;
    }
#endif
    float3 c=src.xyz;
    float z=src.w;
    float f=u.eye.w*.001;
    float coc=(f*f/max(.01f,u.right.w*(u.fwd.w-f)))*abs(1.-u.fwd.w/z)*u.film.x/.072;
    float bokeh=smoothstep(.4,4.,coc);
    float weight=1.;
    float3 glow=0.;
    float angle=decorrelate(mixBits(id)).x*6.283;
    float mixKernel=mix(1.51,3.9,bokeh);
    for(int k=0;k<32;k++){
        float a=(k+.33)/32.;
        float2 disk=float2(cos(angle),sin(angle));
        angle+=2.39996;
        int2 q=clamp(int2(xy)+int2(round(disk*mixKernel*sqrt(a))),int2(0),dim-1);
        float4 v=image[q.y*dim.x+q.x];
        float dl=(Y(v.xyz)-Y(src.xyz))/(.017+Y(src.xyz));
        float w=exp(-a*1.89-dl*dl*mix(15.,1.3,bokeh));
        w*=mix(.68,1.,bokeh);
        c+=w*v.xyz;weight+=w;
        q=clamp(int2(xy)+int2(round(disk*(.4+a*a*dim.x*.028))),int2(0),dim-1);
        float3 hot=image[q.y*dim.x+q.x].xyz;
        glow+=min(float3(4.),hot)*smoothstep(.29,2.21,max(hot.x,max(hot.y,hot.z)));
    }
#ifdef PETAL_STYLE
    c=springPrint((c/weight+glow*(.066/32.))*exp2(u.up.w)*(.99-dot(uv,uv)*.26));
#elif defined(YEAR_STYLE)
    c=yearPrint((c/weight+glow*(.073/32.))*exp2(u.up.w)*(1.-dot(uv,uv)*.379),u);
#elif defined(RAIN_STYLE)
    c=rainPrint((c/weight+glow*float3(.157,.14,.131)/32.)*exp2(u.up.w)*(.989-dot(uv,uv)*.572),u);
#else
    c=c/weight+glow*(.078/32.);
    float day=smoothstep(.08,.56,u.color.w);
    c*=exp2(u.up.w)*(.957-dot(uv,uv)*.457)*(1.+day*.108);
    float subject=smoothstep(.009,.081,Y(c))*(1.-smoothstep(.123,.58,Y(c)));
    c+=subject*day*float3(.002,.004,.008);
    c*=mix(float3(.91,.998,1.082),float3(1.024,1.014,.97),smoothstep(.04,.43,Y(c)));
    c=tone(c);
    float l=Y(c);
    c=mix(float3(l),c,1.024);
    c=mix(c,smoothstep(float3(.0),float3(1.),c),.122*day);
    c*=mix(float3(.986,1.005,1.043),float3(1.029,1.004,.977),smoothstep(.032,.63,l));
    c=powr(max(c,float3(.0)),float3(.462));
    c+=float3(.025,.031,.047)*(1.-c);
#endif
#ifdef YEAR_STYLE
    c+=.007*(decorrelate(mixBits(id+uint(round(u.film.z*60.))*53u)).x-.5);
#else
    c+=.009*(decorrelate(mixBits(id+uint(u.film.z*24.)*53u)).x-.5);
    c*=smoothstep(.0,.74,u.film.z)*(1.-smoothstep(246.4,248.,u.film.z));
#endif
    out[id]=uchar4(uchar3(saturate(c)*255.+.5),255);
}

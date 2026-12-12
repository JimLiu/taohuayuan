// 墨渡 · the stage shared by the standalone renderer and the live WASM build.
// No DOM, graphics driver, run time, mutable state or pseudo-random timeline.
#pragma once
namespace ink {
using U = unsigned int;
using Byte = unsigned char;

inline float lo(float a,float b){return a < b ? a : b;}
inline float hi(float a,float b){return a > b ? a : b;}
inline float sat(float x){return hi(0,lo(x,1));}
inline float absf(float x){return __builtin_fabsf(x);}
inline float fract(float x){return x-__builtin_floorf(x);}
inline float sq(float x){return x*x;}
inline float smooth(float a,float b,float x){
    float t=sat((x-a)/(b-a));
    return t*t*(3-2*t);
}
inline float mix(float a,float b,float t){return a+(b-a)*t;}
constexpr float pi=3.141592653589793f;
struct V {
    float x,y,z;
    V operator-()const{return {-x,-y,-z};}
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
    V operator*(float k)const{return {x*k,y*k,z*k};}
    V operator/(float k)const{return *this*(1.f/k);}
    V& operator+=(V b){x+=b.x;y+=b.y;z+=b.z;return *this;}
    V& operator*=(float k){x*=k;y*=k;z*=k;return *this;}
};
inline V splat(float c){return {c,c,c};}
inline V mix(V a,V b,float t){return a+(b-a)*t;}
inline V saturate(V c){return {sat(c.x),sat(c.y),sat(c.z)};}
inline V get(const float *p){return {p[0],p[1],p[2]};}
inline void set(float *p,V a){p[0]=a.x;p[1]=a.y;p[2]=a.z;}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float length(V u){return __builtin_sqrtf(dot(u,u));}
inline V unit(V u){return u/__builtin_sqrtf(hi(1.e-18f,dot(u,u)));}
inline float luma(V c){return .239f*c.x+.666f*c.y+.095f*c.z;}
inline float hash(int x,int y){
    U a=U(x)*0x8da6b343u+U(y)*0xd8163841u+0x7f4a7c15u;
    a=(a^(a>>16))*0x21f0aaadu;
    a=(a^(a>>15))*0x735a2d97u;
    return float((a^(a>>15))>>8)*(1.f/16777216.f);
}
inline float noise(float u,float v){
    float i=__builtin_floorf(u),j=__builtin_floorf(v);
    float f=u-i,g=v-j; f=f*f*(3-2*f);g=g*g*(3-2*g);
    const int x=int(i),y=int(j);
    return mix(mix(hash(x,y),hash(x+1,y),f),mix(hash(x,y+1),hash(x+1,y+1),f),g);
}
inline float sin1(float x){
    // Reduce into the first two quadrants in double precision, then use a
    // degree-11 polynomial. This also avoids 150k JS imports on windy frames.
    double a=double(x)*.15915494309189533577;
    float b=float((a-__builtin_floor(a+.5))*6.2831853071795864769);
    if(b>pi*.5f)b=pi-b;
    if(b< -pi*.5f)b=-pi-b;
    float r=b*b;
    return b*(1.f+r*(-.166666667f+r*(.008333333f+r*(-.0001984127f+
                   r*(.00000275573f-r*.000000025052f)))));
}
inline float cos1(float x){return sin1(x+1.570796327f);}
struct Paint {float rough,scale,kind,map;};
struct Breeze {U id;float strength,phase,seed;};
struct Floaters { U start,count; V origin;float height; };
struct Leaf {float x,y,phase,fall,tilt,spin,size;};
struct Packed {
    unsigned short pos[3],mat;
    signed char normal[4];
    Byte color[4];
    __UINT16_TYPE__ uv[2];
};
static_assert(sizeof(Packed)==20 && sizeof(V)==12);

// First lay down colour in *object space*. A changing point of view never
// drags the ink across a garment. The two dogs still have distinct coats.
constexpr V paper={.971f,.945f,.857f}, carbon={.075f,.111f,.119f};
inline V pigment(V s,V p,int k,bool hasMap) {
    float y=luma(s);
    float vein=noise((p.x+.47f*p.y)*7.5f,p.z*1.43f+.98f*p.y);
    float base=sat(.06f+.94f*y+.156f*(vein-.5f));
    V c=mix(carbon,paper,base);
    bool blossom=s.x>1.06f*s.y && s.x>.42f;
    switch(k){
        case 1:
            if(blossom) c=mix(V{.732f,.062f,.105f},V{1,.824f,.739f},smooth(.14f,.936f,s.y));
            else c=mix(V{.036f,.106f,.133f},V{.413f,.626f,.498f},sat(1.26f*base-.067f));
            break;
        case 2: return s;
        case 3: c={.423f,.468f,.438f};break;
        case 4:
            if(blossom) c=mix(V{.756f,.312f,.122f},V{.98f,.797f,.337f},sat(y));
            else c=mix(V{.153f,.241f,.226f},V{.829f,.754f,.43f},sat(1.09f*base+.13f));
            break;
        case 5:
            c=hasMap ? V{1,.89f,.782f}:mix(V{.284f,.149f,.104f},V{1,.814f,.626f},sat(1.28f*y));
            break;
        case 6: c=hasMap?s*1.02f:mix(carbon,paper,y);break;
        case 7:
            c=mix(V{.086f,.098f,.1f},V{.68f,.561f,.399f},base);
            if(s.x>s.y*1.56f && s.x>.47f)c=mix(c,V{.661f,.168f,.117f},.62f);
            break;
        case 8:
            if(s.x>1.17f*s.z && s.x>1.12f*s.y)
                c=mix(V{.409f,.116f,.095f},V{.947f,.521f,.303f},base);
            else if(s.z>s.x*1.1f)
                c=mix(V{.031f,.124f,.161f},V{.169f,.553f,.565f},base*1.23f);
            else c=mix(V{.121f,.147f,.151f},V{.948f,.882f,.733f},base);
            break;
        case 9:
            c=mix(V{.206f,.27f,.27f},V{.946f,.896f,.731f},base);
            break;
        case 10: c=carbon*.58f+s*.22f;break;
        case 11: case 12: case 13:
            c=mix(c,s,.58f);break;
        case 14: case 15: c={1.f,.641f,.218f};break;
        case 16: c=mix(V{.09f,.133f,.162f},V{.94f,.89f,.773f},base);break;
        case 17:
            c=mix(V{.268f,.185f,.111f},V{.89f,.717f,.403f},base);
            break;
        case 28: case 29:
            c=mix(V{.018f,.043f,.055f},V{.396f,.477f,.47f},sat(base*1.18f));break;
        case 18:
            c=mix(c,s,.633f);
            if(s.x>s.y*1.66f)c=mix(c,V{.813f,.168f,.145f},.29f);
            break;
        case 19: c=mix(V{.067f,.157f,.171f},V{.435f,.51f,.429f},base);break;
        case 20: case 21: case 22: case 27: c=mix(paper,V{.513f,.757f,.714f},.57f-.48f*y);break;
        case 23: case 24: case 25: case 26: c=mix(c,s,.58f);break;
        default: c=mix(c,s,.301f);
    }
    return saturate(c);
}

inline V position(const Packed &v,V offset,V extent){
    return offset+extent*V{float(v.pos[0]),float(v.pos[1]),float(v.pos[2])};
}
inline V colour(const Packed &v){
    return V{float(v.color[0]),float(v.color[1]),float(v.color[2])}*(1.f/255.f);
}
inline Byte quant(float v){return Byte(sat(v)*255.f+.5f);}
inline V dab(const Packed &v,V position,Paint paint){
    V c=pigment(colour(v),position,int(paint.kind),paint.map>0);
    // Quantise once, identically on Metal-via-WebGPU, GL and the CPU.
    return V{float(quant(c.x)),float(quant(c.y)),float(quant(c.z))}*(1.f/255.f);
}

// Handheld camera remains tied to each Blender focus point. Give the
// mountain establishing shots more negative space, leave action readable.
inline void lens(float *v,float sec){
    float landscape=smooth(5.1f,18.f,v[7]);
    float lateMist=smooth(214.f,219.f,sec)*(1-smooth(223.f,224.4f,sec));
    float angle=landscape*(.0115f*sin1(sec*.347f)+.0067f*sin1(sec*.872f))+.024f*lateMist;
    float ca=cos1(angle),sa=sin1(angle);
    V f=get(v+4),target=get(v)+f*v[7];
    f=unit(V{f.x*ca-f.y*sa,f.x*sa+f.y*ca,f.z});
    V right=unit(cross(f,V{0,0,1}));
    set(v,target-f*v[7]);set(v+4,f);set(v+8,right);set(v+12,cross(right,f));
    v[3]*=1-.034f*landscape-.037f*lateMist;
}

inline void wind(float *dst,const float *rest,const Breeze *b,U count,float sec){
    for(U i=0;i<count;++i) {
        auto [id,a,p,v]=b[i];
        float g=a*(.68f*sin1(p+sec*1.72f)+.32f*cos1(v+sec*3.22f)+.19f*sin1(sec*5+.8f*p));
        float e=-.38f*g+.1862f*a*sin1(2.47f*sec+.37f*v-p);
        float sx=sin1(e),cx=cos1(e),sy=sin1(g),cy=cos1(g);
        for(U j=id*12;j<id*12+9;j+=3){
            float z=rest[j+1]*sx+rest[j+2]*cx;
            dst[j]=rest[j]*cy+z*sy;
            dst[j+1]=rest[j+1]*cx-rest[j+2]*sx;
            dst[j+2]=-rest[j]*sy+z*cy;
        }
    }
}
inline void rain(float *dst,const Floaters &a,const Leaf *leaf,float sec){
    for(U j=0;j<a.count;++j) {
        auto [dx,dy,phase,fall,tilt,spin,sz]=leaf[j];
        float *m=dst+12*(a.start+j);
        float h=fract(phase+fall*sec),b=tilt+spin*sec;
        float wave=sec*1.3f+dy*.255f;
        float r=hi(.00001f,sz*lo(1,32*lo(h,1-h)));
        float y=sin1(b),x=sin1(y),z=sin1(wave),X=cos1(y),Y=cos1(b),Z=cos1(wave);
        set(m,V{Y*Z,Y*z,-y}*r);
        set(m+3,V{Z*y*x-X*z,z*y*x+X*Z,Y*x}*r);
        set(m+6,V{Z*y*X+z*x,z*y*X-Z*x,Y*X}*r);
        set(m+9,a.origin+V{dx+z+y*.119f+h*1.42f,dy+h*.89f,(1-h)*a.height});
    }
}
} // namespace ink

// A freestanding translation unit. Memory is owned by this WASM instance.
// JS hands the vertex stream to the same pigment brush as the CPU renderer.
#include "../src/brush.hpp"
#include "../src/rain.hpp"
using namespace ink;

extern "C" {
void weather(float* camera,float sec,float* out){
    tingyu::camera(camera,camera+4,camera+8,camera+12,camera+16,camera+20,sec,out);
}
int paint(Packed* src,U count,const Paint* paints,U materials,
          float x,float y,float z,float dx,float dy,float dz) {
    for(U i=0;i<count;++i){
        auto &v=src[i];
        if(v.mat>=materials)return -1;
        auto p=position(v,{x,y,z},{dx,dy,dz});
        auto c=dab(v,p,paints[v.mat]);
        v.color[0]=quant(c.x);v.color[1]=quant(c.y);v.color[2]=quant(c.z);
    }
    return 0;
}
int conduct(float* camera,float sec,float *m,const float* rest,U count,const Breeze* b,U n,const Floaters* a){
    if(a->start>count || a->count>count-a->start)return -1;
    for(U i=0;i<n;++i)if(b[i].id>=count)return -2;
    lens(camera,sec);
    wind(m,rest,b,n,sec);
    rain(m,*a,reinterpret_cast<const Leaf*>(a+1),sec);
    return 0;
}
}

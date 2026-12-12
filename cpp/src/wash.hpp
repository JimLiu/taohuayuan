#pragma once
#include "raster.hpp"

namespace ink {
inline float fbm(float x,float y){
    return .547f*noise(x,y)+.284f*noise(x*2.11f-y*.74f,x*.74f+y*2.11f)
            +.169f*noise(x*5.21f+y*.67f,-x*.67f+y*5.21f);
}
struct Sheet {
    struct Spot {float tooth,soak,edge;};
    U w,h;
    vector<Spot> dots;
    Sheet(U width,U height):w(width),h(height),dots(size_t(w)*h) {
        float scale=1920.f/w;
        for(U y=0;y<h;++y)for(U x=0;x<w;++x){
            float u=x*scale,v=y*scale;
            float deckle=fbm(.0131f*u,.0176f*v);
            float grain=noise(u*.72f,v*1.15f);
            float fibre=noise(u*.069f+.001f*v,v*1.39f);
            float cross=noise(v*.097f,u*.36f);
            float dip=noise(u*.055f+fibre*.44f,v*.044f+grain*.33f);
            float tooth=.027f*(fibre+grain-1)+.021f*(deckle+cross-1)+.008f*(hash(x,y)-.5f);
            dots[y*w+x]={tooth,.36f+.66f*smooth(.127f,.89f,deckle)+.215f*grain,.24f+.78f*dip};
        }
    }
};
struct Light {
    const Action& a;
    const Pass& occluder;
    float day,night;
    Light(const Action& action,const Pass& shadow):a(action),occluder(shadow){
        day=smooth(.077f,.487f,a.shot.v[23]);night=1-day;
    }
    float direct(V p,V n)const{
        const auto& g=occluder.gate;
        float texel=1/g.focal;
        auto q=g.camera(p+n*(texel*.78f));
        float x=q.x*g.focal+g.w*.5f-.5f,y=q.y*g.focal+g.h*.5f-.5f;
        if(x<0||x>=g.w-1||y<0||y>=g.h-1)return .76f;
        auto data=occluder.depth.data()+U(y)*g.w+U(x);
        float here=g.farClip-q.z+.72f*texel;
        return mix(mix(data[0]<=here,data[1]<=here,x-U(x)),mix(data[g.w]<=here,data[g.w+1]<=here,x-U(x)),y-U(y));
    }
    V sky(V d)const{
        float t=a.t;
        float q=1/hi(.09f,d.z+.18f);
        float air=fbm(d.x*q*.72f+.009f*t,d.y*q*1.53f-.0043f*t);
        return paper-V{.163f,.117f,.064f}*((.23f+sat(d.z)*.37f)*smooth(.14f,.72f,air));
    }
    V haze(V color,V p,float dist)const{
        if(dist<2.51f)return color;
        float valley=smooth(.23f,.698f,fbm(p.x*.052f+.047f*a.t+p.z*.003f,p.y*.052f-.0081f*a.t+p.z*.112f));
        float curl=(.56f+1.23f*valley)*std::exp(-.063f*hi(0,p.z));
        float wet=.0111f+.00179f*(1-smooth(.14f,4.67f,a.shot.v[19]))+.0049f*curl;
        float wash=(dist-2.51f)*(.195f+.733f*smooth(4,59,dist))*wet;
        if(a.frame>=5248&&a.frame<5387 &&p.y<10)
            wash+=(dist-2.51f)*(.047f+.128f*curl)*smooth(218.65f,224.2f,a.t);
        return mix(paper+V{-.028f,-.013f,.008f}*valley,color,std::exp(-wash));
    }
    V texture(const Surface &g,V p)const{
        if(g.paint.map<=0)return g.dye;
        float u=g.u,v=1-g.v;
        if(g.paint.scale<0){
            V n=g.n;p*=(-g.paint.scale);
            if(absf(n.z)>hi(absf(n.x),absf(n.y))){u=p.x;v=-p.y;}
            else {u=absf(n.y)>absf(n.x)?p.x:p.y; v=-p.z;}
        }
        auto c=a.texture(g.paint,u,v);
        return g.dye*V{float(c[0]),float(c[1]),float(c[2])}*(1.f/255.f);
    }
    // Mineral green in the distant ranges is mixed into the paper. Keep
    // the tall vertical strokes in world space as the camera goes by.
    V cliffs(int k,V p,float nd)const{
        float x=p.x*.132f+p.z*.018f,y=p.y*.188f+p.z*.094f;
        float smoke=fbm(x,y);
        float ledge=fbm(x*7.8f+1.71f*smoke,y*2.03f+1.17f*smoke);
        if(k==3){
            float dry=smooth(.41f,.71f,noise(x*34.8f+4.1f*ledge,y*1.78f+smoke));
            float cliff=.077f+.563f*smoke+.31f*ledge+.073f*nd+.092f*dry;
            return mix(V{.107f,.174f,.203f},paper,sat(cliff));
        }
        return mix(V{.039f,.139f,.16f},V{.619f,.714f,.644f},sat(.16f*nd+.61f*smoke+.29f*ledge-.062f));
    }
    V subject(const Surface &g,V p,V ray,float dist)const {
        V n=g.n;
        if(dot(n,ray)>0)n=-n;
        int k=g.k;
        float nd=dot(n,a.sun);
        if(k==3||k==19)return haze(cliffs(k,p,nd),p,dist);
        if(k==14||k==15)return haze(V{1.04f,.764f,.26f},p,dist);
        float lit=direct(p,n);
        V c=texture(g,p);
        float v=sat(-dot(n,ray));
        if(k==25){
            // Reserve carbon for the pupil and unpainted silk for the two
            // small highlights already modelled on the cornea.
            float y=luma(c);
            V dark=mix(V{.017f,.027f,.031f},V{.269f,.132f,.051f},smooth(.085f,.313f,y));
            V upper=unit(V{-.34f,-.21f,.86f}-ray);
            float spec=powf(sat(dot(n,upper)),65.f);
            float glint=hi(spec,smooth(.307f,.571f,y));
            return haze(mix(dark,paper*1.43f,glint),p,dist);
        }
        if(k==30){
            float cleft=1-smooth(.004f,.011f,absf(g.p.x));
            float horn=smooth(.004f,.101f,g.p.z)*(.36f+.61f*v)*(.74f+.26f*lit);
            return haze(mix(V{.066f,.091f,.091f},V{.437f,.382f,.297f},horn)*(1-.68f*cleft),p,dist);
        }
        float qx=g.p.x-.261f*g.p.z,qy=g.p.y+.664f*g.p.z;
        float brush=fbm(qx*7.21f+1.103f*g.p.z,qy*1.72f+2.11f*g.p.z);
        float key=.36f+.216f*n.z+.51f*nd*lit+.197f*lit;
        float cut=sat(key+.12f*(brush-.5f));
        float grade=.137f*smooth(.221f,.266f,cut)+.17f*smooth(.53f,.624f,cut)+
                    .142f*smooth(.771f,.858f,cut)+.551f*cut;
        float dry=.28f*brush+.72f*noise(qx*18.41f+.923f*brush,qy*5.14f+.061f*brush);
        if(k==9||k==7||k==17){
            c=mix(c,splat(luma(c)),.392f)+V{.069f,.095f,.118f}+splat(.093f*brush);
        }
        V base=c*mix(V{.58f,.661f,.682f},V{1.14f,1.11f,1.022f},grade);
        float water=.058f+.167f*grade;
        if(k==1||k==4){
            if(c.x>1.12f*c.y){
                base=c*(.884f+.193f*grade);
                water=.085f+.205f*brush;
            }else{
                base=base*mix(splat(1),V{1.14f,1.f,.862f},key*.57f);
                water=.045f+.239f*dry;
            }
        }else if(k==5){
            float y=.33f*c.x+.562f*c.y+.108f*c.z;
            V earth=mix(c,V{1.08f,1,.96f}*y,.413f);
            base=earth*mix(V{.967f,.93f,.901f},V{1.149f,1.14f,1.096f},grade);
            water=.06f+.16f*grade;
        }else if(k==6||k==10)water=.009f+.074f*grade;
        if(k==8||k==17||k==18||k==16||k==28)base*=.923f+.162f*dry;
        if(k==8||k==28){
            float crease=noise(59.2f*g.u+6.3f*brush,9.2f*g.v);
            base+=V{.044f,.049f,.061f}*(grade*dry+.54f*smooth(.77f,.864f,crease));
            water*=.86f;
        }
        if(k==9||k==16||k==7){
            // A broken side-brush, in register with stones and wood.
            float band=noise(qx*82+7.6f*brush,qy*11+1.28f*dry);
            float fibre=smooth(.74f,.89f,band)*smooth(.36f,.62f,brush);
            base*=.977f+.079f*dry-.29f*fibre;
        }
        float rim=1-smooth(.011f,.208f,v+.027f*brush);
        V color=mix(base,paper,water);
        // Boneless colour washes in the canopy and blossoms. Hard contour
        // only at a dark branch, a collar, a cap or the profile of a face.
        float line=(k==1||k==4||k==19)?.238f:k==5?.659f:1.f;
        color=mix(color,V{.046f,.078f,.094f},line*rim*(.352f+.28f*dry));
        if(k==20||k==21||k==22||k==27)color=mix(color,paper,.771f);
        // Concentrated ink in the downhill fissures, a belly stroke on
        // stone and lime. As the tip dries the paper shows through.
        if(k==9||k==16||k==17||k==7||k==0||k==4){
            float grey=luma(color);
            float brush2=noise(qx*1.714f+.113f*brush,qy*1.514f);
            float shade=sat(1.31f*grey-.109f+(.086f*dry+.217f*brush2-.143f));
            if(k==9)shade=sat(.073f+1.074f*shade+.114f*(brush2-.49f));
            if(k==16)shade=sat(.091f+1.092f*shade+.091f*(brush2-.49f));
            if(k==7)shade=sat(.961f*shade-.117f);
            if(k==4)shade=sat(shade+.059f);
            V glaze=mix(V{.033f,.061f,.075f},paper,shade);
            color=mix(color,glaze,k==4?.607f:k==0?.387f:.757f);
        }
        if(k==1&&c.x>1.1f*c.y){
            color=mix(color,V{.71f,.118f,.118f},.335f*smooth(.514f,.78f,brush));
        }
        if(p.y>106&&p.x>-20&&p.x<14&&night>0){
            float near1=dot(p-V{-7.53f,121.06f,.622f},p-V{-7.53f,121.06f,.622f});
            float near2=dot(p-V{6.759f,120.64f,2.23f},p-V{6.759f,120.64f,2.23f});
            float glow=(.199f/(near1+.122f)+.76f/(near2+.39f))*(1+.041f*sin1(a.t*17.8f));
            color=mix(color,V{1.184f,.752f,.286f},.84f*night*sat(glow));
        }
        if(p.y>42.f&&p.y<65.f&&absf(p.x)<3.22f){
            float gorge=smooth(42.f,47.f,p.y)*(1-smooth(58.f,65.f,p.y));
            color=mix(color,V{.023f,.062f,.08f},gorge*(.52f-.216f*grade+.12f*(dry-.5f)));
        }
        if(!a.feet.empty() && n.z>.42f && p.z<.23f && p.y>78 && p.y<91){
            float contact=0;
            for(auto foot:a.feet){
                V delta=p-foot;
                if(absf(delta.x)>.35f || absf(delta.y)>.44f)continue;
                float gap=hi(0,-delta.z),scale=1+gap*4.5f;
                float r2=(sq(delta.x/.116f)+sq((delta.y-.015f)/.172f))/sq(scale);
                float trace=smooth(-.105f,-.005f,delta.z)*(1-smooth(.012f,.065f,delta.z));
                contact=hi(contact,trace*(.74f*std::exp(-1.07f*r2)+.23f*std::exp(-.31f*r2)));
            }
            color=mix(color,V{.056f,.076f,.071f},contact*(.86f+.125f*brush));
        }
        return haze(color,p,dist);
    }
    void develop(Pass &pass)const{
        auto& g=pass.gate;
        for(U y=0;y<g.h;++y)for(U x=0;x<g.w;++x){
            U i=y*g.w+x;
            auto ray=g.ray(x,y);
            auto len=length(ray);
            float dist=len/pass.depth[i];
            if(!pass.pixels[i].triangle)pass.image[i]=sky(ray/len);
            else{
                auto p=g.eye+ray/pass.depth[i];
                if(g.mirror)dist*=sat((p.z-g.level)/hi(.001f,p.z-g.eye.z));
                auto surface=pass.sample(a,i);
                pass.kind[i]=Byte(surface.k);
                pass.image[i]=subject(surface,p,ray/len,dist);
            }
        }
    }
};

struct Water {
    const Action& a;
    const Light& light;
    const Pass& mirror;
    struct Ring{float x,y,s,age;};
    vector<Ring> marks;
    float sn,cs;
    Water(const Action& action,const Light& lighting,const Pass& reflected):
        a(action),light(lighting),mirror(reflected){
        for(auto &h:a.s.taps){
            float age=(a.frame-h.when)/24.f;
            if(age>=0 && age<=1.64f)marks.push_back({h.x,h.y-(h.y<50?.134f*age:0.f),h.strength,age});
        }
        for(U j:{0u,5u}){
            auto pole=a.s.poles[a.frame>j?a.frame-1-j:0];
            if(pole.z<.01f)marks.push_back({pole.x,pole.y,.58f,.09f+.038f*j});
        }
        sn=sin1(a.shot.v[31]);cs=cos1(a.shot.v[31]);
    }
    V ink(V p,V d,float depth,V under,float x,float y)const{
        float t=a.t;
        float u=p.x-.031f*t,v=p.y+.109f*t;
        float twist=noise(.91f*u,.91f*v)-.5f;
        float wind=noise(.68f*u-.081f*t,.47f*v+.116f*t);
        float h=.034f*sin1(6.7f*u-3.9f*v-t*7.69f)+.022f*sin1(14.18f*v-9.13f*u-t*12.49f+2*twist);
        float r=.017f*sin1(19.64f*u+7.3f*v-13.42f*t+twist)+.033f*sin1(20.17f*v-13.79f*t+2.65f*twist);
        h*=wind;r*=wind;
        float foam=0;
        auto boat=a.shot.v+28;
        if(p.y<50&&boat[2]>-4){
            float dx=p.x-boat[0],dy=p.y-boat[1];
            float angle=dx*cs+dy*sn,lateral=absf(angle),aft=dx*sn-dy*cs;
            if(lateral<4&&aft>-4&&aft<10){
                float fold=lateral-.62f-.339f*(aft+1.7f),fold2=lateral-.42f-.241f*(aft-1.87f);
                float wake=.115f*cos1(21*fold)*std::exp(-2.22f*absf(fold)-.18f*absf(aft))*(1-smooth(1.3f,3.8f,-aft))
                       +.143f*cos1(28*fold2+.49f*sin1(t*1.32f))*std::exp(-2.2f*absf(fold2)-.215f*absf(2-aft))*smooth(1,2.5f,aft);
                h+=std::copysign(1.f,angle)*wake;
                r+=wake*.29f;
                foam+=.62f*smooth(.4f,2,aft)*std::exp(-sq((lateral-.23f*aft-.075f)/(.052f+.049f*hi(0,aft)))-.38f*absf(aft-2))*noise(u*48,v*48);
            }
        }
        for(auto b:marks){
            float dx=p.x-b.x,dy=p.y-b.y,rr=dx*dx+dy*dy;
            if(rr>2.01f)continue;
            float rad=std::sqrt(rr),ring=rad-.63f*b.age+.012f*twist;
            float power=b.s*(1-smooth(.57f,1.63f,b.age))*std::exp(-sq(ring/(.053f+.082f*b.age)));
            float force=.331f*cos1(61*ring)*power/(hi(.006f,rad)*(1+2.23f*b.age));
            h+=dx*force;r+=dy*force;foam+=.274f*power*smooth(.48f,.82f,noise(17*u,53*v));
        }
        V n=unit(V{-h,-r,1});
        float angle=sat(-dot(d,n));
        auto reflection=mirror.read(x*.5f-.18f*h*mirror.gate.w,y*.5f-.34f*r*mirror.gate.h);
        float bend=fbm(u*.794f-h,v*.794f-r);
        float stroke=noise(.51f*u+2.19f*bend-12*h,16.22f*v+1.81f*bend-12*r);
        auto ground=mix(V{.167f,.441f,.457f},V{.859f,.917f,.829f},.263f+.165f*light.direct(p,n)+.595f*bend);
        V out=mix(ground,reflection,.337f+.388f*sq(1-angle));
        out=mix(out,under,.91f*std::exp(-2.69f*depth*hi(.37f,angle)));
        out=mix(out,paper,sat(.732f*smooth(.836f,.943f,stroke)+foam*1.73f));
        return out-V{.142f,.112f,.101f}*(1-smooth(.054f,.154f,stroke));
    }
    void overlay(Pass &pass,const vector<float> &dry)const{
        auto &g=pass.gate;
        for(U y=0;y<g.h;++y)for(U x=0;x<g.w;++x){
            U i=y*g.w+x;
            if(pass.depth[i]<=dry[i])continue;
            V ray=g.ray(x,y);
            auto p=g.eye+ray/pass.depth[i];
            float depth=1/dry[i]-1/pass.depth[i];
            V color=ink(p,unit(ray),depth,pass.image[i],x,y);
            pass.kind[i]=2;
            pass.image[i]=light.haze(color,p,length(ray)/pass.depth[i]);
        }
    }
};
} // namespace ink

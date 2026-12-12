// 听雨 · C++17 shooting script, shared by the Metal camera and WebAssembly.
// Coordinates in the same metric Z-up space as the Blender scene.
#pragma once
#include "brush.hpp"
namespace tingyu {
using ink::V;
using ink::get;
using ink::set;
using ink::mix;
using ink::smooth;
using ink::unit;
using ink::length;
using ink::cross;

// Weather = drops through the lens cone, wetness on exposed surfaces,
// warm light through a break in the cloud, and the local shelter factor.
inline void camera(float* eye,float* fwd,float* right,float* up,float* sun,
                   float* color,float sec,float* weather){
    const float f=sec*24.f;
    const auto shot=[f](int first,int next){return f>=first-.5f&&f<next-.5f;};
    float rain=0,wet=0,honey=0,inside=0,cloud=0;
    if(f<1590.5f){
        rain=(.375f+.164f*smooth(18,26,sec)+.285f*smooth(36.4f,44.6f,sec))
              *(1-smooth(52.9f,55.6f,sec));
        wet=1-.45f*smooth(53,57,sec);
        inside=smooth(53,56,sec);
        honey=.177f+.24f*smooth(12,21,sec)-.34f*smooth(36,44,sec);
        cloud=(.78f+.157f*smooth(34,42,sec))*(1-.68f*inside);
    } else if(f<3171.5f){
        const float opening=smooth(66.63f,74.82f,sec);
        rain=.18f*(1-smooth(66.5f,69.42f,sec));
        wet=.78f-.545f*smooth(68,95,sec);
        honey=.61f*opening+.16f*smooth(94,116,sec);
        cloud=.69f-.624f*opening;
    } else if(f<4208.5f){
        inside=shot(3228,3288)||shot(3402,3560)||shot(3771,4209)?1.f:.0f;
        honey=.772f-.54f*smooth(149.5f,169,sec);
        cloud=.22f+.44f*smooth(150,172.3f,sec);
        wet=.16f+.633f*smooth(149,166,sec);
        rain=(1-inside)*.31f*smooth(150,156.42f,sec);
    } else if(f<4376.5f){
        inside=shot(4277,4329)?1.f:0.f;
        rain=shot(4209,4277)?.488f:shot(4329,4377)?.122f:0.f;
        wet=.92f; honey=.138f; cloud=.561f;
    } else if(f<4604.5f){
        wet=.84f; honey=.575f; cloud=.315f;
    } else if(f<4805.5f){
        inside=smooth(192.26f,194.57f,sec)*(1-smooth(198.77f,200.3f,sec));
        wet=.86f; cloud=.359f; honey=.238f;
    } else if(f<5386.5f){
        inside=shot(4973,5089)?1.f:0.f;
        rain=(1-inside)*(.23f+.29f*smooth(200.7f,206.4f,sec)+.468f*smooth(207,212,sec));
        wet=.68f+.32f*smooth(201,215,sec);
        honey=.44f*(1-smooth(205.4f,211.2f,sec));
        cloud=.51f+.45f*smooth(205.4f,212,sec);
    } else if(f<5732.5f){
        inside=1; wet=.978f; honey=.212f; cloud=.74f;
    } else {
        const float sunset=smooth(240.48f,243.82f,sec);
        rain=.914f*(1-smooth(240.94f,243.27f,sec));
        wet=1-.462f*smooth(243,247,sec);
        honey=.023f+.977f*sunset;
        cloud=.919f-.889f*sunset;
    }
    weather[0]=rain;weather[1]=wet;weather[2]=honey;weather[3]=inside;

    // Keep the vertical field of the original negative in the 2:1 aperture.
    eye[3]*=.897f;
    const float night=1-smooth(.105f,.43f,color[3]);
    const float under=1-night;
    const float sunset=smooth(240.48f,243.82f,sec);
    const float day=cloud*under;
    sun[3]=mix(sun[3]*(1.f-.832f*day),5.94f,sunset);
    V light=mix(get(color),V{.669f,.84f,1.f},day*.77f);
    light=mix(light,V{1.f,.681f,.353f},honey*.49f*under);
    set(color,mix(light,V{1.f,.561f,.224f},sunset));
    color[3]*=1-day*.33f;
    if(shot(5733,5867)){
        // A break in the ridge catches the low sun. Ease forward between
        // the overhanging boughs until one twig fills the next shot.
        const float open=smooth(238.85f,244.45f,sec);
        const V pos{1.59f+.34f*open,-7.13f+1.91f*open,.827f+.066f*open};
        const V aim{3.42f,17.0f,3.72f+.29f*open};
        const V axis=unit(aim-pos),east=unit(cross(axis,{0,0,1}));
        set(eye,pos);set(fwd,axis);set(right,east);set(up,cross(east,axis));
        eye[3]=23.62f;fwd[3]=length(aim-pos)*.68f;right[3]=3.13f;
        set(sun,unit(V{-.133f,.974f,.391f}));
        sun[3]+=sunset*2.59f;
    }
    up[3]-=.126f*under+.081f*cloud;
    if(shot(566,626)||shot(5867,5953)){
        // A small change of focus before the same blossom comes back.
        const float x=shot(566,626)?1-smooth(23.65f,24.77f,sec):smooth(245.78f,247.8f,sec);
        fwd[3]*=1+.323f*x;
        right[3]=6.36f;
    }
    if(shot(4924,4973)||shot(5162,5248)){
        // The same fixed lens and marker before and after the passage of time.
        // The distant bank goes out of focus when the cairn is missing.
        const V pos{5.934f,24.281f,1.037f};
        const V aim{8.49f,24.2f,.689f};
        const V axis=unit(aim-pos),east=unit(cross(axis,{0,0,1}));
        set(eye,pos);set(fwd,axis);set(right,east);set(up,cross(east,axis));
        const bool lost=shot(5162,5248);
        const float pull=lost?1-smooth(215.4f,216.79f,sec):.39f*(1-smooth(205.22f,205.76f,sec));
        fwd[3]=length(aim-pos)+2.9f*pull;
        right[3]=2.313f;
    }
}
template<class Camera> inline void lens(Camera& c,float* weather){
    camera(c.eye,c.fwd,c.right,c.up,c.sun,c.color,c.film[2],weather);
}
}

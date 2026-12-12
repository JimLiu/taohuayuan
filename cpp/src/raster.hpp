#pragma once
#include "scene.hpp"
#include <limits>

namespace ink {
struct Surface {
    V p,n,dye;
    float u,v;
    Paint paint;
    int k;
};
struct Transform {
    Matrix m;
    V a,b,c;
    float scale;
    U mesh;
    static Transform make(const Matrix &m) {
        auto a=m.col(0),b=m.col(1),c=m.col(2);
        float x=hi(1.e-19f,dot(a,a)),y=hi(1.e-19f,dot(b,b)),z=hi(1.e-19f,dot(c,c));
        return {m,a/x,b/y,c/z,std::sqrt(hi(x,hi(y,z))),0};
    }
    V normal(V n)const{return unit(a*n.x+b*n.y+c*n.z);}
};
struct Gate {
    V eye,forward,right,up;
    float focal,focus,aperture,nearClip,farClip;
    U w,h;
    bool ortho=false,mirror=false;
    float level=0;
    V camera(V p)const{
        auto d=p-eye;
        return {dot(d,right),-dot(d,up),dot(d,forward)};
    }
    V ray(float x,float y)const{
        return forward+right*((x+.5f-w*.5f)/focal)+up*((h*.5f-.5f-y)/focal);
    }
    bool inside(V d,float r)const{
        if(d.z+r<nearClip || d.z-r>farClip)return false;
        float x=.5f*w/focal,y=.5f*h/focal;
        if(ortho)return absf(d.x)<x+r && absf(d.y)<y+r;
        return absf(d.x)<x*d.z+r*std::sqrt(1+x*x) && absf(d.y)<y*d.z+r*std::sqrt(1+y*y);
    }
    Gate reflect(float height)const{
        auto a=*this;
        a.w=(w+1)/2;a.h=(h+1)/2;a.focal*=float(a.w)/w;
        a.eye.z=2*height-eye.z;
        a.forward.z*=-1;a.right.z*=-1;a.up.z*=-1;
        a.mirror=true;a.level=height;
        return a;
    }
    Gate shadow(V light,U width)const{
        float span=lo(85.f,hi(2.2f,focus*1.36f+1.47f)),s=width/(2*span);
        V aim=eye+forward*focus,dx=unit(cross(-light,V{0,0,1})),dy=cross(dx,-light);
        // Snap the origin to a light-space texel. This prevents crawling
        // penumbras when the camera pans over the field.
        aim+=dx*((.5f-fract(dot(dx,aim)*s+.5f))/s);
        aim+=dy*((.5f-fract(dot(dy,aim)*s+.5f))/s);
        return {aim+light*154,-light,dx,dy,s,span,0,.35f,395.f,width,width,true};
    }
};
struct Action {
    const Scene& s;
    U frame=0;
    float t=0;
    Gate main{};
    Eye shot{};
    V sun{};
    vector<Matrix> pose;
    vector<Transform> stages;
    vector<V> feet;
    vector<vector<Vertex>> animated;
    vector<U> updated;
    explicit Action(const Scene& scene):s(scene),stages(s.sourceInstance.size()),animated(s.geometry.size()),updated(s.geometry.size()){}
    void begin(U f,U width,U height){
        frame=f;t=f/24.f;
        shot=s.camera.at(f-1);
        auto v=shot.v;lens(v,t);
        main={get(v),unit(get(v+4)),unit(get(v+8)),unit(get(v+12)),v[3]*width/36.f,
              v[7],v[11],lo(.075f,hi(.008f,v[7]*.027f)),1720.f,width,height};
        main.level=f>=2694 && f<2858?.119f:main.eye.y>65?-.13f:0.f;
        sun=unit(get(v+16));
        s.pose(f,pose);
        feet.clear();
        for(auto &o:s.geometry)for(U id:o.owners){
            auto &m=pose[s.sourceInstance[id]];
            stages[id]=Transform::make(m);
            if(o.sole && m.m[11]>-1.f)feet.push_back(m.col(3));
            stages[id].mesh=o.id;
        }
    }
    const Vertex* vertices(const Mesh& o){
        auto& sh=s.shapes[o.id];
        if(!sh.steps)return o.verts.data();
        auto& v=animated[o.id];
        if(updated[o.id]!=frame){
            if(v.empty())v=o.verts;
            sh.steps->sample(frame-1,sh.order,v);
            updated[o.id]=frame;
        }
        return v.data();
    }
    const Byte* texture(const Paint &mat,float u,float v)const{
        int x=int(fract(u)*768)&1023,y=int(fract(v)*768)&1023;
        x=x==768?0:x;y=y==768?0:y;
        return s.atlas.data()+4*((U(mat.map)-1)*768*768+y*768+x);
    }
};
struct Pixel {
    const U *triangle=nullptr;
    U id=0;
    float a=0,b=0;
};
struct Pass {
    Gate gate;
    vector<float> depth;
    vector<Pixel> pixels;
    vector<V> image;
    vector<Byte> kind;
    void reset(Gate g){
        gate=g;
        size_t n=size_t(g.w)*g.h;
        depth.assign(n,g.ortho?0:1/g.farClip);
        if(!g.ortho){pixels.assign(n,{});image.resize(n);kind.assign(n,0);}
    }
    int clampX(int x)const{return std::clamp(x,0,int(gate.w)-1);}
    int clampY(int y)const{return std::clamp(y,0,int(gate.h)-1);}
    V read(float x,float y)const{
        x=lo(gate.w-1.001f,hi(.001f,x));y=lo(gate.h-1.001f,hi(.001f,y));
        U i=U(x)+U(y)*gate.w;
        return mix(mix(image[i],image[i+1],x-U(x)),mix(image[i+gate.w],image[i+gate.w+1],x-U(x)),y-U(y));
    }
    Surface sample(const Action& a,U at)const{
        auto h=pixels[at];auto& stage=a.stages[h.id];
        auto& mesh=a.s.geometry[stage.mesh];
        const auto ptr=a.s.shapes[mesh.id].steps?a.animated[mesh.id].data():mesh.verts.data();
        const auto &v0=ptr[h.triangle[0]], &v1=ptr[h.triangle[1]], &v2=ptr[h.triangle[2]];
        float b=h.a,c=h.b,d=1-b-c;
        auto p=v0.p*b+v1.p*c+v2.p*d;
        auto n=v0.n*b+v1.n*c+v2.n*d;
        auto dye=v0.dye*b+v1.dye*c+v2.dye*d;
        auto mat=a.s.paints[v0.mat];
        return {p,stage.normal(n),dye,v0.u*b+v1.u*c+v2.u*d,v0.v*b+v1.v*c+v2.v*d,mat,mesh.sole?30:int(mat.kind)};
    }
};
inline bool discardLeaf(float u,float v) {
    if(u<1||v<1)return false;
    if(u>3&&(v<2||v>3)){
        float x=(fract(u)-.5f)*4,y=(fract(v)-.375f)*4;
        float r=x*x+y*y;
        if(r>1)return true;
        float grain=hash(int(std::floor(34.7f*x+13.65f*y)),int(std::floor(34.7f*y-13.65f*x)));
        if(v>3)return r>.66f+.126f*grain;
        float tuft=noise(x*4.6f+3.49f,y*4.6f+2.82f);
        return r>.27f+.85f*tuft+.16f*grain || (grain<.092f&&tuft<.41f);
    }
    float x=(fract(u)-.0625f)*(8.f/7),y=(fract(v)-.0625f)*(8.f/7);
    if(u>3){
        if(y<.024f)return false;
        float h=y/hi(.01f,1-x);
        return absf(fract(6.35f*(x+.112f*y*y))-.5f)>1.08f*h*(1-h);
    }
    if(v>2){
        x*=v>3?4:2;y*=v>3?4:2;
        float i=std::floor(x),j=std::floor(y);x-=i;y-=j;
        bool flip=x+y>1;if(flip){x=1-x;y=1-y;}
        if(u<2){
            float turn=(1.6f-2.4f*y)*(flip?-1:1);
            x+=(fract(i*.61f+j*.29f)-.5f)*.19f*turn;
            y+=(fract(j*.34f+i*.57f)-.5f)*.16f*turn;
        }
    }
    x+=.5f*y-.5f;
    if(u>2){
        float h=y*(1-y);
        return absf(x-.023f*h*(1.4f-3*y))>h*(.14f+1.61f*(1-y));
    }
    y=.8660254f*(y-.3333333f)+.022f;x=absf(x);
    float axis=hi(y,hi(.951057f*x+.309017f*y,.587785f*x-.809017f*y));
    return x*x+y*y-axis*axis+.56f*sq(axis-.145f)>.0125f;
}

struct Layer {
    U id,lod;float range;
};
struct Proj {
    V eye;
    float x,y,q,height;
    int outside;
};
struct Corner {float x,y,q,a,b;};
struct Raster {
    Action& action;
    vector<Layer> layers;
    vector<Proj> tmp;
    size_t triangles=0;
    U object=0;
    const Vertex *vertices=nullptr;
    explicit Raster(Action& a):action(a){}
    void collect(const Gate& g,bool water){
        layers.clear();
        bool sun=g.ortho,mirror=g.mirror;
        auto& main=action.main;
        auto eye=main.eye;
        bool south=eye.y<54&&eye.x>-80,interior=eye.x< -80;
        for(auto &o:action.s.geometry){
            U k=o.kind;
            if((k==2)!=water)continue;
            if(sun&&(k==3||k==19||(o.radius>86&&k==9)))continue;
            if((k==3||k==19)&&interior)continue;
            if(k==9&&o.radius>86&&((south&&o.centre.y>90&&!mirror)||(!south&&o.centre.y<0)||interior||mirror))continue;
            for(U id:o.owners){
                auto &tr=action.stages[id];
                if(tr.m.m[11]< -200)continue;
                V p=tr.m.point(o.centre);
                float r=tr.scale*o.radius;
                if(r<.0001f||(mirror&&p.z+r<g.level))continue;
                auto c=g.camera(p);
                if(!g.inside(c,r))continue;
                if(!water){
                    if((interior&&p.x-r>-75)||(!interior&&p.x+r< -80&&p.y>85&&p.y<148&&r<14))continue;
                    if((south&&p.y-r>64&&k!=19&&k!=3)||(!south&&p.y+r<38&&k!=3&&k!=19))continue;
                }
                float range=length(p-eye);
                float px=sun?g.focal*r:g.focal*r/hi(.005f,range);
                float maxRange=sun?g.focus*2.17f:mirror?93.f:152.f;
                if(px<(sun?1.21f:mirror?.89f:.55f))continue;
                if(range-r>maxRange&&k!=3&&k!=19)continue;
                if(k==19&&range>r+284)continue;
                if(k==18&&range>r+23)continue;
                if(k==4&&((mirror&&range>r+31)||(sun&&range>r+lo(15,main.focus+8))||
                    (r<1.5f&&range>52+r*3)))continue;
                float detail=px*(o.morph||k>=22||k==5||k==18?1.48f:(k==4?.69f:k==1&&o.owners.size()>3?.83f:1.f));
                U lod=sun||mirror?(detail>263?1:2):((k==25||o.sole||(k==10&&px>o.radius*391))||detail>295?0:detail>68?1:2);
                layers.push_back({id,lod,c.z-r*.72f});
            }
        }
        std::sort(layers.begin(),layers.end(),[](auto a,auto b){return a.range<b.range;});
    }
    template<bool sun> static Proj project(V p,const Gate& g,float z){
        bool behind=p.z<g.nearClip;
        float f=sun?g.focal:g.focal/hi(g.nearClip,p.z);
        float x=p.x*f+g.w*.5f-.5f,y=p.y*f+g.h*.5f-.5f;
        float q=sun?g.farClip-p.z:1/hi(g.nearClip,p.z);
        int flags=behind?16:((x<0)|((x>g.w-1)<<1)|((y<0)<<2)|((y>g.h-1)<<3));
        if(g.mirror&&z<g.level)flags|=32;
        return {p,x,y,q,z,flags};
    }
    // Rasterise both front and back facing cloth/leaf triangles. Here a,b
    // refer to the original, uncut triangle even after near-plane clipping.
    template<bool sun,bool clip>
    void fill(Pass& pass,const U *idx,Corner a,Corner b,Corner c,bool mask) {
        const auto &g=pass.gate;
        float xa=b.x-a.x,ya=b.y-a.y,xb=c.x-a.x,yb=c.y-a.y;
        float area=xa*yb-ya*xb;
        if(absf(area)<.0000004f)return;
        int l=int(std::ceil(hi(0,lo(a.x,lo(b.x,c.x))))),r=int(std::floor(lo(g.w-1,hi(a.x,hi(b.x,c.x)))));
        if(l>r)return;
        int top=int(std::ceil(hi(0,lo(a.y,lo(b.y,c.y))))),bottom=int(std::floor(lo(g.h-1,hi(a.y,hi(b.y,c.y)))));
        if(top>bottom)return;
        float inv=1/area,du=yb*inv,dv=-ya*inv;
        float ey=-xb*inv,fy=xa*inv;
        float ay=(l-a.x)*du,by=(l-a.x)*dv;
        for(int y=top;y<=bottom;++y){
            float u=ay+(y-a.y)*ey,v=by+(y-a.y)*fy;
            U at=y*g.w+l;
            for(int x=l;x<=r;++x,++at,u+=du,v+=dv){
                float w=1-u-v;
                if(w<-.000002f||u<-.000002f||v<-.000002f)continue;
                float depth=w*a.q+u*b.q+v*c.q;
                if(depth<=pass.depth[at])continue;
                float A=0,B=0;
                if(!sun||mask){
                    float f=sun?w:w*a.q/depth,e=sun?u:u*b.q/depth;
                    if constexpr(clip){
                        A=c.a+f*(a.a-c.a)+e*(b.a-c.a);
                        B=c.b+f*(a.b-c.b)+e*(b.b-c.b);
                    }else{A=f;B=e;}
                    if(mask){
                        auto &v0=vertices[idx[0]],&v1=vertices[idx[1]],&v2=vertices[idx[2]];
                        float s=v0.u*A+v1.u*B+v2.u*(1-A-B),t=v0.v*A+v1.v*B+v2.v*(1-A-B);
                        Paint mat=action.s.paints[v0.mat];
                        if(mat.kind==6&&mat.map>=1){
                            if(action.texture(mat,s,1-t)[3]<97)continue;
                        }else if(discardLeaf(s,t))continue;
                    }
                }
                pass.depth[at]=depth;
                if(!sun)pass.pixels[at]={idx,object,A,B};
            }
        }
    }
    template<bool sun>
    void clipped(Pass& pass,const U* idx,const Proj &a,const Proj &b,const Proj &c,bool mask){
        struct Cut{V d;float a,b,height;};
        Cut tmp[2][8]={{{a.eye,1,0,a.height},{b.eye,0,1,b.height},{c.eye,0,0,c.height}}};
        auto& g=pass.gate;
        int n=3,src=0;
        for(int side=0;side<(g.mirror?2:1);++side){
            auto dist=[&](const Cut& q){return side?q.height-g.level:q.d.z-g.nearClip;};
            int j=0;
            for(int i=0;i<n;++i){
                auto p=tmp[src][i],q=tmp[src][(i+1)%n];
                float d=dist(p),e=dist(q);
                if(d>=0)tmp[1-src][j++]=p;
                if((d<0)!=(e<0)){
                    float u=d/(d-e);
                    tmp[1-src][j++]={mix(p.d,q.d,u),mix(p.a,q.a,u),mix(p.b,q.b,u),mix(p.height,q.height,u)};
                }
            }
            n=j;src=1-src;
            if(n<3)return;
        }
        Corner edge[8];
        for(int i=0;i<n;++i){
            auto q=tmp[src][i];auto v=project<sun>(q.d,g,q.height);
            edge[i]={v.x,v.y,v.q,q.a,q.b};
        }
        for(int i=1;i+1<n;++i)fill<sun,true>(pass,idx,edge[0],edge[i],edge[i+1],mask);
    }
    template<bool sun=false>
    void render(Pass& pass,bool water=false){
        auto& g=pass.gate;
        collect(g,water);
        for(auto entry:layers){
            object=entry.id;
            const auto &tr=action.stages[object];
            const auto &m=action.s.geometry[tr.mesh];
            vertices=action.vertices(m);
            tmp.resize(m.verts.size());
            V center=g.camera(tr.m.col(3));
            auto dir=[&](V d){return V{dot(d,g.right),-dot(d,g.up),dot(d,g.forward)};};
            auto x=dir(tr.m.col(0)),y=dir(tr.m.col(1)),z=dir(tr.m.col(2));
            for(U j=0;j<m.verts.size();++j){
                V p=vertices[j].p;
                tmp[j]=project<sun>(center+x*p.x+y*p.y+z*p.z,g,g.mirror?tr.m.point(p).z:0);
            }
            auto &list=m.lod(entry.lod);
            triangles+=list.size()/3;
            for(size_t i=0;i<list.size();i+=3){
                auto idx=list.data()+i;
                const auto &a=tmp[idx[0]],&b=tmp[idx[1]],&c=tmp[idx[2]];
                if(a.outside&b.outside&c.outside)continue;
                auto& v=vertices[idx[0]];
                int k=int(action.s.paints[v.mat].kind);
                bool mask=k==6||((k==1||k==4||k==19)&&v.u>=1.f);
                if((a.outside|b.outside|c.outside)&48)
                    clipped<sun>(pass,idx,a,b,c,mask);
                else fill<sun,false>(pass,idx,{a.x,a.y,a.q,1,0},{b.x,b.y,b.q,0,1},{c.x,c.y,c.q,0,0},mask);
            }
        }
    }
};
} // namespace ink

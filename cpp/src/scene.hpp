// Readers for the baked 3D scene and its sampled movements. No GL libraries.
#pragma once
#include "brush.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace ink {
using std::vector;
using std::string;
using I16=int16_t;
using U16=uint16_t;
using I8=int8_t;
struct Matrix {
    float m[12];
    V col(int k)const{return get(m+3*k);}
    V point(V p)const{return col(0)*p.x+col(1)*p.y+col(2)*p.z+col(3);}
};
struct Instance {Matrix rest; U unused[3],mesh;};
struct Eye {float v[32];};
struct Hit {float x,y,strength,when;};
struct Vertex {V p,n,dye;float u,v;U mat;};
struct Mesh {
    U id{},kind{}; bool morph{},sole{};
    V centre;float radius;
    vector<Vertex> verts;
    vector<U> index[3],owners;
    const vector<U>& lod(int i)const{
        while(i>0&&index[i].empty())--i;
        return index[i];
    }
};
inline void require(bool ok,const char* message){
    if(!ok)throw std::runtime_error(message);
}

struct Reader {
    vector<Byte> bytes;
    size_t pos=0;
    explicit Reader(const string& path) {
        std::ifstream f(path,std::ios::binary|std::ios::ate);
        if(!f)throw std::runtime_error("Could not read "+path);
        auto length=f.tellg();
        require(length>0 && length<(1LL<<31),"Invalid file length");
        bytes.resize(size_t(length));f.seekg(0);
        f.read(reinterpret_cast<char*>(bytes.data()),length);
        require(bool(f),"Incomplete scene file");
    }
    size_t left()const{return bytes.size()-pos;}
    const Byte* take(size_t n){
        size_t stride=(n+3)&~size_t(3);
        require(stride<=left(),"Truncated 3D packet");
        const Byte *p=bytes.data()+pos;pos+=stride;return p;
    }
    template<class T=U> T one(){T t;std::memcpy(&t,take(sizeof(T)),sizeof(T));return t;}
    template<class T> vector<T> many(size_t n){
        require(n<=left()/sizeof(T),"Invalid 3D array size");
        auto p=take(sizeof(T)*n);vector<T> t(n);
        if(n)std::memcpy(t.data(),p,n*sizeof(T));
        return t;
    }
    template<class T> vector<T> table(){
        U size=one();require(size%sizeof(T)==0,"Bad world table");return many<T>(size/sizeof(T));
    }
    vector<U> indexes(bool wide,U n){
        if(wide)return many<U>(n);
        auto s=many<U16>(n);return {s.begin(),s.end()};
    }
    // TRK1 stores time-major differences in byte planes, one channel at
    // a time. Restore the interleaved samples just once before the shot.
    template<class T> vector<T> tape(U rows,U cols){
        size_t n=size_t(rows)*cols;
        require(cols && rows && n<=left()/sizeof(T),"Invalid animation length");
        auto p=take(n*sizeof(T)); vector<T> out(n);
        size_t k=0;
        for(U i=0;i<cols;++i){
            U sum=0;
            for(size_t j=i;j<n;j+=cols,++k){
                U diff=p[k];
                if constexpr(sizeof(T)>1)diff|=U(p[k+n])<<8;
                if constexpr(sizeof(T)>2)diff|=U(p[k+2*n])<<16|U(p[k+3*n])<<24;
                sum+=diff;
                out[j]=T(sum);
            }
        }
        return out;
    }
};

struct Waves {
    vector<double> freq;
    vector<U> ids;
    vector<float> origin,step;
    vector<I16> q;
    void sample(U f,vector<Matrix> &m) const {
        size_t s=freq.size();vector<double> b(2*s);
        for(size_t j=0;j<s;++j){b[j]=std::sin(freq[j]*f);b[j+s]=std::cos(freq[j]*f);}
        size_t k=0;
        for(U id:ids)for(auto &slot:m[id].m){
            double value=0;
            if(step[k]>1.1e-14f){
                auto a=q.data()+k*b.size();
                for(size_t j=0;j<b.size();++j)value+=b[j]*a[j];
            }
            slot=float(origin[k]+step[k]*value);++k;
        }
    }
};
struct Rigid {
    U id,start,span,width;float step;
    vector<U16> lookup;
    vector<I16> rotation;
    vector<int32_t> position;
    void sample(U f,Matrix& m) const{
        U i=f<start?0:std::min(span-1,f-start);
        if(!lookup.empty())i=lookup[i];
        auto q=rotation.data()+i*width;
        auto p=m.m;
        if(width==4){
            double w=q[0]*double(step),x=q[1]*double(step),y=q[2]*double(step),z=q[3]*double(step);
            p[0]=w*w+x*x-y*y-z*z; p[1]=2*(x*y-w*z); p[2]=2*(x*z+w*y);
            p[3]=2*(x*y+w*z); p[4]=w*w-x*x+y*y-z*z; p[5]=2*(y*z-w*x);
            p[6]=2*(x*z-w*y); p[7]=2*(y*z+w*x); p[8]=w*w-x*x-y*y+z*z;
        }else for(U j=0;j<9;++j)p[j]=q[j]*step;
        for(U j=0;j<3;++j)p[9+j]=float(position[i*3+j])/65536.f;
    }
};

struct Motion {
    U steps,period,rank,size;vector<U16> lookup;
    vector<float> origin,scale;
    vector<I16> face;
    vector<U16> other;
    vector<I8> normal;
    void sample(U f,const vector<U>& order,vector<Vertex>& v)const {
        double u=double(f%period)*steps/period;
        U a=U(u),b=(a+1)%steps;
        float t=float(u-a);
        if(!lookup.empty()){a=lookup[a];b=lookup[b];}
        vector<float> w(rank);
        for(U j=0;j<rank;++j)w[j]=mix(scale[a*rank+j],scale[b*rank+j],t);
        size_t j=0;
        for(U k:order){
            float p[3],n[3];
            for(U c=0;c<3;++c,++j){
                size_t s=size*a+j,e=size*b+j;
                n[c]=mix(normal[s],normal[e],t)/127.f;
                if(rank){
                    float sum=origin[j];
                    for(U r=0;r<rank;++r)sum+=w[r]*face[j*rank+r];
                    p[c]=sum;
                } else p[c]=origin[c]+scale[c]*mix(other[s],other[e],t);
            }
            v[k].p=get(p);v[k].n=get(n);
        }
    }
};
struct Shape {vector<U> order;std::shared_ptr<const Motion> steps;};

// Half floats in the transport stream are only used for texture coordinates.
inline float half(U16 h){
    int e=h>>10&31;
    float v=e?std::ldexp(float((h&1023)+1024),e-25):float(h&1023)*5.96046448e-8f;
    return h&32768?-v:v;
}
struct Scene {
    vector<Paint> paints;
    vector<Matrix> rest;
    vector<Eye> camera;vector<U> cuts;
    vector<Breeze> breezes;
    vector<Leaf> petals;
    Floaters field{};
    vector<V> poles;
    vector<Hit> taps;
    vector<Mesh> geometry;
    // A tree may arrive in two batches (bark and wind-blown leaves).
    // They share one animation, but must keep distinct mesh/LOD tables.
    vector<U> sourceInstance;
    vector<Waves> groups;
    vector<Rigid> poses;
    vector<std::pair<U,U>> copies;
    vector<Shape> shapes;
    vector<Byte> atlas;
    explicit Scene(const string& folder) {
        U endian=1;require(*reinterpret_cast<Byte*>(&endian)==1,"Little endian host required");
        auto root=folder+"/";
        auto instances=world(root+"world.bin");
        meshes(root+"geometry.bin",instances);
        tracks(root+"tracks.bin");
        atlas=std::move(Reader(root+"atlas.rgba").bytes);
        size_t size=768*768*4;
        for(auto p:paints)require(p.map>=0 && p.map<=atlas.size()/size,"Missing texture layer");
    }
    vector<Instance> world(const string& path){
        Reader r(path);
        paints=r.table<Paint>();
        auto list=r.table<Instance>();
        for(auto &o:list)rest.push_back(o.rest);
        camera=r.table<Eye>();breezes=r.table<Breeze>();poles=r.table<V>();taps=r.table<Hit>();
        U n=r.one();field=r.one<Floaters>();
        require(n==sizeof(field)+sizeof(Leaf)*field.count && size_t(field.start)+field.count<=rest.size(),"Petal range");
        petals=r.many<Leaf>(field.count);
        cuts=r.many<U>(r.left()/4);
        require(!cuts.empty()&&cuts.front()==1&&camera.size()==5952&&poles.size()==camera.size(),"Unexpected camera track");
        for(auto& b:breezes)require(b.id<rest.size(),"Unknown wind target");
        return list;
    }
    void meshes(const string& path,const vector<Instance>& instances){
        Reader r(path);
        vector<Mesh> branches;
        while(r.left()>0){
            auto id=r.one(),flags=r.one(),n=r.one(),a=r.one(),b=r.one(),c=r.one();
            require(id<65536&&n>0&&a>0,"Invalid mesh header");
            if(geometry.size()<=id)geometry.resize(id+1);
            if(!geometry[id].verts.empty()){
                require(!geometry[id].morph&&!(flags&1),"Unexpected split deformation");
                branches.push_back(std::move(geometry[id]));
            }
            Mesh &m=geometry[id];m.id=id;m.kind=r.one();m.sole=(r.one()&1)!=0;
            m.morph=flags&1;
            V min=r.one<V>(),extent=r.one<V>();
            m.centre=min+extent*.5f;m.radius=length(extent)*.5f*(m.morph?1.34f:1.f);
            auto vertices=r.many<Packed>(n);
            m.verts.resize(n);
            V step=extent/65535.f;
            for(U i=0;i<n;++i){
                auto p=vertices[i];auto &v=m.verts[i];
                require(p.mat<paints.size(),"Material out of range");
                v.p=position(p,min,step);
                v.mat=p.mat;
                v.dye=dab(p,v.p,paints[v.mat]);
                v.n=V{float(p.normal[0]),float(p.normal[1]),float(p.normal[2])}*(1.f/127.f);
                v.u=half(p.uv[0]);v.v=half(p.uv[1]);
            }
            U lod=0;
            for(U count:{a,b,c}){
                require(count%3==0,"Invalid triangle list");
                auto &index=m.index[lod++];
                index=r.indexes(flags&2,count);
                for(U i:index)require(i<n,"Triangle index out of range");
            }
        }
        for(U i=0;i<instances.size();++i){
            sourceInstance.push_back(i);
            auto id=instances[i].mesh;
            if(id<geometry.size()&&!geometry[id].verts.empty())geometry[id].owners.push_back(i);
        }
        for(auto &part:branches){
            for(U src:geometry[part.id].owners){
                part.owners.push_back(U(sourceInstance.size()));
                sourceInstance.push_back(src);
            }
            part.id=U(geometry.size());
            geometry.push_back(std::move(part));
        }
        shapes.resize(geometry.size());
    }
    void tracks(const string& path){
        Reader r(path);
        require(r.one()==0x314b5254&&r.one()==camera.size(),"Expected TRK1");
        U count=r.one();
        require(r.many<U>(count)==cuts,"Camera/pose timing mismatch");
        for(U n=r.one();n;n=r.one()){
            Waves g;
            U s=r.one();g.freq=r.many<double>(s);g.ids=r.many<U>(n);
            g.origin=r.many<float>(12*n);g.step=r.many<float>(12*n);
            g.q=r.many<I16>(size_t(24)*n*s);
            for(U id:g.ids)require(id<rest.size(),"Unknown wave target");
            groups.push_back(std::move(g));
        }
        for(U i=r.one();i;--i){
            U id=r.one(),ref=r.one();
            require(id<rest.size()&&ref<rest.size(),"Unknown movement target");
            if(id!=ref){copies.emplace_back(id,ref);continue;}
            Rigid motion;
            motion.id=id;motion.start=r.one();motion.span=r.one();
            U n=r.one();motion.width=r.one();motion.step=r.one<float>();
            require((motion.width==4||motion.width==9)&&motion.span>0,"Invalid pose format");
            if(n!=motion.span)motion.lookup=r.tape<U16>(motion.span,1);
            for(auto index:motion.lookup)require(index<n,"Unknown matrix sample");
            motion.rotation=r.tape<I16>(n,motion.width);
            motion.position=r.tape<int32_t>(n,3);
            poses.push_back(std::move(motion));
        }
        for(U id=r.one();id!=0xffffffff;id=r.one()){
            U ref=r.one(),n=r.one();
            require(id<geometry.size()&&ref<geometry.size(),"Unknown morph mesh");
            Shape &s=shapes[id];s.order=r.indexes(n>65536,n);
            for(auto k:s.order)require(k<geometry[id].verts.size(),"Invalid morph index");
            if(id!=ref){
                s.steps=shapes[ref].steps;
                require(s.steps&&s.steps->size==3*n,"Cannot share morph");
                continue;
            }
            auto v=std::make_shared<Motion>();
            v->steps=r.one();v->period=r.one();U samples=r.one();
            require(v->period&&v->steps&&samples,"Missing morph sample");
            if(v->steps!=samples)v->lookup=r.many<U16>(v->steps);
            for(auto index:v->lookup)require(index<samples,"Invalid morph table");
            v->rank=r.one();v->size=n*3;
            v->origin=r.many<float>(v->rank?v->size:3);
            v->scale=r.many<float>(v->rank?v->rank*samples:3);
            if(v->rank)v->face=r.many<I16>(size_t(v->rank)*v->size);
            else v->other=r.tape<U16>(samples,v->size);
            v->normal=r.tape<I8>(samples,v->size);
            s.steps=std::move(v);
        }
        require(!r.left(),"Trailing TRK1 bytes");
    }
    void pose(U f,vector<Matrix>& out)const{
        out=rest;
        for(auto &g:groups)g.sample(f,out);
        for(auto &m:poses)m.sample(f-1,out[m.id]);
        for(auto [a,b]:copies)out[a]=out[b];
        static_assert(sizeof(Matrix)==48);
        wind(reinterpret_cast<float*>(out.data()),reinterpret_cast<const float*>(rest.data()),
             breezes.data(),U(breezes.size()),f/24.f);
        rain(reinterpret_cast<float*>(out.data()),field,petals.data(),f/24.f);
    }
};
} // namespace ink

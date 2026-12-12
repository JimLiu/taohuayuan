// Standalone C++17 renderer. Writes ordered RGB24 video to stdout.
// All timing here comes from the original Blender cameras and 24 fps actions.
#include "wash.hpp"
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <iostream>
#include <mutex>
#include <thread>

namespace ink {
struct Print {
    const Sheet& sheet;
    Action stage;
    Pass key,mirror,main;
    vector<float> land;
    vector<V> color;
    vector<Byte> rgb;
    U shadowSize,aa;
    size_t triangles=0;
    explicit Print(const Scene& s,const Sheet& p,U shadow,U samples):sheet(p),stage(s),
            color(p.w*p.h),rgb((p.w/samples)*(p.h/samples)*3),shadowSize(shadow),aa(samples){}

    // A dry line belongs to the nearer object. Its width comes from the
    // circle of confusion and tooth of the paper, not a Sobel on an image.
    V mark(int x,int y)const{
        static constexpr float dx[]={.22f,-.646f,.141f,.573f,-.78f,.921f,-.061f,-.43f,.62f,-.975f,.601f,-.203f};
        static constexpr float dy[]={-.355f,.14f,.653f,-.467f,-.311f,.24f,-.818f,.866f,.705f,.08f,-.757f,.935f};
        auto &g=main.gate; U i=y*g.w+x;
        auto seed=sheet.dots[i];
        float inv=main.depth[i],z=1/inv;
        float mm=stage.shot.v[3]*.001f;
        float blur=sq(mm)/hi(.01f,g.aperture*(g.focus-mm))*absf(1-g.focus*inv)*g.w/.072f;
        const int mat=main.kind[i];
        const bool canopy=mat==1||mat==4||mat==19;
        float leaf=canopy?smooth(.67f,8.f,z):0;
        float soft=hi(.61f*leaf,smooth(.38f,3.48f,blur*1920.f/g.w));
        float spread=lo(.0044f*g.w,hi(.76f,g.w*(.00043f+.00051f*leaf)+.427f*blur));
        float reach=hi(1.17f,g.w*.000758f)*(.419f+.833f*seed.edge);
        float minimum=lo(.25f,hi(.008f,.12f*z));
        V original=main.image[i];
        V wet=original*2;
        float weight=2,occlusion=0,seam=0,pool=0;
        auto offset=[&](int t,float scale){
            return main.clampX(x+int(std::round(dx[t]*scale)))+main.clampY(y+int(std::round(dy[t]*scale)))*g.w;
        };
        for(int j=0;j<12;++j){
            U k=offset(j,reach);
            float h=main.depth[k],step=1-h*z;
            seam+=smooth(.034f,.149f,step);
            float contrast=luma(original-main.image[k]);
            pool+=hi(0,contrast-.106f);
            if(j%2==0){
                float dd=z-1/main.depth[offset(j,hi(5,g.w*.0056f))];
                occlusion+=smooth(minimum*.055f,minimum*.42f,dd)*(1-smooth(minimum,minimum*3,dd));
            }
            U a=offset(j,spread);
            float gap=absf(1-z*main.depth[a]);
            float w=1-(.927f-.34f*soft)*smooth(.021f,.142f,gap);
            wet+=main.image[a]*w;weight+=w;
        }
        V c=wet/weight;
        if(mat==25)c=mix(original,c,.088f+.29f*soft);
        float night=1-smooth(.077f,.487f,stage.shot.v[23]);
        float pen=canopy?.43f:mat==2?.42f:mat==5?.91f:1.157f;
        float skip=.253f+.79f*smooth(.29f,.786f,seed.soak+.136f*seed.edge-.156f);
        float ink=sat(.296f*seam+.095f*occlusion+.058f*pool)*pen*skip*(1-.618f*soft)*std::exp(-z*.026f);
        if(mat==25)ink*=.17f;
        c=mix(c,V{.025f,.057f,.073f},sat(ink));
        // Let unpainted paper break through the wash where a side brush
        // would lift. Spare the eyes and the pinpoints of the lamp flame.
        float wetness=.5f+.5f*seed.edge;
        float lift=smooth(.22f,.901f,luma(c))*(.079f+.116f*soft);
        c=mix(c,paper,lift*wetness);
        float density=1-smooth(.093f,.348f,luma(c));
        c*=1-.229f*density;
        c=mix(c,paper,.063f*smooth(.45f,.58f,luma(c)));
        float flame=smooth(.191f,.567f,c.x-c.z);
        c=mix(c,c*V{.28f,.384f,.49f}+V{.012f,.037f,.097f},night*(1-.982f*flame));
        return c+splat(seed.tooth);
    }
    void draw(U f){
        stage.begin(f,sheet.w,sheet.h);
        Raster painter(stage);
        key.reset(stage.main.shadow(stage.sun,shadowSize));
        painter.render<true>(key);
        Light studio(stage,key);
        main.reset(stage.main);
        painter.render(main);studio.develop(main);
        auto eye=stage.main.eye,aim=eye+stage.main.forward*stage.main.focus;
        const bool paddy=f>=2694&&f<2858;
        const bool pool=eye.y>=62&&eye.y<112&&(eye.y<103||aim.y<104||eye.x< -5);
        if(paddy||(eye.x> -70&&(eye.y<46||pool))){
            land=main.depth;
            painter.render(main,true);
            if(main.depth!=land){
                mirror.reset(stage.main.reflect(stage.main.level));
                painter.render(mirror);studio.develop(mirror);
                Water(stage,studio,mirror).overlay(main,land);
            }
        }
        triangles=painter.triangles;
        const auto w=sheet.w,h=sheet.h;
        for(U y=0;y<h;++y)for(U x=0;x<w;++x)color[y*w+x]=mark(x,y);
        // Restrained wet-on-wet bleed, followed by a box resolve in paper
        // reflectance. Each subpixel was separately projected and shaded.
        U cursor=0;
        for(U y=0;y<h;y+=aa)for(U x=0;x<w;x+=aa){
            V c{};
            for(U dy=0;dy<aa;++dy)for(U dx=0;dx<aa;++dx){
                U i=(y+dy)*w+x+dx;
                float wet=sheet.dots[i].edge;
                auto here=color[i];
                V nearby=(color[i+(x+dx+1<w)]+color[i-(x+dx>0)]+color[i+(y+dy+1<h?w:0)]+color[i-(y+dy>0?w:0)])*.25f;
                c+=mix(here,nearby,.038f+wet*(.057f+.16f*sat(luma(here-nearby))));
            }
            c*=1.f/(aa*aa);
            rgb[cursor++]=quant(c.x);rgb[cursor++]=quant(c.y);rgb[cursor++]=quant(c.z);
        }
    }
};

void run(const Scene &scene,const vector<U>& frames,U width,U samples,U shadow,U jobs){
    auto clock=std::chrono::steady_clock::now();
    Sheet sheet(width*samples,(width*9/16)*samples);
    std::mutex lock;std::condition_variable next;
    U done=0;bool stop=false;
    std::exception_ptr error;
    auto worker=[&](U lane){
        try{
            Print movie(scene,sheet,shadow,samples);
            for(U i=lane;i<frames.size();i+=jobs){
                movie.draw(frames[i]);
                std::unique_lock<std::mutex> hold(lock);
                next.wait(hold,[&]{return done==i||stop;});
                if(stop)return;
                auto &bytes=movie.rgb;
                require(std::fwrite(bytes.data(),1,bytes.size(),stdout)==bytes.size(),"Output closed");
                ++done;
                if(done==1||done%24==0||done==frames.size()){
                    double elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-clock).count();
                    std::fprintf(stderr,"Frame %u (%u/%zu), %zu triangles, %.2fs elapsed, %.2f fps\n",
                                 frames[i],done,frames.size(),movie.triangles,elapsed,done/elapsed);
                }
                hold.unlock();next.notify_all();
            }
        }catch(...){
            std::lock_guard<std::mutex> g(lock);
            stop=true;error=std::current_exception();next.notify_all();
        }
    };
    vector<std::thread> pool;
    try{
        for(U j=0;j<jobs;++j)pool.emplace_back(worker,j);
    }catch(...){
        std::lock_guard<std::mutex> g(lock);
        stop=true;error=std::current_exception();next.notify_all();
    }
    for(auto &t:pool)t.join();
    if(error)std::rethrow_exception(error);
}
} // namespace ink

int main(int argc,char**argv)try{
    using namespace ink;
    require(argc>=2,"modu <cache> [--width 1920] [--jobs 3] [--aa 1] [--shadow 2048] [--start N --end N | --frames F F ...]");
    U width=1920,jobs=3,start=1,last=5952,aa=1,shadow=2048;
    vector<U> frames;
    auto number=[&](int &i)->U{
        require(i+1<argc,"Missing argument");
        auto n=std::stoul(argv[++i]);require(n>0&&n<=8192,"Argument out of range");
        return U(n);
    };
    for(int i=2;i<argc;++i){
        string flag=argv[i];
        if(flag=="--width")width=number(i);
        else if(flag=="--jobs")jobs=number(i);
        else if(flag=="--aa")aa=number(i);
        else if(flag=="--shadow")shadow=number(i);
        else if(flag=="--start")start=number(i);
        else if(flag=="--end")last=number(i);
        else if(flag=="--frames"){
            do{frames.push_back(number(i));}while(i+1<argc&&argv[i+1][0]!='-');
        }else throw std::runtime_error("Unrecognised flag "+flag);
    }
    require(width>=128&&width%16==0&&aa<=3&&width*aa<=5760&&jobs<=16&&shadow>=128&&shadow<=6144,"Unsupported size or parallelism");
    require(start<=last&&last<=5952,"Frame interval outside the reading");
    if(frames.empty())for(U i=start;i<=last;++i)frames.push_back(i);
    for(U f:frames)require(f<=5952,"Frame outside the reading");
    Scene scene(argv[1]);
    std::fprintf(stderr,"Mo Du: %zu meshes, %zu instances, %zu cameras. RGB24 %ux%u @24fps. AA %u.\n",
                 scene.geometry.size(),scene.rest.size(),scene.cuts.size(),width,width*9/16,aa);
    run(scene,frames,width,aa,shadow,std::min(jobs,U(frames.size())));
    return 0;
}catch(const std::exception &e){
    std::cerr<<e.what()<<"\n";return 1;
}

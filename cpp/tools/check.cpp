#include "../src/scene.hpp"
#include <iostream>

// Write matrices and deformable geometry for a round-trip comparison with
// the real-time player. Only the named frames are ever touched.
int main(int argc,char**argv)try{
    using namespace ink;
    require(argc>=3,"check <cache> <frame> ...");
    Scene s(argv[1]);
    std::cerr<<s.geometry.size()<<" meshes / "<<s.rest.size()<<" models / "<<s.cuts.size()<<" cuts / "<<s.poses.size()<<" actions\n";
    vector<Matrix> m;
    for(int i=2;i<argc;++i){
        auto f=U(std::stoul(argv[i]));
        require(f>=1 && f<=s.camera.size(),"Invalid frame");
        s.pose(f,m);
        std::cout.write((const char*)m.data(),m.size()*sizeof(Matrix));
        for(auto &o:s.geometry){
            const auto &t=s.shapes[o.id];
            if(!t.steps)continue;
            t.steps->sample(f-1,t.order,o.verts);
            for(auto &v:o.verts)std::cout.write((const char*)&v.p,12);
            for(auto &v:o.verts)std::cout.write((const char*)&v.n,12);
        }
    }
}catch(const std::exception& ex){
    std::cerr<<ex.what()<<'\n';return 1;
}

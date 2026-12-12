// Frame renderer for Apple Silicon. Geometry is shared across all cameras.
// Build one BLAS per unique Blender mesh, then update the instance hierarchy.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <MetalKit/MetalKit.h>
#include <iostream>
#include <algorithm>
#include <set>
#include <fstream>
#include <vector>
#include <chrono>
#include <cmath>
#include <simd/simd.h>
#ifdef WITH_RAIN
#if __has_include("rain.hpp")
#include "rain.hpp"
#else
#include "../../cpp/src/rain.hpp"
#endif
#endif
using namespace std;
using Inst=MTLAccelerationStructureInstanceDescriptor;
using AS=id<MTLAccelerationStructure>;
static constexpr unsigned TABLE=64; // diffuse, tangent-space normal, occlusion/roughness/metal
struct Contact {float x,y,z;};
struct Wake {float x,y,weight,age;};
struct Breeze {uint32_t index;float amplitude,phase1,phase2;};
struct Mesh {uint32_t first, count;};
struct Param {float eye[4],fwd[4],right[4],up[4],sun[4],color[4],film[4],motion[4];};
struct Key {uint32_t id; float matrix[12];};

static id<MTLDevice> gpu;
static id<MTLCommandQueue> q;
static NSString* file(string s){return [NSString stringWithUTF8String:s.c_str()];}
static id<MTLBuffer> buffer(size_t n) {
    auto b=[gpu newBufferWithLength:n options:MTLResourceStorageModeShared];
    if(!b) throw runtime_error("Metal buffer allocation");
    return b;
}
static id<MTLBuffer> readData(string path) {
    ifstream s(path,ios::binary|ios::ate);
    if(!s.good()) throw runtime_error("Cannot read "+path);
    size_t n=s.tellg();
    auto b=buffer(n);
    s.seekg(0); s.read((char*)b.contents,n);
    if(!s.good())throw runtime_error("Incomplete "+path);
    return b;
}
static void submit(id<MTLCommandBuffer> cb) {
    [cb commit];[cb waitUntilCompleted];
    if(cb.error){NSLog(@"%@",cb.error);throw runtime_error("Command failed");}
}
static id<MTLComputePipelineState> pipeline(id<MTLLibrary> lib,NSString *name) {
    NSError *err=nil;
    auto p=[gpu newComputePipelineStateWithFunction:[lib newFunctionWithName:name] error:&err];
    if(!p){NSLog(@"%@",err);throw runtime_error("Pipeline");}
    return p;
}

int main(int argc, char**argv) {
 @autoreleasepool {
    if(argc<7){cerr<<"film directory shader start end stride width [samples]\n";return 2;}
    gpu=MTLCreateSystemDefaultDevice(); q=[gpu newCommandQueue];
    if(!gpu.supportsRaytracing){cerr<<"Metal ray tracing unavailable\n";return 3;}
    string base=string(argv[1])+"/";
    const int first=atoi(argv[3]), end=atoi(argv[4]), stride=atoi(argv[5]), w=atoi(argv[6]), h=getenv("HEIGHT")?atoi(getenv("HEIGHT")):w*9/16, spp=argc>7?atoi(argv[7]):1;
    if(w<32 || w%8 || h<32 || h%2 || w>8192 || h>8192 || stride<1 || spp<1 || spp>8192)throw runtime_error("invalid frame parameters");
    const int steps=clamp(getenv("SHUTTER_STEPS")?atoi(getenv("SHUTTER_STEPS")):1,1,min(40,spp));
    const int rows=clamp(getenv("TILE_ROWS")?atoi(getenv("TILE_ROWS")):h,8,h);
    const float shutter=clamp(getenv("SHUTTER_ANGLE")?atof(getenv("SHUTTER_ANGLE"))/360.:.45,0.,1.);
    string alternate=getenv("PORTRAIT")?"portrait-":"";
    ifstream cutfile(base+alternate+"cuts.txt");set<int> cuts;int fcut;
    while(cutfile>>fcut)cuts.insert(fcut);
    if(steps>1&&cuts.empty())throw runtime_error("Subframes need cuts.txt to guard camera cuts");
    NSError *err=nil;
    NSString *src=[NSString stringWithContentsOfFile:file(argv[2]) encoding:NSUTF8StringEncoding error:&err];
    if(!src){NSLog(@"%@",err);return 4;}
    const bool year=getenv("YEAR_STYLE"), rain=getenv("RAIN_STYLE"), petal=getenv("PETAL_STYLE");
#ifndef WITH_RAIN
    if(rain)throw runtime_error("Compile film.mm with -DWITH_RAIN=1 to use the rain lens");
#endif
    if(int(year)+int(rain)+int(petal)>1)throw runtime_error("Select only one film style");
    const float fps=year?60.f:24.f;
    if(petal||year||rain){
        NSString *stem=year?@"year":(rain?@"rain":@"petal");
        NSString *look=[[file(argv[2]) stringByDeletingLastPathComponent] stringByAppendingPathComponent:[stem stringByAppendingString:@".metal"]];
        NSString *extra=[NSString stringWithContentsOfFile:look encoding:NSUTF8StringEncoding error:&err];
        if(!extra){NSLog(@"%@",err);return 4;}
        src=[NSString stringWithFormat:@"#define %@_STYLE 1\n%@\n%@",stem.uppercaseString,src,extra];
    }
    // Each subgroup handles a pixel. The host and shader must agree on the
    // lane count, and every phase must contain whole groups. The original
    // single-lane fallback covers arbitrary exposure counts and other styles.
    unsigned lanes=(!year&&!rain&&!petal && spp%steps==0 && (spp/steps)%4==0)?4:1;
    NSString *program=[NSString stringWithFormat:@"#define LANES %u\n%@",lanes,src];
    id<MTLLibrary> lib=[gpu newLibraryWithSource:program options:nil error:&err];
    if(!lib){NSLog(@"%@",err);return 4;}
    auto trace=pipeline(lib,@"trace"), grade=pipeline(lib,@"grade");
    if(trace.threadExecutionWidth%lanes){
        lanes=1;
        lib=[gpu newLibraryWithSource:src options:nil error:&err];
        if(!lib){NSLog(@"%@",err);return 4;}
        trace=pipeline(lib,@"trace");
    }
    fprintf(stderr,"Path lanes %u, tile height %d, execution width %lu\n",
            lanes,rows,(unsigned long)trace.threadExecutionWidth);
    auto vertices=readData(base+"tri.bin"), meshes=readData(base+"meshes.bin"), materials=readData(base+"materials.bin");
    auto instances=readData(base+"instances.bin"), cameras=readData(base+alternate+"cameras.bin");
    vector<Contact> pole(cameras.length/sizeof(Param));
    ifstream plunge(base+"pole.bin",ios::binary);
    if(!plunge.read((char*)pole.data(),pole.size()*sizeof(Contact)))throw runtime_error("Incomplete pole measurements");
    vector<Wake> impacts;
    Wake drop;
    ifstream waterFile(base+"impacts.bin",ios::binary);
    while(waterFile.read((char*)&drop,sizeof(drop)))impacts.push_back(drop);
    auto image=buffer(w*h*16), out=buffer(w*h*4);
    Mesh *ranges=(Mesh*)meshes.contents;
    Inst *objects=(Inst*)instances.contents;
    static_assert(sizeof(Inst)==64);
    int n=meshes.length/sizeof(Mesh);
    fprintf(stderr,"%d unique meshes, %lu instances, %lu faces\n",n,instances.length/64,vertices.length/144);
    NSMutableArray *blases=[NSMutableArray array], *descs=[NSMutableArray array];
    auto morph=readData(base+"morph.bin"), blossoms=readData(base+"petals.bin");
    struct Shape {uint32_t id,steps,period,points;};
    struct Field {uint32_t base,count;float x,y,z,h;};
    struct Seed {float x,y,age,rate,a,w,len;};
    Field field=*(Field*)blossoms.contents;
    Seed *seeds=(Seed*)((char*)blossoms.contents+24);
    uint32_t count=*(uint32_t*)morph.contents;
    Shape *ptr=(Shape*)((char*)morph.contents+4);
    vector<Shape*> jobs;
    for(uint32_t i=0;i<count;i++){
        jobs.push_back(ptr);
        if(ptr->points!=ranges[ptr->id].count*3)throw runtime_error("Morph topology");
        ptr=(Shape*)((char*)(ptr+1)+ptr->steps*ptr->points*12);
    }
    NSMutableArray *work=[NSMutableArray array];
    for(int j=0;j<n;j+=64) @autoreleasepool {
        auto cmd=[q commandBuffer];
        auto enc=[cmd accelerationStructureCommandEncoder];
        for(int i=j;i<min(n,j+64);i++) {
            auto g=[MTLAccelerationStructureTriangleGeometryDescriptor descriptor];
            g.vertexBuffer=vertices; g.vertexBufferOffset=size_t(ranges[i].first)*144;
            g.vertexStride=48;g.triangleCount=ranges[i].count;
            g.opaque=YES;
            auto d=[MTLPrimitiveAccelerationStructureDescriptor descriptor];
            d.geometryDescriptors=@[g];
            [descs addObject:d];
            for(auto a:jobs)if(i==a->id)d.usage=MTLAccelerationStructureUsageRefit;
            auto sizes=[gpu accelerationStructureSizesWithDescriptor:d];
            AS b=[gpu newAccelerationStructureWithSize:sizes.accelerationStructureSize];
            [blases addObject:b];
            [enc buildAccelerationStructure:b descriptor:d scratchBuffer:buffer(max<size_t>(4,sizes.buildScratchBufferSize)) scratchBufferOffset:0];
        }
        [enc endEncoding]; submit(cmd);
    }
    for(auto a:jobs){
        auto size=[gpu accelerationStructureSizesWithDescriptor:descs[a->id]];
        [work addObject:buffer(max<size_t>(size.refitScratchBufferSize,16))];
    }
    auto top=[MTLInstanceAccelerationStructureDescriptor descriptor];
    top.instancedAccelerationStructures=blases;
    top.instanceCount=instances.length/64;
    top.instanceDescriptorBuffer=instances;
    auto sizes=[gpu accelerationStructureSizesWithDescriptor:top];
    AS scene=[gpu newAccelerationStructureWithSize:sizes.accelerationStructureSize];
    auto scratch=buffer(sizes.buildScratchBufferSize);
    auto loader=[[MTKTextureLoader alloc] initWithDevice:gpu];
    NSMutableArray *textures=[NSMutableArray array];
    // Only base colour is sRGB. Poly Haven normal maps are OpenGL tangent
    // vectors. The packed ARM images store AO, roughness and metallic, linearly.
    auto texids=buffer(3*TABLE*sizeof(MTLResourceID));
    memset(texids.contents,0,texids.length);
    auto load=[&](NSString *path,int index,BOOL rgb){
        auto tex=[loader newTextureWithContentsOfURL:[NSURL fileURLWithPath:path]
              options:@{MTKTextureLoaderOptionSRGB:@(rgb),MTKTextureLoaderOptionGenerateMipmaps:@YES} error:&err];
        if(!tex){NSLog(@"%@ %@",path,err);throw runtime_error("Texture load");}
        [textures addObject:tex];
        ((MTLResourceID*)texids.contents)[index]=tex.gpuResourceID;
    };
    ifstream imgs(base+"textures.txt");string path;
    int tid=0;
    while(getline(imgs,path)) @autoreleasepool {
        if(path.empty())continue;
        if(++tid>=TABLE)throw runtime_error("Too many textures");
        load(file(path),tid,YES);
        NSString *name=file(path);
        NSString *token=[name containsString:@"_diffuse_"]?@"_diffuse_":@"_diff_";
        if(![name containsString:token])continue;
        NSString *nm=[name stringByReplacingOccurrencesOfString:token withString:@"_nor_gl_"];
        NSString *arm=[name stringByReplacingOccurrencesOfString:token withString:@"_arm_"];
        if(![[NSFileManager defaultManager] fileExistsAtPath:nm]||![[NSFileManager defaultManager] fileExistsAtPath:arm])continue;
        load(nm,tid+TABLE,NO);load(arm,tid+TABLE*2,NO);
        float *m=(float*)materials.contents;
        for(int i=0;i<materials.length/16;i++)if(m[i*4+3]==tid)m[i*4+3]+=TABLE;
    }
    ifstream breezefile(base+"breeze.bin",ios::binary);
    vector<pair<Breeze,Inst>> wind;
    Breeze plant;
    while(breezefile.read((char*)&plant,sizeof(plant)))
        wind.emplace_back(plant,objects[plant.index]);
    ifstream kfile(base+"anim.bin",ios::binary);
    uint32_t nk=0;
    kfile.read((char*)&nk,4);
    vector<Key> keys(nk),prev(nk),next(nk);
    auto pose=[&](int f,vector<Key>& v) {
        kfile.seekg(4+size_t(f-1)*nk*sizeof(Key));
        kfile.read((char*)v.data(),nk*sizeof(Key));
        if(!kfile.good())throw runtime_error("Incomplete animation");
    };
    auto norms=ifstream(base+"morph-normal.bin").good()?readData(base+"morph-normal.bin"):nil;
    vector<const int8_t*> normalData;
    size_t off=0;
    for(auto a:jobs) {
        normalData.push_back(norms?(int8_t*)norms.contents+off:nullptr);
        off+=size_t(a->steps)*a->points*3;
    }
    if(norms&&off!=norms.length)throw runtime_error("Morph normals differ from positions");
    fprintf(stderr,"Loaded %u dynamic objects and %lu textures.\n",nk,textures.count);
    auto start=chrono::steady_clock::now();
    vector<int> sequence;
    if(argc>8){
        ifstream list(argv[8]); int f;
        while(list>>f)sequence.push_back(f);
    }else for(int f=first;f<=end;f+=stride)sequence.push_back(f);
    if(sequence.empty())throw runtime_error("Empty frame selection");
    fprintf(stderr,"Rendering %zu frames at %dx%d %d spp, %d shutter phases (%.2f degrees nominal)\n",sequence.size(),w,h,spp,steps,360*shutter);
    int countDone=0;
    for(int frame: sequence) @autoreleasepool {
        if(frame<1||frame*sizeof(Param)>cameras.length) return 6;
        pose(frame,keys);
        int low=frame<=1||cuts.count(frame)?frame:frame-1;
        int high=frame==cameras.length/sizeof(Param)||cuts.count(frame+1)?frame:frame+1;
        if(steps>1){pose(low,prev);pose(high,next);}
        const Param *check=(const Param*)cameras.contents;
        if(check[frame-1].eye[3]<1.f || (steps>1&&(check[low-1].eye[3]<1.f||check[high-1].eye[3]<1.f))){
            fprintf(stderr,"frame %d or shutter neighbour missing from the Blender preview cache\n",frame);
            return 8;
        }
        auto cmd=[q commandBuffer];
        double gpuSeconds=0;
        float angle=check[frame-1].film[3];
        float exposure=angle>0.f?shutter*angle/162.f:shutter;
        exposure=clamp(exposure,0.f,1.f);
        Param p;
        // Render a centred shutter without borrowing a pose from another shot.
        // Accumulate linear radiance. Tone mapping happens once at frame end.
        for(int phase=0; phase<steps; phase++){
        float delta=((phase+.5f)/steps-.5f)*exposure;
        float blend=abs(delta);
        auto &adj=delta<0?prev:next;
        const int f2=delta<0?low:high;
        for(unsigned j=0;j<nk;j++){
            auto &k=keys[j];
            auto &o=objects[k.id];
            float *outM=(float*)&o.transformationMatrix;
            if(steps==1)memcpy(outM,k.matrix,48);
            else for(int l=0;l<12;l++)outM[l]=k.matrix[l]+(adj[j].matrix[l]-k.matrix[l])*blend;
        }
        p=((Param*)cameras.contents)[frame-1];
        const Param &neighbor=((Param*)cameras.contents)[f2-1];
        if(steps>1)for(int l=0;l<32;l++)((float*)&p)[l]+=(((const float*)&neighbor)[l]-((float*)&p)[l])*blend;
        const float sampleframe=(frame-1)+(f2-frame)*blend;
        // Keep a short history of the shaft at the waterline. A wavelet
        // continues to spread after the shaft leaves the water, carrying a
        // little of the current downstream. Never sample across a jump cut.
        Wake waves[23]={};
        const Contact &tip=pole[frame-1],&tip2=pole[f2-1];
        waves[0]={tip.x+(tip2.x-tip.x)*blend,tip.y+(tip2.y-tip.y)*blend,
                  clamp(.5f-18.f*(tip.z+(tip2.z-tip.z)*blend),0.f,1.f),0.f};
        auto where=cuts.upper_bound(frame);
        int oldest=(where==cuts.begin()?0:*(--where)-1);
        for(int j=1;j<15;j++){
            int position=int(sampleframe/2)*2-2*(j-1);
            if(position<oldest)break;
            Contact at=pole[position];
            if(at.z>.044f)continue;
            float age=(sampleframe-position)/fps;
            float impact=clamp(1.f-fabsf(at.z)/.11f,0.f,1.f);
            float contact=clamp(.5f-16.f*at.z,0.f,1.f);
            waves[j]={at.x-.035f*age,at.y-.17f*age,contact*(.51f+impact*1.63f),age};
        }
        unsigned countHits=15;
        for(const Wake &hit:impacts){
            float age=(sampleframe+1-hit.age)/fps;
            if(age<0 || age>1.65)continue;
            if(countHits>=23)throw runtime_error("More than eight simultaneous water impacts");
            float current=!year&&hit.y<50.f?-.134f:0.f;
            waves[countHits++]={hit.x,hit.y+current*age,hit.weight,age};
        }
        int sub=phase*spp/steps;
        p.film[0]=w;p.film[1]=h;p.film[2]=(sampleframe+(year?0.f:1.f))/fps;p.film[3]=spp;
        for(auto &entry:wind) {
            auto k=entry.first;
            float *m=(float*)&objects[k.index].transformationMatrix;
            const float *r=(const float*)&entry.second.transformationMatrix;
            float time=p.film[2];
            // Match position and velocity at the seasonal loop boundary.
            if(year)time=38.f/float(2*M_PI)*sinf(time*float(2*M_PI)/38.f);
            float gust=k.amplitude*(.68f*sinf(k.phase1+time*1.72f)+.32f*cosf(k.phase2+time*3.22f)+.19f*sinf(time*5.f+.8f*k.phase1));
            float side=-.38f*gust+.1862f*k.amplitude*sinf(2.47f*time+.37f*k.phase2-k.phase1);
            float sx=sinf(side),cx=cosf(side),sy=sinf(gust),cy=cosf(gust);
            for(int j=0;j<9;j+=3){
                float up=r[j+1]*sx+r[j+2]*cx;
                m[j]=r[j]*cy+up*sy;
                m[j+1]=r[j+1]*cx-r[j+2]*sx;
                m[j+2]=-r[j]*sy+up*cy;
            }
        }
        // Re-evaluate Geometry Nodes' wind formula, then refit deforming meshes.
        for(uint32_t i=0;i<field.count;i++){
            Seed k=seeds[i];
            float t=fmodf(k.age+k.rate*p.film[2],1.f);
            float tilt=k.a+k.w*p.film[2],wave=p.film[2]*1.3f+k.y*.255f;
            float r=max(.00001f,k.len*min(1.f,32.f*min(t,1.f-t)));
            float a=sin(tilt),x=sin(a),y=a,z=sin(wave),X=cos(a),Y=cos(tilt),Z=cos(wave);
            float m[12]={r*Y*Z,r*Y*z,-r*y,r*(Z*y*x-X*z),r*(z*y*x+X*Z),r*Y*x,r*(Z*y*X+z*x),r*(z*y*X-Z*x),r*Y*X,
                field.x+k.x+z+a*.119f+t*1.42f,field.y+k.y+t*.89f,field.z+(1.f-t)*field.h};
            memcpy(&objects[field.base+i].transformationMatrix,m,48);
        }
        auto build=[cmd accelerationStructureCommandEncoder];
        int ji=0;
        for(auto a:jobs){
            float step=fmodf(sampleframe,a->period)*float(a->steps)/a->period;
            int x=floorf(step),y=(x+1)%a->steps;
            float *src=(float*)(a+1),*dst=(float*)vertices.contents+ranges[a->id].first*36;
            const int8_t *nr=normalData[ji];
            for(int j=0;j<a->points;j++){
                for(int k=0;k<3;k++){
                    float A=src[(x*a->points+j)*3+k],B=src[(y*a->points+j)*3+k];
                    dst[12*j+k]=A+(B-A)*(step-x);
                    if(nr){
                        float na=nr[(x*a->points+j)*3+k],nb=nr[(y*a->points+j)*3+k];
                        dst[12*j+k+3]=(na+(nb-na)*(step-x))/127.f;
                    }
                }
            }
            [build refitAccelerationStructure:blases[a->id] descriptor:descs[a->id]
                destination:nil scratchBuffer:work[ji++] scratchBufferOffset:0];
        }
        [build endEncoding];
        build=[cmd accelerationStructureCommandEncoder];
        [build buildAccelerationStructure:scene descriptor:top scratchBuffer:scratch scratchBufferOffset:0];
        [build endEncoding];
        auto enc=[cmd computeCommandEncoder];
        [enc setComputePipelineState:trace];
        for(AS a in blases)[enc useResource:a usage:MTLResourceUsageRead];
        for(id<MTLTexture> t in textures)[enc useResource:t usage:MTLResourceUsageRead];
        [enc setAccelerationStructure:scene atBufferIndex:0];
        [enc setBuffer:vertices offset:0 atIndex:1];
        [enc setBuffer:meshes offset:0 atIndex:2];
        [enc setBuffer:instances offset:0 atIndex:3];
        [enc setBuffer:materials offset:0 atIndex:4];
        [enc setBuffer:texids offset:0 atIndex:5];
        [enc setBuffer:image offset:0 atIndex:6];
#ifdef WITH_RAIN
        if(rain){
            struct {Param camera; float weather[4];} wet{p,{}};
            tingyu::lens(wet.camera,wet.weather);
            [enc setBytes:&wet length:sizeof(wet) atIndex:7];
        } else
#endif
        [enc setBytes:&p length:sizeof(p) atIndex:7];
        uint32_t part[2]={(uint32_t)sub,(uint32_t)((phase+1)*spp/steps)};
        [enc setBytes:part length:sizeof(part) atIndex:8];
        [enc setBytes:waves length:sizeof(waves) atIndex:9];
        // Leave scheduling boundaries for interactive graphics during a long
        // trace. Lens, light and path samples use the full-image pixel index.
        for(int y=0;y<h;y+=rows){
            [enc setBytes:&y length:sizeof(y) atIndex:10];
            [enc dispatchThreads:MTLSizeMake(w*lanes,min(rows,h-y),1) threadsPerThreadgroup:(lanes>1?MTLSizeMake(16,4,1):MTLSizeMake(8,8,1))];
        }
        [enc endEncoding];
        // Wait for GPU reads before updating the shared instance/vertex buffers.
        if(phase<steps-1){
            submit(cmd);
            gpuSeconds+=cmd.GPUEndTime-cmd.GPUStartTime;
            cmd=[q commandBuffer];
        }
        }
        p=((Param*)cameras.contents)[frame-1];
        p.film[0]=w;p.film[1]=h;p.film[2]=(frame-(year?1.f:0.f))/fps;p.film[3]=spp;
        auto enc=[cmd computeCommandEncoder];
        [enc setComputePipelineState:grade];
        [enc setBuffer:image offset:0 atIndex:0];[enc setBuffer:out offset:0 atIndex:1];
#ifdef WITH_RAIN
        if(rain){
            struct {Param camera; float weather[4];} wet{p,{}};
            tingyu::lens(wet.camera,wet.weather);
            [enc setBytes:&wet length:sizeof(wet) atIndex:2];
        } else
#endif
        [enc setBytes:&p length:sizeof(p) atIndex:2];
        [enc dispatchThreads:MTLSizeMake(w,h,1) threadsPerThreadgroup:MTLSizeMake(16,8,1)];
        [enc endEncoding];
        submit(cmd);
        if(fwrite(out.contents,1,out.length,stdout)!=out.length)return 7;
        if((++countDone-1)%12==0 || countDone==sequence.size())
            fprintf(stderr,"Frame %d [%.3fs GPU] %.2fs elapsed\n",frame,gpuSeconds+(cmd.GPUEndTime-cmd.GPUStartTime),chrono::duration<double>(chrono::steady_clock::now()-start).count());
    }
 }
}

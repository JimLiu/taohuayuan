"""Pack the same evaluated Blender geometry as the offline ray tracer.

Run with Blender's bundled Python (numpy). Indexed meshes carry mixed material
IDs; transforms and animation use the original per-instance numbering. There
are no pre-rendered scene images in these files.
"""
from pathlib import Path
import argparse,struct,json,sys,os,time,subprocess,base64,hashlib,zlib
import numpy as np
HERE=Path(__file__).resolve().parent
FLOAT=np.dtype([('pos','<f4',3),('normal','<f4',3),('uv','<f4',2),('albedo','<f4',3),('material','<u4')])
PACKED=np.dtype([('pos','<u2',3),('material','<u2'),('normal','i1',4),('albedo','u1',4),('uv','<f2',2)])
assert FLOAT.itemsize==48 and PACKED.itemsize==20
HEADER=struct.Struct('<8I6f')
U32=struct.Struct('<I')


def encode(tri):
    low=tri['pos'].min(axis=0)
    scale=np.maximum(tri['pos'].max(axis=0)-low,1.e-7)
    v=np.empty(len(tri),dtype=PACKED)
    v['pos']=np.rint((tri['pos']-low)*(65535./scale)).clip(0,65535)
    v['material']=tri['material']
    v['normal'][:,:3]=np.rint(tri['normal'].clip(-1,1)*127)
    v['normal'][:,3]=0
    v['albedo'][:,:3]=np.rint(255.*np.sqrt(tri['albedo'].clip(0,1)))
    v['albedo'][:,3]=255
    v['uv']=tri['uv'].clip(-65000,65000)
    return v,low,scale


def weld(v):
    # Preserve the first occurrence. Reordering by quantized position causes
    # expensive, random post-transform cache accesses on the GPU.
    key=v.view('V'+str(v.dtype.itemsize)).reshape(-1)
    _,ids,rev=np.unique(key,return_index=True,return_inverse=True)
    seq=np.argsort(ids)
    inverse=np.empty(len(ids),dtype='<u4')
    inverse[seq]=np.arange(len(ids),dtype='<u4')
    return ids[seq],inverse[rev]


class Simplifier:
    def __enter__(self):
        self.p=subprocess.Popen(['node',str(HERE/'simplify.mjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        return self
    def __exit__(self,typ,val,tb):
        self.p.stdin.close()
        if self.p.wait()!=0 and not typ:raise RuntimeError('meshopt failed')
    def __call__(self,xyz,ib,targets,mode):
        self.p.stdin.write(struct.pack('<6I',len(xyz),len(ib),*targets,mode))
        self.p.stdin.write(xyz.astype('<f4',order='C',copy=False).tobytes())
        self.p.stdin.write(ib.tobytes())
        self.p.stdin.flush()
        out=[]
        cur=ib
        for i in range(3):
            n=U32.unpack(self.p.stdout.read(4))[0]
            if n:cur=np.frombuffer(self.p.stdout.read(n*4),dtype='<u4')
            out.append(cur if not i or n else np.empty(0,dtype='<u4'))
        return out


def policy(num,kind,name,instances,morph):
    # Limits refer to each unique mesh. The renderer selects the appropriate
    # index list from the projected size, independently for each instance.
    sizes=(num,num,num)
    mode=2
    if num<92:return sizes,mode
    if name.startswith('绮春 · ') and not morph:
        if kind==19:
            return (num,min(num,76),min(num,24)),3
        if kind==7 and '老干' in name:
            return (min(num,1750),min(int(num*.24),460),min(int(num*.08),95)),3
        if kind==1:
            if '花蕊' in name:
                return (min(num,65000),min(num,15500),min(num,2700)),3
            return (min(num,20200),min(int(num*.21),2920),min(int(num*.062),330)),3
    if morph:
        # Recalculate all motion in the near LOD. Only the indices change.
        sizes=(num,max(96,num*.38),max(32,num*.105))
    elif kind==3:sizes,mode=(83000,83000,83000),0
    elif kind==19:sizes,mode=(min(num,674),183,48),3
    elif kind==2:sizes,mode=(6512,6512,6512),1
    elif '苔斑老干' in name:
        sizes,mode=((min(2740,num*.19),min(517,num*.046),min(116,num*.018)) if num>19000 else
                    (min(511,num*.33),min(128,num*.14),min(35,num*.071))),0
    elif name.startswith(('root_cluster','dead_tree_trunk','rock_','stone_')):
        sizes,mode=(min(6921,num*.54),min(730,num*.14),min(148,num*.05)),0
        if 'stone_01' in name:sizes=(371,88,22)
    elif kind==9 and num>200000:
        sizes,mode=(min(184000,num*.33),min(184000,num*.33),min(184000,num*.33)),0
    elif kind==4:
        if '竹' in name:sizes,mode=(min(1555,num),534,132),3
        elif '禾苗' in name:sizes,mode=(min(num,685),198,71),3
        else:sizes,mode=(min(num,7208),min(num*.51,1755),min(num*.161,354)),3
    elif kind==6 and instances>30:sizes,mode=(min(1520,num),436,96),3
    # Each moustache strand is an independent island. A global edge-collapse
    # pass can erase the whole moustache even if the scalp remains detailed.
    elif kind==10:sizes,mode=(num,min(5400,num*.52),min(790,num*.18)),3
    elif kind in (23,24,25,26,27):sizes=(num,max(175,num*.36),max(61,num*.11))
    elif kind==18:
        sizes,mode=(min(num,28810),min(3176,num*.5),min(520,num*.11)),3
    elif kind==1:sizes,mode=(min(num,18162),min(num*.32,3280),min(num*.1,672)),3
    elif num>1612:
        sizes=(min(num,32637),min(7791,num*.4),min(1905,num*.133))
    return tuple(max(5,min(num,int(q))) for q in sizes),mode


def morph_ids(cache):
    ids=set()
    with open(cache/'morph.bin','rb') as f:
        for _ in range(U32.unpack(f.read(4))[0]):
            i,n,period,corners=struct.unpack('<4I',f.read(16))
            ids.add(i)
            f.seek(12*n*corners,1)
    return ids


def geometry(cache,dest,draft=False):
    if not draft:
        from canopy import simplify, simplify_twigs, simplify_bamboo, simplify_woods
        import petal_lod
    meshes=np.fromfile(cache/'meshes.bin','<u4').reshape(-1,2)
    mats=np.fromfile(cache/'materials.bin','<f4').reshape(-1,4)
    instances=np.fromfile(cache/'instances.bin','<u4').reshape(-1,16)
    names=(cache/'materials.txt').read_text().splitlines()
    count=np.bincount(instances[:,15],minlength=len(meshes))
    moving=morph_ids(cache)
    tri=np.memmap(cache/'tri.bin',dtype=FLOAT,mode='r').reshape(-1,3)
    indices={}
    t0=time.time()
    stats=[]
    def work(tris,mesh_id,n,worker,f):
        if not len(tris):return
        morph=mesh_id in moving
        mat=int(tris[0,0]['material'])
        k=int(mats[mat,2])
        name=names[mat]
        if morph and not np.all(tris['material']<65535):raise ValueError(mesh_id)
        lods=simplify(tris,names,int(n),int(mesh_id)) if k==1 and not draft and not morph and not name.startswith('绮春 · ') else None
        if not draft and not morph and '苔斑老干' in name:
            lods=simplify_twigs(tris)
        if not draft and not morph and k==19 and not name.startswith('绮春 · '):
            lods=simplify_woods(tris)
        if not draft and not morph and k==4 and name.startswith('竹'):
            lods=simplify_bamboo(tris)
        selected,mode=policy(len(tris),k,name,n,morph)
        # Fine, narrow ribbons of hair or grass are best thinned in complete
        # groups, so mesh simplification never bridges a gap between strands.
        if not morph and not lods and k in (10,18) and n<=20 and len(tris)>4400:
            corners=tris['pos']
            if len(tris)%3==0 and np.array_equal(corners[::3,0],corners[1::3,2]):
                rng=np.random.default_rng(49601+mesh_id)
                order=rng.permutation(len(tris)//3)[:max(1,int(selected[0]/3))]
                lods=[tris.reshape(-1,3,3)[np.sort(order[:max(1,int(t/3))])].reshape(-1,3) for t in selected]
        # A faceted meshopt reduction of a padded canopy loses the silhouette.
        # The rounded profile is built from the original 3D cluster centres.
        # Include the new vertices before computing bounds/quantisation.
        far=None
        if not draft and not morph and not lods and k in (1,19) and name.startswith('绮春 · '):
            far=petal_lod.simplify(tris,name)
        if lods:
            assert len(lods)==3 and all(len(q) and q.dtype==FLOAT for q in lods)
            alltri=np.concatenate(lods).reshape(-1)
        elif far is not None:alltri=np.concatenate([tris,far]).reshape(-1)
        else:alltri=tris.reshape(-1)
        data,low,extent=encode(alltri)
        orig,ib=weld(alltri if morph else data)
        v=data[orig]
        if far is not None:ib,farib=np.split(ib,[3*len(tris)])
        if lods:
            parts=list(np.split(ib,[3*len(lods[0]),3*(len(lods[0])+len(lods[1]))]))
        elif selected[-1]>=len(tris):parts=[ib,np.empty(0,'<u4'),np.empty(0,'<u4')]
        else:parts=worker(alltri['pos'][orig],ib,selected,mode)
        if far is not None:parts[2]=farib
        if morph:
            if mesh_id in indices:raise ValueError('Cannot split deforming mesh')
            indices[mesh_id]=orig.astype('<u4')
        elif len(parts[0])<len(ib):
            used=np.zeros(len(v),dtype=bool)
            for q in parts:used[q]=True
            sequential=np.cumsum(used,dtype='<u4')-1
            v=v[used]
            parts=[sequential[q] for q in parts]
        flags=int(morph)+2*int(len(v)>65535)
        # Header word 7 tags the hoof's local sole plane. Keep materials
        # and transforms untouched when switching to the ink renderer.
        contact=int(name.endswith(' · 沉角分蹄'))
        f.write(HEADER.pack(mesh_id,flags,len(v),*(len(q) for q in parts),k,contact,*low,*extent))
        f.write(v.tobytes())
        sizes=[]
        for q in parts:
            typ='<u4' if flags&2 else '<u2'
            f.write(q.astype(typ,copy=False).tobytes())
            if not flags&2 and len(q)%2:f.write(b'\0\0')
            sizes.append(len(q)//3 if len(q) else sizes[-1])
        stats.append([mesh_id,name,int(n),len(tris),len(v),*sizes])
    with Simplifier() as worker,(dest/'geometry.bin').open('wb') as f:
        for i,(first,length) in enumerate(meshes):
            if length==0:continue
            t=tri[first:first+length]
            types=mats[t['material'][:,0],2]
            if i not in moving and np.any(types==1) and not np.all(types==1):
                work(t[types!=1],i,count[i],worker,f)
                work(t[types==1],i,count[i],worker,f)
            else:work(t,i,count[i],worker,f)
            if i%100==0:print('Geometry',i,'/',len(meshes),'%.2fs'%(time.time()-t0),'%.1fMB'%(f.tell()/1e6),flush=True)
    assert set(indices)==moving
    np.savez(dest/'indices.npz',**{str(k):v for k,v in indices.items()})
    (dest/'stats.json').write_text(json.dumps(stats,ensure_ascii=False))
    print('Geometry',len(stats),'batches',len(indices),'morphs',*[sum(int(r[j])*int(r[2]) for r in stats) for j in [3,5,6,7]],flush=True)


def raw(cache,dest):
    with (dest/'world.bin').open('wb') as f:
        for key in ('materials','instances','cameras','breeze','pole','impacts','petals'):
            data=(cache/(key+'.bin')).read_bytes()
            f.write(U32.pack(len(data)))
            f.write(data)
        f.write(np.array((cache/'cuts.txt').read_text().split(),dtype='<u4').tobytes())


def textures(cache,dest):
    # Store compressed JPEG / WebP streams, including alpha. A data URL is
    # decoded by the browser and never requested from another origin.
    i=-1
    with (dest/'textures.bin').open('wb') as f:
        for i,path in enumerate((cache/'textures.txt').read_text().splitlines()):
            p=Path(path)
            if p.name.endswith('.jpg.png') and (HERE.parent/'faces'/p.name[:-4]).is_file():
                p=HERE.parent/'faces'/p.name[:-4]
            alpha=('.png' in p.suffix or '.webp' in p.suffix)
            mime=['-pix_fmt','rgba','-vcodec','png','-f','image2pipe'] if alpha else [
                     '-pix_fmt','yuvj444p','-vcodec','mjpeg','-q:v','3','-f','mjpeg']
            data=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(p),'-vf',
                 'scale=768:768:flags=lanczos','-frames:v','1',*mime,'-'])
            f.write(struct.pack('<2I',len(data),int(alpha)))
            f.write(data)
    print('Textures',i+1,flush=True)


def deliver(dest,folder,trial=False):
    folder.mkdir(parents=True,exist_ok=True)
    manifest={}
    for key in ['world','textures','geometry','tracks']:
        p=dest/(key+'.bin')
        if not p.is_file() and trial:continue
        data=p.read_bytes()
        chunk=4096*1024
        out=[]
        for i in range(0,len(data),chunk):
            part=data[i:i+chunk]
            blob=zlib.compress(part,5,wbits=31)
            tag=hashlib.sha256(blob).hexdigest()[:14]
            stem=key+'-'+str(i//chunk)+'-'+tag+'.js'
            out.append([stem,len(part)])
            file=folder/stem
            if not file.is_file():
                file.write_bytes(b'window.WulingData("'+stem.encode()+b'","'+base64.b64encode(blob)+b'");\n')
        manifest[key]=out
        print(key,len(out),'packs',round(len(data)/1e6,1),'MB, scripts',round(sum((folder/l[0]).stat().st_size for l in out)/1e6,1),'MB',flush=True)
    (folder/'manifest.js').write_text('window.WulingManifest='+json.dumps(manifest,separators=(',',':'))+';\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('cache',type=Path)
    ap.add_argument('dest',type=Path)
    ap.add_argument('folder',type=Path)
    ap.add_argument('--draft',action='store_true')
    ap.add_argument('--only',nargs='+')
    args=ap.parse_args()
    args.dest.mkdir(exist_ok=True,parents=True)
    go=lambda key:args.only is None or key in args.only
    if go('world'):raw(args.cache,args.dest)
    if go('textures'):textures(args.cache,args.dest)
    if go('geometry'):geometry(args.cache,args.dest,args.draft)
    if go('tracks') and not args.draft:
        from tracks import write
        with np.load(args.dest/'indices.npz') as a:ids={int(k):a[k] for k in a.files}
        write(args.cache,args.dest,ids)
    if go('deliver'):deliver(args.dest,args.folder,args.draft)

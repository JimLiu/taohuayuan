"""Render RGB shots independently. Re-running the same invocation resumes safely.

The source Blender cache and Metal program remain fixed for a render. Completed
shots are verified and atomically renamed. A partial encode is never reused.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import subprocess as sp
from spool import digest, render_parts

HERE=Path(__file__).resolve().parent


def split(cache, reel):
    def read(name):
        return [int(word) for word in (cache/(name+'.txt')).read_text().split()]
    if reel=='year':
        # Checkpoints only. Never interrupt the moving camera/shutter.
        return [(i,i+119) for i in range(1,2281,120)]
    if reel=='main':
        cuts=read('cuts')+[5953]
        if cuts[0]!=1 or cuts!=sorted(set(cuts)): raise ValueError('Invalid camera markers')
        return [(start,end-1) for start,end in zip(cuts,cuts[1:])]
    cuts=set(read('portrait-cuts'))
    groups=[]
    for frame in read(reel):
        if frame in cuts:
            groups.append((frame,frame))
        else:
            start,prior=groups[-1]
            if frame!=prior+1: raise ValueError('Missing vertical camera')
            groups[-1]=(start,frame)
    return groups


def prepare(cache, out, args):
    out.mkdir(exist_ok=True,parents=True)
    cfg=out/'render.json'
    files=sorted(p for p in cache.iterdir() if p.suffix in ('.txt','.bin'))
    program=['film.mm','light.metal']
    if args.style!='real':program.append(args.style+'.metal')
    if args.style=='rain':program.extend(['../../cpp/src/rain.hpp','../../cpp/src/brush.hpp'])
    signature={p.name:digest(p) for p in [*files,*(HERE/name for name in program)]}
    spec=dict(cache=str(cache),shutter=args.phases,samples=args.samples,style=args.style,width=args.width,
              data=signature)
    if cfg.is_file() and json.loads(cfg.read_text())!=spec:
        raise ValueError('Changed cache, renderer or sampling. Use a separate output directory.')
    if not cfg.is_file():
        if any(out.glob('*/shot-*.mp4')):raise ValueError('Unknown existing shots')
        cfg.write_text(json.dumps(spec,indent=2)+'\n')
    for name in program:
        target=out/Path(name).name
        if not target.exists():shutil.copyfile(HERE/name,target)
        if digest(target)!=signature[target.name]:raise ValueError('Renderer copy changed')
    if not (out/'metal-film').is_file():
        sp.run(['clang++','-O3','-std=c++17','-fobjc-arc','-framework','Foundation',
                '-framework','Metal','-framework','MetalKit',*(['-DWITH_RAIN=1'] if args.style=='rain' else []),str(out/'film.mm'),
                '-o',str(out/'metal-film.tmp')],check=True)
        (out/'metal-film.tmp').replace(out/'metal-film')


def capture(args, cache, out, reel):
    w,h=args.width,args.width*9//16
    env={k:v for k,v in os.environ.items() if k not in ('PORTRAIT','SHUTTER_ANGLE','PETAL_STYLE','YEAR_STYLE','RAIN_STYLE')}
    env['TILE_ROWS']=str(args.rows)
    env['SHUTTER_STEPS']=str(args.phases)
    if args.style!='real':env[args.style.upper()+'_STYLE']='1'
    if reel not in ('main','year'):
        env['PORTRAIT']='1'
        w,h=h,w
    env['HEIGHT']=str(h)
    spans=split(cache,reel)
    def command(lo,hi):
        return [str(out/'metal-film'),str(cache),str(out/'light.metal'),
                str(lo),str(hi),'1',str(w),str(args.samples)]
    render_parts(out,reel,w,h,spans,command,env,args.shots,60 if reel=='year' else 24)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('cache',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--style',choices=['real','petal','year','rain'],default='real')
    cli.add_argument('--samples',type=int,default=480)
    cli.add_argument('--phases',type=int,default=16)
    cli.add_argument('--width',type=int,default=1920)
    cli.add_argument('--rows',type=int,default=72)
    cli.add_argument('--reels',nargs='+',choices=['main','jiquan','xichun','year'])
    cli.add_argument('--shots',nargs='+',type=int)
    cli.add_argument('--overlap',action='store_true',
                     help='Composite animated lettering on the CPU while the GPU renders the next shot')
    args=cli.parse_args()
    available=['year'] if args.style=='year' else ['main'] if args.style=='rain' else ['main','jiquan','xichun']
    if args.reels is None:args.reels=available[:1]
    elif not set(args.reels)<=set(available):cli.error('Incompatible reel and look')
    if args.width%128 or not 1<=args.phases<=min(args.samples,40):
        cli.error('width must be a multiple of 128, with 1 to 40 shutter phases and at least one sample per phase')
    if args.overlap and (args.reels!=['main'] or args.style!='real' or args.width!=1920 or args.shots):
        cli.error('--overlap requires the entire 1920px realistic main film')
    cache=args.cache.resolve()
    out=args.out.resolve()
    prepare(cache,out,args)
    worker=None
    if args.overlap:
        worker=sp.Popen([sys.executable,'-u',str(HERE/'early.py'),'run',str(cache),str(out)],
                        cwd=HERE.parents[1],start_new_session=True)
    try:
        for reel in args.reels:
            capture(args,cache,out,reel)
        if worker:
            try:
                if worker.wait(timeout=180):
                    print('Checking for an existing compose in finish.sh. Otherwise encode there.')
            except sp.TimeoutExpired:
                print('CPU encode timed out. finish.sh will composite from the completed RGB film.')
    finally:
        if worker and worker.poll() is None:
            # The worker owns only its overlay and encode pipes. Let its
            # finally block close both when the render is interrupted.
            worker.send_signal(signal.SIGINT)
            try:worker.wait(timeout=12)
            except sp.TimeoutExpired:
                worker.terminate()
                worker.wait()


if __name__=='__main__':main()

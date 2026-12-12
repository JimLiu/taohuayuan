"""Resumable, frame-counted RGB masters for the Metal and C++ renderers."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import time

def probe(path, width, height, frames, fps=24):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0',
                  '-show_streams','-of','json',str(path)]))['streams'][0]
    check=(info['width']==width and info['height']==height and
           info['avg_frame_rate']==f'{fps}/1' and info['time_base']=='1/24000' and
           int(info['start_pts'])==0 and int(info['duration_ts'])==frames*(24000//fps) and
           int(info['nb_frames'])==frames)
    if not check: raise ValueError(f'{path}: unexpected timing or size {info}')


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while chunk:=f.read(4*1024*1024):
            h.update(chunk)
    return h.hexdigest()




def render_parts(out, reel, w, h, spans, command, env=None, shots=None, fps=24, pixels='rgba'):
    """A frame span is inclusive. The renderer writes headerless pixels to stdout."""
    parts=out/reel
    parts.mkdir(exist_ok=True)
    if shots and not all(1<=k<=len(spans) for k in shots):
        raise ValueError(f'Shot outside the {len(spans)} available parts of {reel}')
    total=sum(end-start+1 for start,end in spans)
    starttime=time.monotonic()
    done=0
    files=[]
    for index,(lo,hi) in enumerate(spans,1):
        name=f'shot-{index:02}-{lo:04}-{hi:04}'
        path=parts/(name+'.mp4')
        files.append(path.name)
        if shots and index not in shots:continue
        if path.exists():
            probe(path,w,h,hi-lo+1,fps)
            continue
        print(f'{time.ctime()}  {reel} {index}/{len(spans)}  {lo}..{hi}',flush=True)
        temp=parts/(name+'.partial.mp4')
        before=time.monotonic()
        with (parts/(name+'.log')).open('wb') as log:
            proc=sp.Popen(command(lo,hi),env=env,stderr=log,stdout=sp.PIPE)
            try:
                # RGB 4:4:4 lossless until after lettering. The only full-range
                # to television-range conversion is performed in the final encode.
                status=sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pixel_format',pixels,
                       '-s',f'{w}x{h}','-framerate',str(fps),'-i','pipe:0','-an','-c:v','libx264rgb',
                       '-pix_fmt','bgr0','-threads','6','-preset','veryfast','-crf','0','-g',str(fps),
                       '-video_track_timescale','24000',str(temp)],stdin=proc.stdout,stderr=log)
            finally:
                proc.stdout.close()
                code=proc.wait()
        if status.returncode or code:
            raise RuntimeError(f'Failed {name}. See {parts}/{name}.log')
        probe(temp,w,h,hi-lo+1,fps)
        temp.replace(path)
        done+=hi-lo+1
        print(f'  {hi-lo+1} frames in {time.monotonic()-before:.2f}s, mean {(time.monotonic()-starttime)/done:.3f}s/frame',flush=True)
    if shots and not all((parts/p).exists() for p in files):return
    listing=parts/'concat.txt'
    listing.write_text(''.join("file '"+p+"'\n" for p in files))
    master=out/(reel+'-rgb.mp4')
    if not master.is_file():
        temp=out/(reel+'-rgb.partial.mp4')
        sp.run(['ffmpeg','-nostdin','-v','error','-y','-f','concat','-safe','1','-i',str(listing),
                '-an','-c:v','copy','-video_track_timescale','24000',str(temp)],check=True)
        probe(temp,w,h,total,fps)
        temp.replace(master)
    probe(master,w,h,total,fps)
    print('Verified',master,total,flush=True)

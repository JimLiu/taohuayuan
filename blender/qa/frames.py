"""Examine the full, finished print. Requires FFmpeg, optionally Node and Swift.

python3 blender/qa/frames.py film/taohuayuan.mp4 --rgb "$CACHE/frames/main-rgb.mp4" --board /tmp/board.jpg
"""
import argparse
from pathlib import Path
import re
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FF = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror']


def shot_ranges():
    shots = [tuple(map(int,row)) for row in re.findall(
        r'^\| (\d{2}) \| .*? \| [\d.:]+ \| (\d+)–(\d+) \|',
        (ROOT/'blender/notes/shots.md').read_text(),re.M)]
    assert [s[0] for s in shots] == list(range(1,63))
    assert shots[0][1] == 1 and shots[-1][-1] == 5952
    assert all(b[1] == a[2]+1 for a,b in zip(shots,shots[1:]))
    return shots


def opening_frames(movie):
    # Prints with cover art include a deliberate still and dissolve before the river.
    data=sp.check_output(['ffprobe','-v','error','-select_streams','v',
                          '-show_entries','stream_disposition=attached_pic','-of','csv=p=0',movie],text=True)
    return 96 if '1' in data.splitlines() else 0


def movement(movie,ranges):
    # Include all audio streams in the decode pass, even those muted by default.
    filt='scale=224:126:flags=area,format=yuv420p,signalstats,metadata=mode=print:file=-'
    cmd=[*FF,'-threads','6','-i',movie,'-map','0:v:0','-map','0:a','-vf',filt,'-f','null','-']
    raw=sp.check_output(cmd,text=True)
    y,delta=([float(v) for v in re.findall('signalstats.'+key+'=([0-9.]+)',raw)] for key in ('YAVG','YDIF'))
    assert len(delta)==len(y)==5952,(len(y),len(delta))
    cuts={a for _,a,b in ranges}
    changes=[(val,f) for f,val in enumerate(delta,1) if f not in cuts]
    start=max(25,opening_frames(movie))
    active=y[start:-40]
    print('Decode',len(delta),'frames and all audio')
    print('YAVG except opening and closing fades',round(min(active),2),round(max(active),2))
    print('Largest YDIF within a shot',[(f,round(d,2))for d,f in sorted(changes,reverse=True)[:10]])
    quiet=[f for d,f in changes if d<.05 and start<f<5913]
    print('Nearly still frames',len(quiet),quiet[:16])
    assert min(active)>17 and max(active)<234, 'Blank image inside a shot'
    assert not any(b==a+2 for a,b in zip(quiet,quiet[2:])), 'Check near-static run'


def compare_ink(movie,rgb):
    # Re-compose from the lossless master once. Test all three channels across
    # the full frame as well as the smaller lettering region at every PTS.
    opening=opening_frames(movie)
    filters=('[0:v][1:v]overlay=x=320:y=792:alpha=straight:format=rgb:shortest=1,'
             'scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,'
             'format=yuv420p,split[reference][r];'
             '[2:v]split[print][p];'
             '[print][reference]psnr=stats_file=picture.log:shortest=1,nullsink;'
             '[r]crop=1280:288:320:792[reftext];[p]crop=1280:288:320:792[text];'
             '[text][reftext]psnr=stats_file=letters.log:shortest=1[qa]')
    cmd=[*FF,'-threads','6','-i',rgb.resolve(),
         '-f','rawvideo','-framerate','24','-video_size','1280x288','-pixel_format','rgba','-i','pipe:0',
         '-threads','4','-i',movie.resolve(),'-filter_complex',filters,'-map','[qa]','-f','null','-']
    with tempfile.TemporaryDirectory() as tmp:
        with sp.Popen(['node',ROOT/'blender/lettering/overlay.mjs'],stdout=sp.PIPE) as ink:
            try:
                sp.run(cmd,stdin=ink.stdout,cwd=tmp,check=True)
            finally:
                ink.stdout.close()
            assert ink.wait()==0, 'Overlay process failed'
        for region,filename in [('Full picture','picture.log'),('Subtitle region','letters.log')]:
            log=(Path(tmp)/filename).read_text()
            for channel in 'yuv':
                pattern=r'n:(\d+) .*?psnr_'+channel+r':([.\d]+|inf)'
                values=[(float(v),int(f)) for f,v in re.findall(pattern,log)]
                assert [f for v,f in values]==list(range(1,5953)),(region,channel,len(values))
                values=values[opening:]
                print(region,len(values),'frames. Lowest',channel.upper(),'PSNR (dB, frame)',sorted(values)[:3])
                assert min(values)[0]>=34, 'Review low-similarity frame before release'


def board(movie,path,ranges):
    # Seek by decoded frame index so the selector does not depend on keyframes.
    expr='+'.join(r'eq(n\,%d)'%((a+b+1)//2-1) for _,a,b in ranges)
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp)
        sp.run([*FF,'-threads','6','-i',movie,'-map','0:v:0','-vf','select='+expr+',scale=992:558:flags=lanczos',
                '-fps_mode','vfr','-q:v','1','-start_number','1',temp/'%02d.jpg'],check=True)
        assert len(list(temp.glob('*.jpg')))==len(ranges)
        sp.run(['swift','-module-cache-path',temp/'modules',ROOT/'blender/qa/board.swift',temp,path.resolve()],
               check=True,cwd=ROOT)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('movie',type=Path)
    cli.add_argument('--rgb',type=Path,help='RGB master before lettering')
    cli.add_argument('--board',type=Path,help='New JPG file for the contact sheet')
    args=cli.parse_args()
    rows=shot_ranges()
    movement(args.movie,rows)
    if args.rgb: compare_ink(args.movie,args.rgb)
    if args.board: board(args.movie,args.board,rows)

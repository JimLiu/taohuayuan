"""Use the opening instrumental bars for the cover. Reuse the original GOPs from 4s on.

Usage: python3 blender/lettering/opening.py silent.mp4 main-rgb.mp4 cover.jpg titled-silent.mp4
Requires the same FFmpeg/x264 preset used by blender/metal/finish.sh.
"""
import argparse
import json
from pathlib import Path
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FF = ['ffmpeg', '-v', 'error', '-xerror', '-nostdin', '-n']
TAIL = ['-an','-map_chapters','-1','-map_metadata','-1','-video_track_timescale','24000','-movflags','+faststart']


def stream(path, frames):
    meta = sp.check_output(['ffprobe','-v','error','-show_data_hash','sha256',
                            '-select_streams','v:0','-show_streams','-of','json',path])
    v = json.loads(meta)['streams'][0]
    assert (v['width'],v['height'],v['avg_frame_rate'],v['time_base']) == (1920,1080,'24/1','1/24000')
    assert int(v['nb_frames']) == frames and int(v['start_pts']) == 0 and int(v['duration_ts']) == 1000*frames
    return v['extradata_hash']


def title(rgb, cover, out):
    # The last three frames of the opening already contain the undimmed river.
    # Preserve pre-roll of the first calligraphic line by using the same compositor.
    graph = ('[0:v][2:v]overlay=x=320:y=792:alpha=straight:format=rgb:shortest=1[river];'
             '[1:v]scale=1920:1080:flags=lanczos+accurate_rnd:in_range=full:out_range=full,'
             'format=rgba,fade=out:start_frame=66:nb_frames=27:alpha=1[title];'
             '[river][title]overlay=x=0:y=0:alpha=straight:format=rgb:shortest=1,'
             'scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,'
             'format=yuv420p,setsar=0[print]')
    cmd = [*FF,'-threads','4','-i',rgb,'-framerate','24','-loop','1','-i',cover,
           '-f','rawvideo','-framerate','24','-video_size','1280x288','-pixel_format','rgba','-i','pipe:0',
           '-filter_complex',graph,'-map','[print]','-frames:v','96',
           '-c:v','libx264','-pix_fmt','yuv420p','-threads','10','-preset','slow','-refs','4',
           '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709','-crf','14','-g','48',
           '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',*TAIL,out]
    with sp.Popen(['node',ROOT/'blender/lettering/overlay.mjs','1','96'],stdout=sp.PIPE) as script:
        try:
            sp.run(cmd,stdin=script.stdout,check=True)
        finally:
            script.stdout.close()
        assert script.wait() == 0


def assemble(silent, rgb, cover, dest):
    assert not dest.exists(), 'Please choose a new output path'
    signature = stream(silent,5952)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        temp = Path(tmp)
        head, rest, combined = (temp/s for s in ('head.mp4','rest.mp4','combined.mp4'))
        title(rgb,cover,head)
        assert stream(head,96) == signature, 'Opening and rest of print must use identical AVC parameters'
        sp.run([*FF,'-ss','4','-i',silent,'-map','0:v:0','-c:v','copy',*TAIL,rest],check=True)
        assert stream(rest,5856) == signature
        (temp/'parts.txt').write_text('file head.mp4\nduration 4\nfile rest.mp4\n')
        sp.run([*FF,'-f','concat','-safe','1','-auto_convert','0','-i',temp/'parts.txt',
                '-map','0:v:0','-c:v','copy',*TAIL,combined],check=True)
        assert stream(combined,5952) == signature
        combined.rename(dest)
        print('Title 0–2.750 s, dissolve through 3.875 s, stream copy from 4.000 s.')


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ['silent','rgb','cover','out']:
        cli.add_argument(key,type=Path)
    opts = cli.parse_args()
    assemble(opts.silent,opts.rgb,opts.cover,opts.out)

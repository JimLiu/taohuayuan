"""Check transport timing across 40 intervals. This does not judge diction or line timings."""
from pathlib import Path
import argparse
import subprocess as sp
import numpy as np

from check import srt

root = Path(__file__).resolve().parents[2]
rate = 48000
pad = rate // 5


def mono(source):
    raw = sp.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', source,
                           '-map', '0:a:0', '-ar', str(rate), '-ac', '2', '-f', 'f32le', '-'])
    return np.frombuffer(raw, dtype='<f4').reshape(-1, 2).mean(axis=1)


def offset(x, y):
    """Find the normalized correlation peak for a template within a longer signal."""
    n = len(x)
    x = np.asarray(x, dtype=np.float64)
    x = x - x.mean()
    y = np.asarray(y, dtype=np.float64)
    total = np.r_[0., y.cumsum()]
    squared = np.r_[0., (y*y).cumsum()]
    spread = squared[n:] - squared[:-n] - (total[n:] - total[:-n])**2/n
    size = 1 << (len(y)-1).bit_length()
    # Only the full-overlap lags are used. No sample wraps in this interval.
    corr = np.fft.irfft(np.fft.rfft(y,size)*np.conj(np.fft.rfft(x,size)),size)[:len(spread)]
    norm = corr / np.sqrt(np.maximum(1e-20, (x*x).sum()*spread))
    best = int(np.argmax(norm))
    return best-pad, float(norm[best])


def measure(source, effects):
    reading = mono(root/'src/assets/audio/taohuayuan-lilihong.m4a')
    film = mono(source)
    fx = mono(effects)
    assert min(len(fx), len(film)) >= rate*248
    dry = film[:rate*248]-fx[:rate*248]
    rows = srt((root/'blender/lettering/reading.srt').read_text())
    assert len(rows)==40
    for name, samples in [('mix', film), ('mix minus effects', dry)]:
        scores = []
        for start, end, line in rows:
            a,b = start*rate//1000, end*rate//1000
            ref = reading[a:b]
            span = samples[a-pad:b+pad]
            assert len(span)==len(ref)+2*pad
            lag, score = offset(ref, span)
            scores.append((abs(lag), score, line))
        peak = max(k for k,_,_ in scores)
        lowest, line = min((v,s) for k,v,s in scores)
        print(name, len(scores), 'segments, max absolute delay', peak, 'samples at 48 kHz, minimum correlation', round(lowest,5), line)
        # Flag an offset of half a 24 fps frame or a poorly matching signal.
        assert peak < rate//48 and lowest > .8, 'Check the default audio track against the narration'


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('movie', type=Path)
    cli.add_argument('effects', type=Path)
    args = cli.parse_args()
    measure(args.movie, args.effects)

"""牛背短笛。为《桃花源记》单独合成的两句横笛声。

    python3 blender/foley/reed.py [path/to/reed.flac]

需要 NumPy 和 FFmpeg，可直接用 Blender 随附的 Python。无需音源、采样库、
外部脉冲响应或网络。输出为 48 kHz、单声道、16 位 FLAC，峰值 −5 dBFS。
24 fps 下将片头对准第 1859 帧。第一口气 D5 G5 A5 G5 E5 D5，
第二口气 D5 E5 G5 A5 G5 E5。第 2015 帧收气，尾音越过切点，落在水面上。
"""
from math import pi
from pathlib import Path
import subprocess
import sys

import numpy as np

RATE = 48000
FPS = 24
START = 1859
# Onsets follow the six finger positions in herdboy.py.
PHRASES = (
    ([(1871,74),(1883,79),(1894,81),(1911,79),(1923,76),(1937,74)],1948),
    ([(1970,74),(1978,76),(1985,79),(1992,81),(1999,79),(2008,76)],2015))
N = 8*RATE
T = np.arange(N)/RATE
TAU = 2*pi


def ramp(a, b):
    t = np.clip((T-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def pulse(at, width):
    return np.exp(-0.5*((T-at)/width)**2)


def shape_spectrum(x, fn):
    f = np.fft.rfftfreq(len(x), 1/RATE)
    return np.fft.irfft(fn(f)*np.fft.rfft(x), n=len(x))


def unit(x):
    return x/np.sqrt(np.mean(x*x))


def air(rng, centre, spread):
    white = rng.standard_normal(N)
    return unit(shape_spectrum(white,lambda f: np.exp(-.5*((f-centre)/spread)**2)))


def press(rng, width):
    """Unit RMS pressure variations. The bandwidth is in hertz."""
    return air(rng, 0, width)


def outdoors(x):
    # Very few distinct returns across the lane. Beyond the nearest walls
    # the high frequencies fade faster than the soft vowel of the pipe.
    rng = np.random.default_rng(2471)
    t = T[:int(1.52*RATE)]

    def tail(cut, seconds):
        diffuse = rng.standard_normal(len(t))
        filtered = shape_spectrum(diffuse,lambda f: 1/np.sqrt(1+(f/cut)**6))
        h = unit(filtered)*np.minimum(1,np.maximum(0,(t-.034)/.062))*np.exp(-6.9*t/seconds)
        return h/np.linalg.norm(h)

    h = .13*tail(1790,1.5)+.059*tail(3500,.86)
    for ms,gain in [(16.3,.078),(29.7,-.048),(44.1,.056),(58.6,.043),
                    (73.4,-.046),(94.7,.049),(118.1,-.027),(145.6,.023)]:
        h[round(ms*.001*RATE)] += gain
    blurred = shape_spectrum(h,lambda f: 1/np.sqrt(1+(f/3600)**4))
    size = 2*N
    return x+.94*np.fft.irfft(np.fft.rfft(x,size)*np.fft.rfft(blurred,size),size)[:N]


def fingering(rng, score,starts, end):
    first=starts[0]
    a,b,c,d,e=starts[1:]
    # Small lifts at the end of the note anticipate the next fingering.
    # Interpolate breath only within the phrase, so the two lengths can differ.
    times=[]; levels=[]
    for j,(start,stop) in enumerate(zip(starts,[*starts[1:],end])):
        for q,level in zip((0.,.32,.861),((.32,.78,.606),(.75,.83,.64),(.83,.92,.763),
                                      (.766,.81,.55),(.61,.791,.51),(.701,.489,.28))[j]):
            times.append(start+(stop-start)*q)
            levels.append(level)
    wind=np.interp(T,[*times,end],[*levels,.197])
    tremor = .029*press(rng,12)+.016*press(rng,41)+.009*press(rng,162)
    breath = ramp(first-.011,first+.048)*(1-ramp(end-.097,end+.029))
    gust = ramp(first-.053,first+.011)*(1-ramp(end-.036,end+.146))
    ripple = np.sin(TAU*(4.87*T+.091*np.sin(7.67*T)+.044*press(rng,.93)))
    depth=.241+.42*pulse(a-.07,.068)+.592*pulse(b+.184,.18)+.773*pulse(d+.078,.114)+.721*pulse(e+.107,.081)
    wind *= 1+tremor+.083*ripple*depth
    base = score[0][1]+np.zeros(N)
    move = np.zeros(N)
    fingers = np.zeros(N)
    # Each transition has its own duration and dip in pressure.
    fingerstep = zip(starts[1:], [.031,.016,.026,.017,.038], [.37,.87,.38,.54,.64])
    for (c,dt,drop),(_,note),(_,last) in zip(fingerstep,score[1:],score):
        step = note-last
        change = ramp(c-dt*.53,c+dt*.47)
        lean = ramp(c-dt*1.11,c+dt*.8)
        base += step*(.84*change+.16*lean)
        window = pulse(c-.001,dt*.42)
        wind *= 1-drop*window
        move += window
        fingers += pulse(c-.006,.008)+.31*pulse(c+.009,.004)

    # A soft tongue stroke on the third note and less distinct
    # articulations in the descending line.
    wind *= 1-.51*pulse(b-.026,.023)-.204*pulse(d-.064,.014)
    wind *= 1-.225*pulse(e-.041,.021)-.131*pulse(a-.026,.018)
    vent=.688*pulse(d+.135,.009)+.245*pulse(a-.093,.008)
    wind *= 1-.24*vent
    pressure = wind*breath

    # The edge tone approaches the first pitch from below. Pitch, level,
    # spectrum and jet turbulence share the same small fluctuations.
    cents = np.interp(T,starts, [-5,5,-5,-1,-2,8])
    cents += -148*pulse(first-.008,.027)+11*pulse(first+.062,.021)
    cents += 107*vent
    cents += 18*depth*ripple+4.7*press(rng,13)+1.28*press(rng,82)
    cents -= 93*ramp(end-.099,end+.019)
    cents+=18*pulse(a+.02,.016)-35*pulse(b+.01,.017)
    cents+=22*pulse(c+.015,.022)-17*pulse(d-.01,.013)+14*pulse(e+.016,.03)
    # Match the existing interlude’s sustained A (about 444 Hz).
    hz = 444*2**((base-69+cents*.01)/12)
    return hz, pressure, wind, breath, gust, move, fingers, vent


def pipe(rng, hz, pressure, wind, breath, gust, move):
    # Keep phase across all six notes, including the short portamenti.
    phi = TAU*np.cumsum(hz)/RATE
    jet = .037*press(rng,233)+.019*press(rng,864)
    jet *= 1+.84*move+.82*(1-breath)

    # Oscillating air sheet striking a narrow edge. The stream slides
    # to one side of the edge as the player increases pressure. Saturation
    # produces upper modes without a fixed set of partial amplitudes.
    angle = phi+jet+.027*press(rng,49)
    asymmetry = .19+.16*pressure+.053*press(rng,11)
    tilt = .17*np.sin(7.8*T)+.083*press(rng,9)+.069*press(rng,60)
    y = pressure*(2.23*np.sin(angle)+asymmetry+.18*np.sin(2*angle+.88+tilt))
    y += gust*.227*press(rng,2250)
    edge = np.tanh(y)

    # The membrane responds more strongly to higher breath pressure.
    # The two broad bands keep its buzz away from the fundamental.
    tap = edge+(.162+.2*tilt)*pressure*np.sin(2*angle+.77+tilt)
    membrane = np.tanh(2.37*tap+.41*pressure*np.sin(3*angle+.89))
    membrane *= .69+.31*np.sin(2*angle-.46+tilt)+.184*press(rng,696)
    membrane = shape_spectrum(membrane,lambda f:
        .82*np.exp(-.5*((f-2860)/674)**2)+.72*np.exp(-.5*((f-4310)/768)**2))
    tap += pressure*(.38+.31*pressure+.46*tilt)*membrane
    tap += pressure**2*(.065*np.sin(3*angle+.17)+.056*np.sin(4*angle-.74))
    air_hiss = air(rng,2160,1300)+.62*air(rng,3780,1520)
    tap += gust*(.058+.047*wind+.061*move)*air_hiss
    tap = shape_spectrum(tap,lambda f:f**4/np.sqrt(f**8+361.**8))

    # Follow the moving tone holes with a damped, fractional round-trip
    # delay. Successive returns build an airy resonance around each mode.
    back = np.maximum(0,np.arange(N)-RATE/hz)
    whole = np.floor(back).astype(int)
    frac = back-whole
    source = .154*tap
    voice = source.copy()
    for _ in range(18):
        voice = source+.846*(voice[whole]*(1-frac)+voice[whole+1]*frac)
    return voice*(.42+.63*pressure), phi, angle


def flute(rng,score,end):
    starts = [(f-START)/FPS for f, _ in score]
    first = starts[0]
    hz, pressure, wind, breath, gust, move, fingers, vent = fingering(rng, score, starts, (end-START)/FPS)
    voice, phi, angle = pipe(rng, hz, pressure, wind, breath, gust, move)

    # The free part of the jet starts before the pipe speaks.
    edges = gust*(.016+.023*wind+.041*move+.043*pulse(first,.021))
    noise = .68*air(rng,1025,625)+.59*air(rng,3460,1270)+.28*air(rng,6160,1140)

    # The breath also excites adjacent modes. Pressure, hand movement
    # and bore length determine their width and strength.
    haze = .55*press(rng,139)*np.sin(angle+1.94)
    haze += .46*press(rng,192)*np.sin(2*angle+.61)
    haze += .32*press(rng,315)*np.sin(3*angle+1.13)
    voice += (.111+.069*move)*gust*haze

    # A breathy entrance on the third note and a softer one on the last.
    tongue = pulse(first+.012,.024)+.74*pulse(starts[2]+.014,.016)+.42*pulse(starts[5]+.012,.018)
    jet_break = .37*air(rng,1190,318)+.69*air(rng,1830,740)+.55*air(rng,3040,1130)
    voice += .084*jet_break*(tongue+.36*vent)
    voice += edges*noise*(1+.292*np.sin(phi-.98))
    voice += .027*fingers*(air(rng,740,243)+.45*air(rng,1930,323))

    inhale = ramp(first-.464,first-.289)*(1-ramp(first-.215,first-.065))*(1+.136*press(rng,18))
    voice += .02*inhale*(.74*air(rng,651,268)+.51*air(rng,1600,660)+.41*air(rng,3950,1490))
    voice *= 1-.095*pulse(starts[3]+.067,.162)
    voice = shape_spectrum(voice,lambda f:f**2/np.sqrt(f**4+188.**4)/np.sqrt(1+(f/5790)**4))
    return voice


def write(path):
    rng=np.random.default_rng(4763)
    x=sum(gain*flute(rng,*phrase) for gain,phrase in zip((.81,1.),PHRASES))
    x=outdoors(x)*ramp(0,.042)*(1-ramp(7.43,8.))
    x *= 10**(-5/20)/np.max(np.abs(x))
    if x.shape != (N,) or not np.isfinite(x).all():
        raise ValueError("笛声长度或采样异常")
    # Triangular dither at the final quantization. Keep the cut edges silent.
    rng = np.random.default_rng(261)
    tpdf = (rng.random(N)-rng.random(N))*ramp(0,.028)*(1-ramp(7.43,8.))
    samples = np.rint(x*32768+tpdf).astype('<i2')
    subprocess.run([
        'ffmpeg', '-y', '-nostdin', '-v', 'error', '-f', 's16le', '-ar', str(RATE),
        '-ac', '1', '-i', '-', '-c:a', 'flac', '-compression_level', '8',
        '-metadata', 'title=桃花源记 · 田间短笛',
        '-metadata', 'comment=Original procedural synthesis, 24 fps, frames 1859-2050',
        '-f', 'flac', str(path)
    ], input=samples.tobytes(), check=True)


if __name__ == '__main__':
    write(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_suffix('.flac'))

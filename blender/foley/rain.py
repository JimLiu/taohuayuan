"""桃花源记 · 听雨  |  48 kHz stereo, 5952 frames at 24 fps.

python3 blender/foley/rain.py <mix.mjs output directory> <new directory>

Requires NumPy and FFmpeg. Blender's own Python works. Read the lossless dry
effects stem, never the AAC master. Keep the original reading at unity gain
and provide a separate effects stem for the Blender timeline. The rain,
individual drops, roofs and room responses are synthesised locally. Recorded
water and birds are excerpts of the existing CC0 sounds listed in SOURCES.md.
Outputs are effects.flac (effects only), ambient.m4a (effects + original
reading), and rain-cues.json (weather envelopes and spot drop timings).
The 84.00–132.12 second section is preserved sample for sample in effects.flac.
"""
import argparse
from functools import lru_cache
import json
from math import exp, pi, sqrt, tau
from pathlib import Path
import subprocess

import numpy as np

HERE = Path(__file__).resolve().parent
READING = HERE.parents[1] / 'src/assets/audio/taohuayuan-lilihong.m4a'
HZ = 48_000
SECONDS = 248
LENGTH = SECONDS * HZ
SEED = 105209


# Weather and perspective, in seconds from frame 1. The first two buses
# are the distant rain and the focused drops. The roof has its own duller
# resonances and narrower image. The last two columns pull the original
# field recording back and soften it in shelter without changing the voice.
#              distant  close  tile  cavern   dry dB  shield
SCORE = [
    (0.,       .00, .00, .00, .00,  -2.0, .00),
    (.84,      .41, .49, .00, .00,  -2.0, .00),
    (5.76,     .49, .54, .00, .00,  -2.0, .00),
    (9.78,     .36, .31, .00, .00,   -.8, .00),  # first fish
    (11.18,    .39, .38, .00, .00,  -1.0, .00),
    (15.41,    .44, .58, .00, .00,  -2.3, .00),
    (19.25,    .38, .42, .00, .00,  -2.8, .00),
    (22.80,    .34, .42, .00, .00,  -3.6, .00),
    (23.53,    .23, .19, .00, .00,  -4.3, .00),  # petal
    (25.40,    .36, .52, .00, .00,  -3.1, .00),
    (30.85,    .50, .61, .00, .00,  -3.6, .00),
    (32.64,    .37, .43, .00, .00,  -3.7, .00),
    (35.36,    .42, .54, .00, .00,  -3.3, .00),
    (38.77,    .55, .64, .00, .00,  -2.0, .00),
    (39.83,    .94, .96, .00, .00,  -4.1, .00),
    (44.33,    .85, .86, .00, .00,  -4.0, .00),
    (46.52,   1.05,1.10, .00, .00,  -3.1, .00),
    (50.85,    .96, .89, .00, .00,  -3.0, .00),
    (52.44,    .98,1.02, .00, .00,  -2.6, .00),
    (53.46,    .63, .32, .00, .20,  -2.4, .27),
    (55.42,    .27, .13, .00, .47,  -2.4, .50),
    (56.92,    .06, .00, .00, .72,  -1.5, .23),
    (59.25,    .00, .00, .00, .64,  -1.8, .00),
    (62.83,    .00, .00, .00, .59,  -1.7, .00),
    (64.58,    .00, .00, .00, .57,  -3.2, .46),
    (65.55,    .04, .00, .00, .39,  -2.3, .34),
    (66.25,    .22, .17, .00, .08,  -1.6, .07),
    (67.80,    .40, .39, .00, .00,  -1.5, .00),
    (70.54,    .29, .35, .00, .00,  -1.1, .00),
    (74.12,    .09, .12, .00, .00,   -.7, .00),
    (76.,      .00, .00, .00, .00,    0., .00),
    (132.12,   .00, .00, .00, .00,    0., .00),
    (132.76,   .00, .00, .05, .00,  -1.2, .37),
    (138.63,   .00, .00, .03, .00,  -1.4, .43),
    (147.87,   .00, .00, .04, .00,  -1.6, .38),
    (148.62,   .02, .00, .00, .00,   -.3, .00),
    (151.86,   .08, .00, .00, .00,    0., .00),
    (154.52,   .17, .01, .00, .00,   -.5, .00),
    (156.84,   .35, .06, .00, .00,   -.7, .00),
    (157.37,   .10, .02, .56, .00,  -1.7, .46),
    (161.35,   .13, .03, .53, .00,  -1.8, .45),
    (165.45,   .10, .02, .66, .00,  -1.8, .43),
    (170.52,   .09, .01, .52, .00,  -1.6, .49),
    (173.63,   .10, .02, .43, .00,  -1.8, .48),
    (175.13,   .12, .04, .52, .00,   -.6, .29),
    (175.67,   .43, .52, .08, .00,   -.4, .00),
    (178.02,   .39, .49, .06, .00,   -.6, .00),
    (178.42,   .09, .01, .58, .00,  -2.4, .48),
    (180.05,   .10, .02, .56, .00,   -.9, .31),
    (180.56,   .27, .29, .02, .00,    0., .00),  # cricket
    (182.19,   .27, .31, .00, .00,    0., .00),
    (182.66,   .00, .00, .00, .00,    0., .00),
    (191.85,   .00, .00, .00, .00,    0., .00),
    (193.38,   .00, .00, .00, .48,  -2.0, .37),
    (194.52,   .00, .00, .00, .64,  -4.5, .66),
    (196.26,   .00, .00, .00, .68,  -3.4, .56),
    (198.71,   .04, .00, .00, .31,   -.9, .17),
    (200.19,   .14, .11, .00, .00,   -.8, .00),
    (201.39,   .43, .48, .00, .00,  -1.4, .00),
    (204.82,   .49, .56, .00, .00,  -1.5, .00),
    (205.32,   .34, .29, .00, .00,  -2.8, .00),
    (207.04,   .39, .33, .00, .00,  -2.7, .00),
    (207.45,   .11, .01, .71, .00,  -2.7, .60),
    (211.81,   .14, .03, .88, .00,  -2.4, .53),
    (212.39,  1.10,1.16, .00, .00,  -4.8, .00),
    (214.83,   .87, .81, .00, .00,  -4.7, .00),
    (215.13,   .78, .76, .00, .00,  -4.2, .00),
    (216.87,  1.01, .98, .00, .00,  -3.8, .00),
    (219.63,   .93, .96, .00, .00,  -3.7, .00),
    (222.87,  1.14,1.17, .00, .00,  -4.5, .00),
    (224.18,  1.02,1.08, .00, .00,  -4.3, .00),
    (224.83,   .18, .02, .94, .00,  -3.1, .56),
    (228.34,   .11, .01, .75, .00,  -2.7, .61),
    (232.42,   .12, .03, .86, .00,  -2.1, .54),
    (235.58,   .10, .02, .72, .00,  -2.0, .63),
    (238.63,   .13, .05, .96, .00,  -2.2, .54),
    (239.16,  1.12,1.14, .00, .00,  -4.0, .00),
    (241.,     .90, .90, .00, .00,  -3.3, .00),
    (242.42,   .23, .18, .00, .00,  -2.1, .00),
    (243.25,   .00, .00, .00, .00,  -1.7, .00),
    (244.40,   .00, .00, .00, .00,  -3.8, .00),
    (246.62,   .00, .00, .00, .00,  -4.8, .00),
    (248.,     .00, .00, .00, .00,    0., .00),
]


def gain(db):
    return 10.**(db*.05)


def at(t):
    return round(t*HZ)


def unit(x):
    return x/np.sqrt(np.mean(x*x)+1e-20)


def fade(x):
    v = np.clip(x,0.,1.)
    return v*v*(3.-2.*v)


def curve(t, points):
    x,y = np.array(points).T
    j = np.clip(np.searchsorted(x,t),1,len(x)-1)
    return y[j-1] + (y[j]-y[j-1])*fade((t-x[j-1])/(x[j]-x[j-1]))


def band(shape, size):
    """Return a smooth spectral envelope, in dB per octave interval."""
    f = np.fft.rfftfreq(size,1/HZ)
    freq,db = np.array(shape).T
    return gain(np.interp(np.log1p(f),np.log1p(freq),db))


def decode(f):
    cmd=['ffmpeg','-v','error','-nostdin','-i',str(f),'-vn','-ac','2',
         '-ar',str(HZ),'-f','f32le','-']
    return np.frombuffer(subprocess.check_output(cmd),'<f4').reshape(-1,2)


@lru_cache(maxsize=8)
def mono(name):
    return decode(HERE / (name+'.flac')).mean(axis=1)


# Diffuse spectra measured relative to each band's own RMS. Wind shifts
# the local shower by a fraction of a second between the two sides.
SHAPES = (
    ((0,-90),(56,-39),(133,-11),(340,-1),(720,1),(1450,-1),(2900,-6),
     (4790,-5),(6500,-6),(8800,-9),(10900,-14),(15000,-30),(21800,-72)),
    ((0,-90),(76,-28),(166,-8),(304,0),(453,-1),(641,-5),(878,-3),(1330,-7),
     (2500,-13),(4100,-17),(6500,-23),(11900,-40),(18800,-72)),
    ((0,-90),(44,-33),(95,-9),(149,0),(266,-3),(417,-4),(794,-12),
     (1713,-19),(3720,-29),(12600,-68)),
)


def diffuse(rng, kind, width):
    """Generate a second of a never-repeated, continuous stereo field.
    Two shifted cosine windows sum in power. Share the low end between ears.
    """
    n = 2*HZ
    edge = np.sin(pi*(np.arange(n)+.5)/n)[:,None]
    weight = band(SHAPES[kind],n)[:,None]
    share = (1.-width) + (width*.71)/(1+(np.fft.rfftfreq(n,1/HZ)/450.)**2)
    matrix = np.column_stack((np.sqrt(1.+share),np.sqrt(1.-share)))
    prev = None
    while True:
        noise = np.fft.rfft(rng.standard_normal((n,2)),axis=0)
        ms = np.fft.irfft(noise*matrix*weight,n,axis=0)
        y = unit(np.column_stack((ms[:,0]+ms[:,1],ms[:,0]-ms[:,1])))*edge
        if prev is not None:
            yield prev+y[:HZ]
        prev = y[HZ:]


def wind(t):
    return 1. + .092*np.sin(1.443*t+.83*np.sin(1.13*t)) + .051*np.cos(3.91*t+.23)


def press(rng, material, large):
    """One drop. The strike makes a little broadband splash. A leaf, stone,
    or tile rings briefly. A trapped water bubble chirps up just after impact.
    """
    low, high, decay, offset, body = {
        'leaf': (940, 2810, .0032, .0003, .27),
        'pool': (1380, 5350, .0047, .0023, .34),
        'roof': (496, 1460, .0044, .0001, .49),
        'stone':(790, 2410, .0028, .0002, .23),
    }[material]
    rate = rng.uniform(.76,1.18)*(.80 if large else 1.)
    start = offset*rng.uniform(.72,1.8)
    duration = decay*rng.uniform(.62,1.28)/rate
    n = at(max(.018,6*duration+start))
    t = np.arange(n)/HZ
    noise = rng.standard_normal(n)
    f = np.fft.rfftfreq(n,1/HZ)
    fc = rng.uniform(4670,10100)*rate
    if material=='roof':
        fc *= .35
    profile = 1./np.sqrt(1.+(f/fc)**5)
    profile *= f/np.hypot(f,528*rate)
    splash = unit(np.fft.irfft(np.fft.rfft(noise)*profile,n=n))
    hiss = splash*np.exp(-t/(duration*rng.uniform(.55,1.28)))
    s = np.maximum(0.,t-start)
    freq = rng.uniform(low,high)*rate
    if material=='pool':
        phase = tau*freq*(s+.104*s*s/(s+.005))
        ring = np.sin(phase)*np.exp(-s/(duration*1.20))
        body *= rng.uniform(.36,1.8)
    else:
        ring = np.sin(tau*freq*s)*np.exp(-s/duration)
        ring += .59*np.sin((tau*rng.uniform(1.25,2.39)*freq)*s)*np.exp(-s/(duration*.62))
    front = fade(t/rng.uniform(.00024,.00064))
    x = (hiss+body*ring)*front*fade((n/HZ-t)/.003)
    return np.asarray(x/np.max(np.abs(x)),dtype='f')


def place(dst, t, audio, level, pan, delay=0):
    """Level in peak dBFS, pan -1..1. Use only small interaural delays."""
    n = len(audio)
    start = at(t)
    for k,s in enumerate((-1,1)):
        i = start + round(delay*(1.-s*pan)*.5)
        count = min(n,len(dst)-i)
        a = max(0,-i)
        if a<count:
            dst[i+a:i+count,k] += audio[a:count]*(gain(level)*sqrt(1.+s*pan))


def shower(weather):
    """All rain buses share the weather score. Set levels before the bird
    calls, close drips and the final very gentle narration duck."""
    rng = np.random.default_rng(SEED)
    dst = np.zeros((LENGTH,2),dtype='f')
    air = diffuse(rng,0,.92)
    room = diffuse(rng,1,.72)
    passage = diffuse(rng,2,.47)
    x = np.arange(HZ)/HZ
    for sec in range(SECONDS):
        section = slice(sec*HZ,(sec+1)*HZ)
        out = dst[section]
        w = weather[sec*100:sec*100+101]
        for chan, source, level in ((0,air,-39.3),(2,room,-42.8),(3,passage,-47.7)):
            if np.max(w[:,chan])<.00001:
                continue
            v = np.interp(x*100,np.arange(101),w[:,chan])
            env = np.column_stack((wind(sec+x),wind(sec+x+.31)))
            out += gain(level)*v[:,None]*env*next(source)

    for kind in ('leaf','pool','roof'):
        bank = [[press(rng,kind,big) for _ in range(160)] for big in (False,True)]
        column = 2 if kind=='roof' else 1
        # Poisson arrivals for a dense middle distance and scattered foreground
        # hits. Arrivals and strength both thin out during the last few seconds.
        for near in (0,1):
            rate, peak = ((183,-30.6),(5.9,-24.2))[near]
            if kind=='roof':
                rate *= .72
                peak -= 8.8
            if kind=='pool':
                rate *= .68
                peak -= 3.2
            times = rng.uniform(0,SECONDS,round(rate*SECONDS*1.45))
            intensity = weather[np.minimum(len(weather)-1,(times*100).astype(int)),column]
            intensity *= wind(times)
            if kind=='pool':
                intensity *= np.where((times>=65.)&(times<200.),.37,1.)
            active = intensity > 1.45*rng.random(len(times))
            drops = bank[near]
            for t,v in zip(times[active],intensity[active]):
                s = drops[rng.integers(len(drops))]
                a = peak - rng.uniform(.1,10.6) + 10.*np.log10(v)
                pan = rng.uniform(-.90,.90)
                place(dst,t,s,a,pan,23*near)
    return dst


@lru_cache(maxsize=3)
def room_response(name):
    """Short reflections from rafters, or the slower, irregular decay of
    the limestone passage. Shallow water gets only a single bank return.
    """
    rng = np.random.default_rng(SEED + ('stone','room','water').index(name))
    if name=='stone':
        times = (.0175,.0284,.0421,.0738,.1043,.1312)
        gain_early,tail,rt,cut = .34,.78,1.51,4840
    elif name=='room':
        times = (.0079,.0132,.0246,.0373)
        gain_early,tail,rt,cut = .19,.29,.42,2550
    else:
        times = (.054,.097)
        gain_early,tail,rt,cut = .108,.16,.52,4460
    n = at(rt*1.05)
    t = np.arange(n)/HZ
    f = np.fft.rfftfreq(n,1/HZ)
    out = []
    for side in (-1,1):
        ir = np.zeros(n)
        for i,delay in enumerate(times):
            amp = (.89+side*.20*(-1)**i)*gain_early*.81**i
            ir[at(delay+rng.uniform(-.0011,.0011))] = amp*(-1)**i
        wash = rng.standard_normal(n)*np.exp(-6.91*t/rt)*fade((t-.019)/.039)
        ir += tail*wash/np.sqrt(np.sum(wash**2))
        shape = f/np.hypot(160.,f)/np.sqrt(1.+(f/cut)**3)
        out.append(np.fft.irfft(np.fft.rfft(ir)*shape,n=n)*fade(t/.003)*fade((rt-t)/.06))
    return np.array(out)


def wet(dst, t, sound, peak, pan, room):
    wave = sound/np.max(np.abs(sound))
    place(dst,t,wave,peak,pan,25)
    ir = room_response(room)
    size = 1 << (len(wave)+ir.shape[1]-1).bit_length()
    echo = np.fft.irfft(np.fft.rfft(ir,size)*np.fft.rfft(wave,size),n=size)
    a = at(t)
    n = min(len(dst)-a,len(wave)+ir.shape[1])
    dst[a:a+n] += echo[:,:n].T*gain(peak)


def excerpt(name, offset, time, rate=1., attack=.004, tail=.021):
    source = mono(name)
    idx = at(offset)+np.arange(at(time))*rate
    v = np.interp(idx,np.arange(len(source)),source,left=0.,right=0.)
    t = np.arange(len(v))/HZ
    return v * fade(t/attack) * fade((time-t)/tail)


def detail(rng, surface, rate):
    """A close impact and a much quieter scatter of beads. Rate follows
    the implied diameter. Vary resonance and landing point independently.
    """
    result = np.zeros(at(.29))
    s = press(rng,surface,True)
    result[:len(s)] += s*(.52 if surface in ('stone','pool') else .86)
    if surface in ('stone','pool'):
        # Cropped from a real bubble. Accentuate the ripple, not the entire
        # splash. Larger ones retain the lower-pitched end of the recording.
        bubble = excerpt('drop',rng.uniform(.122,.138),.177,rate,.002,.058)
        i = at(rng.uniform(.002,.012))
        result[i:i+len(bubble)] += bubble*rng.uniform(3.7,5.6)
    for _ in range(rng.integers(2,7)):
        i = at(rng.uniform(.002,.061)**1.2)
        q = press(rng,surface,False)
        result[i:i+len(q)] += q*rng.uniform(.085,.29)*exp(-i/at(.026))
    if surface in ('stone','pool'):
        # A thin air pocket briefly trapped beneath the surface resonates,
        # its frequency rising a little as the moving water closes over it.
        dt = np.arange(at(.087))/HZ
        v = np.maximum(0.,dt-(.0105 if surface=='stone' else .014)/rate)
        hz = 1100*rate if surface=='stone' else 844*rate
        duration = .0068/rate
        ring = np.sin(tau*hz*v*(1.+.186*v/(.006+v)))
        y = ring*fade(v/.0021)*np.exp(-v/duration)
        result[:len(y)] += (.43 if surface=='stone' else .86)*np.max(np.abs(result))*y
    # Air loss and the softening of a strike on an already wet surface.
    f = np.fft.rfftfreq(len(result),1/HZ)
    cutoff = 6500. if surface=='leaf' else 4950.
    result = np.fft.irfft(np.fft.rfft(result)/np.sqrt(1.+(f/cutoff)**6),n=len(result))
    return result*fade(np.arange(len(result))/13.)*fade(np.arange(len(result))[::-1]/19.)


# Focus cues. Use space in the recitation for the nearest voices of the
# water. Most eave runs fall to the side of the frame, away from the voice.
#      time    material    peak dB pan pitch  acoustic space
DROPS = (
    (  1.44,  'pool',      -26.3, -.31, 1.34, 'water'),
    (  3.23,  'leaf',      -25.1,  .55, 1.22, 'water'),
    ( 12.03,  'leaf',      -26.4, -.47,  .97, 'water'),
    ( 17.19,  'pool',      -25.0,  .41, 1.17, 'water'),
    ( 23.53,  'pool',      -18.8, -.16, 1.43, 'water'),
    ( 26.21,  'leaf',      -24.4,  .63, 1.08, 'water'),
    ( 31.08,  'leaf',      -24.6, -.43, 1.08, 'water'),
    ( 35.20,  'pool',      -24.1,  .42, 1.14, 'water'),
    ( 39.66,  'leaf',      -22.7, -.42, 1.21, 'water'),
    ( 46.02,  'pool',      -22.7,  .69, 1.25, 'water'),
    ( 52.29,  'stone',     -21.6,  .26, 1.12, 'stone'),
    ( 55.97,  'stone',     -24.7, -.51, 1.31, 'stone'),
    ( 57.31,  'pool',      -20.4, -.31,  .76, 'stone'),
    ( 59.93,  'stone',     -24.0,  .58, 1.26, 'stone'),
    ( 61.78,  'pool',      -22.4,  .23,  .90, 'stone'),
    ( 64.40,  'stone',     -21.6, -.43,  .97, 'stone'),
    ( 64.59,  'pool',      -27.7, -.45, 1.32, 'stone'),
    ( 65.43,  'stone',     -26.5,  .39, 1.48, 'stone'),
    ( 70.41,  'leaf',      -24.7,  .44, 1.19, 'water'),
    ( 73.02,  'pool',      -23.5, -.51, 1.18, 'water'),
    ( 75.34,  'leaf',      -25.6,  .53, 1.24, 'water'),
    (132.89,  'stone',     -26.1, -.43, 1.23, 'room'),
    (136.99,  'roof',      -27.4, -.41, 1.22, 'room'),
    (141.64,  'stone',     -25.6,  .48, 1.32, 'room'),
    (146.65,  'stone',     -26.6,  .51, 1.04, 'room'),
    (157.45,  'stone',     -22.6, -.52, 1.08, 'room'),
    (160.90,  'pool',      -24.1, -.49,  .89, 'room'),
    (165.66,  'stone',     -21.2,  .43, 1.21, 'room'),
    (169.05,  'roof',      -25.3,  .32, 1.19, 'room'),
    (173.82,  'stone',     -22.9,  .36,  .98, 'room'),
    (175.71,  'pool',      -21.7, -.46, 1.04, 'water'),
    (180.42,  'leaf',      -26.7,  .42, 1.11, 'water'),
    (183.71,  'stone',     -25.7, -.39, 1.26, 'room'),
    (184.65,  'pool',      -24.4, -.47,  .95, 'water'),
    (192.44,  'stone',     -24.5, -.42, 1.18, 'stone'),
    (194.93,  'pool',      -19.4,  .38,  .83, 'stone'),
    (196.76,  'stone',     -22.3,  .43, 1.02, 'stone'),
    (198.37,  'pool',      -26.0, -.46, 1.25, 'stone'),
    (203.24,  'pool',      -23.4,  .16, 1.27, 'water'),
    (205.24,  'stone',     -21.1, -.19, 1.11, 'water'),
    (205.84,  'stone',     -23.3, -.16, 1.46, 'water'),
    (206.72,  'pool',      -20.3,  .13, 1.02, 'water'),
    (207.65,  'stone',     -23.7,  .42,  .98, 'room'),
    (212.23,  'leaf',      -21.8, -.49, 1.22, 'water'),
    (215.05,  'stone',     -18.8, -.17,  .90, 'water'),
    (217.82,  'pool',      -22.6,  .42, 1.22, 'water'),
    (222.73,  'leaf',      -21.7, -.47, 1.43, 'water'),
    (225.05,  'stone',     -22.9, -.56, 1.11, 'room'),
    (230.44,  'stone',     -24.5, -.52,  .84, 'room'),
    (234.31,  'roof',      -24.4,  .45, 1.19, 'room'),
    (237.99,  'stone',     -22.7,  .51, 1.02, 'room'),
    (241.07,  'pool',      -22.2, -.41, 1.23, 'water'),
    (244.71,  'pool',      -21.9, -.15, 1.45, 'water'),
)


def foreground(dst):
    rng = np.random.default_rng(SEED+83)
    for t,surface,db,pan,rate,room in DROPS:
        sound = detail(rng,surface,rate)
        if t in (23.53,205.24,215.05,244.71):
            # Align the main transient, allowing for the small splash onset.
            t -= np.argmax(abs(sound))/HZ
        wet(dst,t,sound,db,pan,room)
    for a,b,p in ((157.34,165.4,-.54),(165.4,175.1,.35),(178.28,180.21,-.51),
                  (207.35,211.88,.44),(224.65,231.7,-.57),(231.7,238.66,.50)):
        # Streams along a single tile split into small irregular runs.
        t = a
        while t<b:
            t += rng.uniform(.49,1.97)
            for j in range(int(rng.integers(1,4))):
                if t>=b or any(abs(u[0]-t)<.17 for u in DROPS):
                    break
                kind = 'stone' if rng.random()<.37 else 'roof'
                s = detail(rng,kind,rng.uniform(1.08,1.6))
                wet(dst,t,s,rng.uniform(-31.8,-25.2)-1.26*j,p+rng.uniform(-.08,.08),'room')
                t += rng.uniform(.073,.233)

    # A wet contact at the marker stone, followed by the stronger response
    # at the match cut. The second one has more surface spray.
    for t,clip,offset,len_s,level,rate,pan in (
        (205.77,'oar',.145,.18,-26.2,.81,-.08),
        (215.05,'plop',.086,.27,-22.6,1.23,-.12),
        (215.11,'splash',.23,.30,-28.2,1.17,.17)):
        q = excerpt(clip,offset,len_s,rate,.008,.092)
        wet(dst,t,q,level,pan,'water')

    # Return the birds gradually in the distance after the first shower,
    # again at dawn, then let the last short reply die behind the petals.
    for t,offset,len_s,rate,pan,level in (
        (72.75,.30,2.96,.879,-.47,-29.),
        (76.19,3.72,3.10,1.04,.32,-26.1),
        (80.83,1.29,2.10,.96,-.26,-29.7),
        (183.47,3.13,2.24,.936,.51,-28.5),
        (243.72,.23,2.89,.892,.39,-27.4)):
        q = excerpt('birds',offset,len_s,rate,.46,.68)
        wet(dst,t,q,level,pan,'water')


def output(name, samples):
    fmt = (['-c:a','flac','-sample_fmt','s32','-compression_level','6']
           if name.suffix=='.flac' else ['-c:a','aac','-b:a','224k','-movflags','+faststart'])
    peak = np.max(np.abs(samples))
    if not np.isfinite(peak) or peak>=.98:
        raise ValueError(f'Invalid peak for {name.name} ({peak})')
    print(f'{name.name}   {len(samples)/HZ:.3f} s   {20*np.log10(peak):.2f} dBFS',flush=True)
    cmd = ['ffmpeg','-v','error','-nostdin','-y','-f','f32le','-ar',str(HZ),
           '-ac','2','-i','-',*fmt,str(name)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
        process.stdin.write(memoryview(samples).cast('B'))
        process.stdin.close()
        if process.wait():
            raise RuntimeError('FFmpeg failed to write '+name.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mix',type=Path,help='directory with effects.flac from mix.mjs')
    parser.add_argument('out',type=Path,help='a separate output directory')
    args = parser.parse_args()
    if args.mix.resolve()==args.out.resolve():
        parser.error('Choose a different output folder to keep the dry mix intact.')
    args.out.mkdir(parents=True,exist_ok=True)
    dry = decode(args.mix/'effects.flac')
    if dry.shape!=(LENGTH,2):
        parser.error('The lossless effects stem must be exactly 248 seconds.')
    clock = np.arange(SECONDS*100+1)/100.
    score = np.array(SCORE)
    weather = np.column_stack([curve(clock,score[:,[0,k]]) for k in range(1,7)])
    rain = shower(weather)
    foreground(rain)
    voice = decode(READING)
    if abs(len(voice)-LENGTH)>.08*HZ:
        parser.error('Unexpected duration for the original reading.')
    # A broad, shallow dip around spoken phrases. Use the reading only to
    # derive a control signal. Never compress it or change its timing.
    rms = np.zeros_like(clock)
    step = HZ//100
    size = min(len(clock),len(voice)//step)
    rms[:size] = np.mean(voice[:size*step].reshape(size,-1)**2,axis=1)
    window = np.hanning(51)
    power = np.convolve(rms,window/window.sum(),'same')
    duck = gain(-1.58*fade((10*np.log10(power+1e-12)+32.)/8.))
    # Offline zero-phase low pass for the outside world as heard through
    # the wooden walls. No filtering or delay on dry sunshine or vocals.
    shape = np.hanning(23)
    kernel = shape/shape.sum()
    x = np.arange(HZ)/HZ*100.
    for sec in range(SECONDS):
        lo = sec*HZ
        hi = lo+HZ
        grid = slice(sec*100,sec*100+101)
        def control(values):
            return np.interp(x,np.arange(101),values[grid])[:,None]
        rain[lo:hi] *= control(duck)
        attenuation = gain(control(weather[:,4]))
        strength = control(weather[:,5])
        if np.any(strength):
            for c in range(2):
                wave = dry[max(0,lo-11):hi+11,c]
                if lo==0 or hi==LENGTH:
                    wave = np.pad(wave,(11 if lo==0 else 0,11 if hi==LENGTH else 0))
                dull = np.convolve(wave,kernel,'valid')
                dry_part = dry[lo:hi,c]
                # This stage does not write to dry. Preserve unaltered
                # samples on both sides of each second for convolution.
                rain[lo:hi,c] += (dull-dry_part)*strength[:,0]*attenuation[:,0]
        rain[lo:hi] += dry[lo:hi]*attenuation
    if not np.array_equal(rain[at(84):at(132.12)],dry[at(84):at(132.12)]):
        raise ValueError('A rain cue is leaking into the clear-sky sequence.')
    output(args.out/'effects.flac',rain)
    count = min(len(voice),LENGTH)
    rain[:count] += voice[:count]
    output(args.out/'ambient.m4a',rain)
    cues = {'seconds':SECONDS,'rate':HZ,'seed':SEED,
            'weather':['at','distant','close','tile','cavern','dryDb','shield'],
            'envelopes':SCORE,'drops':['at','material','peakDb','pan','pitch','room'],
            'accents':DROPS}
    (args.out/'rain-cues.json').write_text(json.dumps(cues,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    main()

"""柳汀四时 · Sound for the 38-second continuous orbit.

    blender -b --factory-startup --python-exit-code 1 \
        --python blender/seasons/sound.py -- /tmp/thy2/season.flac

Read motion curves directly from the shot's Python modules. This does not build
a scene, render, or access the network. Needs FFmpeg and the local CC0 excerpts
documented in ../foley/SOURCES.md. 48 kHz, stereo, 24-bit, intended for looping.
"""
from functools import lru_cache
import json
from math import cos, pi, sin, sqrt, tanh, tau
from pathlib import Path
from random import Random
from shutil import which
import subprocess
import sys

import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from seasons import lens, visitors, weather

RATE=48000
YEAR=weather.DURATION
N=YEAR*RATE
FOLEY=ROOT/'foley'
FFMPEG=which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
SPAWN=['-v','error','-nostdin']
PCM=['-f','f32le','-ar',str(RATE),'-ac','2']
# Named surfaces in the model. Coordinates remain fixed while the lens turns.
ELM=(-28.97,98.154,4.39)
STAIR=(-22.12,95.95,-.13)
EAVE=(-23.41,96.32,3.34)
SHOAL=(-28.86,98.32,-.13)


def frames(seconds):
    return int(round(seconds*RATE))


def waveform(duration):
    return np.arange(frames(duration),dtype=np.float32)/RATE


def level(db):
    return 10.**(db*.05)


def measured(x):
    return 20*np.log10(np.maximum(1.e-14,x))


def rms(x):
    return np.sqrt(np.mean(x*x,dtype=np.float64))


def norm(x):
    return x/max(1.e-9,float(rms(x)))


def soften(x):
    v=np.clip(x,0.,1.)
    return v*v*(3.-2.*v)


def band(x,lo,hi,power=3):
    """Soft-edged, zero-phase spectra. Input is cyclic or windowed afterwards."""
    bins=np.fft.rfftfreq(len(x),1./RATE)
    if power<=4:
        bins=bins.astype('f')
    w=1./np.sqrt((1.+(bins/hi)**(2*power))*(1.+(lo/np.maximum(1.,bins))**(2*power)))
    w[0]=0.
    y=np.fft.rfft(x,axis=0)
    y*=w[:,None] if x.ndim==2 else w
    return np.fft.irfft(y,n=len(x),axis=0).astype('f')


def read(path):
    audio=subprocess.check_output([FFMPEG,*SPAWN,'-i',str(path),'-vn',*PCM,'-'])
    return np.frombuffer(audio,dtype='<f4').reshape(-1,2)


@lru_cache(None)
def source(name):
    return read(FOLEY/(name+'.flac'))


def clip(name,start,duration,speed=1.,low=100.,high=9500.,mono=True):
    """Resample only a local excerpt. All sources are already 48 kHz."""
    data=source(name)
    count=min(frames(duration),int((len(data)-frames(start)-1)/speed))
    if count<1:
        raise ValueError((name,start,duration))
    t=frames(start)+speed*np.arange(count)
    x=np.column_stack([np.interp(t,np.arange(len(ch)),ch) for ch in data.T]).astype('f')
    return band(x.mean(axis=1) if mono else x,low,high)


def screen(point,t):
    """Stereo projection for a listener facing the centre, with soft shoulders."""
    eye,look=lens.camera_at(t%YEAR)
    aim=(look-eye).normalized()
    right=aim.cross(visitors.Z).normalized()
    delta=Vector(point)-eye
    u=lens.LENS*delta.dot(right)/(18*max(4.,delta.dot(aim)))
    return .83*tanh(1.17*u)


def fixed(point):
    return lambda t: screen(point,t)


def follow(kind,i):
    return lambda t: screen(visitors._bird(kind,i,t),t)


def automate(control,when,n):
    if not callable(control):
        return control
    nkeys=max(3,int(n*16/RATE)+1)
    u=np.linspace(0,n-1,nkeys)
    values=[control(float(when+v/RATE)) for v in u]
    return np.interp(np.arange(n),u,values).astype('f')


def season(values):
    def gain(t):
        return sum(a*b for a,b in zip(values,weather.weights(t%YEAR)))
    return gain


class Pond:
    """Circular timeline. Direct and reflected sound both cross frame 2280."""
    def __init__(self):
        self.direct=np.zeros((N,2),dtype='f')
        self.returns=np.zeros_like(self.direct)
        self.rng=Random(178539)
        self.white=np.random.default_rng(612407)

    def noise(self,duration,lo,hi):
        return norm(band(self.white.standard_normal(frames(duration),dtype='f'),lo,hi))

    def put(self,when,signal,db,pan=0.,rise=.004,tail=.02,send=.19,shape=1.):
        """dB is a per-channel RMS reference before envelopes and spatial gain."""
        n=len(signal)
        u=np.arange(n,dtype='f')
        gain=np.sin((pi*.5)*np.minimum(1.,np.minimum(
            u/max(1.,rise*RATE),(n-1-u)/max(1.,RATE*tail))))
        gain*=level(db)*automate(shape,when,n)
        p=automate(pan,when,n)
        x=norm(signal)
        # Preserve the upper band under a mono fold-down. Time differences
        # act mostly on low frequencies, level differences on the highs.
        if signal.ndim==1:
            lower=band(x,37.,1120.)
        begin=frames(when)%N
        first=min(n,N-begin)
        for c,sign in enumerate((-1,1)):
            if signal.ndim==1:
                # An interaural delay accompanies level panning. Off-axis
                # sounds retain a small contribution on the opposite side.
                q=u-(.00023*RATE)*np.maximum(0.,-sign*p)
                channel=x-lower+np.interp(q,u,lower,left=0.,right=0.).astype('f')
            else:
                channel=x[:,c]
            mono=channel*gain*np.sqrt(1.+sign*p)
            for bus,g in ((self.direct,1.),(self.returns,send)):
                if g:
                    bus[begin:begin+first,c]+=mono[:first]*g
                    if first<n:
                        bus[:n-first,c]+=mono[first:]*g

    def air(self,at,duration,db,lo,hi,pan=0.,rise=.1,tail=.2,shape=1.,send=.1):
        self.put(at,self.noise(duration,lo,hi),db,pan,rise,tail,send,shape)

    def reflect(self):
        """An original short, open-air IR. No reverberant room around the lake."""
        t=waveform(.884)
        for c in range(2):
            y=self.returns[:,c]*.79+self.returns[:,1-c]*.42
            # First bounces from the water plane, timber and tree.
            ir=np.zeros_like(t)
            for delay,g in ((.0142,.59),(.0328,-.304),(.0511,.235),(.094,.146)):
                ir[frames(delay*(1.+c*.063))]=g
            # Diffusion away from the shore. Reverberance thins in the highs.
            ir+=self.noise(.884,178,4240)*.0106*np.exp(-8.64*t)*soften((t-.021)/.057)
            wet=np.fft.irfft(np.fft.rfft(y)*np.fft.rfft(ir,n=N),n=N)
            self.direct[:,c]+=band(wet.astype('f'),114,6720)
        return self.direct


def shore(m):
    """Slow water in the distance, broken little laps near the stair."""
    wet=season((1.,.88,.72,.28))
    # Three different stretches, with a crossfade through spring itself.
    for at,start,speed,seconds,fade,tail in (
            (-4.6,.21,.857,16.9,2.65,2.9),(9.4,.84,.981,15.9,2.9,2.94),
            (22.36,.49,.736,13.69,2.94,2.65)):
        x=clip('stream',start,seconds,speed,149,1630,False)
        m.put(at,x,-41.85 if at<0. else -40.64,fixed(SHOAL),fade,tail,.08,wet)
    # Roll off the brittle upper end of the close-miked water.
    for i,(at,rate,db) in enumerate(((35.33,.903,-35.2),(3.87,.84,-36.4),
             (10.91,1.04,-36.6),(16.86,.785,-36.5),(24.25,.67,-39.4),
             (30.78,.991,-37.2))):
        pan=fixed(STAIR if i%3 else (-23.16,96.22,-.13))
        m.put(at,clip('lapping',.12+.54*(i%3),7.28,rate,92,2980),db-(8.62 if i<3 or i==5 else 6.03),pan,1.63,1.86,.14,wet)
    # A few quiet, non-periodic contacts with the low stone shelves.
    for j,t in enumerate((1.06,5.78,8.41,12.44,16.10,19.96,22.63,30.7,36.07)):
        point=(SHOAL,STAIR,(-26.4,100.,-.13))[j%3]
        speed=m.rng.uniform(.76,1.24)
        db=-48.12+m.rng.uniform(-2.,2.)
        if j%2:
            a=clip('lapping',.316+(j%3)*2.192,.412,speed,186,2740)
            m.put(t,a,db+1.21,screen(point,t),.102,.294,.187)
        else:
            a=clip('plop',.013,.43,speed,174,3870)
            m.put(t,a,db,screen(point,t),.051,.215,.21)


def distant(m):
    """Spring calls on the far bank, frogs in the reeds, crickets in autumn."""
    m.put(32.24,clip('village',4.23,13.29,.976,546,5720,False),-44.8,.06,3.6,2.73,.13)
    m.put(-.31,clip('birds',.12,3.11,.901,1480,6900),-35.7,.48,.62,1.13,.45)
    m.put(4.97,clip('birds',4.86,1.66,.875,1160,6200),-38.4,fixed(ELM),.39,.56,.53)
    m.put(6.39,clip('river',1.01,9.33,.947,461,4480,False),-44.1,-.14,2.6,2.4,.08)
    m.put(10.47,clip('frogs',.06,3.42,1.068,391,4632),-36.7,
          fixed((-30.,94.2,.0)),1.39,.87,.31)
    m.put(12.83,clip('night',.42,10.2,1.071,1210,8240,False),-43.1,.11,3.32,2.95,.11)
    for at,pan,speed,db in ((16.03,.54,.94,-42.7),(21.1,-.64,1.076,-44.6)):
        m.put(at,clip('cricket',.031,1.74,speed,1820,6380),db,pan,.23,.58,.35)


def breeze(m):
    """Wind through the tree. Transitions keep the autumn tree audible longer
    than the distant summer reeds. The snow and spring have separate air."""
    foliage=season((1.,1.03,.847,.07))
    for at,src,length,speed,fade,tail in (
            (-6.12,.12,12.67,.989,3.,2.29),(4.26,.62,13.17,.873,2.29,2.96),
            (14.47,1.31,11.42,1.08,2.96,2.69),(23.2,2.82,11.68,.746,2.69,3.)):
        x=clip('leaves',src,length,speed,119,5940,False)
        m.put(at,x,-36.71,fixed(ELM),fade,tail,.07,foliage)
    # Periodic low breeze under the recorded canopy. Cross the join away
    # from the ends of each noise patch instead of fading to silence there.
    for i in range(2):
        for at,db in ((-5.,-40.8),(11.,-40.4)):
            m.air(at,22. if at<0 else 26.,db,92,498,(-.69,.69)[i],6.,
                  6. if at<0 else 4.,season((1.,.69,1.08,.68)),0.)


def falling(m):
    """Release clusters in drift.py. Crinkly contacts for autumn, mostly
    reflected air for soft flower petals, no hail-like clicks in spring."""
    rng=m.rng
    for dry,groups in ((False,(-1.851,.195,2.241,4.287)),(True,(16.86,18.91,20.74,21.832))):
        for j,at in enumerate(groups):
            duration=rng.uniform(1.15,2.26)
            pan0=screen(ELM,at)
            pan1=screen((-26.1,99.64 if dry else 95.66,1.36),at+duration)
            def drift(t):
                return pan0+(pan1-pan0)*weather.ramp(at-.31,at+duration,t)
            air=clip('leaves',rng.uniform(3.,10.),duration,1.18 if dry else .882,
                     2080 if dry else 850,10500 if dry else 6320)
            m.put(at-.44,air,-39.2 if dry else -41.9,drift,.49,.78,.18)
            for k in range(15 if dry else 7):
                t=at+rng.uniform(-.14,1.94)
                t0=rng.uniform(.038,.147)
                rustle=clip('leaves',rng.uniform(.73,11.6),t0,rng.uniform(.83,1.47),2170,11940)
                m.put(t,rustle,rng.uniform(-48.,-34.8) if dry else rng.uniform(-48.,-42.),
                      drift(t)+rng.uniform(-.157,.157),t0*.198,t0*.784,.13)
            if dry and j!=2:
                # Dry tips touch the tiles in uneven pairs.
                for dt in (.73,1.03):
                    x=clip('peck',rng.uniform(.106,.421),.081,rng.uniform(.784,1.25),720,4830)
                    m.put(at+dt,x,-42.6,screen(EAVE,at+dt),.008,.059,.24)


def flight(kind,i,t):
    """The downstroke of the primary feathers trails the shoulder.
    Mirror visitors._flight, including intervals when a wingbeat
    would be wrong because both wings are extended in a silent glide."""
    u=tau*t/YEAR
    if kind=='egret':
        phase=(111,118)[i]*u+1.74*i+.79*sin(13*u+.86*i)+.46*sin(7*u)
        shift=.815*i
        glide=visitors._arc(t,2.91+shift,3.35+shift,3.96+shift,4.45+shift)
        glide+=visitors._arc(t,18.68,19.01,19.64,20.1)
        return phase-.57,(.797+.081*sin(11*u+i))*(1.-.963*glide)
    phase=(312,339,304)[i]*u+1.81*i+1.05*sin(21*u-.7*i)
    glide=weather.ramp(-.94,.35,sin(47*u+1.76*i)+.42*sin(81*u+i))
    return phase-.41,.862-.823*glide


def birds(m):
    rng=m.rng
    for track,count in (('egret',2),('swallow',3)):
        egret=track=='egret'
        for i in range(count):
            # Sample the unwrapped flight clock at frame rate and interpolate
            # to audio time at maximum downward wing speed.
            ticks=np.arange(weather.FRAMES+1)/weather.FPS
            phases=np.array([flight(track,i,t)[0] for t in ticks])
            assert np.all(np.diff(phases)>0)
            beats=np.interp(np.arange(pi/2,phases[-1],tau),phases,ticks)
            for t in map(float,beats):
                p=visitors._bird(track,i,t)
                _,focus=lens.camera_at(t)
                radius=(p-focus).length
                force=flight(track,i,t)[1]
                if radius>11.8 or force<.095:
                    continue
                near=1.-weather.ramp(3.3,12.1,radius)
                pan=screen(p,t)
                volume=force*(.17+.91*near)*rng.uniform(.81,1.05)
                length=rng.uniform(.172,.212) if egret else rng.uniform(.053,.087)
                at=t-length*.393
                # Air over the cambered wing and a wisp of real feather noise
                # at the trailing edge. No calls are assigned to the egrets.
                air=m.noise(length,162 if egret else 386,rng.uniform(716,1134) if egret else 1682)
                air+=.68*m.noise(length,869 if egret else 1420,3300 if egret else 6520)
                m.put(at,air,-34.93 if egret else -37.81,pan,length*.376,length*.624,.23,volume)
                if egret:
                    feath=clip('flutter',rng.uniform(.24,.86),.117,rng.uniform(.61,.918),835,5820)
                    m.put(t-.024,feath,-42.04,pan,.024,.093,.16,volume)
    # Split two different phrases of the dawn chorus across the passing
    # birds. Leave the canopy and the surface around the main leap quiet.
    for at,src,span,rate,i,db in (
            (9.258,3.57,1.94,1.112,0,-34.93),(10.879,.525,1.075,1.259,2,-38.9),
            (32.268,.171,1.4,1.077,0,-35.6),(33.33,1.723,1.738,.982,1,-35.61),
            (34.47,5.71,.972,1.147,2,-39.2)):
        x=clip('birds',src,span,rate,1280,8600)
        m.put(at,x,db,follow('swallow',i),.179,.29,.41)


def bead(m,at,pan,pitch,db,body=1.):
    """A short surface tick excites a rising, strongly damped bubble."""
    duration=.10*body
    t=waveform(duration)
    d=t/body
    attack=1.-np.exp(-1854*d)
    phase=tau*pitch*(t+.294*t*t/(duration+.053))
    drop=attack*np.exp(-d*53.)*(np.sin(phase)+.177*np.sin(1.941*phase+.7))
    drop+=.419*attack*np.exp(-d*97.)*m.noise(duration,410,7230)
    m.put(at,drop,db,pan,.0006,.026,.37)


def carp(m):
    """Frame 844: the back breaks the surface. Frame 874: it lands."""
    fb=weather.FPS
    rng=Random(7531)
    for direction,scale,n in ((-1,.86,13),(1,1.17,19)):
        hit=(visitors.APEX+direction*15-1)/fb
        centre=visitors._carp(hit)
        pan=screen(centre,hit)
        main=direction>0
        sample='splash' if main else 'breach'
        key=.108 if main else .192
        speed=1.021 if main else .963
        length=1.106 if main else .54
        x=clip(sample,0.,length,speed,64.,9640.)
        if not main:
            # Ride the very sharp initial snap from the close microphone.
            # The broad movement at the water surface is left intact.
            d=np.arange(len(x))/RATE-key/speed
            x*=1.-.447*np.exp(-np.square(d/.013))
            x*=.39+.61*soften((d+.093)/.068)
        m.put(hit-key/speed,x,-30.72 if main else -37.81,pan,.014 if main else .084,.149,.233)
        if not main:
            # The recorded breach has a second late snap. The first contact
            # gives it weight just as the tail lifts clear of the pond.
            m.air(hit-.052,.154,-32.35,172,1614,pan,.053,.098,send=.186)
        else:
            m.air(hit-.021,.229,-32.4,109,548,pan,.021,.197,send=.29)
            m.put(hit+.162,clip('lapping',1.62,1.498,.718,115,2930),-34.2,pan,.276,.966,.24)
        # Recreate the ballistic spray times in visitors._spray, including
        # each particle's actual lateral drift and launch jitter.
        for j in range(n):
            angle=tau*(j+rng.uniform(-.33,.33))/n
            dense=j%3==0
            r=rng.uniform(.009,.017) if dense else rng.uniform(.0044,.0098)
            ray=Vector((cos(angle),sin(angle),0))
            velocity=ray*rng.uniform(.30,1.071)+.138*visitors.BURST
            vz=(rng.uniform(.75,1.55) if dense else rng.uniform(1.1,2.123))*sqrt(scale)
            offset=ray*rng.uniform(.026,.072)
            release=rng.uniform(-2.96,2.7)
            life=2*vz/9.81
            land=hit+release/fb+life
            q=screen(centre+offset+velocity*life,land)
            bead(m,land,q,13.8/r,-42.5+measured(r/.0112),.69+12*r)


def frost(m):
    """Bare eaves and branches after the insects subside. Narrow, irregular
    bands of air sit over the wide soft field. No hard percussion for snow."""
    rng=m.rng
    for j,(time,seconds,db,pan) in enumerate((
            (21.92,6.33,-34.88,.28),(23.84,6.52,-34.29,-.46),
            (26.51,6.17,-35.26,.46),(29.83,4.17,-37.13,-.07))):
        t=waveform(seconds)
        gust=.69+.173*np.sin(3.37*t+j*.715)+.145*np.sin(1.71*t-.47*j)+.063*np.sin(6.315*t+j)
        bass=m.noise(seconds,58+j*4,177+j*21)
        air=m.noise(seconds,216,1130)
        x=bass+.527*air+.378*m.noise(seconds,1290,6730)
        m.put(time,x,db-1.7,pan,seconds*.488,seconds*.49,.07,gust)
    # Breath around the eave. These remain bands of noise, not held notes.
    for i,at in enumerate((24.093,25.682,27.489,29.026)):
        span=rng.uniform(2.33,3.54)
        f=(268,426,392,524)[i]
        k=waveform(span)/span
        path=np.exp(-((k-.4-.046*i)/.24)**2)
        u=np.cumsum(.804+.192*path+.027*np.sin(9.7*k+i))
        x=m.noise(span,.937*f,1.084*f)
        x=band(x,.981*f,1.037*f,24)
        x=np.interp(u,np.arange(len(x)),x).astype('f')
        m.put(at,x,-43.71,fixed(EAVE),.495*span,.505*span,.192)
    for start,length,db,pan in ((24.23,2.11,-42.4,-.39),(26.62,3.36,-40.85,.27),
                                (29.12,1.83,-44.31,-.13)):
        u=waveform(length)/length
        w=.89+.11*np.sin(14.1*u+.44)+.07*np.cos(29.3*u-.79)
        air=m.noise(length,506,3460)
        air+=.514*norm(clip('leaves',3.44,length,.746,1644,6550))
        m.put(start,air,db,lambda t:pan+.36*((t-start)/length-.5),.416*length,.584*length,.16,w)
    # Tiny muffled accumulations of snow settling against nearby branches.
    for j in range(67):
        t=min(31.48,max(24.45,rng.gauss(27.84,1.815)))
        d=rng.uniform(.017,.064)
        m.air(t,d,rng.uniform(-56.,-47.),916,5292,rng.uniform(-.78,.78),d*.22,d*.78)
    # Irregular meltwater on stone followed by a few clear droplets below.
    for j,t in enumerate((30.63,31.243,31.459,32.14,32.82,35.28,35.61,37.32)):
        pan=screen(EAVE if j%3 else STAIR,t)
        if j in (0,1,5):
            rate=(1.138,.893,.973,.941,1.287,.973)[j]
            x=clip('drop',.018,.393,rate,230,7260)
            m.put(t-.13/rate,x,-40.6 if j!=1 else -38.44,pan,.032,.085,.29)
        else:
            bead(m,t,pan,rng.uniform(1059,2041),-39.05,rng.uniform(.85,1.19))


def traces(m):
    """A few near-field details, with space between the busier passages."""
    for i,at in enumerate((.16,2.51,5.64,17.29,18.19,21.09,22.61)):
        dry=i>=3
        duration=.38 if dry else .537
        t=waveform(duration)/duration
        v=.83+.35*np.cos((13.+i)*t)+.13*np.cos(41.*t+i)
        air=m.noise(duration,1840 if dry else 920,9840 if dry else 5990)
        p0=screen(ELM,at)
        m.put(at,air,-40.7 if dry else -43.21,
              lambda t:p0+(.4 if not dry else -.51)*((t-at)/duration),
              duration*.31,duration*.69,.16,v)
    for i,at in enumerate((25.81,29.49)):
        pan=screen(ELM,at)
        # Two faint releases at the laden forks. A shiver of powder follows.
        x=clip('peck',.119+.137*i,.186,.57+.11*i,236,4310)
        m.put(at,x,-45.7,pan,.022,.164,.28)
        m.air(at+.04,.294,-47.3,1100,7100,pan,.078,.216)


def render():
    pond=Pond()
    for layer in (shore,distant,breeze,falling,birds,carp,frost,traces):
        layer(pond)
        print(layer.__name__,round(measured(rms(pond.direct)),2),'dBFS',flush=True)
    return band(pond.reflect(),43.,17900.,3)


def scan(audio):
    """Measure only. All dynamics stay intact under a single constant gain."""
    probe=subprocess.run([FFMPEG,'-nostdin','-hide_banner',*PCM,'-i','-',
                    '-af','loudnorm=I=-22.5:TP=-3:LRA=9:print_format=json',
                    '-f','null','-'],input=audio.astype('<f4').tobytes(),
                    check=True,stderr=subprocess.PIPE).stderr.decode()
    return json.loads(probe[probe.rfind('{'):probe.rfind('}')+1])


def finish(audio,out):
    report=scan(audio)
    db=min(-22.5-float(report['input_i']),-3.2-float(report['input_tp']))
    print('Gain',round(db,2),'dB')
    audio*=level(db)
    if not np.isfinite(audio).all() or np.max(np.abs(audio))>=.99:
        raise RuntimeError('Unexpected sample or overload')
    # Fixed-seed triangular dither and explicit, round-to-nearest conversion.
    rng=np.random.default_rng(24316)
    packed=np.rint(audio.astype('d')*(2**23)+rng.random(audio.shape)-rng.random(audio.shape))
    packed=(packed.astype('<i4')<<8)
    out.parent.mkdir(exist_ok=True,parents=True)
    subprocess.run([FFMPEG,*SPAWN,'-y','-f','s32le','-ar',str(RATE),'-ac','2','-i','-',
            '-c:a','flac','-sample_fmt','s32','-compression_level','7',
            '-metadata','title=柳汀四时 · 环岛声景','-metadata','comment=38 s continuous stereo loop',
            str(out)],input=packed.tobytes(),check=True)
    check=read(out)
    assert check.shape==(N,2)
    assert np.array_equal(check,packed.astype('f')/(2**31))
    report=scan(check)
    print(out,check.shape,len(check)/RATE,'s')
    print('I',report['input_i'],'LUFS, TP',report['input_tp'],'dBTP, LRA',report['input_lra'],'LU')
    print('Stereo correlation',round(float(np.corrcoef(check.T)[0,1]),3))
    print('2 s dBFS:',np.round(measured(np.sqrt(np.mean(
        np.square(check.reshape(YEAR//2,-1).astype('d')),axis=1))),1))
    # Compare the true boundary step against its moving neighbourhood.
    w=frames(.15)
    local=np.concatenate((check[-w:],check[:w]))
    d1=np.abs(np.diff(local,axis=0))
    rank=100.*np.mean(d1<=d1[w-1],axis=0)
    seam=measured(d1[w-1])
    print('Loop step dBFS per channel',np.round(seam,1),'percentile',np.round(rank,1))
    print('0.15 s either side of join dBFS',round(measured(rms(local[:w])),2),
          round(measured(rms(local[w:])),2))
    # Check the left-channel and right-channel energy together within
    # 100 ms of each crossing. A window here spans two milliseconds.
    for frame in (visitors.APEX-15,visitors.APEX+15):
        target=(frame-1)/weather.FPS
        start=frames(target-.1)
        window=check[start:start+frames(.2)].reshape(-1,frames(.002),2)
        peak=np.argmax(np.mean(window**2,axis=(1,2)))
        actual=target-.1+.002*peak
        print('Water F%d  %.3f s, peak %.3f s'%(frame,target,actual))
        if abs(actual-target)>1/weather.FPS:
            raise RuntimeError('Check the alignment of the airborne carp')
    if (rank>99.92).any() or float(report['input_tp'])>-2.95:
        raise RuntimeError('Check loop neighbourhood or true peak')


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args)!=1 or not args[0].lower().endswith('.flac'):
        raise SystemExit('Pass -- /path/to/season.flac')
    finish(render(),Path(args[0]).resolve())

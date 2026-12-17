"""Offline sampler and stem export. Input MIDI times are respected in seconds."""
from collections import Counter, defaultdict, deque
from functools import lru_cache
import io
import sys
import guitar_presets as gp
import json
import wave
from pathlib import Path
import numpy as np
from pedalboard import Pedalboard, Compressor, HighpassFilter, PeakFilter, LowpassFilter
from pedalboard.io import AudioFile
from pedalboard import Reverb, HighShelfFilter
def note_number(name: str) -> int:
    semitone = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"].index(name[:-1])
    return (int(name[-1]) + 1) * 12 + semitone


def regions(mapping: str) -> dict:
    table = {}
    for line in mapping.splitlines():
        if line.startswith("<group>"):
            group = dict(field.split("=") for field in line.split()[1:])
            velocities = range(int(group["lovel"]), int(group["hivel"]) + 1)
        elif line.startswith("<region>"):
            row = dict(field.split("=") for field in line.split()[1:])
            for key in range(note_number(row["lokey"]), note_number(row["hikey"]) + 1):
                for velocity in velocities:
                    table[key, velocity] = row
    return table

KIT = {36: (1, 0), 38: (1.7, 0), 42: (0.65, -0.35), 49: (0.9, 0.45),
       47: (0.65, -0.45), 45: (0.6, 0.1), 41: (0.45, 0.5)}

CACHE=Path(__file__).resolve().parent/'.cache'
SAMPLES=CACHE/'UI_Standard_Guitar/Samples'
RATE=44100
def read(path):
    with AudioFile(str(path)) as f:
        if f.samplerate != 44100 or f.num_channels != 2:
            raise ValueError(path)
        return f.read(f.frames)
def tone(di, cabinet, gain, room, echo):
    pre = Pedalboard([HighpassFilter(105), HighShelfFilter(cutoff_frequency_hz=1350,gain_db=5),
                    Compressor(threshold_db=-19, ratio=2.3,
                    attack_ms=13, release_ms=85)])(di, RATE)
    # Oversample the asymmetric drive stage and filter before decimation.
    up = np.arange(pre.shape[1]*3)/3
    impulse = CACHE / (cabinet + '.wav')
    ir = read(impulse).mean(0) if impulse.exists() else None
    out = []
    for channel in pre:
        x = np.interp(up, np.arange(len(channel)), channel)
        y = np.tanh(gain*x+.09)-np.tanh(.09)
        y = Pedalboard([LowpassFilter(12500), LowpassFilter(10500)])(y.astype('f'), RATE*3)
        if ir is None:
            cutoff = {'1x12_open':5200, '2x12_closed':4400, '4x12_straight':3500}[cabinet]
            out.append(Pedalboard([LowpassFilter(cutoff), LowpassFilter(cutoff)])(y[::3].copy(), RATE))
        else:
            out.append(np.convolve(y[::3], ir)[:di.shape[1]])
    a = np.array(out, dtype='f')
    a /= max(1e-8,np.max(abs(a)))
    a = a * .88 + a[::-1] * .12
    delay = round(RATE * 45 / 145)
    a[:,delay:] += echo * a[::-1,:-delay].copy()
    return Pedalboard([HighpassFilter(105), PeakFilter(cutoff_frequency_hz=350,gain_db=-3.5,q=.85),
                      HighShelfFilter(cutoff_frequency_hz=2000,gain_db=4),
                      Reverb(room_size=.35, damping=.64,
                      wet_level=room, dry_level=.92)])(a, RATE)


SR=44100
BANK=CACHE/'studio'
MAP=regions(next(BANK.glob('*.sfz')).read_text()) if any(BANK.glob('*.sfz')) else {}
OPTIONS={'guitar':['Silver Jangle','Velvet humbucker · Gibson style','Chime 12 · Rickenbacker style','Amber Crunch','Soft Clean'],
         'bass':['Darkblack fingers','Babyblue pick'],'keys':['Mark I','Mark I dry'],
         'drums':['Big Rusty · brushes','Big Rusty · sticks']}


@lru_cache(maxsize=96)
def sample(path):
    with AudioFile(str(path)) as f:
        assert f.samplerate==SR
        return f.read(min(f.frames,SR*6))


def notes(m):
    t=0
    held=defaultdict(deque)
    result=[]
    for msg in m:
        t+=msg.time
        if t>300: raise ValueError('Maximum MIDI duration is five minutes')
        if msg.type not in ('note_on','note_off'): continue
        queue=held[msg.channel,msg.note]
        if msg.type=='note_on' and msg.velocity:
            queue.append((t,msg.velocity))
        elif queue:
            start,v=queue.popleft()
            result.append((start,msg.note,v,max(.03,t-start)))
    if not result or len(result)>4096: raise ValueError('Use a single instrument MIDI with 1 to 4096 complete notes')
    return sorted(result),round((t+1.6)*SR)


def place(dst,src,offset,duration,gain,shift=0,tail=.06,vibrato=0):
    speed=2**(shift/12)
    size=min(dst.shape[1]-offset,int((duration+tail)*SR),int(src.shape[1]/speed))
    if size<=0: return
    if shift or vibrato:
        if vibrato:
            time=np.arange(size)/SR
            # A delayed, gradually widening vibrato on an actual sampled sustain.
            cents=vibrato*np.clip((time-.16)/.23,0,1)*np.sin(2*np.pi*5.2*time)
            idx=np.r_[0,np.cumsum(speed*2**(cents[:-1]/1200))]
            idx=np.minimum(idx,src.shape[1]-1)
        else:
            idx=np.arange(size)*speed
        original=np.arange(min(src.shape[1],int(idx[-1])+2))
        a=np.array([np.interp(idx,original,row[:len(original)]) for row in src],dtype='f')
    else: a=src[:,:size].copy()
    fade=min(size,int(tail*SR))
    if fade: a[:,-fade:]*=np.linspace(1,0,fade,dtype='f')**2
    dst[:,offset:offset+size]+=a*gain


def guitar_voice(out,n,v,start,duration,count,octave,cents=0,vibrato=0,pick_up=None):
    if not STANDARD:
        target = n+octave
        root = min(FSBS, key=lambda key: abs(key-target))
        takes = FSBS[root]
        choices = takes.get('soft') if v<75 else None
        choices = choices or takes['pick']
        x = sample(choices[(count+octave//12)%len(choices)])
        # Direct mono pickup. Keep the pick attack and damp short notes.
        if duration < .15:
            x = x[:,:11025]*np.exp(-np.arange(min(x.shape[1],11025))*17/SR)
        place(out,x,round(start*SR),duration,.38*(v/108)**1.35,
              target-root+cents/100,.025 if duration<.15 else .12,vibrato=vibrato)
        return
    mute=duration<.127
    up=int(start*3.87+.5)%2 if pick_up is None else pick_up
    art=('Mute_' if mute else 'Sus_')+('Up' if up else 'Down')
    root=min(76,max(40,n+octave))
    pitch='c c# d d# e f f# g g# a a# b'.split()[root%12]+str(root//12-1)
    variant=(count+octave//3)%8+1
    src=sample(SAMPLES/art/f'{pitch}_{art}{variant}.flac')
    for side,x in enumerate(src):
        onset=max(0,np.argmax(abs(x[:3000])>.025)-58)
        gain=.19/max(.06,np.std(x[onset:onset+2500]))**.75*(v/108)**1.6
        offset=round(start*SR)+side*245+octave*26
        place(out[side:side+1],x[None,onset:],offset,duration,gain,n+octave-root+cents/100,.014 if mute else .07,vibrato=vibrato)



STANDARD = (SAMPLES/'Sus_Down').is_dir() and (CACHE/'2x12_closed.wav').is_file()
FSBS = {}
for path in sorted((CACHE.parent/'fsbs').glob('*.flac')):
    key, layer, take = path.stem.split('-')
    FSBS.setdefault(int(key),{}).setdefault(layer,[]).append(path)
if not STANDARD and FSBS:
    OPTIONS['guitar'] = ['FSBS · '+label for label in
                         ('Silver Jangle','Velvet','Chime 12','Amber Crunch','Soft Clean')]


# Installation can stop between downloads. Check every required take, not
# just the first file. The installer verifies SHA-256 before writing.
_MANIFEST = json.loads(Path(__file__).with_name('samples.json').read_text())
_REQUIRED = {
    part: {Path(name).name: entry[1] for name, entry in _MANIFEST.items()
           if name.startswith(prefixes)}
    for part, prefixes in {
        'bass': ('studio/dark-', 'studio/bass-'),
        'drums': ('studio/drums-', 'studio/soft-'),
    }.items()
}
_KEY_FILES = {row['sample'] for row in MAP.values()}


def available(part):
    if part == 'guitar':
        return STANDARD or bool(FSBS)
    try:
        if part == 'keys':
            return bool(_KEY_FILES) and all((BANK / f).is_file() and
                (BANK / f).stat().st_size > 0 for f in _KEY_FILES)
        files = _REQUIRED.get(part, {})
        return bool(files) and all((BANK / f).is_file() and
            (BANK / f).stat().st_size == size for f, size in files.items())
    except OSError:
        return False


def synth(part, events, size):
    audio = np.zeros(size, dtype='f')
    rng = np.random.default_rng(42)
    for start, pitch, velocity, duration in events:
        pos = round(start*SR)
        count = min(size-pos, int(SR*(.32 if part=='drums' else min(duration,6))))
        t = np.arange(count)/SR
        phase = 2*np.pi*440*2**((pitch-69)/12)*t
        if part == 'drums':
            wavelet = np.sin(2*np.pi*(52*t-2*np.exp(-40*t))) if pitch in (35,36) else rng.normal(size=count)
            decay = 44 if pitch==42 else 17
        else:
            harmonic = {'keys':.15,'bass':.3,'guitar':.6}[part]
            wavelet = np.sin(phase)+harmonic*np.sin(phase*2)
            decay = 1 if part=='bass' else 3
        audio[pos:pos+count] += wavelet*np.exp(-decay*t)*np.clip(np.minimum(t,t[-1]-t)*250,0,1)*velocity/127
    return np.tile(audio*(.55/max(.01,np.max(abs(audio)))),(2,1))

for instrument in OPTIONS:
    if not available(instrument):
        OPTIONS[instrument] = ['Built-in synth']*len(OPTIONS[instrument])



LEAD = gp.standard_index(SAMPLES)
OPTIONS['guitar'].extend(gp.NAMES)


def guitar_ready(preset):
    return gp.ok(preset, LEAD)


def render(part,m,preset=0,studio_quality=False,bpm=120):
    events,size=notes(m)
    if part == 'guitar' and preset >= 5:
        if not 5 <= preset < len(OPTIONS['guitar']) or not guitar_ready(preset):
            raise ValueError('Missing guitar recordings. See README for installation.')
        y = gp.render(sys.modules[__name__], events, size, preset)
        rms = np.sqrt(np.mean(y*y))
        if not np.isfinite(rms) or rms < 1e-7:
            raise ValueError('Silent guitar')
        return y*min(.085/rms,.79/np.max(abs(y)))
    if not available(part):
        if studio_quality: raise ValueError('Missing studio sample bank')
        return synth(part,events,size)
    y=np.zeros((2,size),'f')
    shimmer=part=='guitar' and preset in (0,2)
    if shimmer: upper=np.zeros_like(y)
    hits=Counter()
    for index,(start,n,v,d) in enumerate(events):
        pos=round(start*SR)
        count=hits[n]
        hits[n]+=1
        if part=='guitar':
            if not 28<=n<=88: continue
            # Do not add solo vibrato to notes in a strummed chord.
            single=(index==0 or start-events[index-1][0]>.04) and (index+1==len(events) or events[index+1][0]-start>.04)
            vibrato=(12+v/16) if studio_quality and preset in (1,4) and single and d>.38 else 0
            pick_up=round(start*bpm/30)%2 if studio_quality else None
            guitar_voice(y,n,v,start,d,count,0,vibrato=vibrato,pick_up=pick_up)
            if shimmer and preset==0: guitar_voice(upper,n,v,start,d,count,12)
            if preset==2:
                # Double the lower courses at the octave and the top two in unison.
                guitar_voice(upper,n,v,start+.003,d,count+2,12 if n<59 else 0,4 if n%2 else -5)
        elif part=='keys':
            row=MAP.get((n,v))
            if row:
                place(y,sample(BANK/row['sample']),pos,d,(v/127)**2,
                      n-note_number(row['pitch_keycenter']),float(row['ampeg_release']))
        elif part=='bass':
            if not 16<=n<=72: continue
            if preset:
                root=min([24,26,28,31,33,35,38],key=lambda r:abs(n-r))
                src=sample(BANK/f'bass-{root}-{count%4}.wav')
            else:
                root=max(23,min(n,43))
                layer='mp' if v<87 else 'mf'
                src=sample(BANK/f'dark-{root}-{layer}-{count%2+1}.wav')
            onset=max(0,np.argmax(abs(src[0,:4000])>.01)-100)
            place(y,src[:,onset:],pos,d,(v/110)**1.4,n-root,.049)
        else:
            drum={35:36,37:38,40:38,43:41,48:47,50:47,44:42,46:42,51:49,57:49}.get(n,n)
            if drum not in KIT: continue
            gain,pan=KIT[drum]
            soft=37 if n==37 else drum
            src=sample(BANK/f'soft-{soft}-{count%4}.flac' if not preset and soft in (36,37,38,42)
                       else BANK/f'drums-{drum}-{count%4}.flac')
            place(y,src,pos,6,np.sqrt([[1-pan],[1+pan]])*gain*(v/127)**2,tail=.005)
    if not np.any(y): raise ValueError('No playable notes for this instrument')
    if part=='guitar':
        if preset==0: y=.5*y+.85*upper
        if preset==1:
            y=Pedalboard([PeakFilter(cutoff_frequency_hz=750,gain_db=2.5 if studio_quality else 5),LowpassFilter(4800 if studio_quality else 3550)])(y,SR)
        if preset==2:
            y=Pedalboard([HighpassFilter(145),Compressor(threshold_db=-23,ratio=4,attack_ms=5,release_ms=125)])(.78*y+.56*upper,SR)
        recipe=[('2x12_closed',1.8,.14,.19),('4x12_straight',10,.11,.08),
                ('1x12_open',2.2,.14,.12),('4x12_straight',16,.085,.045),('1x12_open',1.05,.125,.075)][preset]
        if studio_quality and preset==1:
            recipe=('1x12_open',3.2,.11,.08)  # less saturation, retain pick attack
        # Bound oversampling memory by processing with overlap.
        block=SR*12
        z=np.zeros_like(y)
        for i in range(0,size,block):
            left=max(0,i-SR)
            a=tone(y[:,left:i+block],*recipe)
            overlap=i-left
            if overlap:
                f=np.linspace(0,1,overlap)
                z[:,left:i]=z[:,left:i]*(1-f)+a[:,:overlap]*f
            z[:,i:i+block]=a[:,overlap:]
        y=z
    if part=='bass':
        y=Pedalboard([HighpassFilter(34),LowpassFilter(3700),PeakFilter(cutoff_frequency_hz=175,gain_db=-2),Compressor(threshold_db=-21,ratio=3,attack_ms=23,release_ms=100)])(y,SR)
    if part=='keys' and not preset:
        y=Pedalboard([HighpassFilter(65),PeakFilter(cutoff_frequency_hz=2500,gain_db=2)])(y,SR)
        for delay,g in [(13671,.18),(27342,.08)]: y[:,delay:]+=g*y[:,:-delay]
    if part=='drums' and not preset:
        y=Pedalboard([HighpassFilter(35),PeakFilter(cutoff_frequency_hz=100,gain_db=3),Compressor(threshold_db=-29,ratio=3,attack_ms=15,release_ms=120)])(y,SR)
    rms=np.sqrt(np.mean(y*y))
    if not np.isfinite(rms) or rms<1e-7: raise ValueError('Silent stem')
    return y*min(.085/rms,.79/np.max(abs(y)))


def wav(a):
    stream=io.BytesIO()
    with wave.open(stream,'wb') as f:
        f.setparams((2,2,SR,0,'NONE','NONE'))
        f.writeframes((np.clip(a.T,-1,1)*32767).astype('<i2').tobytes())
    return stream.getvalue()

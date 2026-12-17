"""Playable versions of the Take 3 guitar chains. No song-specific timing."""
from pathlib import Path
import numpy as np
from pedalboard import (Pedalboard, HighpassFilter, PeakFilter, LowpassFilter,
                        Compressor, HighShelfFilter)
from green_bank import BANK, ready

NAMES = ['Green · Rhythm', 'Green · Clean Lead', 'Green · Rock Lead',
         'Standard · Rock Lead', 'Standard · Harmony']


def index():
    result = {}
    for path in sorted(BANK.glob('*/*.wav')):
        fields = path.stem.split('_')
        key = fields[1]
        pitch = 12*int(key[-1]) + 'c db d eb e f gb g ab a bb b'.split().index(key[:-1])
        result.setdefault((path.parent.name, fields[2] if len(fields)==4 else ''), {}).setdefault(pitch, []).append(path)
    return result


GREEN = index() if ready() else {}


def standard_index(folder):
    result = {}
    for part, tag in [('Sus_Down','Sus_Down'),('Sus_Up','Sus_Up'),
                      ('Legacy_Samples/Hammer-On','Hammer-on'),('Legacy_Samples/Pull-Off','Pull')]:
        for path in sorted((folder/part).glob('*_'+tag+'[1-4].flac')):
            key = path.stem.split('_')[0]
            pitch = 12*(1+int(key[-1]))+'c c# d d# e f f# g g# a a# b'.split().index(key[:-1])
            result.setdefault(tag, {}).setdefault(pitch, []).append(path)
    return result


def ok(preset, standard):
    if preset < 5:
        return True
    if preset < 8:
        return all(GREEN.get(k) for k in [('ord','mf'),('ord','f'),('stac',''),('hammer',''),('rel','')])
    return all(standard.get(k) for k in ['Sus_Down','Sus_Up','Hammer-on','Pull'])


def pick(bank, note, variant):
    root = min(bank, key=lambda x: abs(note-x))
    paths = bank[root]
    return paths[variant % len(paths)], note-root


def render(e, events, size, preset):
    rock, melody, harmony = preset >= 7, preset != 5, preset == 9
    y = np.zeros((2, size), 'f')
    for i, (start,n,v,d) in enumerate(events):
        prev, pn, _, length = events[i-1]
        linked = i > 0 and .025 < start-prev <= length+.055 and 0 < abs(n-pn) <= 4
        short = not melody and d < .14
        rr = i+i//3
        if preset >= 8:
            tag = ('Hammer-on' if n>pn else 'Pull') if linked else ('Sus_Up' if i%2 else 'Sus_Down')
            path, shift = pick(e.LEAD[tag], n, i+int(harmony))
        else:
            art = ('stac','') if short else ('hammer','') if melody and linked and n>pn else ('ord','mf' if v<81 else 'f')
            path, shift = pick(GREEN[art], n, rr)
        src = e.sample(path)
        x = src[int(harmony)%len(src)]
        x = x[max(0,np.argmax(abs(x)>(.08 if rock else .045)*abs(x).max())-(80 if rock else 65)):]
        pos = round((start+.014*harmony)*e.SR)
        if rock:
            u = np.arange(min(round((d+.048)*e.SR),size-pos,6*e.SR))/e.SR
            bend = 0 if harmony or d<.65 or linked else 1
            r = np.clip((u-.048)/.13,0,1)
            pitch = shift-.35*bend*(1-r*r*(3-2*r))+(.14+.035*(i%3))*np.sin((u-.15)*(5.45-.24*harmony)*2*np.pi)*np.clip((u-.17)/.12,0,1)
            idx = np.cumsum(2**(pitch/12))-1
            gain = (v/100)**1.4*.078/max(.012,np.std(x[:4400]))
            env = np.clip((d+.048-u)/.048,0,1)**2
            y[:,pos:pos+len(u)] += np.interp(idx,np.arange(len(x)),x,right=0)*env*gain
        else:
            gain = .046/max(.014,np.std(x[:3800]))*(v/78)**1.5
            e.place(y,x[None,:],pos,d,gain*(.73 if short else 1),shift,.04 if short else .07,15 if melody else 0)
            if not short:
                rel, delta = pick(GREEN['rel',''], n, rr)
                e.place(y,e.sample(rel),round((start+d)*e.SR),.09,.055*v/80,delta,.035)
    if rock:
        y = Pedalboard([HighpassFilter(260),HighShelfFilter(cutoff_frequency_hz=1350,gain_db=5),
            Compressor(threshold_db=-26,ratio=3,attack_ms=7,release_ms=125)])(y,e.SR)
    recipe = ('2x12_closed',72,.125,.18) if rock else ('1x12_open',2.45 if melody else 1.2,.09,.095 if melody else .04)
    amp = np.zeros_like(y)
    block = e.SR*12
    for i in range(0,size,block):
        left = max(0,i-e.SR)
        a = e.tone(y[:,left:i+block],*recipe)
        if i:
            f = np.linspace(0,1,i-left)
            amp[:,left:i] = amp[:,left:i]*(1-f)+a[:,:i-left]*f
        amp[:,i:i+block] = a[:,i-left:]
    if rock:
        return Pedalboard([PeakFilter(cutoff_frequency_hz=1080,gain_db=3,q=1.3),LowpassFilter(4400)])(amp,e.SR)
    return Pedalboard([LowpassFilter(6500)])(.78*amp+.22*y/max(1e-8,np.max(abs(y))),e.SR)

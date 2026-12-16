"""Opt-in, deterministic instrument-aware performance shaping.

Works on beat-domain note rows, not audio. Preserves pitches, note count and tempo.
Not a replacement for recorded musicians or articulation-capable sample libraries.
"""
import math
import random


def shape(part, bpm, rows, beats, seed=17):
    if part not in ('guitar', 'bass', 'keys', 'drums') or not 50 <= bpm <= 220:
        raise ValueError('Invalid instrument or tempo')
    if not 0 < beats <= 300*bpm/60 or not 0 < len(rows) <= 4096:
        raise ValueError('Invalid performance length')
    if type(seed) is not int:
        raise ValueError('Invalid seed')
    ordered = []
    for row in rows:
        b, n, d, v = row
        if not all(type(x) in (float, int) and math.isfinite(x) for x in row):
            raise ValueError('Invalid note')
        if not (0 <= b < beats and 0 < d and b+d <= beats+1e-6 and
                type(n) is int and 0 <= n <= 127 and type(v) is int and 1 <= v <= 127):
            raise ValueError('Invalid note')
        ordered.append((b,n,d,v))
    ordered.sort()
    rng = random.Random(seed)
    ms = bpm/60000
    groups = []
    for row in ordered:
        if not groups or row[0]-groups[-1][0][0] > .025:
            groups.append([])
        groups[-1].append(row)
    result = []
    for group in groups:
        anchor = group[0][0]
        bar = int(anchor//4)
        pulse = round(anchor*2)%8
        # A shared pocket, not independent jitter for every instrument.
        pocket = (0, 3, 5, 1, -2, 4, 6, 2)[pulse]
        phrase = 1 + .055*math.sin(2*math.pi*(bar%4)/4)
        chord = part in ('guitar','keys') and len(group)>1
        direction = 1 if pulse%2==0 else -1
        group = sorted(group,key=lambda row: direction*row[1]) if chord else group
        for i,(b,n,d,v) in enumerate(group):
            delay = pocket
            duration = d
            velocity = v*phrase
            if part=='drums':
                delay += 7 if n in (37,38,40) else -2 if n in (35,36) else 2
                velocity *= (1.05 if pulse%2==0 else .78) if n in (42,44,46) else 1
                velocity += rng.uniform(-5,5)
            elif part=='guitar':
                delay += i*min(5,20/max(1,len(group)-1)) if chord else rng.uniform(-3,4)
                velocity *= (1-.055*i) if chord else (1.03 if pulse%2==0 else .88)
                velocity += rng.uniform(-4,4)
                duration *= rng.uniform(.87,.98)
            elif part=='bass':
                delay += rng.uniform(-2,3)
                velocity *= 1.06 if pulse in (0,4) else .94
                velocity += rng.uniform(-4,4)
                duration *= rng.uniform(.90,.99)
            else:
                delay += i*min(3,12/max(1,len(group)-1)) if chord else rng.uniform(-3,3)
                velocity *= 1.02 if pulse%2==0 else .9
                velocity += rng.uniform(-4,4)
                duration *= rng.uniform(.94,1)
            start = min(beats-1/480,max(0,b+delay*ms))
            result.append([round(start,7),n,max(1/480,min(duration,beats-start)),
                           max(1,min(127,round(velocity)))])
    result.sort(key=lambda row:(row[0],row[1]))
    # Avoid introducing same-pitch overlaps where the original didn't have them.
    next_start={}
    for row in reversed(result):
        b,n,d,v=row
        if n in next_start and next_start[n]>b:
            row[2]=min(d,next_start[n]-b)
        next_start[n]=b
    return result

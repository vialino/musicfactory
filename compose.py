"""Read one note arrangement on stdin. Write a new project and optional preview."""
import argparse
import json
import sys

import numpy as np
from engine import OPTIONS, render, wav
from factory_mcp import LIMIT, build_project, save_project
from server import midi


def preview(project):
    mix = None
    for track in project['tracks']:
        if not track['notes']:
            continue
        mid = midi(dict(part=track['part'], notes=track['notes'],
                        bpm=project['bpm'], beats=project['bars']*4))
        audio = render(track['part'], mid, track['preset'])
        if mix is None:
            mix = np.zeros_like(audio)
        mix += audio * 10**((track['volume']+project['master'])/20)
    peak = np.max(np.abs(mix))
    if not np.isfinite(peak) or peak < 1e-7:
        raise ValueError('Silent or invalid mix')
    if peak > .9:
        mix *= .9/peak
    return wav(mix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--instruments', action='store_true')
    parser.add_argument('--project-only', action='store_true')
    args = parser.parse_args()
    if args.instruments:
        from engine import guitar_ready
        print(json.dumps({**OPTIONS,'guitar':[n if guitar_ready(i) else n+' (not installed)' for i,n in enumerate(OPTIONS['guitar'])]}))
        return
    data = sys.stdin.buffer.read(LIMIT+1)
    if len(data)>LIMIT:
        parser.error('Maximum input is 512 KiB')
    try:
        project = build_project(json.loads(data))
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        parser.error('Invalid arrangement. Check bpm, MIDI ranges, duration and note counts.')
    path = save_project(project)
    print(path, flush=True)
    if not args.project_only:
        audio = preview(project)
        with path.with_suffix('.wav').open('xb') as file:
            file.write(audio)
        print(path.with_suffix('.wav'))


if __name__ == '__main__':
    main()

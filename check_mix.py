"""Optional Playwright test. Pass a local .musicfactory file and a new WAV path
to also export the unmodified composition before the ten-track stress test.
"""
import json
import os
import sys
import time
import wave
from pathlib import Path
from threading import Thread
import numpy as np
from playwright.sync_api import sync_playwright
from server import Handler, ThreadingHTTPServer


def export(page, count, dest=None):
    assert page.evaluate('song.tracks.filter(t=>t.buffer && audible(t)).length') == count
    page.click('#play')
    deadline = time.monotonic()+5
    while not page.evaluate("live && position() > 0.1") and time.monotonic()<deadline:
        page.wait_for_timeout(50)
    assert page.evaluate('live && position() > 0.1')
    assert page.evaluate('Array.from(live.nodes.values()).filter(n=>n.amp.gain.value>0).length') == count
    page.click('#play')
    with page.expect_download(timeout=60000) as event:
        page.click('#export')
    path = event.value.path()
    with wave.open(str(path)) as f:
        assert (f.getframerate(), f.getnchannels(), f.getsampwidth()) == (44100, 2, 2)
        assert abs(f.getnframes()/44100-page.evaluate('duration()')) < .001
        peak = 0
        while data := f.readframes(44100):
            peak = max(peak, abs(np.frombuffer(data, dtype='<i2').astype(int)).max())
        assert 32 < peak <= 29492
        print(count, 'sources, frames', f.getnframes(), 'peak', peak, flush=True)
    if dest:
        with open(dest,'xb') as out:
            out.write(path.read_bytes())


def check(page, url):
    page.goto(url)
    page.wait_for_selector('#addTrack')
    if len(sys.argv) == 3:
        page.evaluate('p=>load(p)', json.loads(Path(sys.argv[1]).read_bytes()))
        export(page, page.evaluate('song.tracks.filter(t=>t.buffer && audible(t)).length'), sys.argv[2])
    page.evaluate("""async () => {
        const p=blank()
        p.bars=song.bars
        p.bpm=song.bpm
        for(const part of ['guitar','bass','keys','drums','guitar'])p.tracks.push(emptyTrack(part))
        const pitches={guitar:60,bass:35,keys:60,drums:38}
        for(const [i,t] of p.tracks.entries()){
            if(t.part==='voice'){
                // Exercise an imported audio slot with sampled guitar, no synthetic vocal.
                t.raw=await request('render',{part:'guitar',preset:1,studioQuality:true,
                    notes:[[0,64,1,84]],beats:p.bars*4,bpm:p.bpm})
                continue
            }
            t.studioQuality=true
            t.notes=Array.from({length:p.bars*4},(_,j)=>[j,pitches[t.part],.4,70+i])
        }
        await load(p)
    }""")
    export(page, 10)
    page.evaluate('song.tracks[9].solo=true')
    export(page, 1)


if __name__ == '__main__':
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as http, sync_playwright() as pw:
        Thread(target=http.serve_forever, daemon=True).start()
        try:
            browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
            check(browser.new_page(), f'http://127.0.0.1:{http.server_port}/')
            browser.close()
        finally:
            http.shutdown()

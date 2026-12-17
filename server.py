import io, json, mido, threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from engine import guitar_ready, OPTIONS, render, notes, wav, available
from performance import shape
PARTS=tuple(OPTIONS)
def events(mid,bpm):
    rows,_=notes(mid)
    return [[round(t*bpm/60,5),n,round(d*bpm/60,5),v] for t,n,v,d in rows]


def midi(data):
    part=data['part']
    bpm=int(data['bpm'])
    if part not in PARTS or not 50<=bpm<=220: raise ValueError('Check tempo and instrument')
    rows=data['notes']
    if not 0<len(rows)<=4096: raise ValueError('Add at least one note')
    out=mido.MidiFile(ticks_per_beat=480)
    tr=out.add_track()
    tr.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(bpm)))
    ev=[]
    for t,n,d,v in rows:
        if not (0<=t and 0<d and (t+d)*60/bpm<=300 and 0<=n<=127 and 1<=v<=127):
            raise ValueError('Check notes and keep the track under 5 minutes')
        tick=round(t*480)
        ev.extend([(tick,int(n),int(v)),(tick+max(1,round(d*480)),int(n),0)])
    prev=0
    for tick,n,v in sorted(ev):
        tr.append(mido.Message('note_on',note=n,velocity=v,time=tick-prev,channel=9 if part=='drums' else 0))
        prev=tick
    tr.append(mido.MetaMessage('end_of_track',time=max(0,min(round(data.get('beats',0)*480),bpm*2400)-prev)))
    return out


ROOT = Path(__file__).resolve().parent
FILES = {'/credits-es': ('CREDITOS.md', 'text/plain; charset=utf-8'),'/': ('studio/index.html', 'text/html; charset=utf-8'),
         '/credits': ('CREDITS.md', 'text/plain; charset=utf-8'),
         '/style.css': ('studio/style.css', 'text/css')}
for script in ('audio', 'studio', 'capture', 'i18n'):
    FILES['/'+script+'.js'] = ('studio/'+script+'.js', 'text/javascript')
lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, data, kind='application/json', status=200):
        if kind == 'application/json':
            data = json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Permissions-Policy', 'microphone=(self), camera=(), geolocation=()')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def valid(self):
        host = '127.0.0.1:' + str(self.server.server_port)
        return (self.headers.get_all('Host') == [host] and
                self.headers.get_all('Origin', [] if self.command=='POST' else ['http://'+host]) == ['http://'+host])

    def do_GET(self):
        if not self.valid():
            return self.send({}, status=403)
        if self.path == '/favicon.ico': return self.send(b'', 'image/x-icon', 204)
        if self.path == '/session':
            return self.send(dict(options=OPTIONS, bpm=100, missingGuitars=[i for i in range(5,len(OPTIONS['guitar'])) if not guitar_ready(i)]))
        if self.path not in FILES:
            return self.send({}, status=404)
        path, kind = FILES[self.path]
        self.send((ROOT/path).read_bytes(), kind)

    def do_POST(self):
        if not self.valid():
            return self.send({}, status=403)
        if self.path not in ('/parse','/render','/midi','/performance'):
            return self.send({}, status=404)
        if not lock.acquire(False):
            return self.send({'error':'Studio busy'}, status=429)
        try:
            self.connection.settimeout(10)
            size = int(self.headers.get('Content-Length', 0))
            if self.headers.get('Transfer-Encoding') or not 0 < size <= 524288:
                return self.send({'error':'Invalid size. Limit 512 KiB.'}, status=413)
            raw = self.rfile.read(size)
            if self.path == '/parse':
                if raw[:4]!=b'MThd' or int.from_bytes(raw[10:12],'big')>64:
                    raise ValueError()
                mid = mido.MidiFile(file=io.BytesIO(raw))
                bpm = round(mido.tempo2bpm(next((e.tempo for e in mid if e.type=='set_tempo'),500000)))
                return self.send(dict(notes=events(mid,bpm), bpm=bpm))
            data = json.loads(raw)
            if self.path == '/performance':
                shaped = shape(data['part'], data['bpm'], data['notes'], data['beats'], data.get('seed',17))
                return self.send({'notes':shaped})
            mid = midi(data)
            if self.path == '/midi':
                buf = io.BytesIO()
                mid.save(file=buf)
                return self.send(buf.getvalue(),'audio/midi')
            part, preset = data['part'], data['preset']
            if type(preset)!=int or not 0<=preset<len(OPTIONS[part]):
                raise ValueError()
            if part=='guitar' and not guitar_ready(preset):
                return self.send({'error':'Install '+('Green via setup' if preset<8 else 'Standard Guitar per README')+' and restart.'},status=400)
            if data.get('studioQuality',False) is True and not available(part):
                return self.send({'error':'Studio quality requires installed samples. Restart setup to install the missing library.'},status=400)
            self.send(wav(render(part,mid,preset,studio_quality=data.get('studioQuality',False) is True,bpm=int(data['bpm']))),'audio/wav')
        except Exception:
            self.send({'error':'Check instrument, MIDI and notes. Limit 4096 notes and five minutes.'},status=400)
        finally:
            lock.release()


if __name__ == '__main__':
    import webbrowser
    with ThreadingHTTPServer(('127.0.0.1',18764),Handler) as server:
        print('Open / Abrir http://127.0.0.1:18764/  |  Ctrl+C to stop / para cerrar')
        webbrowser.open('http://127.0.0.1:18764/')
        server.serve_forever()

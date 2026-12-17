import http.client as http_module
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import engine
import factory_mcp as mcp
import server


class Studio(unittest.TestCase):
    def test_interrupted_install(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(engine, 'BANK', Path(tmp)):
            for part, count in [('bass',112), ('drums',44)]:
                files = engine._REQUIRED[part]
                self.assertEqual(len(files), count)
                for name, size in files.items():
                    with (Path(tmp)/name).open('wb') as f:
                        f.truncate(size)
                self.assertTrue(engine.available(part))
                (Path(tmp)/name).write_bytes(b'x')
                self.assertFalse(engine.available(part))
                (Path(tmp)/name).unlink()
                self.assertFalse(engine.available(part))
            with patch.object(engine, '_KEY_FILES', {'two.flac','one.flac'}):
                (Path(tmp)/'one.flac').write_bytes(b'x')
                self.assertFalse(engine.available('keys'))

    def test_instruments(self):
        for part, pitch in zip(server.PARTS,[55,35,60,36]):
            mid=server.midi(dict(part=part,bpm=120,notes=[[0,pitch,1,80]]))
            self.assertEqual(server.events(mid,120),[[0,pitch,1,80]])
            for i in range(len(engine.OPTIONS[part])):
                if part=='guitar' and not engine.guitar_ready(i):
                    with self.assertRaises(ValueError):
                        engine.render(part,mid,i)
                    continue
                samples=engine.render(part,mid,i)
                self.assertGreater(abs(samples).max(),.01)
                self.assertEqual(engine.wav(samples)[:4],b'RIFF')
            with patch.object(engine,'available',return_value=False):
                self.assertGreater(abs(engine.render(part,mid)).max(),.01)

    def test_access(self):
        with server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler) as http:
            thread=threading.Thread(target=http.serve_forever)
            thread.start()
            try:
                host='127.0.0.1:'+str(http.server_port)
                def check(status,path='/',method='GET',body=b'',**headers):
                    client=http_module.HTTPConnection(host,timeout=5)
                    client.request(method,path,body,headers)
                    response=client.getresponse()
                    self.assertEqual(response.status,status)
                    self.assertIsNone(response.getheader('Access-Control-Allow-Origin'))
                    response.read()
                    client.close()
                check(200)
                check(200,"/i18n.js")
                check(200,"/credits-es")
                check(403,Host='evil.example')
                check(403,Origin='https://evil.example')
                for path in ('/.git/config','/../server.py','/.cache/','/generated/','/status'):
                    check(404,path)
                check(403,'/render','POST')
                headers=dict(Origin='http://'+host)
                check(400,'/parse','POST',b'bad midi',**headers)
                check(413,'/render','POST',b'',**headers)
                check(400,'/render','POST',b'{}',**headers)
                check(200,'/render','POST',b'{"part":"keys","bpm":120,"preset":0,"notes":[[0,60,1,80]]}',**headers)
                check(200,'/performance','POST',b'{"part":"keys","bpm":120,"beats":4,"notes":[[0,60,1,80]]}',**headers)
                with patch.object(server,'available',return_value=False):
                    check(400,'/render','POST',b'{"part":"keys","bpm":120,"preset":0,"studioQuality":true,"notes":[[0,60,1,80]]}',**headers)
            finally:
                http.shutdown()
                thread.join()

    def test_protocol(self):
        lines=[dict(id=i,jsonrpc='2.0',method=method,params={})
               for i,method in enumerate(['initialize','tools/list','files/read'])]
        result=subprocess.check_output([sys.executable,'-I',mcp.__file__],
                  input=''.join(json.dumps(x)+'\n' for x in lines), text=True)
        init,tools,error=map(json.loads,result.splitlines())
        self.assertIn('tools',init['result']['capabilities'])
        self.assertEqual(len(tools['result']['tools']),2)
        self.assertEqual(error['error']['code'],-32601)

    def test_project_boundary(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(mcp,'OUTPUT',Path(tmp).resolve()):
            args=dict(bpm=120,keys=[[0,60,1,80]])
            for extra in [dict(path='../x'),dict(bpm=True),dict(keys=[[0,62,float('nan'),90]]),
                          dict(keys=[[0,60,900,80]]),dict(keys=[]),dict(voice=[])]:
                with self.assertRaises(ValueError):
                    mcp.create(args|extra)
            self.assertFalse(list(Path(tmp).iterdir()))
            for i in range(2):
                mcp.dispatch('tools/call',dict(name='create_project',arguments=args))
            paths=list(Path(tmp).glob('*.musicfactory'))
            self.assertEqual(len(paths),2)
            self.assertEqual(json.loads(paths[0].read_text())['tracks'][2]['notes'],args['keys'])

    def test_bundled_guitar(self):
        import hashlib
        root = Path(__file__).parent / 'fsbs'
        manifest = json.loads((root/'manifest.json').read_text())
        self.assertEqual(len(manifest),122)
        for name, (_, digest) in manifest.items():
            path = root/name
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)
            self.assertGreater(abs(engine.sample(path)).max(), .1)
        self.assertEqual(len(engine.FSBS),19)
        with patch.object(engine,'STANDARD',False), tempfile.TemporaryDirectory() as tmp:
            with patch.object(engine,'CACHE',Path(tmp)):
                mid=server.midi(dict(part='guitar',bpm=110,notes=[[0,40,.25,54],[1,40,.5,99]]))
                for preset in range(5):
                    self.assertGreater(abs(engine.render('guitar',mid,preset)).max(),.01)

    def test_ten_tracks(self):
        extra=[dict(part='guitar',preset=1,notes=[[0,64,1,80]]) for _ in range(5)]
        p=mcp.build_project(dict(bpm=158,extra_tracks=extra))
        self.assertEqual(len(p['tracks']),10)
        self.assertEqual(p['tracks'][5]['preset'],1)
        self.assertEqual(p['tracks'][4]['part'],'voice')
        self.assertEqual(len(mcp.build_project(dict(bpm=120,keys=[[0,60,1,80]]))['tracks']),5)
        for bad in [extra+[extra[0]], [dict(part='voice',notes=[])],
                    [dict(part='bass',preset=4,notes=[[0,36,1,80]])]]:
            with self.assertRaises(ValueError):
                mcp.build_project(dict(bpm=158,extra_tracks=bad))

    def test_performance(self):
        from performance import shape
        rows=[[0,52,1,90],[0,56,1,90],[0,59,1,90],[2,59,1,90]]
        take=shape('guitar',158,rows,4)
        self.assertEqual(take,shape('guitar',158,rows,4))
        self.assertEqual(sorted(r[1] for r in take),sorted(r[1] for r in rows))
        self.assertGreater(len({r[0] for r in take[:3]}),1)
        self.assertTrue(all(0<=b<b+d<=4 and 1<=v<=127 for b,n,d,v in take))
        with self.assertRaises(ValueError):
            shape('guitar',158,[[0,60,5,80]],4)

    def test_studio_guitar_render(self):
        import numpy as np
        mid=server.midi(dict(part='guitar',bpm=158,notes=[[0,64,2,85],[2,67,2,92]],beats=4))
        normal=engine.render('guitar',mid,1)
        studio=engine.render('guitar',mid,1,studio_quality=True,bpm=158)
        self.assertEqual(normal.shape,studio.shape)
        self.assertTrue(np.all(np.isfinite(studio)))
        self.assertGreater(abs(studio).max(),.01)
        self.assertFalse(np.allclose(normal,studio))
        with patch.object(engine,'available',return_value=False):
            with self.assertRaises(ValueError):
                engine.render('guitar',mid,1,studio_quality=True,bpm=158)

    def test_preview(self):
        import compose, wave, io
        project=mcp.build_project(dict(bpm=120,guitar=[[0,55,1,80]],keys=[[1,60,1,80]]))
        with wave.open(io.BytesIO(compose.preview(project))) as result:
            self.assertEqual(result.getnchannels(),2)
            self.assertEqual(result.getframerate(),44100)
            self.assertTrue(any(result.readframes(result.getnframes())))

class GuitarPresets(unittest.TestCase):
    def test_preset_ids(self):
        p = mcp.build_project(dict(bpm=158,guitar_preset=5,guitar=[[0,52,.5,90]],
            extra_tracks=[dict(part='guitar',preset=i,notes=[[0,68,.5,90]]) for i in range(6,10)]))
        self.assertEqual([p['tracks'][0]['preset']]+[t['preset'] for t in p['tracks'][5:]],list(range(5,10)))
        with self.assertRaises(ValueError):
            mcp.build_project(dict(bpm=158,guitar_preset=10,guitar=[[0,52,.5,90]]))

    def test_clean_and_drive(self):
        if not engine.guitar_ready(5):
            self.skipTest('Green not installed')
        mid=server.midi(dict(part='guitar',bpm=158,notes=[[0,28,.2,65],[1,67,.5,86],[1.5,69,2,85],[4,88,.3,74]]))
        sounds=[engine.render('guitar',mid,i) for i in range(5,8)]
        for x in sounds:
            self.assertTrue(.01 < abs(x).max() < .81)
        self.assertFalse((sounds[0]==sounds[1]).all())
        self.assertFalse((sounds[1]==sounds[2]).all())

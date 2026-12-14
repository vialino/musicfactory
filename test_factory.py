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
    def test_instruments(self):
        for part, pitch in zip(server.PARTS,[55,35,60,36]):
            mid=server.midi(dict(part=part,bpm=120,notes=[[0,pitch,1,80]]))
            self.assertEqual(server.events(mid,120),[[0,pitch,1,80]])
            for i in range(len(engine.OPTIONS[part])):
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

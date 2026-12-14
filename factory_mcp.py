"""Local MCP stdio server. No network, project reads or caller-controlled paths."""
import json
import math
from pathlib import Path
import secrets
import sys

OUTPUT = Path(__file__).resolve().parent / 'generated'
PARTS = ('guitar', 'bass', 'keys', 'drums')
LIMIT = 131072
TRACK = {'type':'array', 'maxItems':1024, 'items':{
    'type':'array', 'minItems':4, 'maxItems':4, 'items':{'type':'number'}}}
TOOLS = [
    dict(name='instruments', description='List studio instruments, ranges and note format.',
         inputSchema={'type':'object','properties':{},'additionalProperties':False}),
    dict(name='create_project', description=(
        'Write one new local .musicfactory file in generated/. Open it manually in Studio. '
        'Each instrument takes rows [start beat from zero, MIDI pitch, length in beats, velocity]. '
        '4/4, max 120 bars or 300 seconds. Include at least one instrument.'),
        inputSchema={'type':'object', 'additionalProperties':False, 'required':['bpm'],
                     'properties':{'bpm':{'type':'integer','minimum':50,'maximum':220},
                                   **{p:TRACK for p in PARTS}}})]


def build_project(args):
    bpm = args['bpm']
    if type(bpm)!=int or not 50<=bpm<=220 or set(args)-set(PARTS)-{'bpm'}:
        raise ValueError()
    end = 0
    tracks = []
    for part in (*PARTS,'voice'):
        rows = args.get(part, [])
        if type(rows)!=list or len(rows)>1024:
            raise ValueError()
        for row in rows:
            if type(row)!=list or not all(type(v) in (float,int) and math.isfinite(v) for v in row):
                raise ValueError()
            beat, pitch, length, velocity = row
            if (beat<0 or length<1/480 or type(pitch)!=int or type(velocity)!=int
                    or not 1<=velocity<=127 or not 0<=pitch<=127
                    or part=='guitar' and not 28<=pitch<=88
                    or part=='bass' and not 16<=pitch<=72
                    or part=='drums' and pitch not in (36,37,38,41,42,45,47,49)):
                raise ValueError()
            end = max(end, beat+length)
        tracks.append(dict(part=part, notes=rows, volume=-4, mute=False, solo=False,
                           offset=0, pan=0, preset=0, label='', raw=None, asset=None, history=[]))
    bars = math.ceil(end/4)
    if not 1<=bars<=120 or 240*bars>300*bpm:
        raise ValueError()
    project = dict(version=1, title='Untitled', bars=bars, bpm=bpm, master=-8,
                   words='', form=False, tracks=tracks)
    return project


def save_project(project):
    OUTPUT.mkdir(mode=0o700, exist_ok=True)
    if OUTPUT.resolve()!=OUTPUT or sum(1 for _ in OUTPUT.iterdir())>=100:
        raise ValueError()
    name = secrets.token_hex(12)+'.musicfactory'
    with (OUTPUT/name).open('x',encoding='utf8') as file:
        json.dump(project,file,allow_nan=False)
    return OUTPUT/name


def create(args):
    name = save_project(build_project(args)).name
    return 'Open generated/'+name+' in Music Factory.'


def dispatch(method, params):
    if method=='initialize':
        version=params.get('protocolVersion')
        if version not in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25'):
            version='2025-06-18'
        return dict(protocolVersion=version, capabilities={'tools':{}},
                    serverInfo=dict(name='music-factory',version='1.0.0'))
    if method=='ping':
        return {}
    if method=='tools/list':
        return dict(tools=TOOLS)
    if method!='tools/call':
        raise LookupError()
    name, args = params['name'], params.get('arguments',{})
    if name=='instruments' and args=={}:
        text=('Guitar 28–88, bass 16–72, keys 0–127, drums 36/37/38/41/42/45/47/49. '
              'Use [start beat, MIDI pitch, duration beats, velocity 1–127]. '
              'Studio selects locally installed samples or built-in synthesis.')
    elif name=='create_project' and type(args)==dict:
        text=create(args)
    else:
        raise ValueError()
    return dict(content=[dict(type='text',text=text)])


def main():
    stream=sys.stdin.buffer
    while line:=stream.readline(LIMIT+1):
        ident=None
        try:
            if len(line)>LIMIT:
                while line and not line.endswith(b'\n'):
                    line=stream.readline(LIMIT+1)
                raise ValueError()
            req=json.loads(line)
            if not isinstance(req,dict) or req.get('jsonrpc')!='2.0':
                raise ValueError()
            if 'id' not in req:
                continue
            if type(req['id']) not in (str,int):
                raise ValueError()
            ident=req['id']
            result=dispatch(req['method'],req.get('params',{}))
            response=dict(result=result)
        except Exception as exc:
            code=-32601 if type(exc)==LookupError else -32602
            response=dict(error=dict(code=code,message='Unknown method, invalid input or output unavailable'))
        print(json.dumps(dict(jsonrpc='2.0',id=ident,**response)),flush=True)


if __name__=='__main__':
    main()

import onnx,onnxruntime as ort,numpy as np,glob,csv,json
from onnx import helper as h
from kokoro_onnx import Kokoro
from scipy.ndimage import gaussian_filter1d
from scipy.io.wavfile import write
from pathlib import Path
import argparse, hashlib
parser=argparse.ArgumentParser(description="Render an IPA and MIDI guide score as 24 kHz mono WAV")
parser.add_argument("score",type=Path)
parser.add_argument("output",type=Path)
args=parser.parse_args()
score=json.loads(args.score.read_text(encoding="utf-8"))
if not (50<=score["bpm"]<=220 and 1<=score["bars"]<=275 and 240*score["bars"]/score["bpm"]<=300):
    parser.error("Use a Music Factory tempo and duration of up to five minutes.")
if args.output.exists(): parser.error("Choose a new output file.")
model='kokoro-v1.0.int8.onnx'
for name,digest in [(model,"6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb"),("voices-v1.0.bin","bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d")]:
    with open(name,"rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=digest: parser.error("Unexpected model file "+name)

k=Kokoro(model,'voices-v1.0.bin')
m=onnx.load(model)
g=m.graph
g.input.extend([h.make_tensor_value_info('lengths',1,[1,None]),h.make_tensor_value_info('melody',1,[1,1,None])])
for n in g.node:
 if n.name=='/encoder/Clip': n.input[0]='lengths'
 if n.name=='/encoder/Squeeze': n.input[0]='sung'
i=next(i for i,n in enumerate(g.node) if n.name=='/encoder/Squeeze')
g.initializer.append(h.make_tensor('threshold',1,[],[75]))
for node in reversed([h.make_node('Greater',['/encoder/F0_proj/Conv_output_0','threshold'],['voiced']),h.make_node('Where',['voiced','melody','/encoder/F0_proj/Conv_output_0'],['sung'])]):g.node.insert(i,node)
opt=ort.SessionOptions();opt.intra_op_num_threads=3
ses=ort.InferenceSession(m.SerializeToString(),opt)
S=24000
B=60/score['bpm']
def sing(bar,ipa,notes):
 ids=[0];dur=[5];f0=[];pitch=notes[0][1]
 for i,(sy,(start,n,d)) in enumerate(zip(ipa.split(),notes,strict=True)):
  chars=[c for c in sy if k.tokenizer.tokenize(c)]
  steps=round(((notes[i+1][0]-start) if i+1<len(notes) else d)*B*40)
  if not chars or steps<len(chars) or steps>240: raise ValueError(f'Check syllable timing in bar {bar}')
  weights=np.array([9 if c in 'iɪɑɛæəɚuʊʌɜɔoea' else 4 if c in 'ː' else 1 if c in 'ˈˌɹjl' else 2 for c in chars])
  lengths=np.ones(len(chars),int)
  for _ in range(steps-len(chars)):lengths[np.argmax(weights/lengths)]+=1
  for c,v in zip(chars,lengths):ids+=k.tokenizer.tokenize(c);dur.append(v)
  t=np.arange(steps*2)/80
  f0.extend(n-.25*np.exp(-t/.04)+.095*np.sin(2*np.pi*5.25*t)*np.clip((t-.16)*4,0,1)-.08*t)
 dur+=[8];ids+=[0]
 f0=np.pad(f0,(10,16),mode='edge')
 hz=440*2**((gaussian_filter1d(f0,1.65)-69)/12)
 style=k.voices[score.get('voice','af_heart')][len(ids)-2]
 x=ses.run(None,dict(tokens=np.array([ids],np.int64),style=style.reshape(1,256),speed=np.ones(1,'f'),lengths=np.array([dur],'f'),melody=hz.astype('f')[None,None]))[0].ravel()
 print(bar,len(x)/S,abs(x).max(),flush=True)
 x*=.75/max(.01,abs(x).max());x[:400]*=np.linspace(0,1,400);x[-1600:]*=np.linspace(1,0,1600)
 return x

y=np.zeros(round(score['bars']*4*B*S),'f')
for item in score['phrases']:
    b=item['bar']
    notes=item['notes']
    if not (1<=b<=score['bars'] and 1<=len(notes)<=32 and len(item['ipa'])<=240 and all(0<=t<32 and 36<=n<=84 and 0<d<=8 for t,n,d in notes)):
        raise ValueError('Check phrase at bar '+str(b))
    x=sing(b,item['ipa'],notes)
    a=round(((b-1)*4*B+notes[0][0]*B-.145)*S)
    if a<0: x=x[-a:];a=0
    if a>=len(y): raise ValueError('Phrase outside song')
    y[a:a+len(x)]+=x[:len(y)-a]
with args.output.open('xb') as f:
    write(f,S,(np.clip(y,-1,1)*32767).astype('int16'))

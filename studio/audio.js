'use strict';
const $=id=>document.getElementById(id)
const rate=44100
const gainOf=db=>10**(db/20)
function clockText(seconds){
  const n=Math.max(0,Math.floor(seconds))
  return [Math.floor(n/60),n%60].map(x=>String(x).padStart(2,'0')).join(':')
}
function wav(channels,rate){
  const c=channels.length,n=channels[0].length,bytes=n*c*2
  const buffer=new ArrayBuffer(44+bytes),v=new DataView(buffer)
  function put(pos,s){for(let i=0;i<s.length;i++)v.setUint8(pos+i,s.charCodeAt(i))}
  put(0,'RIFF');v.setUint32(4,36+bytes,true);put(8,'WAVEfmt ');v.setUint32(16,16,true)
  v.setUint16(20,1,true);v.setUint16(22,c,true);v.setUint32(24,rate,true)
  v.setUint32(28,rate*c*2,true);v.setUint16(32,c*2,true);v.setUint16(34,16,true)
  put(36,'data');v.setUint32(40,bytes,true)
  for(let i=0,k=44;i<n;i++)for(let ch=0;ch<c;ch++,k+=2)
    v.setInt16(k,Math.round(32767*Math.max(-1,Math.min(1,channels[ch][i]))),true)
  return new Blob([buffer],{type:'audio/wav'})
}
const ctx=new AudioContext({sampleRate:rate})
let live=null,offset=0,looping=false,clickOn=false,rec=null,workletReady=false
function duration(){return Math.max(240*song.bars/song.bpm,...song.tracks.map(t=>t.buffer?t.buffer.duration+t.offset:0))}
function position(){return live?Math.max(0,ctx.currentTime-live.origin):offset}
function audible(t){return !t.mute&&(!song.tracks.some(x=>x.solo)||t.solo)}
function schedule(c,at,pos,monitor=false){
  const master=c.createGain(),sources=[],nodes=new Map()
  master.gain.value=gainOf(song.master);master.connect(c.destination)
  for(const t of song.tracks){
    if(!t.buffer||pos>=t.offset+t.buffer.duration)continue
    const src=c.createBufferSource(),amp=c.createGain(),pan=c.createStereoPanner()
    src.buffer=t.buffer;src.connect(amp).connect(pan).connect(master)
    amp.gain.value=audible(t)?gainOf(t.volume):0;pan.pan.value=t.pan
    src.start(at+Math.max(0,t.offset-pos),Math.max(0,pos-t.offset))
    sources.push(src);nodes.set(t,{amp,pan})
  }
  if(monitor&&clickOn){
    const sec=60/song.bpm
    for(let i=Math.ceil(pos/sec);i*sec<duration();i++)tick(c,at+i*sec-pos,i%4===0,sources)
  }
  return {master,sources,nodes,origin:at-pos}
}
function tick(c,when,accent,sources){
  const osc=c.createOscillator(),gain=c.createGain()
  osc.frequency.value=accent?1250:830;gain.gain.setValueAtTime(.12,when)
  gain.gain.exponentialRampToValueAtTime(.0001,when+.056)
  osc.connect(gain).connect(c.destination);osc.start(when);osc.stop(when+.06);sources.push(osc)
}
function updateLevels(){
  if(!live)return
  live.master.gain.setTargetAtTime(gainOf(song.master),ctx.currentTime,.012)
  for(const [t,{amp,pan}] of live.nodes){
    amp.gain.setTargetAtTime(audible(t)?gainOf(t.volume):0,ctx.currentTime,.012)
    pan.pan.setTargetAtTime(t.pan,ctx.currentTime,.012)
  }
}
function stop(reset=false){
  if(live){
    offset=Math.min(duration(),position())
    for(const src of live.sources)try{src.stop()}catch{}
    live.master.disconnect();live=null
  }
  if(reset)offset=0
  $('play').textContent='▶'
}
async function play(){
  if(rec)return finishRecording()
  if(live)return stop()
  await ctx.resume()
  if(offset>=duration()-.01)offset=0
  live=schedule(ctx,ctx.currentTime+.04,offset,true)
  $('play').textContent='Ⅱ'
}
function seek(seconds){
  if(rec)return
  const resume=!!live;stop();offset=Math.min(duration(),Math.max(0,seconds))
  if(resume)play()
}
async function exportMix(){
  if(!song.tracks.some(t=>t.buffer&&audible(t)))throw Error('Choose an audible track first.')
  const offline=new OfflineAudioContext(2,Math.ceil(duration()*rate),rate)
  schedule(offline,0,0)
  const b=await offline.startRendering(),channels=[b.getChannelData(0),b.getChannelData(1)]
  let peak=0
  for(const a of channels)for(let i=0;i<a.length;i++)peak=Math.max(peak,Math.abs(a[i]))
  if(peak>.9)for(const a of channels)for(let i=0;i<a.length;i++)a[i]*=.9/peak
  download(wav(channels,rate),song.title+'.wav')
}
async function recordTake(t){
  if(rec)return finishRecording()
  stop()
  if(offset>=duration()-.1)offset=0
  await ctx.resume()
  if(!workletReady){await ctx.audioWorklet.addModule('/capture.js');workletReady=true}
  const stream=await navigator.mediaDevices.getUserMedia({audio:{autoGainControl:false,echoCancellation:false,noiseSuppression:false},video:false})
  try{
    const source=ctx.createMediaStreamSource(stream),node=new AudioWorkletNode(ctx,'take')
    const sec=60/song.bpm,first=ctx.currentTime+.2,at=first+4*sec
    rec={t,stream,node,source,start:offset,chunks:[],at}
    node.port.onmessage=e=>{if(rec&&rec.node===node)rec.chunks.push(e.data)}
    source.connect(node);node.connect(ctx.destination)
    live=schedule(ctx,at,offset,true)
    if(live.nodes.has(t))live.nodes.get(t).amp.gain.value=0
    for(let i=0;i<4;i++)tick(ctx,first+i*sec,!i,live.sources)
    $('play').textContent='■';$('record').textContent=tr('■ Finish take');$('record').classList.add('live')
    document.body.classList.add('recording')
  }catch(e){stream.getTracks().forEach(x=>x.stop());rec=null;throw e}
}
async function finishRecording(){
  if(!rec)return
  const {t,stream,node,source,start,chunks,at}=rec
  rec=null;stop();stream.getTracks().forEach(x=>x.stop());source.disconnect();node.disconnect()
  document.body.classList.remove('recording');offset=start;details()
  const cut=Math.round(at*ctx.sampleRate)
  const last=chunks.at(-1)
  if(!last||last.frame+last.data.length-cut<.1*ctx.sampleRate)return notice('Recording cancelled before the take started.')
  const data=new Float32Array(last.frame+last.data.length-cut)
  for(const {frame,data:a} of chunks){
    if(frame+a.length<=cut)continue
    data.set(a.subarray(Math.max(0,cut-frame)),Math.max(0,frame-cut))
  }
  await audioTake(t,wav([data],ctx.sampleRate),language==='es'?'Toma de voz':'Mic take',start)
  notice('Take captured. Adjust the timing in milliseconds if needed.')
}

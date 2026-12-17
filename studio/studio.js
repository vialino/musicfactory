'use strict';
let song,config,selected=0,busy=false,db,saveTimer,revision=0
const ids=['guitar','bass','keys','drums','voice']
const trackNames=['Guitar','Bass','Keys','Drums','Vocals']
const MAX_TRACKS=10
const partNames=Object.fromEntries(ids.map((p,i)=>[p,trackNames[i]]))
function trackTitle(i){const part=song.tracks[i].part, count=song.tracks.slice(0,i+1).filter(t=>t.part===part).length;return tr(partNames[part])+(count>1?' '+count:'')}
function trackColor(i){return colors[i%colors.length]}
function emptyTrack(part){return {part,volume:defaults[ids.indexOf(part)],mute:false,solo:false,pan:0,offset:0,preset:0,notes:[],asset:null,label:'',raw:null,history:[]}}
let names=trackNames.map(tr)
let messageKey='', saveKey=''
function savedStatus(key){saveKey=key;$('saved').textContent=tr(key)}
$('language').onchange=e=>{
  if(busy||rec||requestingMic){e.target.value=language;return}
  language=e.target.value
  try{localStorage.setItem('musicFactoryLanguage',language)}catch{}
  localizeShell()
  names=trackNames.map(tr)
  savedStatus(saveKey)
  $('msg').textContent=tr(messageKey)
  $('expand').textContent=document.querySelector('.lyrics.full')?tr('Collapse ↙'):tr('Expand ↗')
  if(song)draw()
}
const colors=['#ffc16d','#bda2ff','#6dd9ce','#8bb7ff','#f08eab']
const defaults=[-1.3,-1.9,-3,-4.3,0]
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
function notice(s,error=false){messageKey=s;$('msg').textContent=tr(s);$('msg').classList.toggle('err',error)}
async function task(label,fn){
  if(busy||rec)return
  busy=true;notice(label);document.body.classList.add('busy')
  try{await fn();notice('Ready · Select a track to edit or record')}
  catch(e){notice(e.message||String(e),true);console.error(e)}
  finally{busy=false;document.body.classList.remove('busy')}
}
function download(blob,name){
  const a=document.createElement('a');a.download=name.replace(/[\\/:*?"<>|]/g,'-')
  a.href=URL.createObjectURL(blob);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000)
}
async function request(path,data){
  const r=await fetch('/'+path,data?{method:'POST',body:data instanceof Blob?data:JSON.stringify(data)}:{})
  if(!r.ok)throw Error((await r.json().catch(()=>({}))).error||'Audio engine unavailable. Restart Music Factory.')
  return r.headers.get('Content-Type').includes('json')?r.json():r.blob()
}
function blank(){
  return {version:1,title:tr('Untitled'),bpm:100,bars:8,form:false,master:-8,words:'',
    tracks:ids.map((part,i)=>({part,volume:defaults[i],mute:false,solo:false,pan:0,offset:0,preset:0,
      notes:[],asset:null,label:'',raw:null,history:[]}))}
}
function snapshot(t){
  const {buffer,history,...rest}=t
  return rest
}
function project(){
  return {...song,tracks:song.tracks.map(t=>({...snapshot(t),history:t.history}))}
}
function connect(){
  return new Promise((ok,no)=>{
    const req=indexedDB.open('MusicFactoryStandalone',1)
    req.onupgradeneeded=()=>req.result.createObjectStore('session')
    req.onsuccess=()=>{db=req.result;const read=db.transaction('session').objectStore('session').get('current')
      read.onsuccess=()=>ok(read.result);read.onerror=()=>no(read.error)}
    req.onerror=()=>no(req.error)
  })
}
function changed(){
  savedStatus('· Saving…')
  clearTimeout(saveTimer)
  ++revision
  saveTimer=setTimeout(flushSave,250)
}
function flushSave(){
  if(!saveTimer)return
  clearTimeout(saveTimer)
  saveTimer=null
  const id=revision
  const failed=()=>{if(id===revision)savedStatus('· Use Save project')}
  if(!db)return failed()
  try{
    const tx=db.transaction('session','readwrite')
    tx.oncomplete=()=>{if(id===revision)savedStatus('· Saved here')}
    tx.onabort=failed
    tx.objectStore('session').put(project(),'current')
  }catch{failed()}
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)flushSave()})
window.addEventListener('pagehide',flushSave)
async function dataURL(blob){
  return new Promise((ok,no)=>{const reader=new FileReader()
    reader.onload=()=>ok(reader.result);reader.onerror=()=>no(reader.error);reader.readAsDataURL(blob)})
}
async function saveProject(p=project()){
  for(const t of p.tracks){
    t.history=t.history.map(x=>({...x}))
    for(const x of [t,...t.history])if(x.raw)x.raw=await dataURL(x.raw)
  }
  download(new Blob([JSON.stringify(p)],{type:'application/json'}),p.title+'.musicfactory')
}
function restoreBlob(str){
  const bytes=atob(str.slice(str.indexOf(',')+1))
  const a=new Uint8Array(bytes.length)
  for(let i=0;i<bytes.length;i++)a[i]=bytes.charCodeAt(i)
  return new Blob([a])
}
function validate(p){
  if(p.bars*240>300*p.bpm||p.form||p.version!==1||!Array.isArray(p.tracks)||p.tracks.length<5||p.tracks.length>MAX_TRACKS||typeof p.title!=='string'||typeof p.words!=='string'||
    !Number.isInteger(p.bars)||p.bars<1||p.bars>275||!Number.isInteger(p.bpm)||p.bpm<50||p.bpm>220||
    !Number.isFinite(p.master)||p.master>0||p.master< -36)throw Error('Invalid project')
  p.tracks.forEach((t,i)=>{
    if(!ids.includes(t.part)||(i<5&&t.part!==ids[i]))throw Error('Invalid instrument')
    if(!Array.isArray(t.history)||t.history.length>6)throw Error('Invalid takes')
    for(const x of [t,...t.history]){
      if(x.part!==t.part||![x.volume,x.pan,x.offset,x.preset].every(Number.isFinite)||
        x.volume>6||x.volume< -60||Math.abs(x.pan)>1||Math.abs(x.offset)>300||
        !Array.isArray(x.notes)||x.notes.some(r=>!Array.isArray(r)||r.length!==4||!r.every(Number.isFinite))||
        x.asset||x.notes.length>4096||typeof x.label!=='string'||!Number.isInteger(x.preset)||x.preset<0||x.preset>=(config.options[x.part]?.length||1))throw Error('Invalid track')
      if(typeof x.raw==='string')x.raw=restoreBlob(x.raw)
    }
  })
}
function payload(t,p=song){return {part:t.part,bpm:p.bpm,preset:t.preset,notes:t.notes,beats:p.bars*4,studioQuality:t.studioQuality===true}}
async function decode(blob){return ctx.decodeAudioData(await blob.arrayBuffer())}
async function loadTrack(t,p){
  if(t.raw)return decode(t.raw)

  if(t.notes.length)return decode(await request('render',payload(t,p)))
  return null
}
async function load(p){
  validate(p);stop(true)
  for(const [i,t] of p.tracks.entries()){
    notice((language==='es'?'Renderizando pista ':'Rendering track ')+(i+1)+' / '+p.tracks.length+' · '+tr(partNames[t.part]))
    t.buffer=await loadTrack(t,p)
  }
  song=p;selected=0
  $('title').value=p.title;$('words').value=p.words;$('bpm').value=p.bpm;$('master').value=p.master
  $('play').disabled=false
  draw();changed()
}
async function replace(t,changes){
  stop()
  const next={...snapshot(t),...changes}
  const buffer=await loadTrack(next,song)
  t.history=[snapshot(t),...t.history].slice(0,6)
  Object.assign(t,next,{buffer});draw();changed()
}
async function audioTake(t,blob,label,at=0){
  const b=await decode(blob)
  if(b.duration+at>300)throw Error('Keep each recording within five minutes.')
  await replace(t,{raw:blob,offset:at,label,notes:[],asset:null,studioQuality:false})
}
function choose(accept,run){
  const input=$('file');input.value='';input.accept=accept
  input.onchange=()=>{if(input.files[0]?.size>134217728)return notice('Maximum file size is 128 MiB',true);if(input.files[0])task('Importing…',()=>run(input.files[0]))};input.click()
}
function name(t){return t.label||tr(config.options[t.part]?.[t.preset]||'Record or import')+(t.studioQuality?' · Studio':'')}
function draw(){
  $('tracks').innerHTML=song.tracks.map((t,i)=>`<div class="line ${i===selected?'chosen':''}" style="--c:${trackColor(i)}">
  <div class="strip"><div class="part"><b>${trackTitle(i)}</b><small>${esc(name(t))}</small></div>
  <button title="${tr('Mute')} ${trackTitle(i)}" class="mute ${t.mute?'active':''}">M</button><button title="${tr('Solo')} ${trackTitle(i)}" class="solo ${t.solo?'active':''}">S</button>
  <div class="slider"><input aria-label="${language==='es'?'Volumen de '+trackTitle(i):trackTitle(i)+' volume'}" type="range" min="-60" max="6" step=".1" value="${t.volume}"><small>${t.volume.toFixed(1)} dB</small></div></div>
  <div class="lane"><canvas></canvas><span>${t.buffer?'':t.part==='voice'?tr('＋   Record vocals or import audio'):tr('＋   Write notes or import a tune')}</span></div></div>`).join('')
  document.querySelectorAll('.strip').forEach((el,i)=>{
    const t=song.tracks[i]
    el.onclick=e=>{if(e.target.closest('button,input'))return;selectTrack(i)}
    for(const k of ['mute','solo'])el.querySelector('.'+k).onclick=e=>{
      t[k]=!t[k];e.currentTarget.classList.toggle('active',t[k]);updateLevels();dim();changed()
    }
    el.querySelector('input').oninput=e=>{t.volume=+e.target.value;el.querySelector('.slider small').textContent=t.volume.toFixed(1)+' dB';updateLevels();changed()}
    const lane=el.nextElementSibling
    lane.onclick=e=>{selectTrack(i);if(t.buffer)seek((e.clientX-lane.getBoundingClientRect().left)/lane.clientWidth*duration())}
  })
  $('db').textContent=song.master+' dB'
  const bars=duration()*song.bpm/240
  $('tracks').style.setProperty('--bar',100/bars+'%')
  $('sections').replaceChildren()
  let at=0
  const sections=Array.from({length:Math.ceil(bars/4)},(_,i)=>[tr('Bar')+' '+(1+i*4),Math.min(4,bars-4*i)])
  for(const [title,count] of sections){
    const btn=document.createElement('button'),start=at*240/song.bpm
    btn.textContent=tr(title);btn.style.width=(100*count/bars)+'%';btn.onclick=()=>seek(start);$('sections').append(btn);at+=count
  }
  details();dim();paint()
}
function dim(){document.querySelectorAll('.lane').forEach((e,i)=>e.classList.toggle('off',!audible(song.tracks[i])))}
function selectTrack(i){
  if(rec||busy)return
  selected=i;document.querySelectorAll('#tracks .line').forEach((el,j)=>el.classList.toggle('chosen',i===j));details()
}
function paint(){
  document.querySelectorAll('.lane canvas').forEach((cv,i)=>{
    const t=song.tracks[i],b=t.buffer
    cv.width=cv.clientWidth*2;cv.height=cv.clientHeight*2
    if(!b)return
    const c=cv.getContext('2d'),w=cv.width,h=cv.height,per=b.sampleRate*duration()/w
    const x0=t.offset*w/duration(),dw=b.duration*w/duration(),a=b.getChannelData(0)
    c.fillStyle=trackColor(i)+'19';c.beginPath();c.roundRect(x0,10,dw,h-20,10);c.fill()
    c.strokeStyle=trackColor(i)+'63';c.stroke()
    c.fillStyle=trackColor(i)
    for(let x=Math.max(0,Math.floor(x0));x<Math.min(w,x0+dw);x+=4){
      let peak=0
      for(let j=Math.max(0,Math.floor((x-x0)*per));j<Math.min(a.length,(x-x0+4)*per);j+=7)peak=Math.max(peak,Math.abs(a[j]))
      const v=Math.max(.7,Math.min(h*.41,Math.pow(peak,.68)*h*.55))
      c.fillRect(x,h/2-v,3,2*v)
    }
  })
}
window.addEventListener('resize',()=>{if(song)paint()})
function animate(){
  if(song){
    const p=position(),d=duration();
    $('head').style.left='calc(var(--left) + (100% - var(--left)) * '+Math.min(1,p/d)+')'
    $('time').textContent=clockText(p);$('end').textContent=clockText(d)
    if(document.querySelector('.lyrics.full')){
      $('counter').textContent=rec?$('msg').textContent:clockText(p)+' / '+clockText(d)
      $('sing').textContent=rec?tr('■ Finish take'):tr('● Record vocals')
      $('practice').disabled=!!rec
      $('practice').textContent=live?tr('Ⅱ Pause'):tr('▶ Rehearse')
      $('rewindVoice').disabled=!!rec
    }
    if(rec){
      const left=Math.ceil((rec.at-ctx.currentTime)*song.bpm/60)
      notice(left>0?tr('Count in · ')+left:tr('Recording · ')+clockText(Math.max(0,p-rec.start)))
      if(p>=300)finishRecording().catch(e=>notice(e.message,true))
    }else if(live&&p>=d){stop(true);if(looping)play()}
  }
  requestAnimationFrame(animate)
}

function modal(title,html){
  $('heading').textContent=tr(title);$('body').innerHTML=html;$('dialog').showModal()
}
function details(){
  const t=song.tracks[selected],options=config.options[t.part],isAudio=!!t.raw
  $('details').innerHTML=`<div class="row"><b style="color:${trackColor(selected)}">${trackTitle(selected)}</b>
  ${options&&!isAudio?`<select id="instrument" aria-label="${tr('Instrument voice')}">${options.map((n,i)=>`<option value="${i}" ${t.part==="guitar"&&config.missingGuitars?.includes(i)?"disabled":""} ${i===t.preset?'selected':''}>${esc(tr(n))}${t.part==='guitar'&&config.missingGuitars?.includes(i)?' · '+(language==='es'?'sin instalar':'not installed'):''}</option>`).join('')}</select>`:`<small>${esc(name(t))}</small>`}</div>`
  $('tools').innerHTML=`<button id="addTrack" ${song.tracks.length>=MAX_TRACKS?'disabled':''}>${language==='es'?'＋ Añadir pista':'＋ Add track'} (${song.tracks.length}/${MAX_TRACKS})</button>
   ${selected>=5?`<button id="removeTrack">${language==='es'?'Eliminar pista':'Remove track'}</button>`:''}
   <button id="import">${tr(options?'↑ Import MIDI / audio':'↑ Import audio')}</button>
   ${options?'<button id="notes">' + tr('Edit notes') + '</button>':''}
   ${t.notes.length?`<button id="perform">${language==='es'?'Interpretación de estudio':'Studio performance'}</button>`:''}
   ${t.notes.length?'<button id="vary">' + tr('New variation') + '</button><button id="mid">↓ MIDI</button>':''}
   <button id="record">${tr('● Record')}</button>
   ${t.history.length?'<button id="takes">' + tr('Takes') + ' ('+t.history.length+')</button>':''}
   ${t.buffer?'<button id="stem">' + tr('↓ Stem') + '</button><label>' + tr('Start ms') + ' <input id="shift" type="number" step="10" min="-299990" max="299990" value="'+Math.round(t.offset*1000)+'"></label>':''}
   <label>${tr('Pan')} <input type="range" min="-1" max="1" step=".05" value="${t.pan}" id="pan" style="width:82px"></label>`
  $('addTrack').onclick=()=>{
    if(busy||rec||requestingMic||song.tracks.length>=MAX_TRACKS)return
    modal(language==='es'?'Añadir pista':'Add track',`<div class="actions"><select id="newPart">${ids.map(p=>`<option value="${p}">${esc(tr(partNames[p]))}</option>`).join('')}</select><button id="confirmTrack" class="primary">${language==='es'?'Añadir':'Add'}</button></div>`)
    $('confirmTrack').onclick=()=>{
      if(busy||rec||requestingMic||song.tracks.length>=MAX_TRACKS)return
      const part=$('newPart').value
      if(!ids.includes(part))return
      stop();song.tracks.push(emptyTrack(part));selected=song.tracks.length-1
      $('dialog').close();draw();changed()
    }
  }
  if($('removeTrack'))$('removeTrack').onclick=()=>{
    if(busy||rec||requestingMic||selected<5)return
    if(!confirm(language==='es'?'¿Eliminar esta pista y sus tomas?':'Remove this track and its takes?'))return
    stop();song.tracks.splice(selected,1);selected=Math.min(selected,song.tracks.length-1);draw();changed()
  }
  $('pan').oninput=e=>{t.pan=+e.target.value;changed();updateLevels()}
  if($('shift'))$('shift').onchange=e=>{
    stop();t.offset=Math.min(300-t.buffer.duration,Math.max(-t.buffer.duration+.1,+e.target.value/1000))
    draw();changed()
  }
  $('record').onclick=async()=>{
    if(busy||requestingMic)return
    if(!rec&&!confirm(tr('Record from the playhead with a four-beat count-in? Wear headphones. Your take stays on this computer.')))return
    requestingMic=true
    try{if(rec)await finishRecording();else await recordTake(t)}catch(e){notice(tr('Microphone · ')+e.message,true)}
    finally{requestingMic=false}
  }
  if($('instrument'))$('instrument').onchange=e=>task('Changing voice…',async()=>{
    const preset=+e.target.value
    const asset=null
    try{await replace(t,{preset,asset})}finally{details()}
  })
  $('import').onclick=()=>choose('audio/*,.wav,.mp3,.ogg,.m4a'+(options?',.mid,.midi':''),async f=>{
    if(/\.midi?$/i.test(f.name)){
      if(!options)throw Error('Use an audio file on vocals')
      const data=await request('parse',f)
      const notes=data.notes.map(([b,n,d,v])=>[b,n,d,v])
      await replace(t,{notes,raw:null,asset:null,offset:0,label:'',studioQuality:false})
    }else await audioTake(t,f,f.name)
  })
  if($('notes'))$('notes').onclick=()=>editor(t)
  if($('perform'))$('perform').onclick=()=>task(language==='es'?'Interpretando…':'Shaping performance…',async()=>{
    if(t.raw||!t.notes.length)return
    if(t.studioQuality&&!confirm(language==='es'?'¿Aplicar otra interpretación sobre esta toma?':'Apply another performance pass to this take?'))return
    const data=await request('performance',{...payload(t),beats:Math.max(song.bars*4,...t.notes.map(([b,n,d])=>b+d))})
    await replace(t,{notes:data.notes,studioQuality:true,asset:null})
  })
  if($('vary'))$('vary').onclick=()=>task('Rendering variation…',async()=>{
    const notes=t.notes.map(([b,n,d,v])=>[Math.max(0,b+(Math.random()-.5)*.045),n,
      Math.max(.04,d*(.86+Math.random()*.23)),Math.min(126,Math.max(5,Math.round(v+Math.random()*22-11)))])
    await replace(t,{notes,asset:null})
  })
  if($('mid'))$('mid').onclick=()=>task('Preparing MIDI…',async()=>download(await request('midi',payload(t)),(selected+1)+'-'+t.part+'.mid'))
  if($('stem'))$('stem').onclick=()=>download(wav(Array.from({length:t.buffer.numberOfChannels},(_,j)=>t.buffer.getChannelData(j)),t.buffer.sampleRate),song.title+'-'+(selected+1)+'-'+t.part+'.wav')
  if($('takes'))$('takes').onclick=()=>{
    modal('Earlier takes',t.history.map((x,i)=>`<p><button data-take="${i}">${tr('Restore')}</button> &nbsp; ${i+1} · ${esc(name(x))} · ${x.raw?'Audio':x.notes.length+tr(' notes')}</p>`).join(''))
    document.querySelectorAll('[data-take]').forEach(btn=>btn.onclick=()=>{
      $('dialog').close();task('Restoring take…',()=>{const take=t.history[+btn.dataset.take];return replace(t,{...take,studioQuality:take.studioQuality===true})})
    })
  }
}
function noteName(n){return (language==='es'?['Do','Do♯','Re','Re♯','Mi','Fa','Fa♯','Sol','Sol♯','La','La♯','Si']:['C','C♯','D','D♯','E','F','F♯','G','G♯','A','A♯','B'])[n%12]+(Math.floor(n/12)-1)}
function editor(t){
  stop()
  const drum=t.part==='drums',kit={36:'Kick',37:'Side',38:'Snare',41:'Low',42:'Hat',45:'Mid',47:'High',49:'Crash'}
  let list=structuredClone(t.notes),bar=Math.min(song.bars-1,Math.floor(offset*song.bpm/240)),base={guitar:43,bass:23,keys:50,drums:36}[t.part]
  let undo=[]
  modal(tr('Write · ')+trackTitle(selected),`<div class="actions"><button id="prev">‹</button><label>${tr('Bar')} <input id="bar" type="number" min="1" max="120" value="${bar+1}"></label><button id="next">›</button>
  ${drum?'':'<button id="low">− Oct</button><button id="high">+ Oct</button>'}
  <label>${tr('Length')} <select id="length"><option value=".25">1/16</option><option value=".5" selected>1/8</option><option value="1">1/4</option><option value="2">1/2</option><option value="4">${tr('Whole')}</option></select></label>
  <label>${tr('Velocity')} <input id="vel" type="number" value="86" min="1" max="127"></label></div>
  <canvas id="grid" width="840"></canvas>
  <div class="actions"><button id="undo">${tr('Undo')}</button><button id="duplicate">${tr('Copy to next bar')}</button><button id="clearBar">${tr('Clear bar')}</button><button id="clear">${tr('Clear part')}</button><button id="apply" class="primary">${tr('Apply notes')}</button></div><p id="count"></p>`)
  const grid=$('grid'),g=grid.getContext('2d'),rows=drum?8:24,h=drum?34:18
  grid.height=rows*h
  function pitches(){return drum?Object.keys(kit).map(Number).reverse():Array.from({length:rows},(_,i)=>base+rows-1-i)}
  function paintGrid(){
    $('bar').value=bar+1;g.font='12px Consolas'
    pitches().forEach((n,j)=>{
      const y=j*h
      g.fillStyle='#252934';g.fillRect(0,y,840,h)
      g.fillStyle='#ccc';g.fillText(drum?tr(kit[n]):noteName(n),5,y+h*.7)
      for(let k=0;k<16;k++){
        g.fillStyle=k%4===0?'#414959':noteName(n).includes('♯')?'#191c24':'#2e3440'
        g.fillRect(56+k*49,y,48,h-1)
      }
    })
    for(const [b,n,d] of list){
      const x=56+(b-4*bar)*196,j=pitches().indexOf(n)
      if(j>=0&&x<840&&x+d*196>56){
        g.fillStyle=trackColor(selected);g.fillRect(Math.max(56,x),j*h+1,Math.max(3,Math.min(840,x+d*196)-Math.max(56,x)-2),h-3)
      }
    }
    $('count').textContent=list.length+(language==='es'?' notas · Pulsa una celda para añadir una nota o una nota para quitarla. Cada columna equivale a una semicorchea.':' notes · Click a cell to add a note or an existing note to remove it. Each column is a sixteenth note.')
  }
  function checkpoint(){undo.push(structuredClone(list));if(undo.length>24)undo.shift()}
  grid.onclick=e=>{
    const col=Math.floor((e.offsetX*840/grid.clientWidth-56)/49),n=pitches()[Math.floor(e.offsetY*grid.height/grid.clientHeight/h)]
    if(col<0||col>15||n==null)return
    checkpoint()
    const b=bar*4+col/4,hit=list.findIndex(([s,p,d])=>p===n&&s<b+.23&&s+d>b+.015)
    if(hit>=0)list.splice(hit,1)
    else list.push([b,n,drum?.12:+$('length').value,Math.max(1,Math.min(127,Math.round(+$('vel').value)))])
    paintGrid()
  }
  const go=n=>{bar=Math.max(0,Math.min(119,Math.floor(n)));paintGrid()}
  $('bar').onchange=e=>go(+e.target.value-1);$('prev').onclick=()=>go(bar-1);$('next').onclick=()=>go(bar+1)
  if(!drum){
    $('low').onclick=()=>{base=Math.max(16,base-12);paintGrid()}
    $('high').onclick=()=>{base=Math.min(73,base+12);paintGrid()}
  }
  const inBar=(n,b)=>n[0]>=b*4-.02&&n[0]<(b+1)*4-.02
  $('clearBar').onclick=()=>{checkpoint();list=list.filter(n=>!inBar(n,bar));paintGrid()}
  $('clear').onclick=()=>{checkpoint();list=[];paintGrid()}
  $('duplicate').onclick=()=>{
    if(bar>=119)return
    checkpoint();list=list.filter(n=>!inBar(n,bar+1)).concat(list.filter(n=>inBar(n,bar)).map(([b,...x])=>[b+4,...x]))
    go(bar+1)
  }
  $('undo').onclick=()=>{if(undo.length)list=undo.pop();paintGrid()}
  $('apply').onclick=()=>{
    $('dialog').close()
    task('Rendering notes…',async()=>{
      await replace(t,{notes:list,raw:null,asset:null,label:'',offset:0,studioQuality:false})
      const bars=Math.ceil(Math.max(0,...list.map(([b,n,d])=>b+d))/4)
      if(bars>song.bars){song.bars=bars;song.form=false;draw();changed()}
    })
  }
  paintGrid()
}
$('title').oninput=e=>{song.title=e.target.value;changed()}
$('words').oninput=e=>{song.words=e.target.value;changed()}
let requestingMic=false
$('expand').onclick=()=>{
  const full=document.querySelector('.lyrics').classList.toggle('full')
  $('expand').textContent=full?tr('Collapse ↙'):tr('Expand ↗')
  if(full&&!rec)selectTrack(4)
}
$('rewindVoice').onclick=()=>stop(true)
$('practice').onclick=()=>$('play').click()
$('sing').onclick=async()=>{
  if(!rec)selectTrack(4)
  await $('record').onclick()
  if($('msg').classList.contains('err'))alert($('msg').textContent)
}
$('play').onclick=()=>play().catch(e=>notice(e.message,true))
$('home').onclick=()=>seek(0)
$('loop').onclick=()=>{$('loop').classList.toggle('active',looping=!looping)}
$('click').onclick=()=>{$('click').classList.toggle('active',clickOn=!clickOn);if(live)seek(position())}
$('master').oninput=e=>{song.master=+e.target.value;$('db').textContent=song.master+' dB';updateLevels();changed()}
$('bpm').onchange=e=>{
  const bpm=+e.target.value
  e.target.value=song.bpm
  if(!Number.isInteger(bpm)||bpm<50||bpm>220)return notice('Choose 50 to 220 BPM.',true)
  if(bpm===song.bpm)return
  if(song.tracks.some(t=>t.raw)&&!confirm(tr('Audio and microphone takes stay at their recorded speed. Change MIDI tempo?')))return
  task('Changing tempo…',async()=>{
    const p=project();p.bpm=bpm
    for(const t of p.tracks)t.asset=null
    await load(p)
  })
}
$('save').onclick=()=>task('Saving project…',saveProject)
$('open').onclick=()=>choose('.musicfactory,.json',async f=>{
  if(f.size>134217728)throw Error('Project exceeds 128 MiB')
  if(confirm(tr('Replace this session? Save your current project first if needed.')))await load(JSON.parse(await f.text()))
})
$('new').onclick=()=>{
  modal('New song',`<p>${tr('Save your current project before starting over. A new song replaces this browser’s autosave.')}</p><div class="actions"><label>${tr('Bars')} <input type="number" value="8" min="1" max="120" id="bars"></label><label>Tempo <input type="number" id="speed" min="50" max="220" value="100"></label><button class="primary" id="create">${tr('Start empty')}</button></div><p id="warn"></p>`)
  $('create').onclick=()=>{
    const p=blank();p.bars=+$('bars').value;p.bpm=+$('speed').value
    if(!$('bars').checkValidity()||!$('speed').checkValidity()||!p.bars||!p.bpm||240*p.bars/p.bpm>300){$('warn').textContent=tr('Use 1–120 bars at 50–220 BPM, up to 5 minutes.');return}
    $('dialog').close();task('Starting a new song…',()=>load(p))
  }
}
$('export').onclick=()=>task('Exporting mix…',exportMix)
$('help').onclick=()=>modal('Your first song',language==='es'?`<p>Pulsa la barra espaciadora para reproducir o pausar. Pulsa una forma de onda o un compás para desplazarte. M silencia una pista y S la aísla. Activa el metrónomo para seguir el pulso.</p>
<p>Selecciona una pista y elige su sonido. «Editar notas» muestra un compás a la vez. Importa un instrumento por archivo MIDI. El MIDI sigue el tempo del proyecto. La batería usa las notas GM 36, 37, 38, 41, 42, 45, 47 y 49. La guitarra admite de 28 a 88 y el bajo de 16 a 72. Las grabaciones y el audio importado sustituyen la parte seleccionada y conservan su velocidad original.</p>
<p>Para cantar, elige Voz y usa auriculares. La grabación empieza tras cuatro pulsos. Pulsa «Terminar toma» o la barra espaciadora para detenerla. Ajusta el inicio en milisegundos para corregir el retardo. «Tomas» conserva hasta seis versiones anteriores por pista. El metrónomo no se exporta.</p>
<p>«Guardar proyecto» descarga la sesión con las tomas anteriores. Usa «Abrir» para recuperarla. El navegador guarda automáticamente una sesión. «Exportar WAV» mezcla las pistas audibles. «Pista WAV» descarga una pista sin los ajustes del mezclador.</p>`:`<p>Play with Space. Click a waveform or a section name to seek. M mutes a track and S isolates it. Turn on Click for a metronome during playback.</p>
<p>Select an instrument name to change the sound. Edit notes opens one bar at a time. Import one MIDI instrument per file. MIDI follows the project tempo. For drums use GM 36, 37, 38, 41, 42, 45, 47 and 49. Guitar range 28–88, bass 16–72. Audio imports and recordings play as recorded and replace the selected part. They are not converted into MIDI.</p>
<p>Choose Vocals and wear headphones. Record starts from the playhead with four count-in clicks. Press Finish take or Space to stop. Use Start ms to correct latency. Earlier versions appear under Takes, up to six per track. The click is excluded from exports.</p>
<p>Save project downloads a portable session for this studio. Open restores it. Local autosave holds one session in this browser. Export WAV renders audible tracks with your mix settings. Stem gives the individual source before the fader. Voice choices are sampled approximations, not brand recordings.</p>`)
document.addEventListener('keydown',e=>{
  if(e.code==='Space'&&!$('dialog').open&&!e.target.matches('input,textarea,select')&&!busy&&song){
    e.preventDefault();if(!e.repeat)$('play').click()
  }
})
async function start(){
  const p=await connect().catch(()=>{db=null;return null})
  config=await request('session')
  try{
    await load(p||blank())
  }catch(error){
    if(!p)throw error
    // Keep IndexedDB intact until the next reload. Never export decoded buffers.
    db?.close()
    db=null
    if(Array.isArray(p.tracks))for(const t of p.tracks)if(t)delete t.buffer
    await load(blank())
    const es=language==='es'
    modal(es?'Recuperar sesión':'Recover session',
      '<p>'+esc(error.message)+'</p><p>'+
      (es?'La sesión anterior sigue guardada. El guardado automático está desactivado hasta que recargues. Usa Guardar proyecto para los cambios nuevos.':
      'Your previous session is preserved. Autosave is off until reload. Use Save project for new edits.')+
      '</p><button id="recover">'+(es?'Descargar sesión anterior':'Download previous session')+'</button>')
    $('recover').onclick=()=>task('Saving project…',()=>saveProject(structuredClone(p)))
  }
  animate()
}
task('Opening studio…',start).then(openLyrics)
function openLyrics(){
  if(location.hash==='#lyrics'&&song&&!document.querySelector('.lyrics.full'))$('expand').click()
}
window.addEventListener('hashchange',openLyrics)
$('close').onclick=()=>$('dialog').close()

'use strict';
const spanish = new Map([
  ['Music Factory · Studio','Music Factory · Estudio'],
  ['STUDIO','ESTUDIO'],['New song','Nueva canción'],['Open','Abrir'],
  ['Save project','Guardar proyecto'],['↓ Export WAV','↓ Exportar WAV'],
  ['LOCAL SESSION','SESIÓN LOCAL'],['Song title','Título de la canción'],
  ['Return to start','Volver al inicio'],['Play or pause','Reproducir o pausar'],
  ['Loop song','Repetir en bucle'],['Click','Metrónomo'],['Tracks','Pistas'],
  ['Loading the session…','Cargando la sesión…'],['Master','Volumen general'],
  ['Lyrics','Letra'],['Expand ↗','Ampliar ↗'],['Collapse ↙','Reducir ↙'],
  ['▶ Rehearse','▶ Ensayar'],['● Record vocals','● Grabar voz'],
  ['Write the first line…','Escribe el primer verso…'],
  ['Local audio · 44.1 kHz','Audio local · 44,1 kHz'],
  ['Instrument credits ↗','Créditos de los instrumentos ↗'],['How to use','Ayuda'],
  ['Close ×','Cerrar ×'],['Untitled','Sin título'],['Language','Idioma'],
  ['Guitar','Guitarra'],['Bass','Bajo'],['Keys','Teclados'],['Drums','Batería'],['Vocals','Voz'],
  ['Record or import','Grabar o importar'],['Built-in synth','Sintetizador integrado'],
  ['Big Rusty · brushes','Big Rusty · escobillas'],['Big Rusty · sticks','Big Rusty · baquetas'],
  ['Darkblack fingers','Darkblack con dedos'],['Babyblue pick','Babyblue con púa'],['Mark I dry','Mark I sin efectos'],
  ['Mute','Silenciar'],['Solo','Aislar'],['Instrument voice','Sonido del instrumento'],
  ['＋   Record vocals or import audio','＋   Graba la voz o importa audio'],
  ['＋   Write notes or import a tune','＋   Escribe notas o importa música'],
  ['Bar','Compás'],['Bars','Compases'],['■ Finish take','■ Terminar toma'],['Ⅱ Pause','Ⅱ Pausar'],
  ['Count in · ','Cuenta atrás · '],['Recording · ','Grabando · '],['Microphone · ','Micrófono · '],
  ['↑ Import MIDI / audio','↑ Importar MIDI o audio'],['↑ Import audio','↑ Importar audio'],
  ['Edit notes','Editar notas'],['New variation','Nueva variación'],['● Record','● Grabar'],
  ['Takes','Tomas'],['↓ Stem','↓ Pista WAV'],['Start ms','Inicio (ms)'],['Pan','Panorama'],
  ['Earlier takes','Tomas anteriores'],['Restore','Restaurar'],[' notes',' notas'],['Write · ','Editar · '],
  ['Kick','Bombo'],['Side','Aro'],['Snare','Caja'],['Low','Grave'],['Hat','Hi-hat'],['Mid','Medio'],['High','Agudo'],
  ['Length','Duración'],['Whole','Redonda'],['Velocity','Intensidad'],['Undo','Deshacer'],
  ['Copy to next bar','Copiar al siguiente compás'],['Clear bar','Borrar compás'],
  ['Clear part','Borrar parte'],['Apply notes','Aplicar notas'],['Start empty','Empezar en blanco'],
  ['Your first song','Tu primera canción'],
  ['Save your current project before starting over. A new song replaces this browser’s autosave.',
   'Guarda el proyecto actual antes de empezar. La nueva canción sustituirá la copia automática de este navegador.'],
  ['Use 1–120 bars at 50–220 BPM, up to 5 minutes.','Usa de 1 a 120 compases y de 50 a 220 BPM, con un máximo de 5 minutos.'],
  ['· Saving…','· Guardando…'],['· Saved here','· Guardado aquí'],['· Use Save project','· Usa «Guardar proyecto»'],
  ['Ready · Select a track to edit or record','Listo · Elige una pista para editar o grabar'],
  ['Opening studio…','Abriendo el estudio…'],['Importing…','Importando…'],['Changing voice…','Cambiando el sonido…'],
  ['Rendering variation…','Generando la variación…'],['Preparing MIDI…','Preparando el MIDI…'],
  ['Restoring take…','Recuperando la toma…'],['Rendering notes…','Procesando las notas…'],
  ['Changing tempo…','Cambiando el tempo…'],['Saving project…','Guardando el proyecto…'],
  ['Starting a new song…','Creando la canción…'],['Exporting mix…','Exportando la mezcla…'],
  ['Record from the playhead with a four-beat count-in? Wear headphones. Your take stays on this computer.',
   '¿Grabar desde la posición actual tras cuatro pulsos de entrada? Usa auriculares. La toma se guardará en este equipo.'],
  ['Audio and microphone takes stay at their recorded speed. Change MIDI tempo?',
   'El audio y las tomas de voz mantendrán su velocidad original. ¿Cambiar el tempo del MIDI?'],
  ['Replace this session? Save your current project first if needed.',
   '¿Sustituir esta sesión? Guarda antes el proyecto actual si quieres conservarlo.'],
  ['Choose 50 to 220 BPM.','Elige un tempo entre 50 y 220 BPM.'],
  ['Audio engine unavailable. Restart Music Factory.','El motor de audio no está disponible. Reinicia Music Factory.'],
  ['Invalid project','Proyecto no válido'],['Invalid takes','Tomas no válidas'],['Invalid track','Pista no válida'],
  ['Keep each recording within five minutes.','Cada grabación debe durar como máximo cinco minutos.'],
  ['Maximum file size is 128 MiB','El archivo no puede superar los 128 MiB'],
  ['Project exceeds 128 MiB','El proyecto supera los 128 MiB'],['Use an audio file on vocals','Usa un archivo de audio para la voz'],
  ['Choose an audible track first.','Primero elige una pista que se pueda oír.'],
  ['Recording cancelled before the take started.','Se canceló la grabación antes de comenzar la toma.'],
  ['Take captured. Adjust the timing in milliseconds if needed.','Toma grabada. Si es necesario, ajusta el inicio en milisegundos.'],
  ['Studio busy','El estudio está ocupado'],['Invalid size. Limit 512 KiB.','Tamaño no válido. Máximo de 512 KiB.'],
  ['Check instrument, MIDI and notes. Limit 4096 notes and five minutes.','Revisa el instrumento, el MIDI y las notas. Máximo de 4096 notas y cinco minutos.']
])
let language = navigator.language.toLowerCase().startsWith('es') ? 'es' : 'en'
try {
  const savedLanguage = localStorage.getItem('musicFactoryLanguage')
  if (['en','es'].includes(savedLanguage)) language = savedLanguage
} catch {}
const tr = key => language === 'es' ? spanish.get(key) ?? key : key

// Capture only the original interface, before loading any project or user labels.
const staticLabels = []
const walker = document.createTreeWalker(document, NodeFilter.SHOW_TEXT)
while (walker.nextNode()) {
  const node = walker.currentNode, original = node.data
  for (const key of spanish.keys()) {
    if (original.trim() === key || original.includes('Local audio ·') && key === 'Local audio · 44.1 kHz') {
      staticLabels.push(()=>{node.data = original.replace(key,tr(key))})
      break
    }
  }
}
for (const el of document.querySelectorAll('[title],[placeholder],[aria-label]')) {
  for (const attr of ['title','placeholder','aria-label']) {
    const key = el.getAttribute(attr)
    if (key) staticLabels.push(()=>el.setAttribute(attr,tr(key)))
  }
}
function localizeShell() {
  document.documentElement.lang = language
  document.getElementById('language').value = language
  for (const update of staticLabels) update()
  document.getElementById('credits').href = language==='es' ? '/credits-es' : '/credits'
}
localizeShell()

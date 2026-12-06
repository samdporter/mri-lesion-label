import NiiVue, { SLICE_TYPE, SHOW_RENDER } from '@niivue/niivue';

import { demoApi, demoMarkers, DEMO_KEY } from './demo.js';

const demo = import.meta.env.VITE_DEMO === '1';
const $ = id => document.getElementById(id);
const nv = new NiiVue({sliceType: SLICE_TYPE.MULTIPLANAR, showRender: SHOW_RENDER.NEVER, isColorbarVisible:false, isDragDropEnabled:false});
let cases=[], index=0, state=null, sequence='T1', csrf='', busy=false, dirty=false, ready=false;
function status(text, error=false) { $('status').textContent=text; $('status').classList.toggle('error',error); }
function controls() {
  const active=ready && !busy && !!state;
  $('add').disabled=!active;
  $('save').disabled=!active;
  $('previous').disabled=!active || index===0;
  $('next').disabled=!active;
  $('next').textContent=index===cases.length-1?'Save and finish':'Save and next';
  $('logout').disabled=busy;
  document.querySelectorAll('#sequences button,#lesions button,#lesions textarea').forEach(el=>el.disabled=!active);
}
async function api(path, options={}) {
  if(demo)return demoApi(path,options);
  const response=await fetch(path,{...options,cache:'no-store',headers:{...(options.headers||{}),'X-CSRF-Token':csrf}});
  if(response.status===401){location.href='/login';throw Error('Session expired.');}
  if(!response.ok){let detail;try{detail=(await response.json()).error;}catch{}throw Error(detail||'Request failed ('+response.status+')');}
  return response.json();
}
function base(){return '/api/cases/'+encodeURIComponent(cases[index].id);}
function updateProgress(){
  $('progress').textContent=(index+1)+' / '+cases.length+' · '+cases.filter(c=>c.completed).length+' completed';
  $('case-id').textContent=cases[index].id;
}
function renderSequences(){
  $('sequences').replaceChildren();
  for(const name of cases[index].sequences){
    const b=document.createElement('button'); b.textContent=name; b.setAttribute('aria-pressed',String(name===sequence));
    b.onclick=()=>run(async()=>{await save(false); await loadSequence(name,true);});
    $('sequences').append(b);
  }
}
function markDirty(){dirty=true;status('Unsaved changes');}
function renderLesions(focusId){
  $('lesions').replaceChildren();
  if(!state.points.length){const p=document.createElement('p');p.className='empty';p.textContent='No lesions marked.';$('lesions').append(p);}
  state.points.forEach((point,i)=>{
    const div=document.createElement('div');div.className='lesion';
    const head=document.createElement('header');
    const jump=document.createElement('button');jump.textContent='Lesion '+(i+1);jump.title='Go to lesion';jump.onclick=()=>nv.setCrosshairPos(point.mm);
    const remove=document.createElement('button');remove.textContent='Remove';remove.onclick=()=>run(async()=>{
      state.points=state.points.filter(p=>p.id!==point.id);markDirty();renderLesions();await save(false);await refreshMarkers();
    });
    head.append(jump,remove);
    const note=document.createElement('textarea');note.placeholder='Add note…';note.maxLength=2000;note.value=point.note;note.setAttribute('aria-label','Note for lesion '+(i+1));
    note.oninput=()=>{point.note=note.value;markDirty();};
    div.append(head,note);$('lesions').append(div);
    if(point.id===focusId)requestAnimationFrame(()=>note.focus());
  });
  controls();
}
function currentMM(){return Array.from(nv.getCrosshairPos()).slice(0,3);}
async function refreshMarkers(){
  const mm=currentMM();
  nv.closeDrawing();
  if(state.points.length){
    let file;
    if(demo)file=demoMarkers(state.points,cases[index]);
    else {
      const response=await fetch(base()+'/markers.nii.gz',{cache:'no-store'});
      if(!response.ok)throw Error('Annotations saved, but marker display failed.');
      file=new File([await response.blob()],'markers.nii.gz',{type:'application/octet-stream'});
    }
    const loaded=await nv.loadDrawing(file);
    nv.drawIsEnabled=false;
    if(loaded===false)throw Error('Annotations saved, but marker display failed.');
  }
  if(mm.every(Number.isFinite)&&mm.length===3)nv.setCrosshairPos(mm);
}
async function loadSequence(name,keepLocation=false){
  const mm=keepLocation?currentMM():null;
  ready=false;controls();
  nv.closeDrawing();
  await nv.loadVolumes([{url:demo?new URL(import.meta.env.BASE_URL+'demo/'+cases[index].id+'/baseline/'+name+'.nii.gz',document.baseURI).href:base()+'/images/'+name+'.nii.gz',name:name+'.nii.gz',colormap:'gray'}]);
  if(mm&&mm.length===3&&mm.every(Number.isFinite))nv.setCrosshairPos(mm);
  sequence=name;
  await refreshMarkers();
  ready=true;renderSequences();
}
async function save(complete=false){
  if(!state)return;
  if(!dirty&&!complete)return;
  const result=await api(base(),{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify({revision:state.revision,points:state.points,completed:complete||state.completed})});
  state.revision=result.revision;state.completed=result.completed;dirty=false;cases[index].completed=result.completed;updateProgress();status('Saved');
}
function showCompletion(){
  if(!cases.length || !cases.every(c=>c.completed))return;
  $('progress').textContent=cases.length+' / '+cases.length+' completed';
  $('completion-message').textContent=demo
    ? 'You have completed all '+cases.length+' cases. Your annotations have been saved on this browser.'
    : 'You have completed all '+cases.length+' cases. Your annotations have been saved.';
  $('finish-logout').hidden=demo;
  if(!$('completion').open)$('completion').showModal();
}
$('review-completed').onclick=()=>{$('completion').close();updateProgress();};
$('finish-logout').onclick=()=>run(async()=>{
  await api('/api/logout',{method:'POST'});
  location.href='/login';
});
async function loadCase(i){
  ready=false;controls();
  index=i;state=await api(base());dirty=false;updateProgress();
  await loadSequence('T1');
  renderLesions();
  status(state.completed?'Completed':'Ready');
}
async function run(fn){
  if(busy)return;
  busy=true;controls();
  try{await fn();}catch(e){console.error(e);status(e.message||'Something went wrong.',true);}
  finally{busy=false;controls();}
}
$('add').onclick=()=>run(async()=>{
  const mm=currentMM();
  if(mm.length!==3||!mm.every(Number.isFinite))throw Error('Click a location in the MRI first.');
  const id=Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('');
  state.points.push({id,mm,note:''});markDirty();
  renderLesions();await save(false);await refreshMarkers();renderLesions(id);
});
$('save').onclick=()=>run(async()=>{await save(false);status('Saved');});
$('previous').onclick=()=>run(async()=>{await save(false);await loadCase(index-1);});
$('next').onclick=()=>run(async()=>{
  await save(true);
  if(cases.every(c=>c.completed)){showCompletion();return;}
  if(index+1<cases.length)await loadCase(index+1);
  else await loadCase(cases.findIndex(c=>!c.completed));
});
$('logout').onclick=()=>run(async()=>{
  await save(false);
  await api('/api/logout',{method:'POST'});
  location.href='/login';
});
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue='';}});
run(async()=>{
  window.readerStarted=true;
  const me=await api('/api/session');csrf=me.csrf;$('reader').textContent=me.reader;
  if(demo){
    $('logout').hidden=true;
    const badge=document.createElement('span');badge.textContent='Public MRI · saved on this browser only';badge.style.color='#76551b';
    $('reader').replaceWith(badge);
    const reset=document.createElement('button');reset.textContent='Reset demo';
    reset.onclick=()=>{if(confirm('Clear all demo annotations on this browser?')){localStorage.removeItem(DEMO_KEY);dirty=false;location.reload();}};
    badge.after(reset);
    const source=document.createElement('a');source.href=new URL(import.meta.env.BASE_URL+'data-source.html',document.baseURI).href;source.target='_blank';source.rel='noopener';source.textContent='UPenn-GBM · data terms';source.style.cssText='color:#244c6c;font-size:12px';
    const terms=document.createElement('span');terms.style.cssText='font-size:12px;color:#52606d';terms.textContent='Use requires TCIA attribution and no re-identification. ';
    terms.append(source);$('status').after(terms);
  }
  cases=await api('/api/cases');
  if(!cases.length){status('No MRI cases available.');return;}
  await nv.attachToCanvas($('viewer'));
  const first=cases.findIndex(c=>!c.completed);await loadCase(first<0?0:first);
  if(first<0)showCompletion();
});

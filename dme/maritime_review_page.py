"""Embedded local review page; no external resources."""
PAGE=r"""<!doctype html>
<html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>DME 海事影像標註</title>
<style nonce="__NONCE__">
:root{color-scheme:light dark;font:16px system-ui,sans-serif}
body{margin:0 auto;max-width:1280px;padding:20px;line-height:1.45}
header{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px}
h1{font-size:1.45rem;margin:0}p{margin:.5rem 0}main{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);gap:24px;align-items:start}
.image-pane{position:sticky;top:12px;min-width:0}img{display:block;width:100%;max-height:68vh;object-fit:contain;background:#111;border-radius:8px}
fieldset{border:0;border-bottom:1px solid #80808055;margin:0;padding:9px 0;min-width:0}
legend{font-weight:600;padding:0;max-width:100%}.criteria{font-size:.84rem;opacity:.8;overflow-wrap:anywhere}
.choices{display:flex;gap:8px;flex-wrap:wrap;margin-top:5px}
.choices label{display:flex;gap:5px;align-items:center;padding:5px 10px;border:1px solid #80808066;border-radius:6px;cursor:pointer}
.choices label:has(input:checked){outline:2px solid #429dca}
button,select{font:inherit;padding:8px 12px;border:1px solid #80808088;border-radius:6px}
button{cursor:pointer}button:disabled{opacity:.55;cursor:default}
#saveNext{background:#176d91;color:#fff;border-color:#176d91}
.toolbar{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0;align-items:center}
progress{width:100%;height:13px}#status{min-height:1.5em;font-weight:600;overflow-wrap:anywhere}
@media(max-width:850px){main{grid-template-columns:1fr}.image-pane{position:static}img{max-height:50vh}}
</style>
<body><header><div><h1>DME 海事影像標註</h1><p id="role">本機獨立標註工作區</p></div><strong id="counter"></strong></header>
<progress id="progress" value="0" max="1"></progress>
<p>只依圖片中可見的線索判斷。每題可選有、無、不確定；不確定不是負例。未作答不算完成。不得推論真實身分或實際救援決策。</p>
<div class="toolbar"><button id="prev" disabled>上一張</button><select id="jump" aria-label="選擇圖片" disabled></select><button id="next" disabled>下一張</button><button id="unfinished" disabled>下一張未完成</button></div>
<p id="status" role="status" aria-live="polite">載入中…</p>
<main><section class="image-pane"><strong id="imageId"></strong><img id="photo" alt="待標註的合成海事圖片"><div class="toolbar"><button id="save" disabled>儲存草稿</button><button id="saveNext" disabled>儲存並到下一張未完成</button></div><p id="answered"></p></section><section id="questions" aria-label="決策問題"></section></main>
<script nonce="__NONCE__">
'use strict';
const token=location.hash.slice(1), $=id=>document.getElementById(id);
let state=null, draft={}, dirty=false, busy=false, objectURL=null, imageReady=false;
const controls=['prev','jump','next','unfinished','save','saveNext'];
function status(s){$('status').textContent=s;}
function refresh(){
  for(const id of controls) $(id).disabled=busy||!state;
  if(!state)return;
  const i=state.images.findIndex(x=>x.image_id===state.image_id);
  $('prev').disabled=busy||i===0; $('next').disabled=busy||i===state.images.length-1;
  $('unfinished').disabled=busy||!state.images.some(x=>!x.complete&&x.image_id!==state.image_id);
  const n=Object.values(draft).filter(v=>v!=='').length;
  $('answered').textContent='本圖已作答 '+n+' / '+state.questions.length+(dirty?'（尚未儲存）':'');
  $('save').disabled=busy||!imageReady;
  $('saveNext').disabled=busy||!imageReady||n!==state.questions.length;
}
async function request(path,options={}){
  const res=await fetch(path,{...options,cache:'no-store',credentials:'omit',
    headers:{'X-Review-Token':token,...(options.headers||{})}});
  if(!res.ok){
    if(res.status===409)throw new Error('標註已被其他分頁或編輯器更新。重新載入前請記下尚未儲存的答案。');
    throw new Error('操作失敗（HTTP '+res.status+'），請確認本機服務及工作區。');
  }
  return res;
}
function setState(s){
  state=s;draft={...s.labels};dirty=false;
  $('role').textContent='標註者 '+s.role.toUpperCase()+' ｜僅本人的答案';
  $('counter').textContent=s.completed+' / '+s.total+' 張完成';
  $('progress').max=s.total;$('progress').value=s.completed;
  $('imageId').textContent=s.image_id;
  $('jump').replaceChildren();
  for(const x of s.images){
    const option=document.createElement('option');option.value=x.image_id;
    option.textContent=x.image_id+(x.complete?' ✓':' · 未完成');
    $('jump').append(option);
  }
  $('jump').value=s.image_id;
  $('questions').replaceChildren();
  for(const [i,q] of s.questions.entries()){
    const field=document.createElement('fieldset');
    const legend=document.createElement('legend');legend.textContent=(i+1)+'. '+q.label;field.append(legend);
    const desc=document.createElement('div');desc.className='criteria';desc.textContent=q.description;field.append(desc);
    const choices=document.createElement('div');choices.className='choices';
    for(const [value,title] of [['1','有'],['0','無'],['U','不確定']]){
      const label=document.createElement('label'),input=document.createElement('input');
      input.type='radio';input.name=q.id;input.value=value;input.checked=draft[q.id]===value;
      input.addEventListener('change',()=>{draft[q.id]=value;dirty=true;refresh();});
      label.append(input,document.createTextNode(title));choices.append(label);
    }
    const clear=document.createElement('button');clear.type='button';clear.textContent='清除';
    clear.addEventListener('click',()=>{draft[q.id]='';dirty=true;for(const el of choices.querySelectorAll('input'))el.checked=false;refresh();});
    choices.append(clear);field.append(choices);$('questions').append(field);
  }
}
async function load(id=null){
  if(busy)return;
  busy=true;imageReady=false;refresh();
  $('questions').inert=true;
  $('photo').removeAttribute('src');if(objectURL){URL.revokeObjectURL(objectURL);objectURL=null;}
  try{
    const s=await (await request('/api/state'+(id?'?image_id='+encodeURIComponent(id):''))).json();
    const blob=await (await request('/api/image/'+encodeURIComponent(s.image_id))).blob();
    objectURL=URL.createObjectURL(blob);
    $('photo').src=objectURL;await $('photo').decode();
    setState(s);imageReady=true;status('已載入圖片');
  }catch(e){state=null;status(e.message);}
  finally{busy=false;$('questions').inert=!imageReady;refresh();}
}
function navigate(id){
  if(!state||!id||id===state.image_id||busy)return;
  if(dirty&&!confirm('尚未儲存的答案將被捨棄，確定切換？')){$('jump').value=state.image_id;return;}
  load(id);
}
function nextIncomplete(){
  const i=state.images.findIndex(x=>x.image_id===state.image_id);
  const ordered=[...state.images.slice(i+1),...state.images.slice(0,i)];
  return ordered.find(x=>!x.complete)?.image_id;
}
async function save(advance){
  if(busy||!state||!imageReady)return;
  busy=true;refresh();$('questions').inert=true;
  let target=null;
  try{
    const data=await (await request('/api/save',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({image_id:state.image_id,revision:state.revision,labels:draft})})).json();
    setState(data);status('已儲存');
    if(advance){target=nextIncomplete();if(!target)status('全部圖片已完成');}
  }catch(e){status(e.message);}
  finally{busy=false;$('questions').inert=false;refresh();}
  if(target)await load(target);
}
$('prev').onclick=()=>navigate(state.images[state.images.findIndex(x=>x.image_id===state.image_id)-1]?.image_id);
$('next').onclick=()=>navigate(state.images[state.images.findIndex(x=>x.image_id===state.image_id)+1]?.image_id);
$('jump').onchange=()=>navigate($('jump').value);
$('unfinished').onclick=()=>navigate(nextIncomplete());
$('save').onclick=()=>save(false);$('saveNext').onclick=()=>save(true);
addEventListener('beforeunload',event=>{if(dirty){event.preventDefault();event.returnValue='';}});
if(!/^[A-Za-z0-9_-]{32,100}$/.test(token)){status('請使用終端機印出的完整本機網址（含 # 存取權杖）。');}
else load();
</script></body></html>"""

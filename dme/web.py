from pathlib import Path
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

router=APIRouter()
HTML="""<!doctype html>
<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>DME 決策比對展示</title>
<style>
body{font:16px system-ui,sans-serif;color:#192b3d;background:#f4f6f9;margin:0}main{max-width:1200px;margin:auto;padding:24px}h1{margin:0}section{background:white;border:1px solid #d9e0e8;border-radius:10px;padding:20px;margin:16px 0}label{display:block;margin:10px 0 4px}input,select,button,textarea{font:inherit;padding:8px;box-sizing:border-box}textarea{width:100%;min-height:240px;font:13px monospace}button{cursor:pointer;border:1px solid #23527b;background:#23527b;color:white;border-radius:5px;margin:5px 5px 5px 0}button:disabled{opacity:.5;cursor:wait}table{border-collapse:collapse;width:100%}th,td{padding:8px;border-bottom:1px solid #ddd;text-align:left;vertical-align:top}td{overflow-wrap:anywhere}#tablewrap{overflow:auto;max-height:550px}#status{white-space:pre-wrap}small{color:#526677}.stats{display:flex;flex-wrap:wrap;gap:20px}.stat{padding:8px;background:#edf3f8;border-radius:6px;min-width:130px}details{margin-top:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere}
</style></head><body><main><h1>Decision Model Engine</h1><p>資訊蒐集要項 × 文本｜零樣本決策展示（PoC）</p>
<section><strong>本地服務</strong><p id="health">尚未確認服務狀態</p><small>健康端點只表示程序狀態，不保證模型可用。結果必須由實際 API 回傳，沒有預設假分數。</small>
<label for="key">DME API Key（僅本次頁面使用，不持久化）</label><input id="key" type="password" autocomplete="off" size="35"><button id="checkruntime">檢視本進程執行狀態</button><p id="runtime" aria-live="polite"></p>
<label for="source">上傳 JSON 或載入示範資料</label><input type="file" id="source" accept=".json,application/json"><button id="load">載入 32 篇示範文本</button><button id="scale">載入 44 篇／100 面向</button><button id="loadsimple">載入極簡 4 欄位範例</button>
<label for="xlsxin">匯入／匯出 Excel 工作簿（.xlsx，上限 5 MB，需先填 API Key）</label><input type="file" id="xlsxin" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"><button id="dltemplate">匯出 Excel 範本</button>
<label for="apimode">呼叫 API 介面</label><select id="apimode"><option value="jobs" selected>完整比對（/v1/jobs，支援多面向與簡寫要項）</option><option value="screen">極簡對外介面（/v1/screen/jobs，扁平結果）</option></select>
<label for="input">輸入內容（可修改）</label><textarea id="input" spellcheck="false"></textarea>
<details><summary>長篇要項文字匯入（需確認）</summary><p><small>可直接貼上原始長篇文字進行整體相關性判定，不必加標記。原文直判不會自動拆解面向或分工；若已有標記，可選結構化解析。</small></p><label for="reqmode">要項處理方式</label><select id="reqmode"><option value="raw_direct" selected>原文直判（僅整體相關性）</option><option value="explicit_sections">已分段要項解析</option></select><label for="refdate">要項參考日期（原文直判選填）</label><input type="date" id="refdate"><button id="loadreq">載入長篇要項範例</button><textarea id="rawreq" placeholder="貼上原始要項或已分段文字"></textarea><button id="compile">解析預覽</button><button id="apply" disabled>確認並取代目前要項</button><pre id="preview"></pre></details><label for="batch">每批問題數</label><input id="batch" type="number" min="1" max="100" value="10">
<label for="threshold">接受門檻（尚未校準）</label><input id="threshold" type="number" min="0.51" max="1" step="0.01" value="0.8">
<label for="mode">文本處理模式</label><select id="mode"><option value="whole">完整原文（預設）</option><option value="auto">長文自動切窗（超過 24,000 字自動切）</option><option value="chunked">長文切片（候選證據）</option></select><label for="chunk">切片字元數</label><input id="chunk" type="number" min="1000" max="8000" value="4000"><label for="overlap">重疊字元數</label><input id="overlap" type="number" min="0" max="999" value="400"><p><button id="run">執行真實比對</button><button id="cancel" disabled>取消任務</button></p><progress id="progress" value="0" max="1"></progress> <span id="status" role="status"></span><p id="jobtiming" aria-live="polite"></p><p id="jobwork" aria-live="polite"></p><p><small>本地非同步任務，重新啟動服務即遺失；取消為合作式，不強制中斷正在執行的模型請求。勿提交敏感資料。</small></p></section>
<section><h2>既有任務</h2><p><small>依目前 API 模式查詢服務仍保留的任務；重新開啟頁面後可接續查看、取消或下載結果，不會重新提交。原始輸入不會由此取回。</small></p><button id="refreshjobs">更新任務列表</button><label for="jobpick">選擇任務</label><select id="jobpick"><option value="">請先更新任務列表</option></select><button id="attachjob" disabled>接續查看任務</button></section>
<section><h2>比對結果</h2><div class="stats" id="stats"></div><label for="filter">顯示結果</label><select id="filter"><option value="all">全部</option><option value="relevant">相關</option><option value="uncertain">不確定</option><option value="not_relevant">不相關</option></select><button id="export" disabled>匯出實際結果 JSON</button><button id="exportcsv" disabled>匯出實際結果 CSV</button><button id="exportxlsx" disabled>匯出實際結果 Excel</button><div id="tablewrap"><table><thead><tr><th>文件</th><th>要項</th><th>面向</th><th>分數</th><th>狀態</th><th>建議單位</th><th>候選證據區段</th></tr></thead><tbody id="rows"></tbody></table></div><details><summary>原始文件（非模型證據定位）</summary><div id="docs"></div></details></section></main><script>
"use strict";
const el=id=>document.getElementById(id);
let result=null, submitted=null, draft=null, activeJob=null, activeBasePath=null, activeKey=null, completedJobPath=null, busy=false, listedBasePath=null;
const controls=["run","load","scale","loadsimple","xlsxin","dltemplate","apimode","source","input","key","checkruntime","batch","threshold","mode","chunk","overlap","loadreq","rawreq","compile","reqmode","refdate","refreshjobs","jobpick"];
function lockControls(value){busy=value;for(const id of controls)el(id).disabled=value;el("apply").disabled=value||!draft;el("export").disabled=value||!result;el("exportcsv").disabled=value||!completedJobPath;el("exportxlsx").disabled=value||!completedJobPath;el("attachjob").disabled=value||!listedBasePath||!el("jobpick").value;}
function resetDraft(){draft=null;el("preview").textContent="";el("apply").disabled=true;}
function keyHeaders(key){if(!key)throw Error("請輸入 API Key");return {"Content-Type":"application/json","Authorization":"Bearer "+key};}
function authHeader(key){if(!key)throw Error("請輸入 API Key");return {"Authorization":"Bearer "+key};}
async function request(path,options={}){const r=await fetch(path,{...options,cache:"no-store"});if(!r.ok)throw Error("API 回傳 HTTP "+r.status+"；請確認服務及輸入格式。");return r.json();}
async function requestBlob(path,options={}){const r=await fetch(path,{...options,cache:"no-store"});if(!r.ok)throw Error("API 回傳 HTTP "+r.status+"；請確認服務、API Key 與工作簿格式。");return r.blob();}
function triggerDownload(blob,name){const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
function resetJobList(){listedBasePath=null;el("jobpick").replaceChildren(new Option("請先更新任務列表",""));el("attachjob").disabled=true;}
function selectedBasePath(){return el("apimode").value==="screen"?"/v1/screen/jobs":"/v1/jobs";}
el("key").oninput=()=>{resetJobList();el("runtime").textContent="";};el("apimode").onchange=resetJobList;el("jobpick").onchange=()=>{el("attachjob").disabled=busy||!listedBasePath||!el("jobpick").value;};
function loadBody(body){resetJobList();el("input").value=JSON.stringify(body,null,2);el("batch").value=body.question_batch??10;el("threshold").value=body.threshold??.8;el("mode").value=body.document_mode??"whole";el("chunk").value=body.chunk_chars??4000;el("overlap").value=body.chunk_overlap??400;clear();resetDraft();}
function wait(ms){return new Promise(resolve=>setTimeout(resolve,ms));}
function clear(){el("jobwork").textContent="";el("jobtiming").textContent="";result=null;submitted=null;completedJobPath=null;el("stats").replaceChildren();el("rows").replaceChildren();el("docs").replaceChildren();el("export").disabled=true;el("exportcsv").disabled=true;el("exportxlsx").disabled=true;}
function status(s){el("status").textContent=s;}
function normalizedRows(res){
 if(Array.isArray(res.matches)){
  return res.matches.map(m=>({document_id:m.document_id,requirement_id:m.requirement_id,aspect_id:"overall",score:m.score,status:m.status,units:[],evidence_candidates:m.evidence_candidates??[]}));
 }
 const out=[];
 for(const d of res.results??[])for(const a of d.decisions??[])out.push({document_id:d.document_id,...a});
 return out;
}
function render(){
 if(!result)return;
 const stats=el("stats"),rows=el("rows"),docs=el("docs");stats.replaceChildren();rows.replaceChildren();docs.replaceChildren();
 const flat=normalizedRows(result);
 const counts={relevant:0,uncertain:0,not_relevant:0};
 for(const a of flat)counts[a.status]=(counts[a.status]||0)+1;
 for(const [k,v] of Object.entries({"模型":result.backend,"模式":result.document_mode,"配對":result.pairs,"API 呼叫":result.requests,"耗時（秒）":Number(result.elapsed_seconds).toFixed(2),"相關":counts.relevant,"不確定":counts.uncertain})){const e=document.createElement("div");e.className="stat";e.textContent=k+"："+v;stats.append(e);}
 const titles=new Map((submitted?.requirements??[]).map(r=>[r.id,r.title||r.id]));
 const aspects=new Map((submitted?.requirements??[]).flatMap(r=>Array.isArray(r.aspects)?r.aspects.map(a=>[JSON.stringify([r.id,a.id]),a.focus]):[[JSON.stringify([r.id,"overall"]),r.text||r.raw_text||""]]));
 const filter=el("filter").value,frag=document.createDocumentFragment();
 for(const a of flat){
  if(filter!=="all"&&a.status!==filter)continue;
  const tr=document.createElement("tr");
  for(const v of [a.document_id,a.requirement_id+" "+(titles.get(a.requirement_id)||""),a.aspect_id+" "+(aspects.get(JSON.stringify([a.requirement_id,a.aspect_id]))||""),Number(a.score).toFixed(4),({relevant:"相關",not_relevant:"不相關",uncertain:"不確定"})[a.status],(a.units??[]).join("、")]){const td=document.createElement("td");td.textContent=v;tr.append(td);}
  const cell=document.createElement("td");for(const c of a.evidence_candidates??[]){const det=document.createElement("details"),s=document.createElement("summary"),p=document.createElement("pre");s.textContent="原文字元 "+c.char_start+"–"+c.char_end+"（候選）";p.textContent=c.text;det.append(s,p);cell.append(det);}tr.append(cell);frag.append(tr);
 }
 rows.append(frag);
 if(!submitted){const p=document.createElement("p");p.textContent="接續既有任務：原始提交內容未取回，僅顯示 API 回傳的 ID 與證據。";docs.append(p);}
 for(const d of submitted?.documents??[]){const det=document.createElement("details"),s=document.createElement("summary"),p=document.createElement("pre");s.textContent=d.id;p.textContent=d.text;det.append(s,p);docs.append(det);}
 el("export").disabled=false;
 el("exportcsv").disabled=!completedJobPath;
 el("exportxlsx").disabled=!completedJobPath;
}
el("filter").onchange=render;
el("checkruntime").onclick=async()=>{if(busy)return;lockControls(true);try{
 const rt=await request("/v1/runtime",{headers:authHeader(el("key").value)});
 const o=rt.observations??{};
 const mean=o.mean_call_seconds==null?"尚無資料":Number(o.mean_call_seconds).toFixed(2)+" 秒";
 const ep=Array.isArray(o.endpoints)?"｜端點數："+o.endpoints.length:"";
 el("runtime").textContent="並發上限："+rt.effective_document_concurrency+"｜預設批次："+rt.default_question_batch+"（上限 "+rt.configured_question_limit+"）｜任務忙碌："+(rt.task_busy?"是":"否")+"｜呼叫（中/等/成/敗/逾時）："+(o.active??0)+"/"+(o.waiting??0)+"/"+(o.completed??0)+"/"+(o.failed??0)+"/"+(o.admission_failed??0)+"｜平均呼叫："+mean+ep+"（僅本進程觀測，不代表模型就緒或 GPU 狀態）";
 status("已更新本進程執行狀態");
}catch(e){el("runtime").textContent="";status(e.message);}finally{lockControls(false);}};
async function loadDemo(path,apiMode,msg){if(busy)return;lockControls(true);try{const data=await request(path);el("apimode").value=apiMode;loadBody(data);status(msg);}catch(e){status(e.message);}finally{lockControls(false);}}
el("load").onclick=()=>loadDemo("/demo/input","jobs","已載入虛構資料");
el("scale").onclick=()=>loadDemo("/demo/scale","jobs","已載入虛構資料");
el("loadsimple").onclick=()=>loadDemo("/demo/simple","screen","已載入極簡虛構資料");
el("xlsxin").onchange=async()=>{if(busy)return;lockControls(true);try{const f=el("xlsxin").files[0];if(!f)return;if(f.size>5*1024*1024)throw Error("檔案上限 5 MB");const qs=new URLSearchParams({question_batch:el("batch").value,threshold:el("threshold").value,document_mode:el("mode").value});const data=await request("/v1/excel/import?"+qs.toString(),{method:"POST",headers:{...authHeader(el("key").value),"Content-Type":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},body:f});el("apimode").value="jobs";loadBody(data);status("已匯入 Excel 工作簿");}catch(e){status(e.message);}finally{el("xlsxin").value="";lockControls(false);}};
el("dltemplate").onclick=async()=>{if(busy)return;lockControls(true);try{const body=JSON.parse(el("input").value);const blob=await requestBlob("/v1/excel/template",{method:"POST",headers:keyHeaders(el("key").value),body:JSON.stringify(body)});triggerDownload(blob,"dme-template.xlsx");status("已匯出 Excel 範本");}catch(e){status(e.message);}finally{lockControls(false);}};
el("loadreq").onclick=async()=>{if(busy)return;lockControls(true);try{const obj=await request("/demo/requirements-text");el("rawreq").value=obj.text;el("reqmode").value="explicit_sections";resetDraft();status("已載入虛構長篇要項");}catch(e){status(e.message);}finally{lockControls(false);}};
el("rawreq").oninput=resetDraft;
el("reqmode").onchange=resetDraft;
el("refdate").onchange=resetDraft;
el("input").oninput=()=>{clear();resetDraft();};
el("compile").onclick=async()=>{if(busy)return;resetDraft();lockControls(true);try{draft=await request("/v1/requirements/compile",{method:"POST",headers:keyHeaders(el("key").value),body:JSON.stringify({text:el("rawreq").value,mode:el("reqmode").value,reference_date:el("refdate").value||null})});if(!draft.requires_review)throw Error("未取得待確認的解析結果");el("preview").textContent=JSON.stringify({requirements:draft.requirements,limitations:draft.limitations??[]},null,2);status("解析完成，請確認預覽後再套用");}catch(e){resetDraft();status(e.message);}finally{lockControls(false);}};
el("apply").onclick=()=>{if(busy||!draft)return;try{const body=el("input").value.trim()?JSON.parse(el("input").value):{documents:[]};body.requirements=draft.requirements;body.question_language="zh";el("apimode").value="jobs";loadBody(body);status("已套用確認後的長篇要項");}catch(e){status(e.message);}};
el("source").onchange=async()=>{if(busy)return;lockControls(true);try{const f=el("source").files[0];if(!f)return;if(f.size>5*1024*1024)throw Error("檔案上限 5 MB");loadBody(JSON.parse(await f.text()));status("已載入");}catch(e){status(e.message);}finally{lockControls(false);}};
el("cancel").onclick=async()=>{if(!activeJob||!activeBasePath)return;el("cancel").disabled=true;try{await request(activeBasePath+"/"+encodeURIComponent(activeJob)+"/cancel",{method:"POST",headers:keyHeaders(activeKey)});status("取消已請求，等待目前模型呼叫結束");}catch(e){status(e.message);if(activeJob)el("cancel").disabled=false;}};
async function followJob(basePath,id,key,body){
 activeJob=id;activeBasePath=basePath;activeKey=key;el("cancel").disabled=false;
 const headers=keyHeaders(key),path=basePath+"/"+encodeURIComponent(id);
 while(true){
  const s=await request(path,{headers});el("progress").max=s.total_documents;el("progress").value=s.processed_documents;
  el("jobtiming").textContent=s.queue_seconds==null?"":("排隊："+Number(s.queue_seconds).toFixed(1)+" 秒｜執行："+(s.execution_seconds==null?"尚未開始":Number(s.execution_seconds).toFixed(1)+" 秒")+"｜總耗時："+Number(s.age_seconds).toFixed(1)+" 秒");
  el("jobwork").textContent=s.total_window_pairs==null?"":("基礎切窗配對："+s.completed_window_pairs+"/"+s.total_window_pairs+"（"+s.window_pair_progress_percent+"%）｜平均處理速率："+(s.window_pairs_per_second==null?"資料不足":Number(s.window_pairs_per_second).toFixed(3)+" 配對/秒")+"｜預估剩餘："+(s.estimated_remaining_seconds==null?"尚無可靠估算":Number(s.estimated_remaining_seconds).toFixed(1)+" 秒（目前任務速率粗估）"));
  const pct=s.progress_percent!=null?"（"+s.progress_percent+"%）":"";
  status("任務 "+id+"｜"+s.status+"｜"+s.processed_documents+"/"+s.total_documents+pct+(s.cancellation_requested?"（取消已請求）":""));
  if(s.status==="completed"){submitted=body;result=await request(path+"/result",{headers});completedJobPath=path;render();status("已取得實際 API 結果");break;}
  if(s.status==="failed"||s.status==="cancelled")break;
  await wait(800);
 }
}
el("refreshjobs").onclick=async()=>{if(busy)return;resetJobList();lockControls(true);try{
 const basePath=selectedBasePath(),data=await request(basePath,{headers:authHeader(el("key").value)});
 for(const j of data.jobs??[]){el("jobpick").add(new Option(j.job_id+"｜"+j.status+"｜"+j.processed_documents+"/"+j.total_documents,j.job_id));}
 listedBasePath=basePath;status("已取得 "+(data.jobs??[]).length+" 筆既有任務");
 }catch(e){resetJobList();status(e.message);}finally{lockControls(false);}};
el("attachjob").onclick=async()=>{if(busy||!listedBasePath||listedBasePath!==selectedBasePath()||!el("jobpick").value)return;
 const id=el("jobpick").value,basePath=listedBasePath,key=el("key").value;
 clear();lockControls(true);el("progress").value=0;
 try{await followJob(basePath,id,key,null);}
 catch(e){clear();status(e.message+"；既有任務 ID："+id+"（可能已逾期或仍在執行）");}
 finally{activeJob=null;activeBasePath=null;activeKey=null;el("cancel").disabled=true;lockControls(false);}
};
el("run").onclick=async()=>{if(busy)return;clear();lockControls(true);el("progress").value=0;let accepted=null;
 try{
  const key=el("key").value,headers=keyHeaders(key),apiMode=el("apimode").value;
  const raw=JSON.parse(el("input").value);
  const basePath=apiMode==="screen"?"/v1/screen/jobs":"/v1/jobs";
  const body=apiMode==="screen"?{
   documents:raw.documents,requirements:raw.requirements,
   question_batch:Number(el("batch").value),threshold:Number(el("threshold").value),
   document_mode:el("mode").value,chunk_chars:Number(el("chunk").value),chunk_overlap:Number(el("overlap").value),
   ...(raw.question_language?{question_language:raw.question_language}:{})
  }:{...raw,question_batch:Number(el("batch").value),threshold:Number(el("threshold").value),document_mode:el("mode").value,chunk_chars:Number(el("chunk").value),chunk_overlap:Number(el("overlap").value)};
  const job=await request(basePath,{method:"POST",headers,body:JSON.stringify(body)});
  accepted=job.job_id;await followJob(basePath,accepted,key,body);
 }catch(e){clear();status(e.message+(accepted?"；已受理任務 ID："+accepted+"（可透過 API 查詢／取消；不代表任務已終止）":""));}
 finally{activeJob=null;activeBasePath=null;activeKey=null;el("cancel").disabled=true;lockControls(false);}
};
el("export").onclick=()=>{if(!result)return;triggerDownload(new Blob([JSON.stringify(result,null,2)],{type:"application/json"}),"dme-results.json");};
el("exportcsv").onclick=async()=>{if(busy||!completedJobPath)return;lockControls(true);try{const blob=await requestBlob(completedJobPath+"/result.csv",{headers:authHeader(el("key").value)});triggerDownload(blob,"dme-results.csv");}catch(e){status(e.message);}finally{lockControls(false);}};
el("exportxlsx").onclick=async()=>{if(busy||!completedJobPath)return;lockControls(true);try{const blob=await requestBlob(completedJobPath+"/result.xlsx",{headers:authHeader(el("key").value)});triggerDownload(blob,"dme-results.xlsx");}catch(e){status(e.message);}finally{lockControls(false);}};
fetch("/health",{cache:"no-store"}).then(r=>r.json()).then(h=>{el("health").textContent=h.status+" / "+h.model_readiness;}).catch(()=>{el("health").textContent="服務狀態無法取得";});
</script></body></html>"""

@router.get('/',include_in_schema=False)
def root_redirect():
    return RedirectResponse(url='/demo',status_code=307,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY'})

@router.get('/demo',response_class=HTMLResponse,include_in_schema=False)
def demo():
    return HTMLResponse(HTML,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY'})

@router.get('/demo/input',include_in_schema=False)
def demo_input():
    # Only the bundled synthetic fixture, never an arbitrary path.
    p=Path(__file__).resolve().parents[1]/'demo'/'input.json'
    if not p.is_file(): raise HTTPException(404,'Bundled synthetic demo unavailable')
    return JSONResponse(json.loads(p.read_text(encoding='utf-8')),headers={'Cache-Control':'no-store'})

@router.get('/demo/simple',include_in_schema=False)
def demo_simple():
    p=Path(__file__).resolve().parents[1]/'demo'/'input.json'
    if not p.is_file(): raise HTTPException(404,'Bundled synthetic demo unavailable')
    raw=json.loads(p.read_text(encoding='utf-8'))
    docs=raw['documents'][:3]
    reqs=[{'id':r['id'],'text':f"{r['title']}：{r['aspects'][0]['focus']}"} for r in raw['requirements'][:2]]
    return JSONResponse({'documents':docs,'requirements':reqs,'document_mode':'auto','threshold':0.8},
                        headers={'Cache-Control':'no-store'})

@router.get('/demo/scale',include_in_schema=False)
def demo_scale():
    p=Path(__file__).resolve().parents[1]/'demo'/'scale_input.json'
    if not p.is_file(): raise HTTPException(404,'Bundled synthetic demo unavailable')
    return JSONResponse(json.loads(p.read_text(encoding='utf-8')),headers={'Cache-Control':'no-store'})

@router.get('/demo/requirements-text',include_in_schema=False)
def demo_requirements():
    p=Path(__file__).resolve().parents[1]/'demo'/'requirements_long.txt'
    if not p.is_file(): raise HTTPException(404,'Bundled synthetic demo unavailable')
    return JSONResponse({'text':p.read_text(encoding='utf-8')},headers={'Cache-Control':'no-store'})

"""Operator-run H100 acceptance bundle; only bundled synthetic fixtures."""
import argparse,hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from .benchmark import run_suite,write_report
from .core import configured_backend
from .preflight import check_kev,check_clef,SHA

ROOT=Path(__file__).resolve().parents[1]
def utc():return datetime.now(timezone.utc).isoformat()

def gpu_snapshot(index):
    raw=subprocess.check_output(['nvidia-smi','--id='+str(index),
        '--query-gpu=index,name,uuid,driver_version,memory.total,memory.used',
        '--format=csv,noheader,nounits'],text=True,timeout=10)
    rows=[x.strip() for x in raw.splitlines() if x.strip()]
    if len(rows)!=1:raise ValueError('one selected GPU required')
    idx,name,uuid,driver,total,used=[x.strip() for x in rows[0].split(',')]
    if idx!=str(index) or 'H100' not in name.upper():raise ValueError('selected GPU is not H100')
    return {'index':idx,'name':name,'uuid':uuid,'driver_version':driver,'memory_total_mib':int(total),
            'memory_used_mib':int(used),'measurement':'point_sample_not_peak'}

def read_fixture(name):
    raw=(ROOT/'demo'/name).read_bytes()
    return json.loads(raw),hashlib.sha256(raw).hexdigest()

def model_preflight(backend,provider,revision):
    if not hasattr(backend,'url'):
        raise ValueError('legacy acceptance requires a single endpoint')
    base=backend.url.removesuffix('/v1/systemone')
    if urlsplit(base).hostname not in ('127.0.0.1','localhost','::1'):
        raise ValueError('acceptance requires same-workstation loopback model server')
    r=backend.client.get(base+('/v1/models' if provider=='kev' else '/health'))
    r.raise_for_status()
    return check_kev(r.json(),revision,backend.model) if provider=='kev' else check_clef(r.json(),revision,backend.model)

def plans(provider,phase):
    if phase=='smoke':return [('smoke-zh','input.json','gold.json',[1,10,20],False,2)]
    return [
        ('baseline-zh','input.json','gold.json',[1,5,10,20],False,None),
        ('baseline-en','input_en_questions.json','gold.json',[1,5,10,20],False,None),
        ('reverse-zh','input.json','gold.json',[1,10,20],True,None),
        ('scale-zh','scale_input.json','scale_gold.json',[1,5,10,20,50,100 if provider=='kev' else 64],False,None),
    ]

def run_acceptance(backend,provider,revision,out,gpu_index,phase,repeat,cache_label,*,snapshot=gpu_snapshot):
    if provider not in ('kev','clef') or phase not in ('smoke','full') or repeat<1 or not SHA.fullmatch(revision):
        raise ValueError('invalid acceptance arguments')
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    manifest={'provider':provider,'requested_model':backend.model,'requested_revision':revision,
              'phase':phase,'repeat':repeat,'cache_label_operator_declared':cache_label,'started_at':utc(),
              'status':'started','synthetic_gold_only':True,'scenarios':[],
              'limitations':['model identity is server-reported, not cryptographic attestation',
              'GPU samples are not proof of model placement or peak VRAM',
              'no quality threshold or production approval implied']}
    def save():write_report(out/'manifest.json',manifest)
    save()
    try:
        manifest['gpu_before']=snapshot(gpu_index)
        manifest['identity']=model_preflight(backend,provider,revision);save()
        for name,data_file,gold_file,batches,reverse,limit in plans(provider,phase):
            data,sha=read_fixture(data_file);gold,gsha=read_fixture(gold_file)
            if limit:
                data={**data,'documents':data['documents'][:limit]}
                gold={d['id']:gold[d['id']] for d in data['documents']}
            entry={'name':name,'input_sha256':sha,'gold_sha256':gsha,'document_ids':[d['id'] for d in data['documents']],
                   'batches':batches,'reverse':reverse,'report':name+'.json','status':'running'}
            manifest['scenarios'].append(entry);save()
            report=run_suite(data,gold,backend,batches,repeat=repeat,reverse=reverse,save=lambda r:write_report(out/entry['report'],r))
            entry['status']='completed' if all(r['status']=='completed' for r in report) else 'incomplete'
            entry['cases']=[{'batch':r['question_batch'],'repeat':r['repeat'],'status':r['status']} for r in report]
            save()
        manifest['gpu_after']=snapshot(gpu_index)
        manifest['status']='completed' if all(x['status']=='completed' for x in manifest['scenarios']) else 'incomplete'
    except KeyboardInterrupt:
        manifest['status']='incomplete'
        manifest['error_type']='KeyboardInterrupt'
        for entry in manifest['scenarios']:
            if entry['status']=='running':entry['status']='interrupted'
        raise
    except Exception as exc:
        manifest['status']='blocked' if not manifest['scenarios'] else 'incomplete'
        manifest['error_type']=type(exc).__name__
        for entry in manifest['scenarios']:
            if entry['status']=='running':entry['status']='incomplete'
    finally:
        manifest['finished_at']=utc();save()
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--backend',choices=['kev','clef'],required=True)
    p.add_argument('--revision',required=True)
    p.add_argument('--gpu-index',type=int,required=True)
    p.add_argument('--phase',choices=['smoke','full'],default='smoke')
    p.add_argument('--repeat',type=int,default=1)
    p.add_argument('--cache-label',choices=['cold-start','warm','unspecified'],default='unspecified')
    p.add_argument('--out-dir',required=True)
    a=p.parse_args()
    b=configured_backend(a.backend)
    try:m=run_acceptance(b,a.backend,a.revision,a.out_dir,a.gpu_index,a.phase,a.repeat,a.cache_label)
    finally:b.close()
    print(json.dumps({'status':m['status'],'manifest':str(Path(a.out_dir)/'manifest.json')},ensure_ascii=False))
    if m['status']!='completed':raise SystemExit(2)
if __name__=='__main__':main()

import argparse,json,statistics,os,time,tempfile
import httpx
from pathlib import Path
from .core import MatchRequest,configured_backend,match

def flatten(result):
    pairs=[((d['document_id'],a['requirement_id'],a['aspect_id']),a) for d in result['results'] for a in d['decisions']]
    rows=dict(pairs)
    if len(rows)!=len(pairs): raise ValueError('duplicate result pair')
    return rows

def evaluate(result,gold):
    expected={(d,r,a) for d,rs in gold.items() for r,aa in rs.items() for a in aa}
    rows=flatten(result)
    if set(gold)!={d['document_id'] for d in result['results']} or not expected<=rows.keys():
        raise ValueError('gold/result mismatch')
    predicted={k for k,a in rows.items() if a['status']=='relevant'}
    tp=len(expected & predicted); fp=len(predicted-expected); fn=len(expected-predicted)
    return {'tp':tp,'fp':fp,'fn':fn,'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None,
            'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
            'uncertain':sum(a['status']=='uncertain' for a in rows.values())}

def write_report(path,report):
    path=Path(path)
    fd,tmp=tempfile.mkstemp(prefix=path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as fp:
            json.dump(report,fp,ensure_ascii=False,indent=2)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def run_suite(data,gold,backend,batches,*,repeat=1,reverse=False,save=None):
    # Validate the planned pair universe before any backend access.
    req=MatchRequest.model_validate({**data,'question_batch':1})
    universe={(d.id,r.id,a.id) for d in req.documents for r in req.requirements for a in r.aspects}
    expected={(d,r,a) for d,rs in gold.items() for r,aa in rs.items() for a in aa}
    if set(gold)!={d.id for d in req.documents} or not expected<=universe:
        raise ValueError('gold contains unknown documents or aspects')
    if repeat<1 or not batches or batches[0]!=1 or any(not 1<=b<=100 for b in batches):
        raise ValueError('invalid benchmark batch plan')
    report=[];baseline=None
    for rep in range(repeat):
        for b in batches:
            meta={'backend':backend.name,'requested_model':getattr(backend,'model',None),'question_batch':b,
                  'repeat':rep+1,'reverse_questions':reverse,'planned_pairs':len(universe)}
            start=time.perf_counter()
            if b>backend.max_questions:
                r={**meta,'status':'unsupported_batch','elapsed_seconds':0}
            else:
                try:
                    r=match(MatchRequest.model_validate({**data,'question_batch':b}),backend,reverse_questions=reverse)
                    rows=flatten(r)
                    if rows.keys()!=universe or r['pairs']!=len(universe): raise ValueError('pair universe mismatch')
                    if b==1 and baseline is None: baseline=rows
                    r.update(meta,status='completed',metrics=evaluate(r,gold))
                    r['agreement_to_first']=sum(v['status']==baseline[k]['status'] for k,v in rows.items())/len(rows) if baseline is not None else None
                    r['mean_abs_score_delta']=statistics.mean(abs(v['score']-baseline[k]['score']) for k,v in rows.items()) if baseline is not None else None
                    r['decisions_per_second']=r['pairs']/max(r['elapsed_seconds'],1e-9)
                    r['documents_per_second']=len(r['results'])/max(r['elapsed_seconds'],1e-9)
                except Exception as exc:
                    # Do not persist upstream error bodies, potentially sensitive state, or partial scores.
                    code=exc.response.status_code if isinstance(exc,httpx.HTTPStatusError) else None
                    r={**meta,'status':'failed','error_type':type(exc).__name__,'http_status':code,
                       'elapsed_seconds':time.perf_counter()-start}
            report.append(r)
            if save is not None: save(report)
            print(b,r['status'],r.get('metrics'),flush=True)
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--backend',choices=['kev','clef'],required=True)
    p.add_argument('--data',default='demo/input.json');p.add_argument('--gold',default='demo/gold.json')
    p.add_argument('--batches',default='1,5,10,20');p.add_argument('--out',required=True)
    p.add_argument('--repeat',type=int,default=1);p.add_argument('--reverse',action='store_true')
    a=p.parse_args()
    batches=[int(x) for x in a.batches.split(',')]
    if a.repeat<1 or not batches or batches[0]!=1 or any(not 1<=b<=100 for b in batches): p.error('repeat >= 1; first batch must be 1; batches 1..100')
    data=json.loads(Path(a.data).read_text(encoding='utf-8'));gold=json.loads(Path(a.gold).read_text(encoding='utf-8'))
    backend=configured_backend(a.backend)
    try:
        report=run_suite(data,gold,backend,batches,repeat=a.repeat,reverse=a.reverse,save=lambda r:write_report(a.out,r))
    finally: backend.close()
    if any(r['status']!='completed' for r in report): raise SystemExit(2)
if __name__=='__main__': main()

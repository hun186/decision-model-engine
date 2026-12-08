import argparse,json,statistics
from pathlib import Path
from .core import MatchRequest,configured_backend,match

def flatten(result):
    return {(d['document_id'],a['requirement_id'],a['aspect_id']):a for d in result['results'] for a in d['decisions']}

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

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--backend',choices=['kev','clef'],required=True)
    p.add_argument('--data',default='demo/input.json');p.add_argument('--gold',default='demo/gold.json')
    p.add_argument('--batches',default='1,5,10,20');p.add_argument('--out',required=True)
    p.add_argument('--repeat',type=int,default=1);p.add_argument('--reverse',action='store_true')
    a=p.parse_args()
    batches=[int(x) for x in a.batches.split(',')]
    if a.repeat<1 or not batches or batches[0]!=1: p.error('repeat >= 1; first batch must be 1')
    data=json.loads(Path(a.data).read_text(encoding='utf-8'));gold=json.loads(Path(a.gold).read_text(encoding='utf-8'))
    backend=configured_backend(a.backend)
    report=[];baseline=None
    try:
        for rep in range(a.repeat):
            for b in batches:
                r=match(MatchRequest.model_validate({**data,'question_batch':b}),backend,reverse_questions=a.reverse)
                rows=flatten(r)
                if baseline is None: baseline=rows
                if rows.keys()!=baseline.keys(): raise ValueError('pair identity mismatch')
                r['metrics']=evaluate(r,gold)
                r['agreement_to_first']=sum(v['status']==baseline[k]['status'] for k,v in rows.items())/len(rows)
                r['mean_abs_score_delta']=statistics.mean(abs(v['score']-baseline[k]['score']) for k,v in rows.items())
                r['decisions_per_second']=r['pairs']/max(r['elapsed_seconds'],1e-9)
                r['documents_per_second']=len(r['results'])/max(r['elapsed_seconds'],1e-9)
                r['repeat']=rep+1; r['reverse_questions']=a.reverse; r['requested_model']=backend.model
                report.append(r);print(b,r['metrics'],round(r['decisions_per_second'],2),flush=True)
        Path(a.out).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    finally: backend.close()
if __name__=='__main__': main()

"""Offline synthetic stress evaluation. Standard library only."""
import argparse,json,hashlib
from pathlib import Path

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def union(xs):
    out=[]
    for a,b in sorted(xs):
        if out and a<=out[-1][1]:out[-1]=(out[-1][0],max(b,out[-1][1]))
        else:out.append((a,b))
    return out
def length(xs):return sum(b-a for a,b in xs)
def intersect(a,b):return sum(max(0,min(y,v)-max(x,u)) for x,y in a for u,v in b)
def ratio(a,b):return a/b if b else None
def evaluate(data,gold,result):
    doc=data['documents'][0];text=doc['text']; labels=gold['labels']
    if doc['id']!=gold['document_id'] or hashlib.sha256(text.encode()).hexdigest()!=gold['sha256']:raise ValueError('input/gold fingerprint mismatch')
    if len(result['results'])!=1 or result['results'][0]['document_id']!=doc['id']:raise ValueError('result document mismatch')
    rows=result['results'][0]['decisions']; ids=[r['requirement_id'] for r in rows]
    if len(ids)!=len(set(ids)) or set(ids)!=set(labels) or result['pairs']!=len(labels) or any(r['aspect_id']!='overall' for r in rows):raise ValueError('result pair universe mismatch')
    tp=fp=fn=tn=uncertain=tri_correct=0; spans=half=full=gold_chars=pred_chars=overlap=0; negative_candidates=0; errors=[]; detail=[]
    evidence_requested=result.get('evidence_mode') in ('shadow','shadow_audit','shadow_grouped','shadow_shared','shadow_shared_grouped','categorical_two_stage','categorical_joint','categorical_selection','categorical_boolean','categorical_adaptive','categorical_local')
    for r in rows:
        rid=r['requirement_id']; status=r['status']; assert status in ('relevant','not_relevant','uncertain')
        expected=bool(labels[rid]); pred=status=='relevant'; uncertain+=status=='uncertain';tri_correct+=status==('relevant' if expected else 'not_relevant')
        tp+=expected and pred; fp+=not expected and pred; fn+=expected and not pred; tn+=not expected and not pred
        block=r.get('passage_evidence',{}); pp=block.get('evidence_candidates',[]); gg=labels[rid]
        def validate(items):
            xs=[]
            for c in items:
                a,b=c['char_start'],c['char_end']
                if type(a) is not int or type(b) is not int or not 0<=a<b<=len(text) or c['text']!=text[a:b]:raise ValueError(f'{rid}: invalid source span')
                xs.append((a,b))
            return xs
        g=validate(gg);p=union(validate(pp));gu=union(g)
        gold_chars+=length(gu);pred_chars+=length(p);overlap+=intersect(gu,p);spans+=len(g)
        half+=sum(intersect([x],p)*2>=x[1]-x[0] for x in g);full+=sum(intersect([x],p)==x[1]-x[0] for x in g)
        negative_candidates+=not expected and bool(p)
        if pred!=expected:errors.append(rid)
        detail.append({'id':rid,'expected_relevant':expected,'score':r['score'],'status':status,'evidence_status':block.get('status','not_requested'),'coverage':block.get('coverage','not_requested'),'candidate_count':len(pp),'gold_span_count':len(g),'gold_spans_half_covered':sum(intersect([x],p)*2>=x[1]-x[0] for x in g)})
    if set(result['results'][0]['matched_requirements'])!={r['requirement_id'] for r in rows if r['status']=='relevant'}:raise ValueError('matched_requirements mismatch')
    return {'synthetic_only':True,'classification':{'tp':tp,'fp':fp,'fn':fn,'tn':tn,'precision':ratio(tp,tp+fp),'recall':ratio(tp,tp+fn),'f1':ratio(2*tp,2*tp+fp+fn),'binary_accuracy':ratio(tp+tn,len(rows)),'three_state_exact_accuracy':ratio(tri_correct,len(rows)),'uncertain':uncertain,'binary_mismatch_ids':errors},'evidence':{'requested':evidence_requested,'gold_spans':spans,'gold_chars':gold_chars,'predicted_chars':pred_chars,'overlap_chars':overlap,'character_precision':ratio(overlap,pred_chars) if evidence_requested else None,'character_recall':ratio(overlap,gold_chars) if evidence_requested else None,'character_f1':ratio(2*overlap,gold_chars+pred_chars) if evidence_requested else None,'span_recall_half':ratio(half,spans) if evidence_requested else None,'span_recall_full':ratio(full,spans) if evidence_requested else None,'negative_pairs_with_evidence':negative_candidates if evidence_requested else None},'cost':{k:result.get(k) for k in ('requests','pairs','evaluated_window_pairs','elapsed_seconds','evidence_requests_attempted','evidence_questions_attempted','evidence_failed_pairs','evidence_incomplete_pairs','evidence_negative_pairs_audited')},'decisions':detail,'limitations':['Fixed fictional engineering fixture; no generalization to real accuracy.','Uncertain is not accepted in binary classification, but not treated as confirmed negative in three-state metric.','Gold covers core event passages, not all contextual facts.','Whole/off run does not evaluate passage evidence.']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('result');p.add_argument('--input',default='dme-stress-40.json');p.add_argument('--gold',default='dme-stress-40-gold.json');p.add_argument('--out',default='dme-stress-40-evaluation.json');a=p.parse_args()
    r=evaluate(load(a.input),load(a.gold),load(a.result));Path(a.out).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in r.items() if k!='decisions'},ensure_ascii=False,indent=2));print('Saved:',a.out)

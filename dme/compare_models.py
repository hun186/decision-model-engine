"""Compare two locally collected acceptance bundles without fabricating results."""
import argparse,json,math
from pathlib import Path
from statistics import median
from .benchmark import write_report

def load_bundle(path,provider):
    root=Path(path);m=json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    if m.get('provider')!=provider or m.get('status') not in ('completed','incomplete') or not m.get('identity') or m.get('synthetic_gold_only') is not True:
        raise ValueError('missing usable model identity or synthetic acceptance evidence')
    by_name={}
    for s in m['scenarios']:
        name=s['name']
        if name in by_name or s['report']!=name+'.json' or Path(name).name!=name or name in ('','.','..'):
            raise ValueError('invalid scenario name')
        p=root/s['report']
        rows=json.loads(p.read_text(encoding='utf-8')) if p.is_file() else []
        keys=set()
        for r in rows:
            k=(r['question_batch'],r['repeat'])
            if k in keys or r['question_batch'] not in s['batches'] or not 1<=r['repeat']<=m['repeat']:
                raise ValueError('unexpected or duplicate benchmark case')
            keys.add(k)
        by_name[name]=(s,rows)
    return m,by_name

def metric(rows,key):
    values=[r['metrics'].get(key) for r in rows]
    return median(values) if values and all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in values) else None

def aggregate(rows,repeat):
    if len(rows)!=repeat or any(r.get('status')!='completed' for r in rows):return None
    speed=[r['decisions_per_second'] for r in rows]
    if any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) or x<=0 for x in speed):
        raise ValueError('invalid measured throughput')
    return {'runs':len(rows),'decisions_per_second_median':median(speed),
            'precision_median':metric(rows,'precision'),'recall_median':metric(rows,'recall'),'f1_median':metric(rows,'f1'),
            'pairs':rows[0]['pairs']}

def compare(kev_dir,clef_dir):
    km,ks=load_bundle(kev_dir,'kev');cm,cs=load_bundle(clef_dir,'clef')
    for key in ('phase','repeat','cache_label_operator_declared'):
        if km[key]!=cm[key]:raise ValueError('mismatched experiment '+key)
    for key in ('uuid','driver_version'):
        if not km['gpu_before'].get(key) or km['gpu_before'][key]!=cm['gpu_before'].get(key):
            raise ValueError('different or unspecified GPU/driver')
    rows=[];missing=[]
    for name in sorted(set(ks)|set(cs)):
        if name not in ks or name not in cs:
            missing.append({'scenario':name,'reason':'missing scenario'});continue
        a,ar=ks[name];b,br=cs[name]
        for key in ('input_sha256','gold_sha256','document_ids','reverse'):
            if a[key]!=b[key]:raise ValueError('mismatched scenario fixture '+name+' '+key)
        for batch in sorted(set(a['batches'])|set(b['batches'])):
            ka=aggregate([r for r in ar if r['question_batch']==batch],km['repeat'])
            ca=aggregate([r for r in br if r['question_batch']==batch],cm['repeat'])
            if ka is None or ca is None:
                missing.append({'scenario':name,'batch':batch,'kev_available':ka is not None,'clef_available':ca is not None});continue
            if ka['pairs']!=ca['pairs']:raise ValueError('different evaluated pair counts')
            rows.append({'scenario':name,'batch':batch,'kev':ka,'clef':ca,
                         'clef_to_kev_throughput_ratio':ca['decisions_per_second_median']/ka['decisions_per_second_median']})
    return {'status':'comparable_cases_available' if rows else 'no_comparable_cases',
            'same_reported_gpu':km['gpu_before']['uuid'],'phase':km['phase'],'repeat':km['repeat'],
            'rows':rows,'unavailable_or_unpaired':missing,
            'limitations':['synthetic labels only','server/GPU identity is reported metadata','same declared cache label does not prove equal cache state','no automatic model selection or quality certification']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kev',required=True);p.add_argument('--clef',required=True);p.add_argument('--out',required=True)
    a=p.parse_args()
    if Path(a.out).exists():p.error('output already exists')
    result=compare(a.kev,a.clef);write_report(a.out,result)
    print(json.dumps({'status':result['status'],'comparable_cases':len(result['rows']),'unpaired':len(result['unavailable_or_unpaired'])}))
    if not result['rows']:raise SystemExit(2)
if __name__=='__main__':main()

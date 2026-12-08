import json
import pytest
from dme.compare_models import compare

def bundle(path,provider,speed,batches=(1,10),sha='fixture',uuid='gpu-fixture',failed=()):
    path.mkdir()
    scenario={'name':'smoke-zh','report':'smoke-zh.json','input_sha256':sha,'gold_sha256':'gold',
              'document_ids':['d'],'reverse':False,'batches':list(batches)}
    manifest={'provider':provider,'status':'incomplete' if failed else 'completed','identity':{'model':'fixture'},
              'synthetic_gold_only':True,'phase':'smoke','repeat':1,'cache_label_operator_declared':'warm',
              'gpu_before':{'uuid':uuid,'driver_version':'fixture'},'scenarios':[scenario]}
    rows=[{'question_batch':b,'repeat':1,'status':'failed' if b in failed else 'completed','pairs':20,
           'decisions_per_second':speed,'metrics':{'precision':.8,'recall':.9,'f1':.847}} for b in batches]
    (path/'manifest.json').write_text(json.dumps(manifest))
    (path/'smoke-zh.json').write_text(json.dumps(rows))
    return path

def test_only_matched_complete_cases(tmp_path):
    k=bundle(tmp_path/'k','kev',100,batches=(1,10,100))
    c=bundle(tmp_path/'c','clef',200,batches=(1,10,64),failed=(10,))
    r=compare(k,c)
    assert len(r['rows'])==1 and r['rows'][0]['clef_to_kev_throughput_ratio']==2
    assert len(r['unavailable_or_unpaired'])==3
@pytest.mark.parametrize('kw',[{'sha':'different'},{'uuid':'other'}])
def test_mismatched_evidence_refused(tmp_path,kw):
    k=bundle(tmp_path/'k','kev',100)
    c=bundle(tmp_path/'c','clef',200,**kw)
    with pytest.raises(ValueError):compare(k,c)

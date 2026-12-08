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


def test_acceptance_producer_to_comparison(tmp_path):
    import httpx
    from dme.core import SystemOneBackend
    from dme.acceptance import run_acceptance
    rev='a'*40
    def gpu(index):
        return {'name':'fixture H100','index':index,'uuid':'fixture-gpu','driver_version':'fixture'}
    for provider in ('kev','clef'):
        def handler(req):
            if req.method=='GET':
                if provider=='kev':
                    return httpx.Response(200,json={'models':[{'name':'kev-latest','run':'jaredpalmer/kev-9b@'+rev,'device':'cuda','backend':'torch','dtype':'bf16','truncate_states':False}]})
                return httpx.Response(200,json={'status':'ready','model':'clef-flash','precision':'bf16','revision':rev})
            body=json.loads(req.content)
            return httpx.Response(200,json={'answers':{q:{'type':'noul','noul':.5} for q in body['questions']}})
        b=SystemOneBackend('http://127.0.0.1:8008',provider=provider,transport=httpx.MockTransport(handler))
        try:
            m=run_acceptance(b,provider,rev,tmp_path/provider,0,'smoke',1,'unspecified',snapshot=gpu)
            assert m['status']=='completed'
        finally:b.close()
    result=compare(tmp_path/'kev',tmp_path/'clef')
    assert [r['batch'] for r in result['rows']]==[1,10,20]
    assert not result['unavailable_or_unpaired']

import json
from pathlib import Path
from dme.benchmark import run_suite,write_report
ROOT=Path(__file__).resolve().parents[1]
def fixtures():
    data=json.loads((ROOT/'demo/input.json').read_text(encoding='utf-8'))
    data['documents']=data['documents'][:1]
    gold=json.loads((ROOT/'demo/gold.json').read_text(encoding='utf-8'))
    return data,{data['documents'][0]['id']:gold[data['documents'][0]['id']]}
class Stub:
    name='test-double'
    model='fixture'
    max_questions=20
    def predict(self,state,questions):
        if len(questions)==10: raise ValueError('private text must not leak')
        return dict.fromkeys(questions,.95)
def test_suite_saves_each_case(tmp_path):
    data,gold=fixtures()
    output=tmp_path/'result.json'
    report=run_suite(data,gold,Stub(),[1,10,20,50],save=lambda r:write_report(output,r))
    assert [r['status'] for r in report]==['completed','failed','completed','unsupported_batch']
    assert report[2]['agreement_to_first']==1
    assert 'metrics' not in report[1] and 'results' not in report[1]
    assert 'private text' not in output.read_text()
    assert json.loads(output.read_text())==report
def test_no_baseline_is_not_fake_agreement():
    class NoSingle(Stub):
        def predict(self,state,questions):
            if len(questions)==1: raise ValueError('baseline unavailable')
            return dict.fromkeys(questions,.9)
    data,gold=fixtures()
    r=run_suite(data,gold,NoSingle(),[1,5])
    assert r[0]['status']=='failed'
    assert r[1]['agreement_to_first'] is None

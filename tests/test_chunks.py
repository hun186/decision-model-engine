import pytest
from dme.chunks import split_text
from dme.core import MatchRequest,match

def test_unicode_coverage():
    text='甲乙𠮷😀。\n'*1000
    chunks=split_text(text,1000,120)
    assert chunks[0].start==0 and chunks[-1].end==len(text)
    assert all(c.text==text[c.start:c.end] and len(c.text)<=1000 for c in chunks)
    assert all(a.end-b.start==120 and b.start>a.start for a,b in zip(chunks,chunks[1:]))

def req(text,**kwargs):
    return MatchRequest.model_validate({'documents':[{'id':'d','text':text}],
      'requirements':[{'id':'r','title':'演示','aspects':[{'id':'a','focus':'標記','units':['甲組']},{'id':'b','focus':'其他'}]}],
      'document_mode':'chunked','chunk_chars':1000,'chunk_overlap':100,**kwargs})

class Stub:
    name='test-double'
    max_questions=100
    def predict(self,state,questions):
        return {q:(.95 if '命中' in state and '蒐集面向：標記' in a['instructions'] else .05) for q,a in questions.items()}

def test_chunked_results_and_exact_candidate():
    text='甲'*1100+'命中'+'乙'*1500
    r=match(req(text),Stub())
    doc=r['results'][0]; a,b=doc['decisions']
    assert a['status']=='relevant' and a['units']==['甲組']
    assert a['evidence_candidates']
    for c in a['evidence_candidates']:
        assert c['text']==text[c['char_start']:c['char_end']]
        assert '命中' in c['text']
    assert b['status']=='uncertain' and not b['units']
    assert r['pairs']==2 and r['evaluated_window_pairs']==doc['window_count']*2
    assert r['requests']==doc['window_count']

def test_single_window_negative():
    r=match(req('甲'),Stub())
    assert r['results'][0]['decisions'][0]['status']=='not_relevant'

def test_reject_whole_over_limit():
    with pytest.raises(ValueError): req('甲'*24001,document_mode='whole')

def test_work_budget():
    data=req('甲'*100000).model_dump()
    data['requirements'][0]['aspects']=[{'id':str(i),'focus':'測試'} for i in range(100)]
    with pytest.raises(ValueError): MatchRequest.model_validate(data)

def test_failed_window_never_yields_partial():
    class Broken(Stub):
        def predict(self,state,questions):
            if '乙' in state: raise ValueError('window failed')
            return super().predict(state,questions)
    with pytest.raises(ValueError): match(req('甲'*1100+'乙'*1400),Broken())

def test_overlap_amplification_rejected():
    with pytest.raises(ValueError): req('甲'*1000,chunk_overlap=999)

import json
from pathlib import Path
from dme.core import MatchRequest,compile_questions,match
ROOT=Path(__file__).resolve().parents[1]
def load(name):
    return MatchRequest.model_validate(json.loads((ROOT/'demo'/name).read_text(encoding='utf-8')))
def test_bilingual_fixture_identity():
    zh=load('input.json');en=load('input_en_questions.json')
    assert zh.documents==en.documents
    assert zh.threshold==en.threshold
    a=compile_questions(zh.requirements,zh.question_language)
    b=compile_questions(en.requirements,en.question_language)
    assert [(q,r.id,x.id,x.units) for q,r,x,_ in a]==[(q,r.id,x.id,x.units) for q,r,x,_ in b]
    assert all('Based solely' in q['instructions'] for _,_,_,q in b)
    assert all('僅依原文' in q['instructions'] for _,_,_,q in a)
def test_match_uses_language():
    class Stub:
        name='test-double'
        max_questions=100
        def predict(self,state,questions):
            assert all('Based solely' in q['instructions'] for q in questions.values())
            return dict.fromkeys(questions,.5)
    en=load('input_en_questions.json')
    en.documents=en.documents[:1]
    assert match(en,Stub())['question_language']=='en'

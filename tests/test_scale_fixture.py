import json
from pathlib import Path
from dme.core import MatchRequest
ROOT=Path(__file__).resolve().parents[1]
def test_scale_fixture():
    data=MatchRequest.model_validate(json.loads((ROOT/'demo/scale_input.json').read_text(encoding='utf-8')))
    gold=json.loads((ROOT/'demo/scale_gold.json').read_text(encoding='utf-8'))
    assert len(data.documents)==44
    assert len(data.requirements)==50
    assert sum(len(r.aspects) for r in data.requirements)==100
    assert len(data.documents)*sum(len(r.aspects) for r in data.requirements)==4400
    assert set(gold)=={d.id for d in data.documents}
    pairs={(r.id,a.id) for r in data.requirements for a in r.aspects}
    assert all((r,a) in pairs for rr in gold.values() for r,aa in rr.items() for a in aa)
    assert len({a.focus for r in data.requirements for a in r.aspects})==100
    assert sum(bool(rr) for rr in gold.values())==36

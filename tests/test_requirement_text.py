from pathlib import Path
import pytest
from dme.requirement_text import parse_requirement_text
ROOT=Path(__file__).resolve().parents[1]
def test_long_text_and_offsets():
    raw=(ROOT/'demo/requirements_long.txt').read_text(encoding='utf-8')
    out=parse_requirement_text(raw)
    assert out['requires_review'] is True
    assert len(out['requirements'])==2
    assert out['requirements'][0]['aspects'][0]['units']==['能源組','產業組']
    assert '背景中的產業趨勢' in out['requirements'][0]['background']
    for span in out['source_spans']:
        assert raw[span['char_start']:span['char_end']].startswith('【'+span['section'])
    assert out['source_spans'][-1]['char_end']==len(raw)
@pytest.mark.parametrize('raw',[
    '無標題文字',
    '【要項 X】標題\n【背景】背景',
    '【要項 X】標題\n【面向 A】內容\n【未知】資料',
    '【要項 X】標題\n【分工】甲\n【面向 A】內容',
    '【要項 X】標題\n【面向 A】內容\n【面向 A】重複',
    '【要項 X】標題\n【面向 A】內容\n【範圍】錯誤位置',
    '【要項 X】標題\n【面向 A】內容\n【分工】甲、甲',
])
def test_refuse_ambiguous(raw):
    with pytest.raises(ValueError): parse_requirement_text(raw)
def test_compile_api_auth(monkeypatch):
    from fastapi.testclient import TestClient
    from dme.api import app
    monkeypatch.setenv('DME_API_KEY','test-secret')
    monkeypatch.setenv('DME_BACKEND','kev')
    with TestClient(app) as c:
        body={'text':'【要項 R】標題\n【面向 A】內容'}
        assert c.post('/v1/requirements/compile',json=body).status_code==401
        r=c.post('/v1/requirements/compile',json=body,headers={'Authorization':'Bearer test-secret'})
        assert r.status_code==200 and r.json()['requires_review']
        assert c.post('/v1/requirements/compile',json={'text':'未分段內容'},headers={'Authorization':'Bearer test-secret'}).status_code==422

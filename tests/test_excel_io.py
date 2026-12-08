import json
from pathlib import Path
import pytest
from openpyxl import load_workbook
from dme.core import MatchRequest
from dme.excel_io import workbook_from_request,read_workbook,results_workbook
ROOT=Path(__file__).resolve().parents[1]
def test_roundtrip(tmp_path):
    req=MatchRequest.model_validate(json.loads((ROOT/'demo/input.json').read_text(encoding='utf-8')))
    p=tmp_path/'demo.xlsx'
    wb=workbook_from_request(req);wb.save(p);wb.close()
    actual=read_workbook(p)
    assert actual.documents==req.documents and actual.requirements==req.requirements

def test_formula_import_refused(tmp_path):
    req=MatchRequest.model_validate(json.loads((ROOT/'demo/input.json').read_text(encoding='utf-8')))
    wb=workbook_from_request(req);wb['Documents']['B2']='=1+1'
    p=tmp_path/'bad.xlsx';wb.save(p);wb.close()
    with pytest.raises(ValueError): read_workbook(p)

def test_formula_like_export_is_literal(tmp_path):
    result={'backend':'test-double','results':[{'document_id':'=1+1','decisions':[{'requirement_id':'r','aspect_id':'a','score':.9,'status':'relevant','units':['甲'],'evidence_candidates':[{'char_start':0,'char_end':4,'score':.9,'text':'=2+2'}]}]}]}
    wb=results_workbook(result);p=tmp_path/'result.xlsx';wb.save(p);wb.close()
    got=load_workbook(p,data_only=False)
    try:
        assert got['Decisions']['A2'].data_type=='s' and got['Decisions']['A2'].value=='=1+1'
        assert got['CandidateEvidence']['G2'].data_type=='s' and got['CandidateEvidence']['G2'].value=='=2+2'
    finally: got.close()

def test_orphan_aspect_rejected(tmp_path):
    req=MatchRequest.model_validate(json.loads((ROOT/'demo/input.json').read_text(encoding='utf-8')))
    wb=workbook_from_request(req);wb['Aspects']['A2']='unknown'
    p=tmp_path/'bad.xlsx';wb.save(p);wb.close()
    with pytest.raises(ValueError): read_workbook(p)

def test_cell_overflow_rejected():
    from openpyxl import Workbook
    from dme.excel_io import write_sheet
    with pytest.raises(ValueError): write_sheet(Workbook(),'Overflow',('text',),[('甲'*32768,)])

"""Local Excel import/export CLI; no network or formula evaluation."""
import argparse,json,zipfile
from pathlib import Path
from openpyxl import load_workbook,Workbook
from .core import MatchRequest

COLUMNS={
    'Documents':('id','text'),
    'Requirements':('id','title','background','scope'),
    'Aspects':('requirement_id','id','focus','units'),
}
MAX_ROWS={'Documents':100,'Requirements':100,'Aspects':10000}

def write_sheet(wb,name,headers,rows):
    ws=wb.create_sheet(name)
    ws.append(list(headers))
    for row in rows:
        values=list(row)
        if any(isinstance(v,str) and len(v)>32767 for v in values):
            raise ValueError('Excel cell text exceeds 32767 characters; use JSON instead')
        ws.append(values)
        # Treat every input-derived string as literal text, even leading "=".
        for cell in ws[ws.max_row]:
            if isinstance(cell.value,str): cell.data_type='s'
    ws.freeze_panes='A2'

def workbook_from_request(req):
    if any(r.raw_text is not None for r in req.requirements):
        raise ValueError('raw requirements are not supported by this Excel template; retain original JSON')
    wb=Workbook();wb.remove(wb.active)
    write_sheet(wb,'Documents',COLUMNS['Documents'],((d.id,d.text) for d in req.documents))
    write_sheet(wb,'Requirements',COLUMNS['Requirements'],((r.id,r.title,r.background,r.scope) for r in req.requirements))
    write_sheet(wb,'Aspects',COLUMNS['Aspects'],((r.id,a.id,a.focus,json.dumps(a.units,ensure_ascii=False)) for r in req.requirements for a in r.aspects))
    return wb

def read_sheet(wb,name):
    if name not in wb.sheetnames: raise ValueError('missing sheet '+name)
    ws=wb[name]
    if ws.max_column is not None and ws.max_column>len(COLUMNS[name]): raise ValueError('unexpected columns')
    if ws.max_row is not None and ws.max_row>MAX_ROWS[name]+1: raise ValueError('too many rows')
    # Do not rely solely on worksheet-reported dimensions.
    ws.reset_dimensions()
    rows=ws.iter_rows()
    head=next(rows,())
    if tuple(c.value for c in head)!=COLUMNS[name]: raise ValueError('unexpected headers in '+name)
    for n,row in enumerate(rows,1):
        if n>MAX_ROWS[name]: raise ValueError('too many rows')
        if len(row)>len(COLUMNS[name]): raise ValueError('unexpected columns')
        if any(c.data_type=='f' for c in row): raise ValueError('formulas not accepted')
        vals=[c.value for c in row]+[None]*(len(COLUMNS[name])-len(row))
        if not any(v is not None for v in vals): continue
        if any(v is not None and not isinstance(v,str) for v in vals):
            raise ValueError('all workbook input fields must be text')
        yield dict(zip(COLUMNS[name],(v if v is not None else '' for v in vals)))

def read_workbook(path,question_batch=10,threshold=.8,question_language='zh',document_mode='whole'):
    path=Path(path)
    if path.suffix.lower()!='.xlsx' or path.stat().st_size>5*1024*1024: raise ValueError('xlsx input <= 5 MiB required')
    with zipfile.ZipFile(path) as z:
        entries=z.infolist()
        if len(entries)>1000 or sum(x.file_size for x in entries)>30*1024*1024: raise ValueError('expanded workbook too large')
        if any(x.flag_bits&1 for x in entries): raise ValueError('encrypted workbook not supported')
    wb=load_workbook(path,read_only=True,data_only=False,keep_links=False)
    try:
        if set(wb.sheetnames)!=set(COLUMNS): raise ValueError('expected exactly Documents, Requirements, Aspects sheets')
        docs=list(read_sheet(wb,'Documents'))
        requirements=list(read_sheet(wb,'Requirements'))
        lookup={}
        for r in requirements:
            if r['id'] in lookup: raise ValueError('duplicate requirement ID')
            r['aspects']=[];lookup[r['id']]=r
        for row in read_sheet(wb,'Aspects'):
            rid=row.pop('requirement_id')
            if rid not in lookup: raise ValueError('orphan aspect')
            row['units']=json.loads(row['units']) if row['units'] else []
            lookup[rid]['aspects'].append(row)
        return MatchRequest.model_validate(dict(documents=docs,requirements=requirements,
             question_batch=question_batch,threshold=threshold,question_language=question_language,document_mode=document_mode))
    finally: wb.close()

def results_workbook(result):
    if not isinstance(result,dict) or ('results' not in result and 'matches' not in result):
        raise ValueError('expected results or matches in result payload')
    wb=Workbook();wb.remove(wb.active)
    if 'matches' in result:
        def decisions():
            for m in result['matches']:
                yield (m['document_id'],m['requirement_id'],'overall',m['score'],m['status'],'[]')
        def evidence():
            for m in result['matches']:
                for e in m.get('evidence_candidates',[]):
                    yield (m['document_id'],m['requirement_id'],'overall',e['char_start'],e['char_end'],e['score'],e['text'])
        skip_key='matches'
    else:
        def decisions():
            for d in result['results']:
                for a in d['decisions']:
                    yield (d['document_id'],a['requirement_id'],a['aspect_id'],a['score'],a['status'],json.dumps(a['units'],ensure_ascii=False))
        def evidence():
            for d in result['results']:
                for a in d['decisions']:
                    for e in a.get('evidence_candidates',[]):
                        yield (d['document_id'],a['requirement_id'],a['aspect_id'],e['char_start'],e['char_end'],e['score'],e['text'])
        skip_key='results'
    write_sheet(wb,'Decisions',('document_id','requirement_id','aspect_id','score','status','units'),decisions())
    write_sheet(wb,'CandidateEvidence',('document_id','requirement_id','aspect_id','char_start','char_end','score','text'),evidence())
    write_sheet(wb,'Metadata',('field','value'),((k,json.dumps(v,ensure_ascii=False)) for k,v in result.items() if k!=skip_key))
    return wb

def main():
    parser=argparse.ArgumentParser(description='DME local Excel converter')
    sub=parser.add_subparsers(dest='command',required=True)
    for name in ('template','import','export'):
        p=sub.add_parser(name);p.add_argument('source');p.add_argument('output')
        if name=='import':
            p.add_argument('--batch',type=int,default=10);p.add_argument('--threshold',type=float,default=.8)
            p.add_argument('--language',choices=['zh','en'],default='zh')
    args=parser.parse_args();src=Path(args.source);out=Path(args.output)
    if out.exists(): parser.error('output already exists')
    if args.command=='import':
        req=read_workbook(src,args.batch,args.threshold,args.language)
        out.write_text(req.model_dump_json(indent=2),encoding='utf-8')
    else:
        data=json.loads(src.read_text(encoding='utf-8'))
        wb=workbook_from_request(MatchRequest.model_validate(data)) if args.command=='template' else results_workbook(data)
        try: wb.save(out)
        finally: wb.close()
if __name__=='__main__': main()

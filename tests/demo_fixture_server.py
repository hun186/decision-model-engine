"""Explicit test double used only by hosted browser acceptance."""
from fastapi import FastAPI
app=FastAPI()
@app.get('/health')
def health():return {'status':'test-double'}
@app.post('/v1/systemone')
def decide(req:dict):
    return {'answers':{qid:{'type':'noul','noul':.95 if '能源' in q['instructions'] else .05}
                       for qid,q in req['questions'].items()}}

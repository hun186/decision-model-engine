"""Submit a DME job and poll until terminal; no dependencies except Python."""
import argparse,json,os,time,urllib.request,urllib.error
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',default='dme-stress-40.json');p.add_argument('--out',default='dme-stress-40-result.json');p.add_argument('--url',default='http://127.0.0.1:8000');p.add_argument('--job-id');a=p.parse_args()
    key=os.environ.get('DME_API_KEY')
    if not key:raise SystemExit('Set DME_API_KEY in this terminal first.')
    base=a.url.rstrip('/')
    def call(path,body=None):
        q=urllib.request.Request(base+path,data=body,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},method='POST' if body is not None else 'GET')
        try:
            with urllib.request.urlopen(q,timeout=30) as r:return json.load(r)
        except urllib.error.HTTPError as exc:raise SystemExit(f'HTTP {exc.code}: {exc.read(1000).decode("utf-8",errors="replace")}') from None
    job=a.job_id or call('/v1/jobs',Path(a.input).read_bytes())['job_id']; print('Job ID:',job,flush=True)
    try:
        while True:
            s=call('/v1/jobs/'+job);print(s['status'],s['processed_documents'],'/',s['total_documents'],flush=True)
            if s['status']=='completed':break
            if s['status'] in ('failed','cancelled'):raise SystemExit('Job '+s['status']+'; no complete result available.')
            time.sleep(5)
        result=call('/v1/jobs/'+job+'/result');Path(a.out).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print('Saved:',a.out)
    except KeyboardInterrupt:raise SystemExit('Polling stopped; job may still run. Resume with --job-id '+job) from None
if __name__=='__main__':main()

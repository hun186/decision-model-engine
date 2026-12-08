"""Read-only model identity/readiness check. No document inference."""
import argparse,json,re
import httpx
from .core import configured_backend

SHA=re.compile(r'^[a-f0-9]{40}$')

def check_kev(payload, revision, requested_model):
    if not SHA.fullmatch(revision): raise ValueError('full model revision required')
    cards=[c for c in payload['models'] if c.get('name')==requested_model]
    if len(cards)!=1: raise ValueError('requested Kev API model name unavailable')
    c=cards[0]
    if c.get('run')!='jaredpalmer/kev-9b@'+revision:
        raise ValueError('Kev loaded run differs from pinned Kev-9B')
    if c.get('device')!='cuda' or c.get('backend')!='torch' or str(c.get('dtype')).lower() not in ('bf16','bfloat16','torch.bfloat16'):
        raise ValueError('Kev is not CUDA torch BF16')
    if c.get('truncate_states') is not False:
        raise ValueError('Kev truncation must be disabled')
    return {'provider':'kev','run':c['run'],'device':c['device'],'dtype':c['dtype'],
            'max_state_tokens':c.get('max_state_tokens'),'truncate_states':False}

def check_clef(payload, revision, requested_model):
    if requested_model!='clef-flash': raise ValueError('configured Clef model is unsupported')
    if not SHA.fullmatch(revision): raise ValueError('full model revision required')
    if payload.get('status')!='ready' or payload.get('model')!='clef-flash' or payload.get('precision')!='bf16':
        raise ValueError('Clef not ready at BF16')
    if payload.get('revision')!=revision:
        raise ValueError('Clef loaded revision declaration differs')
    return {'provider':'clef','model':'clef-flash','revision':revision,'precision':'bf16',
            'identity_note':'local snapshot directory declaration, not a signed weight attestation'}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--backend',choices=['kev','clef'],required=True)
    p.add_argument('--revision',required=True)
    args=p.parse_args()
    b=configured_backend(args.backend)
    try:
        if not hasattr(b,'url'):
            raise ValueError('legacy preflight requires a single endpoint')
        base=b.url.removesuffix('/v1/systemone')
        path='/v1/models' if args.backend=='kev' else '/health'
        r=b.client.get(base+path)
        r.raise_for_status()
        result=check_kev(r.json(),args.revision,b.model) if args.backend=='kev' else check_clef(r.json(),args.revision,b.model)
        print(json.dumps({'status':'PASS',**result},ensure_ascii=False))
    except (ValueError,KeyError,httpx.HTTPError) as e:
        print(json.dumps({'status':'BLOCKED','error_type':type(e).__name__}))
        raise SystemExit(2) from None
    finally: b.close()

if __name__=='__main__': main()

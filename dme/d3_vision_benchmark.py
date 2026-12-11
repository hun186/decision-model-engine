"""DME D3 maritime benchmark: one image and all predicates per request."""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import json
import math
import re
import statistics
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from . import maritime_fixtures as fixtures, maritime_dataset, maritime_public
from .benchmark import write_report
from .native_matrix import monitor_factory
from .native_model_contract import validate_d3_endpoint,d3_transport
from .native_output_lock import output_lease
from . import native_resume, vision_resume, vision_statistics
from contextlib import ExitStack

MODEL=re.compile(r"d3(?::(?:latest|(?:2b|4b|9b|27b)(?:-q8_0)?))?\Z",re.I)
MAX_IMAGE=8*1024*1024
MAX_MANIFEST=16*1024*1024
CORE8_SCHEMA="d3-maritime-core8-pilot-v1"
CORE8_QUESTIONS=("vessel_visible","small_vessel","person_in_water","person_distress_cue",
                 "lifesaving_gear","floating_obstacle","rough_or_low_visibility","multi_target_scene")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def endpoint(value,*,trusted_lan_http=False):
    return validate_d3_endpoint(value,trusted_lan_http=trusted_lan_http)

def read_image(root,record):
    path=(root/record["path"]).resolve()
    if not path.is_relative_to(root.resolve()) or path.suffix.lower() not in (".png",".jpg",".jpeg",".webp"):
        raise ValueError("invalid image path")
    with path.open("rb") as f:raw=f.read(MAX_IMAGE+1)
    if len(raw)>MAX_IMAGE or digest(raw)!=record["sha256"]:
        raise ValueError("image too large or checksum mismatch")
    return raw


def load_dataset(path,variants,limit=None):
    path=Path(path)
    if path.is_dir():path=path/"dataset.json"
    with path.open("rb") as f:raw=f.read(MAX_MANIFEST+1)
    if len(raw)>MAX_MANIFEST:raise ValueError("manifest exceeds limit")
    m=json.loads(raw)
    if m.get("schema") not in ("d3-maritime-pilot-v1","d3-maritime-procedural-v2","d3-maritime-reviewed-photo-v1",maritime_public.SCHEMA,CORE8_SCHEMA):
        raise ValueError("unsupported maritime dataset")
    keys=set(CORE8_QUESTIONS if m["schema"]==CORE8_SCHEMA else fixtures.QUESTIONS)
    if set(m["questions"])!=keys or set(m["labels_zh"])!=keys:
        raise ValueError("predicate set mismatch")
    for q in m["questions"].values():
        if (q.get("type")!="noul" or not isinstance(q.get("instructions"),str)
                or set(q.get("criteria",{}))!={"true","false"}
                or any(not isinstance(v,str) or not v or len(v)>1000 for v in [q["instructions"],*q["criteria"].values()])):
            raise ValueError("invalid question contract")
    if not isinstance(m.get("state"),str) or not 1<=len(m["state"])<=2000:
        raise ValueError("invalid state")
    records=[];seen=set();pairs=set()
    if not 1<=len(m["images"])<=6000:raise ValueError("invalid dataset size")
    for record in m["images"]:
        image_id=record["image_id"];scene=record["scene_id"];variant=record["variant"]
        if (not all(isinstance(v,str) and 1<=len(v)<=100 for v in (image_id,scene,variant))
                or image_id in seen or (scene,variant) in pairs
                or set(record["gold"])!=keys
                or (m["schema"]==CORE8_SCHEMA and variant!="base")
                or any(v is not None and (type(v) is not int or v not in (0,1)) for v in record["gold"].values())):
            raise ValueError("invalid/duplicate image metadata")
        seen.add(image_id);pairs.add((scene,variant))
        read_image(path.parent,record)
        if "all" in variants or variant in variants:records.append(record)
    if m["schema"]==maritime_dataset.SCHEMA:
        maritime_dataset.validate_reviewed_manifest(m,path.parent)
    if m["schema"]==maritime_public.SCHEMA:maritime_public.validate(m,path.parent)
    if limit is not None:records=records[:limit]
    if not records:raise ValueError("no selected images")
    return m,records,path.parent,digest(raw)


def request_payload(model,raw,manifest):
    # No label, filename, scenario, gold or scene ID is sent to the model.
    return {"model":model,"state":manifest["state"],"images":[base64.b64encode(raw).decode("ascii")],
            "questions":manifest["questions"]}


def parse_answers(response,keys):
    if response.get("truncated"):
        raise ValueError("backend truncated input")
    answers=response.get("answers")
    if not isinstance(answers,dict) or set(answers)!=set(keys):
        raise ValueError("missing or unexpected answer IDs")
    result={}
    for key in keys:
        row=answers[key]
        score=row.get("noul") if isinstance(row,dict) and row.get("type")=="noul" else None
        result[key]=float(score) if type(score) in (float,int) and 0<=score<=1 and math.isfinite(score) else None
    return result


def _invalid_constant(value):
    raise ValueError("nonfinite JSON value")


def _finite_float(value):
    number=float(value)
    if not math.isfinite(number):
        raise ValueError("overflowing JSON number")
    return number


def ask(client,model,raw,manifest):
    start=time.perf_counter();response=None;error=None
    try:
        # Exactly one request; no split, retry, or text generation fallback.
        res=client.post("/v1/systemone",json=request_payload(model,raw,manifest))
        res.raise_for_status()
        if len(res.content)>32*1024*1024:raise ValueError("response exceeds limit")
        response=json.loads(res.content,parse_constant=_invalid_constant,parse_float=_finite_float)
        scores=parse_answers(response,manifest["questions"])
    except (httpx.HTTPError,ValueError,TypeError,AttributeError) as exc:
        error=type(exc).__name__
        scores=dict.fromkeys(manifest["questions"])
    return scores,{"elapsed_seconds":time.perf_counter()-start,"error":error,"response":response}


def ratio(n,d):return n/d if d else None


def metrics(rows):
    labeled=[r for r in rows if r["gold"] is not None]
    valid=[r for r in labeled if r["score"] is not None]
    tp=sum(r["gold"]==1 and r["prediction"]==1 for r in valid)
    tn=sum(r["gold"]==0 and r["prediction"]==0 for r in valid)
    fp=sum(r["gold"]==0 and r["prediction"]==1 for r in valid)
    fn=sum(r["gold"]==1 and r["prediction"]==0 for r in valid)
    pos=sum(r["gold"]==1 for r in labeled);neg=len(labeled)-pos
    missing_pos=pos-tp-fn
    return {"labeled":len(labeled),"positive":pos,"negative":neg,"unscored":len(rows)-len(labeled),
        "valid_labeled":len(valid),"missing":len(labeled)-len(valid),"coverage":ratio(len(valid),len(labeled)),
        "tp":tp,"tn":tn,"fp":fp,"fn":fn,"missing_positive":missing_pos,"accuracy_all":ratio(tp+tn,len(labeled)),
        "precision_valid":ratio(tp,tp+fp),"recall_all_positives":ratio(tp,pos),
        "specificity_all_negatives":ratio(tn,neg),"f1_valid":ratio(2*tp,2*tp+fp+fn),
        "f1_missing_positive_as_fn":ratio(2*tp,2*tp+fp+fn+missing_pos),
        "brier_valid":ratio(sum((r["score"]-r["gold"])**2 for r in valid),len(valid))}


def quality(rows,questions=fixtures.QUESTIONS):
    per={q:metrics([r for r in rows if r["question"]==q]) for q in questions}
    f1=[m["f1_missing_positive_as_fn"] for m in per.values() if m["positive"] and m["f1_missing_positive_as_fn"] is not None]
    groups=defaultdict(list)
    for r in rows:groups[(r["image_id"],r["repeat"])].append(r)
    exact=sum(bool([r for r in g if r["gold"] is not None]) and
        all(r["score"] is not None and r["prediction"]==r["gold"] for r in g if r["gold"] is not None)
        for g in groups.values())
    return {"overall":metrics(rows),"per_question":per,"macro_f1_missing_positive_as_fn":statistics.mean(f1) if f1 else None,
            "macro_f1_question_count":len(f1),"image_runs":len(groups),"exact_match_rate":ratio(exact,len(groups)),
            "distinct_scene_ids":len({r["scene_id"] for r in rows})}


def tags(client):
    res=client.get("/api/tags");res.raise_for_status()
    rows=res.json()["models"]
    return {m.get("name") or m.get("model"):m for m in rows}


def canonical(model):return model if ":" in model else model+":latest"


def percent(values,q):
    if not values:return None
    values=sorted(values)
    i=(len(values)-1)*q
    low=math.floor(i);high=math.ceil(i)
    return values[low]+(values[high]-values[low])*(i-low)


def export_csv(path,rows):
    if not rows:return
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)


def run_model(client,model,manifest,records,root,out,repeat,threshold,monitor,*,
              reused=None,source_hash=None,expected_digest=None,comparison_sink=None):
    out.mkdir(exist_ok=False)
    reused=reused or {}
    rows=[];latencies=[];successful_latencies=[];requests=0;valid_requests=0
    represented=0;reused_count=0;status="running"
    expected=tags(client)[canonical(model)]
    initial_digest=expected.get("digest")
    if not isinstance(initial_digest,str) or not re.fullmatch(r"(?:sha256:)?[0-9a-fA-F]{64}",initial_digest):
        raise ValueError("missing model digest")
    if expected_digest is not None and initial_digest!=expected_digest:
        raise ValueError("resumed model digest changed")
    start=time.perf_counter()
    planned=len(records)*repeat
    mon=monitor()
    try:
        with mon,(out/"requests.jsonl").open("x",encoding="utf-8") as log:
            for rep in range(1,repeat+1):
                for record in records:
                    raw=read_image(root,record)
                    prior=reused.get((record["image_id"],rep))
                    is_reused=prior is not None
                    if is_reused:
                        scores=prior["scores"]
                        obs={**prior,"resume_reused":True,
                             "resume_origin_summary_sha256":prior.get("resume_origin_summary_sha256",source_hash)}
                    else:
                        scores,obs=ask(client,model,raw,manifest)
                        obs["resume_reused"]=False
                    entry={"image_id":record["image_id"],"repeat":rep,"scores":scores,**obs}
                    # Persist each response immediately; never store the base64 request.
                    log.write(json.dumps(entry,ensure_ascii=False,allow_nan=False)+"\n")
                    log.flush()
                    full=all(v is not None for v in scores.values())
                    represented+=1
                    valid_requests+=full
                    if is_reused:
                        reused_count+=1
                    else:
                        requests+=1
                        latencies.append(obs["elapsed_seconds"])
                        if full:successful_latencies.append(obs["elapsed_seconds"])
                    for q,score in scores.items():
                        rows.append({"model":model,"image_id":record["image_id"],"scene_id":record["scene_id"],
                            "scenario":record.get("scenario",record.get("scene_title_zh","unspecified")),
                            "variant":record["variant"],"repeat":rep,"question":q,"gold":record["gold"][q],
                            "score":score,"prediction":int(score>=threshold) if score is not None else None,
                            "resume_reused":is_reused})
                    if represented==1 or represented%10==0 or represented==planned:
                        remaining=sum((r["image_id"],rr) not in reused for rr in range(1,repeat+1) for r in records)-requests
                        eta=statistics.median(successful_latencies)*remaining if len(successful_latencies)>=3 else None
                        display=f"{eta:.0f}s" if eta is not None else "unknown"
                        print(f"[{model}] {represented}/{planned} images; fresh={requests}; reused={reused_count}; "
                              f"full responses={valid_requests}; model ETA={display}; "
                              f"elapsed={time.perf_counter()-start:.1f}s",flush=True)
        status="completed" if represented==planned and valid_requests==planned else "completed_with_errors"
    except KeyboardInterrupt:
        status="interrupted"
    except (OSError,ValueError,KeyError,TypeError,httpx.HTTPError):
        status="failed"
    wall=time.perf_counter()-start
    final_digest=None
    try:final_digest=tags(client).get(canonical(model),{}).get("digest")
    except (httpx.HTTPError,ValueError,KeyError,TypeError):pass
    identity_ok=final_digest==initial_digest
    if not identity_ok and status=="completed":status="identity_unverified"
    export_csv(out/"decisions.csv",rows)
    by_variant={v:quality([r for r in rows if r["variant"]==v],manifest["questions"]) for v in sorted({r["variant"] for r in rows})}
    by_scenario={s:quality([r for r in rows if r["scenario"]==s],manifest["questions"]) for s in sorted({r["scenario"] for r in rows})}
    result={"model":model,"status":status,"initial_model_metadata":expected,"final_digest":final_digest,
        "identity_verified":identity_ok,"planned_image_requests":planned,"attempted_image_requests":requests,
        "represented_image_requests":represented,"reused_image_requests":reused_count,
        "requests_sha256":vision_resume.file_digest(out/"requests.jsonl") if (out/"requests.jsonl").is_file() else None,
        "complete_image_responses":valid_requests,"planned_decisions":planned*len(manifest["questions"]),
        "returned_valid_decisions":sum(r["score"] is not None for r in rows),
        "fresh_valid_decisions":sum(r["score"] is not None and not r["resume_reused"] for r in rows),"wall_seconds":wall,
        "latency_p50_ms":1000*percent(latencies,.5) if latencies else None,
        "latency_p95_ms":1000*percent(latencies,.95) if latencies else None,
        "valid_decisions_per_wall_second":ratio(sum(r["score"] is not None and not r["resume_reused"] for r in rows),wall),
        "quality":quality(rows,manifest["questions"]),"by_variant":by_variant,"by_scenario":by_scenario,"gpu":mon.report(),
        "quality_scope":"represented image runs including explicitly reused results; missing responses count as errors",
        "timing_scope":"fresh requests only; wall includes reuse and local overhead; not an uninterrupted benchmark" if reused_count else
                       "fresh requests only; first request may include cold load"}
    result["statistical_diagnostics"]=vision_statistics.describe(rows,manifest["questions"],threshold)
    if manifest["schema"]==maritime_public.SCHEMA:
        maritime_public.restrict_metrics(result)
        result["quality_scope"]="positive-only annotated recall; no verified negatives or calibration"
    write_report(out/"result.json",result)
    if comparison_sink is not None and status=="completed" and identity_ok and manifest["schema"]!=maritime_public.SCHEMA:
        comparison_sink[model]=vision_statistics.scene_scores(rows)
    return result


def main(argv=None):
    with ExitStack() as resources:
        return _main(argv,resources)


def _main(argv,resources):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",action="append",help="local installed D3 tag, repeat to compare sequentially; default d3:2b-q8_0")
    p.add_argument("--url","--endpoint",default="http://127.0.0.1:11434")
    p.add_argument("--trusted-lan-http",action="store_true")
    p.add_argument("--confirm-lan-dataset",action="store_true",help="confirm supplied dataset is non-sensitive fictional imagery authorized for cleartext LAN transfer")
    p.add_argument("--dataset",type=Path,help="existing pilot or procedural manifest/directory; default generate")
    p.add_argument("--per-scenario",type=int,default=1,help="20 strata x N illustrations, default 20 for smoke only")
    p.add_argument("--procedural-smoke",action="store_true",help="explicit opt-in to illustration inference, not a quality benchmark")
    p.add_argument("--seed",type=int,default=20261210)
    p.add_argument("--variant",choices=("base","lowres","haze","all"),default="base")
    p.add_argument("--limit",type=int,help="smoke test only: first N selected images")
    p.add_argument("--repeat",type=int,default=1)
    p.add_argument("--threshold",type=float,default=.5)
    p.add_argument("--timeout",type=float,default=300)
    p.add_argument("--no-gpu-monitor",action="store_true",help="legacy alias for --gpu-monitor none")
    p.add_argument("--gpu-monitor",choices=("none","local","ssh"))
    p.add_argument("--gpu-ssh-target")
    p.add_argument("--gpu-interval",type=float,default=2.0)
    p.add_argument("--dataset-only",action="store_true")
    p.add_argument("--resume-from",type=Path,help="compatible terminal benchmark output; copy full image requests")
    p.add_argument("--confirm-resume-stopped",action="store_true",help="confirm old process and remote requests have stopped")
    p.add_argument("--out",type=Path,default=None,help="new output directory; default timestamped benchmark/d3-vision-*")
    a=p.parse_args(argv)
    models=list(dict.fromkeys(canonical(m) for m in (a.model or ["d3:2b-q8_0"])))
    if (len(models)>8 or not all(MODEL.fullmatch(m) for m in models) or not 1<=a.repeat<=5
            or not 0<a.threshold<1 or not 1<=a.timeout<=1800 or not 1<=a.per_scenario<=100
            or (a.limit is not None and not 1<=a.limit<=6000)):
        p.error("invalid model or benchmark limits")
    if a.dataset_only and (a.dataset is not None or a.resume_from is not None):
        p.error("--dataset-only generates a new dataset")
    if (a.resume_from is not None)!=a.confirm_resume_stopped:
        p.error("--resume-from requires --confirm-resume-stopped, and vice versa")
    if a.resume_from is not None and a.dataset is None:
        a.dataset=a.resume_from/"dataset"
        if not (a.dataset/"dataset.json").is_file():
            p.error("resume requires the original --dataset path for an external or previously resumed dataset")
    if a.dataset is None and not (a.procedural_smoke or a.dataset_only):
        p.error("provide a photo --dataset; illustrations require explicit --procedural-smoke")
    if a.dataset is None and a.variant not in ("base","all"):
        p.error("generated dataset contains base illustrations only; use --dataset for pilot variants")
    try:
        url=endpoint(a.url,trusted_lan_http=a.trusted_lan_http)
        transport=d3_transport(url)
        remote=transport=="trusted_lan_http"
        if a.confirm_lan_dataset and (not remote or a.dataset is None):
            raise ValueError("--confirm-lan-dataset requires a remote endpoint and supplied dataset")
        if remote and a.dataset is not None and not a.confirm_lan_dataset:
            raise ValueError("external image datasets over cleartext LAN require --confirm-lan-dataset")
        if a.no_gpu_monitor and a.gpu_monitor not in (None,"none"):
            raise ValueError("--no-gpu-monitor conflicts with --gpu-monitor")
        mode="none" if a.no_gpu_monitor else (a.gpu_monitor or ("none" if remote else "local"))
        if remote and mode=="local":
            raise ValueError("remote endpoint cannot use local GPU monitoring")
        if not 1<=a.gpu_interval<=60:
            raise ValueError("GPU interval must be 1..60 seconds")
        monitor=monitor_factory(mode,target=a.gpu_ssh_target,interval=a.gpu_interval)
    except ValueError as exc:p.error(str(exc))
    out=a.out or Path("benchmark")/datetime.now().strftime("d3-vision-%Y%m%d-%H%M%S-%f")
    try:
        if a.dataset is not None:
            manifest,records,root,checksum=load_dataset(a.dataset,{a.variant},a.limit)
            if remote and manifest["schema"]==maritime_public.SCHEMA:
                p.error("public real-photo schema is not admitted to cleartext LAN; run on inference host")
            if manifest["schema"]=="d3-maritime-procedural-v2" and not a.procedural_smoke:
                p.error("illustration dataset requires explicit --procedural-smoke")
        out.mkdir(parents=True,exist_ok=False)
        resources.enter_context(output_lease(out,create=True))
        if a.dataset is None:
            path=fixtures.generate(out/"dataset",per_scenario=a.per_scenario,seed=a.seed)
            manifest,records,root,checksum=load_dataset(path,{a.variant},a.limit)
    except (OSError,ValueError,KeyError,TypeError,ImportError) as exc:
        p.error(f"dataset/output setup failed ({type(exc).__name__}); install .[vision] for generation, check paths/manifest")
    print(f"Dataset: {len(records)} images, {len({r['scene_id'] for r in records})} source scene IDs, "
          f"{len(manifest['questions'])} questions per request; output {out}",flush=True)
    if a.dataset_only:return 0
    plan={"dataset_sha256":checksum,"image_ids":[r["image_id"] for r in records],"models":models,
          "variant":a.variant,"repeat":a.repeat,"threshold":a.threshold,"timeout":a.timeout,
          # Consent is checked afresh above, not a property of dataset identity.
          # Generated fixtures become supplied files when resuming a saved run.
          "endpoint_transport":transport,
          "gpu_monitor":{"mode":mode,"interval":a.gpu_interval,
                         "ssh_target_sha256":digest(a.gpu_ssh_target.encode()) if a.gpu_ssh_target else None}}
    signature=native_resume.signature(plan,url,Path(fixtures.__file__))
    reused={};identities={};source_hash=None
    if a.resume_from is not None:
        try:
            reused,identities,source_hash=vision_resume.load(a.resume_from,signature,models,records,a.repeat,
                                                            manifest["questions"],parse_answers)
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            p.error("resume source active, corrupt or incompatible; use same code, dataset and execution settings")
    report={"schema":"dme-d3-vision-result-v2","dataset_schema":manifest["schema"],"dataset_sha256":checksum,
        "resume_protocol":"d3-terminal-v1","resume_signature":signature,
        "resume_source_summary_sha256":source_hash,"resume_selected_image_requests":sum(map(len,reused.values())),
        "dataset_source":manifest["source"],"image_count":len(records),"scene_count":len({r["scene_id"] for r in records}),
        "questions_per_request":len(manifest["questions"]),"variant":a.variant,"repeat":a.repeat,
        "threshold":a.threshold,"models":models,"configs":[],"run_status":"running",
        "endpoint_transport":transport,"lan_dataset_confirmed":a.confirm_lan_dataset,
        "gpu_monitor":{"mode":mode,"interval_seconds":a.gpu_interval if mode!="none" else None,
                       "host_association":"operator_asserted_not_verified" if mode!="none" else "none"},
        "limitations":["synthetic results only; template-related images are not independent real-world samples",
            "pilot derived variants correlated; compare base separately","no automatic emergency or operational decisions",
            "first request includes possible cold load; fixed order, other workloads uncontrolled",
            "GPU samples are optional whole-device observations on operator-asserted inference host; not process-specific or verified load-balancer attribution",
            "scores are model outputs, not calibrated real-world probabilities"]}
    if manifest["schema"]==maritime_public.SCHEMA:
        report["limitations"]=maritime_public.LIMITATIONS+report["limitations"][2:]
        report["evaluation_scope"]="positive_only_public_photo_recall"
    elif manifest["schema"]=="d3-maritime-procedural-v2":
        report["evaluation_scope"]="procedural_smoke_only"
    else:
        report["evaluation_scope"]="synthetic_photo_exploratory"
        if manifest["schema"]==CORE8_SCHEMA:
            report["limitations"].append("core8 provisional pilot labels; not independent human annotation or natural-scene validation")
    write_report(out/"summary.json",report)
    comparison_observations={}
    try:
        with httpx.Client(base_url=url,timeout=a.timeout,trust_env=False,follow_redirects=False) as client:
            installed=tags(client)
            if any(canonical(m) not in installed for m in models):
                raise ValueError("requested local model not installed; use ollama pull")
            if any(installed[model].get("digest")!=value for model,value in identities.items()):
                raise ValueError("resumed model digest changed")
            version=client.get("/api/version");version.raise_for_status()
            report["server_version"]=version.json()
            for model in models:
                result=run_model(client,model,manifest,records,root,out/model.replace(":","_"),a.repeat,a.threshold,
                    monitor,
                    reused=reused.get(model),source_hash=source_hash,expected_digest=identities.get(model),
                    comparison_sink=comparison_observations)
                report["configs"].append(result)
                write_report(out/"summary.json",report)
                if result["status"]=="interrupted":
                    report["run_status"]="interrupted";break
            else:
                report["run_status"]="completed" if all(c["status"]=="completed" for c in report["configs"]) else "completed_with_errors"
    except KeyboardInterrupt:
        report["run_status"]="interrupted"
    except (httpx.HTTPError,OSError,ValueError,KeyError,TypeError) as exc:
        report["run_status"]="failed";report["error_type"]=type(exc).__name__
        print(f"Benchmark setup/identity failed: {type(exc).__name__}; check selected Ollama endpoint and installed model tags",flush=True)
    summary=[];per=[]
    for c in report["configs"]:
        summary.append({"model":c["model"],"status":c["status"],"identity_verified":c["identity_verified"],
            "planned_image_requests":c["planned_image_requests"],"attempted_image_requests":c["attempted_image_requests"],
            "represented_image_requests":c["represented_image_requests"],"reused_image_requests":c["reused_image_requests"],
            "complete_image_responses":c["complete_image_responses"],"latency_p50_ms":c["latency_p50_ms"],
            "latency_p95_ms":c["latency_p95_ms"],"valid_decisions_per_wall_second":c["valid_decisions_per_wall_second"],
            "macro_f1_missing_positive_as_fn":c["quality"]["macro_f1_missing_positive_as_fn"],**c["quality"]["overall"]})
        for v,q in [("all",c["quality"]),*c["by_variant"].items()]:
            for key,values in q["per_question"].items():
                per.append({"model":c["model"],"status":c["status"],"variant":v,"question":key,**values})
    export_csv(out/"summary.csv",summary);export_csv(out/"per_question.csv",per)
    comparison=({"status":"not_applicable_positive_only","pairs":[],
                 "scope":"no paired accuracy inference without verified negatives"}
                if manifest["schema"]==maritime_public.SCHEMA else
                vision_statistics.compare(models,comparison_observations))
    write_report(out/"paired_comparison.json",comparison)
    report["paired_comparison_file"]="paired_comparison.json"
    write_report(out/"summary.json",report)
    return 0 if report["run_status"]=="completed" else 130 if report["run_status"]=="interrupted" else 2


if __name__=="__main__":raise SystemExit(main())

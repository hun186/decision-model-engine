"""Operator-only native System One matrix; no training, pulls or deployment."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
import subprocess
import threading
import time
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

import httpx

from .benchmark import write_report, flatten
from .chunks import split_text
from .core import MatchRequest, SystemOneBackend, compile_questions, match
from .evidence_probe import build_probe, validate_answers
from .ollama_capabilities import inspect_endpoint
from .stress_scale import fixture as scale_fixture, request_shards, run_sharded
from .evidence_probe import source_passages
from .benchmark_connection import benchmark_endpoint, gpu_command, LOOPBACK_HOSTS
from .benchmark_config import DEFAULT_CONFIG, load_config, apply_config, parse_model
from .native_model_contract import QUESTION_CAPS, validate_d3_endpoint
from . import native_resume, native_eta
from .native_worker_status import WorkerStatus, phase
from .native_output_lock import output_lease
from contextlib import ExitStack

FIXTURE=Path(__file__).resolve().parents[1]/"data"/"DME_PoC_and_Stress40"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def fingerprint(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def fixed_probe(req):
    """100 distinct typed questions, one unchanged numbered source state."""
    doc=req.documents[0]
    text=split_text(doc.text,req.chunk_chars,req.chunk_overlap)[0].text if req.document_mode=="chunked" else doc.text
    state=None
    bank={}
    for qid,_,_,q in compile_questions(req.requirements,req.question_language):
        probe=build_probe(text,q["instructions"],mode="mixed",state_format="object")
        if state is None:
            state=probe.state
        if probe.state!=state:
            raise ValueError("inconsistent probe state")
        for key,value in probe.questions.items():
            bank[qid+"_"+key]=value
            if len(bank)==100:
                return state,bank
    raise ValueError("fixture needs at least 100 distinct questions in one window")


def gpu_sample(command=None):
    """Host-wide sampled GPU use; not a process-specific allocation."""
    p=subprocess.run(command if command is not None else gpu_command("local"),
                     capture_output=True,text=True,timeout=8,check=True,stdin=subprocess.DEVNULL)
    result={}
    for row in csv.reader(p.stdout.splitlines(),skipinitialspace=True):
        if len(row)!=6:
            raise ValueError("invalid GPU sample")
        uuid,name,total,used,free,util=row
        result[uuid]={"name":name,"total_mib":int(total),"used_mib":int(used),"free_mib":int(free),
                      "utilization_percent":int(util) if util.strip().isdigit() else None}
    if not result:
        raise ValueError("no GPU sample")
    return result


class GpuMonitor:
    def __init__(self,interval=1.0,reader=gpu_sample,*,mode="local"):
        self.mode=mode
        self.interval=interval
        self.reader=reader
        self.stop=threading.Event()
        self.rows={}
        self.samples=0
        self.errors=0

    def sample(self):
        try:
            data=self.reader()
            for key,v in data.items():
                row=self.rows.setdefault(key,{"name":v["name"],"total_mib":v["total_mib"],
                    "first_used_mib":v["used_mib"],"first_free_mib":v["free_mib"],
                    "peak_sampled_used_mib":v["used_mib"],"min_sampled_free_mib":v["free_mib"],
                    "peak_sampled_utilization_percent":None})
                row["peak_sampled_used_mib"]=max(row["peak_sampled_used_mib"],v["used_mib"])
                row["min_sampled_free_mib"]=min(row["min_sampled_free_mib"],v["free_mib"])
                row["last_used_mib"]=v["used_mib"]
                row["last_free_mib"]=v["free_mib"]
                if v["utilization_percent"] is not None:
                    row["peak_sampled_utilization_percent"]=max(row["peak_sampled_utilization_percent"] or 0,v["utilization_percent"])
            self.samples+=1
        except Exception:
            self.errors+=1

    def loop(self):
        while not self.stop.wait(self.interval):
            self.sample()

    def __enter__(self):
        self.sample()
        self.thread=threading.Thread(target=self.loop,daemon=True)
        self.thread.start()
        return self

    def __exit__(self,*args):
        self.stop.set()
        self.thread.join()
        self.sample()

    def report(self):
        return {"scope":"inference_host_operator_asserted_all_visible_gpus_not_process_specific",
                "monitor_mode":self.mode,"host_association":"operator_asserted_not_verified",
                "interval_seconds":self.interval,
                "samples":self.samples,"sample_errors":self.errors,"gpus":self.rows,
                "status":"observed" if self.samples else "unavailable"}


class DisabledGpuMonitor:
    def __enter__(self):
        return self

    def __exit__(self,*args):
        pass

    def report(self):
        return {"scope":"none","monitor_mode":"none","status":"disabled","samples":0,"sample_errors":0,"gpus":{}}


def monitor_factory(mode,*,target=None,interval=2.0):
    command=gpu_command(mode,target)
    if command is None:
        return DisabledGpuMonitor
    return lambda:GpuMonitor(interval=interval,reader=lambda:gpu_sample(command),mode=mode)


class ObservedBackend:
    """Count actual attempted/validated native calls, without modifying dispatch."""
    def __init__(self,backend):
        self.backend=backend
        self.calls=[]

    def __getattr__(self,name):
        return getattr(self.backend,name)

    def _call(self,method,state,questions):
        started=time.perf_counter()
        row={"kind":method,"questions":len(questions),"status":"failed"}
        phase("native_request",request_questions=len(questions))
        try:
            out=getattr(self.backend,method)(state,questions)
            row["status"]="completed"
            phase("native_returned",request_questions=None)
            return out
        finally:
            row["elapsed_seconds"]=time.perf_counter()-started
            self.calls.append(row)
            if row["status"]!="completed":
                phase("native_failed",request_questions=None)

    def predict(self,state,questions):
        return self._call("predict",state,questions)

    def predict_typed(self,state,questions):
        return self._call("predict_typed",state,questions)


def call_stats(calls,seconds):
    completed=[c for c in calls if c["status"]=="completed"]
    latencies=sorted(c["elapsed_seconds"] for c in completed)
    return {"attempted_calls":len(calls),"validated_calls":len(completed),
            "actual_batch_histogram":dict(sorted(Counter(c["questions"] for c in calls).items())),
            "max_actual_batch":max((c["questions"] for c in calls),default=0),
            "attempted_questions":sum(c["questions"] for c in calls),
            "validated_questions":sum(c["questions"] for c in completed),
            "validated_questions_per_second":sum(c["questions"] for c in completed)/max(seconds,1e-9),
            "call_p50_seconds":statistics.median(latencies) if latencies else None,
            "call_p95_seconds":latencies[math.ceil(.95*len(latencies))-1] if latencies else None}


def probe_run(backend,state,bank,batch):
    answers={}
    keys=list(bank)
    for i in range(0,len(keys),batch):
        part={k:bank[k] for k in keys[i:i+batch]}
        answers.update(validate_answers(part,backend.predict_typed(state,part)))
    return answers


def parity(reference,answers,threshold):
    if reference is None:
        return None
    if set(reference)!=set(answers):
        raise ValueError("parity key mismatch")
    deltas=[]
    agree=[]
    for k,a in answers.items():
        ref=reference[k]
        if a["type"]=="noul":
            deltas.append(abs(a["noul"]-ref["noul"]))
            agree.append((a["noul"]>=threshold)==(ref["noul"]>=threshold))
        else:
            deltas.extend(abs(a["probabilities"][p]-ref["probabilities"][p]) for p in a["probabilities"])
            agree.append(a["choice"]==ref["choice"])
    return {"decision_agreement":sum(agree)/len(agree),"max_abs_score_delta":max(deltas),
            "mean_abs_score_delta":statistics.mean(deltas)}


def evaluate_stress(data,gold,result):
    # Reuse the existing gold evaluator rather than introducing a second metric definition.
    import importlib.util
    spec=importlib.util.spec_from_file_location("dme_matrix_stress_eval",FIXTURE/"evaluate_stress.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.evaluate(data,gold,result)


def validate_fixture(data,gold):
    shards=request_shards(data)
    req=shards[0]
    requirements=[r for shard in shards for r in shard.requirements]
    if len(req.documents)!=1 or any(len(r.aspects)!=1 or r.aspects[0].id!="overall" for r in requirements):
        raise ValueError("stress evaluator requires one document and overall aspects")
    doc=req.documents[0]
    if gold["document_id"]!=doc.id or hashlib.sha256(doc.text.encode()).hexdigest()!=gold["sha256"] or set(gold["labels"])!={r.id for r in requirements}:
        raise ValueError("input/gold mismatch")
    for spans in gold["labels"].values():
        for c in spans:
            a,b=c["char_start"],c["char_end"]
            if type(a) is not int or type(b) is not int or not 0<=a<b<=len(doc.text) or c["text"]!=doc.text[a:b]:
                raise ValueError("invalid gold span")
    if req.batch_payload_budget_bytes is not None or req.recovery_question_budget:
        raise ValueError("matrix requires original fixed native path without recovery or envelope")
    return req


def run_model(data,gold,backend,*,batches,quality_batches,repeat,quality_repeat,
              quality_mode="shadow_audit",quality_modes=None,monitor=DisabledGpuMonitor,inspect=inspect_endpoint,
              save=lambda row:None,stop_event=None,resume_identity=None):
    def stopping():
        return stop_event is not None and stop_event.is_set()
    if stopping():
        return
    req=validate_fixture(data,gold)
    state,bank=fixed_probe(req)
    if stopping():
        return
    phase("model_preflight")
    meta=inspect(backend)
    if stopping():
        return
    identity=meta["digest"]
    if resume_identity is not None and native_resume.identity(meta,backend.model)!=resume_identity:
        raise ValueError("resumed model identity changed")
    # Explicit warmup, no gold. It is not part of measured cases.
    phase("warmup")
    warm_start=time.perf_counter()
    backend.predict_typed(state,{next(iter(bank)):next(iter(bank.values()))})
    warm_elapsed=time.perf_counter()-warm_start
    if stopping():
        return
    phase("metadata_after_warmup")
    loaded=inspect(backend)
    if loaded["digest"]!=identity:
        raise ValueError("model identity changed during warmup")
    reference=None
    quality_ref=None
    stress_refs={}
    modes=quality_modes if quality_modes is not None else [quality_mode]
    if not modes or len(modes)!=len(set(modes)) or any(m not in ("off","shadow_audit","shadow_shared","shadow_shared_grouped") for m in modes):
        raise ValueError("invalid quality modes")
    for suite,values,reps,mode in [("probe",batches,repeat,None)]+[
            ("stress",quality_batches,quality_repeat,m) for m in modes]:
        for rep in range(1,reps+1):
            # Keep first run batch 1 for parity; reverse subsequent order to expose drift.
            order=list(values) if rep%2 else list(reversed(values))
            for batch in order:
                if stopping():
                    return
                phase("case_preflight",quality_mode=mode,repeat=rep,request_questions=None)
                row={"suite":suite,"requested_model":backend.model,"backend":backend.name,
                     "batch":batch,"repeat":rep,"model_metadata":loaded,"warmup_seconds":warm_elapsed,
                     "quality_mode":mode,
                     "status":"unsupported_batch" if batch>backend.max_questions else "running"}
                if row["status"]=="unsupported_batch":
                    phase("checkpoint")
                    save(row)
                    continue
                ob=ObservedBackend(backend)
                mon=monitor()
                elapsed=0
                started=time.perf_counter()
                try:
                    before=inspect(backend)
                    if before["digest"]!=identity:
                        raise ValueError("model identity changed before case")
                    with mon:
                        started=time.perf_counter()
                        try:
                            phase("case_inference")
                            if suite=="probe":
                                answer=probe_run(ob,state,bank,batch)
                            else:
                                result=run_sharded({**data,"question_batch":batch,
                                    "evidence_mode":mode,"collect_model_usage":True},ob)
                        finally:
                            elapsed=time.perf_counter()-started
                    phase("case_validation")
                    after=inspect(backend)
                    if after["digest"]!=identity:
                        raise ValueError("model identity changed after case")
                    row["metadata_before"]=before
                    row["metadata_after"]=after
                    if suite=="probe":
                        if reference is None and batch==1:
                            reference=answer
                        row.update(quality_parity=parity(reference,answer,req.threshold),answers=answer)
                    else:
                        metrics=evaluate_stress(data,gold,result)
                        rows=flatten(result)
                        incomplete=bool(result.get("evidence_failed_pairs",0) or result.get("evidence_incomplete_pairs",0))
                        if quality_ref is None and not incomplete:
                            quality_ref=rows
                        row.update(metrics=metrics,quality_reference_agreement=(
                            sum(v["status"]==quality_ref[k]["status"] for k,v in rows.items())/len(rows) if quality_ref is not None else None),
                            quality_reference_max_abs_score_delta=(
                            max(abs(v["score"]-quality_ref[k]["score"]) for k,v in rows.items()) if quality_ref is not None else None),
                            result=result)
                        # Compare exact evidence spans, not only aggregate F1. Original/shared
                        # modes have the same intended audit scope; grouped mode is distinct.
                        current={k:(v["status"],v["score"],frozenset(
                            (c["char_start"],c["char_end"]) for c in v.get("passage_evidence",{}).get("evidence_candidates",[])))
                            for k,v in rows.items()}
                        if not incomplete and mode=="shadow_audit":
                            stress_refs[rep,batch]=current
                        prior=stress_refs.get((rep,batch))
                        if not incomplete and prior is not None and mode in ("shadow_shared","shadow_shared_grouped"):
                            row["original_audit_comparison"]={
                                "verdict_agreement":sum(current[k][0]==prior[k][0] for k in current)/len(current),
                                "max_abs_score_delta":max(abs(current[k][1]-prior[k][1]) for k in current),
                                "exact_evidence_set_agreement":sum(current[k][2]==prior[k][2] for k in current)/len(current)}
                    incomplete=suite=="stress" and (result.get("evidence_failed_pairs",0) or result.get("evidence_incomplete_pairs",0))
                    row["status"]="incomplete" if incomplete else "completed"
                except Exception as exc:
                    row.update(status="failed",error_type=type(exc).__name__,
                               http_status=exc.response.status_code if isinstance(exc,httpx.HTTPStatusError) else None)
                row.update(elapsed_seconds=elapsed if elapsed else time.perf_counter()-started,
                           gpu=mon.report(),call_metrics=ob.calls)
                row["cost"]=call_stats(ob.calls,row["elapsed_seconds"])
                phase("checkpoint")
                save(row)


def matrix_backend(url,*,provider,model,benchmark_trusted_lan_http=False):
    extra={"benchmark_d3":True} if provider=="d3" else {}
    return SystemOneBackend(url,provider=provider,model=model,
                            benchmark_trusted_lan_http=benchmark_trusted_lan_http,**extra)


def discover(url):
    with httpx.Client(timeout=10,trust_env=False,follow_redirects=False) as client:
        res=client.get(url.rstrip("/")+"/api/tags")
        res.raise_for_status()
        names=[x.get("name") or x.get("model") for x in res.json()["models"]]
    found=[]
    for name in names:
        if isinstance(name,str):
            leaf=name.rsplit("/",1)[-1].lower()
            if leaf.startswith(("kev:","kev-")):
                found.append(("kev",name))
            elif leaf.startswith(("clef:","clef-")):
                found.append(("clef",name))
    return sorted(set(found))


def batches_arg(value):
    try:
        rows=[int(x) for x in value.split(",")]
    except ValueError:
        raise argparse.ArgumentTypeError("comma-separated integers required")
    if not rows or len(set(rows))!=len(rows) or any(not 1<=x<=100 for x in rows):
        raise argparse.ArgumentTypeError("unique batch sizes 1..100 required")
    return rows


def summary_csv(path,rows):
    base_fields=["dataset","requirement_count","suite","requested_model","backend","batch","repeat","status","elapsed_seconds","quality_mode"]
    fields=base_fields+[
            "actual_max_batch","calls","questions_per_second","classification_f1","evidence_f1",
            "evidence_recall","evidence_precision","full_span_recall","parity","max_score_delta",
            "original_audit_evidence_agreement","gpu_monitor_mode","gpu_monitor_status",
            "ollama_loaded_vram_bytes","sampled_min_free_mib"]
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields)
        w.writeheader()
        for r in rows:
            c=r.get("cost",{});m=r.get("metrics",{});e=m.get("evidence",{});p=r.get("quality_parity") or {}
            g=r.get("gpu",{}).get("gpus",{})
            w.writerow({**{k:r.get(k) for k in base_fields},"actual_max_batch":c.get("max_actual_batch"),
                "calls":c.get("attempted_calls"),"questions_per_second":c.get("validated_questions_per_second"),
                "classification_f1":m.get("classification",{}).get("f1"),"evidence_f1":e.get("character_f1"),
                "evidence_recall":e.get("character_recall"),"evidence_precision":e.get("character_precision"),
                "full_span_recall":e.get("span_recall_full"),
                "parity":p.get("decision_agreement"),"max_score_delta":p.get("max_abs_score_delta"),
                "original_audit_evidence_agreement":r.get("original_audit_comparison",{}).get("exact_evidence_set_agreement"),
                "gpu_monitor_mode":r.get("gpu",{}).get("monitor_mode"),
                "gpu_monitor_status":r.get("gpu",{}).get("status"),
                "ollama_loaded_vram_bytes":r.get("metadata_after",{}).get("loaded_vram_bytes"),
                "sampled_min_free_mib":min((v["min_sampled_free_mib"] for v in g.values()),default=None)})


class PersistenceError(RuntimeError):
    """A case checkpoint failed; stop dispatch rather than treat it as inference failure."""


def run_parallel_lanes(run_lane,provider,model,datasets,quality,workers,stop_event,*,skip_lane=None,on_tick=None):
    """Bound outstanding lanes; refill after a completed lane returns from persistence."""
    executor=ThreadPoolExecutor(max_workers=workers)
    pending=iter((dataset,batch) for dataset in datasets for batch in quality
                 if skip_lane is None or not skip_lane(dataset,batch))
    active=set()
    exhausted=False
    claimed=acknowledged=peak=0
    try:
        while True:
            # Observe every already-completed lane before issuing more work.
            for future in tuple(active):
                if future.done():
                    future.result()
                    active.remove(future)
                    acknowledged+=1
            while not exhausted and not stop_event.is_set() and len(active)<workers:
                # Recheck failures that arrived during completion processing.
                if any(f.done() for f in active):
                    break
                item=next(pending,None)
                if item is None:
                    exhausted=True
                    break
                dataset,batch=item
                active.add(executor.submit(run_lane,provider,model,[dataset],[batch]))
                claimed+=1
                peak=max(peak,len(active))
            if on_tick is not None:
                on_tick()
            if not active:
                break
            wait(active,return_when=FIRST_COMPLETED,timeout=5.0 if on_tick is not None else None)
        return {"claimed_lanes":claimed,"acknowledged_lanes":acknowledged,
                "peak_outstanding_lanes":peak}
    except BaseException:
        stop_event.set()
        for future in active:
            future.cancel()
        raise
    finally:
        executor.shutdown(wait=True,cancel_futures=stop_event.is_set())

def main():
    with ExitStack() as resources:
        _main(resources)


def _main(resources):
    p=argparse.ArgumentParser(description=__doc__)
    settings=p.add_mutually_exclusive_group()
    settings.add_argument("--config",type=Path,help="local benchmark JSON; default config/private/benchmark.json if present")
    settings.add_argument("--no-config",action="store_true",help="ignore local benchmark configuration")
    p.add_argument("--model",type=parse_model,action="append",default=None)
    p.add_argument("--discover",action="store_true",default=None,help="select installed tags starting with kev or clef")
    p.add_argument("--url","--endpoint",dest="url",default=None,
                   help="Ollama URL or IPv4[:port], default port 11434")
    p.add_argument("--trusted-lan-http",action=argparse.BooleanOptionalAction,default=None,
                   help="explicitly permit unencrypted private IPv4 synthetic benchmark traffic")
    p.add_argument("--gpu-monitor",choices=("none","local","ssh"),default=None,
                   help="none by default; local only on inference host; ssh uses a configured key/alias")
    p.add_argument("--gpu-ssh-target",help="SSH config alias or user@host for the inference host")
    p.add_argument("--gpu-interval",type=float,default=None,help="sample delay in seconds (1..60)")
    p.add_argument("--input",type=Path)
    p.add_argument("--gold",type=Path)
    p.add_argument("--datasets",help="comma-separated subset of 40,100,200; default 40")
    p.add_argument("--batches",type=batches_arg)
    p.add_argument("--quality-batches",type=batches_arg)
    p.add_argument("--repeat",type=int)
    p.add_argument("--quality-repeat",type=int)
    p.add_argument("--case-workers",type=int,choices=(1,2),help="quality-only: parallel independent dataset/batch lanes for the same model; opt-in")
    suites=p.add_mutually_exclusive_group()
    suites.add_argument("--probe-only",action="store_true")
    suites.add_argument("--quality-only",action="store_true")
    p.add_argument("--quality-mode",choices=("shadow_audit","shadow_shared","shadow_shared_grouped","off"),default="shadow_audit")
    p.add_argument("--compare-shared",action=argparse.BooleanOptionalAction,default=None,help="run original and shared-state audit separately")
    p.add_argument("--out",type=Path,required=True,help="new directory, never overwrite")
    continuation=p.add_mutually_exclusive_group()
    continuation.add_argument("--resume-from",type=Path,help="stopped compatible dual quality run; copy complete lanes to new output")
    continuation.add_argument("--recover-from",type=Path,help="abandoned compatible dual quality output; verified indexed complete lanes only")
    p.add_argument("--confirm-recovery-stopped",action="store_true",
                   help="operator confirms old local process exited and remote inference requests drained")
    p.add_argument("--eta-history",type=Path,action="append",default=[],help="compatible stopped dual quality output directory (overlapping workloads allowed); repeatable, read-only")
    p.add_argument("--plan-only",action="store_true")
    a=p.parse_args()
    config_path=None if a.no_config else a.config or (DEFAULT_CONFIG if DEFAULT_CONFIG.is_file() else None)
    try:
        config=load_config(config_path) if config_path is not None else None
        a=apply_config(a,config)
    except (OSError,ValueError):
        p.error("invalid or unreadable benchmark configuration; check config/private/benchmark.json or --config")
    defaults={"url":"http://127.0.0.1:11434","trusted_lan_http":False,"model":[],"discover":False,
              "gpu_monitor":"none","gpu_interval":2.0,"batches":[1,5,10,20,40,64,80,100],
              "quality_batches":[20,40,64,80,100],"repeat":3,"quality_repeat":1,"compare_shared":False,"case_workers":1}
    for name,value in defaults.items():
        if getattr(a,name) is None:
            setattr(a,name,value)
    from urllib.parse import urlsplit
    try:
        a.url=benchmark_endpoint(a.url,trusted_lan_http=a.trusted_lan_http)
        u=urlsplit(a.url)
        if a.gpu_monitor=="local" and u.hostname not in LOOPBACK_HOSTS:
            raise ValueError("local GPU sampling requires a local endpoint on the inference host")
        if not 1<=a.gpu_interval<=60:
            raise ValueError("GPU interval must be 1..60 seconds")
        monitor=monitor_factory(a.gpu_monitor,target=a.gpu_ssh_target,interval=a.gpu_interval)
    except ValueError as exc:
        p.error(str(exc))
    if a.batches[0]!=1 or not 1<=a.repeat<=5 or not 1<=a.quality_repeat<=5 or (not a.model and not a.discover):
        p.error("first probe batch=1, repeats 1..5, specify --model or --discover")
    if u.scheme=="http" and u.hostname not in LOOPBACK_HOSTS and a.input is not None:
        p.error("trusted LAN HTTP accepts built-in synthetic datasets only; use verified HTTPS or an existing tunnel for custom fixtures")
    if (a.input is None)!=(a.gold is None) or (a.datasets and a.input is not None):
        p.error("specify both custom input/gold or --datasets, not both")
    if a.case_workers>1 and (not a.quality_only or a.gpu_monitor!="none"):
        p.error("parallel quality lanes require --quality-only and --gpu-monitor none; GPU attribution is unavailable behind a load balancer")
    if a.eta_history and (a.case_workers!=2 or not a.quality_only):
        p.error("--eta-history requires two-worker quality-only mode")
    if (a.resume_from is not None or a.recover_from is not None) and (a.case_workers!=2 or not a.quality_only or a.plan_only):
        p.error("continuation requires a real two-worker quality-only run")
    if (a.recover_from is not None)!=a.confirm_recovery_stopped:
        p.error("--recover-from requires --confirm-recovery-stopped, and vice versa")
    if a.compare_shared and a.quality_mode!="shadow_audit":
        p.error("--compare-shared requires the original audit mode")
    # D3 is explicitly selected only. Keep default Kev/Clef discovery unchanged.
    if any(v=="d3" for v,_ in a.model):
        try:validate_d3_endpoint(a.url)
        except ValueError as exc:p.error(str(exc))
        if a.trusted_lan_http or a.input is not None or a.case_workers!=1 or a.gpu_monitor=="ssh":
            p.error("D3 text benchmark requires built-in synthetic fixtures and one local worker")
        if not a.probe_only and not any(b<=QUESTION_CAPS["d3"] for b in a.quality_batches):
            p.error("D3 quality benchmark requires an explicit supported batch, e.g. --quality-batches 5,10,16")
    datasets=[]
    def add_dataset(label,data,gold,input_raw,gold_raw):
        req=validate_fixture(data,gold)
        state,bank=fixed_probe(req)
        doc=req.documents[0]
        windows=split_text(doc.text,req.chunk_chars,req.chunk_overlap) if req.document_mode=="chunked" else []
        meta={"dataset":label,"requirement_count":len(data["requirements"]),
              "positive_requirements":sum(bool(v) for v in gold["labels"].values()),
              "document_chars":len(doc.text),"window_passage_counts":[len(source_passages(w.text)) for w in windows],
              "request_shards":[len(x.requirements) for x in request_shards(data)],
              "probe_question_count":len(bank),"probe_sha256":fingerprint([state,bank]),
              "input_sha256":hashlib.sha256(input_raw).hexdigest(),"gold_sha256":hashlib.sha256(gold_raw).hexdigest()}
        datasets.append((meta,data,gold,input_raw,gold_raw))
    if a.input is not None:
        add_dataset("custom",load(a.input),load(a.gold),a.input.read_bytes(),a.gold.read_bytes())
    else:
        try:
            sizes=[int(x) for x in (a.datasets or "40").split(",")]
        except ValueError:
            p.error("datasets must be 40,100,200")
        if len(sizes)!=len(set(sizes)) or any(x not in (40,100,200) for x in sizes):
            p.error("datasets must be unique sizes 40,100,200")
        for size in sizes:
            if size==40:
                ip=FIXTURE/"dme-stress-40.json";gp=FIXTURE/"dme-stress-40-gold.json"
                add_dataset("Stress40",load(ip),load(gp),ip.read_bytes(),gp.read_bytes())
            else:
                data,gold=scale_fixture(size)
                add_dataset(f"Stress{size}",data,gold,json.dumps(data,ensure_ascii=False,indent=2).encode(),
                            json.dumps(gold,ensure_ascii=False,indent=2).encode())
    models=list(dict.fromkeys(a.model+(discover(a.url) if a.discover else [])))
    if not models:
        p.error("no matching installed model tags")
    if len(models)>20:
        p.error("select at most 20 models explicitly")
    quality=[] if a.probe_only else a.quality_batches
    probes=[] if a.quality_only else a.batches
    modes=["shadow_audit","shadow_shared"] if a.compare_shared else [a.quality_mode]
    plan={"models":[{"provider":v,"model":m,"configured_batch_cap":QUESTION_CAPS[v]} for v,m in models],
          "probe_batches":probes,"quality_batches":quality,"probe_repeat":a.repeat,
          "quality_repeat":a.quality_repeat,"quality_mode":a.quality_mode,"quality_modes":modes,
          "datasets":[meta for meta,_,_,_,_ in datasets],
          "configuration_source":"local_file" if config_path is not None else "cli_defaults",
          "case_workers":a.case_workers,
          "quality_reference_scope":"same_dataset_and_batch_lane" if a.case_workers>1 else "same_model_dataset",
          "endpoint_transport":"trusted_lan_http" if u.scheme=="http" and u.hostname not in LOOPBACK_HOSTS else
                               "verified_https" if u.scheme=="https" else "loopback_http",
          "gpu_monitor":{"mode":a.gpu_monitor,"interval_seconds":a.gpu_interval if a.gpu_monitor!="none" else None,
                         "host_association":"operator_asserted_not_verified" if a.gpu_monitor!="none" else "none"},
          "limitations":["synthetic fixed fixture only; no generalization",
                         "D3 explicit local-only candidate: configured cap 16 is a conservative benchmark limit, not a measured model maximum; no real typed API or quality acceptance",
                         "probe uses fixed 100 mixed typed questions, same state and total work for all batch sizes",
                         "stress batch is a cap; actual calls may contain fewer questions",
                         "GPU monitoring is optional; disabled means unknown, not zero; local/SSH source must be the operator-verified inference host",
                         "GPU observations are sampled system-wide, not exact process peaks; Ollama loaded_vram_bytes is not free device memory",
                         "warmup excluded; cache residency and other workloads not controlled",
                         "unsupported configured sizes skipped; no automatic batch increase, pull or retry",
                         "Stress100/200 are authored-template synthetic fixtures, not held-out natural articles",
                         "Stress200 splits into two 100-requirement requests; no cross-shard shared dispatch",
                         "parallel quality lanes run one model at a time, preserve original/shared pairing within each lane; per-case throughput is under contention, not isolated GPU speed",
                         "load balancer replica placement and identical installation are operator responsibilities; metadata is not replica attestation"]}
    if len(datasets)==1:
        plan.update({k:v for k,v in datasets[0][0].items() if k in ("probe_question_count","probe_sha256","input_sha256","gold_sha256")})
    planned=len(models)*len(datasets)*(len(probes)*a.repeat+len(quality)*a.quality_repeat*len(modes))
    plan["planned_cases"]=planned
    plan["resume_signature"]=native_resume.signature(plan,a.url,FIXTURE/"evaluate_stress.py")
    eta_samples,history_count,eta_identities={},0,{}
    history_discarded=0
    if a.eta_history:
        if len(a.eta_history)>16:
            p.error("select at most 16 ETA history directories")
        try:
            eta_samples,history_count,eta_identities=native_eta.load_history(
                a.eta_history,plan,a.url,FIXTURE/"evaluate_stress.py")
        except (OSError,ValueError,KeyError,TypeError):
            p.error("ETA history is incompatible or damaged; omit it or select a compatible stopped matrix")
        # Advisory history must not prevent a new experiment because a model
        # changed or metadata is unavailable. Discard its samples instead.
        if not a.plan_only:
            for model_key,expected in list(eta_identities.items()):
                backend_name,model=model_key
                client=None
                compatible=False
                try:
                    client=matrix_backend(a.url,provider=backend_name.removesuffix("-systemone"),model=model,
                                            benchmark_trusted_lan_http=a.trusted_lan_http)
                    compatible=native_resume.identity(inspect_endpoint(client),model)==expected
                except (OSError,ValueError,KeyError,TypeError,httpx.HTTPError):
                    pass
                finally:
                    if client is not None:
                        client.close()
                if not compatible:
                    history_discarded+=native_eta.discard_model_history(eta_samples,model_key)
                    eta_identities.pop(model_key)
                    print(f"[ETA] discarded history for {model}: current identity changed or unavailable",flush=True)
            history_count-=history_discarded
    print(json.dumps(plan,ensure_ascii=False,indent=2),flush=True)
    if a.plan_only:
        return
    reused,identities,source_hash={},{},None
    if a.resume_from is not None or a.recover_from is not None:
        try:
            if a.recover_from is not None:
                reused,identities,source_hash=native_resume.recover_completed_lanes(
                    a.recover_from,plan,plan["resume_signature"])
            else:
                reused,identities,source_hash=native_resume.load_completed_lanes(
                    a.resume_from,plan,plan["resume_signature"])
            for (backend_name,model),expected in identities.items():
                client=matrix_backend(a.url,provider=backend_name.removesuffix("-systemone"),model=model,
                                        benchmark_trusted_lan_http=a.trusted_lan_http)
                try:
                    if native_resume.identity(inspect_endpoint(client),model)!=expected:
                        raise ValueError("resumed model identity changed")
                finally:
                    client.close()
        except (OSError,ValueError,KeyError,TypeError,httpx.HTTPError):
            p.error("continuation source is active, incompatible, damaged, or current model identity is unavailable; use a fresh run")
    a.out.mkdir(parents=True,exist_ok=False)
    resources.enter_context(output_lease(a.out,create=True))
    for meta,_,_,input_raw,gold_raw in datasets:
        prefix=meta["dataset"]
        (a.out/f"{prefix}-input.json").write_bytes(input_raw)
        (a.out/f"{prefix}-gold.json").write_bytes(gold_raw)
    report={**plan,"cases":[],"run_status":"running","checkpoint_protocol":"local_writer_lease_v1",
            "run_timing":{"elapsed_seconds":0.0,"validated_questions":0}}
    if source_hash is not None:
        report["resume_source_matrix_sha256"]=source_hash
        report["resume_reused_lanes"]=len(reused)
        report["continuation_mode"]="abandoned_index_recovery" if a.recover_from is not None else "terminal_resume"
    run_started=time.perf_counter()
    save_lock=threading.Lock()
    stop_event=threading.Event()
    persistence_failed=threading.Event()
    report["dispatch_observations"]=[]
    eta_enabled=a.case_workers==2 and a.quality_only
    eta_keys=native_eta.lane_keys(plan) if eta_enabled else []
    eta_finished=set(reused)
    eta_active={}
    eta_calibration={}
    eta_last_print=[None]
    worker_status=WorkerStatus(a.case_workers) if eta_enabled else None
    if eta_enabled:
        report["lane_timings"]=[]
        report["eta_prediction_errors"]=[]
        report["eta_error_summary"]=native_eta.error_summary([])
        report["worker_status"]=worker_status.snapshot()
        report["worker_status_scope"]="logical_client_slots_not_gpu_assignment"
        report["eta_history_observations"]=history_count
        report["eta_history_discarded_observations"]=history_discarded
        report["eta_limitations"]=["advisory only; server-reported model identity checked, not replica or GPU equivalence",
            "matching workload and policy across compatible plans; different model order/cache or concurrent load may alter wall time",
            "same-model/dataset other-batch fallback may be inaccurate; unknown and overdue lanes suppress total ETA",
            "fallback correction is session-local, minimum three prior fresh fallback errors, median actual/raw ratio clipped to 0.5..2; not a confidence interval",
            "lane wall time includes client creation, warmup, inference and checkpoint work; dispatch and model-transition overhead not separately estimated"]
    write_report(a.out/"matrix.json",report)
    def save(row):
        with save_lock:
            if persistence_failed.is_set():
                raise PersistenceError("prior checkpoint failure")
            try:
                save_locked(row)
            except Exception as exc:
                persistence_failed.set()
                stop_event.set()
                raise PersistenceError("case checkpoint failed") from exc
    def save_locked(row):
        detail=native_resume.summary_fields(row)
        filename=f"case-{len(report['cases'])+1:04d}.json"
        write_report(a.out/filename,row)
        report["cases"].append({**detail,"detail_file":filename,
                                "detail_sha256":native_resume.sha256((a.out/filename).read_bytes())})
        elapsed=time.perf_counter()-run_started
        validated=sum(r.get("cost",{}).get("validated_questions",0) for r in report["cases"] if not r.get("resume_reused"))
        report["run_timing"]={"elapsed_seconds":elapsed,"validated_questions":validated,
                              "validated_questions_per_wall_second":validated/max(elapsed,1e-9),
                              "reused_cases":sum(bool(r.get("resume_reused")) for r in report["cases"])}
        if worker_status is not None:
            report["worker_status"]=worker_status.snapshot()
        write_report(a.out/"matrix.json",report)
        summary_csv(a.out/"summary.csv",report["cases"])
        finished=sum(r.get("suite")!="model_preflight" for r in report["cases"])
        print(f"[{finished}/{planned}]",row.get("requested_model"),row.get("dataset"),row.get("quality_mode"),
              row.get("suite"),row.get("batch"),row["status"],f"{row.get('elapsed_seconds',0):.1f}s",flush=True)
    def run_lane(provider,model,dataset_list,lane_quality):
        b=None
        try:
            if stop_event.is_set():
                return
            b=matrix_backend(a.url,provider=provider,model=model,benchmark_trusted_lan_http=a.trusted_lan_http)
            for meta,data,gold,_,_ in dataset_list:
                if stop_event.is_set():
                    return
                def save_dataset(row):
                    save({**row,"dataset":meta["dataset"],"requirement_count":meta["requirement_count"]})
                try:
                    extra={"resume_identity":identities[provider+"-systemone",model]} if (provider+"-systemone",model) in identities else {}
                    run_model(data,gold,b,batches=probes,quality_batches=lane_quality,repeat=a.repeat,
                              quality_repeat=a.quality_repeat,quality_modes=modes,monitor=monitor,save=save_dataset,
                              stop_event=stop_event,**extra)
                except PersistenceError:
                    raise
                except Exception as exc:
                    save_dataset({"requested_model":model,"backend":b.name,"suite":"model_preflight","status":"blocked",
                                  "lane_quality_batches":lane_quality,"error_type":type(exc).__name__,
                                  "http_status":exc.response.status_code if isinstance(exc,httpx.HTTPStatusError) else None})
        except PersistenceError:
            raise
        except Exception as exc:
            save({"requested_model":model,"backend":provider+"-systemone","suite":"model_preflight","status":"blocked",
                  "lane_quality_batches":lane_quality,"error_type":type(exc).__name__,
                  "http_status":exc.response.status_code if isinstance(exc,httpx.HTTPStatusError) else None})
        finally:
            if b is not None:
                b.close()
    def eta_tick(force=False):
        if not eta_enabled:
            return
        now=time.perf_counter()
        with save_lock:
            estimate=native_eta.forecast(eta_keys,a.case_workers,eta_samples,eta_finished,eta_active,now,
                                         calibration=eta_calibration)
            report["eta"]=estimate
            report["worker_status"]=worker_status.snapshot()
            previous=eta_last_print[0]
            if force or previous is None or now-previous>=15:
                eta_last_print[0]=now
                value=estimate["estimated_remaining_seconds"]
                display=f"{value:.0f}s" if value is not None else "unknown"
                print(f"[ETA] lanes {estimate['finished_lanes']}/{len(eta_keys)}; active={estimate['active_lanes']}; "
                      f"exact={estimate['exact_history_lanes']} fallback={estimate['same_model_dataset_fallback_lanes']}; "
                      f"corrected={estimate['corrected_fallback_lanes']} unknown={estimate['unknown_lanes']} "
                      f"overdue={estimate['overdue_lanes']}; remaining={display}",flush=True)
                for worker in report["worker_status"]:
                    lane=worker["lane"]
                    if lane is None:
                        print(f"[Worker {worker['worker']}] idle; last={worker['last_outcome']}",flush=True)
                    else:
                        print(f"[Worker {worker['worker']}] {lane[1]} {lane[2]} batch={lane[3]} "
                              f"phase={worker['phase']} mode={worker['quality_mode']} repeat={worker['repeat']} "
                              f"calls={worker['returned_calls']}/{worker['attempted_calls']} "
                              f"lane={worker['lane_elapsed_seconds']:.0f}s phase={worker['phase_elapsed_seconds']:.0f}s "
                              f"questions={worker['request_questions']}",flush=True)

    def timed_lane(provider,model,dataset_list,lane_quality):
        key=(provider+"-systemone",model,dataset_list[0][0]["dataset"],lane_quality[0])
        with worker_status.lane(key) as outcome:
            execute_timed_lane(provider,model,dataset_list,lane_quality,key,outcome)

    def execute_timed_lane(provider,model,dataset_list,lane_quality,key,outcome):
        started=time.perf_counter()
        with save_lock:
            eta_active[key]=started
            frozen_prediction=native_eta.lane_prediction(key,eta_samples,eta_calibration)
            prediction_identity=eta_identities.get(key[:2])
        try:
            run_lane(provider,model,dataset_list,lane_quality)
        except BaseException:
            with save_lock:
                eta_active.pop(key,None)
            raise
        elapsed=time.perf_counter()-started
        with save_lock:
            eta_active.pop(key,None)
            if stop_event.is_set():
                outcome("interrupted")
                return
            eta_finished.add(key)
            rows=[row for row in report["cases"] if row.get("suite")=="stress" and
                  native_resume.lane_key(row)==key and not row.get("resume_reused")]
            required={(mode,rep) for mode in modes for rep in range(1,a.quality_repeat+1)}
            statuses={row["status"] for row in rows}
            if len(rows)!=len(required) or {native_resume.case_key(row) for row in rows}!=required:
                lane_outcome="incomplete"
            elif statuses=={"completed"}:
                lane_outcome="completed"
            elif statuses=={"unsupported_batch"}:
                lane_outcome="unsupported"
            else:
                lane_outcome="failed_or_incomplete"
            phase("lane_checkpoint")
            if (len(rows)==len(required) and {native_resume.case_key(row) for row in rows}==required
                    and all(row["status"]=="completed" for row in rows) and native_eta.positive_seconds(elapsed)):
                try:
                    observed={native_resume.identity(row[boundary],model) for row in rows
                              for boundary in ("model_metadata","metadata_before","metadata_after")}
                except (ValueError,KeyError,TypeError):
                    observed=set()
                if len(observed)==1:
                    ident=observed.pop()
                    model_key=key[:2]
                    if model_key in eta_identities and eta_identities[model_key]!=ident:
                        removed=native_eta.discard_model_history(eta_samples,model_key)
                        for group in list(eta_calibration):
                            if group[:2]==model_key:
                                eta_calibration.pop(group)
                        report["eta_live_identity_invalidated_observations"]=(
                            report.get("eta_live_identity_invalidated_observations",0)+removed)
                    eta_identities[model_key]=ident
                    # The estimate must precede the observation and must belong
                    # to this observed identity. Do not score reused/failed lanes.
                    if frozen_prediction["kind"]=="unknown" or prediction_identity==ident:
                        error=native_eta.prediction_error(frozen_prediction,elapsed)
                        report["eta_prediction_errors"].append({"lane":list(key),**error})
                        report["eta_error_summary"]=native_eta.error_summary(report["eta_prediction_errors"])
                        ratio=error["raw_actual_ratio"]
                        if error["kind"]=="same_model_dataset_fallback" and native_eta.positive_seconds(ratio):
                            eta_calibration.setdefault(key[:3],[]).append(ratio)
                    else:
                        report["eta_prediction_identity_exclusions"]=report.get("eta_prediction_identity_exclusions",0)+1
                    report["lane_timings"].append({"lane":list(key),"wall_seconds":elapsed})
                    eta_samples.setdefault(key,[]).append(elapsed)
            if not persistence_failed.is_set():
                try:
                    write_report(a.out/"matrix.json",report)
                except Exception as exc:
                    persistence_failed.set()
                    stop_event.set()
                    raise PersistenceError("lane observation checkpoint failed") from exc
            outcome(lane_outcome)

    try:
        for rows in reused.values():
            for row in rows:
                save({**row,"resume_reused":True,"resume_origin_matrix_sha256":row.get("resume_origin_matrix_sha256",source_hash)})
        eta_tick(force=True)
        for provider,model in models:
            if a.case_workers==1:
                run_lane(provider,model,datasets,quality)
            else:
                # Separate clients and mutable comparison state per lane. No simultaneous
                # different models. Each lane pairs original/shared at an unchanged batch.
                extra_dispatch={"skip_lane":lambda dataset,batch:
                    (provider+"-systemone",model,dataset[0]["dataset"],batch) in reused} if reused else {}
                stats=run_parallel_lanes(timed_lane,provider,model,datasets,quality,a.case_workers,stop_event,
                                         on_tick=eta_tick,**extra_dispatch)
                report["dispatch_observations"].append({"provider":provider,"model":model,**stats})
                if stop_event.is_set():
                    raise PersistenceError("dispatch stopped before completion")
        eta_tick(force=True)
        report["run_status"]="failed" if any(r["status"] not in ("completed","unsupported_batch") for r in report["cases"]) else "completed"
    except PersistenceError:
        report["run_status"]="persistence_failed"
        if eta_enabled:
            report["eta"]={**report.get("eta",{}),"status":"persistence_failed","estimated_remaining_seconds":None}
        raise
    except KeyboardInterrupt:
        report["run_status"]="interrupted"
        if eta_enabled:
            report["eta"]={**report.get("eta",{}),"status":"interrupted","estimated_remaining_seconds":None}
        raise
    finally:
        report["run_timing"]["elapsed_seconds"]=time.perf_counter()-run_started
        report["run_timing"]["validated_questions_per_wall_second"]=(
            report["run_timing"]["validated_questions"]/max(report["run_timing"]["elapsed_seconds"],1e-9))
        if worker_status is not None:
            report["worker_status"]=worker_status.snapshot()
        if not persistence_failed.is_set():
            write_report(a.out/"matrix.json",report)
    if any(r["status"] not in ("completed","unsupported_batch") for r in report["cases"]):
        raise SystemExit(2)


if __name__=="__main__":
    main()

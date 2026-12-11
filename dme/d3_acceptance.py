"""Operator-run D3 API acceptance: small synthetic controls, not a quality benchmark."""
from __future__ import annotations

import argparse
import io
import json
import time
from pathlib import Path
from datetime import datetime

import httpx

from .core import SystemOneBackend
from .native_model_contract import validate_d3_tag, validate_d3_endpoint, d3_transport
from .ollama_capabilities import inspect_endpoint
from .evidence_probe import validate_answers
from .d3_vision_benchmark import request_payload, _finite_float, _invalid_constant
from .maritime_fixtures import render, QUESTIONS, STATE
from .benchmark import write_report
from .native_output_lock import output_lease

TEXT_QUESTIONS={
    "apple":{"type":"noul","instructions":"Does the text explicitly say the object is an apple?",
             "criteria":{"true":"It explicitly says apple.","false":"It does not say apple."}},
    "fruit":{"type":"choice","instructions":"Which fruit does the text explicitly identify?",
             "criteria":{"apple":"Apple","pear":"Pear"}}
}
IMAGE_QUESTIONS={
    "red":{"type":"noul","instructions":"Is the centered circle red?",
           "criteria":{"true":"The centered circle is red.","false":"The centered circle is not red."}},
    "blue":{"type":"noul","instructions":"Is the centered circle blue?",
            "criteria":{"true":"The centered circle is blue.","false":"The centered circle is not blue."}}
}


def png(image):
    out=io.BytesIO()
    image.save(out,format="PNG")
    return out.getvalue()


def image_controls():
    from PIL import Image,ImageDraw
    images=[]
    for color in ("red","blue"):
        image=Image.new("RGB",(256,256),"white")
        ImageDraw.Draw(image).ellipse((48,48,208,208),fill=color)
        images.append((color,png(image)))
    return images


def observation(name,fn,check=None):
    start=time.perf_counter()
    row={"name":name,"status":"failed","control_matches":None}
    try:
        scores=fn()
        row.update(status="validated",answers=scores)
        if check is not None:row["control_matches"]=bool(check(scores))
    except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError,OverflowError) as exc:
        row["error_type"]=type(exc).__name__
        if isinstance(exc,httpx.HTTPStatusError):row["http_status"]=exc.response.status_code
    row["elapsed_seconds"]=time.perf_counter()-start
    return row


def ask_image(backend,raw,questions,state):
    res=backend.client.post(backend.url,json=request_payload(backend.model,raw,
        {"state":state,"questions":questions}))
    res.raise_for_status()
    if len(res.content)>32*1024*1024:raise ValueError("response exceeds limit")
    payload=json.loads(res.content,parse_float=_finite_float,parse_constant=_invalid_constant)
    if not isinstance(payload,dict) or payload.get("truncated"):
        raise ValueError("invalid or truncated response")
    return validate_answers(questions,payload["answers"])


def check_text(scores,fruit):
    prob=scores["apple"]["noul"]
    return (prob>.5 if fruit=="apple" else prob<.5) and scores["fruit"]["choice"]==fruit


def check_image(scores,color):
    other="blue" if color=="red" else "red"
    return scores[color]["noul"]>.5 and scores[other]["noul"]<.5


def run_model(backend,*,inspect=inspect_endpoint):
    result={"model":backend.model,"status":"blocked","checks":[],"identity_verified":False}
    try:
        initial=inspect(backend)
        result["metadata_before"]=initial
        base=backend.url.removesuffix("/v1/systemone")
        version=backend.client.get(base+"/api/version",timeout=10)
        version.raise_for_status()
        version_value=version.json()["version"]
        if not isinstance(version_value,str) or not 1<=len(version_value)<=100:
            raise ValueError("invalid version")
        result["server_version"]=version_value
        # Two text inputs, identical questions. No gold embedded in request.
        for fruit in ("apple","pear"):
            row=observation("text_"+fruit,lambda:backend.predict_typed(
                "The object is a "+fruit+".",TEXT_QUESTIONS),lambda s:check_text(s,fruit))
            result["checks"].append(row)
        # Identical state/questions and contrasting pixels: checks image dependence.
        for color,raw in image_controls():
            row=observation("image_"+color,lambda:ask_image(backend,raw,IMAGE_QUESTIONS,
                "Judge only the visible image."),lambda s:check_image(s,color))
            result["checks"].append(row)
        image,_=render(20261211,("ring",))
        result["checks"].append(observation("maritime_16_noul",lambda:ask_image(
            backend,png(image),QUESTIONS,STATE)))
        final=inspect(backend)
        result["metadata_after"]=final
        result["identity_verified"]=initial["digest"]==final["digest"]
        if not result["identity_verified"]:
            result["status"]="identity_unverified"
        elif any(c["status"]!="validated" for c in result["checks"]):
            result["status"]="contract_failed"
        elif any(c["control_matches"] is False for c in result["checks"]):
            result["status"]="control_mismatch"
        else:
            result["status"]="passed"
    except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError,OverflowError,OSError,ImportError) as exc:
        result["error_type"]=type(exc).__name__
        if isinstance(exc,httpx.HTTPStatusError):result["http_status"]=exc.response.status_code
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model",action="append")
    p.add_argument("--url","--endpoint",default="http://127.0.0.1:11434")
    p.add_argument("--trusted-lan-http",action="store_true")
    p.add_argument("--out",type=Path)
    a=p.parse_args(argv)
    models=list(dict.fromkeys(a.model or ["d3:2b-q8_0"]))
    try:
        if len(models)>8:raise ValueError("at most eight model tags")
        for model in models:validate_d3_tag(model)
        a.url=validate_d3_endpoint(a.url,trusted_lan_http=a.trusted_lan_http)
        # Check dependency before any inference, rather than after text controls.
        import PIL
    except (ValueError,ImportError) as exc:p.error(str(exc))
    out=a.out or Path("benchmark")/datetime.now().strftime("d3-acceptance-%Y%m%d-%H%M%S-%f")
    out.mkdir(parents=True,exist_ok=False)
    report={"schema":"d3-local-acceptance-v1","status":"running","models":models,"results":[],
            "endpoint_transport":d3_transport(a.url),
            "limitations":["five small synthetic calls per available model, not a statistical benchmark",
                           "contrast controls use strict 0.5 threshold; no calibration or operational interpretation",
                           "maritime check validates 16-answer contract only, not image recognition quality",
                           "metadata is server-reported; no GPU residency or maximum batch/context claim",
                           "no model download, cloud traffic, service activation or automatic full benchmark"]}
    with output_lease(out,create=True):
        write_report(out/"acceptance.json",report)
        try:
            for model in models:
                backend=SystemOneBackend(a.url,provider="d3",model=model,benchmark_d3=True,
                                         benchmark_trusted_lan_http=a.trusted_lan_http)
                try:result=run_model(backend)
                finally:backend.close()
                report["results"].append(result)
                write_report(out/"acceptance.json",report)
                print(f"{model}: {result['status']}",flush=True)
            report["status"]="passed" if all(r["status"]=="passed" for r in report["results"]) else "not_passed"
        except KeyboardInterrupt:
            report["status"]="interrupted"
        write_report(out/"acceptance.json",report)
    print(f"Report: {out/'acceptance.json'}",flush=True)
    return 0 if report["status"]=="passed" else 130 if report["status"]=="interrupted" else 2


if __name__=="__main__":raise SystemExit(main())

"""Offline, operator-associated capacity advice. Never changes live policy.

Provider usage and before/after metadata are observations, not attestation.
The operator must associate the usage result with the inspected model/run.
"""
import argparse
import json
import math
from fractions import Fraction
from pathlib import Path

from .context_budget import ContextBudget, observed_context
from .ollama_capabilities import canonical_model
from .model_usage import KINDS


def _identity(report):
    context=observed_context(report)
    if context["status"]!="observed":
        return None
    try:
        rows=report["endpoints"]
        identity={(canonical_model(r["model"]),r["digest"].lower(),r["quantization"]) for r in rows}
        if len(identity)!=1:
            return None
        model,digest,precision=next(iter(identity))
        if not isinstance(precision,str) or not precision:
            return None
        endpoints=tuple((r["endpoint"],r["loaded_context_length"],
                         r.get("architecture_context_length"),r.get("declared_num_ctx"),
                         r["configured_question_limit"]) for r in rows)
        if len({x[0] for x in endpoints})!=len(endpoints):
            return None
        if any(type(x[-1]) is not int or not 1<=x[-1]<=100 for x in endpoints):
            return None
        return model,digest,precision,endpoints,context["context_ceiling"]
    except (KeyError,ValueError,TypeError,AttributeError):
        return None


def _integer(row,key):
    value=row.get(key)
    if type(value) is not int or not 0<=value<=2**63-1:
        raise ValueError("invalid observation count")
    return value


def calibrate(before,after,result,*,model,operator_associated=False,
              reserve_tokens=512,utilization_percent=75,
              margin_percent=125,min_samples=10,question_cap=20):
    """Advisory only: complete usage, consistent metadata and observed range.

    Never extrapolate past the largest observed payload per call kind.
    A common envelope is the minimum of both kinds. No recommendation when
    samples are absent, failed, incomplete, or internally inconsistent.
    """
    if type(min_samples) is not int or not 2<=min_samples<=10000:
        raise ValueError("invalid minimum samples")
    if type(margin_percent) is not int or not 100<=margin_percent<=400:
        raise ValueError("invalid margin")
    if type(question_cap) is not int or not 1<=question_cap<=100:
        raise ValueError("invalid question cap")
    def blocked(reason):
        return {"status":"blocked","reason":reason,"recommended_payload_bytes":None,
                "automatic_activation":False}
    if operator_associated is not True:
        return blocked("operator_run_association_required")
    a,b=_identity(before),_identity(after)
    if a is None or a!=b:
        return blocked("metadata_unknown_or_changed")
    if canonical_model(model)!=a[0]:
        return blocked("model_identity_mismatch")
    budget=ContextBudget(a[-1],reserve_tokens,utilization_percent,
                         min(question_cap,*(x[-1] for x in a[3])))
    if not isinstance(result,dict):
        return blocked("usage_missing")
    report=result.get("model_usage")
    if not isinstance(report,dict) or report.get("scope")!="request_local_systemone_http_attempts" or report.get("source")!="provider_reported_usage_on_validated_responses":
        return blocked("usage_missing")
    rows=report.get("by_kind")
    if not isinstance(rows,dict) or set(rows)!=set(KINDS):
        return blocked("usage_missing")
    advice={}
    observed_calls=0
    try:
        for kind in KINDS:
            row=rows[kind]
            if not isinstance(row,dict):
                return blocked("invalid_usage")
            n=_integer(row,"attempted_calls")
            valid=_integer(row,"validated_calls")
            reported=_integer(row,"usage_reported_calls")
            unknown=_integer(row,"usage_unknown_calls")
            failed=_integer(row,"failed_calls")
            if failed or unknown or n!=valid or n!=reported:
                return blocked("incomplete_or_failed_usage")
            if n<min_samples:
                return blocked("insufficient_samples")
            observed_calls+=n
            size=_integer(row,"max_reported_payload_bytes")
            total_size=_integer(row,"reported_payload_bytes")
            total_input=_integer(row,"input_tokens_reported")
            max_input=_integer(row,"max_reported_input_tokens")
            total_output=_integer(row,"output_tokens_reported")
            ratio=row.get("max_observed_input_tokens_per_payload_byte")
            if (not 0<size<=total_size<=size*n or not 0<max_input<=total_input<=max_input*n
                or type(ratio) not in (int,float) or not math.isfinite(ratio) or ratio<=0
                or ratio+1e-12<max(total_input/total_size,max_input/size)):
                return blocked("invalid_usage")
            # The sum of output tokens is a conservative upper bound for any
            # observed individual output; retain the explicit overhead reserve.
            available=budget.payload_budget-total_output
            if available<=0 or max_input+total_output>budget.payload_budget:
                return blocked("observed_usage_exceeds_target")
            # Margin and floor prevent rounding upward; no extrapolation above
            # observed payload size. Ratios remain empirical, not token bounds.
            adjusted=Fraction(str(ratio))*margin_percent/100
            suggested=min(size,int(Fraction(available)/adjusted))
            if suggested<256:
                return blocked("envelope_too_small")
            advice[kind]={"samples":n,"max_observed_payload_bytes":size,
                          "max_observed_input_tokens":max_input,
                          "max_observed_input_tokens_per_byte":ratio,
                          "recommended_payload_bytes":suggested}
        if observed_calls!=_integer(result,"requests"):
            return blocked("usage_call_coverage_mismatch")
    except (ValueError,OverflowError):
        return blocked("invalid_usage")
    return {"status":"advisory","automatic_activation":False,
            "model":model,"reported_digest":a[1],"precision":a[2],
            "observed_context_ceiling":a[-1],"target_input_output_budget":budget.payload_budget,
            "margin_percent":margin_percent,"reserve_tokens":reserve_tokens,
            "recommended_question_cap":budget.max_questions,
            "recommended_payload_bytes":min(x["recommended_payload_bytes"] for x in advice.values()),
            "by_kind":advice,
            "limitations":["operator-associated run, not independently verified identity",
                           "empirical byte/token ratio is not a guaranteed context bound",
                           "no extrapolation beyond observed maximum payload",
                           "manual review and controlled model tests required"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--before",required=True,type=Path)
    p.add_argument("--after",required=True,type=Path)
    p.add_argument("--result",required=True,type=Path)
    p.add_argument("--model",required=True)
    p.add_argument("--confirm-same-run",action="store_true")
    p.add_argument("--min-samples",type=int,default=10)
    p.add_argument("--margin-percent",type=int,default=125)
    p.add_argument("--reserve-tokens",type=int,default=512)
    p.add_argument("--utilization-percent",type=int,default=75)
    p.add_argument("--question-cap",type=int,default=20)
    args=p.parse_args()
    def load(path):
        return json.loads(path.read_text(encoding="utf-8"))
    result=calibrate(load(args.before),load(args.after),load(args.result),
                     model=args.model,operator_associated=args.confirm_same_run,
                     min_samples=args.min_samples,margin_percent=args.margin_percent,
                     reserve_tokens=args.reserve_tokens,utilization_percent=args.utilization_percent,
                     question_cap=args.question_cap)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if result["status"]!="advisory":
        raise SystemExit(2)


if __name__=="__main__":
    main()

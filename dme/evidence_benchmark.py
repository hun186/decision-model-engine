"""Operator-run comparison against independent synthetic evidence labels."""
import argparse
import hashlib
import json
from pathlib import Path

from .benchmark import flatten, write_report
from .core import MatchRequest, configured_backend, match
from .evidence_fixture import fixture
from .evidence_metrics import evaluate_evidence, validate_gold, evaluate_recovery_gain, ratio


def run(backend, *, batch=10, repeat=1, save=None, suite='legacy'):
    data, gold = fixture()
    validate_gold(data, gold)
    if type(repeat) is not int or not 1 <= repeat <= 5:
        raise ValueError("repeat must be 1..5")
    if type(batch) is not int or not 1 <= batch <= backend.max_questions:
        raise ValueError("batch exceeds configured backend limit")
    fingerprint = hashlib.sha256(json.dumps([data,gold], ensure_ascii=False,
                                           sort_keys=True).encode()).hexdigest()
    plans = [
        ("baseline", {"evidence_mode":"off"}),
        ("top_window", {"evidence_mode":"shadow"}),
        ("audit_2", {"evidence_mode":"shadow_audit","audit_max_windows":2,
                     "audit_question_budget":54,"audit_negative_percent":100}),
        ("audit_4", {"evidence_mode":"shadow_audit","audit_max_windows":4,
                     "audit_question_budget":108,"audit_negative_percent":100}),
    ]
    if suite not in ("legacy", "extended", "recovery", "joint"):
        raise ValueError("unsupported benchmark suite")
    if suite in ("extended", "recovery", "joint"):
        for mode, prefix in (("shadow_grouped", "grouped"), ("shadow_shared", "shared")):
            for windows, budget in ((2,54),(4,108)):
                plans.append((f"{prefix}_{windows}", {"evidence_mode":mode,
                    "audit_max_windows":windows,"audit_question_budget":budget,
                    "audit_negative_percent":100}))
    if suite in ("recovery", "joint"):
        for budget in (2, 6, 12):
            plans.append((f"shared_recovery_{budget}", {
                "evidence_mode":"shadow_shared","audit_max_windows":4,
                "audit_question_budget":108,"audit_negative_percent":100,
                "recovery_question_budget":budget}))
    if suite == "joint":
        for windows, budget in ((2,54),(4,108)):
            plans.append((f"joint_{windows}", {"evidence_mode":"shadow_shared_grouped",
                "audit_max_windows":windows,"audit_question_budget":budget,
                "audit_negative_percent":100}))
        for budget in (2,6,12):
            plans.append((f"joint_recovery_{budget}", {
                "evidence_mode":"shadow_shared_grouped","audit_max_windows":4,
                "audit_question_budget":108,"audit_negative_percent":100,
                "recovery_question_budget":budget}))
    report = {"suite":suite, "fixture_sha256":fingerprint, "synthetic_only":True,
              "requested_model":getattr(backend,"model",None), "question_batch":batch,
              "limitations":["fixed small synthetic corpus, not calibrated or held-out real data",
                             "negative audit is exhaustive only for the baseline-negative pairs in this fixture",
                             "elapsed wall time, not controlled cold/warm or GPU peak",
                             "no automatic verdict promotion"], "cases":[]}
    for rep in range(1, repeat+1):
        baseline = None
        for name, options in plans:
            row = {"repeat":rep, "strategy":name, "options":options}
            try:
                request = MatchRequest.model_validate({**data, **options, "question_batch":batch})
                result = match(request, backend)
                rows = flatten(result)
                decisions = {k:(v["status"],v["score"],v["units"]) for k,v in rows.items()}
                if name == "baseline":
                    baseline = decisions
                row.update(status="completed", baseline_metrics=evaluate_evidence(result,data,gold,source="baseline"),
                           passage_metrics=evaluate_evidence(result,data,gold,source="passage"),
                           elapsed_seconds=result["elapsed_seconds"], requests=result["requests"],
                           evidence_questions_attempted=result.get("evidence_questions_attempted",0),
                           evidence_requests_attempted=result.get("evidence_requests_attempted",0),
                           evidence_failed_pairs=result.get("evidence_failed_pairs",0),
                           evidence_incomplete_pairs=result.get("evidence_incomplete_pairs"),
                           verdict_agreement_to_repeat_baseline=(
                               sum(decisions[k][0]==baseline[k][0] for k in decisions)/len(decisions)
                               if baseline is not None else None),
                           max_abs_score_delta_to_repeat_baseline=(
                               max(abs(decisions[k][1]-baseline[k][1]) for k in decisions)
                               if baseline is not None else None),
                           exact_baseline_decisions_agreement=(
                               sum(decisions[k]==baseline[k] for k in decisions)/len(decisions)
                               if baseline is not None else None))
                if suite in ("recovery", "joint"):
                    gain = evaluate_recovery_gain(result,data,gold)
                    recovery_questions = result.get("recovery_questions_attempted",0)
                    row.update(recovery_gain=gain,
                               recovery_questions_attempted=recovery_questions,
                               recovery_requests_attempted=result.get("recovery_requests_attempted",0),
                               recovery_attempted_pairs=result.get("recovery_attempted_pairs",0),
                               recovery_candidate_pairs=result.get("recovery_candidate_pairs",0),
                               recovery_failed_pairs=result.get("recovery_failed_pairs",0),
                               new_gold_chars_per_recovery_question=ratio(gain["new_gold_overlap_chars"],recovery_questions))
            except Exception as exc:
                row.update(status="failed",error_type=type(exc).__name__)
            report["cases"].append(row)
            if save:
                save(report)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend",choices=("kev","clef"),required=True)
    p.add_argument("--batch",type=int,default=10)
    p.add_argument("--repeat",type=int,default=1)
    p.add_argument("--out",required=True)
    p.add_argument("--suite",choices=("legacy","extended","recovery","joint"),default="legacy")
    args = p.parse_args()
    b = configured_backend(args.backend)
    try:
        report = run(b,batch=args.batch,repeat=args.repeat,suite=args.suite,save=lambda r:write_report(Path(args.out),r))
    finally:
        b.close()
    if any(r["status"]!="completed" or r["evidence_failed_pairs"] or r.get("recovery_failed_pairs",0) for r in report["cases"]):
        raise SystemExit(2)


if __name__=="__main__":
    main()

"""Experimental local recheck of observed missing evidence; no verdict changes."""
from .evidence_probe import validate_answers
from .batch_dispatch import dispatch_batches, PayloadLimitError
from .evidence_diagnostics import _leaves

MAX_RECOVERY_QUESTIONS = 12
CONTEXT_CHARS = 250
MAX_TARGET_CHARS = 4000


def plan_recovery(status, evidence, diagnostics, *, question_budget):
    """Rank observed targets, not model-generated text. Stop after one success.

    Only full observed audits with no candidates qualify. Uncertain pairs are
    eligible only if at least one passage was suppressed by the overall gate.
    """
    outcome = diagnostics["outcome"]
    if question_budget < 2:
        return "insufficient_budget", []
    if status == "not_relevant":
        return "baseline_negative", []
    if evidence.get("evidence_candidates"):
        return "existing_candidates", []
    if outcome not in ("overall_gate_suppression_observed", "no_passage_above_threshold"):
        return "incomplete_observation", []
    if status != "relevant" and outcome != "overall_gate_suppression_observed":
        return "uncertain_without_suppression", []
    targets = {}
    for row in _leaves(evidence):
        for item in row.get("passage_scores", []):
            if item["gate"] not in ("overall_below_threshold", "passage_below_threshold"):
                continue
            if status != "relevant" and item["gate"] != "overall_below_threshold":
                continue
            lo, hi = item["char_start"], item["char_end"]
            if not 0 < hi-lo <= MAX_TARGET_CHARS:
                continue
            rank = (item["gate"] != "overall_below_threshold", -item["score"], lo, hi)
            prev = targets.get((lo, hi))
            if prev is None or rank < prev[0]:
                targets[lo, hi] = (rank, item)
    ranked = [item for _, item in sorted(targets.values(), key=lambda x:x[0])]
    return ("suppressed_passage_first" if outcome == "overall_gate_suppression_observed"
            else "highest_observed_passage_first"), ranked[:question_budget//2]


def recover_evidence(backend, text, instruction, status, evidence, diagnostics, *,
                     threshold, question_batch, question_budget):
    if type(question_budget) is not int or not 0 <= question_budget <= MAX_RECOVERY_QUESTIONS:
        raise ValueError("invalid recovery budget")
    if type(question_batch) is not int or not 1 <= question_batch <= backend.max_questions:
        raise ValueError("invalid recovery batch")
    strategy, targets = plan_recovery(status, evidence, diagnostics,
                                      question_budget=question_budget)
    result = {"strategy": strategy, "status": "not_attempted", "question_budget": question_budget,
              "targets_planned": len(targets), "requests_attempted": 0,
              "questions_attempted": 0, "attempts": [], "evidence_candidates": [],
              "coverage": "targeted_recheck_only"}
    if not targets:
        return result
    result["status"] = "unresolved"
    for target in targets:
        lo, hi = target["char_start"], target["char_end"]
        if not 0 <= lo < hi <= len(text):
            raise ValueError("invalid recovery source offset")
        start, end = max(0, lo-CONTEXT_CHARS), min(len(text), hi+CONTEXT_CHARS)
        state = {"target": text[lo:hi], "before": text[start:lo], "after": text[hi:end]}
        questions = {
            "local_support": {"type": "noul", "instructions": instruction +
                "\nDoes this local source context contain substantive supporting evidence, rather than a background mention or an excluded event?"},
            "target_support": {"type": "noul", "instructions": instruction +
                "\nDoes the target passage itself provide substantive supporting evidence? Use before and after only to resolve context; do not attribute facts from those fields to target."},
        }
        attempt = {"char_start": lo, "char_end": hi, "context_start": start,
                   "context_end": end, "prior_passage_score": target["score"],
                   "prior_gate": target["gate"], "status": "failed"}
        result["attempts"].append(attempt)
        answers = {}
        try:
            batches = dispatch_batches(backend,state,questions,question_batch)
        except PayloadLimitError:
            attempt['status'] = result['status'] = 'skipped_payload_budget'
            break
        try:
            for batch in batches:
                result["requests_attempted"] += 1
                result["questions_attempted"] += len(batch)
                answers.update(validate_answers(batch, backend.predict_typed(state, batch)))
        except Exception:
            result["status"] = "failed"
            break
        local, score = answers["local_support"]["noul"], answers["target_support"]["noul"]
        accepted = local >= threshold and score >= threshold
        attempt.update(local_score=local, target_score=score,
                       status="candidate_found" if accepted else "unresolved")
        if accepted:
            result["evidence_candidates"].append({"char_start":lo, "char_end":hi,
                "text":text[lo:hi], "score":score, "local_score":local,
                "context_start":start, "context_end":end, "source":"targeted_recheck"})
            result["status"] = "candidate_found"
            break
    return result

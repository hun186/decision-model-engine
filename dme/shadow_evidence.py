"""Bounded shadow evidence refinement, independent of the baseline verdict."""
import hashlib
import json

from .evidence_probe import build_probe, decode_probe

MAX_SHADOW_PAIRS = 256


def refine(backend, window, instruction, *, threshold, question_batch, question_budget=None):
    """Inspect one selected source window. No change to baseline decisions.

    A failed or over-cap probe never substitutes synthetic evidence. Counters
    describe attempted requests/questions, including a failed call.
    """
    result = {"status": "unresolved", "coverage": "selected_window_only",
              "window_start": window.start, "window_end": window.end,
              "requests_attempted": 0, "questions_attempted": 0,
              "evidence_candidates": []}
    if not window.text.strip():
        result["status"] = "skipped_empty_window"
        return result
    try:
        probe = build_probe(window.text, instruction, mode="mixed", state_format="object")
    except ValueError:
        result["status"] = "skipped_probe_limits"
        return result
    if question_budget is not None and len(probe.questions) > question_budget:
        result['status'] = 'skipped_question_budget'
        return result
    width = min(question_batch, backend.max_questions)
    answers = {}
    questions = list(probe.questions.items())
    try:
        for i in range(0, len(questions), width):
            group = dict(questions[i:i+width])
            result["requests_attempted"] += 1
            result["questions_attempted"] += len(group)
            reply = backend.predict_typed(probe.state, group)
            if set(reply) != set(group):
                raise ValueError("unexpected evidence answers")
            answers.update(reply)
        decoded = decode_probe(probe, answers, threshold=threshold)
    except Exception:
        result["status"] = "failed"
        return result
    candidates = [{**c, "char_start": c["char_start"]+window.start,
                   "char_end": c["char_end"]+window.start}
                  for c in decoded["evidence_candidates"]]
    result.update(status=decoded["evidence_status"], overall_score=decoded["overall_score"],
                  evidence_candidates=candidates, best_choice=decoded["best_choice"],
                  choice_in_candidates=decoded["choice_in_candidates"])
    return result


def sample_negative(document_id, requirement_id, aspect_id, percent):
    """Deterministic pair sample independent of traversal and worker order."""
    identity = json.dumps([document_id, requirement_id, aspect_id],
                          ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    bucket = int.from_bytes(hashlib.sha256(identity).digest()[:8], "big") % 100
    return bucket < percent


def audit_windows(backend, ranked, instruction, *, threshold, question_batch,
                  max_windows, question_budget):
    """Bounded ranked-window audit; incomplete coverage is explicit."""
    attempted = []
    candidates = {}
    requests = questions = 0
    for baseline_score, window in ranked[:max_windows]:
        row = refine(backend, window, instruction, threshold=threshold,
                     question_batch=question_batch,
                     question_budget=question_budget-questions)
        requests += row["requests_attempted"]
        questions += row["questions_attempted"]
        row["baseline_window_score"] = baseline_score
        attempted.append(row)
        for candidate in row["evidence_candidates"]:
            # Overlap may yield identical spans with different scores.
            # Keep exact source coordinates; never concatenate fragments.
            key = (candidate["char_start"], candidate["char_end"])
            existing = candidates.get(key)
            if existing is None or candidate["score"] > existing["score"]:
                candidates[key] = {**candidate, "window_start": window.start,
                                   "window_end": window.end}
    completed = sum(row["status"] in ("candidate_found", "unresolved") for row in attempted)
    full = completed == len(ranked)
    failures = sum(row["status"] == "failed" for row in attempted)
    ordered = sorted(candidates.values(), key=lambda c: (-c["score"], c["char_start"], c["char_end"]))
    return {
        "status": "candidate_found" if ordered else "unresolved" if full else "incomplete",
        "coverage": "all_baseline_windows_checked" if full else "partial_window_audit",
        "baseline_windows": len(ranked), "windows_selected": len(attempted),
        "windows_completed": completed, "windows_failed": failures,
        "windows_not_selected": len(ranked)-len(attempted),
        "question_budget": question_budget,
        "requests_attempted": requests, "questions_attempted": questions,
        "evidence_candidates": ordered, "window_results": attempted,
    }

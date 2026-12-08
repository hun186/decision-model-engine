"""Bounded shadow evidence refinement, independent of the baseline verdict."""
import hashlib
import json

from .evidence_probe import build_probe, decode_probe, source_passages, MAX_CANDIDATES
from .chunks import Chunk
from .batch_dispatch import dispatch_batches, PayloadLimitError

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
    answers = {}
    try:
        groups = dispatch_batches(backend, probe.state, probe.questions, question_batch)
    except PayloadLimitError:
        result['status'] = 'skipped_payload_budget'
        return result
    try:
        for group in groups:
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
                  choice_in_candidates=decoded["choice_in_candidates"],
                  passage_scores=[{**c, "char_start": c["char_start"]+window.start,
                                   "char_end": c["char_end"]+window.start}
                                  for c in decoded["passage_scores"]])
    return result


def sample_negative(document_id, requirement_id, aspect_id, percent):
    """Deterministic pair sample independent of traversal and worker order."""
    identity = json.dumps([document_id, requirement_id, aspect_id],
                          ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    bucket = int.from_bytes(hashlib.sha256(identity).digest()[:8], "big") % 100
    return bucket < percent


def audit_windows(backend, ranked, instruction, *, threshold, question_batch,
                  max_windows, question_budget, grouped=False):
    """Bounded ranked-window audit; incomplete coverage is explicit."""
    attempted = []
    questions = 0
    for baseline_score, window in ranked[:max_windows]:
        inspect = refine_grouped if grouped else refine
        row = inspect(backend, window, instruction, threshold=threshold,
                      question_batch=question_batch,
                      question_budget=question_budget-questions)
        questions += row["questions_attempted"]
        row["baseline_window_score"] = baseline_score
        attempted.append(row)
    return summarize_audit(attempted, len(ranked), question_budget)


def summarize_audit(attempted, baseline_windows, question_budget):
    candidates = {}
    for row in attempted:
        for candidate in row["evidence_candidates"]:
            # Overlap may yield identical spans with different scores.
            # Keep exact source coordinates; never concatenate fragments.
            key = (candidate["char_start"], candidate["char_end"])
            existing = candidates.get(key)
            if existing is None or candidate["score"] > existing["score"]:
                candidates[key] = {**candidate, "window_start": row["window_start"],
                                   "window_end": row["window_end"]}
    completed = sum(row["status"] in ("candidate_found", "unresolved") and
                    row.get("coverage") != "partial_group_audit" for row in attempted)
    full = completed == baseline_windows
    failures = sum(row["status"] == "failed" or row.get("groups_failed", 0)>0 for row in attempted)
    ordered = sorted(candidates.values(), key=lambda c: (-c["score"], c["char_start"], c["char_end"]))
    return {
        "status": "candidate_found" if ordered else "unresolved" if full else "incomplete",
        "coverage": "all_baseline_windows_checked" if full else "partial_window_audit",
        "baseline_windows": baseline_windows, "windows_selected": len(attempted),
        "windows_completed": completed, "windows_failed": failures,
        "probes_completed": sum(row.get("groups_completed", int(row["status"] in ("candidate_found", "unresolved"))) for row in attempted),
        "windows_not_selected": baseline_windows-len(attempted),
        "question_budget": question_budget,
        "requests_attempted": sum(row["requests_attempted"] for row in attempted),
        "questions_attempted": sum(row["questions_attempted"] for row in attempted),
        "evidence_candidates": ordered, "window_results": attempted,
    }


def refine_grouped(backend, window, instruction, *, threshold, question_batch, question_budget):
    """Cover consecutive source passages within a finite per-pair question budget.

    Every attempted group costs two overhead questions (overall and choice).
    Group-local scores are not global verdicts. Missing ranges remain explicit.
    """
    passages = source_passages(window.text)
    if not passages:
        return refine(backend, window, instruction, threshold=threshold,
                      question_batch=question_batch, question_budget=question_budget)
    results = []
    candidates = []
    requests = questions = cursor = checked = failures = 0
    while cursor < len(passages):
        width = min(MAX_CANDIDATES, len(passages)-cursor, question_budget-questions-2)
        if width < 1:
            break
        lo, hi = passages[cursor].start, passages[cursor+width-1].end
        group = Chunk(window.start+lo, window.start+hi, window.text[lo:hi])
        row = refine(backend, group, instruction, threshold=threshold,
                     question_batch=question_batch, question_budget=question_budget-questions)
        row["passage_count"] = width
        row["first_passage_index"] = cursor
        results.append(row)
        requests += row["requests_attempted"]
        questions += row["questions_attempted"]
        if row["status"] in ("candidate_found", "unresolved"):
            checked += width
            candidates.extend({**c, "group_start":group.start, "group_end":group.end}
                              for c in row["evidence_candidates"])
        failures += int(row["status"] == "failed")
        cursor += width
        # Do not keep dispatching after a malformed response or failed group.
        if row["status"] not in ("candidate_found", "unresolved"):
            break
    full = checked == len(passages)
    return {"status":"candidate_found" if candidates else "unresolved" if full else "incomplete",
            "coverage":"all_passage_groups_checked" if full else "partial_group_audit",
            "window_start":window.start,"window_end":window.end,
            "passages_total":len(passages),"passages_checked":checked,
            "passages_not_checked":len(passages)-checked,"groups_failed":failures,
            "groups_completed":sum(row["status"] in ("candidate_found","unresolved") for row in results),
            "requests_attempted":requests,"questions_attempted":questions,
            "evidence_candidates":sorted(candidates,key=lambda c:(-c["score"],c["char_start"])),
            "group_results":results}

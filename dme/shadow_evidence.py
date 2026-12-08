"""Bounded shadow evidence refinement, independent of the baseline verdict."""
from .evidence_probe import build_probe, decode_probe, MAX_CANDIDATES

MAX_SHADOW_PAIRS = 256


def refine(backend, window, instruction, *, threshold, question_batch):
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

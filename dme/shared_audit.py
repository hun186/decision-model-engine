"""Opt-in shared-window audit planning for one document.

Reserve per-pair question budgets before dispatch. Failed shared batches do
not free reserved budget or trigger retries. Window ordering/provenance remain
pair-local even when physical dispatch is grouped by common source window.
"""
from .evidence_probe import build_probe
from .shadow_evidence import summarize_audit
from .shared_evidence import MAX_SHARED_PROBES, run_shared_probes


def audit_shared_windows(backend, tasks, *, threshold, question_batch,
                         max_windows, question_budget):
    planned = []
    groups = {}
    for ranked, instruction in tasks:
        rows = []
        remaining = question_budget
        planned.append(rows)
        for score, window in ranked[:max_windows]:
            row = {"status": "skipped_empty_window", "coverage": "selected_window_only",
                   "window_start": window.start, "window_end": window.end,
                   "baseline_window_score": score, "requests_attempted": 0,
                   "questions_attempted": 0, "evidence_candidates": []}
            rows.append(row)
            if not window.text.strip():
                continue
            try:
                probe = build_probe(window.text, instruction, mode="mixed", state_format="object")
            except ValueError:
                row["status"] = "skipped_probe_limits"
                continue
            cost = len(probe.questions)
            if cost > remaining:
                row["status"] = "skipped_question_budget"
                continue
            remaining -= cost
            key = (window.start, window.end, window.text)
            groups.setdefault(key, []).append((row, instruction))
    calls = questions = 0
    for (start, end, text), group in groups.items():
        for i in range(0, len(group), MAX_SHARED_PROBES):
            batch = group[i:i+MAX_SHARED_PROBES]
            result = run_shared_probes(backend, text, [instruction for _, instruction in batch],
                                       question_batch=question_batch, threshold=threshold)
            calls += result["requests_attempted"]
            questions += result["questions_attempted"]
            for (row, _), decoded in zip(batch, result["results"]):
                row.update({k: v for k, v in decoded.items() if k != "probe_index"})
                row["evidence_candidates"] = [
                    {**c, "char_start": c["char_start"]+start, "char_end": c["char_end"]+start}
                    for c in row["evidence_candidates"]]
                if "passage_scores" in row:
                    row["passage_scores"] = [
                        {**c, "char_start": c["char_start"]+start, "char_end": c["char_end"]+start}
                        for c in row["passage_scores"]]
    audits = []
    for (ranked, _), rows in zip(tasks, planned):
        audit = summarize_audit(rows, len(ranked), question_budget)
        # Pair-local counts are physical batch touches, not additive across pairs.
        audit["request_accounting"] = "shared_batch_touches"
        audits.append(audit)
    return audits, calls, questions

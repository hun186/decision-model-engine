"""Observational evidence diagnosis; never changes baseline classification."""
from collections import Counter


def _leaves(evidence):
    if "group_results" in evidence:
        for row in evidence["group_results"]:
            yield from _leaves(row)
    elif "window_results" in evidence:
        for row in evidence["window_results"]:
            yield from _leaves(row)
    else:
        yield evidence


def diagnose_evidence(status, evidence):
    """Distinguish gate suppression, low passage scores and missing coverage.

    Counts are probe observations, not unique source spans (overlap allowed).
    A low model score does not establish that a passage is actually irrelevant.
    """
    counts = Counter()
    leaves = list(_leaves(evidence))
    for row in leaves:
        scores = row.get("passage_scores")
        if scores is None:
            counts["unobserved_probes"] += 1
            continue
        counts["completed_probes"] += 1
        for score in scores:
            counts[score["gate"]] += 1
    candidates = bool(evidence.get("evidence_candidates"))
    incomplete = (evidence.get("coverage") != "all_baseline_windows_checked")
    if candidates:
        outcome = "candidate_found"
    elif incomplete or counts["unobserved_probes"] or not counts["completed_probes"]:
        outcome = "coverage_or_observation_incomplete"
    elif counts["overall_below_threshold"]:
        outcome = "overall_gate_suppression_observed"
    else:
        outcome = "no_passage_above_threshold"
    return {
        "outcome": outcome,
        "baseline_status": status,
        "complete_window_coverage": not incomplete,
        "completed_probes": counts["completed_probes"],
        "unobserved_probes": counts["unobserved_probes"],
        "accepted_passage_observations": counts["accepted"],
        "overall_suppressed_passage_observations": counts["overall_below_threshold"],
        "below_threshold_passage_observations": counts["passage_below_threshold"],
        "baseline_relevant_without_candidates": status == "relevant" and not candidates,
    }

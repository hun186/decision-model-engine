"""Shared dispatch for bounded consecutive passage groups, shadow only."""
from .evidence_probe import build_probe, source_passages, MAX_CANDIDATES
from .shared_evidence import MAX_SHARED_PROBES, run_shared_probes
from .shadow_evidence import summarize_audit


def audit_shared_grouped(backend, tasks, *, threshold, question_batch,
                         max_windows, question_budget):
    """Reserve full costs in ranked order; dispatch identical groups together.

    A failure does not release reserved budget or retry a group. Other planned
    groups can complete, unlike the sequential grouped mode's within-window
    stop-on-failure. Coverage records only successfully decoded passages.
    """
    plans = []
    dispatch = {}
    for ranked, instruction in tasks:
        windows = []
        remaining = question_budget
        plans.append(windows)
        for baseline_score, window in ranked[:max_windows]:
            passages = source_passages(window.text)
            groups = []
            row = {"window_start":window.start, "window_end":window.end,
                   "baseline_window_score":baseline_score,
                   "passages_total":len(passages), "group_results":groups}
            windows.append(row)
            cursor = 0
            while cursor < len(passages):
                width = min(MAX_CANDIDATES,len(passages)-cursor,remaining-2)
                if width < 1:
                    break
                lo, hi = passages[cursor].start, passages[cursor+width-1].end
                source = window.text[lo:hi]
                group = {"window_start":window.start+lo,"window_end":window.start+hi,
                         "first_passage_index":cursor,"passage_count":width,
                         "coverage":"selected_window_only","status":"skipped_probe_limits",
                         "requests_attempted":0,"questions_attempted":0,"evidence_candidates":[]}
                groups.append(group)
                try:
                    probe = build_probe(source,instruction,mode="mixed",state_format="object")
                except ValueError:
                    break
                cost = len(probe.questions)
                if cost > remaining or cost != width+2:
                    break
                remaining -= cost
                key = (group["window_start"],group["window_end"],source)
                dispatch.setdefault(key,[]).append((group,instruction))
                cursor += width
    calls = questions = 0
    for (start,end,source), items in dispatch.items():
        for i in range(0,len(items),MAX_SHARED_PROBES):
            batch = items[i:i+MAX_SHARED_PROBES]
            result = run_shared_probes(backend,source,[instruction for _,instruction in batch],
                                       question_batch=question_batch,threshold=threshold)
            calls += result["requests_attempted"]
            questions += result["questions_attempted"]
            for (group,_), decoded in zip(batch,result["results"]):
                group.update({k:v for k,v in decoded.items() if k!="probe_index"})
                for field in ("evidence_candidates","passage_scores"):
                    if field in group:
                        group[field] = [{**c,"char_start":c["char_start"]+start,
                                        "char_end":c["char_end"]+start} for c in group[field]]
    audits = []
    for (ranked,_), windows in zip(tasks,plans):
        for row in windows:
            groups = row["group_results"]
            successful = [g for g in groups if g["status"] in ("candidate_found","unresolved")]
            checked = sum(g["passage_count"] for g in successful)
            full = row["passages_total"] > 0 and checked == row["passages_total"]
            candidates = sorted(({**c,"group_start":g["window_start"],"group_end":g["window_end"]}
                                 for g in successful for c in g["evidence_candidates"]),
                                key=lambda c:(-c["score"],c["char_start"]))
            row.update(status="candidate_found" if candidates else "unresolved" if full else "incomplete",
                       coverage="all_passage_groups_checked" if full else "partial_group_audit",
                       passages_checked=checked,passages_not_checked=row["passages_total"]-checked,
                       groups_failed=sum(g["status"]=="failed" for g in groups),
                       groups_completed=len(successful),
                       requests_attempted=sum(g["requests_attempted"] for g in groups),
                       questions_attempted=sum(g["questions_attempted"] for g in groups),
                       evidence_candidates=candidates)
        audit = summarize_audit(windows,len(ranked),question_budget)
        audit["request_accounting"] = "shared_batch_touches"
        audits.append(audit)
    return audits,calls,questions

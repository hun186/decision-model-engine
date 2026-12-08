"""Deterministic, offline evidence strategy advisory.

Structure can identify capacity constraints, not semantic quality or the
optimal policy. Explicit evidence-off is always respected.
"""
from .chunks import Chunk, split_text
from .evidence_probe import source_passages, MAX_CANDIDATES


def advise_strategy(req):
    """Recommend one compatible mode for all documents; no inference.

    Inspect every baseline window because its eventual ranking is unknown.
    Counts include overlapping windows, and coverage estimates assume no
    provider failure. Do not raise user-selected window/question budgets.
    """
    aspects=sum(len(r.aspects) for r in req.requirements)
    docs=[]
    for doc in req.documents:
        windows=(split_text(doc.text,req.chunk_chars,req.chunk_overlap)
                 if req.document_mode=="chunked" else [Chunk(0,len(doc.text),doc.text)])
        counts=[len(source_passages(w.text)) for w in windows]
        nonempty=[n for n in counts if n]
        # Full grouped coverage costs one question per passage plus two
        # overhead questions per group, before payload-budget constraints.
        full_cost=sum(n+2*((n+MAX_CANDIDATES-1)//MAX_CANDIDATES) for n in nonempty)
        docs.append({"window_count":len(counts),"max_passages_per_window":max(counts),
                     "empty_windows":len(counts)-len(nonempty),
                     "full_grouped_questions_per_pair":full_cost,
                     "full_window_budget_possible":len(counts)<=req.audit_max_windows,
                     "full_question_budget_possible":full_cost<=req.audit_question_budget,
                     "full_structural_coverage_possible":bool(nonempty) and len(nonempty)==len(counts)
                         and len(counts)<=req.audit_max_windows and full_cost<=req.audit_question_budget})
    grouped=any(d["max_passages_per_window"]>MAX_CANDIDATES for d in docs)
    shared=aspects>1
    requested=req.evidence_mode
    if requested in ("off","shadow"):
        mode=requested
        reason="preserve_explicit_scope"
    else:
        mode=("shadow_shared_grouped" if grouped and shared else
              "shadow_grouped" if grouped else "shadow_shared" if shared else "shadow_audit")
        reason="structural_capacity_and_reuse"
    return {"status":"advisory","automatic_activation":False,
            "requested_mode":requested,"recommended_mode":mode,"reason":reason,
            "aspects_per_document":aspects,"document_count":len(docs),
            "requires_grouping":grouped,"has_multiple_aspects":shared,
            "audit_max_windows":req.audit_max_windows,
            "audit_question_budget":req.audit_question_budget,
            "recovery_question_budget":req.recovery_question_budget,
            "documents":docs,
            "limitations":["structural estimate only; actual ranked windows unknown",
                           "payload and provider limits can reduce coverage",
                           "no quality or latency guarantee; no automatic mode change"]}

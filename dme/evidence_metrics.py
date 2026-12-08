"""Evaluate exact source evidence separately from classification quality."""
from collections import Counter

from .benchmark import flatten, evaluate
from .core import MatchRequest


def span(text, row):
    lo, hi = row["char_start"], row["char_end"]
    if type(lo) is not int or type(hi) is not int or not 0 <= lo < hi <= len(text):
        raise ValueError("invalid evidence offsets")
    if row["text"] != text[lo:hi]:
        raise ValueError("evidence text does not match source")
    return lo, hi


def union(intervals):
    out = []
    for lo, hi in sorted(intervals):
        if out and lo <= out[-1][1]:
            out[-1] = (out[-1][0], max(hi, out[-1][1]))
        else:
            out.append((lo, hi))
    return out


def length(intervals):
    return sum(hi-lo for lo, hi in intervals)


def intersection(a, b):
    i = j = total = 0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        total += max(0, hi-lo)
        if a[i][1] <= b[j][1]:
            i += 1
        else:
            j += 1
    return total


def ratio(a,b):
    return a/b if b else None


def validate_gold(data, gold):
    req = MatchRequest.model_validate(data)
    documents = {d.id: d.text for d in req.documents}
    expected = {r.id: {a.id for a in r.aspects} for r in req.requirements}
    if set(gold) != set(documents):
        raise ValueError("gold document universe mismatch")
    labels = {}
    for d, text in documents.items():
        if set(gold[d]) != set(expected):
            raise ValueError("gold requirement universe mismatch")
        for r, aspects in expected.items():
            if set(gold[d][r]) != aspects:
                raise ValueError("gold aspect universe mismatch")
            for a in aspects:
                rows = gold[d][r][a]
                if not isinstance(rows, list):
                    raise ValueError("gold spans must be explicit lists")
                intervals = sorted(span(text, row) for row in rows)
                if any(x[1] > y[0] for x,y in zip(intervals, intervals[1:])):
                    raise ValueError("gold spans must not overlap or duplicate")
                labels[d,r,a] = intervals
    return documents, labels


def evaluate_evidence(result, data, gold, *, source="passage"):
    """Micro character metrics and gold span recovery; missing predictions count."""
    if source not in ("baseline", "passage", "recovery", "combined"):
        raise ValueError("invalid evidence source")
    documents, labels = validate_gold(data, gold)
    rows = flatten(result)
    if set(rows) != set(labels) or result["pairs"] != len(labels):
        raise ValueError("result pair universe mismatch")
    classification_gold = {d: {} for d in documents}
    total_gold = total_pred = total_overlap = 0
    spans = half = full = 0
    negative_pairs = negative_with_evidence = missed_positive_pairs = 0
    recoveries_on_baseline_negative = 0
    statuses = Counter()
    for key, expected in labels.items():
        d,r,a = key
        decision = rows[key]
        if decision["status"] not in ("relevant","not_relevant","uncertain"):
            raise ValueError("invalid verdict")
        if expected:
            classification_gold[d].setdefault(r, []).append(a)
        if source == "passage":
            block = decision.get("passage_evidence", {})
            predicted = block.get("evidence_candidates", [])
            statuses[block.get("status","not_requested")] += 1
        elif source == "recovery":
            block = decision.get("evidence_recovery", {})
            predicted = block.get("evidence_candidates", [])
            statuses[block.get("status","not_requested")] += 1
        elif source == "combined":
            initial = decision.get("passage_evidence", {})
            recovery = decision.get("evidence_recovery", {})
            predicted = initial.get("evidence_candidates", []) + recovery.get("evidence_candidates", [])
            statuses["present" if predicted else "absent"] += 1
        else:
            predicted = decision.get("evidence_candidates", [])
            statuses["present" if predicted else "absent"] += 1
        predicted_union = union(span(documents[d], c) for c in predicted)
        gold_union = union(expected)
        total_gold += length(gold_union)
        total_pred += length(predicted_union)
        total_overlap += intersection(gold_union, predicted_union)
        for interval in expected:
            covered = intersection([interval], predicted_union)
            size = interval[1]-interval[0]
            spans += 1
            half += int(covered*2 >= size)
            full += int(covered == size)
        if not expected:
            negative_pairs += 1
            negative_with_evidence += int(bool(predicted_union))
        else:
            missed_positive_pairs += int(intersection(gold_union,predicted_union)==0)
            recoveries_on_baseline_negative += int(decision["status"]=="not_relevant" and
                                                   intersection(gold_union,predicted_union)>0)
    return {
        "classification": evaluate(result, classification_gold),
        "evidence_source": source, "gold_chars": total_gold, "predicted_chars": total_pred,
        "overlap_chars": total_overlap, "character_precision": ratio(total_overlap,total_pred),
        "character_recall": ratio(total_overlap,total_gold),
        "character_f1": ratio(2*total_overlap,total_gold+total_pred),
        "gold_spans": spans, "gold_spans_at_least_half_covered": half,
        "gold_spans_fully_covered": full,
        "span_recall_at_half_coverage": ratio(half,spans),
        "span_recall_at_full_coverage": ratio(full,spans),
        "negative_pairs": negative_pairs, "negative_pairs_with_evidence": negative_with_evidence,
        "positive_pairs_without_overlap": missed_positive_pairs,
        "baseline_negative_positive_pairs_with_gold_overlap": recoveries_on_baseline_negative,
        "evidence_status_counts": dict(statuses),
    }


def evaluate_recovery_gain(result, data, gold):
    """Measure incremental source overlap separately from baseline verdicts.

    Union-based difference counts only newly covered gold characters; repeated
    evidence from overlapping probes cannot inflate gain. Negative pair
    additions are reported independently of model score or original verdict.
    """
    documents, labels = validate_gold(data, gold)
    initial = evaluate_evidence(result,data,gold,source="passage")
    recovery = evaluate_evidence(result,data,gold,source="recovery")
    combined = evaluate_evidence(result,data,gold,source="combined")
    restored = new_negative = 0
    for key, row in flatten(result).items():
        expected = union(labels[key])
        text = documents[key[0]]
        before = union(span(text,c) for c in row.get("passage_evidence",{}).get("evidence_candidates",[]))
        after = union(before + [span(text,c) for c in row.get("evidence_recovery",{}).get("evidence_candidates",[])])
        if expected:
            restored += int(intersection(expected,before)==0 and intersection(expected,after)>0)
        else:
            new_negative += int(not before and bool(after))
    added = combined["predicted_chars"]-initial["predicted_chars"]
    overlap = combined["overlap_chars"]-initial["overlap_chars"]
    return {"initial":initial,"recovery":recovery,"combined":combined,
            "new_predicted_chars":added,"new_gold_overlap_chars":overlap,
            "new_non_gold_chars":added-overlap,
            "incremental_character_precision":ratio(overlap,added),
            "positive_pairs_restored":restored,"new_negative_pairs_with_evidence":new_negative}

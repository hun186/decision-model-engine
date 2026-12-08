"""Explicit operator-run two-axis benchmark; not a service admission controller."""
import argparse
import json
import math
from pathlib import Path

from .benchmark import evaluate, flatten, write_report
from .core import MatchRequest, configured_backend, match


def run_matrix(data, gold, backend, widths, batches, *, save=None):
    plan = MatchRequest.model_validate({**data, "question_batch": 1})
    universe = {(d.id, r.id, a.id) for d in plan.documents
                for r in plan.requirements for a in r.aspects}
    expected = {(d, r, a) for d, rs in gold.items() for r, aa in rs.items() for a in aa}
    if set(gold) != {d.id for d in plan.documents} or not expected <= universe:
        raise ValueError("gold/result mismatch")
    if (not widths or not batches or widths[0] != 1 or batches[0] != 1
            or any(type(w) is not int or not 1 <= w <= 16 for w in widths)
            or any(type(b) is not int or not 1 <= b <= 100 for b in batches)
            or len(set(widths)) != len(widths) or len(set(batches)) != len(batches)):
        raise ValueError("invalid matrix; each axis must start at 1 with unique widths")
    aspects = sum(len(r.aspects) for r in plan.requirements)
    report = []
    baseline = None
    for width in widths:
        for batch in batches:
            row = {"document_concurrency": width, "question_batch": batch,
                   "model": getattr(backend, "model", None), "planned_pairs": len(universe)}
            if width > len(plan.documents) or batch > aspects:
                row["status"] = "unsupported_fixture_width"
            elif batch > backend.max_questions or (width > 1 and
                    getattr(backend, "supports_parallel_documents", False) is not True):
                row["status"] = "unsupported_backend_width"
            else:
                try:
                    req = MatchRequest.model_validate({**data, "question_batch": batch})
                    result = match(req, backend, document_concurrency=width,
                                   collect_document_timing=True)
                    pairs = flatten(result)
                    if set(pairs) != universe or result["pairs"] != len(universe):
                        raise ValueError("pair universe mismatch")
                    if baseline is None and width == batch == 1:
                        baseline = pairs
                    durations = sorted(result["document_service_seconds"])
                    row.update(status="completed", metrics=evaluate(result, gold),
                               requests=result["requests"],
                               evaluated_window_pairs=result["evaluated_window_pairs"],
                               elapsed_seconds=result["elapsed_seconds"],
                               decisions_per_second=len(pairs) / max(result["elapsed_seconds"], 1e-9),
                               document_service_p95_seconds=durations[math.ceil(.95*len(durations))-1],
                               agreement_to_serial=(sum(pairs[k]["status"] == baseline[k]["status"]
                                                         for k in pairs) / len(pairs)
                                                    if baseline is not None else None))
                except Exception as exc:
                    row.update(status="failed", error_type=type(exc).__name__)
            report.append(row)
            if save:
                save(report)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend", choices=("kev", "clef"), required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--gold", required=True)
    p.add_argument("--widths", default="1,2")
    p.add_argument("--batches", default="1,5")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    data = json.loads(Path(a.data).read_text(encoding="utf-8"))
    gold = json.loads(Path(a.gold).read_text(encoding="utf-8"))
    widths = [int(x) for x in a.widths.split(",")]
    batches = [int(x) for x in a.batches.split(",")]
    backend = configured_backend(a.backend)
    try:
        rows = run_matrix(data, gold, backend, widths, batches, save=lambda r: write_report(a.out, r))
    finally:
        backend.close()
    if any(r["status"] != "completed" for r in rows):
        raise SystemExit(2)


if __name__ == "__main__":
    main()

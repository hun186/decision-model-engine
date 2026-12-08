"""Operator-run synthetic comparison of evidence modes and state formats."""
from __future__ import annotations

import argparse
import json
import time

from .core import configured_backend
from .evidence_probe import build_probe, decode_probe

TEXT = "日本政府宣布擴建離岸風力發電設施。\n政府將增加資料中心電力供應。\n農業部門維持原有灌溉計畫。"
INSTRUCTIONS = "是否涉及能源建設或電力供應？"
EXPECTED = {"p01", "p02"}


def compare(backend, *, repeat=1):
    if type(repeat) is not int or not 1 <= repeat <= 10:
        raise ValueError("repeat must be in 1..10")
    report = []
    for round_id in range(1, repeat + 1):
        for state_format in ("object", "json_string"):
            for mode in ("choice", "multi_noul", "mixed"):
                probe = build_probe(TEXT, INSTRUCTIONS, mode=mode, state_format=state_format)
                row = {"round": round_id, "model": backend.model, "mode": mode,
                       "state_format": state_format, "question_count": len(probe.questions)}
                start = time.perf_counter()
                try:
                    if len(probe.questions) > backend.max_questions:
                        row["status"] = "unsupported"
                    else:
                        result = decode_probe(probe, backend.predict_typed(probe.state, probe.questions))
                        found = {c["passage_id"] for c in result["evidence_candidates"]}
                        row.update(status="completed", result=result,
                                   overall_expected_direction=result["overall_score"] >= .8,
                                   evidence_false_positives=sorted(found - EXPECTED),
                                   evidence_missing=sorted(EXPECTED - found))
                except Exception as exc:
                    row.update(status="failed", error_type=type(exc).__name__)
                row["elapsed_seconds"] = time.perf_counter() - start
                report.append(row)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", choices=("kev", "clef"), required=True)
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args()
    if not 1 <= args.repeat <= 10:
        parser.error("repeat must be 1..10")
    backend = configured_backend(args.backend)
    try:
        result = compare(backend, repeat=args.repeat)
    finally:
        backend.close()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if any(row["status"] != "completed" for row in result):
        raise SystemExit(2)


if __name__ == "__main__":
    main()

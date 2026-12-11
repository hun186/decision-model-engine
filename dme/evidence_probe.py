"""Experimental shared-state evidence selection; source offsets are deterministic."""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass

from .chunks import Chunk

MAX_CANDIDATES = 25  # common choice limit: 26 including explicit none


@dataclass(frozen=True)
class EvidenceProbe:
    state: str | dict[str, str]
    questions: dict
    candidates: dict[str, Chunk]


def source_passages(text: str) -> list[Chunk]:
    """Same deterministic sentence/line boundaries as the original probe."""
    ends = [m.end() for m in re.finditer(r"[。！？!?]+|\r?\n+", text)]
    if not ends or ends[-1] != len(text):
        ends.append(len(text))
    passages = []
    start = 0
    for end in ends:
        part = text[start:end]
        if part.strip():
            passages.append(Chunk(start, end, part))
        start = end
    return passages


def build_probe(text: str, instructions: str, *, mode: str = "choice",
                state_format: str = "json_string") -> EvidenceProbe:
    if not text.strip() or not instructions.strip():
        raise ValueError("empty source or instructions")
    if len(text) > 24000 or len(instructions) > 12000:
        raise ValueError("experimental probe input limit")
    if mode not in ("choice", "multi_noul", "mixed"):
        raise ValueError("unsupported evidence probe mode")
    if state_format not in ("json_string", "object"):
        raise ValueError("unsupported evidence state format")
    candidates = {f"p{i+1:02d}": chunk for i, chunk in enumerate(source_passages(text))}
    if len(candidates) > MAX_CANDIDATES:
        raise ValueError("candidate limit exceeded; explicit grouped probe required")
    numbered = {key: c.text for key, c in candidates.items()}
    state = numbered if state_format == "object" else json.dumps(numbered, ensure_ascii=False)
    questions = {"overall": {"type": "noul", "instructions": instructions}}
    if mode in ("choice", "mixed"):
        options = {key: f"Original passage {key}" for key in candidates}
        options["none"] = "No listed passage provides substantive evidence"
        questions["evidence"] = {
            "type": "choice",
            "instructions": instructions + "\nSelect the single strongest supporting passage by ID; select none if no passage supports the criterion.",
            "criteria": options,
        }
    if mode in ("multi_noul", "mixed"):
        for key in candidates:
            questions[key] = {"type": "noul", "instructions": instructions +
                              f"\nDoes passage {key} itself provide substantive supporting evidence? Use surrounding passages only as context."}
    return EvidenceProbe(state, questions, candidates)


def probability(value) -> float:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not 0 <= value <= 1 or not math.isfinite(value)):
        raise ValueError("invalid probability")
    return float(value)


def validate_answers(questions: dict, answers: dict) -> dict:
    if not isinstance(answers, dict) or set(answers) != set(questions):
        raise ValueError("incomplete or unexpected answers")
    normalized = {}
    for key, q in questions.items():
        a = answers[key]
        if not isinstance(a, dict) or a.get("type") != q["type"]:
            raise ValueError("answer type mismatch")
        if q["type"] == "noul":
            normalized[key] = {"type": "noul", "noul": probability(a.get("noul"))}
        elif q["type"] == "choice":
            probs = a.get("probabilities")
            if not isinstance(probs, dict) or set(probs) != set(q["criteria"]):
                raise ValueError("unexpected choice options")
            probs = {k: probability(v) for k, v in probs.items()}
            winner = a.get("choice")
            if not isinstance(winner, str) or winner not in probs:
                raise ValueError("invalid choice")
            # Small tolerance for provider rounding; not a confidence calibration.
            if abs(sum(probs.values()) - 1) > 0.005 or probs[winner] + 0.0001 < max(probs.values()):
                raise ValueError("inconsistent choice distribution")
            normalized[key] = {"type": "choice", "choice": winner,
                               "probabilities": probs, "confidence": probability(a.get("confidence"))}
        else:
            raise ValueError("unsupported question type")
    return normalized


def decode_probe(probe: EvidenceProbe, answers: dict, *, threshold: float = .8) -> dict:
    threshold = probability(threshold)
    if threshold <= .5:
        raise ValueError("threshold must exceed .5")
    a = validate_answers(probe.questions, answers)
    overall = a["overall"]["noul"]
    candidates = []
    has_choice = "evidence" in a
    has_multi = all(key in a for key in probe.candidates)
    if has_multi:
        scores = [(key, a[key]["noul"]) for key in probe.candidates]
        method = "mixed" if has_choice else "multi_noul"
    elif has_choice:
        choice = a["evidence"]
        selected = choice["choice"]
        scores = [(selected, choice["probabilities"][selected])] if selected != "none" else []
        method = "choice"
    else:
        raise ValueError("no evidence questions")

    passage_scores = []
    for key, score in sorted(scores, key=lambda pair: (-pair[1], probe.candidates[pair[0]].start)):
        chunk = probe.candidates[key]
        passage_scores.append({"passage_id": key, "char_start": chunk.start,
                               "char_end": chunk.end, "score": score,
                               "gate": "accepted" if overall >= threshold and score >= threshold else
                               "overall_below_threshold" if score >= threshold else
                               "passage_below_threshold"})
        if overall >= threshold and score >= threshold:
            chunk = probe.candidates[key]
            candidates.append({"passage_id": key, "char_start": chunk.start, "char_end": chunk.end,
                               "text": chunk.text, "score": score})
    result = {"overall_score": overall, "evidence_method": method,
              "evidence_status": "candidate_found" if candidates else "unresolved",
              "evidence_candidates": candidates, "answers": a}
    if has_multi:
        result["passage_scores"] = passage_scores
    if method == "mixed":
        # Choice is a relative best-passage decision, not an independent binary
        # probability. Keep it distinct from multi-noul candidate selection.
        result["best_choice"] = a["evidence"]
        selected = a["evidence"]["choice"]
        result["choice_in_candidates"] = (selected in {c["passage_id"] for c in candidates}
                                          if selected != "none" else None)
    return result

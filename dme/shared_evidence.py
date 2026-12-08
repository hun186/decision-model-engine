"""Experimental cross-requirement packing over one identical source window.

No automatic policy change; operator integration must retain per-pair budgets.
Physical batch counts are separate from logical probe accounting.
"""
from .evidence_probe import build_probe, decode_probe, validate_answers
from .batch_dispatch import dispatch_batches, PayloadLimitError

MAX_SHARED_PROBES = 64


def run_shared_probes(backend, text, instructions, *, question_batch, threshold=.8):
    """Execute mixed probes over a shared numbered state, returning local offsets.

    A malformed/failed physical batch invalidates every probe touched by that
    batch. No partial result or retry for these probes; unrelated probes remain
    eligible. Renamed question IDs do not alter instructions or choice criteria.
    This is an experimental primitive: model score parity is not assumed.
    """
    if not 1 <= len(instructions) <= MAX_SHARED_PROBES:
        raise ValueError("shared probe count outside limit")
    if type(question_batch) is not int or not 1 <= question_batch <= backend.max_questions:
        raise ValueError("question batch outside backend limit")
    probes = [build_probe(text, instruction, mode="mixed", state_format="object")
              for instruction in instructions]
    state = probes[0].state
    if any(probe.state != state for probe in probes):
        raise ValueError("shared state mismatch")
    pending = [(i, key, f"r{i:03d}_{key}", q)
               for i, probe in enumerate(probes) for key, q in probe.questions.items()]
    answers = [{} for _ in probes]
    counts = [0 for _ in probes]
    touches = [0 for _ in probes]
    failed = set()
    requests = questions = 0
    indexed = {item[2]:item for item in pending}
    try:
        batches = dispatch_batches(backend,state,{item[2]:item[3] for item in pending},question_batch)
    except PayloadLimitError:
        return {'requests_attempted':0,'questions_attempted':0,'probes_failed':0,
                'results':[{'probe_index':i,'questions_attempted':0,'requests_attempted':0,
                            'status':'skipped_payload_budget','evidence_candidates':[]} for i in range(len(probes))]}
    for batch in batches:
        group = [indexed[key] for key in batch if indexed[key][0] not in failed]
        if not group:
            continue
        payload = {remote: q for _, _, remote, q in group}
        requests += 1
        questions += len(payload)
        for i in {item[0] for item in group}:
            touches[i] += 1
        for i, _, _, _ in group:
            counts[i] += 1
        try:
            reply = validate_answers(payload, backend.predict_typed(state, payload))
        except Exception:
            failed.update(i for i, _, _, _ in group)
            continue
        for i, key, remote, _ in group:
            answers[i][key] = reply[remote]
    rows = []
    for i, probe in enumerate(probes):
        row = {"probe_index": i, "questions_attempted": counts[i],
               "requests_attempted": touches[i],
               "status": "failed", "evidence_candidates": []}
        if i not in failed:
            try:
                decoded = decode_probe(probe, answers[i], threshold=threshold)
                row.update(status=decoded["evidence_status"],
                           overall_score=decoded["overall_score"],
                           evidence_candidates=decoded["evidence_candidates"],
                           passage_scores=decoded["passage_scores"],
                           best_choice=decoded["best_choice"],
                           choice_in_candidates=decoded["choice_in_candidates"])
            except ValueError:
                pass
        rows.append(row)
    return {"requests_attempted": requests, "questions_attempted": questions,
            "probes_failed": sum(row["status"] == "failed" for row in rows),
            "results": rows}

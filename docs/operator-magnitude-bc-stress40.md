# Operator B/C stress40 evidence checkpoint (2026-12-08)

Operator supplied dme-stress-40-magnitude-kev-B-result.json, -B-evaluation.json, -C-result.json, -C-evaluation.json. Both report identical input SHA-256 524b11b28737f4937c91f76a960282c00cb6a23954796c047136557e7bef09c0, same requested Kev merged Q4_K_S model, 40 requirement pairs, four windows, batch20, 160 selection window-pairs. Model artifact digest, GPU/SSD residence, exact runtime revision, and controlled repeats remain unverified.

| Metric | A native BF16 (prior) | B separate | C joint |
|---|---:|---:|---:|
| TP/FP/FN/TN | 19/5/1/15 | 20/3/0/17 | 9/2/11/18 |
| Classification F1 | .863636 | .930233 | .580645 |
| Evidence character P/R/F1 | .6141/.6526/.6328 | .024405/.483732/.046466 | .164470/.483732/.245478 |
| Complete gold spans (22) | 13 | 9 | 9 |
| Candidate-bearing negative pairs (20) | 0 | 20 | 2 |
| Requests | 288 | 16 | 8 |
| Elapsed seconds | 221.3184 | 282.4427 | 199.6204 |

B reports 185 candidate spans, 41426 predicted characters, 1011 overlap; C 40 spans, 6147 predicted characters, 1011 overlap. Both have 9/22 full gold spans. B reports 105078 prompt + 4312 completion = 109390 tokens; C 53336 + 4665 = 58001, all calls with usage. B classification unchanged relative to the prior categorical baseline. B window disagreements 29; C 0 is not evidence of accuracy.

Recomputed from raw window_results, the counts of nonempty selected ID lists for each of the eight selection batches, in window then requirement-batch order: B [9,0,0,0,0,0,0,20], C [9,0,0,0,0,0,0,2]. B last batch 15/20 identical eight-ID sets. Both first batch CR01 and CR02 same six IDs, including off-topic passages. CR10–20 positive gold pairs lack evidence in both. This supports a batch-level semantic failure hypothesis, not proof of root cause (precision, prompt, model, batch and task representation are confounded). A has unequal model/hardware/protocol and audit semantics, so latency is descriptive.

D #52 is an experimental candidate: independent classification and evidence batch, fixed sweep, heuristic split and per-target boolean verification, explicit positive/all-window scopes and budget. No auto promotion, no silent retry or model switching; requires exact HEAD gate and operator validation. Retain A/B/C as frozen research baselines. No deployment, formal data or training.

# Operator-reported synthetic E2E baseline — 2026-12-08

Windows DME called H100-hosted Ollama Kev-9B BF16 over local SSH forwarding. Operator believes the stress run used one GPU; actual GPU residence, utilization, VRAM, exact software revision, model digest, cache and concurrency settings were not captured. Treat as an operator-reported single-run benchmark, not independent reproduction or formal deployment acceptance. No sensitive corpus or infrastructure addresses stored.

## 501-character / five raw requirements
- Native SystemOne: 5 noul questions, 2,373 input / 0 output tokens, curl wall time 0.163630 s. Scores CR01..05: .9118678953, .9398575097, .9704365482, .2524748431, .0590533694.
- DME: whole, shadow_audit, batch 20, threshold .8, budget 54, max windows 1, negative sample 100. 6 requests, 5 initial + 60 evidence questions, 7.155886 s DME wall time.
- Decisions: CR01 .9639898645, CR02 .9527308500, CR03 .9736893206 relevant; CR04 .4519032315 uncertain; CR05 .0480725057 not_relevant. All three expected relevant IDs selected; no false acceptance. Four of five exact three-state matches.
- Six expected core passage/requirement links: CR01 p04/p06/p08, CR02 p04/p08, CR03 p06. Source spans [112,182), [203,279), [339,402) (Unicode code points). No other candidate; no evidence failures or incomplete pairs. Core event gold does not cover every contextual fact.

## 14,900-character / 40 raw requirements
- Chunked mode, four overlapping windows [0,4164), [3964,8155), [7955,12238), [12038,14900); batch 20, threshold .8, shadow_audit, max windows 4, question budget 108. 40 logical pairs, 160 window pairs; 8 baseline calls and 280 evidence calls, 3,800 evidence questions, 3,960 total questions. DME wall time 221.31842399999732 s; 288 total requests. No failed/incomplete evidence pairs. No measured GPU or per-stage timings.
- Gold 20 positives/20 negatives. TP19 FP5 FN1 TN15 when uncertain is not accepted; precision 79.1667%, recall 95%, F1 86.3636%, binary accuracy 85%. Exact three-state agreement 47.5%, 16 uncertain (including CR20). Chunked baseline does not emit not_relevant under current conservative rule. Thus negative-audited counter = 0 even though all gold negatives were inspected.
- FP: CR04, CR29, CR33, CR36, CR40; all have no passage candidates. FN: CR20. Seven true positives also have no candidates: CR11, CR15, CR16, CR17, CR18, CR21, CR22. An evidence-required rule would accept 12 true positives and zero false positives on this fixture but reduce recall to 60%, not suitable for automatic rejection.
- Gold spans 22, gold chars 2090, predicted chars 2221, overlap 1364; char precision .6141377758, recall .6526315789, F1 .6327998144, half/full span recall 13/22. Negative gold pairs with evidence 0. Nineteen returned candidate records; previous operator analysis verified exact source slicing. Scope of gold is core spans only, not all useful context.
- No exact running Git commit recorded; cannot equate successful execution with latest main. Both cases are fictional engineering fixtures with manually designed expected results. Long text contains repeated background passages; no generalization to real accuracy.

## Priorities and acceptance
1. Preserve baseline decisions; diagnose gate suppression (overall and per-passage scores) versus misses, not automatically reject evidence-free positives. Compare strategies with independent gold and no model training.
2. Grouped passage coverage and accurate partial audit counters (#31), then shared-state packing across requirements (#32); compare fixed question workload, model scores, exact source spans, failures, physical calls and latency. Opt-in only until real acceptance.
3. Capture GPU telemetry and exact model/commit for controlled repeated single/dual GPU tests; independent model replicas preferred for throughput experiment, not presumed faster.
4. Semantic requirement compiler, adaptive stop/recovery, operator usability (root redirect, readiness, Conda launch, reviewed trusted LAN configuration). Maintain remote HTTPS until explicit security design and authorization.
No new model execution, production data writes, training, deployment or external teacher calls in this checkpoint.

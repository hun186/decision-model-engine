# D: experimental adaptive categorical evidence

Keep A, B, C and original boolean baseline unchanged. D uses the same input, deterministic windows, original compiled questions and classification batch. It has three opt-in methods:

- selection: fixed requirement batch, no retry/verification; use all-windows for controlled B-style evidence batch experiments at 1/2/5/10/20.
- boolean: one requirement at a time, independent target-passage boolean checks (up to verify-batch per call). Other numbered passages supply context only. No ID-list selection. Use positive-windows for initial cost-bounded experiment, all-windows for broader coverage.
- adaptive: fixed initial evidence batch; detect all-empty with positive baseline, repeated nonempty selections, broad selection and baseline disagreement; recursively split flagged groups up to explicit depth and budget. Verify returned IDs using the boolean contract; if a successfully selected positive-baseline window has no IDs, verify every passage in that window. Partial/failed verification never delivers an unverified ID. All results are model judgments, not verified facts; no automatic decision changes.

positive-windows deliberately excludes baseline-negative windows; an already missed event can remain missed. all-windows presents all pairs but adaptive verification may still only check selected passages. The report distinguishes outside_scope, selected_only, all_passages, incomplete and exact offsets. Signals can be legitimate; do not treat them as semantic proof. Global evidence attempt budget (1..1000, default256) counts both selection and verification, including failed calls; baseline separately counted. Evidence failures/budget truncation produce an explicitly incomplete saved result and exit code 2. Baseline errors still abort. No hidden retries, no alternate model switching, no deployment. A/B/C CLI and payloads unchanged. No new score; null categorical score. CI uses synthetic doubles only.

## Operator commands from repository root (Anaconda Prompt / CMD)

Start with fixed selection batch5, same 160 window/requirement pairs, 8 original baseline calls + 32 planned evidence calls:
```bat
python -m dme.generative_adaptive --input data/DME_PoC_and_Stress40/dme-stress-40.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-D-select5-result.json --model "hf:mradermacher/kev-9b-merged-GGUF/kev-9b-merged.Q4_K_S.gguf" --method selection --scope all-windows --evidence-batch 5
```

Full D adaptive experiment with explicit budget (not guaranteed to finish):
```bat
python -m dme.generative_adaptive --input data/DME_PoC_and_Stress40/dme-stress-40.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-D-adaptive-result.json --model "hf:mradermacher/kev-9b-merged-GGUF/kev-9b-merged.Q4_K_S.gguf" --method adaptive --scope positive-windows --evidence-batch 5 --verify-batch 5 --max-evidence-calls 256
```

Independent boolean control (no selection lists):
```bat
python -m dme.generative_adaptive --input data/DME_PoC_and_Stress40/dme-stress-40.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-D-boolean-result.json --model "hf:mradermacher/kev-9b-merged-GGUF/kev-9b-merged.Q4_K_S.gguf" --method boolean --scope positive-windows --verify-batch 5 --max-evidence-calls 256
```

Optional full fixed batch sweep (each invocation repeats the same baseline; only run intentionally; 336 planned total calls, including 40 baseline calls; no timing promise):
```bat
for %B in (1 2 5 10 20) do python -m dme.generative_adaptive --input data/DME_PoC_and_Stress40/dme-stress-40.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-D-select%B-result.json --model "hf:mradermacher/kev-9b-merged-GGUF/kev-9b-merged.Q4_K_S.gguf" --method selection --scope all-windows --evidence-batch %B
```
Use %%B instead of %B in a .bat file. Use distinct output files. Evaluate each via existing evaluate_stress.py from fixture directory; compare classification F1, evidence character precision/recall/F1, span recall, negative pairs, completeness, token/call/time costs and scope. Do not rank incomplete and full coverage as equivalent. Use identical models and endpoint conditions for model-controlled comparison. Clef/Qwen require separately loaded local models. Results are not yet live-validated.

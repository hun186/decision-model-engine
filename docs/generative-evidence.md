# Generative evidence experiment (B/C)

A: original System One baseline + passage audit. B: unchanged generative boolean baseline + separate all-window passage selection. C: joint boolean and passage-ID output. B and C present all four windows and all 40 requirements, including baseline-negative windows. They do not inherit native ranked-window/negative sampling budgets; this is an explicit experimental comparison. B preserves the original baseline decision. C returns independent match and passage IDs; neither is silently promoted or suppressed. Match/selection disagreements remain observable. Source spans are restored in Python, exact offsets and text, exact duplicate spans removed. No model-generated quote, probability or score. Selecting an ID does not prove semantic support; nonselected IDs are not independent negative judgments.

For this checked-in fixture, B plans 8 baseline + 8 evidence requests, C plans 8 joint requests (batch20). Both expose 160 selection window-pairs, but these are not the same unit as native per-passage noul questions. Actual runtime/quality remains unverified. Strict JSON, exact model identity, stop termination, complete IDs, no duplicate/unknown passage IDs, no retry. One malformed batch aborts the run; no misleading partial report. Explicit max25 passages per window; a larger window blocks before inference. Output budget 4096 for selection/joint is provisional, not a guaranteed capacity. No new DME service endpoint or automatic activation.

From repository root, with Magnitude model loaded and DME Conda environment active (Anaconda Prompt/CMD):

```bat
python -m dme.generative_evidence --input data/DME_PoC_and_Stress40/dme-stress-40.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-B-result.json --model "hf:mradermacher/kev-9b-merged-GGUF/kev-9b-merged.Q4_K_S.gguf" --strategy two-stage
python -m dme.generative_evidence --input data/DME_PoC_and_Stress40/dme-stress-40.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-C-result.json --model "hf:mradermacher/kev-9b-merged-GGUF/kev-9b-merged.Q4_K_S.gguf" --strategy joint
cd data\DME_PoC_and_Stress40
python evaluate_stress.py dme-stress-40-magnitude-kev-B-result.json --out dme-stress-40-magnitude-kev-B-evaluation.json
python evaluate_stress.py dme-stress-40-magnitude-kev-C-result.json --out dme-stress-40-magnitude-kev-C-evaluation.json
```

Compare original H100 A to B/C using classification F1, character/span evidence metrics, negative evidence, time, calls and reported token totals. No fair hardware/quantization-only conclusion; no real inference in CI. Keep original baseline-only artifacts intact. Native and categorical scores are not comparable.

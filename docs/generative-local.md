# E: isolated local refinement of existing D evidence

Reuses completed D boolean or adaptive results without rerunning baseline or selection. Requires exact input file SHA-256, same requested model ID, full decision universe, identical window boundaries, and exact original candidate text/offsets. Rejects incomplete D inputs. Model identity here is a requested/returned ID, not an independently verified artifact digest.

Each candidate gets its own target and before/after character context. The model returns independent topic and support judgments (yes/no/uncertain); only yes+yes accepts a candidate, explicit no rejects, uncertainty can expand context. Default 160 characters per side, then 320 and 640 only for uncertain targets, batch3 within one requirement. Fixed mode disables expansion. These are experimental character caps, not token guarantees. Cross-target information transfer is prohibited by prompt but may still occur. No automatic promotion/reclassification, no new spans, no recovery of D omissions, no alternative-model switch. An incomplete local run saves explicit observations and exits 2. Model judgments are not verified facts.

The output retains source_passage_evidence and local judgment histories; passage_evidence contains only accepted source candidates. source_cost and local_cost separate previous work from incremental measured cost; top-level requests/time/tokens are cumulative across the two runs, not a new end-to-end stopwatch. Unknown usage is not zero. Existing stress evaluator recognizes categorical_local. Compare E against its specific D input, and never count pre-existing D cost as a new E request.

## Operator commands (repository root; after exact-HEAD merge)

First refine existing D Adaptive, without rerunning it:
```bat
python -m dme.generative_local --input data/DME_PoC_and_Stress40/dme-stress-40.json --source data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-D-adaptive-result.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-E-adaptive-result.json --model "hf:mradermacher/kev-9b-merged-GGUF/kev-9b-merged.Q4_K_S.gguf"
```
Then optionally refine the higher-recall D Boolean source using the same E settings:
```bat
python -m dme.generative_local --input data/DME_PoC_and_Stress40/dme-stress-40.json --source data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-D-boolean-result.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-E-boolean-result.json --model "hf:mradermacher/kev-9b-merged-GGUF/kev-9b-merged.Q4_K_S.gguf"
```
If the fingerprint fails, use the exact original input file, not a modified result hash. Fixed context control: add --mode fixed --radius 160 and choose a different output filename. For single-target isolation use --batch 1. E deliberately cannot restore missing source evidence; later recovery is a separate experiment. No live model call in CI.

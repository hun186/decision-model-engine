# Native model × question-batch × requirement-scale benchmark

Stress40 remains byte-for-byte unchanged. Stress100 and Stress200 are deterministic fictional fixtures generated from 50 authored topics and concrete formal actions, with different regions and years per fixture. Every approved event has a same-topic near negative in a different region that is explicitly still a proposal, feasibility study, rejected plan or consultation. Some paragraphs combine events. The target requirement includes geography, topic, year, approval/implementation constraints and exclusions. Positive evidence labels contain only the approved event clause, not the surrounding decoy. This deliberately penalizes selecting whole passages that include unrelated material. The new fixtures use shared templates, so they are **not** independent natural news, and scores are not directly interchangeable with Stress40.

The benchmark generator checks gold span containment, contiguous complete source coverage, at most four windows, at most 25 passages per window and at most 108 mixed questions per requirement. New fixtures use zero overlap; original Stress40 parameters stay fixed. Stress200 is run as two disjoint 100-requirement requests, with counters, usage and decisions merged locally for offline scoring. No change to public MatchRequest limits and no shared dispatch across shards.

## Recommended staged run on H100 (repository root)

After this PR is merged and the DME environment is active:

```bash
git pull origin main
conda activate DME
ollama list
python -m dme.native_matrix --discover --datasets 40,100,200 --compare-shared --out benchmark/h100-scale-plan --plan-only
```

Stage 1: identify promising models and batch sizes using fixed 100-question native probe, no full audit:
```bash
python -m dme.native_matrix --discover --datasets 40 --probe-only --out benchmark/h100-probe
```

Stage 2: benchmark selected installed models (replace names with actual tags):
```bash
python -m dme.native_matrix --model kev=kev:9b-bf16 --model clef=clef-flash:9b-bf16 --datasets 40,100,200 --quality-only --quality-batches 20,40,64,80,100 --quality-repeat 1 --compare-shared --out benchmark/h100-scale-quality
```

For one smaller initial run:
```bash
python -m dme.native_matrix --discover --datasets 100 --quality-only --quality-batches 20,40,64,100 --compare-shared --out benchmark/h100-stress100
```

`--compare-shared` runs original shadow_audit and shadow_shared separately, using the same source window, typed question semantics, thresholds and per-pair limits. The shared mode packs work across requirements, unlike original per-requirement dispatch. Shared namespacing and batch composition may alter actual model results: assess evidence set agreement, classification score deltas, exact spans, F1 and completeness, not only speed. Reference comparison is paired by model, dataset, repeat and batch; absent/incomplete original cases do not supply a reference. Shared grouped mode remains an explicit separate option.

Output contains exact input/gold bytes per dataset and hashes in matrix.json, full case records and CSV with dataset/mode/requirement count, real request counts, physical batch sizes, quality and sampled GPU headroom. As before, no pulls, automatic model selection, retries, production configuration changes or inference on CI. The current Clef adapter cap remains 64, Kev 100. --quality-only still performs a small native preflight warmup but skips the fixed workload. GPU usage is sampled device-wide, not exact per-process allocation. If Ollama refuses a model, the model/dataset is blocked rather than relabeled as supported.

To generate the new fixtures without any model or GPU:
```bash
python -m dme.stress_scale --out benchmark/scale-fixtures
```

The full Cartesian matrix is expensive; select the useful configurations based on the probe. Real H100 capacity calibration and adaptive Batch remain follow-up work, not part of this change.

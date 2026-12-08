# Evidence quality benchmark

The fixed synthetic fixture contains 9 documents, 2 aspects, 18 document/aspect pairs and independent exact source spans. It includes multiple evidence passages, background-only negatives, explicit denial, Unicode, English and long cross-window documents. No model generates the labels at runtime. This is a small engineering regression corpus, not representative or held-out real business data. Long windows intentionally exceed the existing 25-candidate probe limit to expose coverage gaps.

Character precision/recall/F1 use the union of exact validated source intervals for each pair, so duplicates and overlaps cannot inflate scores. Gold span recall at half/full coverage distinguishes missing passages from overlong excerpts. An empty prediction for a positive pair counts as a miss even if skipped or failed; undefined denominators remain null. All gold/result pairs must match exactly and all evidence must equal the original source at Unicode code-point offsets. Negative evidence on a gold-negative pair is counted separately. Gold overlap on a baseline-negative gold-positive pair is an independently labeled synthetic recovery, not an automatic promotion. Existing classification metrics remain unchanged and distinct from evidence metrics.

Operator command after installation:
```sh
KEV_URL=http://127.0.0.1:11434 KEV_MODEL=kev:9b-bf16 python -m dme.evidence_benchmark --backend kev --batch 10 --repeat 1 --out benchmark-results-evidence.json
```
Four separate runs compare baseline, top-window shadow, audit 2 and audit 4; audit modes intentionally check 100% of baseline-negative pairs in this small synthetic fixture. The report records fixture fingerprint, classification/evidence metrics, attempted question and call counts, elapsed wall time, baseline agreement and explicit failures. No quality threshold, peak VRAM, controlled cache or statistical conclusion is implied. Missing coverage remains visible; no real model inference in CI, no external teacher or production documents. Next use grouped segmentation and measured strategy gain, then independently verify on authorized real-model synthetic cases.

# H100 native System One benchmark matrix

This is a separate operator-run benchmark, not a new decision strategy. A/B/C/D/E experiments are untouched. It uses the existing SystemOneBackend and original native match/evidence flow. Run on the H100 inference host, not Windows over SSH port forwarding: nvidia-smi observes the local host. The tool does not install, pull, unload, change driver settings or start Ollama. Run when authorized to use the GPUs; other workloads can alter the result. Ollama may load/evict models under its normal inference policy. Model discovery selects installed tag names starting kev or clef; inspect the plan before inference. It is not a claim all discovered tags support native System One.

## Two experiments

1. Fixed-work probe: exactly 100 typed questions from real compiled requirements and existing mixed passage probes on the first Stress40 numbered window. The question universe and state remain identical at every batch size. Run 1,5,10,20,40,64,80,100 with three repeats, alternating order after the first repeat. Batch 1 scores serve as the within-model reference, not ground truth. Measures actual physical batch counts, validated questions/s, call P50/P95 and score/decision parity. This tests shared-state batching, not complete evidence quality.
2. Full original Stress40 (shadow_audit, threshold and window settings preserved): batches 20,40,64,80,100, one repeat by default. Measures classification and evidence P/R/F1, full gold span recall, incomplete coverage, request count and latency. The original audit is per requirement/window; the 40 baseline questions and ~25 mixed questions per evidence probe mean a configured batch of 80/100 may never be reached. Inspect actual batch histogram; do not infer scaling from requested cap alone. Optional explicit --quality-mode shadow_shared_grouped is a different strategy, run as a separate matrix only after the original reference. --quality-mode off evaluates classification only.

Default adapter caps: Kev 100, Clef 64, including Clef-Omni if an operator provides a working Ollama System One tag. Larger Clef batches explicitly unsupported, not failed or silently reduced. No native compatibility assumption from model name. Model metadata records digest, actual reported quantization, architecture, loaded context and loaded VRAM. Pre/post identity is server-reported, not proof of identical GPU placement or exact checkpoint weights. A native typed warmup per model is excluded from measured cases. Sample each GPU at 1s intervals; record first/last used, minimum free and sampled peak used. This is device-wide, not process-specific, and can miss transient spikes; unavailable telemetry remains unavailable. Do not use it as an automatic safe VRAM allocation limit. Probe and stress records include actual call counts. Existing optional native usage is collected for stress only; missing provider usage is unknown.

## Linux / H100 commands (repo root)

```bash
git pull origin main
conda activate DME
ollama list
python -m dme.native_matrix --discover --out benchmark/h100-plan --plan-only
```

Select explicit installed tags instead of discovery when desired, e.g. replace the tags below with the actual `ollama list` values:
```bash
python -m dme.native_matrix --model kev=kev:9b-bf16 --model clef=clef-flash:9b-bf16 --out benchmark/h100-selected --plan-only
```

Full matrix:
```bash
python -m dme.native_matrix --discover --out benchmark/h100-matrix
```

Start with probe-only if the number of installed models is large:
```bash
python -m dme.native_matrix --discover --probe-only --out benchmark/h100-probe
```

Then run selected models with a shorter quality plan, using actual installed names:
```bash
python -m dme.native_matrix --model kev=kev:9b-bf16 --model clef=clef-flash:9b-bf16 --batches 1,20,40,64 --repeat 1 --quality-batches 20,40,64 --quality-repeat 2 --out benchmark/h100-quality
```

The output directory must be new. matrix.json is atomically updated per case, case-NNNN.json preserves details, summary.csv is updated for spreadsheet review. Completed cases survive a later failure/interruption; rerun into a new directory (no automatic resume). No upstream error bodies stored. Nonzero exit for blocked/failed/incomplete cases, unsupported configured sizes separate. Gold never transmitted to model. Compare only completed rows; record incomplete cases and missing telemetry. The default matrix is substantial: choose models and repeat counts deliberately.

Next: use fixed-work throughput, quality parity, actual batch distribution and sampled VRAM headroom to design conservative resource policy. Do not enable automatic adaptive batching until measured model/precision/context-specific limits and shared host admission are validated. This benchmark uses a synthetic fixed fixture only; separate cross-document generalization required.

# Reproducible operator-run H100 acceptance
Use the reviewed pinned backend launchers in docs/h100-runbook.md. Run only on the authorized same workstation, with one model at a time and no other GPU workloads.
```bash
python -m dme.acceptance --backend kev --revision "$KEV_MODEL_REVISION" --gpu-index 0 --phase smoke --out-dir acceptance-kev-smoke
python -m dme.acceptance --backend kev --revision "$KEV_MODEL_REVISION" --gpu-index 0 --phase full --repeat 2 --out-dir acceptance-kev-full
# Repeat with --backend clef --revision "$CLEF_MODEL_REVISION" and distinct output paths.
```
Smoke: two synthetic documents × 20 aspects, batch 1/10/20. Full: Chinese questions, English questions, reversed question order, and scale corpus (100 aspects; configured cap 64 on Clef). Each case stores actual results, failure status, and metrics separately. Manifest records fixture byte hashes, selected document IDs, server-reported identity, selected H100 point samples and scenario status. Cache label is operator-declared; restart the model between deliberately cold runs. Record exact DME revision, upstream runtime and base checkpoint independently. No signed weight attestation, GPU placement proof, peak-memory measurement or production quality certification. Completed means all planned calls completed, not that the model passed a quality threshold. This tool has only CPU/mock tests until real H100 evidence exists.

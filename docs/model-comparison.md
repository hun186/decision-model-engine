# Compare collected acceptance bundles
First collect the directory-based acceptance bundles with `dme.acceptance` (see [acceptance-bundle.md](acceptance-bundle.md)). The older `dme.benchmark --out` array alone is not a bundle. Run each model sequentially on the same H100, with matching cache conditions and repeat count:
```bash
# Start the pinned Kev service, then:
python -m dme.acceptance --backend kev --revision "$KEV_MODEL_REVISION" --gpu-index 0 --phase full --repeat 2 --cache-label unspecified --out-dir acceptance-kev-full
# Stop Kev and start pinned Clef, then:
python -m dme.acceptance --backend clef --revision "$CLEF_MODEL_REVISION" --gpu-index 0 --phase full --repeat 2 --cache-label unspecified --out-dir acceptance-clef-full
```
After both bundles exist, compare:
```bash
python -m dme.compare_models --kev acceptance-kev-full --clef acceptance-clef-full --out comparison.json
```
Checks matching phase, repeat count, declared cache condition, reported GPU UUID and driver, input/gold hashes, document IDs and question ordering. Compares only completed matching batch cases; 100-question Kev vs 64-question Clef capacity cases remain separate. Reports median decisions/s, precision, recall, F1 and throughput ratio. Missing/failed cases are explicit, not zeros or scores. This is an operator comparison tool, not model selection or formal business-quality approval. Results depend on the integrity of the supplied evidence and synthetic labels; no independent hardware attestation. No real acceptance bundle has been collected by the coding agent.

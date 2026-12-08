# Compare collected acceptance bundles
After both models have actually run against the same bundled synthetic fixtures on the same H100, use:
```bash
python -m dme.compare_models --kev acceptance-kev-full --clef acceptance-clef-full --out comparison.json
```
Checks matching phase, repeat count, declared cache condition, reported GPU UUID and driver, input/gold hashes, document IDs and question ordering. Compares only completed matching batch cases; 100-question Kev vs 64-question Clef capacity cases remain separate. Reports median decisions/s, precision, recall, F1 and throughput ratio. Missing/failed cases are explicit, not zeros or scores. This is an operator comparison tool, not model selection or formal business-quality approval. Results depend on the integrity of the supplied evidence and synthetic labels; no independent hardware attestation. No real acceptance bundle has been collected by the coding agent.

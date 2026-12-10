# Offline native matrix aggregation (#57+)

After a run, use the same repository revision (or compatible newer revision):

```bash
python -m dme.native_matrix_summary --matrix benchmark/h100-probe/matrix.json --out benchmark/h100-probe-summary
```

The summary reconstructs the declared model/dataset/batch/suite/mode/repeat plan, even when execution was interrupted. It separates completed, incomplete, unsupported and unverified-identity groups and reports model preflight blockers. A repeated group is complete only when all its planned repeats completed and the server-reported digest/quantization/architecture stayed consistent within the group. This does not attest actual weights or GPU residence. No automatic pooling across runs, or automatic recommendation.

aggregate.json and aggregate.csv contain median/min/max and observed vs expected counts for measured elapsed time, validated questions/s, actual maximum batch, physical calls, per-case call P95, classification/evidence F1, full-span recall, score parity and sampled GPU headroom. A median of per-case P95 values is not a pooled P95. Unknown metrics remain empty. A group can be complete while some observations (such as GPU samples or evidence precision) are unavailable. A headroom sample with recorded sampling errors is excluded from aggregation. Do not equate sampled free memory with safe allocation.

For the initial H100 experiment:

1. Inspect `ollama list` and `nvidia-smi`; use only installed native-compatible models.
2. Run #56/#57 probe-only on Stress40, then inspect its aggregate. Choose a small set of batches to test against gold.
3. Run quality-only on Stress40/100/200 with `--compare-shared`, preferably at least two repeats for selected configurations. A large Cartesian matrix is expensive. Keep original and shared modes separate. 
4. Preserve matrix.json, exact dataset input/gold files and all case records; transfer the full directories for analysis. Do not commit generated benchmark outputs or formal data to the repository.
5. Use measured results to establish conservative per-model profiles in a separate follow-up. Adaptive resource policy remains disabled pending actual H100 observations, context-sensitive load testing and admission checks.

The #57 Stress200 fixture is split into two requests of 100 requirements each. Both new fixtures are deterministic authored-template examples, not independent real-world news. Their gold spans are event clauses; paragraph-level evidence may include adjacent decoys. Compare within the same dataset and fixed strategy before attributing quality changes to a model.

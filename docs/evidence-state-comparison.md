# Synthetic evidence state comparison

PR #19 operator report: one Kev BF16 mixed object-state request returned HTTP 200, all five expected decisions, 5.287387 s wall time, 336 input tokens and zero output tokens. See PR #19 comment 7507156005. The earlier probe serialized state as a JSON string. This change retains that default and introduces explicit object state and mixed mode, keeping relative best-choice probabilities separate from binary multi-noul evidence scores.

Run on the authorized local Ollama workstation, after installing this branch:
```sh
KEV_URL=http://127.0.0.1:11434 KEV_MODEL=kev:9b-bf16 python -m dme.evidence_compare --backend kev --repeat 2 > kev-evidence.json
```
Analogous KEV_MODEL=kev:9b-q8_0 and CLEF_URL/CLEF_MODEL=clef-flash:9b-q8_0 with --backend clef. Six requests per repeat, sequential, fixed synthetic Chinese input. Choice and multi-noul use the same criterion; best choice cannot be expected to capture all positives. Candidate omissions in single-choice mode are descriptive, not an overall failure label. Report includes actual elapsed time per call and explicit failures. No model pulls or GPU/production actions in Hosted CI. GPU utilization, model digest, cache state, token usage and large-scale throughput require separate collection; this is not a controlled cold/warm benchmark. No automatic retry. Existing match/API behavior unchanged.

# Offline context calibration advisory

The existing model usage observation and payload envelope do not automatically calibrate capacity. This tool consumes a completed usage-enabled match/job result and the read-only Ollama capability reports captured immediately before and after that same run. Operator association is required because neither metadata nor request-local usage attests a digest for every call. Use the same model identity, digest, precision, endpoint arrangement and loaded context. Warm the selected model first through an explicitly authorized operator run. Do not change model, endpoint or context during the sample.

Example (operator-run, not CI):

```sh
python -m dme.ollama_capabilities --backend kev --expect-precision bf16 > before.json
# Run the separately authorized match with collect_model_usage:true; save result.json.
python -m dme.ollama_capabilities --backend kev --expect-precision bf16 > after.json
python -m dme.context_calibration --before before.json --after after.json --result result.json --model kev:9b-bf16 --confirm-same-run
```

Require full observed call coverage and at least 10 valid usage samples per kind by default (minimum configurable 2). Baseline and typed observations remain separate. Unknown usage, failed calls, changed metadata, inconsistent counts and excessive observed usage block advice. The common ceiling is the minimum loaded/declared/architecture context. The token target uses 75% utilization minus 512 reserved units by default. Deduct each kind's total observed output token count as a conservative upper bound on any individual output. Apply a 125% margin to the worst observed input-token/byte ratio and cap the byte suggestion at the largest observed payload of that kind. Choose the smaller recommendation across kinds and respect the lowest configured question cap. These are initial advisory defaults, not validated safety settings. A nonzero output total may cause overly restrictive advice.

No extrapolation to larger payloads, no automatic runtime activation, no claim that bytes or provider-reported tokens equal actual context consumption. The observed sample may not represent future prompts; hold-out validation, controlled GPU tests, and manual approval remain necessary. No raw business data is needed for synthetic tests. The original three-model stress baseline remains unchanged.

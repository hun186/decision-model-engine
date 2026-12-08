# Experimental local generative decision baseline

Operator reported Magnitude models list with Kev merged Q4_K_S, Clef Flash Q5_K_M and Qwen4 35B-A3B NVFP4. Native /inference/v1/systemone returned 502 gateway_unavailable for an empty POST; not proof that native protocol is supported or unsupported. Kev chat completion succeeded: five synthetic requirements, exact boolean JSON, 5/5 expected, finish_reason stop, 120 prompt / 48 completion tokens, prompt 333.3573 ms, TTFT 1050.426 ms, generation 2389.2474 ms, 19.67 output tokens/s. No independently verified digest, GPU placement, SSD activity or long-document quality.

The isolated CLI accepts the original stress40 input, preserves source and deterministic windows, uses the same compiled instructions, and performs boolean JSON batches of up to 20 through an explicit loopback endpoint. It is NOT an implementation of System One or the full evidence audit. Explicit --baseline-only is required when the input asks for evidence. Result score is null, threshold not applied, evidence off; do not compare score drift or evidence F1 with native. Existing evaluate_stress.py accepts null score and reports classification metrics; evidence metrics are unavailable. All-false multi-window decisions are uncertain as in native coverage convention. No automatic retry or silent substitution.

PowerShell from repository root:
```powershell
python -m dme.generative_benchmark --input data/DME_PoC_and_Stress40/dme-stress-40.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-result.json --model "hf:mradermacher/kev-9b-merged-GGUF/kev-9b-merged.Q4_K_S.gguf" --baseline-only
```
Evaluate from the same repository root:
```powershell
python data/DME_PoC_and_Stress40/evaluate_stress.py data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-result.json --input data/DME_PoC_and_Stress40/dme-stress-40.json --gold data/DME_PoC_and_Stress40/dme-stress-40-gold.json --out data/DME_PoC_and_Stress40/dme-stress-40-magnitude-kev-evaluation.json
```
The base URL defaults to http://127.0.0.1:10100/inference/v1. This is an operator-run local request, not a cloud teacher call. Existing API backend selection and native scores remain unchanged. Next steps: separate structured evidence contract, provider telemetry and explicit cross-protocol comparison. CI uses MockTransport only; no live model calls.

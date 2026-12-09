# Staged quality experiment with an existing two-replica Ollama load balancer

The operator manages the Ollama replicas and load balancer. Verify both replicas have the same model tags/digests, native System One support, server version, and context configuration; a single load-balanced metadata response is not proof of replica equality. Do not change Docker/Nginx from this tool. This mode makes no GPU assignment or utilization guarantee.

First stop the old single-endpoint matrix if switching experiments; keep its existing output and use a new directory. Ctrl+C in dual-worker mode signals the active lanes to stop at the next case boundary and cancels queued lanes before waiting for worker cleanup. An active case can still contain multiple native calls; wait for the command to exit and verify server requests have drained before switching. Completed cases are saved and the interrupted matrix is marked explicitly; no automatic resume or cross-run pooling. Use the actual existing authorized private endpoint.

```bat
curl.exe http://192.168.1.20:18080/api/version
curl.exe http://192.168.1.20:18080/api/tags
python -m dme.native_matrix --endpoint 192.168.1.20:18080 --trusted-lan-http --model kev=kev:9b-bf16 --datasets 40 --quality-only --quality-batches 10,20 --compare-shared --case-workers 2 --out benchmark/dual-smoke
```

Check both GPUs using the existing host console and Nginx logs; if only one GPU is active or errors occur, check replica distribution and configuration. Compare the dual-smoke with a separate worker=1 run of exactly the same matrix on the same load balancer; compare run_timing wall time, questions and quality, not sum of overlapping case durations. No exact twofold speedup is assumed. Parallel lanes can alter latency and model outputs; label all parallel results separately.

Stage 1: all installed Kev/Clef models, Stress40 only, Batch20 as common baseline. Use workers=2 with Batch10,20 when original/shared comparison is desired for both; 9 models x 2 batches x 2 strategies = 36 cases. To screen with only one batch, use one worker (one lane). Rank by gold classification/evidence quality, completeness, and throughput; inspect failures, do not automatically select or enable a model.

```bat
python -m dme.native_matrix --endpoint 192.168.1.20:18080 --trusted-lan-http --discover --datasets 40 --quality-only --quality-batches 10,20 --compare-shared --case-workers 2 --out benchmark/dual-stress40
```

Stage 2: operator-selected finalists only, Stress100/200, paired original/shared at batch20 and separately test larger verified Kev batches. Explicit model list replaces discovery; exact names must come from the installed inventory. Use separate fresh output directories. No production policy changes.

Each worker runs one independent dataset/batch lane, with both evidence strategies paired inside that lane, and its own HTTP client. Only one model is evaluated at a time, reducing model swapping. Parallel quality reference is scoped to the lane, not cross-batch. GPU telemetry is disabled in this mode because replica assignment is unknown. Per-case throughput is measured under contention; run_timing gives observed whole-run wall throughput including warmups and metadata. Probe stays sequential. Save is serialized and reports include model/dataset/mode/batch/count. The command never pulls models, deploys services, writes formal data, or automatically changes adaptive Batch policy.

## Bounded slot-refill candidate
The coordinator submits at most `case_workers` dataset/batch lanes at a time. A completed lane releases its slot only after its case writes return and its client closes; the next lane can start without waiting for a slower lane. Observed claimed/acknowledged/peak outstanding lane counts are recorded for normally finished model groups. Checkpoint write failure stops admission and surfaces a failure instead of treating it as a model preflight error. Atomic file replacement is not a multi-file transaction or power-loss guarantee; interrupted/failed results are not automatically replayed. Same-model sequencing and paired original/shared quality semantics remain unchanged. No new endpoint or GPU policy.

## Safe continuation candidate
For a stopped run created by this version, repeat exactly the same dual-quality command, add `--resume-from benchmark/old-run` and choose a fresh `--out benchmark/new-run`. Source is read-only. The continuation verifies the effective plan, local code/Python fingerprint, endpoint fingerprint, fixture and case SHA-256, detail-summary agreement, full paired lane coverage, and current server-reported model metadata. Only fully completed lanes are copied; partial, failed and unsupported lanes run again. Existing older matrices without a compatible signature cannot be resumed. Source must have a terminal status; abrupt termination with status running is not recoverable by this command. Never reuse a source whose files are still being written. Load-balanced metadata is not replica attestation; dependency/runtime configuration and GPU equivalence remain operator responsibilities. Reused cases are explicitly tagged and excluded from current-session validated throughput; combined results are not a fresh uninterrupted timing experiment. No in-place overwrite, automatic retry or remote cancellation.

## Advisory historical ETA candidate
Dual quality mode reports completed/active lanes and advisory remaining wall time approximately every 15 seconds while waiting (and at start/end). Add repeatable `--eta-history benchmark/previous-run` using explicit compatible terminal outputs from this version. Only newly executed fully completed identity-coherent lane wall times become history; reused/failed/incomplete/unsupported lanes do not. Exact model/dataset/batch history uses median duration; other batches of the same model and dataset are explicitly labelled fallback. No extrapolation across different models or datasets. If any remaining lane lacks usable history or an active lane exceeds its median estimate, total ETA is unknown. Two slots within each model and sequential model groups; active elapsed time is subtracted. History requires identical effective plan, endpoint fingerprint, Python and code. Historical model/GPU equivalence is not guaranteed. ETA is advisory and never changes scheduling or model policy.

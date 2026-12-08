# Request-local document concurrency and two-axis benchmark

The merged #17 scheduler is now wired into match through an internal explicit document_concurrency keyword (1..16); default serial behavior and public API/jobs remain unchanged. The same shared httpx client can be used by worker threads; remote model server support and throughput are unverified. A backend must explicitly declare support for parallel document calls. Request-local bounds do not coordinate concurrent processes or GLM/SRAF.

On the authorized local workstation only:
```sh
KEV_URL=http://127.0.0.1:11434 KEV_MODEL=kev:9b-bf16 python -m dme.parallel_benchmark --backend kev --data PATH_TO_SYNTHETIC_INPUT --gold PATH_TO_SYNTHETIC_GOLD --widths 1,2 --batches 1,5 --out benchmark-results-parallel.json
```
Expand deliberately to widths 1,2,4,8,16 and batches 1,5,10,20,50 after small smoke and resource checks. Fixture must contain enough documents and distinct aspects; insufficient widths explicitly unsupported, not reported as measured. Cases compare against the 1x1 baseline when available; failures remain in report. Separate operator invocation for each model and precision. Report includes document service P95 (starts when worker begins, excludes queue wait), completed unique decisions/s, exact calls, window pairs, F1/recall and agreement. Does not measure VRAM, GPU utilization, controlled warm/cold, queue-inclusive latency, model digest or repeat distributions; collect these separately before optimization. This is separate from legacy acceptance bundle and does not change its case identity.

The YAML execution and endpoint worker fields remain reserved; production service admission, async cancellation and cross-project resource budgets still require implementation and verification. No real model or sensitive data used in CI.

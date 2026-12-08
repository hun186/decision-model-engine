# Service execution budget

The API and bounded job worker share one process-local leaf semaphore around actual backend predict/predict_typed calls. The existing admission lock remains: one active matching task at a time. Each task can now use multiple documents within the same budget. No cross-process, cross-project, or server-side GPU reservation is implied.

With DME_CONFIG selected, effective document width is min(document_concurrency, execution_budget_capacity, workers_per_endpoint, max_concurrent_per_endpoint). YAML question_batch is the default when omitted from the API request; explicitly supplied values retain precedence within the backend question cap. Without YAML all old serial defaults remain. Backend and policy are loaded once from the same profile snapshot. CLI benchmark axes remain explicitly operator-controlled; do not run concurrent operator benchmarks against the same shared GPU without coordination.

Jobs dispatch bounded groups, report completed document counts at group boundaries, and check cancellation before the next group. Already running calls drain; no partial results are exposed on cancellation or failure. There is no server-side HTTP cancellation guarantee. If a client times out, the remote provider might still be running; process-local slots measure client calls, not exact GPU occupancy.

Example (after confirming isolated GPU capacity):
    execution:
      document_concurrency: 4
      question_batch: 20
      execution_budget_capacity: 4

Set the selected model's workers_per_endpoint and max_concurrent_per_endpoint to 4 only after measuring the safe limit. Defaults remain 1. This PR does not change the remote HTTPS requirement, activate imported GLM endpoints, or perform any actual inference.

Next: explicit model-compatible endpoint pools, least-loaded selection with owned leases, health and latency observations, then cross-process/shared admission and adaptive sizing. The GLM lease-file format must not be written by DME without a separately validated compatibility contract.

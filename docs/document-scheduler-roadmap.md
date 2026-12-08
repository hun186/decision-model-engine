# DME bounded document scheduling and benchmark roadmap

## Scope and evidence
PR #14 merged at 41d4fd81cf94710d51b5140b60ac0013d8a6c3cf after both Hosted CI jobs and exact-head Codex clean review. PR #15 and #16 remain open and require refreshed mergeability and gates. No actual GPU inference, Ollama model conversion, real data or deployment has been performed.

This PR introduces only a request-local scheduling primitive and synthetic tests. The production match path remains serial. This is not a claim of throughput improvement.

## Migration strategy
Transfer concepts from GLM (bounded worker scheduling, resource budgets, backpressure) and SRAF (adaptive group sizing, explicit fallback and diagnostics) without runtime dependency on either repository. Verify actual upstream implementation/licensing before copying source. System One shared-state multi-question calls remain the inner batching unit; document concurrency is a distinct outer axis. Do not treat Ollama compatibility with native shared-state noul scores as established; require a protocol and model capability probe first.

## Integration sequence
1. Resolve overlapping outstanding PRs without overwriting their changes; preserve raw-direct baseline and checkpoints.
2. Integrate the request-local scheduler into match with deterministic result order, per-document counters and latency, explicit opt-in; default concurrency 1. Backend thread safety and capability must be verified before concurrency > 1.
3. Introduce a process-wide resource gate shared by synchronous API and jobs; avoid request-local pools multiplying global concurrency. Respect cancellation, backpressure, deadlines, no partial-success responses and shutdown drain. Never retry a failed request invisibly.
4. Extend benchmark fixtures to at least 50 meaningful questions per document. Require actual dispatched batch sizes, not just requested settings. Add document concurrency 1/2/4/8/16 crossed with question batch 1/5/10/20/50. Record model and precision identity, hardware and software versions, warmup and cache regime, repeat, actual calls/pairs, completed unique decisions/s, per-document P95 including queue time, peak VRAM with sampling method, recall/F1 and agreement to serial baseline. Failed/unsupported cases are explicit, not silently dropped. Keep original benchmark compatibility.
5. Validate model-specific supported concurrency and precision (BF16 first; Q8/Q4 only if compatible, pinned and measured). Run synthetic smoke before scaling, then compare paired complete runs. Use recall/F1 guardrails and resource ceilings before ranking throughput; no quality threshold is assumed calibrated. A/B/C compiler/cascade comparison follows once compiler contracts and evaluation fixtures are available.

## Persistent boundaries
No production deployment, sensitive live data, external teacher calls or training without separate authority. No H100, real Chinese model quality, Ollama shared-state capability or throughput acceptance claimed. Maintain exact-HEAD Hosted CI and Codex gate (max 10 PRs/round). This independent primitive intentionally avoids files modified in #15/#16.

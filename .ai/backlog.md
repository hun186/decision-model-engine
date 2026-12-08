# DME backlog
- DME-001 bootstrap: merged; official ai-project-md-template and historical artifacts remain pending.
- DME-002 dual SystemOne adapters merged; operator Kev BF16 Ollama API smoke passed, GPU residence and full model contracts unverified.
- DME-003 synthetic fixtures: 640 and 4400 pairs merged; real business labels unverified.
- DME-004 multi-aspect matching: CPU merged; real-model quality pending.
- DME-005 API: synchronous and bounded asynchronous jobs merged; no durable queue, tenancy or production TLS.
- DME-006 guarded startup/preflight and per-case benchmark merged; #13 acceptance bundle merged; #14 comparison merged; two operator Kev BF16 API smoke tests observed. Full H100/DME E2E, Chinese/English and batch throughput comparison remain P0.
- DME-007 business-quality audit: synthetic gold only; no manual corpus collection.
- DME-008 integrated demo GUI merged with browser E2E against test double; real model demo pending.
- DME-009 long text requirements: explicit section compiler merged; raw-direct overall relevance merged #16; unrestricted semantic compiler and reviewed teacher LLM integration pending.
- DME-010 complete-coverage character chunking and candidate evidence merged; #19/#21 standalone mixed evidence probes merged; match/API/GUI integration, calibrated semantic evidence and token-aware adaptive splitting pending.
- DME-011 local Excel import/export CLI merged; GUI Excel workflow pending.
- DME-012 bounded process-local async jobs/progress/cancel merged; restart recovery, multi-user isolation pending.
- Conditional autonomous dataset factory remains P2. No training unless measured need.
- Formal production data, model training, deployment and external transmission remain outside current scope.
- Max 10 PR/round, see decisions.md. Do not mistake synthetic test doubles for genuine inference.

- DME-013 Issue #18 local model profiles/GLM inventory #20 and service budgets #23 merged. Explicit pool #24 OPEN; health/identity, adaptive dispatch and cross-project admission pending.
- DME-014 #17/#22 request-local document scheduler and dual-axis benchmark merged; real throughput, VRAM peak, queue-inclusive P95 and controlled repeats pending.
- DME-015 adaptive cascade: design and real acceptance pending; no automatic permanent rejection based on uncalibrated low score.

## Superseding DME checkpoint 2026-12-08
- DME-006/008: operator small and stress40 synthetic DME API E2E completed; business corpus, exact GPU/commit identity and controlled throughput remain OPEN. See docs/operator-stress40-baseline.md.
- DME-010: #28/#29 opt-in passage evidence and window audits merged; #30 independent gold metrics/benchmark merged. #31 grouped audit pending exact-head gate. Do not treat no evidence as confirmed negative; diagnose overall-gate suppression and passage scores; test targeted recovery and context expansion.
- DME-013: #24/#26/#27 explicit pool, Ollama identity preflight, runtime observations merged. Cross-project GPU admission and trusted LAN HTTP remain pending security review.
- DME-015: #32 standalone cross-requirement same-window mixed batching primitive pending CI/review. Next integrate opt-in dispatch and per-pair accounting, compare actual stress40 input and gold with fixed baseline; adaptive stop/decision promotion remains unverified. Semantic compiler pending.
- DME-016: operator convenience root /demo redirect, readiness status and Conda launcher backlog; no remote HTTP policy relaxation or deployment implied.

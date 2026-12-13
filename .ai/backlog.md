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

## Superseding continuation: targeted evidence recovery
- DME-010: #31/#35 merged; grouped coverage and per-passage score/gate diagnostics available. Real stress40 diagnostic repeat pending; old output cannot establish why a passage was missed.
- DME-015: #32/#34 shared audit and #36 extended comparison merged. #37 opt-in recovery shadow merged. #38 marginal evidence metrics pending gate. Next compare initial vs recovery vs combined gold, then integrate benchmark and evaluate measured marginal cost and gain; adaptive policy remains off until independent acceptance. Grouped + shared joint scheduling, dynamic context capacity planning, and semantic compiler remain open.
- DME-006/014: operator model-only comparison deferred until H100 access; preserve original baseline input/config/software where possible. Model labels, exact model digest, hardware, cold/warm condition and repeated run timing must be recorded before attributing differences. Do not claim quantized model comparison or actual throughput from CPU results.

## Magnitude continuation
- DME-010/015: #38–#44 and #46–#48 merged (marginal recovery, joint scheduling, context planning/dispatch, model usage, offline calibration and structural advisory). #45 superseded/closed. #49 categorical baseline merged and operator synthetic stress40 classification completed. #50 B/C evidence benchmark pending gate and real tests. Preserve native scores and independent evidence; no automatic promotion. Follow with cross-protocol comparison, bounded grouped selection and cascade validation, then API integration/semantic compiler. No production data/training/deployment.

## Operator B/C results and D experiment
- #50/#51 merged, B/C real synthetic stress40 operator runs completed. Evidence quality below A; retain B/C as baselines, not production policy. See docs/operator-magnitude-bc-stress40.md.
- #52 D candidate pending exact-HEAD CI/review and local model acceptance: fixed selection batch sweep, independent boolean verification, bounded adaptive splitting, coverage/budget reporting. Next compare D fixed and adaptive with original baseline, then Clef/Qwen and cross-model cascade; no automatic switching or promotion until independently accepted.

## D operator acceptance / E follow-up
- #52/#53 merged. Real D comparison complete (synthetic fixture only): see docs/operator-magnitude-d-stress40.md. Precision remains bottleneck. #54 E bounded local isolation and separate topic/support pending gate/real acceptance. #55 offline incremental comparison pending gate and #54 evaluator integration. Next test E on saved Adaptive then Boolean, controlled local radius/batch, then bounded missed-event recovery, Clef/Qwen comparison and cross-model cascade. No production use or automatic promotion.

## Native benchmark superseding priorities
- #54/#55 merged; keep generation B–E as research-only, defer F and other compensation. User prioritizes native model selection and resource-optimal batching.
- #56/#57 merged; original Stress40 plus Stress100/200, fixed 100-question probe, original/shared audit comparison and H100 sampled resources. Real H100 matrix remains P0. Confirm installed exact model tags, digest, supported native decision head, real quality, throughput and headroom; do not infer performance from CPU mocks. Offline aggregate candidate pending gate. Next derive conservative resource profiles after measurements, then independent generalization and concurrency tests. No automatic selection or production changes.

## Direct H100 and dual-replica continuation
- DME-006/014: #58/#59 merged; direct Windows synthetic native probe complete for 8 variants. Full-quality run partial. Prefer staged screening: compare all installed models on Stress40, then operator-selected finalists on Stress100/200. Verify identical model digest/Context across both Nginx replicas and observe both GPUs before attributing wall-time improvement. Use existing two independent CLI runs until integrated candidate passes gate.
- DME-013/014: #60 persistent config and #61 dual quality lanes combined in #62 candidate, pending exact-HEAD Hosted CI and formal review. Both older PRs remain unmerged; close only after verified replacement. CI failure without steps/logs is a blocker, not a passing test. Do not modify security gate or reroute formal traffic.
- Next: real dual smoke and controlled serial-vs-parallel wall-clock comparison, stage1 synthetic quality, candidate selection, stage2 scale, then independent acceptance. Durable interruption/resume and workload-derived ETA still open. Native adaptive Batch remains disabled; no additional semantic compensation or training.

- #62 review at a0e0435 identified P2: queued quality lanes continue after Ctrl+C. Candidate correction uses cooperative case-boundary stop, pending future cancellation before shutdown, and partial-matrix interruption status. Added regression tests; not yet executed. Active cases may finish multiple requests; no immediate remote cancellation or automatic resume. Hosted CPU/browser runs 48259155169/48259155291 failed without job steps; log download 404. Exact new HEAD gate still required.

- Follow-up to #62: bounded same-process Slot Refill candidate, capped outstanding lanes, persistence-failure stop, per-model dispatch observations. Separate stacked gate; do not merge into main before #62. Next: independent resume design (stable case/lane identity, fixture/model/config compatibility, paired references, checkpoint recovery and exclusive output ownership), then historical duration ETA by workload/model/worker count, uncertainty and cold-start handling. Neither resume nor ETA is implemented in this slice.

- Safe resume follow-up: new-output continuation for stopped dual quality runs; full paired-lane reuse only; exact effective plan/code/Python/endpoint signature, fixture/detail checksums, source/current model metadata, explicit reused provenance and fresh-session throughput. Older/running source unsupported; no in-place or crash recovery in first slice. Tests added, not executed. Next ETA per measured lane; keep stacked gates and real H100 limitations.

- Historical ETA candidate after #64: explicit read-only compatible terminal history, measured complete fresh-lane wall time, median exact or labelled same-model/dataset other-batch fallback, active elapsed and bounded two-slot/sequential model scheduling. Unknown/overdue lanes suppress total ETA. Approximate periodic progress, no adaptive policy change. New tests added, not executed; cross-plan history, calibrated prediction error and detailed per-Worker phases remain open. Preserve stacked gates.

- Worker observation candidate after #65: logical slots, explicit phase, model/dataset/batch/strategy/repeat, lane/phase duration, native attempts/returns/current question count, last outcome, periodic console and checkpoint/final snapshots. No GPU attribution or independent heartbeat. Added unit tests, not executed. Next cross-plan ETA compatibility and practical consolidated acceptance; preserve predecessor gates.

## 2026-12-10 benchmark continuation
- #62–66 merged after public-repository runner recovery, 10/10 Hosted CI and exact-head Review CLEAN; final CPU 392 passed, browser loopback double PASS. Main f918455 tree matches reviewed #66. #67 closed; #61 superseded. See Issue #67 for evidence. No actual H100 acceptance yet.
- Cross-plan ETA candidate: strict source signature reconstructed from its own plan, compatible execution policy, model and exact fixture filtering, current server-reported identity check and discard, conflicting historical identities rejected. Resume gate remains unchanged; no cross-dataset extrapolation or production changes. Next: measured ETA error, abnormal interruption recovery, real dual H100 acceptance.

- #68 merged at 386d0e9 (397 CPU passed, Browser loopback PASS, exact-head official Review CLEAN). Abandoned output recovery candidate: local OS writer lease, explicit operator stopped/drained confirmation, recover only indexed complete paired lanes from compatible running/persistence_failed matrix, ignore orphans, fail closed on damage, new output only. No power-loss durability guarantee or Windows/H100 live acceptance. Next ETA calibration and staged workflow; preserve real tests.

- #69 merged at a17b15d (405 CPU PASS, Browser loopback PASS, exact-head Review CLEAN); Linux lease/kill regression passed, Windows/H100/power-loss pending. ETA error candidate freezes lane predictions before execution, records fresh identity-coherent actual vs predicted errors and separately unknowns; bounded same-session fallback correction only after 3 prior observations. No cross-session calibration or automatic model policy. Next staged workflow, real ETA error and dual H100 acceptance.

- #70 merged 4253676 (410 CPU PASS, browser loopback PASS, exact-head Review CLEAN). D3 vision P0: independent local CLI with one image/all 16 noul questions; default reproducible 20 strata x16 scene configurations (illustrations, not photos), external photo-style pilot manifest import, quality and latency/GPU summaries. Tests added pending gate. Real RTX2070/H100 D3 response, image quality/external validity and text-D3 adapter remain unverified. No automatic operational decisions or external traffic.

- D3 vision #71 first CI 426 PASS, two P2 review findings (truncation and overflow) fixed; latest exact-head gate pending. Image-level terminal resume/within-model ETA candidate only: strict signature, OS writer lease, checksum and raw-score verification, full image requests reused; fresh performance separated, new directory only. No crash recovery, GPU/model deployment or real inference claims. Preserve #71 dependency gate.

- #72 merged 51bb058 (432 CPU PASS, browser loopback PASS, exact-head Review CLEAN). D3 statistical diagnostics candidate: first-repeat, variant-separated sample support, nominal Wilson recall/specificity, descriptive fixed threshold sweep, high-confidence errors; paired complete identity-verified models within one run using equal-scene accuracy and stratified bootstrap, no inference of real-world generalization/significance. Regression tests pending; preserve actual RTX/H100 and independent photo validation.

- #73 merged 1840cd7 (438 CPU PASS, browser loopback PASS, exact-head Review CLEAN). D3 synthetic photo dataset curation candidate: offline operator-supplied fictional photos, anonymized normalized PNG and blank independent review forms, distinct pseudonymous reviewers and operator attestations, strict image/label/provenance checks, agreed binary gold only, disagreements unknown, per-question support gate/report. New schema imported separately. No actual expanded photo corpus or human reviews yet; near duplicates/independence and external validity remain open. No real inference, automatic acquisition or operational action.

- #74 merged 57f27d3 (452 CPU PASS, browser loopback PASS, exact-head Review CLEAN). D3 local one-reviewer UI candidate: selected CSV only, loopback token/origin checks, explicit per-predicate labels and drafts, navigation/resume, optimistic revision and atomic replacement, cooperative lease shared with build. CPU and dedicated Chromium interaction tests pending; no multi-user authentication, actual human labels, independent corpus or GPU evidence.

- #75 merged 00c9809 (461 CPU PASS, original browser + dedicated maritime Chromium PASS, exact-head Review CLEAN). D3 native text candidate: explicit local synthetic matrix only, NOUL/Choice strict validation, conservative configured cap 16, same plan/backend cap, no default discovery or production profile activation. Single worker, no custom data/LAN/remote endpoints. Real typed compatibility/context/performance still pending. Existing strict continuation fingerprints retained.

- #76 merged ac250cb (479 CPU PASS, both browser scripts PASS, exact-head Review CLEAN). D3 local acceptance candidate: five synthetic calls/model, contrast text and pixels, maritime 16-score contract, before/after tag identity, local only, no automatic full run or quality claims. Mock regressions pending, actual RTX2070 results needed.

- #77 merged 86e1178 (486 CPU PASS, both browser E2E PASS, exact-head Review CLEAN). User prioritizes real/public and photorealistic images, procedural illustrations smoke only. Candidate offline SeaDronesSee ODv2 positive-only import: source license/official validation attestation and verified group CSV, source digest, one per group, exact pixel duplicate removal, no unmarked negatives, suppress misleading metrics. Real download/format verification, reviewed negatives, independent photo corpus pending. No live operational use or model inference claim.

- #78 merged b275e41 (491 CPU PASS, two browser E2E PASS, exact-head Review CLEAN). Source acquisition blocked by DNS for official/HF domains. Candidate #79 adds documented not_used category-zero compatibility and conservative source.video grouping draft (metadata absent excluded, never claims independence, same recording cannot be split). Actual original data/metadata coverage and full positive-negative corpus remain pending. No synthetic quality expansion.

- #79 merged 33be861 (495 CPU PASS, both browser E2E PASS, exact-head Review CLEAN). User prioritizes simple photorealistic 40-image pilot over public data blocker. Core8 schema candidate with 8 keys, manifest-scoped metrics, unchanged old schemas. Separate delivered 40-image ZIP (8 x 5, provisional single assistant review, low-resolution mixed contact sheet/photo crops, no independently verified independence). No real GPU results. Expand to 120 only after pilot feedback.

- #80 merged a1dde25 (500 CPU PASS, both browser E2E PASS, exact-head Review CLEAN). D3 trusted LAN integration candidate for vision, acceptance, native text: explicit RFC1918 HTTP, synthetic fixtures only, external fictional image attestation, public real-photo schema blocked on LAN, remote GPU default none/optional SSH, one worker, no production activation. No actual Windows/H100/SSH or routed GPU attribution evidence. Pilot40 binary upload remains blocked; user has local ZIP/patch.

- 2026-12-11 #82 MERGED 4b00e04 (514 CPU PASS, both browser scripts PASS, official exact-HEAD Review CLEAN); exploratory Pilot40 baseline archived. Retain frozen dataset, labels, results and original report checksum; direct DOCX binary archive remains outstanding. Follow-up research candidate: independent higher-resolution fictional scenes, separate evaluation split and two independent label reviews; distinguish resolution-only paired controls from new-scene generalization. Keep thresholds frozen for held-out comparison, report accuracy/precision/recall/F1 with support and unknown counts, latency and throughput separately; no claim that larger model or lower threshold is generally superior. Real GPU telemetry, concurrency testing and any cross-model cascade remain separately gated, opt-in research only; no production activation, no real sensitive data or external transmission. Do not mark expansion or live acceptance completed.

- #83 merged 670b0fb1 after exact HEAD 4e2073b3, CPU 48755020751 and both browser checks 48755020696 PASS, official Review CLEAN. #84 candidate: user has no inference host available; sequential Kev/Clef full 9B quality CLI with explicit endpoint, offline plan, separate native matrix child processes, durable stage exit status, fresh directory, continue only on recorded normal benchmark failure. Stop on ambiguous exit or interruption; no auto recovery, ZIP creation, actual inference or GPU acceptance. Default tags historically observed, current installation unverified. Existing matrix code/signatures and production policy unchanged.

## 2026-12-13 AARM Framework Installation Update
- `DME-001`: Official AARM framework (`hun186/ai-project-md-template` v1.0.0 @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`) installed and merged via PR #85 (`a0ec467231c61fc0fb12b99d07b3eb2243a1e2fb`). All prior `.ai/{decisions,backlog,memory}.md` entries and project-specific gates preserved. Historical design artifacts (`specs/mvp.md`, `KI-004`) remain pending.
- PR #86 merged (`0a000a67e941f2c6b7cd9a5568c688edbcef6b8d`): simplified `/v1/screen` & `/v1/screen/jobs` endpoints, `Requirement` `{id, text}` shorthand, `document_mode="auto"` unified across all consumers, and large-batch async jobs.

## Cross-agent claim fields
For each active item record owner/session identifier (non-sensitive), repository, base SHA, branch, PR link, last checked UTC, acceptance and evidence reference. Claim is advisory, not atomic; coordinate overlapping work using `.ai/COLLABORATION.md`. Recheck remote state before assigning or updating; keep stable IDs (`DME-*` / `BL-*`) and reconcile conflicting changes. Done requires actual acceptance evidence.

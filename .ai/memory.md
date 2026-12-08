# DME project continuation
As of 2026-12-08. All CI counts below refer to the checked PR HEAD, not a claim of real model validation.
- #1 MERGED 1cfe97901d77a5388de910a41824c136d80f3e3a; 20 tests, Codex clean, CI 47972000062.
- #2 MERGED 805cccad3319a74a7ee93232d79d02c20c050f4c; 21 tests, Codex clean, CI 47972939114.
- #3 MERGED 3830216cc1ae6d74a4820418b0ae81b9190850a3; 21 tests, Codex clean, CI 47973183364; scale 44 docs × 100 aspects.
- #4 MERGED bd022d5dcce6900c4d4e31647acaf90c099c274e; 23 tests, Codex clean, CI 47973375562.
- #5 MERGED 8e5ca5e4e387957713be3ab930bce3066a4967a6; 31 tests, Codex clean, 2 resolved findings, CI 47974189639; pinned model launch and identity preflight, real model still unverified.
- #6 MERGED 36408f585de02fc2f5c6021cf8a61080bef6fb92; 24 tests, Codex clean; provisional project memory.
- #7 MERGED 6998b81da783f4188f89ba2a635f66cc1188defb; 26 tests, Codex clean; Chinese/English question control fixture.
- #8 MERGED 77f98e6102bee442acc50932024d69c90ebef7b3; 42 tests, Codex clean, CI 47981247129; explicit section compiler, source spans, no unrestricted semantic parser.
- #10 MERGED ccb56c6ab91b38e2f6ca0f970532252b22a7f326; 38 tests, Codex clean, CI 47981592890; local Excel CLI, no browser XLSX.
- #9 MERGED c157fbfececb996d9aca98cf4f071a219bc57d65; 40 tests, Codex clean, CI 47981433806; overlapping windows and candidate excerpts, not independently verified evidence.
- #11 MERGED 4dff4358a7b34709744e4019ea63fceffb6e2008; 47 tests, Codex clean, CI 47981815823; bounded process-local jobs, cooperative cancellation, no restart recovery.
- #12 MERGED 225e4a68f1e297376d212fc4095abcee517dd4bd; 59 tests and Chromium E2E PASS with loopback test double, Codex clean, CI 47982372927 and 47982372874. Integrated /demo workflow with actual API calls, no real model.
- #13 MERGED 9c1bab3abc134e57d3cb595077490f89ba7e87a7; 63 tests and Chromium E2E PASS, Codex clean, interruption finding resolved; CI 47982795040 and 47982795041. Operator-run acceptance bundle; no actual GPU evidence.
- #14 HEAD 817758bfd6583bd21655028aab71737adac6c506 at this checkpoint; #13 producer dependency integrated, documentation and producer-to-comparison regression added, exact-HEAD gates pending.
- Next verify #14 gate and integrated main CI, then actual H100 synthetic smoke/full acceptance when an authorized runtime is available. No real model, GPU, formal data or deployment access. The remaining blocker is runtime evidence, not mock test coverage.
- Autonomous max 10 PR per round; do not bypass exact-HEAD Hosted CI and official Codex Review. Escalate substantive security/scope/licensing decisions only.

## Superseding checkpoint through PR #23 (2026-12-08)
- #14 MERGED 41d4fd81cf94710d51b5140b60ac0013d8a6c3cf; DME: paired Kev and Clef acceptance report.
- #15 MERGED 660a2908abb0e33d4ef19869229e5f200ac44b34; DME: preserve MVP checkpoint and remaining H100 gates.
- #16 MERGED 7721edc4e6d540059e3fad919d76e722bb9c2ac0; DME: accept original unstructured requirements without custom markers.
- #17 MERGED 31031c46e7c565def946cf66d79648f36530e92d; DME: bounded document scheduling primitive and two-axis benchmark roadmap.
- #19 MERGED 154203f4e9750facd3da74ddbf2ef74f3d6375dc; DME: experimental shared-state choice and multi-noul evidence probe.
- #20 MERGED 26a363727da2e2c826f59a43950b2c2426089cb4; DME: opt-in YAML model profiles and offline GLM endpoint inventory.
- #21 MERGED 7f357b69c70a5dd0b2f34f2848235eda9dbe9334; DME: structured state and mixed evidence comparison CLI.
- #22 MERGED 7c164458ec79bfc09d5aa35dafd93d5e5b6b01a9; DME: opt-in document parallel matching and two-axis benchmark.
- #23 MERGED e102f0966fcc4e7b141487a38cf45d3b1f695242; DME: enforce YAML execution budget in API and bounded jobs.
- Operator-reported Kev BF16 Ollama loopback HTTP 200 smoke: #18 comment 7506103624, three noul answers; #19 comment 7507156005, five mixed decisions, 336 input tokens, zero output tokens, curl 5.287387 s. Only two synthetic API smoke cases; not independent reproduction, full DME E2E, calibrated quality or throughput. Q8/Clef, model digest, GPU residence and VRAM remain unverified.
- #20 local YAML profiles and offline GLM inventory; remote HTTPS policy preserved; inventory not automatically activated. #21 object/string evidence comparison CLI. #22 explicit operator two-axis benchmark. #23 API/jobs shared process-local budget with task lock retained. No cross-process or cross-project GPU cap.
- #24 explicit endpoint pool OPEN at checkpoint; do not treat it as merged until exact-head gates verified. Next: endpoint identity/capability and observations, adaptive evidence/cascade integration, semantic requirement compiler, actual H100 operator tests. No formal data writes, external teacher calls, training or deployment.

## Superseding checkpoint through PR #30 and operator E2E (2026-12-08)
- #24 MERGED fd5e920 (explicit bounded endpoint pool); #25 MERGED 09fa9eda (checkpoint); #26 MERGED f50ea0f19e2558dc2dd81463dfc1b77471b428e7 (Ollama identity preflight); #27 MERGED ac14b9c961a52a5bfc940300a22327d8623c3626 (runtime observations); #28 MERGED c370971d717f062ad3ae0a80faa40c101d5ad360 (shadow evidence); #29 MERGED cf5b912473b7d16d9f3059d41f9b99bafec4190f (ranked window audit); #30 MERGED 88709c07a0044fb76ff69a6667324e5910b1d46c, HEAD 36fa3b11da3f8f1715fac4e9aef7c7f6eaa6516b, Hosted CPU CI 48019192023 / Chromium 48019192045 both passed, official Codex clean exact HEAD and zero unresolved threads.
- Operator E2E details: docs/operator-stress40-baseline.md. Small 501 chars/5 requirements, 7.155886 s, 6 requests, all six core links. Stress 14,900 chars/40 requirements, 221.318424 s, 288 requests, classification F1 .863636, evidence char F1 .632800, zero failed/incomplete pairs. Single GPU operator inference only; no hardware telemetry. No independent model execution or formal acceptance.
- #31 grouped evidence accounting P2 fix HEAD 22776b1a15519334f1dc42a1d1e9412592e324c9; thread resolved, new exact-HEAD CI/review pending at this checkpoint. #32 shared-window primitive HEAD 76de8e62c6fa85410487c442ad94a20f853fab59 OPEN at checkpoint; no API wiring or real inference. Verify status before proceeding.

## Superseding checkpoint: shared audit and targeted recovery (2026-12-08)
- #31 MERGED e85a3a934ff2c65cbdbb6a4c87256f85a8d164a3 (partial grouped negative probe accounting, review finding resolved); #32 MERGED d0b29486bad33fec28eb3523ff0277494e941c8c (shared-window primitive); #33 MERGED 8ad11452a19e00f3eaa6d26eed8b7ea6c3897b8e (operator baseline and durable memory).
- #34 MERGED d53492c36334b05d747e406a2be7787801667b82; HEAD fe1226ccf386eb12f3c0e922d4c8254564ec997e; CPU 48036215224 and browser 48036215213 success, official exact-HEAD review clean. shadow_shared integrated into sync/jobs. Stress shape synthetic dispatch verifies 190 evidence physical calls vs 280 with batch20, unchanged 3800 evidence questions; no measured speedup.
- #36 MERGED 74c37cb0e9587b03d6a523c134c0a005d80602b5; extended 8-strategy gold comparison, CPU/browser 48041119794/48041119795 success, official review clean. #35 MERGED e31041a9e17cf664c171503c05ebadc69bc2c510; HEAD 0d32360f58ea3d8a261b69061b8be316094dedbd; CPU/browser 48041194785/48041194743 success, official review clean. Passage scores/diagnostics additive; original baseline unchanged.
- #37 MERGED 9384983e77717161e68afbbd2c252538efdbf663; HEAD c176856adce7ec64e3fb3a80181a7f8b94698874; CPU 48044154797/browser 48044155068 success, official exact-HEAD review clean, no unresolved threads. recovery_question_budget default 0; up to 12 additional questions per pair, two per local target, stop on first candidate/failure/budget. Separate recovery block, no baseline promotion or initial candidate modification. #38 offline incremental recovery metrics OPEN, HEAD bf828da08df3c7caa85d70e3372bb9c7c1244678; exact gate pending at checkpoint.
- Operator currently has no H100 access; plans next-day Kev Q8 / Clef Q8 comparison against Kev BF16 using same original DME revision, request, batch20, shadow_audit and GPU configuration. Verify installed model names and precision; no assumption of actual GPU residence. Do not require operator upgrade or new mode for model-only comparison. No new inference/training/deployment.

## Magnitude continuation (2026-12-08)
- #38–#44 and #46–#48 merged; #49 MERGED 8d81844f0a3871486a19a024f884d332ebecac0c; exact HEAD 04f32ac67206bdcaa96e774acf25d811a08ce65b, CPU 48078295254 / Chromium 48078295321 PASS, Codex clean and resolved path finding. #45 was closed/superseded by #46, not merged. #39–#44 and #46–#48 include benchmark, grouped/shared, context envelope, usage and advisory planning; all new strategies opt-in.
- Operator Magnitude Kev Q4_K_S categorical stress40: 8 calls/160 decisions, 148.936s, TP20 FP3 FN0 TN17 F1 .930233; no passage evidence. See docs/operator-magnitude-stress40.md for provenance and limitations. #50 OPEN at checkpoint; B/C evidence paths require exact-head CI/review and real operator test. Do not compare its unmeasured speed with native or infer SSD offload from UI.

## Generative evidence continuation (2026-12-08)
- #50 MERGED ba507ef99ece1a445a7979ef87b18c10def4796c, B/C evidence paths; #51 MERGED 61bf19061aa67638f51d7cfa32cddbe41fac0445, baseline checkpoint. Both exact-HEAD Hosted CPU/browser passed and official review clean. Operator B/C measured on Magnitude Kev Q4: B classification F1 .930233/evidence F1 .046466; C .580645/.245478; six of eight selection batches all empty in both; B last batch repeated eight IDs for 15 requirements. See docs/operator-magnitude-bc-stress40.md. No model root cause or causal hardware claim established.
- #52 D candidate OPEN at this checkpoint; independent evidence batch, boolean target verification, bounded split and explicit incomplete coverage. Verify gate before running operator instructions. Retain A/B/C; no external models or production writes.

## Local evidence continuation (2026-12-08)
- #52 MERGED e64441fe2593edb13e9df276d2aea64990642265; exact HEAD 7ebc6872673f409107f5d8f415ac094510ad129f CPU 48086226135/browser 48086225984 PASS, official review clean. #53 MERGED 58849f701fc7041e9e37466de0ad4546dc219a73; exact HEAD 234be0e7bdaa06de74c5638b6ac5a526b3ee00f4 CPU 48086572450/browser 48086572227 PASS, review clean. D real operator results recorded in docs/operator-magnitude-d-stress40.md; Selection5/Boolean/Adaptive evidence F1 .088534/.410976/.496817, full spans 11/21/20 of 22, all classification F1 .930233. Positive-window methods exclude 136 window-pairs; no failed/incomplete planned calls. #54 E local candidate refinement OPEN at checkpoint, #55 source-bound incremental offline comparator candidate; verify exact gates before use. Preserve existing D artifacts, no initial reclassification, later missing-event recovery separate.

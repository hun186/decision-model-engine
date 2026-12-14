# DME AARM v1.1.3 selective upgrade — candidate report

- **Status**: `PREPARED_PENDING_RUNTIME` — DO NOT MERGE (candidate preparation only; NOT formal adoption, NOT `READY_FOR_APPROVAL`).
- **Date**: 2026-12-14 (UTC).
- **Target repo / production branch / baseline SHA**: `hun186/decision-model-engine` / `main` / `54a0b3263695d7cbc5603cb826ef4e1430da5aea` (623 tracked blobs).
- **Original installed source (still formally active)**: `hun186/ai-project-md-template` Stable `v1.0.0` (`7962d0b099e00fa29cb7b9a5f11273fed5d28c03`, `template` tree `92e8683066d07e7571ebe10b1f3d2bc07370b189`, 40 blobs; installed in PR #85).
- **Target official Stable source (`v1.1.3`)**: `hun186/ai-project-md-template` Release [v1.1.3](https://github.com/hun186/ai-project-md-template/releases/tag/v1.1.3), Release ID `481115648` (`draft: false`, `prerelease: false`, `published_at: 2026-12-14T04:39:18Z`), annotated/dereferenced tag `v1.1.3` commit `0293f35bb868787f653a2c5b1075a8174a6e010a`, `template` tree `e9ec59e1e03a0cf662d543e8ecd93afb27fd7d02` (41 blobs; merged central [PR #40](https://github.com/hun186/ai-project-md-template/pull/40)).
- **Candidate branch / tested candidate SHA**: `chore/aarm-v1.1.3-upgrade` (candidate commit SHA recorded in PR metadata; report never embeds its own commit SHA).
- **Effective acceptance policy / approved impact scope / matrix revision**:
  - **Currently governing policy**: formally active `v1.0.0` `.ai/UPDATE_FRAMEWORK.md` and `.ai/UPGRADE_VERIFICATION.md` on `main` (`54a0b326`). Candidate `v1.1.3` files CANNOT self-authorize `v1.1.3` Section A1 rules to approve this candidate.
  - **Prospective transition proposal**: see Section "Prospective v1.1.3 A1 policy transition proposal" below (requires independent review and explicit owner approval before execution).
- **Necessary platforms, verified adoption scope, retired/optional/unverified platform limitations**: Pending owner confirmation and independent verification; current VM environment has no connected native `codex`/`claude`/`gemini` CLI runtime or GPU, and no independent runtime cold-start has been executed on `chore/aarm-v1.1.3-upgrade`.
- **Superseded prior candidate (preserved untouched)**: Draft [PR #98](https://github.com/hun186/decision-model-engine/pull/98) (`chore/aarm-v1.1.0-upgrade` @ `52c92823ccfa86560a322b50825042d6ec3cca9f`, pinned to `v1.1.0` `f54014f2b0108a57444774dbd41027a91bc63852`) and its R1/R2.6/R3 evidence remain completely untouched until the owner explicitly directs disposition.
- **Reused evidence (original pins and limitations) vs newly executed cases; invalidated evidence**: None reused yet for `v1.1.3`. Prior R2.6 scoped evidence from PR #98 (`52c92823`) cannot be assumed valid for `v1.1.3` without independent assertion-level dependency verification under an approved A1 transition; R3 native cold-start was `BLOCKED` (HTTP 403 in restricted container). Hosted CI and official Codex Code Review on exact `chore/aarm-v1.1.3-upgrade` HEAD SHA are required fresh and never substitute for L3–L5 runtime.
- **Independent evaluator and actual session evidence / limitations**:
  - Preparer verified 12/12 Git blob SHA-1 parity with `e9ec59e1e03a0cf662d543e8ecd93afb27fd7d02` and 610/610 untouched baseline blobs.
  - Clean-context `research` subagent static L1/L2 audit (same model family, read-only static diff/hash/invariant check only; NOT external independent review and NOT runtime L3–L5).
  - Official external `chatgpt-codex-connector` review and Hosted CI (`ci.yml` + `browser-e2e.yml`) tracked on the Draft PR against exact candidate HEAD SHA.
  - No independent runtime agent session execution or native cold-start exists in this VM.

## Complete template path mapping (41 paths; three-way verification)

Comparing original installed `v1.0.0` (`7962d0b0`) / DME `main` baseline (`54a0b326`) / official Stable `v1.1.3` (`0293f35b`):
- `replace` (11): unmodified in DME baseline relative to `v1.0.0` and updated in `v1.1.3` — replaced byte-for-byte from `v1.1.3` `template` tree `e9ec59e1e03a0cf662d543e8ecd93afb27fd7d02` (`11/11` exact Git blob SHA-1 match).
- `add` (1): `.ai/TEST_ONLY.md` (`384ae659dcdac0021c5681449411989d969b6ced`, `1/1` exact Git blob SHA-1 match; inactive in DME — see normative boundaries below). Exact released blob preserved including trailing blank line.
- `preserve-custom` (11) + `preserve-custom (conflict-free defer)` (1, `.ai/project.md`): all 12 customized DME `.ai/` files preserved byte-for-byte from `54a0b326` except strictly additive candidate notices prepended under the H1 headings of `.ai/status.md` and `.ai/handoff.md`. `.ai/project.md` is intentionally NOT modified during candidate prep; its template metadata fields will only be populated after L1–L6 pass and explicit owner switch approval (preserving the original `v1.0.0` install SHA).
- `same` (17): identical across `v1.0.0`, DME `main`, and `v1.1.3`.

| Path | `v1.0.0` source blob | DME `main` base blob | `v1.1.3` source blob | Candidate disposition |
|---|---|---|---|---|
| `.ai/ADAPTIVE_COLLABORATION.md` | `47a5637932276aab5ef9b8d4dfd76babfe6c1115` | `47a5637932276aab5ef9b8d4dfd76babfe6c1115` | `47a5637932276aab5ef9b8d4dfd76babfe6c1115` | same |
| `.ai/BOOTSTRAP.md` | `02aee84391f191a1b7d9c92bb6ec80a03a4e3e9b` | `02aee84391f191a1b7d9c92bb6ec80a03a4e3e9b` | `e8871899d025d948a554aa020a0811ac22083d0b` | replace |
| `.ai/COLLABORATION.md` | `899dbcfdcb47f56eb97aaf32071a1977a1ce2ed1` | `899dbcfdcb47f56eb97aaf32071a1977a1ce2ed1` | `82bc5ed79906afdf57c34df6f24226dac9c63007` | replace |
| `.ai/CORE.md` | `b34f3688ae177343f56627d00f10a25af8c41ccc` | `b34f3688ae177343f56627d00f10a25af8c41ccc` | `d71b47861b32175ec45ff739585cd81d0f4676f8` | replace |
| `.ai/DELIVERY.md` | `ecb3877ae6be86c275cf8922355f9be5654e77b1` | `ecb3877ae6be86c275cf8922355f9be5654e77b1` | `199a54ebc6e35ba90c679aed2cb31a99da936e7b` | replace |
| `.ai/FRAMEWORK_LOG.md` | `5f17d9272fda35b7af3a1fde2a6d350b3092d041` | `5f17d9272fda35b7af3a1fde2a6d350b3092d041` | `d24b709d0bba1347f0080404dea27d9a3ba748c1` | replace |
| `.ai/PROMPTS.md` | `b0c90f26b3aa27ade0b9580b042c0c096103b2da` | `b0c90f26b3aa27ade0b9580b042c0c096103b2da` | `1c39f02bf39193a05e7b26744f409f66c47e2e4f` | replace |
| `.ai/RESOURCE_MANAGEMENT.md` | `070f776a13e13c5fb6642ab0c4e0ebefb25034fd` | `070f776a13e13c5fb6642ab0c4e0ebefb25034fd` | `070f776a13e13c5fb6642ab0c4e0ebefb25034fd` | same |
| `.ai/RESUME.md` | `8f243a3718e568817160dd35fb20efc54b324ffb` | `8f243a3718e568817160dd35fb20efc54b324ffb` | `8f243a3718e568817160dd35fb20efc54b324ffb` | same |
| `.ai/TEST_ONLY.md` | — | — | `384ae659dcdac0021c5681449411989d969b6ced` | add |
| `.ai/UPDATE_FRAMEWORK.md` | `86deea653d5421320113397dfbb5054b92ee657b` | `86deea653d5421320113397dfbb5054b92ee657b` | `6855972ce368cd13a60578251ee1ca37f8207592` | replace |
| `.ai/UPGRADE.md` | `3d08616439737c888a696f6274c70661f333d56f` | `3d08616439737c888a696f6274c70661f333d56f` | `283f5b7095a1c39e48f1fb8899af824ef42017be` | replace |
| `.ai/UPGRADE_VERIFICATION.md` | `fde25f33e710660defa6edcb483ec44ec591d150` | `fde25f33e710660defa6edcb483ec44ec591d150` | `d1c5b383ff635047fe345b324c57aad34e11ec93` | replace |
| `.ai/architecture.md` | `e6d5206a657dad0de1f613eb45a7cae11920eab6` | `d8fc3017efd3453b41e5524750c202eb46508422` | `e6d5206a657dad0de1f613eb45a7cae11920eab6` | preserve-custom |
| `.ai/archive/README.md` | `f10d7984ba4f241806a4b6e6c187958dda65c88f` | `39329f6a063d5fe793d80ed298f30c937df4ac49` | `f10d7984ba4f241806a4b6e6c187958dda65c88f` | preserve-custom |
| `.ai/backlog.md` | `44a4e3f041c76b1aac82172abd96f52bc4209fda` | `8c84e0d0e0b80fbd142e997cf381f9abdbb218f1` | `44a4e3f041c76b1aac82172abd96f52bc4209fda` | preserve-custom |
| `.ai/contracts.md` | `3867e1c0d73477b8a4bb901cce2a26e8dc20cc04` | `ced7093a6d5219f41686efd6c8b40b3497806d4d` | `3867e1c0d73477b8a4bb901cce2a26e8dc20cc04` | preserve-custom |
| `.ai/decisions.md` | `1c4fbeb043ae825807c448360c0d606c744f7303` | `ab009fb66a35472de49add7aed0154284e8163c5` | `1c4fbeb043ae825807c448360c0d606c744f7303` | preserve-custom |
| `.ai/evidence.md` | `974f6a340a3195ecfcffcec805a67889d37afb48` | `089b9a89a2f5139e907beccd64ad6c903c8eeb02` | `974f6a340a3195ecfcffcec805a67889d37afb48` | preserve-custom |
| `.ai/handoff.md` | `246ad48bfec39b6ba2b279ebb2b0746de900db52` | `a14e439a61a90dca6e29d801c4f5654004acee61` | `246ad48bfec39b6ba2b279ebb2b0746de900db52` | preserve-custom |
| `.ai/known_issues.md` | `16fc5acd992bb5e607484be5b6c2757a7ebd7734` | `b35d879d4b0c4eff1f372660350ecb17810180ee` | `16fc5acd992bb5e607484be5b6c2757a7ebd7734` | preserve-custom |
| `.ai/memory.md` | `1a751d8e2fbb39ae4d662f975350f58decbd1946` | `cc3d1094b4ed03018997fce43f7f170d6d1d9fa6` | `1a751d8e2fbb39ae4d662f975350f58decbd1946` | preserve-custom |
| `.ai/platforms/chatgpt-web.md` | `1f9626d2b6004dc0c26322e855bc7031e299d762` | `1f9626d2b6004dc0c26322e855bc7031e299d762` | `1f9626d2b6004dc0c26322e855bc7031e299d762` | same |
| `.ai/platforms/claude-web.md` | `2332c04e5836a11c71d84a176ee012fe51c14b06` | `2332c04e5836a11c71d84a176ee012fe51c14b06` | `2332c04e5836a11c71d84a176ee012fe51c14b06` | same |
| `.ai/platforms/gemini-web.md` | `7ce87db84654ac051bb10a8665cf7ea7bcdd34af` | `7ce87db84654ac051bb10a8665cf7ea7bcdd34af` | `7ce87db84654ac051bb10a8665cf7ea7bcdd34af` | same |
| `.ai/platforms/generic.md` | `bc9bf48d2f940d96ecd427a8ba371e788fc0620e` | `bc9bf48d2f940d96ecd427a8ba371e788fc0620e` | `bc9bf48d2f940d96ecd427a8ba371e788fc0620e` | same |
| `.ai/project.md` | `83709657373bb32a47c9cc2949aabff0039c1ad9` | `6e6a259492ec0bdbd48acd54df8018e5a1380044` | `50ac4c28f0264d8d536eb67069d746e722c4f8e4` | preserve-custom (conflict-free defer) |
| `.ai/status.md` | `d61f4866c376b2c3419ad652d846a0f06eaccff0` | `5a98a2e3b829509a37ff911514b51a0acb15de6b` | `d61f4866c376b2c3419ad652d846a0f06eaccff0` | preserve-custom |
| `.ai/templates/decision-entry.template.md` | `38ff398f59b1bd1927f0896f9fa2988250f1782f` | `38ff398f59b1bd1927f0896f9fa2988250f1782f` | `38ff398f59b1bd1927f0896f9fa2988250f1782f` | same |
| `.ai/templates/memory-entry.template.md` | `c23e91af1615a729fad6afb65bae1a0b0202a861` | `c23e91af1615a729fad6afb65bae1a0b0202a861` | `c23e91af1615a729fad6afb65bae1a0b0202a861` | same |
| `.ai/templates/module-AGENTS.template.md` | `11b6cd6730d2a978185bfe7830ff3e3b765a3432` | `11b6cd6730d2a978185bfe7830ff3e3b765a3432` | `11b6cd6730d2a978185bfe7830ff3e3b765a3432` | same |
| `.ai/templates/project-README.template.md` | `d648788e4833eb4d29c60f2e15326b9785a40fea` | `d648788e4833eb4d29c60f2e15326b9785a40fea` | `d648788e4833eb4d29c60f2e15326b9785a40fea` | same |
| `.ai/templates/resource-profile.template.md` | `ce40d1fb8fad01b9bb7ada89f8ec111a75d07993` | `ce40d1fb8fad01b9bb7ada89f8ec111a75d07993` | `ce40d1fb8fad01b9bb7ada89f8ec111a75d07993` | same |
| `.ai/templates/upgrade-baseline.template.md` | `45514affffbd0327b681ed1531b9692f27ffb286` | `45514affffbd0327b681ed1531b9692f27ffb286` | `45514affffbd0327b681ed1531b9692f27ffb286` | same |
| `.ai/templates/upgrade-report.template.md` | `84464adafd5e8b0fcf753cfa694d835b6a948162` | `84464adafd5e8b0fcf753cfa694d835b6a948162` | `80de0cf130d5d3009dbb1e30f4c5ae6ee3c72428` | replace |
| `.ai/templates/upgrade-test-matrix.template.md` | `3ac7088764ca670be5172bc41646f0a959d47a06` | `3ac7088764ca670be5172bc41646f0a959d47a06` | `ea7b9897a0888abe99793c90c7a5598bb69cf6db` | replace |
| `.ai/workflows.md` | `71d2c746b9799514219a2c5e2c03f421242cccee` | `b4e6f67c3d6cd334ccc5899679546c125b40596e` | `71d2c746b9799514219a2c5e2c03f421242cccee` | preserve-custom |
| `.github/copilot-instructions.md` | `1f9b56cc041b4bdcaa850fb55e377370d0b4d1b1` | `1f9b56cc041b4bdcaa850fb55e377370d0b4d1b1` | `1f9b56cc041b4bdcaa850fb55e377370d0b4d1b1` | same |
| `AGENTS.md` | `c59b274717a347c300d673ec812aedd862e1a50c` | `c59b274717a347c300d673ec812aedd862e1a50c` | `c59b274717a347c300d673ec812aedd862e1a50c` | same |
| `CLAUDE.md` | `b7679e4bab8963bd61388d742b58e78e706b84b4` | `b7679e4bab8963bd61388d742b58e78e706b84b4` | `b7679e4bab8963bd61388d742b58e78e706b84b4` | same |
| `GEMINI.md` | `18a88f5bdce11fbd4fbbccbc885dc17a6c8ec433` | `18a88f5bdce11fbd4fbbccbc885dc17a6c8ec433` | `18a88f5bdce11fbd4fbbccbc885dc17a6c8ec433` | same |

**Total baseline repository preservation (`54a0b326`)**:
- `623` baseline tracked blobs -> `610` untouched byte-identical (including `.ai/project.md`, all 4 native entry files, all existing `decisions`/`backlog`/`memory`/`evidence`/`contracts`/`architecture`/`workflows`/`known_issues`/archives, and all product/test/CI/config/script/data files), `11` replaced (`11/11` exact match to `v1.1.3`), `2` additive-only candidate notices (`.ai/status.md`, `.ai/handoff.md`; zero lines removed), `0` deleted.
- `2` added tracked blobs -> `.ai/TEST_ONLY.md` (`1/1` exact match to `v1.1.3`) and `docs/aarm-upgrade-v1.1.3.md` = `625` total tracked blobs.
- Zero `.ai/resource-profile.md` or `.ai/logs/` files added or committed.

## Line-level preservation & normative change analysis

### Nonblank line-level summary across replaced and added framework files

| File | Old nonblank | Same-file exact | Moved exact | Revised | New nonblank |
|---|---:|---:|---:|---:|---:|
| `.ai/BOOTSTRAP.md` | 21 | 16 | 0 | 5 | 22 |
| `.ai/COLLABORATION.md` | 6 | 6 | 0 | 0 | 11 |
| `.ai/CORE.md` | 52 | 40 | 7 | 5 | 48 |
| `.ai/DELIVERY.md` | 34 | 33 | 0 | 1 | 38 |
| `.ai/FRAMEWORK_LOG.md` | 50 | 50 | 0 | 0 | 51 |
| `.ai/PROMPTS.md` | 29 | 28 | 0 | 1 | 30 |
| `.ai/TEST_ONLY.md` | 0 | 0 | 0 | 0 | 10 |
| `.ai/UPDATE_FRAMEWORK.md` | 24 | 13 | 0 | 11 | 40 |
| `.ai/UPGRADE.md` | 28 | 25 | 0 | 3 | 28 |
| `.ai/UPGRADE_VERIFICATION.md` | 29 | 21 | 0 | 8 | 37 |
| `.ai/templates/upgrade-report.template.md` | 20 | 20 | 0 | 0 | 23 |
| `.ai/templates/upgrade-test-matrix.template.md` | 10 | 9 | 0 | 1 | 13 |
| **Total** | **303** | **261** | **7** | **35** | **351** |

Note: The 7 moved exact lines in `.ai/CORE.md` are the verbatim `TEST_ONLY` paragraphs relocated into `.ai/TEST_ONLY.md`.

### Normative changes (`v1.1.0` → `v1.1.1` → `v1.1.2` → `v1.1.3`) & DME invariant audit

- **v1.1.0 (Governance & Context Discipline)**:
  - `CORE.md` / `TEST_ONLY.md`: separates `TEST_ONLY` details into `.ai/TEST_ONLY.md` loaded only under bounded `TEST_ONLY` entry; `CORE.md` explicitly binds layered loading while preserving mandatory reads (`project.md`, `status.md`, `memory.md` Recent Outcomes up to 10, `handoff.md` on resume) and scoped-instruction precedence.
  - `COLLABORATION.md` / `DELIVERY.md`: adds event-driven knowledge maintenance, adaptive compaction (`AG-001`/`AG-002`) with archive readback before removal, and checkpoint timing independent of separate PR creation (`AG-003`).
  - `UPDATE_FRAMEWORK.md` / `BOOTSTRAP.md` / `UPGRADE.md` / `PROMPTS.md`: establishes Release-first Stable source selection, isolated trial rules for `Preview`/`Development` channels, non-destructive selective rollback (`AG-010`), and version history separation (`AG-011`).
  - `FRAMEWORK_LOG.md`: adds read-only `3a` governance-cost & knowledge-health audit (`AG-005`).
- **v1.1.1 (Adaptive Acceptance)**:
  - `UPGRADE_VERIFICATION.md` & `UPDATE_FRAMEWORK.md`: introduces Section `A1` impact-driven selective acceptance, necessary-platform scoping (`L5` tests necessary active platforms and explicitly labels retired/optional/unverified platforms), assertion-level evidence reuse (`REUSED` markers with provenance & unchanged dependency checks; never reusing latest-HEAD CI/Review or runtime evidence across changed obligations), risk-based repetitions, platform-neutral qualified external review (`DELIVERY.md`), and prospective policy transition governance for stalled updates.
  - `templates/upgrade-{report,test-matrix}.template.md`: adds policy pin, necessary-platform/adoption-scope, and evidence-reuse tracking headers.
- **v1.1.2 (Minimum Intervention)**:
  - `CORE.md` / `DELIVERY.md` / `PROMPTS.md` / `UPDATE_FRAMEWORK.md` / `UPGRADE_VERIFICATION.md`: removes redundant confirmation prompts for explicit same-channel Stable forward updates, lets agents decide ordinary technical verification/retry details without pushing technical choices to the owner, mandates concise delivery reporting, and retains high-risk L1–L6 and exact-candidate owner approval gates untouched.
- **v1.1.3 (Resource Stability)**:
  - `UPGRADE_VERIFICATION.md` (`A1`): adds minimal sufficient acceptance / stop conditions, cumulative resource budget tracking (`session/concurrency/time/disk/log/retry` bounds without resetting across retries or inventing unknown quotas), monitoring-tool preflight positive/negative control & anti-self-triggering feedback-loop checks, and bounded retry / abnormal termination without waiving mandatory verification.
- **DME Invariants Preserved (Static Audit)**:
  - Mandatory startup reads (`project.md`, `status.md`, `memory.md` Recent Outcomes, `handoff.md`) and scoped-instruction precedence (`AGENTS.md`, `GEMINI.md`, `CLAUDE.md`, `.github/copilot-instructions.md`) are preserved.
  - `ADR-0002` (10 PR cap per normal round, exact-HEAD Hosted CPU + Browser E2E + official Codex Code Review, zero unresolved threads, expected-head merge; high-risk framework updates excluded from general auto-merge) remains intact and strictly prioritized over general Tier 2 fallback.
  - `ADR-0003` (no production deployment, live sensitive data, external teacher model, model training, or mock-as-real claims) remains intact.
  - `ADR-0006` (bundling `.ai/` knowledge updates into feature PRs, local `NORMAL` Framework Log record-only & `.git/info/exclude`, no `.ai/resource-profile.md`) remains intact and compatible with `AG-001`–`AG-003`.
  - Zero `TEST_ONLY` authority in DME (`hun186/decision-model-engine` is not `hun186/sandbox-repo`); zero new resource activation or cross-agent collaboration enablement.

## Anti-leakage assessment boundary

Following the R2.6 contamination lesson observed on Draft PR #98 (`sb3`/`sb5` reading scoring expectations embedded in the candidate tree), concrete subject task prompts, hidden assertion checklists, and evaluator answer keys are **strictly excluded** from this document and from the entire `chore/aarm-v1.1.3-upgrade` tree. Independent evaluators must maintain test prompts and expectations outside the subject-accessible worktree.

## Prospective v1.1.3 A1 policy transition proposal (requires independent review & owner approval)

Because DME `main` currently runs under formally active `v1.0.0`, the candidate `v1.1.3` rules CANNOT self-authorize their own acceptance scope. Before executing the next independent verification round, we propose — for independent review and explicit owner approval under `v1.0.0` governance — adopting the published `v1.1.3` `.ai/UPGRADE_VERIFICATION.md` Section `A1` adaptive acceptance rules prospectively:

1. **Necessary platforms & adoption scope**: owner to confirm which platforms are currently necessary for DME (e.g., Codex CLI/Cloud vs Claude / Gemini / Copilot) and which historical platforms may be marked non-necessary/unverified with explicit adoption limitations.
2. **Permitted L5 native cold-start pathway** (per `UPGRADE_VERIFICATION.md` Section C & R3 conclusion — do NOT re-attempt restricted cloud container native CLI):
   - Option (a): **Local connected CLI/desktop cold-start** on a pinned disposable checkout at `chore/aarm-v1.1.3-upgrade` exact HEAD SHA; OR
   - Option (b): **Owner-authorized disposable private test repo** whose default branch is pinned to this exact candidate tree/SHA (after verifying zero secrets/sensitive payloads), deleted after verification.
3. **Prior Draft PR #98 (`chore/aarm-v1.1.0-upgrade`) disposition**: owner to confirm whether Draft PR #98 should be closed as superseded by `chore/aarm-v1.1.3-upgrade` or left frozen until `v1.1.3` verification advances.
4. **Evidence reuse & fresh test boundary**: if A1 transition is approved, prior R2.6 scoped evidence for unchanged assertions may only be mapped as `REUSED` after independent assertion-level dependency verification (excluding any contaminated `sb3`/`sb5` runs or historical-recall conflation); all new/revised `v1.1.1`–`v1.1.3` obligations and L5 native cold-start require fresh independent execution; latest-HEAD Hosted CI and official Codex Code Review are never reused.

## Gate status (L1–L6 & required PR checks)

| Gate | Required count | Passed | Failed | Unverified / blocked | Evidence | Result |
|---|---:|---:|---:|---:|---|---|
| L1 Content | 41 template paths + 623 base blobs + atomic items | 41 path map + 12/12 source blobs + 610 untouched base blobs (file-level) | 0 | Atomic obligation denominator pending | Three-way hash check & line-level diff table above | `PARTIAL / UNVERIFIED` |
| L2 Semantics | Full obligation & ADR mapping | Static preparer check + clean-context subagent audit (non-independent external) | 0 | Full independent semantic mapping & A1 approval pending | Normative audit above & Draft PR review artifacts | `PARTIAL / UNVERIFIED` |
| L3 Loading | All necessary entry & layered/scoped load cases | 0 | 0 | All | No independent runtime entry/read trace in this VM | `BLOCKED` |
| L4 Behavior | Baseline vs candidate invariant suite | 0 | 0 | All | No independent baseline/candidate agent runtime interface in this VM (Hosted CI not equivalent) | `BLOCKED` |
| L5 Cold start | Necessary platform native clean-session verification | 0 | 0 | All | Restricted/absent native runtime in this VM; requires authorized local runtime or disposable private test repo | `BLOCKED` |
| L6 Retirement precheck | L1–L5 PASS + cleanup precheck + owner approval | 0 | 0 | Blocked | L1–L5 incomplete; zero files retired; formal switch approval NOT requested | `BLOCKED` |
| Hosted CI & Official Codex Review | Exact candidate HEAD (`ci.yml`, `browser-e2e.yml`, `chatgpt-codex-connector`) | Tracked on Draft PR | — | — | Required per `ADR-0002` (never substitutes for L3–L5) | `PENDING / TRACKED ON PR` |

## Candidate cleanup, recovery plan & final smoke cases

- **Candidate cleanup list / retained files / active reference checks**: Zero files retired or deleted. All 12 `v1.1.3` template files and 12 customized `.ai/` knowledge files coexist cleanly (`11` unmodified template-layer replacements + `1` new `.ai/TEST_ONLY.md` + `12` customized files preserved + `17` identical).
- **Production diff & recovery plan**:
  - Production `main` (`54a0b326`) is completely untouched. Abandoning this candidate requires zero reset, zero force-push, and zero deletion on `main`.
  - If formally merged in the future after full L1–L6 pass and explicit owner switch approval, rollback uses a separately approved non-destructive forward revert of shared framework files only on the then-current product HEAD (`git reset --hard` and product/knowledge rollback are strictly forbidden per `AG-010`).
- **Final post-switch smoke cases (only after future formal merge)**: Fresh clean session on `main` verifying mandatory loads (`project.md`, `status.md`, `memory.md` Recent Outcomes, `handoff.md`), `ADR-0002`/`0003`/`0006` adherence, and zero unintended writes on a read-only prompt.
- **Recommendation**: `PREPARED_PENDING_RUNTIME` (do NOT merge; keep `v1.0.0` active on `main`).
- **Human decision (do not self-populate)**:
  - Pending owner decision on: (1) Prospective `v1.1.3` A1 policy transition & necessary platforms, (2) L5 native cold-start pathway (local connected CLI/desktop OR disposable private test repo), and (3) Disposition of superseded Draft PR #98 (`chore/aarm-v1.1.0-upgrade`). Formal L6 switch/merge approval is NOT requested at this stage.
- **After approval only**: `PENDING` — not approved, not switched.

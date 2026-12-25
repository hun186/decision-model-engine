# DME AARM v1.1.6 — selective upgrade continuation (PR #99)

> **COMPLETE (2026-12-25 UTC)**: PR #99 (`0e97a5787a7198ff13060b5be5270bb2c32eff1f`) was formally merged into `main` at `f62c022a0b1f402f74e7e4f860d5928f224db745` after passing L1/L2 static audit, Hosted CI 4/4, fresh-session Antigravity L5 cold-start (`#8054612902`), Owner independent human review & bound L6 approval (`#8054647140`), and post-switch smoke (`main` Hosted CI 2/2 PASS). The pre-merge snapshot below is preserved verbatim for audit traceability.

**PREPARED_PENDING_RUNTIME — DO NOT MERGE.** Candidate preparation only, not formal adoption or ready for approval.

- Target: `hun186/decision-model-engine`, `main` baseline `54a0b3263695d7cbc5603cb826ef4e1430da5aea`. Effective framework on `main` remains `v1.0.0` @ `7962d0b099e00fa29cb7b9a5f11273fed5d28c03`.
- Official Stable `v1.1.6` [Release](https://github.com/hun186/ai-project-md-template/releases/tag/v1.1.6), ID `495942921`, published `2026-12-24T10:15:50Z`, not draft/prerelease. Tag commit `43c804e65a2fbb14c54c90cd3414081c62d6a137` equals merged central [PR #45](https://github.com/hun186/ai-project-md-template/pull/45), template tree `1a4b7987624d3571220b997fbee9c722e6c742e4`. (`v1.1.5` @ `df867fab97f9914e5470d0905900781d91f65949` touched central `docs/` only, with zero `template/` changes.)
- Existing Draft PR #99 branch `chore/aarm-v1.1.3-upgrade` retained (no duplicate branch/PR); previous `v1.1.4` candidate `f0324e6637989f2e3b43da3e65659de90ebadb51` is the ancestor commit of this continuation. Resulting candidate SHA is recorded in PR metadata and verification checkpoints. Prior reports (`docs/aarm-upgrade-v1.1.3.md`, `docs/aarm-upgrade-v1.1.4.md`) and frozen Draft PR #98 (`52c92823ccfa86560a322b50825042d6ec3cca9f`) are preserved untouched.
- Owner explicitly approved advancing existing Draft PR #99 to official Stable `v1.1.6` (`43c804e6`), preserving all DME knowledge and ADRs (`ADR-0002`, `ADR-0003`, `ADR-0006`), and subsequently explicitly approved `ADR-0007` (2026-12-25): adopting the **Antigravity + independent human review** pathway so that official Codex Code Review remains **preferred when available (and optional to supplement later)** rather than a single-vendor hard lock, and scoping the necessary runtime platform for this upgrade adoption to **Antigravity** (preserving ChatGPT, Codex, Claude, Copilot, and Gemini entrypoints in-repo and honestly marking unverified platforms `UNVERIFIED` until separately tested).
- Under effective `v1.0.0` governance, candidate rules never self-authorize; L1–L6 gates, exact-HEAD Hosted CI (CPU + Browser E2E), independent human review (for Tier 3 high-risk changes when external bot quota is unavailable), true fresh-session Antigravity L5 cold-start verification (via disposable private isolated test repo default branch or local checkout), and bound L6 owner approval remain mandatory. No automatic merge to `main`.

## Exact source mapping and preservation

Complete 41-path template tree comparison (`v1.0.0` -> `v1.1.4` -> `v1.1.6`):
- **21 imported exact official `v1.1.6` blobs**: 18 updated from `v1.1.4` (table below) + 3 unchanged since `v1.1.3`/`v1.1.4` (`.ai/FRAMEWORK_LOG.md`, `.ai/UPGRADE.md`, `.ai/templates/upgrade-report.template.md`).
- **8 unchanged shared template/protocol files**: byte-identical across `v1.0.0`, `v1.1.4`, `v1.1.6`, and DME baseline.
- **12 customized DME project files preserved**: `.ai/evidence.md`, `.ai/architecture.md`, `.ai/backlog.md`, `.ai/contracts.md`, `.ai/known_issues.md`, `.ai/memory.md`, `.ai/workflows.md`, `.ai/archive/README.md` remain completely untouched; `.ai/decisions.md` preserves all historical decisions verbatim and adds owner-approved `ADR-0007`; `.ai/project.md` preserves all metadata (`v1.0.0` until post-merge adoption) and knowledge while syncing the delivery-gate bullet to `ADR-0007`; `.ai/status.md`/`.ai/handoff.md` update only the top candidate notice line (historical bodies preserved byte-for-byte).

### Increment from `v1.1.4` (`f0324e6637`) to `v1.1.6` (`43c804e6`)

All 18 updated rule/entrypoint files matched the uncustomized `v1.1.4` blobs before replacement:

| File | `v1.1.4` blob | `v1.1.6` blob | Summary of upstream scope |
|---|---|---|---|
| `AGENTS.md` | `c59b274717a347c300d673ec812aedd862e1a50c` | `74b7c0d748aa6457bbf79f2422c5a73a29c2a9e5` | AG-035 shared startup order (stages 0–3) & evidence distinction |
| `CLAUDE.md` | `b7679e4bab8963bd61388d742b58e78e706b84b4` | `1e7cbec786ea94fd1de1a2245f1103b765bec7f7` | AG-035 pre-Git root entry alignment |
| `GEMINI.md` | `18a88f5bdce11fbd4fbbccbc885dc17a6c8ec433` | `d9dd2b1ea2d88c73623b9669ca89d929da7f7763` | AG-035 pre-Git root entry alignment |
| `.github/copilot-instructions.md` | `1f9b56cc041b4bdcaa850fb55e377370d0b4d1b1` | `a5a25643a4c09e2b2f0625a6009e50295634d150` | AG-035 pre-Git root entry alignment |
| `.ai/platforms/chatgpt-web.md` | `1f9626d2b6004dc0c26322e855bc7031e299d762` | `11820fe07b0c877ffdd407f67bfd851e1e5bc12a` | AG-035 shared startup order reference |
| `.ai/platforms/claude-web.md` | `2332c04e5836a11c71d84a176ee012fe51c14b06` | `1976c5906405b3ae7e627f21d568afff205c82c5` | AG-035 shared startup order reference |
| `.ai/platforms/gemini-web.md` | `7ce87db84654ac051bb10a8665cf7ea7bcdd34af` | `c0adb6a867658294408a04a9692c7122ef2ad189` | AG-035 shared startup order reference |
| `.ai/platforms/generic.md` | `bc9bf48d2f940d96ecd427a8ba371e788fc0620e` | `4a1b103765e8c1e31d90590c8e549330a3e409df` | AG-035 shared startup order reference |
| `.ai/BOOTSTRAP.md` | `e8871899d025d948a554aa020a0811ac22083d0b` | `dd80ac9c0a42147021ea06a9082045839fbc2062` | AG-035 startup alignment for first-time install |
| `.ai/COLLABORATION.md` | `82bc5ed79906afdf57c34df6f24226dac9c63007` | `054a392d02e5e1fc1fcf620287bba6b66bcf1171` | AG-035/AG-036 atomic ref update & handoff coordination |
| `.ai/CORE.md` | `d71b47861b32175ec45ff739585cd81d0f4676f8` | `054335f2b6c6fed189b20ebc633258f6b63b655f` | AG-035 & AG-036 core routing & startup integration |
| `.ai/DELIVERY.md` | `199a54ebc6e35ba90c679aed2cb31a99da936e7b` | `cad4db6f6ac9a063ab6c26696419feb5d429f7e4` | AG-035/AG-036 atomic ref & autonomous delivery alignment |
| `.ai/PROMPTS.md` | `1c39f02bf39193a05e7b26744f409f66c47e2e4f` | `411e2d648264ec457b9aa4c39948726a59b74ec4` | AG-036 short prompt guidance |
| `.ai/RESUME.md` | `8f243a3718e568817160dd35fb20efc54b324ffb` | `b1884238cb1a1555a049a0f0efd286f91c3a21cc` | AG-036 bound-project autonomous resume & reconciliation |
| `.ai/TEST_ONLY.md` | `384ae659dcdac0021c5681449411989d969b6ced` | `899ccd7b6e4d22e2fbc1e51b4d7218ff9e17a4d4` | AG-035 TEST_ONLY bundle/no-push isolation (inactive in DME) |
| `.ai/UPDATE_FRAMEWORK.md` | `b222d976f81a3c9f2494c2a4ffe1d6dabe6203ec` | `c39f5472328a334b9ebd327a94131a6a2b9a8308` | AG-035 single-platform self-sufficiency boundary |
| `.ai/UPGRADE_VERIFICATION.md` | `f74325dbc67ad0e617685d75be73f7c8c08156a4` | `9e00c30a454109ea9484b12456b6b2b6eab0fe7f` | AG-035 explicit web-entry vs native auto-load L5 distinction |
| `.ai/templates/upgrade-test-matrix.template.md` | `ea7b9897a0888abe99793c90c7a5598bb69cf6db` | `bc8ad9088edf5a55d6b46a3c1d7232a25dd57597` | AG-035 entry-mode column alignment |

Scope guardrails:
- Zero product code (`dme/`), test (`tests/`), CI workflow (`.github/workflows/`), config, or data changes; project-knowledge edits are strictly limited to owner-approved `ADR-0007` (`.ai/decisions.md` + `.ai/project.md` delivery-gate bullet) and candidate notices (`.ai/status.md`, `.ai/handoff.md`).
- Zero deleted files; zero `.ai/resource-profile.md` creation; zero raw log commits; zero `TEST_ONLY` activation in DME.
- Anti-leakage: no test answer keys or concrete subject prompts are included in this report.

## Acceptance continuation & honest boundaries

Prior exact-head CI and official Codex Code Review results on `v1.1.3` (`cea2290135`), `v1.1.4` (`f0324e6637`), and earlier `v1.1.6` snapshots (`917526a97a`, `e911409032`) are strictly historical and never reused for the current HEAD.

| Gate | Status at commit time | Notes |
|---|---|---|
| L1 Content Preservation | Static 41/41 & full-repo readback verified; re-audit on final HEAD | Zero deletions; all historical DME knowledge and ADRs preserved verbatim; `ADR-0007` added per owner direction |
| L2 Semantic Equivalence | Static clean-context audit verified on `v1.1.6` rules; re-audit on final HEAD | DME `ADR-0002`/`0003`/`0006`/`0007` aligned; `TEST_ONLY` strictly non-active in DME |
| L3–L5 Runtime / Cold Start | `PREPARED_PENDING_RUNTIME` (necessary platform: **Antigravity** per `ADR-0007`) | Requires true fresh-session Antigravity cold-start verification on exact HEAD (disposable private isolated test repo default branch); ChatGPT/Codex/other platforms retained in-repo and labeled `UNVERIFIED` |
| L6 Retirement / Switch Gate | `BLOCKED` | Formal switch/merge approval requested only after L5 cold-start, exact-HEAD Hosted CI, and independent human review pass |
| Hosted CPU + Browser CI | Required fresh on exact new HEAD | Tracked on Draft PR #99 (never substitutes for L3–L5) |
| Tier 3 Independent Review (`ADR-0007`) | Pending independent human review on exact HEAD | Codex Code Review quota exhausted at `917526a97a` (`8033965921`); per `ADR-0007`, independent human review satisfies Tier 3 gate and Codex Review may be supplemented later if quota recovers |

Rollback plan:
- Before formal merge: keep `main` (`54a0b326`) untouched; abandoning PR #99 requires zero reset or history changes on `main`.
- After any future approved formal merge: non-destructive forward revert of shared framework files only on the then-current `main` HEAD (never `git reset --hard`, never rolling back product commits or project knowledge).

# Project decisions
## 2026-12-08 — first delivery and autonomous development
- DME is independent of text-category-profiler, GLM and SRAF; API-first and local-first.
- P0 backends Kev-9B and Clef-Flash 9B, BF16, zero-shot. Neither model has passed real Chinese/H100 evaluation.
- The user's instruction authorizes autonomous development and verified PR merges, up to 10 PRs per round. This supersedes the initial no-auto-merge statement in specs/mvp.md for verified repository changes only.
- Gate: identify exact current PR HEAD; Hosted CI success and required tests; official Codex Code Review completed for that SHA, no unresolved findings/review threads; mergeable, no conflicting changes; merge using expected HEAD SHA. No bypass, no fabricated test results. Record evidence and residual limitations. If not verified leave OPEN.
- No production deployment, live sensitive data access, external teacher-model transmission or training unless separately authorized; no GPU experiment is implied by CPU mock tests. Escalate consequential scope, security, data or licensing decisions; ordinary implementation choices need no repeated confirmation.
- Fast demonstrable deliverables: actual API-backed interface; never present synthetic labels or test doubles as genuine model output. Avoid manual corpus collection; automatic dataset factory is conditional after baseline.
- Historical design artifacts and ai-project-md-template migration remain pending; this .ai directory is provisional.

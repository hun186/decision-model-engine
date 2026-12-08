# DME project continuation
As of 2026-12-08.
- PR #1 MERGED 1cfe97901d77a5388de910a41824c136d80f3e3a; 20 tests, Codex clean, CI 47972000062.
- PR #2 MERGED 805cccad3319a74a7ee93232d79d02c20c050f4c; 21 tests, Codex clean, CI 47972939114; /demo API-backed GUI, JSON import/export; no browser/GPU acceptance yet.
- PR #3 MERGED 3830216cc1ae6d74a4820418b0ae81b9190850a3; 21 tests, Codex clean, CI 47973183364; 44 synthetic documents, 50 requirements, 100 aspects, 4400 pairs.
- PR #4 MERGED bd022d5dcce6900c4d4e31647acaf90c099c274e; 23 tests, Codex clean, CI 47973375562; preserves successful benchmark cases and records failed/unsupported ones.
- PR #5 at c4da4688e4ad4ea1441c4d7b3519a0394f4fe2ed: guarded H100 launch/preflight; CI success observed, review pending at this checkpoint; check latest status before continuing.
- Runtime GPU/real model readiness is unverified. Both models require pinned reviewed upstream code and exact weights; no weights downloaded or trained here. Keep all actual quality/throughput claims pending.
- Next: confirm #5 gate; run synthetic smoke and scale matrix on actual H100 when authorized environment available; add free-format requirement parsing and chunk/evidence with offsets, bilingual question comparison, persistent jobs, then Excel. Avoid UI/advanced training as blockers to baseline measurement.
- No real data, no deployment. Max 10 PRs per round; see decisions.md.

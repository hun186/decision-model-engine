# Current status
- Initialization: INITIALIZED; effective AARM v1.0.0.
- Verified product base SHA: 54a0b3263695d7cbc5603cb826ef4e1430da5aea (PR #97 merged, CSV export).
- Current task: DME-012 / provisional remaining time, branch `feat/job-remaining-estimate`, candidate pending CI/Review.
- Focus:
  - PR #92/#95/#96 job reattachment, timing and baseline window-pair work observation merged; PR #97 CSV export merged.
  - Current candidate adds additive remaining-time estimate to both async API families and demo; uses current-job observations, no queue prediction/history/calibration, no scheduling or model change. Tests authored, not yet executed in connector session.
  - AARM v1.1.4 PR #99 at f0324e6637989f2e3b43da3e65659de90ebadb51 has current CI and Codex Review clean; necessary actual runtime and equivalence gates remain incomplete; frozen PR #98 retained. No formal adoption, no known-blocked CLI retry.
  - P0 real H100 Kev/Clef and independent D3 research remain pending authorized environment; no real model claim.
- Next: verify exact candidate CPU/Browser Hosted CI and official Codex Review under ADR-0002; check refs and applicable gates. Reconcile framework candidate if main advances.

# Evidence diagnostics (observational only)
All completed mixed probes now expose passage_scores: passage_id, absolute Unicode source offsets in match output, independent noul score and threshold gate. No text duplication for non-candidate passages. Scores remain uncalibrated. Choice-only probes do not expose independent passage scores. A failed or skipped probe supplies no invented scores.

Every evidence-enabled match decision includes evidence_diagnostics:
- candidate_found: at least one candidate was returned; it may still be incomplete.
- coverage_or_observation_incomplete: no candidate and not all baseline windows were checked, a probe was not observed, or no probe completed. This includes the top-window-only shadow mode, which does not certify complete coverage.
- overall_gate_suppression_observed: full window audit, no candidate, and at least one independent passage score passed the threshold while its probe overall score did not.
- no_passage_above_threshold: complete observation without qualifying passage scores.

The counter fields count probe observations, not unique spans (overlap may repeat a span). The baseline_relevant_without_candidates flag identifies a discrepancy, not an error label. A score below threshold cannot establish absence of actual gold evidence; full window coverage is not semantic recall. The two gates, candidate lists, baseline scores, units and matched_requirements remain unchanged. No additional inference calls. Grouped and shared modes retain absolute coordinates and their existing accounting semantics. Existing API callers can ignore additive fields; strict-schema consumers should update. Real stress40 repeat needed to diagnose its eight gold-positive pairs without candidates. Do not retrospectively infer the missing passage scores from the old output.

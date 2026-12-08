# Operator D stress40 checkpoint (2026-12-08)

Three uploaded real local Magnitude Kev merged Q4_K_S result JSONs, identical reported input hash 524b11b28737f4937c91f76a960282c00cb6a23954796c047136557e7bef09c0. Recomputed gold metrics using original ZIP input/gold and common evaluator with D mode recognition; original text SHA matches gold 0e808c1cfc8d443bd371a687bac1540183b35bee01bf40447a66b397f3ea5a07; ZIP input byte hash differs from reported checkout input hash, so not independent full request-byte attestation. Exact predicted source text/offsets checked by evaluator. Model digest, VRAM/SSD placement, hardware timing controls remain unverified.

All D modes classification TP20 FP3 FN0 TN17, F1 .930233, precision .869565, recall 1, binary accuracy .925. FP CR37/39/40. Three-state .5; 17 uncertain. Evidence results:

| Metric | Selection5 | Boolean5 | Adaptive5 |
|---|---:|---:|---:|
| Scope window-pairs | 160/160 | 24/160 | 24/160 |
| Candidates | 85 | 81 | 53 |
| Predicted chars | 23098 | 7677 | 5450 |
| Gold overlap chars (2090 total) | 1115 | 2007 | 1873 |
| Character precision | .048273 | .261430 | .343670 |
| Character recall | .533493 | .960287 | .896172 |
| Character F1 | .088534 | .410976 | .496817 |
| Full gold spans (22) | 11 | 21 | 20 |
| Negative pairs with evidence | 2 | 3 | 2 |
| Physical calls | 40 | 121 | 66 |
| Elapsed seconds | 321.944630 | 578.099253 | 431.300558 |
| Prompt tokens | 169818 | 379124 | 215713 |
| Completion tokens | 3927 | 6767 | 4476 |
| Verification passage judgments | 0 | 516 | 138 |
| Selection requirement attempts | 160 | 0 | 42 |
| Split calls | 0 | 0 | 6 |

No reported failed calls or incomplete planned pairs; 136 windows outside scope for both Boolean and Adaptive. Adaptive misses CR01 geothermal and CR03 data center; Boolean misses CR01 geothermal (baseline window negative). Fixed Selection5 improves over B on the same coverage but remains low precision. D Adaptive versus Boolean 45.45% fewer calls, 25.39% less time, 42.94% fewer reported total tokens, 73.26% fewer verification passage judgments. No causal hardware or model claim. Keep existing paths frozen; E candidate refinement on existing D outputs is next, with bounded context expansion and separate topic/support conditions. E cannot recover the missing spans by design; later recovery separate.

No real model run in hosted CI, no deployment/training/production writes.

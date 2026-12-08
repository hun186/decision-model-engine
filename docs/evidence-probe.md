# Experimental shared-state evidence probe

Operator-reported Kev BF16 smoke evidence is recorded in Issue #18 comment 7506103624: native Ollama loopback API, three Chinese noul answers, all expected directions. GPU residency, versions, full quality, choice support on exact installed tags and timing remain unverified.

Ollama's published System One API supports noul, choice and score; no arbitrary quote/span extraction type is documented. See https://docs.ollama.com/capabilities/decision and https://ollama.com/library/kev and https://ollama.com/library/clef-flash. This experimental module uses exact source slices as candidates, not generated quotes. It explicitly labels unresolved evidence and does not replace existing match/API/GUI paths.

Compare independently:
- Full-text noul baseline, then fixed-window noul.
- Shared numbered state + overall noul + one choice with explicit none (best single evidence).
- Shared numbered state + overall noul + per-passage noul (multiple evidence).
- Future adaptive grouped/multi-span selection and optional authorized review.

The common prototype cap is 25 nonblank source segments plus none; reject larger plans instead of silently dropping candidates. Sentence/line segmentation is not semantic paragraph analysis. Offsets are Python Unicode code-point indices, half-open; whitespace-only segments are not candidate passages. Threshold 0.8 is provisional, choice probabilities are relative and not equivalent to binary probabilities. Require explicit calibration; compare separate versus mixed calls and reverse option/question order. Do not infer an unresolved evidence candidate means the document is irrelevant. Model responses never supply the quote or offset.

Evaluate document relevance recall/F1, evidence coverage/precision, span overlap, abstention, cross-passage evidence, negative/contradictory examples, calls and elapsed time, token and GPU resource metrics. No real inference performed by this PR. Preserve existing API transport policy and default match behavior.

# Operator-run Ollama model metadata inspection

Use only on explicitly configured and trusted endpoints. This command does not generate text, run System One decisions, pull models, change settings or load a model intentionally. It reads /api/tags, /api/show (POST metadata lookup), /api/ps and rechecks /api/tags. Official Ollama references: https://docs.ollama.com/api/tags, https://docs.ollama.com/api-reference/show-model-details, https://docs.ollama.com/api/ps.

After merging/installing this module, for the existing loopback workstation:
```sh
KEV_URL=http://127.0.0.1:11434 KEV_MODEL=kev:9b-bf16 python -m dme.ollama_capabilities --backend kev --expect-precision bf16
```
Use KEV_MODEL=kev:9b-q8_0 with --expect-precision q8; use CLEF_URL/CLEF_MODEL=clef-flash:9b-q8_0 with --backend clef --expect-precision q8. For an explicitly configured pool, set DME_CONFIG and omit provider URL/model overrides. Optional --expect-digest pins a full SHA-256 (with or without sha256: prefix) for the inspection. A mismatch or unreadable endpoint blocks the report. Pool endpoints must report the same digest; this is an observation, not a runtime enforcement gate. A single observed digest does not prove model provenance or weight integrity. Reports use opaque endpoint labels and selected metadata, never private URL, request headers, raw templates or raw response bodies.

The report distinguishes:
- architecture_context_length from model_info.<architecture>.context_length;
- declared_num_ctx from model parameters if present;
- loaded_context_length and loaded_vram_bytes from the running-model list;
- configured_question_limit from DME, not measured question capacity.

Missing fields are null, and unloaded models are not assumed unavailable. Metadata is not an inference readiness test and does not prove actual GPU residence, peak VRAM, or effective System One token budget. Loaded-model information can change immediately. The two tags reads catch obvious replacement, not all races. No automatic scheduling decisions are made. This standalone command is separate from legacy standalone BF16 acceptance; Hosted CI uses only test doubles. Next: explicitly gated local synthetic capability acceptance, calibrated token/question budgets, endpoint observations and adaptive dispatch. Existing API and production defaults remain unchanged.

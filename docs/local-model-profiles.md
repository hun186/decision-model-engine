# Local model profiles (Issue #18, phase 1)

The operator verified Kev BF16 at Ollama loopback port 11434 with both noul and mixed choice/noul, not full DME E2E. Existing standalone defaults remain unchanged when DME_CONFIG is unset.

Copy config/model-profiles.example.yaml to config/private/model-profiles.yaml and set DME_CONFIG to its path. Select DME_BACKEND=kev or clef (or the explicit benchmark --backend). Edit default_models to select a quantization profile. Existing provider-specific URL/MODEL/API_KEY environment variables take precedence; question cap comes from the selected profile, not model capability discovery. If overriding model identity or endpoint, verify compatibility separately. Credentials are environment only. No automatic endpoint selection, inference, model pull or health probe is done by configuration loading.

Optional glm_inventory points to the locally copied GLM end_point_config.json (relative to YAML directory); on_premises_end_points are parsed, validated and deduplicated. Imported URLs are inactive inventory, not authorization to send data. Choose the actual model endpoint explicitly in base_url. Remote HTTP remains rejected; same-host Ollama HTTP is allowed. Keep actual IPs and private configs out of git. No GLM runtime dependency or modifications to GLM lease files.

Execution fields and per-endpoint worker limits are validated configuration metadata only at this phase; no claim that they enforce concurrency. Use serial runtime until scheduler and process-wide admission integration. Shared physical GPUs still require cross-application admission or operator reservation. Q8 and Clef actual inference and the installed question limits are unverified.

YAML parsing rejects duplicate keys, anchors, aliases, explicit tags, unknown schema fields, oversized files and invalid endpoint syntax. Startup errors at this boundary are deliberately redacted. Existing env-only behavior remains supported.

Phase 2 service integration: see [service execution budget](service-execution-budget.md). The API and job worker now enforce the selected execution policy; the earlier phase-1 statements about reserved execution fields describe the original delivery only.

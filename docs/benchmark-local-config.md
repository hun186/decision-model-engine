# Persistent local native benchmark settings

From repository root in Windows CMD, create a private benchmark file once. Replace the example endpoint with your actual authorized Ollama host and port:

```bat
python -m dme.benchmark_config --endpoint 192.168.1.20:11434 --trusted-lan-http --model kev=kev:9b-bf16 --model kev=kev:9b-q8_0 --model clef=clef-flash:9b-q8_0
```

Or use `--discover` instead of explicit model flags to select all matching installed Kev/Clef tags at run time. The initializer writes `config/private/benchmark.json`, never overwrites an existing file, never contacts the endpoint and does not download models. The directory is already gitignored. A portable example is `config/benchmark.example.json`. Edit the private JSON to add/remove model tags, change enabled flags, enable discovery, adjust batches/repeats, or choose optional GPU monitoring.

```bat
notepad config\private\benchmark.json
python -m dme.native_matrix --probe-only --out benchmark/h100-probe --plan-only
python -m dme.native_matrix --probe-only --out benchmark/h100-probe
python -m dme.native_matrix --datasets 40,100,200 --quality-only --compare-shared --quality-batches 20,40,64 --out benchmark/h100-quality
```

The matrix loads the private file by default if present relative to the current working directory. Use --config for another file, or --no-config to ignore persistent settings. Explicit CLI model/discovery selection replaces the configured model selection. Other explicit CLI settings override the file. An explicitly overridden endpoint does not inherit cleartext consent; specify --trusted-lan-http again for a different private HTTP destination. Configured SSH host association is not inherited for a changed endpoint. Invalid configuration fails closed rather than silently defaulting. CLI --no-trusted-lan-http and --no-compare-shared can override enabled booleans.

GPU monitor defaults to none, and can be set to ssh with an operator-managed gpu_ssh_target. Ollama model metadata remains observable without SSH. Missing GPU headroom stays unknown. The file only controls the synthetic benchmark; the existing DME service configuration and its remote HTTPS rule are unchanged. No real-data traffic over the benchmark LAN exception. No automatic adaptive Batch policy is enabled.

Keep discovery off and list explicit enabled model tags when reproducibility matters; enable discovery to include newly downloaded models. Installed names do not establish native System One compatibility, which is checked by a real warmup. Candidate models that are not installed should remain disabled. Clef adapter remains capped at 64 questions and Kev at 100.

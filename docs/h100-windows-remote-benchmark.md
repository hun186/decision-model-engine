# Windows DME benchmark, remote Ollama on H100

Inference and telemetry are independent. Default GPU monitoring is **none**; this works over a direct endpoint or an existing tunnel, and does not invoke local nvidia-smi or SSH. Ollama /api/tags, /api/show and /api/ps still record server-reported model identity, quantization, loaded context and loaded model VRAM bytes. These are not actual per-device free VRAM or process peak.

## Windows CMD: direct IP, no SSH

The host must already expose Ollama on a reachable IP/port through its authorized Docker/network configuration. Use the actual Linux host IP and mapped port, not an inaccessible Docker-internal address. Do not publish an unauthenticated Ollama service to the internet or open the entire LAN without authorization. For HTTPS use an already trusted certificate; TLS verification is unchanged.

```bat
set OLLAMA_ENDPOINT=192.168.1.20:11434
curl.exe http://%OLLAMA_ENDPOINT%/api/tags
python -m dme.native_matrix --endpoint %OLLAMA_ENDPOINT% --trusted-lan-http --model kev=kev:9b-bf16 --probe-only --out benchmark/h100-direct --plan-only
python -m dme.native_matrix --endpoint %OLLAMA_ENDPOINT% --trusted-lan-http --model kev=kev:9b-bf16 --model kev=kev:9b-q8_0 --model clef=clef-flash:9b-q8_0 --probe-only --out benchmark/h100-direct
```

Replace example IP and port. `--discover` can replace explicit model flags. `--endpoint` accepts IPv4[:port] or a full HTTP/HTTPS URL and aliases --url. Port 11434 for bare IPv4. Cleartext direct HTTP requires explicit --trusted-lan-http, literal RFC1918 IPv4, no credential, no custom fixtures; only built-in synthetic datasets. No redirects or environment proxy. This does not authenticate the server; a private address is not itself proof of trust. Default production DME service/model-profile validation is unchanged; normal remote HTTP still rejected. Use verified HTTPS or the existing SSH tunnel for custom fixtures.

Existing tunnel:
```bat
python -m dme.native_matrix --endpoint http://127.0.0.1:11435 --discover --probe-only --out benchmark/h100-tunnel
```

## Optional remote GPU telemetry

For actual free/used per-GPU sampling, enable SSH mode explicitly. On Windows prepare an OpenSSH config alias (for example h100-monitor), a permitted read-only login with nvidia-smi available and a known verified host key. Confirm the target observes the same physical GPUs and namespace as the Ollama server. The benchmark uses noninteractive BatchMode, strict host key checking, fixed nvidia-smi query, no port/agent/X11 forwarding, no password prompt, bounded subprocess timeouts. It does not create SSH keys, accept new host keys, start services, change GPU settings or provision permissions. Existing operator-controlled SSH configuration is trusted. Each sample opens an SSH invocation; use a reasonable interval, e.g. 2–5 seconds. A telemetry failure is logged separately and does not block inference. Sampling can miss short peaks, and the operator association between SSH and Ollama is not attested.

```bat
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes h100-monitor nvidia-smi
python -m dme.native_matrix --endpoint %OLLAMA_ENDPOINT% --trusted-lan-http --discover --probe-only --gpu-monitor ssh --gpu-ssh-target h100-monitor --gpu-interval 2 --out benchmark/h100-remote-gpu
```

If Ollama is in Docker, the SSH target can be the actual Linux host if the host sees the same GPU devices; do not assume container visibility equals host visibility. For local execution on the inference host only, use --gpu-monitor local with a loopback endpoint. Do not use local mode on Windows when the endpoint is a tunnel. The tool cannot prove that a loopback endpoint is not forwarded.

The CSV/JSON distinguish disabled/unavailable/observed GPU monitoring, mode and operator-asserted host association. Old matrix results without explicit source association are excluded from headroom aggregation (quality and throughput remain usable). Unknown VRAM is not zero. Ollama loaded_vram_bytes is a separate metric. No automatic increase in Batch or capacity inference from these bytes. Continue fixed-batch testing without GPU telemetry; later adaptive capacity needs valid device headroom and independent workload validation. Future authenticated telemetry API may replace optional SSH, but is not required or deployed here.

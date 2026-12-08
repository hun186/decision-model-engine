#!/usr/bin/env bash
set -euo pipefail
: "${CLEF_MODEL_PATH:?Set reviewed local snapshot directory}"
: "${CLEF_MODEL_REVISION:?Set full reviewed model revision}"
: "${CLEF_API_KEY:?Set private server key}"
[[ "$CLEF_MODEL_REVISION" =~ ^[a-f0-9]{40}$ ]] || { echo "Full revision required" >&2; exit 2; }
snapshot="$(realpath "$CLEF_MODEL_PATH")"
[[ "$(basename "$snapshot")" == "$CLEF_MODEL_REVISION" ]] || { echo "Snapshot directory must be named by reviewed revision" >&2; exit 2; }
for f in joint_schema_model.py joint_head_config.json joint_head.safetensors config.json; do
  [[ -s "$snapshot/$f" ]] || { echo "Missing checkpoint component: $f" >&2; exit 2; }
done
export CLEF_MODEL_PATH="$snapshot" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free --format=csv
exec python -m uvicorn dme.clef_server:app --host 127.0.0.1 --port 8009

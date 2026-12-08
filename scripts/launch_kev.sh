#!/usr/bin/env bash
set -euo pipefail
: "${KEV_CHECKOUT:?Set reviewed upstream checkout directory}"
: "${KEV_CODE_REVISION:?Set full reviewed upstream commit}"
: "${KEV_MODEL_REVISION:?Set full reviewed Kev-9B model revision}"
[[ "$KEV_CODE_REVISION" =~ ^[a-f0-9]{40}$ && "$KEV_MODEL_REVISION" =~ ^[a-f0-9]{40}$ ]] || { echo "Full 40-character revisions required" >&2; exit 2; }
cd "$KEV_CHECKOUT"
[[ "$(git rev-parse HEAD)" == "$KEV_CODE_REVISION" ]] || { echo "Wrong upstream commit" >&2; exit 2; }
[[ -z "$(git status --porcelain --untracked-files=all)" ]] || { echo "Upstream checkout is dirty" >&2; exit 2; }
command -v uv >/dev/null
command -v nvidia-smi >/dev/null
nvidia-smi --query-gpu=name,driver_version,memory.total,memory.free --format=csv
export KEV_DTYPE=bf16 KEV_BACKEND=torch KEV_TRUNCATE_STATES=0
run="jaredpalmer/kev-9b@$KEV_MODEL_REVISION"
# Dependency/model retrieval is done only when the operator runs this script.
# Same pinned fallback prevents accidental use of the smoke checkpoint.
exec uv run --locked --extra serve python -m kev.serve --run "$run" --fallback "$run" --device cuda --host 127.0.0.1 --port 8008

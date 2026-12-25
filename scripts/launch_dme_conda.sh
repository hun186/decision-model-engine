#!/usr/bin/env bash
set -euo pipefail

# Operator convenience launcher for DME API + /demo inside a Conda environment.
# Security policy:
# - Requires DME_API_KEY in the environment (never printed or hardcoded).
# - Binds loopback only (127.0.0.1, localhost, or ::1); does not relax remote HTTP/TLS policy.

usage() {
  cat <<'EOF'
Usage: scripts/launch_dme_conda.sh [--dry-run]

Environment variables:
  DME_API_KEY    (required) Bearer API key for /v1/* endpoints.
  DME_CONDA_ENV  Conda environment name (default: DME).
  DME_CONDA_BIN  Conda executable name or path (default: conda).
  DME_HOST       Loopback bind host: 127.0.0.1, localhost, or ::1 (default: 127.0.0.1).
  DME_PORT       TCP port 1-65535 (default: 9012).
EOF
}

dry_run=0
while (($# > 0)); do
  case "$1" in
    --dry-run)
      dry_run=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

: "${DME_API_KEY:?Set DME_API_KEY in the environment before launching DME}"

DME_CONDA_ENV="${DME_CONDA_ENV:-DME}"
DME_CONDA_BIN="${DME_CONDA_BIN:-conda}"
DME_HOST="${DME_HOST:-127.0.0.1}"
DME_PORT="${DME_PORT:-9012}"

if [[ ! "$DME_CONDA_ENV" =~ ^[A-Za-z0-9._-]+$ ]]; then
  echo "Invalid DME_CONDA_ENV: must match ^[A-Za-z0-9._-]+$" >&2
  exit 2
fi

case "$DME_HOST" in
  127.0.0.1|localhost|::1)
    ;;
  *)
    echo "Refusing non-loopback DME_HOST '$DME_HOST'. Use 127.0.0.1, localhost, or ::1 (or an approved SSH tunnel)." >&2
    exit 2
    ;;
esac

if [[ ! "$DME_PORT" =~ ^[0-9]+$ ]] || ((10#$DME_PORT < 1 || 10#$DME_PORT > 65535)); then
  echo "Invalid DME_PORT '$DME_PORT': must be an integer between 1 and 65535." >&2
  exit 2
fi

if ! command -v "$DME_CONDA_BIN" >/dev/null 2>&1; then
  echo "Conda executable '$DME_CONDA_BIN' not found in PATH." >&2
  exit 127
fi

cmd=(
  "$DME_CONDA_BIN" run --no-capture-output -n "$DME_CONDA_ENV"
  python -m uvicorn dme.api:app --host "$DME_HOST" --port "$DME_PORT"
)

if ((dry_run)); then
  printf 'DRY RUN:'
  printf ' %q' "${cmd[@]}"
  printf '\n'
  exit 0
fi

exec "${cmd[@]}"

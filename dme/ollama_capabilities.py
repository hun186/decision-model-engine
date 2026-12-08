"""Explicit operator-run, read-only Ollama metadata inspection.

Metadata is server-reported, not a live inference test or attestation.
"""
from __future__ import annotations

import argparse
import json
import re

from .core import configured_backend

DIGEST = re.compile(r"(?:sha256:)?([a-fA-F0-9]{64})")


def digest(value):
    match = DIGEST.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise ValueError("missing or invalid model digest")
    return match.group(1).lower()


def number(value, *, zero=False):
    return value if type(value) is int and value >= (0 if zero else 1) else None


def token(value):
    return value if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.:+-]{1,80}", value) else None


def canonical_model(value):
    """Canonical registry/namespace/model:tag for Ollama model-list matching."""
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError("invalid model name")
    parts = value.split("/")
    if not 1 <= len(parts) <= 3 or any(not p for p in parts):
        raise ValueError("invalid model name")
    last = parts[-1].split(":")
    if len(last) > 2 or not last[0] or (len(last) == 2 and not last[1]):
        raise ValueError("invalid model name")
    model, tag = last[0], last[1] if len(last) == 2 else "latest"
    host = "registry.ollama.ai"
    namespace = "library"
    if len(parts) == 3:
        host, namespace = parts[:2]
    elif len(parts) == 2:
        # Ollama short namespace/model form; explicit host requires namespace.
        namespace = parts[0]
    return (host.lower(), namespace.lower(), model.lower(), tag.lower())


def card_for(payload, model, *, optional=False):
    cards = payload["models"]
    if not isinstance(cards, list):
        raise ValueError("invalid model list")
    target = canonical_model(model)
    matches = []
    for card in cards:
        if not isinstance(card, dict):
            continue
        names = []
        for key in ("model", "name"):
            if card.get(key) is not None:
                try:
                    names.append(canonical_model(card[key]))
                except ValueError:
                    names.append(None)
        if target in names:
            if any(name != target for name in names):
                raise ValueError("inconsistent model identity")
            matches.append(card)
    if optional and not matches:
        return None
    if len(matches) != 1:
        raise ValueError("requested model missing or ambiguous")
    return matches[0]


def precision_matches(expected, actual):
    if expected == "bf16":
        return actual == "BF16"
    if expected == "q8":
        return bool(actual and re.fullmatch(r"Q8(?:_[A-Z0-9]+)*", actual))
    if expected == "q4":
        return bool(actual and re.fullmatch(r"Q4(?:_[A-Z0-9]+)*", actual))
    return expected is None


def inspect_endpoint(backend, *, expected_precision=None, expected_digest=None):
    base = backend.url.removesuffix("/v1/systemone")
    def get(path, body=None):
        response = (backend.client.get(base+path, timeout=10) if body is None
                    else backend.client.post(base+path, json=body, timeout=10))
        response.raise_for_status()
        return response.json()

    card = card_for(get("/api/tags"), backend.model)
    identity = digest(card.get("digest"))
    actual = token(card.get("details", {}).get("quantization_level"))
    actual = actual.upper() if actual else None
    if expected_digest is not None and identity != digest(expected_digest):
        raise ValueError("model digest mismatch")
    if expected_precision is not None and not precision_matches(expected_precision, actual):
        raise ValueError("model precision mismatch")
    info = get("/api/show", {"model": backend.model, "verbose": False})
    shown = token(info.get("details", {}).get("quantization_level"))
    if actual and shown and actual != shown.upper():
        raise ValueError("inconsistent model precision")
    metadata = info.get("model_info", {})
    arch = token(metadata.get("general.architecture"))
    context = number(metadata.get(arch+".context_length")) if arch else None
    params = info.get("parameters", "")
    declared = re.findall(r"(?m)^\s*num_ctx\s+(\d+)\s*$", params) if isinstance(params, str) else []
    configured = number(int(declared[0])) if len(declared) == 1 and len(declared[0]) <= 12 else None
    capabilities = info.get("capabilities", [])
    running = card_for(get("/api/ps"), backend.model, optional=True)
    if running is not None and digest(running.get("digest")) != identity:
        raise ValueError("loaded digest differs from installed model")
    # Detect obvious tag replacement during the inspection; no atomic guarantee.
    final = card_for(get("/api/tags"), backend.model)
    if digest(final.get("digest")) != identity:
        raise ValueError("model changed during inspection")
    return {
        "model": backend.model, "digest": identity, "quantization": actual,
        "size_bytes": number(card.get("size")), "architecture": arch,
        "architecture_context_length": context, "declared_num_ctx": configured,
        "loaded": running is not None,
        "loaded_context_length": number(running.get("context_length")) if running else None,
        "loaded_vram_bytes": number(running.get("size_vram"), zero=True) if running else None,
        "advertised_capabilities": sorted({s for v in capabilities if (s := token(v))}) if isinstance(capabilities, list) else [],
        "configured_question_limit": backend.max_questions,
        "systemone_inference_verified": False,
    }


def inspect_backend(backend, *, expected_precision=None, expected_digest=None):
    from .endpoint_pool import EndpointPool
    clients = backend._clients if isinstance(backend, EndpointPool) else (backend,)
    rows = []
    for i, client in enumerate(clients, 1):
        row = {"endpoint": f"endpoint-{i}"}
        try:
            row.update(inspect_endpoint(client, expected_precision=expected_precision,
                                        expected_digest=expected_digest), status="observed")
        except Exception as exc:
            row.update(status="blocked", error_type=type(exc).__name__)
        rows.append(row)
    all_observed = all(row["status"] == "observed" for row in rows)
    equal = all_observed and len({r["digest"] for r in rows}) == 1
    lengths = [r.get("loaded_context_length") for r in rows]
    return {"status": "observed" if equal else "blocked",
            "same_reported_digest": equal, "endpoints": rows,
            "minimum_observed_loaded_context": min(lengths) if all_observed and all(v is not None for v in lengths) else None,
            "limitations": ["server-reported metadata, not attestation",
                            "no System One call or GPU peak measurement",
                            "loaded context is a point observation, not a safe question budget",
                            "no scheduling or configuration changes"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--backend", required=True, choices=("kev", "clef"))
    p.add_argument("--expect-precision", choices=("bf16", "q8", "q4"))
    p.add_argument("--expect-digest")
    args = p.parse_args()
    if args.expect_digest:
        try:
            digest(args.expect_digest)
        except ValueError:
            p.error("expected digest must be a full SHA-256")
    b = configured_backend(args.backend)
    try:
        report = inspect_backend(b, expected_precision=args.expect_precision,
                                 expected_digest=args.expect_digest)
    finally:
        b.close()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["status"] != "observed":
        raise SystemExit(2)


if __name__ == "__main__":
    main()

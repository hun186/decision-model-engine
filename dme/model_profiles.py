"""Operator-owned model configuration. No network I/O during loading."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

MAX_CONFIG_BYTES = 131072
MAX_ENDPOINTS = 64


def _read(path: Path) -> str:
    with path.open("rb") as fp:
        raw = fp.read(MAX_CONFIG_BYTES + 1)
    if len(raw) > MAX_CONFIG_BYTES:
        raise ValueError("configuration size limit exceeded")
    return raw.decode("utf-8")


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if not isinstance(key, str) or key in result:
            raise ValueError("invalid or duplicate configuration key")
        result[key] = value
    return result


class _Loader(yaml.SafeLoader):
    pass


def _mapping(loader, node):
    return _unique(loader.construct_pairs(node, deep=True))


_Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def checked_url(value: str, *, active: bool) -> str:
    if not isinstance(value, str) or not value or any(c.isspace() or ord(c) < 32 for c in value):
        raise ValueError("invalid endpoint URL")
    try:
        u = urlsplit(value)
        if (u.scheme not in ("http", "https") or not u.hostname or
                u.username is not None or u.password is not None or u.query or
                u.fragment or u.port == 0 or "\\" in value):
            raise ValueError("invalid endpoint URL")
        if active and u.scheme == "http" and u.hostname not in ("127.0.0.1", "::1", "localhost"):
            raise ValueError("remote backend requires HTTPS")
    except ValueError:
        raise ValueError("invalid or disallowed endpoint URL") from None
    return value.rstrip("/")


def import_glm_inventory(path: Path) -> list[str]:
    """Read GLM's inventory, not its Python model registry; entries are inactive."""
    raw = json.loads(_read(path), object_pairs_hook=_unique)
    if not isinstance(raw, dict):
        raise ValueError("invalid GLM inventory")
    entries = raw.get("on_premises_end_points")
    if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_ENDPOINTS:
        raise ValueError("invalid GLM endpoint list")
    return list(dict.fromkeys(checked_url(item, active=False) for item in entries))


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class ModelProfile(_Strict):
    provider: Literal["kev", "clef"]
    protocol: Literal["systemone"] = "systemone"
    base_url: str
    additional_base_urls: list[str] = Field(default_factory=list, max_length=15)
    model_name: str = Field(min_length=1, max_length=200)
    precision: Literal["bf16", "q8", "q4", "unknown"] = "unknown"
    max_questions: StrictInt = Field(ge=1, le=100)
    workers_per_endpoint: StrictInt = Field(default=1, ge=1, le=16)
    max_concurrent_per_endpoint: StrictInt = Field(default=1, ge=1, le=16)

    @model_validator(mode="after")
    def check(self):
        urls = [checked_url(x, active=True) for x in [self.base_url, *self.additional_base_urls]]
        origins = [(urlsplit(x).hostname.rstrip('.'), urlsplit(x).port or (443 if urlsplit(x).scheme == 'https' else 80)) for x in urls]
        if len(set(origins)) != len(origins):
            raise ValueError('duplicate endpoint origin')
        if self.provider == "clef" and self.max_questions > 64:
            raise ValueError("Clef question cap exceeds current conservative limit")
        if self.workers_per_endpoint > self.max_concurrent_per_endpoint:
            raise ValueError("worker count exceeds endpoint cap")
        if not self.model_name.strip():
            raise ValueError("empty model identity")
        return self


class ExecutionProfile(_Strict):
    document_concurrency: StrictInt = Field(default=1, ge=1, le=16)
    question_batch: StrictInt = Field(default=10, ge=1, le=100)
    execution_budget_capacity: StrictInt = Field(default=1, ge=1, le=16)

    @model_validator(mode="after")
    def check(self):
        if self.document_concurrency > self.execution_budget_capacity:
            raise ValueError("document concurrency exceeds budget")
        return self


class LocalProfiles(_Strict):
    version: Literal[1]
    models: dict[str, ModelProfile] = Field(min_length=1, max_length=64)
    default_models: dict[Literal["kev", "clef"], str] = Field(min_length=1, max_length=2)
    execution: ExecutionProfile = Field(default_factory=ExecutionProfile)
    glm_inventory: str | None = None

    @model_validator(mode="after")
    def check(self):
        for provider, key in self.default_models.items():
            if key not in self.models or self.models[key].provider != provider:
                raise ValueError("default model profile/provider mismatch")
        return self


def load_profiles(path: Path) -> tuple[LocalProfiles, list[str]]:
    source = _read(path)
    # Reject aliases/anchors and explicit tags before materializing YAML.
    for token in yaml.scan(source, Loader=_Loader):
        if isinstance(token, (yaml.tokens.AliasToken, yaml.tokens.AnchorToken, yaml.tokens.TagToken)):
            raise ValueError("YAML aliases, anchors and explicit tags are unsupported")
    profiles = LocalProfiles.model_validate(yaml.load(source, Loader=_Loader))
    inventory = import_glm_inventory(path.parent / profiles.glm_inventory) if profiles.glm_inventory else []
    return profiles, inventory


def selected_profile(provider: str, path: Path) -> ModelProfile:
    profiles, _ = load_profiles(path)
    name = profiles.default_models.get(provider)
    if name is None:
        raise ValueError("no configured profile for provider")
    return profiles.models[name]

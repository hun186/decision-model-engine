import json
from pathlib import Path

import pytest

from dme.core import configured_backend
from dme.model_profiles import load_profiles, import_glm_inventory

EXAMPLE = Path(__file__).resolve().parents[1] / "config/model-profiles.example.yaml"


def test_profile_example_and_opt_in(monkeypatch):
    profiles, inventory = load_profiles(EXAMPLE)
    assert inventory == []
    assert profiles.default_models["kev"] == "kev-bf16"
    for key in ("KEV_URL", "KEV_MODEL", "KEV_API_KEY", "CLEF_URL", "CLEF_MODEL", "CLEF_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("DME_CONFIG", str(EXAMPLE))
    for provider, tag, cap in [("kev", "kev:9b-bf16", 100), ("clef", "clef-flash:9b-q8_0", 64)]:
        backend = configured_backend(provider)
        try:
            assert backend.url == "http://127.0.0.1:11434/v1/systemone"
            assert backend.model == tag
            assert backend.max_questions == cap
        finally:
            backend.close()


def test_env_precedence_and_legacy(monkeypatch):
    monkeypatch.setenv("DME_CONFIG", str(EXAMPLE))
    monkeypatch.setenv("KEV_URL", "http://127.0.0.1:8008")
    monkeypatch.setenv("KEV_MODEL", "test-tag")
    backend = configured_backend("kev")
    try:
        assert backend.url.endswith(":8008/v1/systemone")
        assert backend.model == "test-tag"
    finally:
        backend.close()
    for key in ("DME_CONFIG", "KEV_URL", "KEV_MODEL"):
        monkeypatch.delenv(key, raising=False)
    backend = configured_backend("kev")
    try:
        assert backend.url.endswith(":8008/v1/systemone")
        assert backend.model == "kev-latest"
    finally:
        backend.close()


def test_glm_inventory_inactive_and_deduplicated(tmp_path):
    path = tmp_path / "end_point_config.json"
    path.write_text(json.dumps({"on_premises_end_points": [
        "http://192.0.2.1:11434", "http://192.0.2.1:11434/",
        "https://example.invalid:11434"]}), encoding="utf-8")
    assert import_glm_inventory(path) == ["http://192.0.2.1:11434", "https://example.invalid:11434"]
    cfg = tmp_path / "profile.yaml"
    cfg.write_text(EXAMPLE.read_text(encoding="utf-8") + "\nglm_inventory: end_point_config.json\n", encoding="utf-8")
    profiles, urls = load_profiles(cfg)
    assert len(urls) == 2
    assert profiles.models["kev-bf16"].base_url == "http://127.0.0.1:11434"


@pytest.mark.parametrize("suffix", [
    "\nversion: 1\n", "\nunknown: true\n", "\nsecret: &x abc\n",
    "\nsecret: !!str abc\n",
])
def test_invalid_yaml(tmp_path, suffix):
    path = tmp_path / "bad.yaml"
    path.write_text(EXAMPLE.read_text(encoding="utf-8") + suffix, encoding="utf-8")
    with pytest.raises(ValueError):
        load_profiles(path)


@pytest.mark.parametrize("url", [
    "http://192.0.2.1:11434", "https://user:password@example.invalid",
    "https://example.invalid:99999", "https://example.invalid?key=secret",
])
def test_invalid_active_url_is_redacted(monkeypatch, url):
    monkeypatch.setenv("DME_CONFIG", str(EXAMPLE))
    monkeypatch.setenv("KEV_URL", url)
    with pytest.raises(ValueError, match="^invalid DME model profile configuration$"):
        configured_backend("kev")


def test_inventory_duplicate_json_keys(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"on_premises_end_points":[],"on_premises_end_points":[]}', encoding="utf-8")
    with pytest.raises(ValueError):
        import_glm_inventory(path)

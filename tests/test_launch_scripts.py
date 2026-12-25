from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SH_SCRIPT = ROOT / "scripts" / "launch_dme_conda.sh"
BAT_SCRIPT = ROOT / "scripts" / "launch_dme_conda.bat"


def _make_fake_conda(tmp_path: Path) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "conda"
    fake.write_text(
        "#!/usr/bin/env bash\n"
        "printf 'ARGS:'\n"
        "printf ' [%s]' \"$@\"\n"
        "printf '\\n'\n"
        "printf 'HAS_KEY=%s\\n' \"${DME_API_KEY:+yes}\"\n",
        encoding="utf-8",
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return fake


def _base_env(fake_conda: Path, **overrides: str) -> dict[str, str]:
    env = {
        "PATH": f"{fake_conda.parent}:{os.environ.get('PATH', '/usr/bin:/bin')}",
        "DME_API_KEY": "test-secret-key-do-not-print",
    }
    env.update(overrides)
    return env


def test_launch_sh_syntax() -> None:
    proc = subprocess.run(["bash", "-n", str(SH_SCRIPT)], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr


def test_launch_sh_requires_api_key(tmp_path: Path) -> None:
    fake = _make_fake_conda(tmp_path)
    env = _base_env(fake)
    env.pop("DME_API_KEY")
    proc = subprocess.run(["bash", str(SH_SCRIPT)], env=env, capture_output=True, text=True)
    assert proc.returncode != 0
    assert "DME_API_KEY" in proc.stderr


@pytest.mark.parametrize("bad_host", ["0.0.0.0", "192.168.1.10", "example.com", "127.0.0.2"])
def test_launch_sh_rejects_non_loopback_host(tmp_path: Path, bad_host: str) -> None:
    fake = _make_fake_conda(tmp_path)
    env = _base_env(fake, DME_HOST=bad_host)
    proc = subprocess.run(["bash", str(SH_SCRIPT)], env=env, capture_output=True, text=True)
    assert proc.returncode == 2
    assert "non-loopback" in proc.stderr
    assert "ARGS:" not in proc.stdout


@pytest.mark.parametrize("bad_port", ["0", "0009012", "65536", "18446744073709560628", "-1", "abc", "9012;id"])
def test_launch_sh_rejects_invalid_port(tmp_path: Path, bad_port: str) -> None:
    fake = _make_fake_conda(tmp_path)
    env = _base_env(fake, DME_PORT=bad_port)
    proc = subprocess.run(["bash", str(SH_SCRIPT)], env=env, capture_output=True, text=True)
    assert proc.returncode == 2
    assert "Invalid DME_PORT" in proc.stderr


@pytest.mark.parametrize("bad_env", ["DME;id", "../DME", "my env"])
def test_launch_sh_rejects_invalid_conda_env(tmp_path: Path, bad_env: str) -> None:
    fake = _make_fake_conda(tmp_path)
    env = _base_env(fake, DME_CONDA_ENV=bad_env)
    proc = subprocess.run(["bash", str(SH_SCRIPT)], env=env, capture_output=True, text=True)
    assert proc.returncode == 2
    assert "Invalid DME_CONDA_ENV" in proc.stderr


def test_launch_sh_dry_run_does_not_leak_key(tmp_path: Path) -> None:
    fake = _make_fake_conda(tmp_path)
    env = _base_env(fake)
    proc = subprocess.run(["bash", str(SH_SCRIPT), "--dry-run"], env=env, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert "DRY RUN:" in proc.stdout
    assert "uvicorn dme.api:app --host 127.0.0.1 --port 9012" in proc.stdout
    assert "test-secret-key-do-not-print" not in proc.stdout
    assert "test-secret-key-do-not-print" not in proc.stderr


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "::1"])
def test_launch_sh_invokes_conda_run_with_expected_args(tmp_path: Path, host: str) -> None:
    fake = _make_fake_conda(tmp_path)
    env = _base_env(fake, DME_CONDA_ENV="DME-py311", DME_HOST=host, DME_PORT="9099")
    proc = subprocess.run(["bash", str(SH_SCRIPT)], env=env, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert (
        f"ARGS: [run] [--no-capture-output] [-n] [DME-py311] [python] [-m] [uvicorn] "
        f"[dme.api:app] [--host] [{host}] [--port] [9099]"
    ) in proc.stdout
    assert "HAS_KEY=yes" in proc.stdout


def test_launch_sh_missing_conda_exits_127(tmp_path: Path) -> None:
    env = {
        "PATH": "/usr/bin:/bin",
        "DME_API_KEY": "test-secret-key-do-not-print",
        "DME_CONDA_BIN": "definitely-missing-conda-binary-xyz",
    }
    proc = subprocess.run(["bash", str(SH_SCRIPT)], env=env, capture_output=True, text=True)
    assert proc.returncode == 127
    assert "not found" in proc.stderr


def test_launch_bat_static_security_guards() -> None:
    content = BAT_SCRIPT.read_text(encoding="utf-8")
    assert "setlocal EnableExtensions EnableDelayedExpansion" in content
    assert "if not defined DME_API_KEY (" in content
    assert "%DME_API_KEY%" not in content
    assert "!DME_API_KEY!" not in content
    assert 'if /i "!DME_HOST!"=="127.0.0.1"' in content
    assert "Refusing non-loopback DME_HOST" in content
    assert "Invalid DME_CONDA_ENV" in content
    assert "Invalid DME_PORT" in content
    assert 'setlocal DisableDelayedExpansion\ncmd /v:on /c "echo(!DME_CONDA_ENV!" | findstr' in content
    assert 'setlocal DisableDelayedExpansion\ncmd /v:on /c "echo(!DME_PORT!" | findstr' in content
    assert 'conda run --no-capture-output -n "!DME_CONDA_ENV!" python -m uvicorn dme.api:app --host "!DME_HOST!" --port "!DME_PORT!"' in content

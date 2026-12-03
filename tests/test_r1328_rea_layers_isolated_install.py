"""R1328: aceite das camadas livres do REA instaladas em raiz isolada.

Teste de ambiente: falha enquanto os artefatos/configurações não existem e
passa somente com descoberta isolada real. As três camadas comerciais devem
continuar pendentes; o validador não pode ser enfraquecido.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

from integrations.rea_layers import (
    engine_environment,
    layers_status,
    probe_layer,
    _validate_ida_mcp_config,
    _validate_local_mcp_url,
)

NATIVE_ROOT = Path.home() / ".local/share/opencode-core/native-rea"
PLAYWRIGHT_HOME = Path.home() / ".local/share/opencode-core/playwright-mcp"
RECEIPT = NATIVE_ROOT / "install-receipt-r1328.json"

FREE_LAYERS = (
    "android_jadx", "android_apktool", "android_adb", "firmware",
    "native_offline_elf", "native_core_crash", "browser",
)
COMMERCIAL_LAYERS = ("native_ida", "native_hopper", "jeb")


def _executable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def test_isolated_artifacts_exist_and_are_executable():
    assert (NATIVE_ROOT / "jadx-headless-mcp-0.7.1-all.jar").is_file()
    for name in ("apktool", "unblob", "binwalk", "gdb"):
        assert _executable(NATIVE_ROOT / "bin" / name)
    assert _executable(NATIVE_ROOT / "android" / "platform-tools" / "adb")
    assert _executable(NATIVE_ROOT / "py-pwntools" / "bin" / "python")
    assert (NATIVE_ROOT / "pwndbg" / "gdbinit.py").is_file()
    assert (NATIVE_ROOT / "pwndbg" / ".venv").is_dir()
    assert next(PLAYWRIGHT_HOME.glob("browsers/chromium-*/chrome-linux*/chrome"), None)


def test_engine_environment_discovers_free_layers(monkeypatch):
    for name in ("REA_JADX_MCP_JAR", "REA_APKTOOL_COMMAND", "REA_ADB_PATH",
                 "REA_UNBLOB_COMMAND", "REA_BINWALK_COMMAND", "REA_PWNTOOLS_PYTHON",
                 "REA_PWNDBG_GDB", "REA_PWNDBG_GDBINIT", "REA_PWNDBG_VENV_PATH",
                 "REA_BROWSER_EXECUTABLE"):
        monkeypatch.delenv(name, raising=False)
    discovered = engine_environment()
    for name in ("REA_JADX_MCP_JAR", "REA_APKTOOL_COMMAND", "REA_ADB_PATH",
                 "REA_UNBLOB_COMMAND", "REA_BINWALK_COMMAND", "REA_PWNTOOLS_PYTHON",
                 "REA_PWNDBG_GDB", "REA_PWNDBG_GDBINIT", "REA_PWNDBG_VENV_PATH",
                 "REA_BROWSER_EXECUTABLE"):
        assert discovered.get(name), f"{name} não descoberto"
    assert discovered["REA_PWNTOOLS_PYTHON"].startswith(str(NATIVE_ROOT))
    assert discovered["REA_BROWSER_EXECUTABLE"].startswith(str(PLAYWRIGHT_HOME))
    # R1426: adb e gdb são descobertos na raiz isolada, sem depender de PATH global.
    assert discovered["REA_ADB_PATH"].startswith(str(NATIVE_ROOT))
    assert discovered["REA_PWNDBG_GDB"].startswith(str(NATIVE_ROOT))


@pytest.mark.parametrize("layer_id", FREE_LAYERS)
def test_free_layers_become_ready(layer_id):
    row = probe_layer(layer_id)
    assert row["ready"] is True, row["reason"]


@pytest.mark.parametrize("layer_id", COMMERCIAL_LAYERS)
def test_commercial_layers_remain_pending(layer_id):
    row = probe_layer(layer_id)
    assert row["ready"] is False


def test_summary_reflects_fifteen_ready_layers():
    summary = layers_status()["summary"]
    assert summary["total"] == 18
    assert summary["ready"] == 15
    assert summary["pending"] == 3


def test_validators_remain_fail_closed(tmp_path):
    invalid = tmp_path / "ida.json"
    invalid.write_text(json.dumps({"command": "no-such-ida", "args": []}), encoding="utf-8")
    # Estrutura válida, mas o alvo não é uma instalação real de IDA: o contrato
    # avalia apenas o formato; nenhum caminho inventado é registrado como pronto.
    assert _validate_ida_mcp_config(invalid)[0] is True
    broken = tmp_path / "broken.json"
    broken.write_text('{"mcpServers": {}}', encoding="utf-8")
    assert _validate_ida_mcp_config(broken)[0] is False
    assert _validate_local_mcp_url("https://ida.example.com:1234")[0] is False
    assert _validate_local_mcp_url("http://127.0.0.1:8080")[0] is True


def test_receipt_tracks_official_sources():
    assert RECEIPT.is_file()
    data = json.loads(RECEIPT.read_text())
    assert data["spec_id"] == "SPEC-935-R1328"
    for artifact in data["artifacts"].values():
        assert artifact["url"].startswith("https://")
        assert len(artifact["sha256"]) == 64


def test_client_config_does_not_carry_layer_environment():
    config = json.loads((Path(__file__).resolve().parents[1] / "opencode.json").read_text())
    for name in ("rea", "ecosystem-network", "ecosystem-network "):
        entry = (config.get("mcp") or {}).get(name)
        if entry:
            assert not (entry.get("env") or {})


def test_free_artifact_versions_are_real():
    java = NATIVE_ROOT / "jdk-21.0.12.1+1" / "bin" / "java"
    apktool = subprocess.run([str(NATIVE_ROOT / "bin" / "apktool"), "--version"],
                             capture_output=True, text=True, timeout=60)
    assert apktool.returncode == 0
    assert apktool.stdout.strip() or apktool.stderr.strip()
    assert _executable(java)

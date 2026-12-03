"""R1294: aceite do runtime nativo isolado do Ghidra sob REA 6.8.0.

Teste de ambiente local: falha enquanto a restauração não foi executada e passa
somente com artefatos oficiais nos caminhos declarados pela ponte.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess

import pytest

from integrations.rea_bridge import ReaBridge

NATIVE_ROOT = Path.home() / ".local/share/opencode-core/native-rea"
GHIDRA = NATIVE_ROOT / "ghidra_12.1.4_PUBLIC"
JAVA = NATIVE_ROOT / "jdk-21.0.12.1+1"
RECEIPT = NATIVE_ROOT / "install-receipt-r823.json"
GHIDRA_SHA256 = "ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db"
JAVA_SHA256 = "ce79869e1307ed8ee1e2baa86a412b1eb5b75d10a01006d788a6f968bcfaee94"
GHIDRA_URL = (
    "https://github.com/NationalSecurityAgency/ghidra/releases/download/"
    "Ghidra_12.1.4_build/ghidra_12.1.4_PUBLIC_20260921.zip"
)
JAVA_URL = (
    "https://github.com/adoptium/temurin21-binaries/releases/download/"
    "jdk-21.0.12.1%2B1/OpenJDK21U-jdk_x64_linux_hotspot_21.0.12.1_1.tar.gz"
)


def _executable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


def test_ghidra_installation_is_complete_and_isolated():
    assert _executable(GHIDRA / "support/analyzeHeadless")
    assert _executable(GHIDRA / "support/pyghidraRun")
    properties = GHIDRA / "Ghidra/application.properties"
    assert properties.is_file()
    assert "12.1.4" in properties.read_text(errors="replace")
    # zipfile.extractall descarta bits Unix; REA exige o descompilador nativo executável.
    assert _executable(GHIDRA / "Ghidra/Features/Decompiler/os/linux_x86_64/decompile")
    assert _executable(GHIDRA / "Ghidra/Features/Decompiler/os/linux_x86_64/sleigh")


def test_java_installation_is_full_jdk_21():
    java = JAVA / "bin/java"
    javac = JAVA / "bin/javac"
    assert _executable(java)
    assert _executable(javac)
    probe = subprocess.run([str(java), "-version"], capture_output=True, text=True, timeout=30)
    assert probe.returncode == 0
    assert "21.0.12" in (probe.stderr + probe.stdout)


def test_official_receipt_records_published_digests():
    assert RECEIPT.is_file()
    data = json.loads(RECEIPT.read_text())
    assert data["spec_id"] == "SPEC-935-R1294"
    assert data["artifacts"]["ghidra"]["sha256"] == GHIDRA_SHA256
    assert data["artifacts"]["jdk"]["sha256"] == JAVA_SHA256
    assert data["artifacts"]["ghidra"]["url"] == GHIDRA_URL
    assert data["artifacts"]["jdk"]["url"] == JAVA_URL


def test_bridge_resolves_isolated_runtime_without_global_environment(monkeypatch):
    monkeypatch.delenv("GHIDRA_INSTALL_DIR", raising=False)
    monkeypatch.delenv("JAVA_HOME", raising=False)
    try:
        environment = ReaBridge._child_environment(native_required=True)
    except ValueError as exc:
        environment = {"error": str(exc)}
    assert environment.get("GHIDRA_INSTALL_DIR") == str(GHIDRA)
    assert environment.get("JAVA_HOME") == str(JAVA)
    assert environment.get("REA_ANALYSIS_PROVIDER") == "ghidra"


@pytest.mark.parametrize(
    "key,value",
    [("GHIDRA_INSTALL_DIR", "relative/path"), ("JAVA_HOME", "relative/path"),
     ("GHIDRA_INSTALL_DIR", ""), ("JAVA_HOME", "")],
)
def test_invalid_explicit_override_never_falls_back(monkeypatch, key, value):
    monkeypatch.delenv("GHIDRA_INSTALL_DIR", raising=False)
    monkeypatch.delenv("JAVA_HOME", raising=False)
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match="instalação absoluta completa e executável"):
        ReaBridge._child_environment(native_required=True)


def test_client_config_does_not_carry_native_environment():
    config = json.loads((Path(__file__).resolve().parents[1] / "opencode.json").read_text())
    rea = (config.get("mcp") or {}).get("rea") or {}
    env = rea.get("env") or {}
    assert "GHIDRA_INSTALL_DIR" not in env
    assert "JAVA_HOME" not in env


def test_documentation_uses_official_github_organization():
    doc = (Path(__file__).resolve().parents[1] / "docs/REA_GHIDRA.md").read_text()
    assert "NationalSecurityAgency/ghidra" in doc
    assert "NationalSecurityAgenda" not in doc

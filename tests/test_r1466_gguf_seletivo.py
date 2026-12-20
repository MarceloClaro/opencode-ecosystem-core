from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from federation.gguf_selection_r1466 import (
    REJECTED,
    SELECTION,
    build_download_record,
    write_download_record,
)
from federation.hf_model_audit_r1465 import build_model_audit

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "external/models/QuantStack/Wan2.2-I2V-A14B-GGUF"


def test_selection_has_exactly_three_pinned_files() -> None:
    assert len(SELECTION) == 3
    assert {item["file"] for item in SELECTION} == {
        "HighNoise/Wan2.2-I2V-A14B-HighNoise-Q2_K.gguf",
        "LowNoise/Wan2.2-I2V-A14B-LowNoise-Q2_K.gguf",
        "VAE/Wan2.1_VAE.safetensors",
    }
    # Soma conferida contra a API do HF (repo sha 6c6717459277) em 2026-12-20:
    # 5.300.957.696 + 5.300.957.696 + 253.815.318 = 10.855.730.710 bytes.
    assert sum(item["size"] for item in SELECTION) == 10_855_730_710
    for item in SELECTION:
        assert len(item["sha256"]) == 64
        assert item["repo_id"] == "QuantStack/Wan2.2-I2V-A14B-GGUF"
        assert item["license"] == "apache-2.0"


def test_other_licensed_gguf_is_rejected() -> None:
    rejected = {item["repo_id"]: item for item in REJECTED}
    assert "unsloth/LTX-2.5-GGUF" in rejected
    assert "other" in rejected["unsloth/LTX-2.5-GGUF"]["reason"]
    assert "pending" in rejected["unsloth/LTX-2.5-GGUF"]["reason"]
    assert all(item["repo_id"] != "unsloth/LTX-2.5-GGUF" for item in SELECTION)


def test_kandinsky_substitution_is_recorded_without_fabrication() -> None:
    audit = build_model_audit()
    kandinsky = next(m for m in audit["models"]
                     if m["requested_as"] == "Kandinsky 6.0 Video (Lite 3B / Pro 29B)")
    assert kandinsky["available"] is False
    assert kandinsky["disposition"] == "not_found"
    assert kandinsky["substituted_by"] == "ai-forever/KandinskyVideo_1_1"
    assert kandinsky["substitution_reason"] == "operator_decision_2026-12-20"


def test_downloaded_files_match_pinned_size_and_sha256() -> None:
    record = build_download_record()
    assert record["verified"] is True
    assert len(record["files"]) == 3
    for item in record["files"]:
        assert item["present"] is True
        assert item["size_matches"] is True
        assert item["sha256_matches"] is True
        assert item["path"].startswith("external/models/QuantStack/")


def test_download_has_no_runtime_side_effects() -> None:
    before = (
        hashlib.sha256((ROOT / "opencode.json").read_bytes()).hexdigest(),
        hashlib.sha256((ROOT / "federation/activated.json").read_bytes()).hexdigest(),
    )
    path = write_download_record()
    after = (
        hashlib.sha256((ROOT / "opencode.json").read_bytes()).hexdigest(),
        hashlib.sha256((ROOT / "federation/activated.json").read_bytes()).hexdigest(),
    )
    assert before == after
    assert path.exists() and path.stat().st_size > 0
    record = build_download_record()
    assert record["runtime_executed"] is False
    assert record["scripts_executed"] == []
    assert record["mcp_installed"] == []
    assert record["agents_registered"] == []
    assert record["skills_registered"] == []

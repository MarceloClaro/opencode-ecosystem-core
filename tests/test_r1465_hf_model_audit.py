from __future__ import annotations

import hashlib
from pathlib import Path

from federation.hf_model_audit_r1465 import (
    AUTHORIZED_SPDX,
    build_model_audit,
    write_model_audit,
)

ROOT = Path(__file__).resolve().parent.parent


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_audit_covers_all_nine_requested_entries_with_provenance() -> None:
    audit = build_model_audit()
    assert len(audit["models"]) == 9
    by_request = {item["requested_as"]: item for item in audit["models"]}
    assert set(by_request) == {
        "Lightricks/LTX-2.5 (unsloth/LTX-2.5-GGUF)",
        "Wan-AI/Wan2.2-I2V-A14B (lightx2v / QuantStack GGUF)",
        "HunyuanVideo 1.5 (Tencent)",
        "Kandinsky 6.0 Video (Lite 3B / Pro 29B)",
        "MiniMax H3 (pesos abertos 33B)",
        "Lightricks/LTX-2.5",
        "unsloth/LTX-2.5-GGUF",
        "Wan-AI/Wan2.2-I2V-A14B",
        "lightx2v/Wan2.2-Distill-Models",
    }
    for item in audit["models"]:
        assert item["source"].startswith("https://huggingface.co/api/models")
        assert item["observed_at"] == "2026-12-20"
        assert "license" in item and "disposition" in item


def test_license_discrepancies_are_preserved_not_silently_authorized() -> None:
    audit = build_model_audit()
    by_hub = {item["hub_id"]: item for item in audit["models"] if item["available"]}
    assert AUTHORIZED_SPDX == ["apache-2.0", "mit"]
    for hub_id in ("Lightricks/LTX-2.5", "unsloth/LTX-2.5-GGUF",
                   "tencent/HunyuanVideo-1.5", "MiniMaxAI/MiniMax-H3"):
        assert by_hub[hub_id]["license"] == "other"
        assert by_hub[hub_id]["disposition"] == "pending_authorization"
    assert by_hub["Lightricks/LTX-2.5"]["gated"] == "auto"
    for hub_id in ("Wan-AI/Wan2.2-I2V-A14B", "lightx2v/Wan2.2-Distill-Models"):
        assert by_hub[hub_id]["license"] == "apache-2.0"
        assert by_hub[hub_id]["disposition"] == "authorized"
    related = {item["hub_id"]: item for item in audit["related_authorized"]}
    for hub_id in ("QuantStack/Wan2.2-I2V-A14B-GGUF",
                   "ai-forever/KandinskyVideo", "ai-forever/KandinskyVideo_1_1"):
        assert related[hub_id]["license"] == "apache-2.0"
        assert related[hub_id]["disposition"] == "authorized"


def test_kandinsky_6_is_recorded_as_unavailable_without_invention() -> None:
    audit = build_model_audit()
    item = next(m for m in audit["models"]
                if m["requested_as"] == "Kandinsky 6.0 Video (Lite 3B / Pro 29B)")
    assert item["available"] is False
    assert item["hub_id"] is None
    assert item["disposition"] == "not_found"
    assert "MIT" in item["note"]
    assert "KandinskyVideo_1_1" in item["note"]
    assert all(m["hub_id"] != "Kandinsky-6.0" for m in audit["models"])


def test_audit_has_no_download_or_core_config_side_effects() -> None:
    before = (_sha(ROOT / "opencode.json"), _sha(ROOT / "federation/activated.json"))
    path = write_model_audit()
    after = (_sha(ROOT / "opencode.json"), _sha(ROOT / "federation/activated.json"))
    assert before == after
    assert path.exists() and path.stat().st_size > 0
    audit = build_model_audit()
    assert audit["weights_downloaded"] == []
    assert audit["scripts_executed"] == []
    assert audit["mcp_installed"] == []
    assert audit["agents_registered"] == []
    assert audit["skills_registered"] == []

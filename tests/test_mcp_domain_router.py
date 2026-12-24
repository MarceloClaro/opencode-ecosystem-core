# -*- coding: utf-8 -*-
"""Testes TDD para marceloclaro/mcp_domain_router.py e catalog_loader.py."""

import json
from pathlib import Path

from marceloclaro.mcp_domain_router import (
    DOMAIN_PROFILES,
    apply_mcp_profile,
    build_routing_plan,
    detect_domains,
)
from marceloclaro.catalog_loader import _derive_capabilities, _derive_mcps


def test_detect_quantum_domain():
    domains = detect_domains("Simular Hamiltoniano molecular com Qiskit VQE no Colab")
    assert "quantum" in domains
    assert "notebooklm_colab" in domains


def test_detect_video_domain():
    plan = build_routing_plan("Fazer edição de vídeo com dublagem local e auditoria Remotion HDR")
    assert "video" in plan["detected_domains"]
    for mcp in ("editor-local", "dubbing-local", "remotion-audit", "tiangong-hdr"):
        assert mcp in plan["recommended_mcps"]
    assert "mira-animator" in plan["recommended_agents"]


def test_detect_geoprocessing_domain():
    plan = build_routing_plan("Gerar mapa temático GIS em SIRGAS 2000 usando dados do IBGE e satélite")
    assert "geoprocessing" in plan["detected_domains"]
    for mcp in ("gis-analysis", "geoscience-data", "ibge-br", "duckdb-analytics"):
        assert mcp in plan["recommended_mcps"]
    assert "41_agente_gis_geoprocessamento_cartografia" in plan["recommended_agents"]


def test_detect_notebooklm_and_colab_domain():
    plan = build_routing_plan("Converter PDFs com markitdown para o NotebookLM e treinar no Google Colab")
    assert "notebooklm_colab" in plan["detected_domains"]
    for mcp in ("colab-mcp", "gemini-mcp", "markitdown", "storage-operator"):
        assert mcp in plan["recommended_mcps"]
    assert "gemini-notebooklm-bridge" in plan["recommended_agents"]


def test_detect_education_and_science_domains():
    plan = build_routing_plan("Artigo Qualis A1 com revisão sistemática PRISMA sobre SPAECE e BNCC no Ceará")
    assert "science_maswos" in plan["detected_domains"]
    assert "education_br" in plan["detected_domains"]
    assert "bncc" in plan["recommended_mcps"]
    assert "caed-spaece-data" in plan["recommended_mcps"]
    assert "artigo-academico-mcp" in plan["recommended_mcps"]


def test_apply_mcp_profile_keeps_burp_disabled_and_creates_backup(tmp_path: Path):
    cfg = tmp_path / "opencode.json"
    cfg.write_text(
        json.dumps(
            {
                "mcp": {
                    "metacognitive-interconnect": {"enabled": True},
                    "polymath-labs-mcp": {"enabled": False},
                    "colab-mcp": {"enabled": False},
                    "gis-analysis": {"enabled": True},
                    "burp": {"enabled": True},
                }
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    res = apply_mcp_profile(cfg, ["core", "quantum"])
    assert (tmp_path / "opencode.json.bak").exists()
    updated = json.loads(cfg.read_text(encoding="utf-8"))
    assert updated["mcp"]["metacognitive-interconnect"]["enabled"] is True
    assert updated["mcp"]["polymath-labs-mcp"]["enabled"] is True
    assert updated["mcp"]["colab-mcp"]["enabled"] is True
    assert updated["mcp"]["gis-analysis"]["enabled"] is False
    assert updated["mcp"]["burp"]["enabled"] is False
    assert "polymath-labs-mcp" in res["enabled"]


def test_catalog_loader_derives_quantum_gis_and_notebooklm_mcps():
    q_caps = _derive_capabilities("27_agente_computacao_quantica_aplicada", {"category": "academic"})
    assert "quantum" in q_caps
    assert "polymath-labs-mcp" in _derive_mcps(q_caps)

    g_caps = _derive_capabilities("41_agente_gis_geoprocessamento_cartografia", {"category": "academic"})
    assert "gis" in g_caps
    assert "gis-analysis" in _derive_mcps(g_caps)

    n_caps = _derive_capabilities("gemini-notebooklm-bridge", {"category": "general"})
    assert "notebooklm" in n_caps
    assert "gemini-mcp" in _derive_mcps(n_caps)

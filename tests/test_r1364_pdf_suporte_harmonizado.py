"""Gates de conteúdo, proveniência e PDF para a revisão R1364."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
ARTICLE = DATA / "article"
REV = ARTICLE / "r1364"
R1362 = ARTICLE / "r1362" / "support_harmonization_audit_r1362.json"
R1353_MANIFEST = ARTICLE / "article_manifest.json"
R1359_MANIFEST = ARTICLE / "r1359" / "article_manifest_r1359.json"
SPEC = ROOT / "specs" / "SPEC-935-R1364-pdf-suporte-harmonizado.md"
PDF = REV / "build" / "artigo_crateus.pdf"
MANIFEST = REV / "article_manifest_r1364.json"
MARGIN = REV / "margin_audit_r1364.json"


def _json(path: Path) -> dict:
    assert path.is_file(), f"artefato ausente: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _module(name: str) -> str:
    path = REV / "modules" / name
    assert path.is_file(), f"módulo ausente: {path}"
    return path.read_text(encoding="utf-8")


def _pt3(value: float) -> str:
    return f"{value:.3f}".replace(".", ",")


def test_spec_is_loadable_and_bounded() -> None:
    from sdd.spec_engine import SpecRegistry

    text = " ".join(SPEC.read_text(encoding="utf-8").lower().split())
    for token in (
        "spec-935-r1364", "560,790680006", "nenhuma dependência é instalada",
        "r1353", "r1359", "no máximo 24 páginas", "não equivale a revisão por pares",
    ):
        assert token in text, token
    spec = SpecRegistry().get("SPEC-935-R1364")
    assert spec is not None
    assert spec.evidence_contract_valid is True, spec.evidence_contract_error
    assert spec.requires_criterion_runtime_records is True
    assert set(spec.criterion_test_targets) == {
        "R1364-SPEC", "R1364-SUPPORT", "R1364-RAINFALL", "R1364-SENSITIVITY",
        "R1364-MAPS", "R1364-PRESERVATION", "R1364-PDF", "R1364-MARGINS",
    }


def test_methods_report_harmonized_support_and_limits() -> None:
    main = (REV / "main.tex").read_text(encoding="utf-8")
    method = _module("03_metodo.tex").lower()
    assert "R1364" in main
    for token in (
        "pegada projetada", "161", "37{,}296674", "560{,}790680",
        "igual área", "0,05", "constante", "não constituem validação",
    ):
        assert token in method, token
    assert "causal" not in _module("03_metodo.tex").lower() or "não" in method


def test_annual_rainfall_values_match_r1362_audit() -> None:
    audit = _json(R1362)
    text = _module("04_resultados_ndvi.tex")
    for year in range(2006, 2026):
        value = _pt3(audit["rainfall_harmonized_footprint_mm"][str(year)])
        assert re.search(rf"{year}\s*&\s*{re.escape(value)}\s*&", text), (year, value)


def test_percentile_sensitivity_matches_harmonized_series() -> None:
    audit = _json(R1362)
    text = _module("05_resultados_chirps.tex")
    series = audit["rainfall_harmonized_footprint_mm"]
    import numpy as np

    for q in (10, 15, 20, 25, 30):
        threshold = float(np.quantile(
            [series[str(y)] for y in range(1991, 2021)], q / 100,
            method="linear",
        ))
        dry = [y for y in range(2006, 2026) if series[str(y)] < threshold]
        assert _pt3(threshold) in text
        assert all(str(year) in text for year in dry)
    for token in ("560,791", "574,374", "578,427", "2007, 2010, 2012, 2013, 2014"):
        assert token in text, token


def test_maps_match_dry_years_and_reuse_verified_panels() -> None:
    audit = _json(R1362)
    manifest = _json(REV / "map_manifest_r1364.json")
    assert audit["p20"]["dry_years"] == [2010, 2012, 2013]
    assert len(manifest["maps"]) == 3
    for item in manifest["maps"]:
        assert len(item["panels"]) == 2
        assert item["spec_id"] == "SPEC-935-R1364"
        for panel in item["panels"]:
            path = REV / "figures" / panel["path"]
            assert path.is_file()
            assert _sha(path) == panel["sha256"]


def test_r1353_and_r1359_remain_unchanged() -> None:
    manifest = _json(MANIFEST)
    assert manifest["preservation"]["r1353_manifest_sha256"] == _sha(R1353_MANIFEST)
    assert manifest["preservation"]["r1359_manifest_sha256"] == _sha(R1359_MANIFEST)
    assert manifest["preservation"]["r1353_manifest_sha256"] == manifest["prechange_hashes"]["r1353_manifest_sha256"]
    assert manifest["preservation"]["r1359_manifest_sha256"] == manifest["prechange_hashes"]["r1359_manifest_sha256"]


def test_pdf_and_manifest_are_current_and_within_page_limit() -> None:
    manifest = _json(MANIFEST)
    assert PDF.is_file()
    assert manifest["spec_id"] == "SPEC-935-R1364"
    assert manifest["pdf_sha256"] == _sha(PDF)
    assert manifest["pdf_pages"] == len(PdfReader(str(PDF)).pages)
    assert 1 <= manifest["pdf_pages"] <= 24
    assert manifest["externally_validated"] is False
    assert manifest["independent_review_completed"] is False
    assert manifest["new_geospatial_downloads"] is False


def test_margin_audit_and_bibliography_pass() -> None:
    manifest = _json(MANIFEST)
    margin = _json(MARGIN)
    assert margin["pdf_sha256"] == _sha(PDF)
    assert margin["all_inside_margins"] is True
    assert margin["overfull_boxes"] == margin["underfull_boxes"] == 0
    assert len(margin["images"]) == 6
    assert manifest["citation_audit"]["all_citations_resolved_to_bib"] is True
    assert manifest["citation_audit"]["citation_keys_unique"] is True

"""R1359: diagnóstico editorial, benchmark e revisão cartográfica de Crateús."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
ARTICLE = DATA / "article"
REVISION = ARTICLE / "r1359"
SPEC = ROOT / "specs" / "SPEC-935-R1359-diagnostico-gap-cartografia.md"
REPORT = REVISION / "editorial_diagnostic_r1359.md"
SCANNERS = REVISION / "scanner_receipts_r1359.json"
BENCHMARK = REVISION / "benchmark_sources_r1359.json"
MAP_MANIFEST = REVISION / "map_manifest_r1359.json"
REVISION_MAIN = REVISION / "main.tex"
REVISION_PDF = REVISION / "build" / "artigo_crateus.pdf"
REVISION_MANIFEST = REVISION / "article_manifest_r1359.json"
MARGIN_AUDIT = REVISION / "margin_audit_r1359.json"
BASELINE_MANIFEST = ARTICLE / "article_manifest.json"


def _read(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return path.read_text(encoding="utf-8")


def _json(path: Path) -> dict:
    return json.loads(_read(path))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_spec_is_loadable_and_declares_scope() -> None:
    text = _read(SPEC)
    assert "spec_id: SPEC-935-R1359" in text
    assert "test_file: tests/test_r1359_diagnostico_gap_cartografia.py" in text
    assert "R1359-SCANNERS" in text
    assert "R1359-BENCHMARK" in text
    assert "24 páginas" in text
    assert "0000-0001-8996-2887" in text
    assert "marceloclaro@gmail.com" in text
    assert "Qualis" in text


def test_diagnostic_report_is_evidence_linked_and_didactic() -> None:
    text = _read(REPORT).lower()
    for token in (
        "rubrica",
        "10/10",
        "diagnóstico",
        "prioridade",
        "evidência",
        "gap",
        "limitação",
        "ação corretiva",
        "revisão por pares",
    ):
        assert token in text, token
    assert "garantido" not in text


def test_scanner_receipts_identify_inputs_and_limits() -> None:
    data = _json(SCANNERS)
    assert data["spec_id"] == "SPEC-935-R1359"
    assert data["externally_validated"] is False
    assert data["corpus_path"].endswith("article/r1359/corpus_r1359.txt")
    assert data["corpus_sha256"] == _sha(REVISION / "corpus_r1359.txt")
    assert data["sroi_included_as_result"] is False
    assert len(data["inputs"]) >= 2
    assert data["runs"]
    for path, digest in data["inputs"].items():
        source = ROOT / path
        assert source.is_file(), path
        assert _sha(source) == digest, path
    for run in data["runs"]:
        assert run["status"] in {"completed", "blocked", "failed"}
        assert run["limitations"]
        if run["status"] == "completed":
            assert run["input_sha256"] in data["inputs"].values()
    assert any(run["id"] == "diagnostic_pipeline_local" for run in data["runs"])
    assert any(run["id"] == "social_impact_sroi" and run["status"] == "blocked" for run in data["runs"])


def test_benchmark_sources_have_persistent_identifiers() -> None:
    data = _json(BENCHMARK)
    assert data["spec_id"] == "SPEC-935-R1359"
    assert data["search_date"]
    assert data["selection_method"]
    assert len(data["sources"]) >= 3
    for source in data["sources"]:
        assert source["title"]
        assert source["journal"]
        assert source["role_in_benchmark"]
        assert re.fullmatch(r"10\.\d{4,9}/\S+", source["doi"]), source
        assert source["verification_status"] in {"verified", "unverified"}
        if source["verification_status"] == "verified":
            assert source["verification_url"].startswith("https://")


def test_gap_is_distinguished_from_local_contribution() -> None:
    text = _read(REPORT).lower()
    assert "lacuna publicada" in text
    assert "lacuna operacional" in text
    assert "contribuição local" in text
    assert "não estabelece causalidade" in text
    assert "explicações alternativas" in text


def test_new_maps_have_legends_provenance_and_hashes() -> None:
    data = _json(MAP_MANIFEST)
    assert data["spec_id"] == "SPEC-935-R1359"
    assert data["new_geospatial_downloads"] is False
    assert data["externally_validated"] is False
    assert len(data["maps"]) == 3
    for item in data["maps"]:
        image = REVISION / item["path"]
        assert image.is_file(), image
        assert _sha(image) == item["sha256"], image
        assert item["width_px"] >= 2000
        assert item["height_px"] >= 600
        assert item["title"] and item["year"]
        assert item["legend"] and item["legend"]["no_data"]
        assert item["legend"]["units"] == "NDVI adimensional"
        assert item["source"] and item["crs"]
        assert item["attribution"]
        assert len(item["panels"]) == 2
        for panel in item["panels"]:
            panel_path = REVISION / "figures" / panel["path"]
            assert panel_path.is_file(), panel_path
            assert _sha(panel_path) == panel["sha256"], panel_path


def test_author_metadata_matches_user_supplied_values() -> None:
    text = _read(REVISION_MAIN)
    assert r"\author{Marcelo Claro Laranjeira" in text
    assert "0000-0001-8996-2887" in text
    assert "https://orcid.org/0000-0001-8996-2887" in text
    assert "marceloclaro@gmail.com" in text
    assert "Autoria a definir pelo usuário" not in text


def test_revision_pdf_is_24_pages_and_matches_manifest() -> None:
    manifest = _json(REVISION_MANIFEST)
    assert manifest["spec_id"] == "SPEC-935-R1359"
    assert manifest["pdf_pages"] <= 24
    assert len(PdfReader(str(REVISION_PDF)).pages) <= 24
    assert manifest["pdf_sha256"] == _sha(REVISION_PDF)
    assert manifest["new_geospatial_downloads"] is False
    assert manifest["externally_validated"] is False


def test_margin_audit_matches_final_pdf() -> None:
    manifest = _json(REVISION_MANIFEST)
    audit = _json(MARGIN_AUDIT)
    assert audit["spec_id"] == "SPEC-935-R1359"
    assert audit["pdf_sha256"] == _sha(REVISION_PDF)
    assert manifest["margin_audit_sha256"] == _sha(MARGIN_AUDIT)
    assert audit["all_inside_margins"] is True
    assert len(audit["images"]) == 6
    assert audit["overfull_boxes"] == 0
    assert audit["underfull_boxes"] == 0


def test_r1353_baseline_remains_unchanged() -> None:
    manifest = _json(BASELINE_MANIFEST)
    assert manifest["spec_id"] == "SPEC-935-R1353"
    files = manifest["files"]
    for relative in (
        "main.tex",
        *(f"modules/{name}.tex" for name in (
            "00_preamulo", "01_introducao", "02_area_e_dados", "03_metodo",
            "04_resultados_ndvi", "05_resultados_chirps", "06_mapas",
            "07_discussao", "08_conclusao", "09_referencias",
        )),
    ):
        assert files[relative] == _sha(ARTICLE / relative), relative

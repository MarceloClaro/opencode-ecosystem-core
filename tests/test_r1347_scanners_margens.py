"""R1347: scanners científicos e enquadramento das figuras nas margens."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
ARTICLE = DATA / "article"
MODULES = ARTICLE / "modules"
BUILD = ARTICLE / "build"
PDF = BUILD / "artigo_crateus.pdf"
LOG = BUILD / "main.log"
SPEC_ID = "SPEC-935-R1347"
SCANNER_RECEIPT = ARTICLE / "scanner_receipts.json"
MARGIN_AUDIT = ARTICLE / "margin_audit.json"
MANIFEST = ARTICLE / "article_manifest.json"
MODULE_NAMES = (
    "00_preamulo",
    "01_introducao",
    "02_area_e_dados",
    "03_metodo",
    "04_resultados_ndvi",
    "05_resultados_chirps",
    "06_mapas",
    "07_discussao",
    "08_conclusao",
    "09_referencias",
)


def _read(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return path.read_text(encoding="utf-8")


def _corpus() -> str:
    parts = [_read(ARTICLE / "main.tex")]
    parts.extend(_read(MODULES / f"{name}.tex") for name in MODULE_NAMES)
    return "\n".join(parts)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_spec_is_loadable_and_declares_anti_overclaim() -> None:
    from sdd.spec_engine import spec_registry

    spec = spec_registry.get(SPEC_ID)
    assert spec is not None
    assert spec.to_dict()["spec_id"] == SPEC_ID
    text = _read(ROOT / "specs" / f"{SPEC_ID}-scanners-margens.md")
    assert "externally_validated` permanece `false" in text
    assert "Nenhuma nota, Qualis, aceite ou endosso" in text
    assert "Nenhum novo download" in text


def test_scanner_receipts_are_complete_and_non_certifying() -> None:
    receipt = json.loads(_read(SCANNER_RECEIPT))
    assert receipt["corpus_mode"] == "retained"
    assert receipt["corpus_id"] == "R1347-article-crateus"
    assert receipt["externally_validated"] is False
    assert receipt["overall_grade_claimed"] is False
    for key in (
        "scientific_reasoning_scan",
        "super_rigor_audit",
        "diagnostic_pipeline",
    ):
        assert key in receipt, key
        entry = receipt[key]
        assert entry["score_kind"].endswith("heuristic") or entry[
            "score_kind"
        ].endswith("local"), (key, entry.get("score_kind"))
        assert entry["scientific_quality_assessed"] is False, key
        assert entry["external_validation"] is False, key
        assert entry["human_review_required"] is True, key
        authority = entry["authority"]
        assert authority["scientific_certification"] is False, key
        assert authority["publication_allowed"] is False, key
        assert authority["confidence_promotion_allowed"] is False, key
    scientific = receipt["scientific_reasoning_scan"]
    assert scientific["status"].endswith("_rigor"), scientific["status"]
    assert scientific["recommendations"]
    rigor = receipt["super_rigor_audit"]
    assert rigor["status"] == "requires_refinement"
    assert rigor["external_validation"] is False


def test_corpus_hash_matches_retained_manuscript() -> None:
    receipt = json.loads(_read(SCANNER_RECEIPT))
    expected = hashlib.sha256(_corpus().encode("utf-8")).hexdigest()
    assert receipt["corpus_sha256"] == expected
    assert re.fullmatch(r"[0-9a-f]{64}", expected)
    for key in (
        "scientific_reasoning_scan",
        "super_rigor_audit",
        "diagnostic_pipeline",
    ):
        assert receipt[key]["input_sha256"] == expected, key


def test_margin_audit_reports_all_images_inside_text_area() -> None:
    audit = json.loads(_read(MARGIN_AUDIT))
    assert audit["pdf_sha256"] == _sha(PDF)
    assert audit["page_size_pt"] == [595.276, 841.89]
    assert audit["margins_cm"] == {
        "left": 3.0,
        "right": 2.0,
        "top": 3.0,
        "bottom": 2.0,
    }
    area = audit["text_area_pt"]
    assert area == [85.039, 56.693, 85.039, 56.693]
    images = audit["images"]
    assert len(images) == 6, len(images)
    x0, y0, x1, y1 = area
    tolerance = 1.0
    for image in images:
        bx0, by0, bx1, by1 = image["bbox_pt"]
        assert bx0 >= x0 - tolerance, image
        assert by0 >= y0 - tolerance, image
        assert bx1 <= 595.276 - x1 + tolerance, image
        assert by1 <= 841.89 - y1 + tolerance, image
        assert image["inside_margins"] is True, image
    assert audit["all_inside_margins"] is True
    assert audit["externally_validated"] is False


def test_no_overfull_or_underfull_in_build_log() -> None:
    log = _read(LOG).lower()
    assert "overfull" not in log
    assert "underfull" not in log
    audit = json.loads(_read(MARGIN_AUDIT))
    assert audit["overfull_boxes"] == 0
    assert audit["underfull_boxes"] == 0


def test_hypothesis_and_refutation_criteria_are_explicit() -> None:
    method = _read(MODULES / "03_metodo.tex")
    assert "proposição descritiva" in method
    assert "previsão mensurável" in method
    assert "critério de refutação" in method
    assert "não estabelece causalidade" in method
    assert "não há grupo de controle" in method


def test_pdf_and_manifest_remain_consistent_after_r1347() -> None:
    raw = PDF.read_bytes()
    assert raw.startswith(b"%PDF") and len(raw) > 20000
    pages = len(re.findall(rb"/Type\s*/Page(?![s])", raw))
    manifest = json.loads(_read(MANIFEST))
    assert "scanner_receipts_sha256" in manifest, "recibo de scanners ausente"
    assert "margin_audit_sha256" in manifest, "auditoria de margens ausente"
    assert manifest["pdf_pages"] == pages
    assert manifest["pdf_sha256"] == hashlib.sha256(raw).hexdigest()
    assert manifest["scanner_receipts_sha256"] == _sha(SCANNER_RECEIPT)
    assert manifest["margin_audit_sha256"] == _sha(MARGIN_AUDIT)
    assert manifest["externally_validated"] is False

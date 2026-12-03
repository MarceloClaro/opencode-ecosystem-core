"""R1352: legendas com áreas e percentuais dos clusters em todos os mapas."""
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
MANIFEST = ARTICLE / "article_manifest.json"
CORPUS = ARTICLE / "r1347_corpus.txt"
SCANNER_RECEIPT = ARTICLE / "scanner_receipts.json"
MCP_RESULTS = ARTICLE / "scanner_mcp_results.json"
MARGIN_AUDIT = ARTICLE / "margin_audit.json"
R1350 = ARTICLE / "ml_areas_r1350.json"
PERCENT = ARTICLE / "cluster_percentages_r1352.json"
MAPS_SUMMARY = DATA / "maps" / "maps_summary.json"
MAPS_MANIFEST = DATA / "maps" / "maps_manifest.json"
SPEC = ROOT / "specs" / "SPEC-935-R1352-legendas-clusters-mapas.md"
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
SHORT_CLASSES = ("Muito baixo", "Baixo", "Médio", "Alto", "Muito alto")
YEARS = (2010, 2011, 2012, 2013, 2014)


def _read(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return path.read_text(encoding="utf-8")


def _json(path: Path) -> dict:
    return json.loads(_read(path))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _corpus() -> str:
    parts = [_read(ARTICLE / "main.tex")]
    parts.extend(_read(MODULES / f"{name}.tex") for name in MODULE_NAMES)
    return "\n".join(parts)


def _expected_percentages() -> dict[str, list[float]]:
    areas = _json(R1350)["areas_km2"]
    return {
        year: [round(100.0 * value / sum(values), 3) for value in values]
        for year, values in areas.items()
    }


def _blocks() -> dict[str, str]:
    text = _read(MODULES / "06_mapas.tex")
    blocks: dict[str, str] = {}
    for block in text.split("\\begin{figure}")[1:]:
        match = re.search(r"ndvi_([a-z0-9_]+)\.png", block)
        if match:
            blocks[match.group(1)] = block.split("\\end{figure}")[0]
    return blocks


def test_spec_is_loadable_and_declares_scope() -> None:
    text = _read(SPEC)
    assert "spec_id: SPEC-935-R1352" in text
    assert "test_file: tests/test_r1352_legendas_clusters_mapas.py" in text
    assert "R1352-PERCENT" in text
    assert "R1352-LEGEND" in text
    assert "R1352-TABLE" in text
    body = text.split("---", 2)[-1]
    assert "externally_validated` permanece\n   `false`" in body
    assert "24" in body


def test_cluster_percentages_are_derived_from_frozen_r1350() -> None:
    data = _json(PERCENT)
    frozen = _json(R1350)
    for key in (
        "schema_version",
        "created_at",
        "spec_id",
        "source_receipt",
        "source_receipt_sha256",
        "class_short_names",
        "years",
        "areas_km2",
        "percentages",
        "area_sums_km2",
        "valid_pixels",
        "cell_area_km2",
        "externally_validated",
        "causal_claim",
        "limitations",
    ):
        assert key in data, key
    assert data["spec_id"] == "SPEC-935-R1352"
    assert data["source_receipt"] == "ml_areas_r1350.json"
    assert data["source_receipt_sha256"] == _sha(R1350)
    assert data["class_short_names"] == list(SHORT_CLASSES)
    assert data["years"] == list(YEARS)
    assert data["areas_km2"] == frozen["areas_km2"]
    assert data["valid_pixels"] == frozen["samples"]["pixels_per_date"]
    assert data["cell_area_km2"] == frozen["source"]["cell_area_km2"]
    expected = _expected_percentages()
    for year in YEARS:
        key = str(year)
        recorded = data["percentages"][key]
        assert len(recorded) == 5
        for got, want in zip(recorded, expected[key]):
            assert abs(got - want) < 0.0015, (year, got, want)
        assert abs(sum(recorded) - 100.0) < 0.005, (year, sum(recorded))
        assert abs(data["area_sums_km2"][key] - sum(frozen["areas_km2"][key])) < 1.0
    assert data["externally_validated"] is False
    assert data["causal_claim"] is False


def test_all_six_maps_have_cluster_area_legends() -> None:
    manifest = _json(MAPS_MANIFEST)
    slots = manifest["slots"]
    assert len(slots) == 6
    blocks = _blocks()
    assert set(blocks) == set(slots), (set(blocks), set(slots))
    summary = {row["slug"]: row["year"] for row in _json(MAPS_SUMMARY)["per_year"]}
    expected = _expected_percentages()
    areas = _json(R1350)["areas_km2"]
    for slug in slots:
        block = blocks[slug]
        assert f"ndvi_{slug}.png" in block, slug
        year = str(summary[slug])
        assert year in block, slug
        for index, name in enumerate(SHORT_CLASSES):
            pct = f"{expected[year][index]:.3f}".replace(".", ",")
            area = f"{areas[year][index]:.3f}".replace(".", ",")
            assert name in block, (slug, name)
            assert pct in block, (slug, name, pct)
            assert area in block, (slug, name, area)
        assert "Legenda dos clusters" in block, slug
        assert "área válida" in block, slug


def test_consolidated_cluster_percentage_table() -> None:
    text = _read(MODULES / "06_mapas.tex")
    assert "\\label{tab:percentuais_clusters}" in text
    assert "Percentual dos clusters" in text
    expected = _expected_percentages()
    for year in YEARS:
        assert str(year) in text
        for index in range(5):
            pct = f"{expected[str(year)][index]:.3f}".replace(".", ",")
            assert pct in text, (year, index, pct)
    assert "\\toprule" in text and "\\bottomrule" in text
    assert "ml\\_areas\\_r1350.json" in text


def test_cartographic_and_cluster_metrics_are_distinguished() -> None:
    text = _read(MODULES / "06_mapas.tex")
    assert "máximo por pixel" in text
    assert "mediana temporal" in text
    assert "sete limiares" in text
    assert "cinco clusters" in text
    assert "não são diretamente comparáveis" in text or "não equivale" in text
    assert "não estabelece causalidade" in text.lower() or "não estabelecem causalidade" in text.lower()


def test_pdf_has_exactly_24_pages_and_clean_log() -> None:
    assert _sha(PDF) == hashlib.sha256(PDF.read_bytes()).hexdigest()
    assert len(re.findall(rb"/Type\s*/Page(?![s])", PDF.read_bytes())) == 24
    log = _read(LOG).lower()
    for token in ("citation", "undefined", "overfull", "underfull", "^! "):
        assert token not in log, token
    corpus = _corpus()
    assert "\\newpage" not in corpus
    assert "\\clearpage" not in corpus
    assert corpus.count("não é mapeamento pedológico") == 1
    attribution = "Ujaval Gandhi, Spatial Thoughts, CC BY 4.0, Obra derivada, sem endosso"
    assert attribution in _read(MODULES / "02_area_e_dados.tex")
    assert attribution in _read(MODULES / "06_mapas.tex")


def test_anchor_chain_is_reanchored() -> None:
    manifest = _json(MANIFEST)
    corpus_sha = hashlib.sha256(_corpus().encode("utf-8")).hexdigest()
    assert manifest["spec_id"] == "SPEC-935-R1353"
    assert manifest["pdf_pages"] == 24
    assert manifest["pdf_sha256"] == _sha(PDF)
    assert manifest["corpus_sha256"] == corpus_sha
    assert manifest["r1347_corpus_sha256"] == corpus_sha
    assert manifest["cluster_percentages_r1352_sha256"] == _sha(PERCENT)
    receipt = _json(SCANNER_RECEIPT)
    assert receipt["corpus_sha256"] == corpus_sha
    for key in ("scientific_reasoning_scan", "super_rigor_audit", "diagnostic_pipeline"):
        assert receipt[key]["input_sha256"] == corpus_sha
    mcp = _json(MCP_RESULTS)
    for key in ("scientific_reasoning_scan", "super_rigor_audit"):
        assert mcp[key]["result"]["triage"]["input_sha256"] == corpus_sha
    margin = _json(MARGIN_AUDIT)
    assert margin["pdf_sha256"] == _sha(PDF)
    assert margin["all_inside_margins"] is True
    assert len(margin["images"]) == 6
    assert manifest["margin_audit_sha256"] == _sha(MARGIN_AUDIT)
    assert manifest["scanner_receipts_sha256"] == _sha(SCANNER_RECEIPT)
    assert manifest["scanner_mcp_results_sha256"] == _sha(MCP_RESULTS)


def test_no_new_downloads_and_prior_receipts_preserved() -> None:
    manifest = _json(MANIFEST)
    for key in ("new_geospatial_downloads", "synthetic_rasters", "externally_validated"):
        assert manifest[key] is False
    assert len(list((DATA / "modis").glob("A*.json.gz"))) == 920
    assert len(list((DATA / "chirps").glob("*.tif"))) == 35
    data = _json(PERCENT)
    assert data["externally_validated"] is False
    assert data["causal_claim"] is False
    for key in (
        "lean_proof_receipt_r1351_sha256",
        "numeric_audit_r1351_sha256",
        "sensitivity_r1351_sha256",
        "maps_manifest_sha256",
        "ml_areas_r1350_sha256",
    ):
        assert key in manifest, key
    assert manifest["lean_proof_receipt_r1351_sha256"] == _sha(
        ARTICLE / "lean_proof_receipt_r1351.json"
    )
    assert manifest["oracle_defect_receipt_r1351_sha256"] == _sha(
        ARTICLE / "oracle_defect_receipt_r1351.json"
    )

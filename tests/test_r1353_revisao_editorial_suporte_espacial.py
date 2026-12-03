"""R1353: auditoria editorial e sensibilidade do suporte espacial CHIRPS."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
ARTICLE = DATA / "article"
MODULES = ARTICLE / "modules"
PDF = ARTICLE / "build" / "artigo_crateus.pdf"
LOG = ARTICLE / "build" / "main.log"
MANIFEST = ARTICLE / "article_manifest.json"
AUDIT = ARTICLE / "chirps_support_audit_r1353.json"
DOSSIER = ARTICLE / "editorial_readiness_r1353.md"
SOURCE_SCRIPT = ARTICLE / "build_r1353_chirps_support_audit.py"
SPEC = ROOT / "specs" / "SPEC-935-R1353-revisao-editorial-suporte-espacial.md"
SUMMARY = DATA / "analysis_summary.json"
CHIRPS = DATA / "chirps"
R1350 = ARTICLE / "ml_areas_r1350.json"
R1351_AUDIT = ARTICLE / "numeric_audit_r1351.json"
R1351_SENSITIVITY = ARTICLE / "sensitivity_r1351.json"
R1352_PERCENT = ARTICLE / "cluster_percentages_r1352.json"


def _read(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return path.read_text(encoding="utf-8")


def _json(path: Path) -> dict:
    return json.loads(_read(path))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_spec_is_loadable_and_declares_scope() -> None:
    text = _read(SPEC)
    assert "spec_id: SPEC-935-R1353" in text
    assert "test_file: tests/test_r1353_revisao_editorial_suporte_espacial.py" in text
    assert "R1353-CHIRPS-SENSITIVITY" in text
    assert "R1353-EDITORIAL" in text
    assert "exatamente 24 páginas" in text
    assert "nenhum\n  novo download" in text
    assert "Qualis e aceite editorial não são garantidos" in text


def test_support_audit_uses_all_local_rasters() -> None:
    data = _json(AUDIT)
    for key in (
        "schema_version",
        "spec_id",
        "source_files",
        "source_files_sha256",
        "grid",
        "modis_subset",
        "study_area",
        "weighting_method",
        "rainfall_9x9_mm",
        "rainfall_roi_weighted_mm",
        "p20_9x9_mm",
        "p20_roi_weighted_mm",
        "dry_years_9x9",
        "dry_years_roi_weighted",
        "dry_years_match",
        "roi_intersected_cells",
        "externally_validated",
        "new_geospatial_downloads",
    ):
        assert key in data, key
    rasters = sorted(CHIRPS.glob("chirps-v3.0.*.tif"))
    assert len(rasters) == 35
    assert len(data["source_files"]) == 35
    assert data["source_files_sha256"] == {
        p.name: _sha(p) for p in rasters
    }
    modis_hashes = data["modis_subset"]["representative_metadata_files_sha256"]
    local_modis = {p.name: p for p in (DATA / "modis").glob("A*.json.gz")}
    assert len(modis_hashes) == 40
    assert all(name in local_modis and _sha(local_modis[name]) == digest
               for name, digest in modis_hashes.items())
    assert set(data["rainfall_9x9_mm"]) == {str(y) for y in range(1991, 2026)}
    assert set(data["rainfall_roi_weighted_mm"]) == {str(y) for y in range(1991, 2026)}
    assert data["roi_intersected_cells"] == 64
    assert data["weighting_method"]["area_model"] == "spherical_lonlat_cell_intersection"
    assert data["grid"]["pixel_size_degrees"] == 0.05
    assert data["study_area"]["bounds"] == {
        "west": -40.8471,
        "east": -40.4863,
        "south": -5.3464,
        "north": -4.9870,
    }
    assert data["externally_validated"] is False
    assert data["new_geospatial_downloads"] is False


def test_modis_returned_grid_is_not_mislabeled_as_exact_40_km() -> None:
    data = _json(AUDIT)
    subset = data["modis_subset"]
    assert subset["nrows"] == 161
    assert subset["ncols"] == 161
    assert subset["cellsize_m"] == 231.656358264
    assert subset["requested_width_km"] == 40.0
    assert abs(subset["projected_width_km"] - 37.296673680504) < 1e-9
    assert abs(subset["projected_height_km"] - 37.296673680504) < 1e-9
    assert abs(subset["requested_minus_returned_width_km"] - 2.703326319496) < 1e-9
    assert subset["representative_metadata_files_checked"] == 40
    assert subset["unique_geometries_in_sample"] == 1
    assert subset["declared_geographic_bounds_are_exact_pixel_footprint"] is False


def test_legacy_series_reproduces_existing_summary() -> None:
    data = _json(AUDIT)
    summary = _json(SUMMARY)
    values = {row["year"]: row["rainfall_mm"] for row in summary["annual_records"]}
    assert len(values) == 20
    for year, value in values.items():
        assert abs(data["rainfall_9x9_mm"][str(year)] - value) < 1e-9, year
    # O resumo legado serializa o quantil em seis casas; a auditoria retém a
    # precisão dupla recalculada dos 30 valores da linha de base.
    assert abs(data["p20_9x9_mm"] - summary["rainfall_p20_mm"]) < 1e-6


def test_roi_weighted_p20_and_dry_years_are_reported() -> None:
    data = _json(AUDIT)
    assert abs(data["p20_9x9_mm"] - 545.3928530846114) < 1e-9
    assert abs(data["p20_roi_weighted_mm"] - 559.5160320639883) < 1e-6
    assert data["dry_years_9x9"] == [2010, 2012, 2013]
    assert data["dry_years_roi_weighted"] == [2010, 2012, 2013]
    assert data["dry_years_match"] is True
    assert abs(data["p20_difference_mm"] - 14.1231789793769) < 1e-6
    assert data["baseline_years"] == list(range(1991, 2021))
    assert data["quantile_method"] == "linear"


def test_method_describes_pooling_and_support_mismatch() -> None:
    method = _read(MODULES / "03_metodo.tex")
    discussion = _read(MODULES / "07_discussao.tex")
    results = _read(MODULES / "05_resultados_chirps.tex")
    assert "129.605" in method
    assert "medianas anuais por pixel" in method
    assert "silhouette" in method.lower()
    assert "sem comparação sistemática de $k$" in method.lower()
    assert "559,516" in results
    assert "545,393" in results
    assert "não coincidentes" in method.lower() or "suportes espaciais diferentes" in method.lower()
    assert "37,297" in method
    assert "nominal" in method.lower()
    assert "14,123" in discussion
    assert "2010, 2012 e 2013" in discussion


def test_readiness_dossier_separates_evidence_and_blockers() -> None:
    text = _read(DOSSIER).lower()
    for token in (
        "autoria",
        "periódico-alvo",
        "lacuna de pesquisa",
        "k-means",
        "37,297",
        "área de interseção",
        "busca externa",
        "bloqueador",
        "não garante",
        "fonte local",
    ):
        assert token in text, token
    assert "qualis a1 garantido" not in text


def test_pdf_remains_24_pages_and_clean() -> None:
    raw = PDF.read_bytes()
    assert len(re.findall(rb"/Type\s*/Page(?![s])", raw)) == 24
    log = _read(LOG).lower()
    for token in ("citation", "undefined", "overfull", "underfull", "! "):
        assert token not in log, token
    assert "destination with the same identifier" not in log
    for p in (ARTICLE / "main.tex", *sorted(MODULES.glob("*.tex"))):
        body = p.read_text(encoding="utf-8")
        assert "\\newpage" not in body
        assert "\\clearpage" not in body


def test_manifest_anchors_new_audit_without_mutating_prior_receipts() -> None:
    manifest = _json(MANIFEST)
    assert manifest["spec_id"] == "SPEC-935-R1353"
    assert manifest["pdf_pages"] == 24
    assert manifest["pdf_sha256"] == _sha(PDF)
    assert manifest["chirps_support_audit_r1353_sha256"] == _sha(AUDIT)
    assert manifest["editorial_readiness_r1353_sha256"] == _sha(DOSSIER)
    assert manifest["ml_areas_r1350_sha256"] == _sha(R1350)
    assert manifest["numeric_audit_r1351_sha256"] == _sha(R1351_AUDIT)
    assert manifest["sensitivity_r1351_sha256"] == _sha(R1351_SENSITIVITY)
    assert manifest["cluster_percentages_r1352_sha256"] == _sha(R1352_PERCENT)
    assert manifest["externally_validated"] is False


def test_no_new_geospatial_data_or_external_claims() -> None:
    audit = _json(AUDIT)
    manifest = _json(MANIFEST)
    assert len(list(CHIRPS.glob("chirps-v3.0.*.tif"))) == 35
    assert len(list((DATA / "modis").glob("A*.json.gz"))) == 920
    assert audit["new_geospatial_downloads"] is False
    assert audit["externally_validated"] is False
    assert manifest["new_geospatial_downloads"] is False
    assert manifest["externally_validated"] is False
    receipt = _json(ARTICLE / "oracle_defect_receipt_r1351.json")
    assert manifest["oracle_defect_receipt_r1351_sha256"] == _sha(
        ARTICLE / "oracle_defect_receipt_r1351.json"
    )
    assert receipt["externally_validated"] is False

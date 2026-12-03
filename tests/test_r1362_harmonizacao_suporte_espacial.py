"""Contratos fail-closed para a mitigação espacial aditiva R1362."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
ARTICLE = DATA / "article"
REVISION = ARTICLE / "r1362"
SPEC = ROOT / "specs" / "SPEC-935-R1362-harmonizacao-suporte-espacial.md"
AUDIT = REVISION / "support_harmonization_audit_r1362.json"
REPORT = REVISION / "support_harmonization_r1362.md"
MANIFEST_R1353 = ARTICLE / "article_manifest.json"
MANIFEST_R1359 = ARTICLE / "r1359" / "article_manifest_r1359.json"


def _json(path: Path) -> dict:
    assert path.is_file(), f"artefato ausente: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_spec_declares_scope_and_fail_closed_constraints() -> None:
    text = SPEC.read_text(encoding="utf-8").lower()
    for token in (
        "r1362", "161 × 161", "nenhum download", "sem instalar dependências",
        "r1353", "r1359", "p20", "convergência", "não afirmar causalidade",
    ):
        assert token in text, token


def test_support_audit_uses_exact_modis_grid_footprint() -> None:
    data = _json(AUDIT)
    footprint = data["modis_footprint"]
    assert data["spec_id"] == "SPEC-935-R1362"
    assert footprint["geometry_source"] == "local_MODIS_sinusoidal_grid_metadata"
    assert footprint["ncols"] == footprint["nrows"] == 161
    assert footprint["cellsize_m"] > 0
    assert footprint["projected_area_km2"] > 0
    assert footprint["not_nominal_40km_rectangle"] is True
    assert data["weighting"]["projection"] == "MODIS_sinusoidal_equal_area"
    assert data["weighting"]["all_weights_nonnegative"] is True
    assert data["weighting"]["area_conservation_relative_error"] <= data["weighting"]["area_tolerance_relative"]
    assert data["weighting"]["densification_converged"] is True
    assert data["weighting"]["independent_crosscheck"]["passed"] is True
    assert data["weighting"]["independent_crosscheck"]["method"] == "direct_horizontal_slice_integration"
    assert data["weighting"]["independent_crosscheck"]["max_cell_difference_relative_to_footprint"] <= data["weighting"]["area_tolerance_relative"]


def test_harmonized_series_has_complete_provenance_and_quantile() -> None:
    data = _json(AUDIT)
    series = data["rainfall_harmonized_footprint_mm"]
    assert set(series) == {str(year) for year in range(1991, 2026)}
    assert data["p20"]["method"] == "linear"
    assert data["p20"]["baseline_years"] == list(range(1991, 2021))
    assert data["p20"]["analysis_years"] == list(range(2006, 2026))
    assert data["p20"]["threshold_mm"] > 0
    assert all(year in range(2006, 2026) for year in data["p20"]["dry_years"])
    assert len(data["source_files_sha256"]) == 35
    assert len(data["modis_metadata_sha256"]) == 40
    assert data["legacy_reproduction"]["max_abs_error_mm"] < 1e-9
    assert data["code_sha256"]


def test_legacy_and_rectangle_sensitivities_are_retained() -> None:
    data = _json(AUDIT)
    assert data["sensitivities"]["legacy_9x9"]["p20_mm"] > 0
    assert data["sensitivities"]["r1353_rectangle_weighted"]["p20_mm"] > 0
    assert data["sensitivities"]["modis_exact_footprint"]["p20_mm"] == data["p20"]["threshold_mm"]
    assert all("dry_years" in item for item in data["sensitivities"].values())
    assert data["r1353_artifacts_modified"] is False
    assert data["r1359_artifacts_modified"] is False


def test_r1353_and_r1359_artifacts_remain_unchanged() -> None:
    data = _json(AUDIT)
    assert data["preservation"]["r1353_manifest_sha256"] == _sha(MANIFEST_R1353)
    assert data["preservation"]["r1359_manifest_sha256"] == _sha(MANIFEST_R1359)
    assert data["preservation"]["r1353_manifest_sha256"] == data["prechange_hashes"]["r1353_manifest_sha256"]
    assert data["preservation"]["r1359_manifest_sha256"] == data["prechange_hashes"]["r1359_manifest_sha256"]


def test_audit_does_not_claim_external_or_causal_validation() -> None:
    data = _json(AUDIT)
    assert data["externally_validated"] is False
    assert data["causal_claim"] is False
    assert data["new_geospatial_downloads"] is False
    assert data["synthetic_rasters"] is False
    assert data["limitations"]
    assert data["interpretation"]


def test_human_report_matches_audit_and_keeps_claims_bounded() -> None:
    data = _json(AUDIT)
    text = " ".join(REPORT.read_text(encoding="utf-8").lower().split())
    for token in (
        "560,790680", "545,392853", "559,516032", "2010, 2012 e 2013",
            "ainda não incorporado ao pdf r1359", "não validação geodésica externa",
        "nenhum dado geoespacial novo",
    ):
        assert token in text, token
    assert f'{data["p20"]["threshold_mm"]:.6f}'.replace(".", ",") in text
    assert data["p20"]["dry_years"] == [2010, 2012, 2013]

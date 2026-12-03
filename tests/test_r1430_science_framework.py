"""Critérios R1430: maturidade de engenharia do pacote científico.

Os artefatos reais são locais e verificados por hash; nenhum teste faz rede.
"""
from __future__ import annotations

import json
import socket
import urllib.request
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from marceloclaro.science import FRAMEWORK_VERSION, MATURITY
from marceloclaro.science.astronomy import validate_real_fits
from marceloclaro.science.cli import main
from marceloclaro.science.datasets import (
    DATA_ROOT,
    artifact_path,
    artifact_record,
    load_manifest,
    validate_reference_datasets,
    verify_manifest,
)
from marceloclaro.science.geospatial import (
    inspect_geotiff,
    masked_raster_summary,
    transform_point,
    validate_real_geotiff,
)
from marceloclaro.science.planetary import KeplerianOrbit, validate_sbdb_consistency
from marceloclaro.science.provenance import (
    load_json_artifact,
    safe_artifact_path,
    verify_artifact,
)


def test_c1_provenance_integrity_fail_closed(tmp_path):
    manifest = load_manifest()
    assert manifest["schema_version"] == 1
    assert manifest["external_validation"] is False
    assert {a["domain"] for a in manifest["artifacts"]} == {
        "geospatial", "astronomy", "planetary"
    }
    result = verify_manifest()
    assert result["ok"] is True
    assert result["artifact_count"] == 3
    assert result["external_validation"] is False
    for artifact in manifest["artifacts"]:
        path = artifact_path(artifact["id"])
        checked = verify_artifact(path, artifact["sha256"], artifact["bytes"])
        assert checked["sha256"] == artifact["sha256"]
        assert checked["bytes"] == artifact["bytes"]

    with pytest.raises(ValueError, match="SHA-256"):
        verify_artifact(artifact_path("nasa_modis_nile_2024_08_01"), "0" * 64)

    tampered = deepcopy(manifest)
    tampered["artifacts"][0]["local_path"] = "../fora-da-raiz.tif"
    root = tmp_path / "tampered-manifest"
    root.mkdir()
    (root / "manifest.json").write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="caminho"):
        verify_manifest(root=root)

    missing = deepcopy(manifest)
    missing["artifacts"] = [a for a in manifest["artifacts"] if a["domain"] != "planetary"]
    root_missing = tmp_path / "dominio-ausente"
    root_missing.mkdir()
    (root_missing / "manifest.json").write_text(json.dumps(missing), encoding="utf-8")
    with pytest.raises(ValueError, match="domínios"):
        verify_manifest(root=root_missing)

    duplicated = deepcopy(manifest)
    duplicated["artifacts"][1] = deepcopy(duplicated["artifacts"][0])
    duplicated["artifacts"][1]["id"] = "nasa_modis_nile_duplicate"
    root_duplicated = tmp_path / "dominio-duplicado"
    root_duplicated.mkdir()
    (root_duplicated / "manifest.json").write_text(json.dumps(duplicated), encoding="utf-8")
    with pytest.raises(ValueError, match="domínios"):
        verify_manifest(root=root_duplicated)

    root_duplicate_json = tmp_path / "json-duplicado"
    root_duplicate_json.mkdir()
    (root_duplicate_json / "manifest.json").write_text(
        '{"schema_version": 1, "schema_version": 1}', encoding="utf-8"
    )
    with pytest.raises(ValueError, match="duplicado"):
        load_manifest(root_duplicate_json)

    target = tmp_path / "alvo.txt"
    target.write_text("x", encoding="utf-8")
    (tmp_path / "link.txt").symlink_to(target.name)
    with pytest.raises(ValueError, match="symlink"):
        safe_artifact_path(tmp_path, "link.txt")


def test_c2_geospatial_real_and_synthetic():
    artifact = artifact_record("nasa_modis_nile_2024_08_01")
    result = validate_real_geotiff(artifact_path(artifact["id"]), artifact["expected"])
    assert result["driver"] == "GTiff"
    assert result["crs"] == "EPSG:4326"
    assert (result["width"], result["height"]) == (900, 600)
    assert result["count"] == 4
    assert result["bounds"] == [30.0, 30.0, 33.0, 32.0]
    assert result["alpha_min"] == result["alpha_max"] == 255
    assert result["colorinterp"][-1] == "alpha"
    assert result["sha256"] == artifact["sha256"]

    with pytest.raises(ValueError, match="obrigatórios"):
        validate_real_geotiff(artifact_path(artifact["id"]), {})
    unknown = dict(artifact["expected"])
    unknown["limite_digitado_errado"] = [0, 0, 0, 0]
    with pytest.raises(ValueError, match="desconhecida"):
        validate_real_geotiff(artifact_path(artifact["id"]), unknown)

    summary = masked_raster_summary(np.array([[0, 10], [20, 30]], dtype="uint8"), 0)
    assert summary == {
        "valid_count": 3,
        "nodata_count": 1,
        "valid_mean": 20.0,
        "valid_min": 10.0,
        "valid_max": 30.0,
    }
    transformed = transform_point(-74.5, 40.5, 4326, 3857)
    assert transformed["source_crs"] == "EPSG:4326"
    assert transformed["target_crs"] == "EPSG:3857"
    assert transformed["roundtrip_error_deg"] < 1e-8


def test_c3_astronomy_real_fits_wcs():
    artifact = artifact_record("hst_wfpc2_u5780205r")
    result = validate_real_fits(artifact_path(artifact["id"]), artifact["expected"])
    assert result["hdu_count"] == 2
    assert result["shape"] == [4, 200, 200]
    assert result["telescope"] == "HST"
    assert result["instrument"] == "WFPC2"
    assert result["wcs"]["has_celestial"] is True
    assert result["wcs"]["ctype"] == ["RA---TAN", "DEC--TAN"]
    assert result["wcs"]["max_roundtrip_error_px"] < 1e-6
    assert result["wcs"]["sample_count"] == 5
    assert result["wcs"]["validation_scope"] == "inverse_roundtrip_only"
    assert result["wcs"]["independent_reference"] is False
    assert result["wcs"]["reference_pixel_outside_cropped_data"] is True
    assert result["sha256"] == artifact["sha256"]
    assert result["warnings"]

    with pytest.raises(ValueError, match="obrigatórios"):
        validate_real_fits(artifact_path(artifact["id"]), {})
    nan_limit = dict(artifact["expected"])
    nan_limit["max_roundtrip_error_px"] = "nan"
    with pytest.raises(ValueError, match="limiar"):
        validate_real_fits(artifact_path(artifact["id"]), nan_limit)
    bool_limit = dict(artifact["expected"])
    bool_limit["max_roundtrip_error_px"] = True
    with pytest.raises((TypeError, ValueError), match="limiar"):
        validate_real_fits(artifact_path(artifact["id"]), bool_limit)


def test_c4_planetary_real_reference_limits():
    artifact = artifact_record("jpl_sbdb_1_ceres_orbit_48")
    record = load_json_artifact(
        artifact_path(artifact["id"]), artifact["sha256"], artifact["bytes"]
    )
    report = validate_sbdb_consistency(record)
    assert report["object"] == "1 Ceres (A801 AA)"
    assert report["orbit_id"] == "48"
    assert report["reference_period_days"] == 1680.0
    assert report["computed_period_days"] == pytest.approx(1683.9069155915254)
    assert report["period_relative_error"] < 0.005
    assert report["q_error_au"] <= 0.002
    assert report["ad_error_au"] <= 0.002
    assert report["mean_motion_relative_error"] < 0.005
    assert report["within_tolerance"] is True
    assert report["scientific_validation"] is False
    assert report["model"] == "two_body_keplerian"
    assert "efeméride" in " ".join(report["limitations"])

    orbit = KeplerianOrbit(1.0, 0.1)
    assert orbit.period_days == pytest.approx(365.2568983840418)
    assert orbit.perihelion_au == pytest.approx(0.9)
    assert orbit.aphelion_au == pytest.approx(1.1)


def test_c5_cli_persistent_report(tmp_path, capsys):
    assert main(["status"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["framework_version"] == FRAMEWORK_VERSION
    assert status["maturity"]["level"] == "engineering_alpha"
    assert status["maturity"]["production_ready"] is False
    assert status["maturity"]["scientific_validation"] is False

    output = tmp_path / "verification.json"
    assert main(["verify", "--output", str(output)]) == 0
    printed = json.loads(capsys.readouterr().out)
    written = json.loads(output.read_text(encoding="utf-8"))
    assert printed == written
    assert written["status"] == "local_engineering_validated"
    assert written["external_validation"] is False
    assert written["scientific_validation"] is False
    assert set(written["domains"]) == {"geospatial", "astronomy", "planetary"}
    assert all(d["passed"] for d in written["domains"].values())

    commands = [
        ["geotiff", str(artifact_path("nasa_modis_nile_2024_08_01"))],
        ["fits", str(artifact_path("hst_wfpc2_u5780205r"))],
        ["sbdb", str(artifact_path("jpl_sbdb_1_ceres_orbit_48"))],
    ]
    for command in commands:
        assert main(command) == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["external_validation"] is False
        if command[0] == "sbdb":
            assert payload["provenance_verified"] is False


def test_c6_validation_and_offline(tmp_path, capsys):
    with pytest.raises(ValueError):
        KeplerianOrbit(0.0, 0.1)
    with pytest.raises(ValueError):
        KeplerianOrbit(1.0, 1.0)
    with pytest.raises(ValueError, match="válidos"):
        masked_raster_summary(np.array([0, 0]), 0)
    with pytest.raises(ValueError, match="longitude"):
        transform_point(200.0, 0.0)
    with pytest.raises(FileNotFoundError):
        artifact_path("nao-existe")
    with pytest.raises(ValueError):
        validate_sbdb_consistency({"object": {}, "orbit": {"elements": []}})

    ceres = load_json_artifact(
        artifact_path("jpl_sbdb_1_ceres_orbit_48"),
        artifact_record("jpl_sbdb_1_ceres_orbit_48")["sha256"],
    )
    for field in ("per", "n"):
        malformed = json.loads(json.dumps(ceres))
        for element in malformed["orbit"]["elements"]:
            if element["name"] == field:
                element["value"] = "0"
        with pytest.raises(ValueError, match=field):
            validate_sbdb_consistency(malformed)

    invalid_cli = deepcopy(ceres)
    for element in invalid_cli["orbit"]["elements"]:
        if element["name"] == "per":
            element["value"] = "1"
    invalid_path = tmp_path / "ceres-invalid-period.json"
    invalid_path.write_text(json.dumps(invalid_cli), encoding="utf-8")
    assert main(["sbdb", str(invalid_path)]) == 1
    assert json.loads(capsys.readouterr().out)["within_tolerance"] is False

    with pytest.raises(TypeError):
        MATURITY["level"] = "production_ready"

    from pyproj.network import is_network_enabled
    assert is_network_enabled() is False

    bad_root = tmp_path / "dominio-falho"
    import shutil
    shutil.copytree(DATA_ROOT, bad_root)
    bad_manifest = json.loads((bad_root / "manifest.json").read_text(encoding="utf-8"))
    bad_manifest["artifacts"][0]["expected"] = {}
    (bad_root / "manifest.json").write_text(json.dumps(bad_manifest), encoding="utf-8")
    failed = validate_reference_datasets(root=bad_root)
    assert failed["status"] == "failed"
    assert failed["all_passed"] is False
    assert failed["domains"]["geospatial"]["passed"] is False
    assert failed["domains"]["astronomy"]["passed"] is True
    assert failed["domains"]["planetary"]["passed"] is True

    with patch.dict("sys.modules", {"marceloclaro.science.geospatial": None}):
        assert main(["geotiff", str(artifact_path("nasa_modis_nile_2024_08_01"))]) == 2
    lazy_error = json.loads(capsys.readouterr().out)
    assert lazy_error["status"] == "error"

    error_output = tmp_path / "integrity-error.json"
    missing_root = tmp_path / "sem-manifesto"
    assert main([
        "verify", "--root", str(missing_root), "--output", str(error_output)
    ]) == 2
    integrity_error = json.loads(error_output.read_text(encoding="utf-8"))
    assert integrity_error["status"] == "error"
    assert "Manifesto ausente" in integrity_error["error"]

    import rasterio
    from rasterio.transform import from_origin
    nan_path = tmp_path / "nodata-nan.tif"
    with rasterio.open(
        nan_path, "w", driver="GTiff", width=1, height=1, count=1,
        dtype="float32", nodata=float("nan"), crs="EPSG:4326",
        transform=from_origin(30, 30, 1, 1),
    ) as dataset:
        dataset.write(np.array([[1.0]], dtype="float32"), 1)
    nan_result = inspect_geotiff(nan_path)
    assert nan_result["nodata"] == "nan"
    json.dumps(nan_result, allow_nan=False)

    with patch.object(socket, "socket", side_effect=AssertionError("rede proibida")), \
         patch.object(socket, "create_connection", side_effect=AssertionError("rede proibida")), \
         patch.object(urllib.request, "urlopen", side_effect=AssertionError("rede proibida")):
        result = validate_reference_datasets()
    assert result["status"] == "local_engineering_validated"
    assert result["network_access"] == "not_used"


def test_c7_documentation_and_honest_maturity():
    documentation = Path("docs/SCIENCE_FRAMEWORK.md").read_text(encoding="utf-8")
    provenance = (DATA_ROOT / "PROVENANCE.md").read_text(encoding="utf-8")
    requirements = Path("requirements-science-framework.txt").read_text(encoding="utf-8")
    assert "python -m marceloclaro.science.cli verify" in documentation
    assert "external_validation" in documentation
    assert "scientific_validation" in documentation
    for word in ("SPICE", "PDS4", "incerteza", "revisão externa"):
        assert word in documentation
    for word in ("NASA", "JPL", "HST", "MODIS", "SHA-256", "não são domínio público"):
        assert word in provenance
    for package in ("rasterio==1.5.2", "astropy==8.0.3", "numpy==2.5.5", "pyproj==3.8.0"):
        assert package in requirements
    assert MATURITY["level"] == "engineering_alpha"
    assert MATURITY["production_ready"] is False
    assert MATURITY["scientific_validation"] is False

    from marceloclaro.geospatial_processing import build_geospatial_plan
    plan = build_geospatial_plan("COG raster com CRS", {"spec_id": "test"})
    assert plan["family"] == "raster"
    assert plan["stages"][0]["gate"] == "spec_revisada"

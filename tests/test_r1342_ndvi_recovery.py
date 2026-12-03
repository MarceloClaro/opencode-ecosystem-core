"""R1342: série NDVI MODIS/CHIRPS e recuperação pós-seca em Crateús-CE."""
from __future__ import annotations

import csv
import gzip
import hashlib
import importlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PKG_DIR = ROOT / "projects"
OUT = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
MODULE = "agentic_geospatial_adaptation.ndvi_pipeline"


def pipeline():
    """Importa o módulo sem transformar ausência em erro de coleta."""
    if str(PKG_DIR) not in sys.path:
        sys.path.insert(0, str(PKG_DIR))
    try:
        sys.modules.pop(MODULE, None)
        return importlib.import_module(MODULE)
    except Exception:
        return None


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _canonical(data) -> str:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2)


def _small_bounds():
    return {
        "lat_min": -5.2,
        "lat_max": -5.1,
        "lon_min": -40.7,
        "lon_max": -40.6,
        "center_lat": -5.15,
        "center_lon": -40.65,
        "half_km": 5.0,
    }


def _write_chirps(path: Path, value: float, nodata: tuple[int, int] | None = None):
    path.parent.mkdir(parents=True, exist_ok=True)
    array = np.full((12, 12), float(value), dtype=np.float32)
    if nodata is not None:
        array[nodata] = -9999.0
    assert cv2.imwrite(str(path), array)


def _write_modis_raw(directory: Path, year: int, ndvi_raw: int):
    directory.mkdir(parents=True, exist_ok=True)
    modis_date = f"A{year}0177"
    calendar_date = f"{year}-06-26"
    for band, value in (
        ("250m_16_days_NDVI", ndvi_raw),
        ("250m_16_days_pixel_reliability", 0),
    ):
        payload = {
            "cellsize": 231.656358264,
            "nrows": 2,
            "ncols": 2,
            "band": band,
            "scale": "0.0001" if "NDVI" in band else "1",
            "latitude": -5.1667,
            "longitude": -40.6667,
            "header": "https://modis.ornl.gov/rst/api/v1/MOD13Q1/subset",
            "subset": [
                {
                    "modis_date": modis_date,
                    "calendar_date": calendar_date,
                    "band": band,
                    "tile": "h13v09",
                    "data": [value, value, value, value],
                }
            ],
        }
        target = directory / f"{modis_date}_{band}.json.gz"
        target.write_bytes(gzip.compress(_canonical(payload).encode("utf-8"), mtime=0))


def _report_config(tmp_path: Path, source_audit: dict) -> dict:
    chirps_dir = tmp_path / "chirps"
    modis_dir = tmp_path / "modis"
    for year in range(1991, 2026):
        if year < 1991 or year > 2020:
            value = 1200.0
        elif year <= 2000:
            value = 500.0
        else:
            value = 1000.0
        if year == 2006:
            value = 400.0
        if year == 2007:
            value = 900.0
        _write_chirps(chirps_dir / f"chirps-v3.0.{year}.tif", value, nodata=(0, 0))
    for year in range(2006, 2026):
        _write_modis_raw(modis_dir, year, 5000 if year != 2006 else 4000)
    return {
        "output_dir": str(tmp_path / "outputs"),
        "chirps_dir": str(chirps_dir),
        "modis_dir": str(modis_dir),
        "bounds": _small_bounds(),
        "tiepoint": [-40.7, -5.1],
        "scale": 0.01,
        "nodata": -9999.0,
        "baseline_start": 1991,
        "baseline_end": 2020,
        "analysis_end": 2025,
        "quantile": 0.20,
        "source_audit": source_audit,
    }


def test_window_bounds_cover_40_km_around_crateus():
    m = pipeline()
    assert m is not None
    bounds = m.window_bounds(-5.1667, -40.6667, 20.0)
    assert bounds is not None
    assert -5.35 < bounds["lat_min"] < -5.34
    assert -4.99 < bounds["lat_max"] < -4.98
    assert -40.85 < bounds["lon_min"] < -40.84
    assert -40.49 < bounds["lon_max"] < -40.48
    assert bounds["center_lat"] == -5.1667
    assert bounds["center_lon"] == -40.6667
    assert bounds["half_km"] == 20.0


def test_chirps_pixel_window_uses_tiepoint_and_scale():
    m = pipeline()
    assert m is not None
    result = m.chirps_pixel_window(_small_bounds(), tiepoint=(-40.7, -5.1), scale=0.01)
    assert result is not None
    assert result["row_start"] == 0
    assert result["row_end"] == 10
    assert result["col_start"] == 0
    assert result["col_end"] == 10


def test_chirps_window_mean_ignores_nodata(tmp_path):
    m = pipeline()
    assert m is not None
    path = tmp_path / "chirps.tif"
    array = np.full((12, 12), 1000.0, dtype=np.float32)
    array[1, 1] = -9999.0
    assert cv2.imwrite(str(path), array)
    result = m.load_chirps_tif(
        path,
        _small_bounds(),
        tiepoint=(-40.7, -5.1),
        scale=0.01,
        nodata=-9999.0,
    )
    assert result is not None
    assert result["ok"] is True
    expected = array[0:11, 0:11]
    assert abs(float(result["mean_mm"]) - float(expected[expected != -9999.0].mean())) < 1e-4
    assert result["valid_pixels"] == 120
    assert result["shape"] == [11, 11]


def test_baseline_p20_threshold_is_deterministic():
    m = pipeline()
    assert m is not None
    rainfall = {1991 + index: float(100 * (index + 1)) for index in range(10)}
    first = m.baseline_p20_threshold(rainfall, start_year=1991, end_year=2000)
    second = m.baseline_p20_threshold(rainfall, start_year=1991, end_year=2000)
    assert first is not None
    assert first == second
    assert abs(first - float(np.percentile(list(rainfall.values()), 20, method="linear"))) < 1e-9


def test_parse_modis_dates_filters_analysis_years():
    m = pipeline()
    assert m is not None
    payload = {
        "dates": [
            {"modis_date": "A2005353", "calendar_date": "2005-12-19"},
            {"modis_date": "A2006001", "calendar_date": "2006-01-01"},
            {"modis_date": "A2006017", "calendar_date": "2006-01-17"},
            {"modis_date": "A2025001", "calendar_date": "2025-01-01"},
            {"modis_date": "A2026001", "calendar_date": "2026-01-01"},
        ]
    }
    result = m.parse_modis_dates(payload, start_year=2006, end_year=2025)
    assert result is not None
    assert [item["modis_date"] for item in result] == [
        "A2006001",
        "A2006017",
        "A2025001",
    ]


def test_date_batches_respect_ten_date_limit():
    m = pipeline()
    assert m is not None
    items = [{"modis_date": f"A2006{index:04d}"} for index in range(23)]
    batches = m.date_batches(items, size=10)
    assert batches is not None
    assert [len(batch) for batch in batches] == [10, 10, 3]
    assert batches[0][0] == items[0]
    assert batches[-1][-1] == items[-1]


def test_decode_modis_subset_uses_declared_scale():
    m = pipeline()
    assert m is not None
    payload = {
        "nrows": 2,
        "ncols": 2,
        "cellsize": 231.656358264,
        "scale": "0.0001",
        "band": "250m_16_days_NDVI",
        "subset": [
            {
                "modis_date": "A2006177",
                "calendar_date": "2006-06-26",
                "band": "250m_16_days_NDVI",
                "tile": "h13v09",
                "data": [3000, 4000, 5000, 6000],
            }
        ],
    }
    result = m.decode_modis_subset(payload)
    assert result is not None
    assert result["ok"] is True
    assert result["array"].shape == (2, 2)
    assert abs(float(result["array"][0, 0]) - 0.3) < 1e-9
    assert abs(float(result["array"][1, 1]) - 0.6) < 1e-9
    assert result["calendar_date"] == "2006-06-26"


def test_reliability_mask_removes_cloudy_and_fill_pixels():
    m = pipeline()
    assert m is not None
    ndvi = np.array([[0.5, 0.7], [-0.3, 0.9]], dtype=np.float64)
    reliability = np.array([[0, 1], [0, 3]], dtype=np.int64)
    masked = m.reliability_mask(ndvi, reliability)
    assert masked is not None
    assert masked.shape == (2, 2)
    assert np.isnan(masked[1, 0])
    assert np.isnan(masked[1, 1])
    assert abs(float(masked[0, 0]) - 0.5) < 1e-9
    assert abs(float(masked[0, 1]) - 0.7) < 1e-9


def test_annual_metric_is_max_of_valid_date_medians():
    m = pipeline()
    assert m is not None
    records = [
        {"year": 2006, "calendar_date": "2006-01-01", "ndvi_median": 0.45, "valid_pixels": 100},
        {"year": 2006, "calendar_date": "2006-06-26", "ndvi_median": 0.61, "valid_pixels": 120},
        {"year": 2007, "calendar_date": "2007-06-26", "ndvi_median": 0.58, "valid_pixels": 110},
    ]
    result = m.annual_metric(records)
    assert result is not None
    assert abs(result[2006]["ndvi_max"] - 0.61) < 1e-9
    assert result[2006]["valid_dates"] == 2
    assert abs(result[2007]["ndvi_max"] - 0.58) < 1e-9


def test_recovery_flags_follow_p20_and_next_year():
    m = pipeline()
    assert m is not None
    annual = {
        2006: {"ndvi_max": 0.50},
        2007: {"ndvi_max": 0.60},
        2008: {"ndvi_max": 0.70},
        2009: {"ndvi_max": 0.65},
        2010: {"ndvi_max": 0.55},
    }
    rainfall = {2006: 400.0, 2007: 600.0, 2008: 450.0, 2009: 700.0, 2010: 300.0}
    rows = m.recovery_rows(annual, rainfall, threshold=500.0)
    assert rows is not None
    by_year = {row["year"]: row for row in rows}
    assert by_year[2006]["drought_year"] is True
    assert by_year[2006]["recovery_observed"] is True
    assert by_year[2008]["drought_year"] is True
    assert by_year[2008]["recovery_observed"] is False
    assert by_year[2010]["drought_year"] is True
    assert by_year[2010]["recovery_observed"] is None
    assert by_year[2007]["drought_year"] is False


def test_render_svg_has_series_markers_attribution_and_limits():
    m = pipeline()
    assert m is not None
    annual = {
        2006: {"ndvi_max": 0.50},
        2007: {"ndvi_max": 0.60},
    }
    rows = [
        {"year": 2006, "drought_year": True, "ndvi_max": 0.50, "recovery_observed": True},
        {"year": 2007, "drought_year": False, "ndvi_max": 0.60, "recovery_observed": None},
    ]
    svg = m.render_svg(annual, rows, 500.0, _small_bounds())
    assert svg is not None
    assert "<svg" in svg and "</svg>" in svg
    assert "Crateús" in svg
    assert "NDVI" in svg and "CHIRPS" in svg and "MODIS" in svg
    assert "Ujaval Gandhi" in svg and "Spatial Thoughts" in svg and "CC BY 4.0" in svg
    assert "sem validação externa" in svg
    assert "Não estabelece causa" in svg
    assert "<polyline" in svg


def test_build_report_is_deterministic_and_hashes_outputs(tmp_path):
    m = pipeline()
    assert m is not None
    audit = {
        "spec_id": "SPEC-935-R1342",
        "authorization": "download autorizado pelo usuário nesta sessão",
        "attribution": ["Ujaval Gandhi", "Spatial Thoughts", "CC BY 4.0"],
        "chirps": [
            {"path": "chirps/chirps-v3.0.1991.tif", "sha256": "0" * 64},
        ],
        "modis": [
            {
                "path": "modis/A20060177_250m_16_days_NDVI.json.gz",
                "sha256": "1" * 64,
            }
        ],
    }
    config = _report_config(tmp_path, audit)
    first = m.build_report(config)
    assert first is not None
    assert first["ok"] is True
    second = m.build_report(config)
    assert second is not None
    assert first["manifest_sha256"] == second["manifest_sha256"]
    output = Path(config["output_dir"])
    for name in (
        "ndvi_annual.csv",
        "drought_recovery.csv",
        "ndvi_series.npy",
        "ndvi_crateus.svg",
        "analysis_summary.json",
        "source_audit.json",
        "ndvi_manifest.json",
        "README.md",
    ):
        assert (output / name).is_file(), name
    manifest = json.loads((output / "ndvi_manifest.json").read_text(encoding="utf-8"))
    assert _sha(output / "ndvi_annual.csv") == manifest["outputs"]["ndvi_annual.csv"]
    assert _sha(output / "README.md") == manifest["outputs"]["README.md"]
    with (output / "ndvi_annual.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 20
    assert rows[0]["year"] == "2006"
    readme = (output / "README.md").read_text(encoding="utf-8")
    assert "Ujaval Gandhi" in readme and "CC BY 4.0" in readme
    assert "sem alegação causal" in readme


def test_real_downloaded_sources_have_auditable_provenance():
    m = pipeline()
    assert m is not None
    result = m.read_source_audit(OUT / "source_audit.json")
    assert result is not None
    assert result["ok"] is True
    audit = result["audit"]
    assert len(audit["chirps"]) == 35
    assert len(audit["modis_batches"]) >= 80
    assert len(audit["modis"]) >= 400
    assert "Ujaval Gandhi" in audit["attribution"]
    assert "CC BY 4.0" in audit["attribution"]
    assert audit["authorization"] == "download autorizado pelo usuário nesta sessão"
    for record in audit["chirps"] + audit["modis"]:
        path = OUT / record["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]

"""R1344: mapas NDVI cartográficos dos pares seco→seguinte em Crateús-CE."""
from __future__ import annotations

import base64
import gzip
import hashlib
import importlib
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PKG_DIR = ROOT / "projects"
OUT = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
MODULE = "agentic_geospatial_adaptation.ndvi_maps"
RADIUS = 6371007.181


def maps():
    """Importa o módulo sem transformar ausência em erro de coleta."""
    if str(PKG_DIR) not in sys.path:
        sys.path.insert(0, str(PKG_DIR))
    try:
        sys.modules.pop(MODULE, None)
        return importlib.import_module(MODULE)
    except Exception:
        return None


def _canonical(data) -> str:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2)


def _bounds():
    return {
        "lat_min": -5.2,
        "lat_max": -5.1,
        "lon_min": -40.7,
        "lon_max": -40.6,
        "center_lat": -5.15,
        "center_lon": -40.65,
        "half_km": 20.0,
    }


def _write_modis(directory: Path, year: int, ndvi_value: float, reliability: int, month_day: str = "0177"):
    directory.mkdir(parents=True, exist_ok=True)
    modis_date = f"A{year}{month_day}"
    calendar_date = f"{year}-06-26"
    for band, value, scale in (
        ("250m_16_days_NDVI", int(round(ndvi_value / 0.0001)), "0.0001"),
        ("250m_16_days_pixel_reliability", reliability, "Not Available"),
    ):
        payload = {
            "xllcorner": "-4522163.80",
            "yllcorner": "-593271.97",
            "cellsize": 231.656358264,
            "nrows": 2,
            "ncols": 2,
            "band": band,
            "scale": scale,
            "latitude": -5.1667,
            "longitude": -40.6667,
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


def test_sinusoidal_to_wgs84_maps_center_within_pixel():
    m = maps()
    assert m is not None
    lat, lon = m.sinusoidal_to_wgs84(0.0, 0.0)
    assert abs(lat) < 1e-9 and abs(lon) < 1e-9
    real = OUT / "modis" / "A2010001_250m_16_days_NDVI.json.gz"
    assert real.is_file()
    payload = json.loads(gzip.decompress(real.read_bytes()).decode("utf-8"))
    x = float(payload["xllcorner"]) + int(payload["ncols"]) / 2.0 * float(payload["cellsize"])
    y = float(payload["yllcorner"]) + int(payload["nrows"]) / 2.0 * float(payload["cellsize"])
    lat, lon = m.sinusoidal_to_wgs84(x, y, radius=RADIUS)
    assert abs(lat - float(payload["latitude"])) < 0.002
    assert abs(lon - float(payload["longitude"])) < 0.002


def test_regular_wgs84_grid_and_world_file_are_consistent():
    m = maps()
    assert m is not None
    grid = m.grid_definition(_bounds(), resolution_deg=0.01)
    assert grid["rows"] == 10 and grid["cols"] == 10
    assert abs(grid["lat_centers"][0] - (-5.105)) < 1e-9
    assert abs(grid["lon_centers"][0] - (-40.695)) < 1e-9
    lines = m.world_file_lines(grid)
    assert len(lines) == 6
    assert abs(float(lines[0]) - 0.01) < 1e-12
    assert abs(float(lines[3]) + 0.01) < 1e-12
    assert abs(float(lines[4]) - (-40.695)) < 1e-9
    assert abs(float(lines[5]) - (-5.105)) < 1e-9


def test_ndvi_classes_are_deterministic_and_cover_range():
    m = maps()
    assert m is not None
    table = m.CLASS_TABLE
    assert len(table) == 7
    expected = [0, 1, 1, 2, 3, 4, 5, 5, 6, 6]
    values = [-0.1, 0.0, 0.199999, 0.2, 0.4, 0.6, 0.8, 1.0, float("nan"), 1.1]
    for value, index in zip(values, expected):
        result = m.ndvi_class(value)
        assert result is not None
        assert result["index"] == index
        assert result["color"] == table[index]["color"]
    assert m.ndvi_class(0.5) == m.ndvi_class(0.5)


def test_annual_max_composite_masks_invalid_reliability(tmp_path):
    m = maps()
    assert m is not None
    _write_modis(tmp_path, 2010, 0.3, 0, month_day="0001")
    _write_modis(tmp_path, 2010, 0.9, 3, month_day="0017")
    result = m.annual_max_composite(tmp_path, 2010)
    assert result is not None
    assert result["ok"] is True
    assert result["valid_dates"] == 1
    assert result["array"].shape == (2, 2)
    assert np.allclose(result["array"], 0.3)
    assert result["geo"]["cellsize"] == 231.656358264


def test_render_png_uses_class_colors_and_nodata():
    m = maps()
    assert m is not None
    values = np.array([[0.1, 0.5], [np.nan, 0.9]], dtype=np.float64)
    raw = m.render_png(values)
    assert isinstance(raw, (bytes, bytearray)) and len(raw) > 100
    image = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
    assert image is not None and image.shape[:2] == (2, 2)
    for row, col, index in ((0, 0, 1), (0, 1, 3), (1, 0, 6), (1, 1, 5)):
        color = m.CLASS_TABLE[index]["color"].lstrip("#")
        expected_bgr = np.array([int(color[4:6], 16), int(color[2:4], 16), int(color[0:2], 16)], dtype=np.uint8)
        assert np.array_equal(image[row, col], expected_bgr)


def test_render_svg_has_title_legend_north_scale_grid_attribution_limits():
    m = maps()
    assert m is not None
    values = np.full((4, 4), 0.5, dtype=np.float64)
    grid = m.grid_definition(_bounds(), resolution_deg=0.01)
    png = m.render_png(values)
    svg = m.render_svg(
        png,
        year=2010,
        next_year=2011,
        grid=grid,
        valid_dates=23,
        rainfall_mm=518.728534,
    )
    assert isinstance(svg, str) and "<svg" in svg and "</svg>" in svg
    for token in (
        "Crateús",
        "NDVI",
        "2010",
        "2011",
        "MOD13Q1",
        "Legenda",
        "Norte",
        "Escala",
        "SIRGAS2000/WGS84",
        "Vegetação densa",
        "Sem dados",
        "Ujaval Gandhi",
        "Spatial Thoughts",
        "CC BY 4.0",
        "sem validação externa",
        "Não estabelece causa",
        "data:image/png;base64," + base64.b64encode(png).decode("ascii")[:40],
    ):
        assert token in svg, token
    for entry in m.CLASS_TABLE:
        assert entry["label"] in svg


def test_build_maps_writes_six_year_pairs_with_hashes(tmp_path):
    m = maps()
    assert m is not None
    modis_dir = tmp_path / "modis"
    for year in (2010, 2011, 2012, 2013, 2014):
        _write_modis(modis_dir, year, 0.3 + (year - 2010) * 0.1, 0)
    audit = {
        "spec_id": "SPEC-935-R1342",
        "attribution": ["Ujaval Gandhi", "Spatial Thoughts", "CC BY 4.0"],
        "authorization": "download autorizado pelo usuário nesta sessão",
        "chirps": [],
        "modis_batches": [],
        "modis": [
            {
                "path": "modis/A20100001_250m_16_days_NDVI.json.gz",
                "url": "https://modis.ornl.gov/rst/api/v1/MOD13Q1/subset",
                "sha256": "0" * 64,
            }
        ],
    }
    config = {
        "output_dir": str(tmp_path / "maps-out"),
        "modis_dir": str(modis_dir),
        "source_audit": audit,
        "bounds": _bounds(),
        "resolution_deg": 0.01,
    }
    result = m.build_maps(config)
    assert result is not None and result["ok"] is True
    output = Path(config["output_dir"])
    slugs = [slot["slug"] for slot in m.MAP_SLOTS]
    assert len(slugs) == 6
    for slug in slugs:
        for suffix in ("png", "svg", "tif", "tfw"):
            assert (output / f"ndvi_{slug}.{suffix}").is_file(), (slug, suffix)
    for name in ("maps_summary.json", "maps_manifest.json", "README.md"):
        assert (output / name).is_file(), name
    manifest = json.loads((output / "maps_manifest.json").read_text(encoding="utf-8"))
    for name, digest in manifest["outputs"].items():
        assert hashlib.sha256((output / name).read_bytes()).hexdigest() == digest
    assert manifest["years"] == [2010, 2011, 2012, 2013, 2014]
    assert manifest["slots"] == slugs
    assert manifest["externally_validated"] is False
    assert "limiares adotados" in manifest["class_note"]
    dry_2013 = (output / "ndvi_2013_seco.svg").read_text(encoding="utf-8")
    following_2013 = (output / "ndvi_2013_seguinte.svg").read_text(encoding="utf-8")
    assert "Ano seco 2013" in dry_2013
    assert "Ano seguinte ao seco de 2012" in following_2013
    world = (output / "ndvi_2010_seco.tfw").read_text(encoding="utf-8").splitlines()
    assert len(world) == 6 and float(world[0]) == 0.01 and float(world[3]) == -0.01
    readme = (output / "README.md").read_text(encoding="utf-8")
    assert "Ujaval Gandhi" in readme and "CC BY 4.0" in readme
    assert "não contém geotag embutido" in readme
    second = m.build_maps(config)
    assert second["manifest_sha256"] == result["manifest_sha256"]


def test_build_maps_uses_only_downloaded_modis_and_is_reproducible(tmp_path):
    m = maps()
    assert m is not None
    real_dir = OUT / "modis"
    assert real_dir.is_dir()
    audit = json.loads((OUT / "source_audit.json").read_text(encoding="utf-8"))
    config = {
        "output_dir": str(tmp_path / "real-maps"),
        "modis_dir": str(real_dir),
        "source_audit": audit,
        "bounds": {
            "lat_min": -5.346,
            "lat_max": -4.987,
            "lon_min": -40.847,
            "lon_max": -40.486,
            "center_lat": -5.1667,
            "center_lon": -40.6667,
            "half_km": 20.0,
        },
        "resolution_deg": 0.002,
    }
    first = m.build_maps(config)
    assert first is not None and first["ok"] is True
    summary = json.loads((Path(config["output_dir"]) / "maps_summary.json").read_text(encoding="utf-8"))
    assert summary["years"] == [2010, 2011, 2012, 2013, 2014]
    assert all(int(item["valid_dates"]) > 0 for item in summary["per_year"])
    second = m.build_maps(config)
    assert second["manifest_sha256"] == first["manifest_sha256"]


def test_real_modis_sources_have_auditable_provenance():
    m = maps()
    assert m is not None
    audit_path = OUT / "source_audit.json"
    assert audit_path.is_file()
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    assert len(audit["modis_batches"]) >= 80
    assert len(audit["modis"]) >= 400
    assert "Ujaval Gandhi" in audit["attribution"]
    for record in audit["modis"]:
        path = OUT / record["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"]

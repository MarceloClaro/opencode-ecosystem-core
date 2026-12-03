"""R1336: mapa topográfico a partir de DEM Terrarium real e auditável."""
import hashlib
import importlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PKG_DIR = ROOT / "projects"
TOPO = ROOT / "projects" / "agentic-geospatial-adaptation" / "topographic"
MODULE = "agentic_geospatial_adaptation.topographic_map"


def topographic_map():
    """Importa o módulo do projeto sem depender de variáveis de ambiente."""
    if str(PKG_DIR) not in sys.path:
        sys.path.insert(0, str(PKG_DIR))
    sys.modules.pop(MODULE, None)
    return importlib.import_module(MODULE)


def _write_tile(path, size=256, bgr=(68, 219, 137), border_bgr=(0, 0, 0)):
    path.parent.mkdir(parents=True, exist_ok=True)
    image = np.zeros((size, size, 3), dtype=np.uint8)
    image[:] = bgr
    if size == 260:
        image[:2, :] = border_bgr
        image[-2:, :] = border_bgr
        image[:, :2] = border_bgr
        image[:, -2:] = border_bgr
    assert cv2.imwrite(str(path), image)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _expected(tiles, zoom=13, x0=3058, y0=4627, nx=2, ny=2):
    return {
        "zoom": zoom,
        "x0": x0,
        "y0": y0,
        "count_x": nx,
        "count_y": ny,
        "sha256": {
            f"{zoom}/{x0 + i}/{y0 + j}.png": _sha(
                tiles / f"{zoom}/{x0 + i}/{y0 + j}.png"
            )
            for i in range(nx)
            for j in range(ny)
        },
        "imagery_sources": ["srtm/S23W046.tif"],
    }


def _synthetic_tiles(tmp_path, size=260):
    tiles = tmp_path / "tiles"
    for i in range(2):
        for j in range(2):
            _write_tile(tiles / f"13/{3058 + i}/{4627 + j}.png", size=size)
    return tiles, _expected(tiles)


def test_tile_indices_follow_web_mercator_inverse():
    tm = topographic_map()
    result = tm.tile_xy(-22.73, -45.59, 13)
    assert result is not None
    assert result == (3058, 4627)
    assert tm.tile_xy(-22.73, -45.59, 12) == (1529, 2313)


def test_tile_bounds_are_meters_and_degrees():
    tm = topographic_map()
    result = tm.tile_bounds(13, 3058, 4627, 2, 2)
    assert result is not None
    assert result["epsg"] == "EPSG:3857"
    west, south, east, north = result["bbox_3857"]
    assert west < east and south < north
    assert -5077900 < west < -5077800
    assert -5068200 < east < -5068000
    assert -2607500 < south < -2607400
    assert -2597700 < north < -2597600
    lon_w, lat_s, lon_e, lat_n = result["bbox_4326"]
    assert -45.616 < lon_w < -45.615
    assert -22.797 < lat_s < -22.796
    assert -45.528 < lon_e < -45.527
    assert -22.716 < lat_n < -22.715
    assert 19 < result["pixel_size_m"] < 20


def test_terrarium_decode_matches_documented_channels():
    tm = topographic_map()
    rgb = np.array(
        [[[137, 219, 68], [85, 8, 0]], [[162, 198, 0], [137, 219, 68]]],
        dtype=np.uint8,
    )
    result = tm.decode_terrarium(rgb)
    assert result is not None
    assert result.shape == (2, 2)
    assert abs(float(result[0, 0]) - 2523.265625) < 1e-4
    assert abs(float(result[0, 1]) + 11000.0) < 1e-4
    assert abs(float(result[1, 0]) - 8902.0) < 1e-4


def test_load_dem_fails_closed_on_missing_hash_or_source(tmp_path):
    tm = topographic_map()
    tiles, expected = _synthetic_tiles(tmp_path, size=256)
    expected["sha256"]["13/3058/4627.png"] = "0" * 64
    result = tm.load_dem(tiles, expected)
    assert result is not None
    assert result["ok"] is False
    assert any("sha" in item.lower() for item in result["errors"])

    expected = _expected(tiles)
    expected["imagery_sources"] = ["etopo1/ETOPO1_Bed_g.tif"]
    result = tm.load_dem(tiles, expected)
    assert result is not None
    assert result["ok"] is False
    assert any("source" in item.lower() for item in result["errors"])

    (tiles / "13/3059/4628.png").unlink()
    result = tm.load_dem(tiles, expected)
    assert result is not None
    assert result["ok"] is False
    assert any("missing" in item.lower() for item in result["errors"])


def test_load_dem_mosaics_tiles_and_crops_buffer(tmp_path):
    tm = topographic_map()
    tiles, expected = _synthetic_tiles(tmp_path, size=260)
    result = tm.load_dem(tiles, expected)
    assert result is not None
    assert result["ok"] is True
    grid = result["grid"]
    assert grid.shape == (512, 512)
    assert abs(float(grid[0, 0]) - 2523.265625) < 1e-4
    assert abs(float(grid[-1, -1]) - 2523.265625) < 1e-4
    assert result["tile_size"] == 256


def test_marching_squares_is_deterministic_on_saddle():
    tm = topographic_map()
    saddle_high_center = np.array([[0.0, 3.0], [3.0, 0.5]])
    first = tm.contour_segments(saddle_high_center, 1.0)
    assert first is not None
    assert len(first) == 2
    assert first == tm.contour_segments(saddle_high_center, 1.0)

    saddle_low_center = np.array([[0.0, 1.2], [1.2, 0.0]])
    second = tm.contour_segments(saddle_low_center, 1.0)
    assert second is not None
    assert len(second) == 2
    assert second != first


def test_geojson_lines_are_in_area_and_carry_attribution():
    tm = topographic_map()
    bounds = tm.tile_bounds(13, 3058, 4627, 2, 2)
    assert bounds is not None
    audit = {
        "attribution": ["SRTM data courtesy of the U.S. Geological Survey."],
        "citation": [
            "Terrain Tiles was accessed on 2026-11-28 from "
            "https://registry.opendata.aws/terrain-tiles."
        ],
    }
    result = tm.contours_to_geojson(
        [(1000.0, [((0.0, 0.0), (256.0, 256.0))])], bounds, audit
    )
    assert result is not None
    assert result["type"] == "FeatureCollection"
    feature = result["features"][0]
    assert feature["geometry"]["type"] == "LineString"
    assert feature["properties"]["level_m"] == 1000.0
    for lon, lat in feature["geometry"]["coordinates"]:
        assert -45.616 < lon < -45.527
        assert -22.797 < lat < -22.715
    assert "SRTM data courtesy" in json.dumps(result["metadata"])


def test_svg_has_contours_legend_scale_and_attribution():
    tm = topographic_map()
    bounds = tm.tile_bounds(13, 3058, 4627, 2, 2)
    assert bounds is not None
    audit = {
        "attribution": ["SRTM data courtesy of the U.S. Geological Survey."],
        "citation": [
            "Terrain Tiles was accessed on 2026-11-28 from "
            "https://registry.opendata.aws/terrain-tiles."
        ],
    }
    svg = tm.render_svg(
        bounds,
        [(1000.0, [((0.0, 0.0), (256.0, 256.0))])],
        audit,
        pixel_size_m=bounds["pixel_size_m"],
    )
    assert svg is not None
    assert "<svg" in svg and "</svg>" in svg
    assert "<path" in svg
    assert "Curvas de nível" in svg
    assert "Escala" in svg and "km" in svg
    assert "SRTM data courtesy of the U.S. Geological Survey." in svg
    assert "Terrain Tiles was accessed on" in svg


def test_build_map_is_deterministic_and_hashes_outputs(tmp_path):
    tm = topographic_map()
    tiles, expected = _synthetic_tiles(tmp_path)
    output = tmp_path / "output"
    audit = {
        "attribution": ["SRTM data courtesy of the U.S. Geological Survey."],
        "citation": [
            "Terrain Tiles was accessed on 2026-11-28 from "
            "https://registry.opendata.aws/terrain-tiles."
        ],
        "imagery_sources": ["srtm/S23W046.tif"],
    }
    config = {
        "tiles_dir": str(tiles),
        "output_dir": str(output),
        "zoom": 13,
        "x0": 3058,
        "y0": 4627,
        "count_x": 2,
        "count_y": 2,
        "expected": expected,
        "levels": [2520.0, 2523.0],
        "audit": audit,
    }
    first = tm.build_topographic_map(config)
    assert first is not None
    assert first["ok"] is True
    second = tm.build_topographic_map(config)
    assert second is not None
    assert first["manifest_sha256"] == second["manifest_sha256"]
    assert (output / "contours.geojson").is_file()
    assert (output / "map.svg").is_file()
    assert (output / "source_audit.json").is_file()
    assert (output / "map_manifest.json").is_file()
    manifest = json.loads((output / "map_manifest.json").read_text(encoding="utf-8"))
    assert _sha(output / "contours.geojson") == manifest["outputs"]["contours.geojson"]


def test_real_downloaded_tiles_have_auditable_provenance():
    tm = topographic_map()
    result = tm.read_source_audit(TOPO / "source_audit.json")
    assert result is not None
    assert result["ok"] is True
    audit = result["audit"]
    assert all(
        tile["imagery_sources"] == ["srtm/S23W046.tif"] for tile in audit["tiles"]
    )
    assert "SRTM data courtesy of the U.S. Geological Survey." in audit["attribution"]
    assert "Terrain Tiles was accessed on" in " ".join(audit["citation"])
    assert len(audit["tiles"]) == 4
    for tile in audit["tiles"]:
        path = TOPO / "tiles" / tile["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == tile["sha256"]

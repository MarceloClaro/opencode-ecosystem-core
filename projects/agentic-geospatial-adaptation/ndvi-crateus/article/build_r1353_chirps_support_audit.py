"""R1353: auditoria do suporte espacial CHIRPS com os rasters locais.

O script preserva a série legada de 9 x 9 células e calcula, em paralelo,
uma média de precipitação ponderada pela área de interseção entre células
CHIRPS e o retângulo geográfico usado para a janela MODIS. Não baixa dados,
não altera recibos anteriores e não faz inferência causal.

Leitura dos GeoTIFFs: libtiff do sistema via ctypes e NumPy já instalado no
ambiente do projeto; nenhuma dependência geoespacial adicional é instalada.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import gzip
import hashlib
import json
import math
import re
import struct
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import numpy as np

ARTICLE = Path(__file__).resolve().parent
DATA = ARTICLE.parent
CHIRPS = DATA / "chirps"
MODIS = DATA / "modis"
SUMMARY = DATA / "analysis_summary.json"
OUTPUT = ARTICLE / "chirps_support_audit_r1353.json"

LEGACY_ROWS = range(799, 808)
LEGACY_COLS = range(1583, 1592)
BASELINE_YEARS = tuple(range(1991, 2021))
ANALYSIS_YEARS = tuple(range(2006, 2026))
AREA_BOUNDS = {"west": -40.8471, "east": -40.4863, "south": -5.3464, "north": -4.9870}
NOMINAL_PIXEL_SIZE_DEGREES = 0.05
EARTH_RADIUS_KM = 6371.0088
MODIS_SINUSOIDAL_RADIUS_M = 6371007.181


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _decode_tiff_value(
    data: bytes, endian: str, value_type: int, count: int, value_field: bytes, entry_offset: int
) -> Any:
    sizes = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 11: 4, 12: 8}
    if value_type not in sizes:
        return None
    size = sizes[value_type] * count
    offset = struct.unpack(endian + "I", value_field)[0] if size > 4 else entry_offset + 8
    raw = data[offset : offset + size]
    if len(raw) != size:
        raise ValueError("valor TIFF truncado")
    if value_type == 1:
        return list(raw)
    if value_type == 2:
        return raw.rstrip(b"\0").decode("ascii", errors="replace")
    if value_type == 3:
        return list(struct.unpack(endian + f"{count}H", raw))
    if value_type == 4:
        return list(struct.unpack(endian + f"{count}I", raw))
    if value_type == 5:
        return [
            [numerator, denominator]
            for numerator, denominator in struct.iter_unpack(endian + "II", raw)
        ]
    if value_type == 11:
        return list(struct.unpack(endian + f"{count}f", raw))
    if value_type == 12:
        return list(struct.unpack(endian + f"{count}d", raw))
    return None


def read_geotiff_tags(path: Path) -> dict[int, Any]:
    """Lê tags TIFF clássicas necessárias para auditar dimensões e georreferência."""
    data = path.read_bytes()
    if len(data) < 8 or data[:2] not in (b"II", b"MM"):
        raise ValueError(f"cabeçalho TIFF inválido: {path.name}")
    endian = "<" if data[:2] == b"II" else ">"
    magic = struct.unpack(endian + "H", data[2:4])[0]
    if magic != 42:
        raise ValueError(f"formato TIFF não clássico não suportado: {path.name}")
    ifd_offset = struct.unpack(endian + "I", data[4:8])[0]
    entry_count = struct.unpack(endian + "H", data[ifd_offset : ifd_offset + 2])[0]
    tags: dict[int, Any] = {}
    for index in range(entry_count):
        entry_offset = ifd_offset + 2 + index * 12
        entry = data[entry_offset : entry_offset + 12]
        if len(entry) != 12:
            raise ValueError(f"entrada IFD truncada: {path.name}")
        tag, value_type, count = struct.unpack(endian + "HHI", entry[:8])
        if tag in (256, 257, 258, 339, 33550, 33922, 34735, 42113):
            tags[tag] = _decode_tiff_value(
                data, endian, value_type, count, entry[8:12], entry_offset
            )
    return tags


def _epsg_from_geokeys(values: list[int] | None) -> int | None:
    if not values or len(values) < 4:
        return None
    key_count = values[3]
    for index in range(key_count):
        offset = 4 + 4 * index
        key_id, location, count, value = values[offset : offset + 4]
        if key_id == 2048 and location == 0 and count == 1:
            return value
    return None


def _configure_libtiff() -> Any:
    library_name = ctypes.util.find_library("tiff")
    if not library_name:
        raise RuntimeError("libtiff não está disponível no sistema")
    library = ctypes.CDLL(library_name)
    library.TIFFOpen.argtypes = [ctypes.c_char_p, ctypes.c_char_p]
    library.TIFFOpen.restype = ctypes.c_void_p
    library.TIFFReadScanline.argtypes = [
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_uint16,
    ]
    library.TIFFReadScanline.restype = ctypes.c_int
    library.TIFFClose.argtypes = [ctypes.c_void_p]
    # Tags GeoTIFF auxiliares não registrados no libtiff local geram avisos,
    # mas seus valores são lidos e conferidos acima no IFD do arquivo original.
    if hasattr(library, "TIFFSetWarningHandler"):
        library.TIFFSetWarningHandler.argtypes = [ctypes.c_void_p]
        library.TIFFSetWarningHandler.restype = ctypes.c_void_p
        library.TIFFSetWarningHandler(None)
    return library


def _read_window_values(library: Any, path: Path, rows: range, cols: range) -> dict[tuple[int, int], float]:
    handle = library.TIFFOpen(str(path).encode(), b"r")
    if not handle:
        raise RuntimeError(f"libtiff não abriu {path}")
    values: dict[tuple[int, int], float] = {}
    try:
        for row in sorted(set(rows)):
            scanline = (ctypes.c_float * 1720)()
            result = library.TIFFReadScanline(handle, ctypes.byref(scanline), row, 0)
            if result != 1:
                raise RuntimeError(f"falha ao ler linha {row} de {path.name}")
            for col in cols:
                values[(row, col)] = float(scanline[col])
    finally:
        library.TIFFClose(handle)
    return values


def _cell_intersection_weights(
    rows: range,
    cols: range,
    tiepoint_x: float,
    tiepoint_y: float,
    pixel_x: float,
    pixel_y: float,
) -> dict[tuple[int, int], float]:
    """Área esférica de interseção em km²; não usa pesos iguais por célula."""
    weights: dict[tuple[int, int], float] = {}
    for row in rows:
        cell_north = tiepoint_y - row * pixel_y
        cell_south = cell_north - pixel_y
        north = min(cell_north, AREA_BOUNDS["north"])
        south = max(cell_south, AREA_BOUNDS["south"])
        if south >= north:
            continue
        for col in cols:
            cell_west = tiepoint_x + col * pixel_x
            cell_east = cell_west + pixel_x
            west = max(cell_west, AREA_BOUNDS["west"])
            east = min(cell_east, AREA_BOUNDS["east"])
            if west >= east:
                continue
            area_km2 = (
                EARTH_RADIUS_KM**2
                * math.radians(east - west)
                * (
                    math.sin(math.radians(north))
                    - math.sin(math.radians(south))
                )
            )
            weights[(row, col)] = area_km2
    return weights


def _linear_quantile(values: list[float], q: float) -> float:
    return float(np.quantile(np.asarray(values, dtype=np.float64), q, method="linear"))


def _modis_geometry_audit() -> dict[str, Any]:
    """Audita uma amostra pareada de metadados MODIS local por ano e banda."""
    all_files = sorted(MODIS.glob("A*.json.gz"))
    if len(all_files) != 920:
        raise RuntimeError(f"esperados 920 arquivos MODIS locais; encontrados {len(all_files)}")
    by_year_band: dict[tuple[int, str], Path] = {}
    for path in all_files:
        match = re.match(r"A(\d{4})\d{3}_.*_(NDVI|pixel_reliability)\.json\.gz$", path.name)
        if not match:
            continue
        year, band = int(match.group(1)), match.group(2)
        if 2006 <= year <= 2025:
            by_year_band.setdefault((year, band), path)
    selected = [by_year_band[key] for key in sorted(by_year_band)]
    if len(selected) != 40:
        raise RuntimeError(f"esperados 40 metadados MODIS representativos; encontrados {len(selected)}")

    geometries: set[tuple[Any, ...]] = set()
    sample_payload: dict[str, Any] | None = None
    sample_path: Path | None = None
    for path in selected:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            payload = json.load(stream)
        geometry = (
            int(payload["ncols"]),
            int(payload["nrows"]),
            float(payload["cellsize"]),
            float(payload["xllcorner"]),
            float(payload["yllcorner"]),
            float(payload["latitude"]),
            float(payload["longitude"]),
        )
        geometries.add(geometry)
        if sample_payload is None:
            sample_payload, sample_path = payload, path
    if len(geometries) != 1 or sample_payload is None or sample_path is None:
        raise RuntimeError(f"metadados MODIS variam entre amostras: {len(geometries)} geometrias")

    params = parse_qs(urlparse(str(sample_payload.get("header", ""))).query)
    half_vertical = float(params.get("kmAboveBelow", [0])[0])
    half_horizontal = float(params.get("kmLeftRight", [0])[0])
    ncols, nrows, cellsize = int(sample_payload["ncols"]), int(sample_payload["nrows"]), float(sample_payload["cellsize"])
    xllcorner, yllcorner = float(sample_payload["xllcorner"]), float(sample_payload["yllcorner"])
    projected_width_km = ncols * cellsize / 1000.0
    projected_height_km = nrows * cellsize / 1000.0
    requested_width_km = 2.0 * half_horizontal
    requested_height_km = 2.0 * half_vertical

    def inverse_sinusoidal(x: float, y: float) -> tuple[float, float]:
        latitude_rad = y / MODIS_SINUSOIDAL_RADIUS_M
        longitude_rad = x / (MODIS_SINUSOIDAL_RADIUS_M * math.cos(latitude_rad))
        return math.degrees(longitude_rad), math.degrees(latitude_rad)

    x_left, x_right = xllcorner, xllcorner + ncols * cellsize
    y_bottom, y_top = yllcorner, yllcorner + nrows * cellsize
    corners = {
        "southwest": inverse_sinusoidal(x_left, y_bottom),
        "southeast": inverse_sinusoidal(x_right, y_bottom),
        "northwest": inverse_sinusoidal(x_left, y_top),
        "northeast": inverse_sinusoidal(x_right, y_top),
    }
    corners_inside_declared_bounds = all(
        AREA_BOUNDS["west"] <= lon <= AREA_BOUNDS["east"]
        and AREA_BOUNDS["south"] <= lat <= AREA_BOUNDS["north"]
        for lon, lat in corners.values()
    )
    requested_equals_returned = (
        math.isclose(requested_width_km, projected_width_km, abs_tol=1e-6)
        and math.isclose(requested_height_km, projected_height_km, abs_tol=1e-6)
    )
    return {
        "sample_file": sample_path.name,
        "sample_file_sha256": sha256_file(sample_path),
        "representative_metadata_files_checked": len(selected),
        "representative_metadata_files_sha256": {
            path.name: sha256_file(path) for path in selected
        },
        "unique_geometries_in_sample": len(geometries),
        "ncols": ncols,
        "nrows": nrows,
        "cellsize_m": cellsize,
        "xllcorner_sinusoidal_m": xllcorner,
        "yllcorner_sinusoidal_m": yllcorner,
        "requested_half_width_km": half_horizontal,
        "requested_half_height_km": half_vertical,
        "requested_width_km": requested_width_km,
        "requested_height_km": requested_height_km,
        "projected_width_km": projected_width_km,
        "projected_height_km": projected_height_km,
        "requested_minus_returned_width_km": requested_width_km - projected_width_km,
        "requested_minus_returned_height_km": requested_height_km - projected_height_km,
        "geographic_corners_from_local_sinusoidal_metadata": {
            name: {"longitude": lon, "latitude": lat} for name, (lon, lat) in corners.items()
        },
        "all_projected_grid_corners_inside_declared_geographic_bounds": corners_inside_declared_bounds,
        "declared_geographic_bounds_are_exact_pixel_footprint": False,
        "same_extent": requested_equals_returned,
        "interpretation": (
            "A solicitação é nominal. O retângulo geográfico usado em R1353 é uma representação "
            "declarada da área e contém os quatro cantos transformados do subset amostrado, "
            "mas não é a pegada projetada exata dos pixels MODIS."
        ),
    }


def build_audit() -> dict[str, Any]:
    files = sorted(CHIRPS.glob("chirps-v3.0.*.tif"))
    if len(files) != 35:
        raise RuntimeError(f"esperados 35 rasters CHIRPS locais; encontrados {len(files)}")
    years = [int(re.search(r"\.(\d{4})\.tif$", path.name).group(1)) for path in files]
    if years != list(range(1991, 2026)):
        raise RuntimeError(f"sequência CHIRPS local incompleta: {years}")

    first_tags = read_geotiff_tags(files[0])
    if first_tags.get(256, [None])[0] != 1720 or first_tags.get(257, [None])[0] != 1900:
        raise RuntimeError(f"dimensões GeoTIFF inesperadas: {files[0].name}")
    pixel_scale = first_tags.get(33550)
    tiepoints = first_tags.get(33922)
    if not pixel_scale or len(pixel_scale) < 2 or not tiepoints or len(tiepoints) < 6:
        raise RuntimeError("tags ModelPixelScale/ModelTiepoint ausentes no GeoTIFF")
    raw_pixel_x, raw_pixel_y = float(pixel_scale[0]), float(pixel_scale[1])
    tiepoint_x, tiepoint_y = float(tiepoints[3]), float(tiepoints[4])
    # Os metadados guardam 0,05 como float32 representado em double. A grade
    # nominal publicada é 0,05°; arredondar a centésimos evita fingir precisão
    # espacial submilimétrica inexistente nos próprios dados.
    pixel_x = round(raw_pixel_x, 2)
    pixel_y = round(raw_pixel_y, 2)
    if pixel_x != NOMINAL_PIXEL_SIZE_DEGREES or pixel_y != NOMINAL_PIXEL_SIZE_DEGREES:
        raise RuntimeError(f"passo nominal inesperado: {pixel_x}, {pixel_y}")
    epsg = _epsg_from_geokeys(first_tags.get(34735))
    if epsg != 4326:
        raise RuntimeError(f"EPSG geográfico esperado 4326; encontrado {epsg}")
    modis_subset = _modis_geometry_audit()

    library = _configure_libtiff()
    weights = _cell_intersection_weights(
        LEGACY_ROWS, LEGACY_COLS, tiepoint_x, tiepoint_y, pixel_x, pixel_y
    )
    if len(weights) != 64:
        raise RuntimeError(f"esperadas 64 interseções célula-área; encontradas {len(weights)}")

    legacy: dict[str, float] = {}
    weighted: dict[str, float] = {}
    legacy_valid_cells: dict[str, int] = {}
    weighted_valid_cells: dict[str, int] = {}
    for path, year in zip(files, years):
        tags = read_geotiff_tags(path)
        if tags.get(256) != first_tags.get(256) or tags.get(257) != first_tags.get(257):
            raise RuntimeError(f"dimensão divergente em {path.name}")
        if tags.get(33550) != first_tags.get(33550) or tags.get(33922) != first_tags.get(33922):
            raise RuntimeError(f"georreferência divergente em {path.name}")
        values = _read_window_values(library, path, LEGACY_ROWS, LEGACY_COLS)
        valid = {key: value for key, value in values.items() if math.isfinite(value)}
        legacy_vals = [valid[(r, c)] for r in LEGACY_ROWS for c in LEGACY_COLS if (r, c) in valid]
        if not legacy_vals:
            raise RuntimeError(f"janela legada sem valores válidos em {path.name}")
        legacy[str(year)] = float(np.mean(legacy_vals, dtype=np.float64))
        legacy_valid_cells[str(year)] = len(legacy_vals)

        weighted_items = [(valid[key], weight) for key, weight in weights.items() if key in valid]
        if not weighted_items:
            raise RuntimeError(f"interseção com área sem valores válidos em {path.name}")
        denominator = math.fsum(weight for _, weight in weighted_items)
        weighted[str(year)] = math.fsum(value * weight for value, weight in weighted_items) / denominator
        weighted_valid_cells[str(year)] = len(weighted_items)

    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    summary_values = {
        str(row["year"]): float(row["rainfall_mm"])
        for row in summary["annual_records"]
    }
    if set(summary_values) != {str(year) for year in ANALYSIS_YEARS}:
        raise RuntimeError("analysis_summary.json não contém exatamente 2006–2025")
    legacy_differences = {
        year: abs(legacy[year] - value) for year, value in summary_values.items()
    }
    if max(legacy_differences.values()) >= 1e-9:
        raise RuntimeError(
            "a reconstrução CHIRPS 9x9 não reproduziu analysis_summary.json: "
            f"max diff={max(legacy_differences.values())}"
        )

    legacy_baseline = [legacy[str(year)] for year in BASELINE_YEARS]
    weighted_baseline = [weighted[str(year)] for year in BASELINE_YEARS]
    p20_legacy = _linear_quantile(legacy_baseline, 0.20)
    p20_weighted = _linear_quantile(weighted_baseline, 0.20)
    dry_legacy = [year for year in ANALYSIS_YEARS if legacy[str(year)] < p20_legacy]
    dry_weighted = [year for year in ANALYSIS_YEARS if weighted[str(year)] < p20_weighted]

    nominal_left = tiepoint_x + min(LEGACY_COLS) * pixel_x
    nominal_right = tiepoint_x + (max(LEGACY_COLS) + 1) * pixel_x
    nominal_north = tiepoint_y - min(LEGACY_ROWS) * pixel_y
    nominal_south = tiepoint_y - (max(LEGACY_ROWS) + 1) * pixel_y
    return {
        "schema_version": "R1353.1",
        "spec_id": "SPEC-935-R1353",
        "created_at": date.today().isoformat(),
        "title": "Auditoria de suporte espacial da série CHIRPS em Crateús-CE",
        "source_files": [path.name for path in files],
        "source_files_sha256": {path.name: sha256_file(path) for path in files},
        "source_summary": "analysis_summary.json",
        "source_summary_sha256": sha256_file(SUMMARY),
        "grid": {
            "width": 1720,
            "height": 1900,
            "pixel_size_degrees": NOMINAL_PIXEL_SIZE_DEGREES,
            "pixel_scale_geotiff_raw": [raw_pixel_x, raw_pixel_y],
            "tiepoint_longitude": tiepoint_x,
            "tiepoint_latitude": tiepoint_y,
            "crs_epsg": epsg,
            "legacy_window_zero_based": {
                "row_start": min(LEGACY_ROWS),
                "row_stop_exclusive": max(LEGACY_ROWS) + 1,
                "col_start": min(LEGACY_COLS),
                "col_stop_exclusive": max(LEGACY_COLS) + 1,
            },
            "legacy_window_bounds": {
                "west": nominal_left,
                "east": nominal_right,
                "south": nominal_south,
                "north": nominal_north,
            },
        },
        "study_area": {"bounds": AREA_BOUNDS, "geometry": "retângulo geográfico de saída MODIS"},
        "modis_subset": modis_subset,
        "weighting_method": {
            "area_model": "spherical_lonlat_cell_intersection",
            "earth_radius_km": EARTH_RADIUS_KM,
            "formula": "R^2 * radians(delta_lon) * (sin(radians(lat_north)) - sin(radians(lat_south)))",
            "nominal_grid_step_used_degrees": NOMINAL_PIXEL_SIZE_DEGREES,
            "normalization": "mean = sum(pixel_precipitation * intersection_area) / sum(intersection_area)",
            "weights_recomputed_over_valid_cells_each_year": True,
            "assumption": "precipitação constante dentro de cada célula CHIRPS; sem reamostragem",
            "comparison_role": "sensibilidade; a série legada 9x9 permanece preservada",
        },
        "rainfall_9x9_mm": legacy,
        "rainfall_roi_weighted_mm": weighted,
        "legacy_valid_cells_by_year": legacy_valid_cells,
        "roi_intersected_valid_cells_by_year": weighted_valid_cells,
        "roi_intersected_cells": len(weights),
        "legacy_summary_reproduction_max_abs_error_mm": max(legacy_differences.values()),
        "legacy_summary_reproduction_abs_error_mm_by_year": legacy_differences,
        "baseline_years": list(BASELINE_YEARS),
        "analysis_years": list(ANALYSIS_YEARS),
        "quantile_method": "linear",
        "p20_9x9_mm": p20_legacy,
        "p20_roi_weighted_mm": p20_weighted,
        "p20_difference_mm": p20_weighted - p20_legacy,
        "dry_years_9x9": dry_legacy,
        "dry_years_roi_weighted": dry_weighted,
        "dry_years_match": dry_legacy == dry_weighted,
        "interpretation": (
            "Comparação descritiva de suporte espacial; não constitui validação externa, "
            "teste de hipótese ou evidência causal."
        ),
        "externally_validated": False,
        "causal_claim": False,
        "new_geospatial_downloads": False,
        "synthetic_rasters": False,
        "limitations": [
            "O retângulo de saída MODIS é usado como aproximação espacial da janela; não há geometria administrativa ou máscara de pixels adicional neste cálculo.",
            "A ponderação assume precipitação uniforme dentro de cada célula CHIRPS de 0,05°.",
            "A série CHIRPS permanece a mesma fonte e não recebe validação local por pluviômetros nesta análise.",
            "A manutenção dos mesmos anos secos sob os dois suportes não demonstra equivalência dos valores nem valida o limiar p20.",
        ],
    }


def main() -> None:
    payload = build_audit()
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("spec_id:", payload["spec_id"])
    print("rasters:", len(payload["source_files"]))
    print("intersected_cells:", payload["roi_intersected_cells"])
    print("p20_9x9_mm:", f"{payload['p20_9x9_mm']:.9f}")
    print("p20_roi_weighted_mm:", f"{payload['p20_roi_weighted_mm']:.9f}")
    print("dry_years_9x9:", payload["dry_years_9x9"])
    print("dry_years_roi_weighted:", payload["dry_years_roi_weighted"])
    print("legacy_max_abs_error_mm:", f"{payload['legacy_summary_reproduction_max_abs_error_mm']:.12g}")
    print("audit_sha256:", sha256_file(OUTPUT))


if __name__ == "__main__":
    main()

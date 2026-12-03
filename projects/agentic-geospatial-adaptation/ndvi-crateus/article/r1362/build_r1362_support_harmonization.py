"""R1362: CHIRPS ponderado pela pegada MODIS local em grade igual-área.

O script é aditivo e lê somente os GeoTIFFs CHIRPS e metadados MODIS já
presentes no projeto. Não instala dependências, não baixa dados e não altera
R1353/R1359. Cada célula CHIRPS é transformada para a projeção sinusoidal
esférica de igual área; suas bordas curvas são aproximadas por segmentos e
recortadas contra a caixa projetada da grade MODIS efetivamente retornada.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import date
from pathlib import Path
from typing import Any, Iterable

import numpy as np

ROOT = Path(__file__).resolve().parents[5]
DATA = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
ARTICLE = DATA / "article"
OUTDIR = ARTICLE / "r1362"
OUTPUT = OUTDIR / "support_harmonization_audit_r1362.json"
LEGACY_AUDIT = ARTICLE / "chirps_support_audit_r1353.json"
R1353_MANIFEST = ARTICLE / "article_manifest.json"
R1359_MANIFEST = ARTICLE / "r1359" / "article_manifest_r1359.json"
SUMMARY = DATA / "analysis_summary.json"
CHIRPS = DATA / "chirps"
MODIS = DATA / "modis"

sys.path.insert(0, str(ARTICLE))
import build_r1353_chirps_support_audit as legacy  # noqa: E402

BASELINE_YEARS = tuple(range(1991, 2021))
ANALYSIS_YEARS = tuple(range(2006, 2026))
EARTH_RADIUS_M = 6_371_007.181
DENSIFICATION_LEVELS = (8, 16, 32, 64)
AREA_TOLERANCE_RELATIVE = 1e-7
DIRECT_INTEGRATION_SAMPLES = (2048, 8192)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _project_lonlat(longitude: float, latitude: float) -> tuple[float, float]:
    """Esfera MODIS sinusoidal: x=R*lon*cos(lat), y=R*lat, ângulos em radianos."""
    phi = math.radians(latitude)
    lam = math.radians(longitude)
    return EARTH_RADIUS_M * lam * math.cos(phi), EARTH_RADIUS_M * phi


def _inverse_sinusoidal(x: float, y: float) -> tuple[float, float]:
    phi = y / EARTH_RADIUS_M
    if abs(math.cos(phi)) < 1e-12:
        raise ValueError("inversa sinusoidal singular nos polos")
    lam = x / (EARTH_RADIUS_M * math.cos(phi))
    return math.degrees(lam), math.degrees(phi)


def _polygon_area(polygon: Iterable[tuple[float, float]]) -> float:
    points = list(polygon)
    if len(points) < 3:
        return 0.0
    return abs(math.fsum(
        points[index][0] * points[(index + 1) % len(points)][1]
        - points[(index + 1) % len(points)][0] * points[index][1]
        for index in range(len(points))
    )) / 2.0


def _clip_half_plane(
    polygon: list[tuple[float, float]], axis: int, bound: float, keep_greater: bool
) -> list[tuple[float, float]]:
    if not polygon:
        return []

    def inside(point: tuple[float, float]) -> bool:
        return point[axis] >= bound if keep_greater else point[axis] <= bound

    output: list[tuple[float, float]] = []
    previous = polygon[-1]
    previous_inside = inside(previous)
    for current in polygon:
        current_inside = inside(current)
        if current_inside != previous_inside:
            delta = current[axis] - previous[axis]
            if delta != 0:
                fraction = (bound - previous[axis]) / delta
                other = 1 - axis
                intersection = [0.0, 0.0]
                intersection[axis] = bound
                intersection[other] = previous[other] + fraction * (current[other] - previous[other])
                output.append((intersection[0], intersection[1]))
        if current_inside:
            output.append(current)
        previous, previous_inside = current, current_inside
    return output


def _clip_to_rect(
    polygon: list[tuple[float, float]],
    rectangle: tuple[float, float, float, float],
) -> list[tuple[float, float]]:
    left, bottom, right, top = rectangle
    clipped = polygon
    for axis, bound, keep_greater in (
        (0, left, True), (0, right, False), (1, bottom, True), (1, top, False)
    ):
        clipped = _clip_half_plane(clipped, axis, bound, keep_greater)
        if not clipped:
            break
    return clipped


def _chirps_cell_polygon(
    west: float, east: float, south: float, north: float, segments: int
) -> list[tuple[float, float]]:
    if segments < 1:
        raise ValueError("segments deve ser >= 1")
    polygon = [_project_lonlat(west, north), _project_lonlat(east, north)]
    for index in range(1, segments + 1):
        latitude = north + (south - north) * index / segments
        polygon.append(_project_lonlat(east, latitude))
    polygon.append(_project_lonlat(west, south))
    for index in range(1, segments):
        latitude = south + (north - south) * index / segments
        polygon.append(_project_lonlat(west, latitude))
    return polygon


def _modis_footprint(modis_audit: dict[str, Any]) -> dict[str, Any]:
    ncols = int(modis_audit["ncols"])
    nrows = int(modis_audit["nrows"])
    cellsize = float(modis_audit["cellsize_m"])
    left = float(modis_audit["xllcorner_sinusoidal_m"])
    bottom = float(modis_audit["yllcorner_sinusoidal_m"])
    right = left + ncols * cellsize
    top = bottom + nrows * cellsize
    if (ncols, nrows) != (161, 161) or cellsize <= 0:
        raise ValueError("grade MODIS local divergente do suporte observado R1353")
    return {
        "geometry_source": "local_MODIS_sinusoidal_grid_metadata",
        "projection": "MODIS sinusoidal spherical equal-area; central meridian 0 degrees",
        "earth_radius_m": EARTH_RADIUS_M,
        "ncols": ncols,
        "nrows": nrows,
        "cellsize_m": cellsize,
        "xllcorner_m": left,
        "yllcorner_m": bottom,
        "xurcorner_m": right,
        "yurcorner_m": top,
        "projected_bounds_m": [left, bottom, right, top],
        "projected_width_km": (right - left) / 1000.0,
        "projected_height_km": (top - bottom) / 1000.0,
        "projected_area_km2": (right - left) * (top - bottom) / 1e6,
        "not_nominal_40km_rectangle": True,
        "nominal_request_km": [40.0, 40.0],
    }


def _candidate_window(
    footprint: dict[str, Any], tiepoint_x: float, tiepoint_y: float,
    pixel_x: float, pixel_y: float, width: int, height: int,
) -> tuple[range, range, dict[str, float]]:
    left, bottom, right, top = footprint["projected_bounds_m"]
    perimeter: list[tuple[float, float]] = []
    steps = 512
    for index in range(steps + 1):
        fraction = index / steps
        perimeter.extend((
            (left + fraction * (right - left), bottom),
            (left + fraction * (right - left), top),
            (left, bottom + fraction * (top - bottom)),
            (right, bottom + fraction * (top - bottom)),
        ))
    geographic = [_inverse_sinusoidal(x, y) for x, y in perimeter]
    bounds = {
        "west": min(point[0] for point in geographic),
        "east": max(point[0] for point in geographic),
        "south": min(point[1] for point in geographic),
        "north": max(point[1] for point in geographic),
    }
    row_start = max(0, math.floor((tiepoint_y - bounds["north"]) / pixel_y) - 1)
    row_stop = min(height, math.ceil((tiepoint_y - bounds["south"]) / pixel_y) + 1)
    col_start = max(0, math.floor((bounds["west"] - tiepoint_x) / pixel_x) - 1)
    col_stop = min(width, math.ceil((bounds["east"] - tiepoint_x) / pixel_x) + 1)
    if row_start >= row_stop or col_start >= col_stop:
        raise ValueError("pegada MODIS fora da grade CHIRPS local")
    return range(row_start, row_stop), range(col_start, col_stop), bounds


def _weights_for_segments(
    rows: range, cols: range, tiepoint_x: float, tiepoint_y: float,
    pixel_x: float, pixel_y: float, rectangle: tuple[float, float, float, float],
    segments: int,
) -> dict[tuple[int, int], float]:
    weights: dict[tuple[int, int], float] = {}
    for row in rows:
        north = tiepoint_y - row * pixel_y
        south = north - pixel_y
        for col in cols:
            west = tiepoint_x + col * pixel_x
            east = west + pixel_x
            polygon = _chirps_cell_polygon(west, east, south, north, segments)
            clipped = _clip_to_rect(polygon, rectangle)
            area = _polygon_area(clipped)
            if area > 1e-8:
                weights[(row, col)] = area
    return weights


def _weights_by_horizontal_integration(
    rows: range, cols: range, tiepoint_x: float, tiepoint_y: float,
    pixel_x: float, pixel_y: float,
    rectangle: tuple[float, float, float, float], samples: int,
) -> dict[tuple[int, int], float]:
    """Integra diretamente a largura de interseção de cada faixa horizontal.

    Em coordenadas sinusoidais, y=R*phi e os limites de latitude são faixas
    horizontais. Para uma célula CHIRPS [lambda_w,lambda_e] x [phi_s,phi_n],
    x_w/e(phi)=R*lambda_w/e*cos(phi); a largura truncada pelo retângulo MODIS
    é integrada por soma de ponto médio composta. É um caminho geométrico
    independente do recorte de polígonos densificados.
    """
    if samples < 1:
        raise ValueError("samples deve ser >= 1")
    left, bottom, right, top = rectangle
    phi_foot_south, phi_foot_north = bottom / EARTH_RADIUS_M, top / EARTH_RADIUS_M
    weights: dict[tuple[int, int], float] = {}
    for row in rows:
        lat_north = tiepoint_y - row * pixel_y
        lat_south = lat_north - pixel_y
        phi_south = max(math.radians(lat_south), phi_foot_south)
        phi_north = min(math.radians(lat_north), phi_foot_north)
        if phi_south >= phi_north:
            continue
        step = (phi_north - phi_south) / samples
        for col in cols:
            lon_west = math.radians(tiepoint_x + col * pixel_x)
            lon_east = math.radians(tiepoint_x + (col + 1) * pixel_x)
            widths = []
            for index in range(samples):
                phi = phi_south + (index + 0.5) * step
                x_west = EARTH_RADIUS_M * lon_west * math.cos(phi)
                x_east = EARTH_RADIUS_M * lon_east * math.cos(phi)
                widths.append(max(0.0, min(right, x_east) - max(left, x_west)))
            area = EARTH_RADIUS_M * step * math.fsum(widths)
            if area > 1e-8:
                weights[(row, col)] = area
    return weights


def _compute_weights(
    rows: range, cols: range, tiepoint_x: float, tiepoint_y: float,
    pixel_x: float, pixel_y: float, footprint: dict[str, Any],
) -> tuple[dict[tuple[int, int], float], dict[str, Any]]:
    rect = tuple(float(value) for value in footprint["projected_bounds_m"])
    maps = {
        segments: _weights_for_segments(
            rows, cols, tiepoint_x, tiepoint_y, pixel_x, pixel_y, rect, segments
        )
        for segments in DENSIFICATION_LEVELS
    }
    expected_area = float(footprint["projected_area_km2"]) * 1e6
    area_by_level = {
        str(segments): math.fsum(weights.values())
        for segments, weights in maps.items()
    }
    coarse, fine = maps[32], maps[64]
    all_keys = set(coarse) | set(fine)
    max_cell_change = max(
        (abs(coarse.get(key, 0.0) - fine.get(key, 0.0)) for key in all_keys),
        default=0.0,
    ) / expected_area
    total_change = abs(area_by_level["32"] - area_by_level["64"]) / expected_area
    area_error = abs(area_by_level["64"] - expected_area) / expected_area
    converged = max(max_cell_change, total_change, area_error) <= AREA_TOLERANCE_RELATIVE
    direct_maps = {
        samples: _weights_by_horizontal_integration(
            rows, cols, tiepoint_x, tiepoint_y, pixel_x, pixel_y, rect, samples
        )
        for samples in DIRECT_INTEGRATION_SAMPLES
    }
    direct_coarse = direct_maps[DIRECT_INTEGRATION_SAMPLES[0]]
    direct_fine = direct_maps[DIRECT_INTEGRATION_SAMPLES[-1]]
    direct_keys = set(direct_coarse) | set(direct_fine)
    poly_keys = set(fine) | set(direct_fine)
    direct_resolution_change = max(
        (abs(direct_coarse.get(key, 0.0) - direct_fine.get(key, 0.0)) for key in direct_keys),
        default=0.0,
    ) / expected_area
    polygon_crosscheck_error = max(
        (abs(fine.get(key, 0.0) - direct_fine.get(key, 0.0)) for key in poly_keys),
        default=0.0,
    ) / expected_area
    direct_area_error = abs(math.fsum(direct_fine.values()) - expected_area) / expected_area
    crosscheck_passed = max(
        direct_resolution_change, polygon_crosscheck_error, direct_area_error
    ) <= AREA_TOLERANCE_RELATIVE
    report = {
        "projection": "MODIS_sinusoidal_equal_area",
        "edge_model": "CHIRPS cell parallels straight in projected plane; meridians approximated by uniform latitude segments",
        "densification_segments_per_meridian_edge": list(DENSIFICATION_LEVELS),
        "total_intersection_area_m2_by_level": area_by_level,
        "max_cell_area_change_32_to_64_relative_to_footprint": max_cell_change,
        "total_area_change_32_to_64_relative_to_footprint": total_change,
        "area_conservation_relative_error": area_error,
        "area_tolerance_relative": AREA_TOLERANCE_RELATIVE,
        "densification_converged": converged,
        "independent_crosscheck": {
            "method": "direct_horizontal_slice_integration",
            "formula": "R * integral(max(0, min(x_MODIS_right, R*lambda_e*cos(phi)) - max(x_MODIS_left, R*lambda_w*cos(phi))) dphi)",
            "midpoint_samples_per_cell": list(DIRECT_INTEGRATION_SAMPLES),
            "total_intersection_area_m2_by_sample_count": {
                str(samples): math.fsum(mapping.values())
                for samples, mapping in direct_maps.items()
            },
            "max_cell_change_2048_to_8192_relative_to_footprint": direct_resolution_change,
            "max_cell_difference_relative_to_footprint": polygon_crosscheck_error,
            "area_conservation_relative_error": direct_area_error,
            "tolerance_relative": AREA_TOLERANCE_RELATIVE,
            "passed": crosscheck_passed,
        },
        "all_weights_nonnegative": all(value >= 0 for value in fine.values()),
        "intersection_cell_count": len(fine),
        "candidate_window": {
            "row_start": rows.start, "row_stop_exclusive": rows.stop,
            "col_start": cols.start, "col_stop_exclusive": cols.stop,
        },
    }
    if not converged or not crosscheck_passed:
        raise ValueError(f"interseção/área não convergiu: {report}")
    return fine, report


def _quantile_and_dry_years(series: dict[str, float]) -> tuple[float, list[int]]:
    threshold = float(np.quantile(
        np.asarray([series[str(year)] for year in BASELINE_YEARS], dtype=np.float64),
        0.20, method="linear",
    ))
    dry = [year for year in ANALYSIS_YEARS if series[str(year)] < threshold]
    return threshold, dry


def build_audit() -> dict[str, Any]:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    prechange = {
        "r1353_manifest_sha256": sha256_file(R1353_MANIFEST),
        "r1359_manifest_sha256": sha256_file(R1359_MANIFEST),
        "r1353_spatial_audit_sha256": sha256_file(LEGACY_AUDIT),
    }
    old = legacy.build_audit()
    r1353 = json.loads(LEGACY_AUDIT.read_text(encoding="utf-8"))
    if old["source_files_sha256"] != r1353["source_files_sha256"]:
        raise ValueError("hashes CHIRPS diferem da auditoria R1353 congelada")
    modis = old["modis_subset"]
    footprint = _modis_footprint(modis)

    first_path = CHIRPS / "chirps-v3.0.1991.tif"
    tags = legacy.read_geotiff_tags(first_path)
    scale = tags.get(33550)
    tiepoints = tags.get(33922)
    if not scale or not tiepoints:
        raise ValueError("GeoTIFF CHIRPS sem georreferência local")
    raw_pixel_x, raw_pixel_y = float(scale[0]), float(scale[1])
    pixel_x, pixel_y = round(raw_pixel_x, 2), round(raw_pixel_y, 2)
    if (pixel_x, pixel_y) != (0.05, 0.05):
        raise ValueError("resolução nominal CHIRPS local não é 0,05 grau")
    width, height = int(tags[256][0]), int(tags[257][0])
    tiepoint_x, tiepoint_y = float(tiepoints[3]), float(tiepoints[4])
    epsg = legacy._epsg_from_geokeys(tags.get(34735))
    if epsg != 4326:
        raise ValueError(f"CRS CHIRPS esperado EPSG:4326, obtido {epsg}")
    footprint_rect = tuple(float(value) for value in footprint["projected_bounds_m"])
    rows, cols, geographic_bounds = _candidate_window(
        footprint, tiepoint_x, tiepoint_y, pixel_x, pixel_y, width, height
    )
    area_bounds = r1353["study_area"]["bounds"]
    if not (
        area_bounds["west"] <= geographic_bounds["west"]
        and geographic_bounds["east"] <= area_bounds["east"]
        and area_bounds["south"] <= geographic_bounds["south"]
        and geographic_bounds["north"] <= area_bounds["north"]
    ):
        raise ValueError("envelope transformado excede bounds declarados; candidato incompleto")

    weights, weighting = _compute_weights(
        rows, cols, tiepoint_x, tiepoint_y, pixel_x, pixel_y,
        footprint, 
    )
    expected_area_m2 = footprint["projected_area_km2"] * 1e6
    library = legacy._configure_libtiff()
    files = sorted(CHIRPS.glob("chirps-v3.0.*.tif"))
    if len(files) != 35:
        raise ValueError(f"esperados 35 rasters CHIRPS, encontrados {len(files)}")
    years = [int(path.stem.split(".")[-1]) for path in files]
    if years != list(range(1991, 2026)):
        raise ValueError("sequência local CHIRPS incompleta")
    rainfall: dict[str, float] = {}
    valid_cells: dict[str, int] = {}
    valid_area: dict[str, float] = {}
    area_coverage: dict[str, float] = {}
    for path, year in zip(files, years):
        values = legacy._read_window_values(library, path, rows, cols)
        valid = {key: value for key, value in values.items() if math.isfinite(value)}
        weighted_items = [
            (valid[key], weights[key]) for key in weights if key in valid
        ]
        if not weighted_items:
            raise ValueError(f"nenhuma célula válida na pegada em {path.name}")
        area = math.fsum(weight for _, weight in weighted_items)
        if area <= 0 or area > expected_area_m2 * (1 + AREA_TOLERANCE_RELATIVE):
            raise ValueError(f"área válida inconsistente em {path.name}: {area}")
        rainfall[str(year)] = math.fsum(value * weight for value, weight in weighted_items) / area
        valid_cells[str(year)] = len(weighted_items)
        valid_area[str(year)] = area
        area_coverage[str(year)] = area / expected_area_m2

    p20, dry_years = _quantile_and_dry_years(rainfall)
    legacy_threshold = float(old["p20_9x9_mm"])
    rectangle_threshold = float(old["p20_roi_weighted_mm"])
    oldseries = old["rainfall_9x9_mm"]
    weightedseries = old["rainfall_roi_weighted_mm"]
    postchange = {
        "r1353_manifest_sha256": sha256_file(R1353_MANIFEST),
        "r1359_manifest_sha256": sha256_file(R1359_MANIFEST),
        "r1353_spatial_audit_sha256": sha256_file(LEGACY_AUDIT),
    }
    if prechange != postchange:
        raise RuntimeError("artefatos R1353/R1359 alterados durante o cálculo")

    return {
        "spec_id": "SPEC-935-R1362",
        "generated_at": date.today().isoformat(),
        "status": "completed_local_audit",
        "title": "Harmonização da série CHIRPS à pegada projetada MODIS efetivamente retornada",
        "modis_footprint": footprint | {"geographic_envelope_sampled": geographic_bounds},
        "chirps_grid": {
            "width": width, "height": height, "pixel_size_degrees": [pixel_x, pixel_y],
            "pixel_scale_geotiff_raw": [raw_pixel_x, raw_pixel_y],
            "tiepoint_longitude": tiepoint_x, "tiepoint_latitude": tiepoint_y,
            "crs_epsg": epsg, "geographic_envelope_source": "sampled inverse of actual projected MODIS grid bounds",
        },
        "weighting": weighting | {
            "assumption": "precipitação uniforme no interior de cada célula CHIRPS; integração de área na projeção sinusoidal equal-area",
            "area_normalization": "média = soma(valor_CHIRPS × área de interseção) / soma das áreas válidas",
            "valid_area_recomputed_each_year": True,
            "area_conservation_expected_m2": expected_area_m2,
            "valid_cell_counts_by_year": valid_cells,
            "valid_intersection_area_m2_by_year": valid_area,
            "valid_area_coverage_fraction_by_year": area_coverage,
        },
        "rainfall_harmonized_footprint_mm": rainfall,
        "p20": {
            "method": "linear",
            "quantile": 0.20,
            "baseline_years": list(BASELINE_YEARS),
            "analysis_years": list(ANALYSIS_YEARS),
            "threshold_mm": p20,
            "dry_years": dry_years,
            "rule": "annual CHIRPS area-weighted mean below linear p20 of 1991–2020",
        },
        "sensitivities": {
            "legacy_9x9": {
                "p20_mm": legacy_threshold,
                "dry_years": old["dry_years_9x9"],
                "annual_series_mm": oldseries,
            },
            "r1353_rectangle_weighted": {
                "p20_mm": rectangle_threshold,
                "dry_years": old["dry_years_roi_weighted"],
                "annual_series_mm": weightedseries,
            },
            "modis_exact_footprint": {
                "p20_mm": p20,
                "dry_years": dry_years,
                "annual_series_mm": rainfall,
            },
        },
        "legacy_reproduction": {
            "max_abs_error_mm": old["legacy_summary_reproduction_max_abs_error_mm"],
            "source_summary_sha256": sha256_file(SUMMARY),
        },
        "source_files_sha256": old["source_files_sha256"],
        "modis_metadata_sha256": modis["representative_metadata_files_sha256"],
        "source_audits": {
            "r1353_spatial_audit_sha256": prechange["r1353_spatial_audit_sha256"],
            "r1353_builder_sha256": sha256_file(ARTICLE / "build_r1353_chirps_support_audit.py"),
            "analysis_summary_sha256": sha256_file(SUMMARY),
        },
        "code_sha256": sha256_file(Path(__file__).resolve()),
        "prechange_hashes": prechange,
        "preservation": postchange,
        "r1353_artifacts_modified": False,
        "r1359_artifacts_modified": False,
        "interpretation": (
            "Análise descritiva local com suporte CHIRPS ponderado pela área da pegada MODIS projetada; "
            "a harmonização reduz a discrepância geométrica entre os suportes, mas não valida CHIRPS "
            "localmente, não demonstra equivalência com as sensibilidades anteriores e não identifica mecanismo causal."
        ),
        "externally_validated": False,
        "causal_claim": False,
        "new_geospatial_downloads": False,
        "synthetic_rasters": False,
        "limitations": [
            "A pegada é a extensão externa da matriz MODIS retornada; não equivale a limite municipal ou polígono administrativo de Crateús.",
            "A integração aproxima as curvas projetadas das bordas meridianas CHIRPS por segmentos uniformes em latitude; convergência é numérica, não validação geodésica independente.",
            "CHIRPS permanece uma estimativa por grade de 0,05°; assumir valor constante por célula não recupera variabilidade subpixel nem constitui validação com pluviômetros.",
            "P20 é um limiar descritivo da linha de base adotada; estabilidade ou mudança dos anos secos não constitui teste de hipótese nem causalidade.",
            "R1353 e R1359 permanecem inalterados; este JSON não foi incorporado ao PDF R1359.",
        ],
    }


def main() -> None:
    audit = build_audit()
    OUTPUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("spec_id:", audit["spec_id"])
    print("projected_area_km2:", f'{audit["modis_footprint"]["projected_area_km2"]:.9f}')
    print("intersected_cells:", audit["weighting"]["intersection_cell_count"])
    print("p20_footprint_mm:", f'{audit["p20"]["threshold_mm"]:.9f}')
    print("dry_years:", audit["p20"]["dry_years"])
    print("densification_converged:", audit["weighting"]["densification_converged"])
    print("audit_sha256:", sha256_file(OUTPUT))


if __name__ == "__main__":
    main()

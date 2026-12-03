"""Pipeline determinístico de mapa topográfico com DEM Terrarium real (R1336).

Limites: converte tiles públicos Terrarium em uma grade Web Mercator, gera
curvas de nível por marching squares e escreve GeoJSON/SVG com manifesto de
proveniência. Não é produto cartográfico validado, não serve para navegação e
não alega precisão comprovada, nota, Qualis, aceite ou validação externa.

Fonte: Terrain Tiles (Mapzen / AWS Open Data),
https://registry.opendata.aws/terrain-tiles/
Formato: https://github.com/tilezen/joerd/blob/master/docs/formats.md
Atribuição: https://github.com/tilezen/joerd/blob/master/docs/attribution.md
"""
from __future__ import annotations

import hashlib
import html
import json
import math
import urllib.request
from pathlib import Path
from typing import Any, Iterable

import cv2
import numpy as np

SPEC_ID = "SPEC-935-R1336"
EARTH_RADIUS_M = 6378137.0
BASE_URL = "https://elevation-tiles-prod.s3.amazonaws.com/terrarium"
REGISTRY = "https://registry.opendata.aws/terrain-tiles/"
FORMAT_DOC = "https://github.com/tilezen/joerd/blob/master/docs/formats.md"
ATTRIBUTION_DOC = (
    "https://github.com/tilezen/joerd/blob/master/docs/attribution.md"
)
SRTM_CREDIT = "SRTM data courtesy of the U.S. Geological Survey."
DEFAULT_CITATION = (
    "Terrain Tiles was accessed on 2026-11-28 from "
    "https://registry.opendata.aws/terrain-tiles."
)
COURSE_ATTRIBUTION = [
    "Ujaval Gandhi",
    "Spatial Thoughts",
    "CC BY 4.0",
    "Obra derivada, sem endosso.",
]
COARSE_SOURCES = {"etopo1", "gmted", "gmted2010"}


def _sha_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _canonical(data: Any) -> str:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2)


def _lat_from_mercator(y_m: float) -> float:
    return math.degrees(math.atan(math.sinh(y_m / EARTH_RADIUS_M)))


def _mercator_y(lat_deg: float) -> float:
    return EARTH_RADIUS_M * math.log(
        math.tan(math.pi / 4.0 + math.radians(lat_deg) / 2.0)
    )


def tile_xy(lat: float, lon: float, zoom: int) -> tuple[int, int]:
    """Índice do tile Web Mercator que contém o ponto (lat, lon) em graus."""
    z = int(zoom)
    if z < 0:
        raise ValueError("zoom negativo")
    count = 2 ** z
    x = math.floor((float(lon) + 180.0) / 360.0 * count)
    y = math.floor(
        (1.0 - math.asinh(math.tan(math.radians(float(lat)))) / math.pi)
        / 2.0
        * count
    )
    return (min(max(int(x), 0), count - 1), min(max(int(y), 0), count - 1))


def tile_bounds(
    zoom: int, x0: int, y0: int, count_x: int, count_y: int
) -> dict[str, Any]:
    """Extensão do mosaico em EPSG:3857 (metros) e EPSG:4326 (graus)."""
    z = int(zoom)
    nx, ny = int(count_x), int(count_y)
    if z < 0 or nx < 1 or ny < 1:
        raise ValueError("parâmetros de mosaico inválidos")
    count = 2 ** z
    half = math.pi * EARTH_RADIUS_M
    west_m = (int(x0) / count) * 2.0 * half - half
    east_m = ((int(x0) + nx) / count) * 2.0 * half - half
    north_m = half - (int(y0) / count) * 2.0 * half
    south_m = half - ((int(y0) + ny) / count) * 2.0 * half
    return {
        "epsg": "EPSG:3857",
        "bbox_3857": [west_m, south_m, east_m, north_m],
        "bbox_4326": [
            math.degrees(west_m / EARTH_RADIUS_M),
            _lat_from_mercator(south_m),
            math.degrees(east_m / EARTH_RADIUS_M),
            _lat_from_mercator(north_m),
        ],
        "pixel_size_m": (2.0 * half) / (count * 256),
        "zoom": z,
        "tile_origin": [int(x0), int(y0)],
        "tile_count": [nx, ny],
    }


def decode_terrarium(rgb: np.ndarray) -> np.ndarray:
    """Converte canais R,G,B em metros: (R*256 + G + B/256) - 32768."""
    array = np.asarray(rgb)
    if array.ndim != 3 or array.shape[-1] < 3:
        raise ValueError("array RGB inválido")
    red = array[..., 0].astype(np.float64)
    green = array[..., 1].astype(np.float64)
    blue = array[..., 2].astype(np.float64)
    return (red * 256.0 + green + blue / 256.0 - 32768.0).astype(np.float32)


def _tile_keys(zoom: int, x0: int, y0: int, nx: int, ny: int) -> list[str]:
    return [
        f"{zoom}/{x0 + col}/{y0 + row}"
        for row in range(ny)
        for col in range(nx)
    ]


def _source_errors(sources: Iterable[str], zoom: int) -> list[str]:
    erros: list[str] = []
    for source in sources:
        family = source.split("/", 1)[0].strip().lower()
        if int(zoom) >= 10 and family in COARSE_SOURCES:
            erros.append(
                f"source mismatch: {source} é batimetria/fonte grosseira, "
                f"não DEM terrestre no zoom {zoom}"
            )
    return erros


def load_dem(tiles_dir: Path | str, expected: dict[str, Any]) -> dict[str, Any]:
    """Monta a grade, falhando fechado em tile ausente, hash divergente ou fonte inconsistente."""
    root = Path(tiles_dir)
    errors: list[str] = []
    try:
        zoom = int(expected["zoom"])
        x0 = int(expected["x0"])
        y0 = int(expected["y0"])
        nx = int(expected["count_x"])
        ny = int(expected["count_y"])
        hashes = dict(expected["sha256"])
        declared = list(expected["imagery_sources"])
    except (KeyError, TypeError, ValueError) as exc:
        return {"ok": False, "errors": [f"expected inválido: {exc}"], "grid": None}

    errors.extend(_source_errors(declared, zoom))
    keys = _tile_keys(zoom, x0, y0, nx, ny)
    decoded: list[np.ndarray] = []
    tile_records: list[dict[str, Any]] = []
    tile_size = 256

    for key in keys:
        path = root / f"{key}.png"
        if not path.is_file():
            errors.append(f"missing tile: {key}")
            continue
        raw = path.read_bytes()
        digest = _sha_bytes(raw)
        if hashes.get(f"{key}.png") != digest:
            errors.append(f"sha256 mismatch: {key}")
            continue
        image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
        if image is None or image.ndim < 3:
            errors.append(f"invalid png: {key}")
            continue
        height, width = image.shape[:2]
        border = 2 if height in (260, 516) and width in (260, 516) else 0
        if border:
            image = image[border:-border, border:-border]
            height, width = image.shape[:2]
        if height != 256 or width != 256:
            errors.append(f"unexpected tile size: {key} ({width}x{height})")
            continue
        tile_size = int(width)
        sidecar = path.with_suffix(".json")
        if sidecar.is_file():
            try:
                meta = json.loads(sidecar.read_text(encoding="utf-8"))
                actual = list(meta.get("imagery_sources", []))
                if actual and actual != declared:
                    errors.append(f"source mismatch: {key} declara {actual}")
            except (OSError, ValueError, TypeError):
                errors.append(f"invalid source metadata: {key}")
        decoded.append(decode_terrarium(image[:, :, [2, 1, 0]]))
        tile_records.append({"path": f"{key}.png", "sha256": digest, "bytes": len(raw)})

    if errors or len(decoded) != len(keys):
        return {
            "ok": False,
            "errors": errors,
            "grid": None,
            "tiles": tile_records,
        }

    rows = [
        np.concatenate(decoded[row * nx : (row + 1) * nx], axis=1)
        for row in range(ny)
    ]
    grid = np.concatenate(rows, axis=0).astype(np.float32)
    return {
        "ok": True,
        "errors": [],
        "grid": grid,
        "shape": list(grid.shape),
        "tile_size": tile_size,
        "tiles": tile_records,
        "imagery_sources": declared,
    }


def contour_segments(grid: np.ndarray, level: float) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Marching squares determinístico, com decisão de sela pelo centro da célula."""
    data = np.asarray(grid, dtype=np.float64)
    if data.ndim != 2 or min(data.shape) < 2:
        return []
    height, width = data.shape
    rows, cols = np.mgrid[0 : height - 1, 0 : width - 1]
    tl = data[:-1, :-1]
    tr = data[:-1, 1:]
    br = data[1:, 1:]
    bl = data[1:, :-1]
    finite = np.isfinite(tl) & np.isfinite(tr) & np.isfinite(br) & np.isfinite(bl)
    value = float(level)

    def fraction(start: np.ndarray, end: np.ndarray) -> np.ndarray:
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (value - start) / (end - start)
        return np.where((t >= 0.0) & (t <= 1.0), t, np.nan)

    def crosses(start: np.ndarray, end: np.ndarray) -> np.ndarray:
        return ((start < value) & (end >= value)) | ((start >= value) & (end < value))

    masks = [
        crosses(tl, tr) & finite,
        crosses(tr, br) & finite,
        crosses(bl, br) & finite,
        crosses(tl, bl) & finite,
    ]
    fracs = [fraction(tl, tr), fraction(tr, br), fraction(bl, br), fraction(tl, bl)]
    points = [
        np.stack((cols + fracs[0], rows), axis=-1),
        np.stack((cols + 1.0, rows + fracs[1]), axis=-1),
        np.stack((cols + fracs[2], rows + 1.0), axis=-1),
        np.stack((cols, rows + fracs[3]), axis=-1),
    ]

    cell_h, cell_w = height - 1, width - 1
    slots = np.full((cell_h, cell_w, 4, 2), np.nan, dtype=np.float64)
    counts = np.zeros((cell_h, cell_w), dtype=np.int8)
    for slot, (mask, point) in enumerate(zip(masks, points)):
        flat = np.flatnonzero(mask.ravel())
        if flat.size == 0:
            continue
        cell_r, cell_c = np.divmod(flat, cell_w)
        available = counts[cell_r, cell_c]
        slots[cell_r, cell_c, available, :] = point.reshape(-1, 2)[mask.ravel()]
        counts[cell_r, cell_c] = available + 1

    segments: list[tuple[tuple[float, float], tuple[float, float]]] = []
    two = np.flatnonzero(counts == 2)
    for flat in two:
        cell_r, cell_c = divmod(int(flat), cell_w)
        quad = slots[cell_r, cell_c]
        valid = quad[~np.isnan(quad[:, 0]), :]
        segments.append(
            (
                (float(valid[0, 0]), float(valid[0, 1])),
                (float(valid[1, 0]), float(valid[1, 1])),
            )
        )

    center = (tl + tr + br + bl) / 4.0
    bits = (
        (tl >= value).astype(np.int8)
        + 2 * (tr >= value).astype(np.int8)
        + 4 * (br >= value).astype(np.int8)
        + 8 * (bl >= value).astype(np.int8)
    )
    for flat in np.flatnonzero(counts == 4):
        cell_r, cell_c = divmod(int(flat), cell_w)
        case = int(bits[cell_r, cell_c])
        high_center = bool(center[cell_r, cell_c] >= value)
        if case == 5:
            pairs = ((0, 1), (2, 3)) if high_center else ((0, 3), (1, 2))
        elif case == 10:
            pairs = ((0, 3), (1, 2)) if high_center else ((0, 1), (2, 3))
        else:
            pairs = ((0, 1), (2, 3))
        quad = slots[cell_r, cell_c]
        for first, second in pairs:
            segments.append(
                (
                    (float(quad[first, 0]), float(quad[first, 1])),
                    (float(quad[second, 0]), float(quad[second, 1])),
                )
            )
    return segments


def _pixel_to_lonlat(point: tuple[float, float], bounds: dict[str, Any], shape: tuple[int, int]) -> tuple[float, float]:
    west_m, south_m, east_m, north_m = bounds["bbox_3857"]
    pixel = float(bounds["pixel_size_m"])
    x_m = west_m + (point[0] + 0.5) * pixel
    y_m = north_m - (point[1] + 0.5) * pixel
    return (
        math.degrees(x_m / EARTH_RADIUS_M),
        _lat_from_mercator(min(max(y_m, -20037508.34), 20037508.34)),
    )


def contours_to_geojson(
    contours: list[tuple[float, list[tuple[tuple[float, float], tuple[float, float]]]]],
    bounds: dict[str, Any],
    audit: dict[str, Any],
) -> dict[str, Any]:
    """Curvas em WGS84 (EPSG:4326) com metadados de proveniência."""
    shape = tuple(bounds.get("grid_shape", [512, 512]))
    features: list[dict[str, Any]] = []
    for level, segments in contours:
        for start, end in segments:
            features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "level_m": float(level),
                        "dataset": "Terrain Tiles / Terrarium / SRTM",
                    },
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [
                            list(_pixel_to_lonlat(start, bounds, shape)),
                            list(_pixel_to_lonlat(end, bounds, shape)),
                        ],
                    },
                }
            )
    return {
        "type": "FeatureCollection",
        "metadata": {
            "spec_id": SPEC_ID,
            "crs": "EPSG:4326",
            "bbox_4326": bounds["bbox_4326"],
            "attribution": list(audit.get("attribution", [])),
            "citation": list(audit.get("citation", [])),
            "limitation": (
                "Curvas derivadas de DEM reamostrado; sem validação externa, "
                "sem precisão cartográfica comprovada, não usar para navegação."
            ),
            "source_material": COURSE_ATTRIBUTION,
        },
        "features": features,
    }


def render_svg(
    bounds: dict[str, Any],
    contours: list[tuple[float, list[tuple[tuple[float, float], tuple[float, float]]]]],
    audit: dict[str, Any],
    pixel_size_m: float,
) -> str:
    """Renderização esquemática das curvas, com legenda, escala e atribuição."""
    shape = tuple(bounds.get("grid_shape", [512, 512]))
    grid_w, grid_h = int(shape[1]), int(shape[0])
    plot_w, plot_h = 820.0, 820.0 * grid_h / grid_w
    scale = plot_w / grid_w
    left, top = 90.0, 96.0
    total_w, total_h = left + plot_w + 70.0, top + plot_h + 190.0
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w:.0f}" '
        f'height="{total_h:.0f}" viewBox="0 0 {total_w:.0f} {total_h:.0f}">',
        '<rect width="100%" height="100%" fill="#fbfaf6"/>',
        '<title>Mapa topográfico esquemático — Campos do Jordão/SP</title>',
        f'<text x="{left:.0f}" y="46" font-family="sans-serif" font-size="22" '
        'font-weight="bold">Mapa topográfico — Campos do Jordão/SP</text>',
        f'<rect x="{left:.0f}" y="{top:.0f}" width="{plot_w:.0f}" '
        f'height="{plot_h:.0f}" fill="#f4f1e8" stroke="#8a8577"/>',
    ]

    palette = ["#6c8c5a", "#829c62", "#a8ad6f", "#c2ad74", "#c69761", "#a97450", "#8c5b45"]
    for index, (level, segments) in enumerate(contours):
        color = palette[index % len(palette)]
        commands = []
        for start, end in segments:
            x1 = left + start[0] * scale
            y1 = top + start[1] * scale
            x2 = left + end[0] * scale
            y2 = top + end[1] * scale
            commands.append(
                f"M {x1:.2f} {y1:.2f} L {x2:.2f} {y2:.2f}"
            )
        if commands:
            parts.append(
                f'<path d="{" ".join(commands)}" fill="none" stroke="{color}" '
                'stroke-width="0.8" stroke-opacity="0.85"/>'
            )
            lx = left + plot_w + 12.0
            ly = top + 18.0 + index * 14.0
            parts.append(
                f'<line x1="{lx:.1f}" y1="{ly - 4:.1f}" x2="{lx + 18:.1f}" '
                f'y2="{ly - 4:.1f}" stroke="{color}" stroke-width="2"/>'
                f'<text x="{lx + 24:.1f}" y="{ly:.1f}" font-family="sans-serif" '
                f'font-size="11">{float(level):.0f} m</text>'
            )

    legend_x = left + plot_w + 30.0
    parts.append(
        f'<text x="{legend_x:.1f}" y="{top - 10:.1f}" font-family="sans-serif" '
        'font-size="12" font-weight="bold">Curvas de nível (m)</text>'
    )

    target_px = 180.0
    candidates = [100.0, 200.0, 500.0, 1000.0, 2000.0, 5000.0, 10000.0]
    bar_m = min(candidates, key=lambda value: abs(value - target_px * pixel_size_m))
    bar_px = bar_m / pixel_size_m
    bar_y = top + plot_h + 44.0
    parts.extend(
        [
            f'<text x="{left:.0f}" y="{bar_y - 12:.1f}" font-family="sans-serif" '
            'font-size="12" font-weight="bold">Escala (aprox.)</text>',
            f'<line x1="{left:.0f}" y1="{bar_y:.1f}" x2="{left + bar_px:.2f}" '
            f'y2="{bar_y:.1f}" stroke="#222" stroke-width="4"/>',
            f'<text x="{left + bar_px + 10:.2f}" y="{bar_y + 4:.1f}" '
            'font-family="sans-serif" font-size="12">'
            f'{bar_m / 1000:.0f} km</text>',
        ]
    )

    text_y = bar_y + 34.0
    for line in [
        "Renderização esquemática do Core; não validada para navegação.",
        *list(audit.get("attribution", [])),
        *list(audit.get("citation", [])),
        "Material didático de origem: Ujaval Gandhi; Spatial Thoughts; CC BY 4.0;",
        "obra derivada, sem endosso.",
    ]:
        parts.append(
            f'<text x="{left:.0f}" y="{text_y:.1f}" font-family="sans-serif" '
            f'font-size="11">{html.escape(str(line))}</text>'
        )
        text_y += 15.0
    parts.append("</svg>")
    return "\n".join(parts)


def _default_levels(grid: np.ndarray, interval: float = 50.0, maximum: int = 40) -> list[float]:
    finite = grid[np.isfinite(grid)]
    if finite.size == 0:
        return []
    low = math.floor(float(finite.min()) / interval) * interval
    high = math.ceil(float(finite.max()) / interval) * interval
    levels = [low + step * interval for step in range(int((high - low) / interval) + 1)]
    if len(levels) > maximum:
        factor = math.ceil(len(levels) / maximum)
        levels = levels[::factor]
    return [float(value) for value in levels if low <= value <= high]


def build_topographic_map(config: dict[str, Any]) -> dict[str, Any]:
    """Gera os quatro artefatos e o manifesto com hashes, de forma determinística."""
    loaded = load_dem(config["tiles_dir"], config["expected"])
    if not loaded.get("ok"):
        return {"ok": False, "errors": loaded.get("errors", []), "outputs": {}}

    grid = loaded["grid"]
    shape = tuple(grid.shape)
    bounds = tile_bounds(
        config["zoom"],
        config["x0"],
        config["y0"],
        config["count_x"],
        config["count_y"],
    )
    bounds["grid_shape"] = list(shape)
    levels = [float(value) for value in config.get("levels")] if config.get("levels") else _default_levels(grid)
    contours = [(level, contour_segments(grid, level)) for level in levels]
    audit_in = dict(config["audit"])
    geojson = contours_to_geojson(contours, bounds, audit_in)
    svg = render_svg(bounds, contours, audit_in, bounds["pixel_size_m"])

    audit_doc = {
        "spec_id": SPEC_ID,
        "dataset": "Terrain Tiles (Mapzen / AWS Open Data)",
        "registry": REGISTRY,
        "format_doc": FORMAT_DOC,
        "attribution_doc": ATTRIBUTION_DOC,
        "format": "terrarium",
        "projection": "EPSG:3857",
        "accessed_on": audit_in.get("accessed_on", "2026-11-28"),
        "attribution": list(audit_in.get("attribution", [SRTM_CREDIT])),
        "citation": list(audit_in.get("citation", [DEFAULT_CITATION])),
        "imagery_sources": list(audit_in.get("imagery_sources", [])),
        "tiles": [
            {
                **tile,
                "url": f"{BASE_URL}/{tile['path']}",
                "imagery_sources": list(audit_in.get("imagery_sources", [])),
            }
            for tile in loaded["tiles"]
        ],
        "source_material": COURSE_ATTRIBUTION,
        "limitations": [
            "SRTM nominal de 30 m, reamostrado em tiles de 2017.",
            "Curvas derivadas de superfície reamostrada, sem controle de precisão.",
            "Não usar para navegação; sem validação externa ou aceite editorial.",
        ],
    }

    output = Path(config["output_dir"])
    output.mkdir(parents=True, exist_ok=True)
    documents = {
        "contours.geojson": _canonical(geojson) + "\n",
        "map.svg": svg + "\n",
        "source_audit.json": _canonical(audit_doc) + "\n",
    }
    for name, content in documents.items():
        (output / name).write_text(content, encoding="utf-8")
    outputs = {
        name: _sha_bytes(content.encode("utf-8")) for name, content in documents.items()
    }
    manifest = {
        "spec_id": SPEC_ID,
        "outputs": outputs,
        "grid_shape": list(shape),
        "levels_m": levels,
        "segment_count": sum(len(segments) for _, segments in contours),
        "elevation_min_m": float(grid[np.isfinite(grid)].min()),
        "elevation_max_m": float(grid[np.isfinite(grid)].max()),
        "bbox_4326": bounds["bbox_4326"],
        "pixel_size_m": bounds["pixel_size_m"],
    }
    manifest_sha = _sha_bytes(_canonical(manifest).encode("utf-8"))
    manifest["manifest_sha256"] = manifest_sha
    (output / "map_manifest.json").write_text(_canonical(manifest) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "errors": [],
        "outputs": outputs,
        "manifest_sha256": manifest_sha,
        "level_count": len(levels),
        "segment_count": manifest["segment_count"],
        "grid_shape": list(shape),
    }


def read_source_audit(path: Path | str) -> dict[str, Any]:
    """Lê e valida a estrutura mínima do manifesto de proveniência."""
    source = Path(path)
    if not source.is_file():
        return {"ok": False, "errors": ["missing source audit"], "audit": None}
    try:
        audit = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"ok": False, "errors": [f"invalid source audit: {exc}"], "audit": None}
    errors: list[str] = []
    if not isinstance(audit.get("tiles"), list) or not audit["tiles"]:
        errors.append("missing tiles")
    else:
        for tile in audit["tiles"]:
            if not all(key in tile for key in ("path", "sha256", "imagery_sources")):
                errors.append("incomplete tile record")
                break
    if not audit.get("attribution") or not audit.get("citation"):
        errors.append("missing attribution or citation")
    return {"ok": not errors, "errors": errors, "audit": audit}


def download_tiles(config: dict[str, Any]) -> dict[str, Any]:
    """Única operação de rede: baixa os tiles declarados e grava a auditoria."""
    output = Path(config["output_dir"])
    output.mkdir(parents=True, exist_ok=True)
    zoom = int(config["zoom"])
    x0, y0 = int(config["x0"]), int(config["y0"])
    nx, ny = int(config["count_x"]), int(config["count_y"])
    expected_sources = list(config.get("imagery_sources", []))
    base = str(config.get("base_url", BASE_URL)).rstrip("/")
    records: list[dict[str, Any]] = []
    errors: list[str] = []

    for key in _tile_keys(zoom, x0, y0, nx, ny):
        url = f"{base}/{key}.png"
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "OpenCodeCore-R1336/1.0"}
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                status = int(response.status)
                raw = response.read()
                headers = response.headers
        except Exception as exc:  # rede é externa e pode falhar
            errors.append(f"download failed: {key}: {type(exc).__name__}")
            continue
        if status != 200 or not raw.startswith(b"\x89PNG\r\n\x1a\n"):
            errors.append(f"invalid response: {key}")
            continue
        source_header = headers.get("x-amz-meta-x-imagery-sources", "")
        sources = [item.strip() for item in source_header.split(",") if item.strip()]
        if expected_sources and sources != expected_sources:
            errors.append(f"source mismatch: {key} declara {sources}")
            continue
        destination = output / "tiles" / f"{key}.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
        meta = output / "tiles" / f"{key}.json"
        meta.write_text(
            _canonical({"imagery_sources": sources, "url": url}) + "\n",
            encoding="utf-8",
        )
        records.append(
            {
                "path": f"{key}.png",
                "url": url,
                "http_status": status,
                "http_date": headers.get("Date", ""),
                "last_modified": headers.get("Last-Modified", ""),
                "etag": headers.get("ETag", "").strip('"'),
                "imagery_sources": sources,
                "bytes": len(raw),
                "sha256": _sha_bytes(raw),
            }
        )

    audit_doc = {
        "spec_id": SPEC_ID,
        "dataset": "Terrain Tiles (Mapzen / AWS Open Data)",
        "registry": REGISTRY,
        "format_doc": FORMAT_DOC,
        "attribution_doc": ATTRIBUTION_DOC,
        "format": "terrarium",
        "projection": "EPSG:3857",
        "accessed_on": config.get("accessed_on", "2026-11-28"),
        "attribution": list(config.get("attribution", [SRTM_CREDIT])),
        "citation": list(config.get("citation", [DEFAULT_CITATION])),
        "imagery_sources": expected_sources,
        "tiles": records,
        "source_material": COURSE_ATTRIBUTION,
        "authorization": "download autorizado pelo usuário nesta sessão",
        "limitations": [
            "Cabeçalho X-Imagery-Sources observado no download; não é validação externa.",
            "Não usar para navegação; sem precisão cartográfica comprovada.",
        ],
    }
    (output / "source_audit.json").write_text(
        _canonical(audit_doc) + "\n", encoding="utf-8"
    )
    return {"ok": not errors and len(records) == len(_tile_keys(zoom, x0, y0, nx, ny)), "errors": errors, "tiles": records}

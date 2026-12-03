"""R1344: mapas NDVI cartográficos dos pares seco→seguinte em Crateús-CE.

Usa somente os arquivos MOD13Q1 já baixados pelo R1342. Nenhuma operação de
rede, nenhuma credencial e nenhuma alegação de conformidade normativa, validação
externa, nota, Qualis, aceite ou precisão cartográfica comprovada.

Elementos cartográficos adotados por convenção (IBGE/INPE): título, legenda
classificada, norte, escala, grade geográfica, fonte, responsável e limites.
Os limiares de classe são definidos neste estudo, não por norma oficial.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import html
import json
import math
import zlib
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import cv2
import numpy as np

if hasattr(cv2, "setLogLevel"):  # builds without this helper are tolerated
    cv2.setLogLevel(0)

SPEC_ID = "SPEC-935-R1344"
RADIUS_M = 6371007.181
NDVI_BAND = "250m_16_days_NDVI"
RELIABILITY_BAND = "250m_16_days_pixel_reliability"
GOOD_RELIABILITY = (0, 1)
NDVI_VALID_MIN = -0.2
NDVI_VALID_MAX = 1.0
YEARS = (2010, 2011, 2012, 2013, 2014)
PAIRS = ((2010, 2011), (2012, 2013), (2013, 2014))
PAIR_NEXT = dict(PAIRS)
PAIR_PREVIOUS = {following: dry for dry, following in PAIRS}
# Seis papéis de mapa: 2013 aparece como ano seco de 2012→2013 e como ano
# seguinte de 2013→2014. Cada papel tem título e arquivo próprios.
MAP_SLOTS = (
    {"slug": "2010_seco", "year": 2010, "next_year": 2011, "role": "ano seco"},
    {"slug": "2011_seguinte", "year": 2011, "next_year": None, "role": "ano seguinte"},
    {"slug": "2012_seco", "year": 2012, "next_year": 2013, "role": "ano seco"},
    {"slug": "2013_seco", "year": 2013, "next_year": 2014, "role": "ano seco"},
    {"slug": "2013_seguinte", "year": 2013, "next_year": None, "role": "ano seguinte"},
    {"slug": "2014_seguinte", "year": 2014, "next_year": None, "role": "ano seguinte"},
)
COURSE_ATTRIBUTION = [
    "Ujaval Gandhi",
    "Spatial Thoughts",
    "CC BY 4.0",
    "Obra derivada, sem endosso.",
]
CRS_LABEL = "SIRGAS2000/WGS84 (EPSG:4326 para intercâmbio)"
CLASS_TABLE = [
    {
        "index": 0,
        "label": "Água / nuvem / sem vegetação",
        "lower": -1.0,
        "upper": 0.0,
        "color": "#6b7f99",
    },
    {
        "index": 1,
        "label": "Solo exposto / vegetação esparcida",
        "lower": 0.0,
        "upper": 0.2,
        "color": "#b99a63",
    },
    {
        "index": 2,
        "label": "Vegetação baixa",
        "lower": 0.2,
        "upper": 0.4,
        "color": "#d9c45b",
    },
    {
        "index": 3,
        "label": "Vegetação moderada",
        "lower": 0.4,
        "upper": 0.6,
        "color": "#8fbf63",
    },
    {
        "index": 4,
        "label": "Vegetação densa",
        "lower": 0.6,
        "upper": 0.8,
        "color": "#3f8f4a",
    },
    {
        "index": 5,
        "label": "Vegetação muito densa",
        "lower": 0.8,
        "upper": 1.0,
        "color": "#1e5c34",
    },
    {
        "index": 6,
        "label": "Sem dados / máscara de qualidade",
        "lower": None,
        "upper": None,
        "color": "#d9d9d9",
    },
]
CLASS_NOTE = (
    "limiares adotados neste estudo; não são norma certificada do IBGE/INPE"
)
LIMITATIONS = [
    "Mapa observacional: Não estabelece causa nem atribui recuperação à chuva.",
    "sem validação externa, sem nota, sem Qualis e sem aceite editorial.",
    "Não usar para navegação; precisão cartográfica não comprovada.",
    "GeoTIFF escrito por OpenCV não contém geotag embutido; o .tfw declara o affine.",
]


def _sha_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _canonical(data: Any) -> str:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2)


def _read_gzip_json(path: Path | str) -> Any:
    raw = Path(path).read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def sinusoidal_to_wgs84(x: float, y: float, radius: float = RADIUS_M) -> tuple[float, float]:
    """Inversa da projeção sinusoidal esférica usada pelo MODIS/TESViS."""
    r = float(radius)
    latitude = math.degrees(float(y) / r)
    cosine = math.cos(math.radians(latitude))
    if abs(cosine) < 1e-12:
        raise ValueError("latitude próxima ao polo")
    longitude = math.degrees(float(x) / (r * cosine))
    return latitude, longitude


def wgs84_to_sinusoidal(lat: float, lon: float, radius: float = RADIUS_M) -> tuple[float, float]:
    """Forward da projeção sinusoidal, usada paraÍndices de reamostragem."""
    r = float(radius)
    phi = math.radians(float(lat))
    y = r * phi
    x = r * math.cos(phi) * math.radians(float(lon))
    return x, y


def grid_definition(bounds: Mapping[str, Any], resolution_deg: float = 0.002) -> dict[str, Any]:
    """Grade regular de centros de pixel em latitude/longitude."""
    lat_min = float(bounds["lat_min"])
    lat_max = float(bounds["lat_max"])
    lon_min = float(bounds["lon_min"])
    lon_max = float(bounds["lon_max"])
    step = float(resolution_deg)
    if step <= 0 or lat_max <= lat_min or lon_max <= lon_min:
        raise ValueError("grade inválida")
    rows = int(math.ceil((lat_max - lat_min) / step - 1e-12))
    cols = int(math.ceil((lon_max - lon_min) / step - 1e-12))
    lat_centers = [lat_max - (row + 0.5) * step for row in range(rows)]
    lon_centers = [lon_min + (col + 0.5) * step for col in range(cols)]
    return {
        "lat_min": lat_min,
        "lat_max": lat_max,
        "lon_min": lon_min,
        "lon_max": lon_max,
        "resolution_deg": step,
        "rows": rows,
        "cols": cols,
        "lat_centers": lat_centers,
        "lon_centers": lon_centers,
        "crs": CRS_LABEL,
    }


def world_file_lines(grid: Mapping[str, Any]) -> list[str]:
    """Seis linhas do world file affine para a grade WGS84."""
    step = float(grid["resolution_deg"])
    return [
        f"{step:.10f}",
        "0.0000000000",
        "0.0000000000",
        f"{-step:.10f}",
        f"{float(grid['lon_min']) + step / 2.0:.10f}",
        f"{float(grid['lat_max']) - step / 2.0:.10f}",
    ]


def resample_to_grid(
    source: np.ndarray,
    grid: Mapping[str, Any],
    geo: Mapping[str, Any],
    radius: float = RADIUS_M,
) -> np.ndarray:
    """Vizinho mais próximo da matriz sinusoidal para a grade regular WGS84."""
    values = np.asarray(source, dtype=np.float64)
    rows = int(geo["nrows"])
    cols = int(geo["ncols"])
    cellsize = float(geo["cellsize"])
    xllcorner = float(geo["xllcorner"])
    yllcorner = float(geo["yllcorner"])
    result = np.full((int(grid["rows"]), int(grid["cols"])), np.nan, dtype=np.float64)
    for row_index, lat in enumerate(grid["lat_centers"]):
        for col_index, lon in enumerate(grid["lon_centers"]):
            x, y = wgs84_to_sinusoidal(lat, lon, radius=radius)
            source_row = int(round((yllcorner + rows * cellsize - y) / cellsize - 0.5))
            source_col = int(round((x - xllcorner) / cellsize - 0.5))
            if 0 <= source_row < values.shape[0] and 0 <= source_col < values.shape[1]:
                result[row_index, col_index] = values[source_row, source_col]
    return result


def decode_modis_subset(payload: Any) -> dict[str, Any]:
    """Decodifica um subset TESViS; 'Not Available' vira escala 1 para qualidade."""
    if not isinstance(payload, dict) or not isinstance(payload.get("subset"), list):
        return {"ok": False, "errors": ["payload inválido"], "array": None}
    if not payload["subset"] or not isinstance(payload["subset"][0], dict):
        return {"ok": False, "errors": ["subset vazio"], "array": None}
    try:
        rows = int(payload["nrows"])
        cols = int(payload["ncols"])
    except (KeyError, TypeError, ValueError) as exc:
        return {"ok": False, "errors": [f"dimensões inválidas: {exc}"], "array": None}
    try:
        scale = float(payload.get("scale", 0.0001))
    except (TypeError, ValueError):
        scale = 1.0
    entry = payload["subset"][0]
    data = entry.get("data")
    if not isinstance(data, list) or len(data) != rows * cols:
        return {"ok": False, "errors": ["dados inconsistentes"], "array": None}
    try:
        array = np.asarray(data, dtype=np.float64).reshape(rows, cols) * scale
    except (TypeError, ValueError) as exc:
        return {"ok": False, "errors": [f"dados inválidos: {exc}"], "array": None}
    return {
        "ok": True,
        "errors": [],
        "array": array,
        "scale": scale,
        "modis_date": str(entry.get("modis_date", "")),
        "calendar_date": str(entry.get("calendar_date", "")),
        "band": str(entry.get("band", "")),
        "geo": {
            "xllcorner": float(payload["xllcorner"]),
            "yllcorner": float(payload["yllcorner"]),
            "cellsize": float(payload["cellsize"]),
            "nrows": rows,
            "ncols": cols,
        },
    }


def reliability_mask(ndvi: np.ndarray, reliability: np.ndarray) -> np.ndarray:
    """Aplica a máscara de qualidade definida no R1342."""
    values = np.asarray(ndvi, dtype=np.float64)
    flags = np.asarray(reliability, dtype=np.float64)
    if values.shape != flags.shape:
        return np.full(values.shape, np.nan, dtype=np.float64)
    valid = (
        np.isfinite(values)
        & (values >= NDVI_VALID_MIN)
        & (values <= NDVI_VALID_MAX)
        & np.isfinite(flags)
        & np.isin(flags, np.asarray(GOOD_RELIABILITY, dtype=np.float64))
    )
    result = np.full(values.shape, np.nan, dtype=np.float64)
    result[valid] = values[valid]
    return result


def annual_max_composite(modis_dir: Path | str, year: int) -> dict[str, Any]:
    """Máximo por pixel entre as composições válidas de um ano (MVC)."""
    directory = Path(modis_dir)
    paths = sorted(directory.glob(f"A{int(year)}*_{NDVI_BAND}.json.gz"))
    stacked: list[np.ndarray] = []
    sources: list[str] = []
    dates: list[str] = []
    geo: dict[str, Any] | None = None
    for path in paths:
        try:
            ndvi_payload = _read_gzip_json(path)
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        decoded = decode_modis_subset(ndvi_payload)
        if not decoded.get("ok"):
            continue
        reliability_path = path.with_name(path.name.replace(NDVI_BAND, RELIABILITY_BAND))
        if not reliability_path.is_file():
            continue
        try:
            reliable = decode_modis_subset(_read_gzip_json(reliability_path))
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        if (
            not reliable.get("ok")
            or reliable["array"].shape != decoded["array"].shape
            or reliable["modis_date"] != decoded["modis_date"]
        ):
            continue
        masked = reliability_mask(decoded["array"], reliable["array"])
        if not np.isfinite(masked).any():
            continue
        stacked.append(masked)
        sources.append(path.name)
        dates.append(decoded["calendar_date"])
        geo = decoded["geo"]
    if not stacked or geo is None:
        return {
            "ok": False,
            "errors": [f"sem composições válidas para {year}"],
            "array": None,
            "valid_dates": 0,
        }
    composite = np.nanmax(np.stack(stacked), axis=0)
    return {
        "ok": True,
        "errors": [],
        "array": composite,
        "geo": geo,
        "valid_dates": len(stacked),
        "source_files": sources,
        "calendar_dates": dates,
        "valid_pixels": int(np.isfinite(composite).sum()),
        "metric": "maximum value composite por pixel",
    }


def ndvi_class(value: float) -> dict[str, Any]:
    """Classe determinística para um valor de NDVI."""
    number = float(value)
    if not math.isfinite(number) or number < -1.0 or number > 1.0:
        nodata = CLASS_TABLE[6]
        return {"index": nodata["index"], "label": nodata["label"], "color": nodata["color"]}
    for entry in CLASS_TABLE[:6]:
        within = number >= entry["lower"] and (
            number < entry["upper"]
            or (entry["upper"] == 1.0 and number <= entry["upper"])
        )
        if within:
            return {"index": entry["index"], "label": entry["label"], "color": entry["color"]}
    nodata = CLASS_TABLE[6]
    return {"index": nodata["index"], "label": nodata["label"], "color": nodata["color"]}


def _bgr(color: str) -> np.ndarray:
    hex_color = color.lstrip("#")
    return np.array(
        [
            int(hex_color[4:6], 16),
            int(hex_color[2:4], 16),
            int(hex_color[0:2], 16),
        ],
        dtype=np.uint8,
    )


def _png_with_text(png: bytes, key: str, text: str) -> bytes:
    """Insere um chunk tEXt antes do IEND, sem alterar pixels nem dimensões."""
    data = key.encode("latin-1") + b"\x00" + text.encode("latin-1")
    chunk = (
        len(data).to_bytes(4, "big")
        + b"tEXt"
        + data
        + zlib.crc32(b"tEXt" + data).to_bytes(4, "big")
    )
    return png[:-12] + chunk + png[-12:]


def render_png(values: np.ndarray) -> bytes:
    """Renderiza a matriz classificada em PNG determinístico."""
    array = np.asarray(values, dtype=np.float64)
    image = np.zeros((array.shape[0], array.shape[1], 3), dtype=np.uint8)
    for entry in CLASS_TABLE:
        color = _bgr(entry["color"])
        if entry["index"] == 6:
            mask = ~np.isfinite(array) | (array < -1.0) | (array > 1.0)
        else:
            mask = array >= entry["lower"]
            mask &= array < entry["upper"] if entry["upper"] != 1.0 else array <= entry["upper"]
        image[mask] = color
    success, encoded = cv2.imencode(".png", image)
    if not success:
        raise RuntimeError("falha ao codificar PNG")
    return _png_with_text(
        encoded.tobytes(),
        "Comment",
        "R1344 classes adotadas; sem validacao externa; OpenCode Core",
    )


def _grid_svg(grid: Mapping[str, Any], left: float, top: float, size: float) -> list[str]:
    parts: list[str] = []
    lat_min, lat_max = float(grid["lat_min"]), float(grid["lat_max"])
    lon_min, lon_max = float(grid["lon_min"]), float(grid["lon_max"])
    for lat in grid["lat_centers"][:: max(1, len(grid["lat_centers"]) // 6)]:
        y = top + (lat_max - lat) / (lat_max - lat_min) * size
        parts.append(
            f'<line x1="{left:.1f}" y1="{y:.1f}" x2="{left + size:.1f}" y2="{y:.1f}" '
            'stroke="#ffffff" stroke-opacity="0.45"/>'
        )
        parts.append(
            f'<text x="{left - 6:.1f}" y="{y + 3:.1f}" text-anchor="end" '
            f'font-family="sans-serif" font-size="9">{lat:.2f}°</text>'
        )
    for lon in grid["lon_centers"][:: max(1, len(grid["lon_centers"]) // 6)]:
        x = left + (lon - lon_min) / (lon_max - lon_min) * size
        parts.append(
            f'<line x1="{x:.1f}" y1="{top:.1f}" x2="{x:.1f}" y2="{top + size:.1f}" '
            'stroke="#ffffff" stroke-opacity="0.45"/>'
        )
        parts.append(
            f'<text x="{x:.1f}" y="{top + size + 14:.1f}" text-anchor="middle" '
            f'font-family="sans-serif" font-size="9">{lon:.2f}°</text>'
        )
    return parts


def render_svg(
    png: bytes,
    year: int,
    next_year: int | None,
    grid: Mapping[str, Any],
    valid_dates: int,
    rainfall_mm: float | None = None,
) -> str:
    """Figura vetorial autocontida com elementos cartográficos explícitos."""
    encoded = base64.b64encode(bytes(png)).decode("ascii")
    left, top, size = 78.0, 132.0, 552.0
    width, height = 980.0, 812.0
    if next_year is not None:
        subtitle = (
            f"Ano seco {year} (CHIRPS &lt; p20) comparado ao ano seguinte {next_year}"
        )
    elif year in PAIR_PREVIOUS:
        subtitle = f"Ano seguinte ao seco de {PAIR_PREVIOUS[year]} na série de recuperação"
    else:
        subtitle = "Ano da série observacional de NDVI"
    rain = "" if rainfall_mm is None else f" · chuva anual {float(rainfall_mm):.1f} mm"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.0f} {height:.0f}">',
        '<rect width="100%" height="100%" fill="#fffdf7"/>',
        '<title>Mapa NDVI — Crateús–CE</title>',
        f'<text x="36" y="40" font-family="sans-serif" font-size="21" font-weight="bold">'
        f"Mapa NDVI — Crateús–CE · {year}</text>",
        f'<text x="36" y="66" font-family="sans-serif" font-size="12">'
        f"{subtitle} · MOD13Q1 250 m · máximo por pixel das composições válidas{rain}</text>",
        f'<text x="36" y="88" font-family="sans-serif" font-size="11">'
        f"Referência espacial: {html.escape(CRS_LABEL)} · grade "
        f"{float(grid['resolution_deg']):.3f}° · {int(valid_dates)} composições válidas</text>",
        f'<rect x="{left:.1f}" y="{top:.1f}" width="{size:.1f}" height="{size:.1f}" '
        'fill="#eeeeee" stroke="#4a4a4a" stroke-width="1.2"/>',
        f'<image href="data:image/png;base64,{encoded}" x="{left:.1f}" y="{top:.1f}" '
        f'width="{size:.1f}" height="{size:.1f}" preserveAspectRatio="none"/>',
    ]
    parts.extend(_grid_svg(grid, left, top, size))
    north_x, north_y = left + size - 34.0, top + 46.0
    parts.extend(
        [
            f'<text x="{north_x:.1f}" y="{north_y - 16:.1f}" text-anchor="middle" '
            'font-family="sans-serif" font-size="11" font-weight="bold">Norte</text>',
            f'<polygon points="{north_x:.1f},{north_y - 10:.1f} {north_x - 7:.1f},{north_y + 10:.1f} '
            f'{north_x + 7:.1f},{north_y + 10:.1f}" fill="#2c2c2c"/>',
            f'<text x="{north_x:.1f}" y="{north_y + 23:.1f}" text-anchor="middle" '
            'font-family="sans-serif" font-size="11" font-weight="bold">N</text>',
        ]
    )
    bar_km = 5.0
    meters_per_degree = 111320.0 * math.cos(math.radians(float(grid["lat_centers"][0])))
    bar_px = bar_km * 1000.0 / (float(grid["resolution_deg"]) * meters_per_degree) * (
        size / float(grid["cols"])
    )
    bar_px = max(18.0, min(bar_px, 180.0))
    bar_x, bar_y = left + 16.0, top + size - 22.0
    parts.extend(
        [
            f'<rect x="{bar_x:.1f}" y="{bar_y:.1f}" width="{bar_px:.1f}" height="7" '
            'fill="#2c2c2c"/>',
            f'<text x="{bar_x:.1f}" y="{bar_y - 5:.1f}" font-family="sans-serif" '
            f'font-size="10">Escala gráfica: {bar_km:.0f} km</text>',
            f'<text x="{bar_x + bar_px + 8:.1f}" y="{bar_y + 7:.1f}" font-family="sans-serif" '
            f'font-size="9">~1:{int(bar_km * 1000.0 / (bar_px / size * float(grid["cols"]) * float(grid["resolution_deg"]) * meters_per_degree)):,}</text>',
        ]
    )
    legend_x, legend_y = 662.0, 132.0
    parts.append(
        f'<text x="{legend_x:.0f}" y="{legend_y:.0f}" font-family="sans-serif" '
        'font-size="14" font-weight="bold">Legenda — classes NDVI</text>'
    )
    for offset, entry in enumerate(CLASS_TABLE):
        y = legend_y + 20.0 + offset * 28.0
        parts.extend(
            [
                f'<rect x="{legend_x:.0f}" y="{y:.0f}" width="24" height="18" '
                f'fill="{entry["color"]}" stroke="#666666"/>',
                f'<text x="{legend_x + 32:.0f}" y="{y + 13:.0f}" font-family="sans-serif" '
                f'font-size="10">{html.escape(entry["label"])}</text>',
            ]
        )
    note_y = legend_y + 20.0 + len(CLASS_TABLE) * 28.0 + 14.0
    parts.extend(
        [
            f'<text x="{legend_x:.0f}" y="{note_y:.0f}" font-family="sans-serif" '
            f'font-size="9">Classes: {html.escape(CLASS_NOTE)}.</text>',
            f'<text x="36" y="{top + size + 36:.1f}" font-family="sans-serif" font-size="11">'
            "Fonte: MODIS MOD13Q1 via ORNL DAAC TESViS; máscara por pixel reliability 0 ou 1; "
            "chuva de referência: CHIRPS v3 (UCSB).</text>",
            f'<text x="36" y="{top + size + 56:.1f}" font-family="sans-serif" font-size="11">'
            "Gerado pelo OpenCode Core — R1344 · Material didático: Ujaval Gandhi; "
            "Spatial Thoughts; CC BY 4.0; obra derivada, sem endosso.</text>",
        ]
    )
    footer_y = top + size + 80.0
    for line in LIMITATIONS:
        parts.append(
            f'<text x="36" y="{footer_y:.1f}" font-family="sans-serif" font-size="10">'
            f"{html.escape(line)}</text>"
        )
        footer_y += 17.0
    parts.append("</svg>")
    return "\n".join(parts)


def _readme_text(summary: Mapping[str, Any]) -> str:
    rows = "\n".join(
        f"- {item['year']}: {item['valid_dates']} composições válidas, "
        f"{item['valid_pixels']} pixels válidos no máximo anual."
        for item in summary["per_year"]
    )
    limits = "\n".join(f"- {line}" for line in LIMITATIONS)
    attributions = "\n".join(f"- {line}" for line in COURSE_ATTRIBUTION)
    return f"""# Mapas NDVI cartográficos — R1344

Seis mapas para os pares seco→seguinte (2010/2011, 2012/2013 e 2013/2014) na
janela de 40 km × 40 km centrada em Crateús–CE (-5.1667, -40.6667).

## Métrica

Máximo por pixel das composições MOD13Q1 de 16 dias com reliability 0 ou 1
(maximum value composite). O valor é diferente da métrica da série R1342, que
usa o maior valor entre as medianas espaciais das composições válidas.

{rows}

## Formatos

- `ndvi_SLUG.png`: visualização classificada;
- `ndvi_SLUG.svg`: figura autocontida com título, legenda, norte, escala, grade,
  fonte e limitações;
- `ndvi_SLUG.tif`: matriz float32 de NDVI;
- `ndvi_SLUG.tfw`: world file affine em graus para o GeoTIFF.

Os seis slugs cobrem os seis papéis dos pares: `2010_seco`, `2011_seguinte`,
`2012_seco`, `2013_seco`, `2013_seguinte` e `2014_seguinte`. O ano de 2013
aparece duas vezes, pois é ano seco do par 2012→2013 e ano seguinte do par
2013→2014; cada arquivo tem título próprio.

O GeoTIFF escrito por OpenCV **não contém geotag embutido**. A referência
{CRS_LABEL} é declarada neste README, no SVG e no manifesto; o `.tfw` fornece
a transformação affine.

## Classes

{CLASS_NOTE}. A tabela completa está no SVG e em `maps_manifest.json`.

## Atribuição

{attributions}

## Limites

{limits}

Nenhum dado novo foi baixado nesta etapa; nenhuma credencial foi usada.
Sem alegação de conformidade formal com IBGE/INPE, validação externa, nota,
Qualis, aceite ou precisão cartográfica comprovada.
"""


def build_maps(config: Mapping[str, Any]) -> dict[str, Any]:
    """Gera os 6 mapas (papéis) a partir dos arquivos MODIS locais já baixados."""
    output = Path(config["output_dir"])
    output.mkdir(parents=True, exist_ok=True)
    modis_dir = Path(config["modis_dir"])
    grid = grid_definition(config["bounds"], float(config.get("resolution_deg", 0.002)))
    rainfall = dict(config.get("rainfall", {}))
    slots = tuple(dict(slot) for slot in config.get("slots", MAP_SLOTS))
    years = tuple(sorted({int(slot["year"]) for slot in slots}))
    documents: dict[str, bytes] = {}
    composites: dict[int, dict[str, Any]] = {}
    per_slot: list[dict[str, Any]] = []
    for slot in slots:
        year = int(slot["year"])
        if year not in composites:
            composite = annual_max_composite(modis_dir, year)
            if not composite.get("ok"):
                return {
                    "ok": False,
                    "errors": composite.get("errors", []),
                    "outputs": {},
                }
            composites[year] = composite
        composite = composites[year]
        values = resample_to_grid(composite["array"], grid, composite["geo"])
        png = render_png(values)
        svg = render_svg(
            png,
            year=year,
            next_year=slot.get("next_year"),
            grid=grid,
            valid_dates=int(composite["valid_dates"]),
            rainfall_mm=rainfall.get(year),
        )
        success, tiff = cv2.imencode(".tif", values.astype(np.float32))
        if not success:
            return {"ok": False, "errors": [f"tiff encoding failed: {year}"], "outputs": {}}
        slug = str(slot["slug"])
        documents[f"ndvi_{slug}.png"] = png
        documents[f"ndvi_{slug}.svg"] = (svg + "\n").encode("utf-8")
        documents[f"ndvi_{slug}.tif"] = tiff.tobytes()
        documents[f"ndvi_{slug}.tfw"] = ("\n".join(world_file_lines(grid)) + "\n").encode("utf-8")
        per_slot.append(
            {
                "slug": slug,
                "year": year,
                "next_year": slot.get("next_year"),
                "role": slot.get("role", ""),
                "valid_dates": int(composite["valid_dates"]),
                "valid_pixels": int(composite["valid_pixels"]),
                "source_files": list(composite["source_files"]),
                "metric": composite["metric"],
            }
        )
    audit_doc = dict(config.get("source_audit", {}))
    summary_doc = {
        "spec_id": SPEC_ID,
        "area": dict(config["bounds"]),
        "years": list(years),
        "slots": [
            {key: value for key, value in slot.items() if key != "source_files"}
            for slot in per_slot
        ],
        "pairs": [list(pair) for pair in PAIRS],
        "resolution_deg": grid["resolution_deg"],
        "crs": CRS_LABEL,
        "class_note": CLASS_NOTE,
        "classes": CLASS_TABLE,
        "per_year": per_slot,
        "attribution": list(COURSE_ATTRIBUTION),
        "externally_validated": False,
        "limitations": list(LIMITATIONS),
    }
    manifest_core = {
        "spec_id": SPEC_ID,
        "outputs": {name: _sha_bytes(raw) for name, raw in documents.items()},
        "years": list(years),
        "slots": [slot["slug"] for slot in per_slot],
        "pairs": [list(pair) for pair in PAIRS],
        "resolution_deg": grid["resolution_deg"],
        "crs": CRS_LABEL,
        "class_note": CLASS_NOTE,
        "source_counts": {
            "modis_files": len(audit_doc.get("modis", [])),
            "modis_batches": len(audit_doc.get("modis_batches", [])),
        },
        "attribution": list(COURSE_ATTRIBUTION),
        "externally_validated": False,
        "limitations": list(LIMITATIONS),
        "generated_by": "OpenCode Core R1344 — somente arquivos MODIS locais",
    }
    documents["maps_summary.json"] = (_canonical(summary_doc) + "\n").encode("utf-8")
    documents["source_audit.json"] = (_canonical(audit_doc) + "\n").encode("utf-8")
    documents["README.md"] = _readme_text(summary_doc).encode("utf-8")
    manifest_core["outputs"]["maps_summary.json"] = _sha_bytes(documents["maps_summary.json"])
    manifest_core["outputs"]["source_audit.json"] = _sha_bytes(documents["source_audit.json"])
    manifest_core["outputs"]["README.md"] = _sha_bytes(documents["README.md"])
    manifest_sha = _sha_bytes(_canonical(manifest_core).encode("utf-8"))
    manifest = {**manifest_core, "manifest_sha256": manifest_sha}
    documents["maps_manifest.json"] = (_canonical(manifest) + "\n").encode("utf-8")
    for name, raw in documents.items():
        (output / name).write_bytes(raw)
    return {
        "ok": True,
        "errors": [],
        "outputs": {name: _sha_bytes(raw) for name, raw in documents.items()},
        "manifest_sha256": manifest_sha,
        "years": list(years),
        "slots": [slot["slug"] for slot in per_slot],
        "per_slot": per_slot,
    }

"""Pipeline R1342: NDVI MODIS/CHIRPS e recuperação pós-seca em Crateús-CE.

Limites: comparação observacional, com regra explícita de seca e recuperação.
Não estabelece causa, não alega validação externa, nota, Qualis, aceite ou
qualidade garantida. Nenhuma credencial privada é usada.

Fontes autorizadas pelo usuário:
- MOD13Q1 via ORNL DAAC TESViS (REST anônimo):
  https://modis.ornl.gov/data/modis_webservice.html
- CHIRPS v3 anual latam (GeoTIFF 0,05 grau):
  https://data.chc.ucsb.edu/products/CHIRPS/v3.0/annual/latam/tifs/
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import html
import io
import json
import math
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import cv2
import numpy as np

if hasattr(cv2, "setLogLevel"):  # some cv2 builds omit this helper
    cv2.setLogLevel(0)

SPEC_ID = "SPEC-935-R1342"
CENTER_LAT = -5.1667
CENTER_LON = -40.6667
WINDOW_HALF_KM = 20.0
KM_PER_DEG_LAT = 111.32
BASELINE_START = 1991
BASELINE_END = 2020
ANALYSIS_START = 2006
ANALYSIS_END = 2025
DROUGHT_QUANTILE = 0.20
CHIRPS_BASE = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/annual/latam/tifs"
TESVIS_BASE = "https://modis.ornl.gov/rst/api/v1/MOD13Q1"
MODIS_PRODUCT = "MOD13Q1"
NDVI_BAND = "250m_16_days_NDVI"
RELIABILITY_BAND = "250m_16_days_pixel_reliability"
BANDS = (NDVI_BAND, RELIABILITY_BAND)
CHIRPS_TIEPOINT = (-120.0, 35.0)
CHIRPS_SCALE = 0.05
CHIRPS_NODATA = -9999.0
NDVI_SCALE = 0.0001
NDVI_FILL_RAW = -3000
NDVI_VALID_MIN_RAW = -2000
NDVI_VALID_MAX_RAW = 10000
NDVI_FILL = NDVI_FILL_RAW * NDVI_SCALE
NDVI_VALID_MIN = NDVI_VALID_MIN_RAW * NDVI_SCALE
NDVI_VALID_MAX = NDVI_VALID_MAX_RAW * NDVI_SCALE
GOOD_RELIABILITY = (0, 1)
USER_AGENT = "OpenCodeCore-R1342/1.0"
AUTHORIZATION = "download autorizado pelo usuário nesta sessão"
COURSE_ATTRIBUTION = [
    "Ujaval Gandhi",
    "Spatial Thoughts",
    "CC BY 4.0",
    "Obra derivada, sem endosso.",
]
CHIRPS_CITATION = (
    "CHIRPS v3 data accessed on 2026-11-28 from "
    "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/annual/latam/tifs/"
)
MODIS_CITATION = (
    "MODIS MOD13Q1 data obtained through ORNL DAAC TESViS on 2026-11-28 from "
    "https://modis.ornl.gov/data/modis_webservice.html"
)
LIMITATIONS = [
    "Comparação observacional; não estabelece causa nem atribui recuperação à chuva.",
    "MODIS MOD13Q1 250 m, composições de 16 dias; CHIRPS v3 0,05 grau.",
    "Janela rectangular de 40 km × 40 km; máscara por pixel reliability 0 ou 1.",
    "Sem validação externa, sem nota, sem Qualis, sem aceite editorial.",
]


def _sha_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _sha_file(path: Path | str) -> str:
    return _sha_bytes(Path(path).read_bytes())


def _canonical(data: Any) -> str:
    return json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2)


def _gzip_canonical(data: Any) -> bytes:
    return gzip.compress(_canonical(data).encode("utf-8"), mtime=0)


def _maybe_gunzip(raw: bytes) -> bytes:
    return gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw


def _read_gzip_json(path: Path | str) -> Any:
    return json.loads(_maybe_gunzip(Path(path).read_bytes()).decode("utf-8"))


def _fmt(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, np.integer)):
        return str(int(value))
    if isinstance(value, (float, np.floating)):
        number = float(value)
        return "" if not math.isfinite(number) else f"{number:.6f}"
    return str(value)


def _http_get(url: str, headers: Mapping[str, str] | None = None, timeout: int = 90) -> tuple[bytes, dict[str, str], int]:
    """GET com retry limitado; nenhuma credencial é enviada."""
    request_headers = {"User-Agent": USER_AGENT}
    if headers:
        request_headers.update(dict(headers))
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers=request_headers)
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
                status = int(response.status)
                response_headers = {
                    str(key).lower(): str(value)
                    for key, value in response.headers.items()
                }
            if status != 200 or not raw:
                raise RuntimeError(f"http status {status} ou corpo vazio")
            return raw, response_headers, status
        except Exception as exc:  # rede é externa e pode falhar
            last_error = exc
            if attempt < 2:
                time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"GET falhou após 3 tentativas: {type(last_error).__name__}: {last_error}")


def _audit_document(
    chirps: Sequence[dict[str, Any]],
    modis_batches: Sequence[dict[str, Any]],
    modis_files: Sequence[dict[str, Any]],
    modis_dates: dict[str, Any] | None,
) -> dict[str, Any]:
    return {
        "spec_id": SPEC_ID,
        "authorization": AUTHORIZATION,
        "attribution": list(COURSE_ATTRIBUTION),
        "citations": [CHIRPS_CITATION, MODIS_CITATION],
        "chirps": list(chirps),
        "modis_dates": dict(modis_dates or {}),
        "modis_batches": list(modis_batches),
        "modis": list(modis_files),
        "externally_validated": False,
        "limitations": list(LIMITATIONS),
    }


def _write_audit(
    output: Path,
    chirps: Sequence[dict[str, Any]],
    modis_batches: Sequence[dict[str, Any]],
    modis_files: Sequence[dict[str, Any]],
    modis_dates: dict[str, Any] | None,
) -> dict[str, Any]:
    document = _audit_document(chirps, modis_batches, modis_files, modis_dates)
    (output / "source_audit.json").write_text(
        _canonical(document) + "\n", encoding="utf-8"
    )
    return document


def _load_prior_audit(output: Path) -> dict[str, Any]:
    path = output / "source_audit.json"
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def window_bounds(lat: float, lon: float, half_km: float) -> dict[str, Any]:
    """Janela rectangular em graus centrada no ponto informado."""
    center_lat = float(lat)
    center_lon = float(lon)
    half = float(half_km)
    if half <= 0:
        raise ValueError("half_km deve ser positivo")
    cosine = max(math.cos(math.radians(center_lat)), 1e-6)
    delta_lat = half / KM_PER_DEG_LAT
    delta_lon = half / (KM_PER_DEG_LAT * cosine)
    return {
        "center_lat": center_lat,
        "center_lon": center_lon,
        "half_km": half,
        "lat_min": center_lat - delta_lat,
        "lat_max": center_lat + delta_lat,
        "lon_min": center_lon - delta_lon,
        "lon_max": center_lon + delta_lon,
        "km_per_degree_lat": KM_PER_DEG_LAT,
    }


def chirps_pixel_window(
    bounds: Mapping[str, Any],
    tiepoint: Sequence[float] = CHIRPS_TIEPOINT,
    scale: float = CHIRPS_SCALE,
) -> dict[str, int]:
    """Converte bbox geográfico em índices inclusivos de linha/coluna."""
    lon0, lat0 = float(tiepoint[0]), float(tiepoint[1])
    step = float(scale)
    if step <= 0:
        raise ValueError("scale deve ser positivo")
    col_start = math.floor((float(bounds["lon_min"]) - lon0) / step + 1e-9)
    col_end = math.ceil((float(bounds["lon_max"]) - lon0) / step - 1e-9)
    row_start = math.floor((lat0 - float(bounds["lat_max"])) / step + 1e-9)
    row_end = math.ceil((lat0 - float(bounds["lat_min"])) / step - 1e-9)
    return {
        "row_start": max(0, row_start),
        "row_end": max(0, row_end),
        "col_start": max(0, col_start),
        "col_end": max(0, col_end),
    }


def load_chirps_tif(
    path: Path | str,
    bounds: Mapping[str, Any],
    tiepoint: Sequence[float] = CHIRPS_TIEPOINT,
    scale: float = CHIRPS_SCALE,
    nodata: float = CHIRPS_NODATA,
) -> dict[str, Any]:
    """Lê o GeoTIFF anual e calcula a média da janela, ignorando nodata."""
    source = Path(path)
    if not source.is_file():
        return {"ok": False, "errors": [f"missing chirps file: {source.name}"], "mean_mm": None}
    image = cv2.imread(str(source), cv2.IMREAD_UNCHANGED)
    if image is None or image.ndim != 2:
        return {"ok": False, "errors": [f"invalid chirps file: {source.name}"], "mean_mm": None}
    pixels = chirps_pixel_window(bounds, tiepoint=tiepoint, scale=scale)
    row_start, row_end = pixels["row_start"], pixels["row_end"]
    col_start, col_end = pixels["col_start"], pixels["col_end"]
    height, width = image.shape
    if row_end < row_start or col_end < col_start or row_end >= height or col_end >= width:
        return {
            "ok": False,
            "errors": [f"window outside chirps grid: {source.name}"],
            "mean_mm": None,
        }
    crop = image[row_start : row_end + 1, col_start : col_end + 1].astype(np.float64)
    valid = np.isfinite(crop) & (crop != float(nodata))
    values = crop[valid]
    if values.size == 0:
        return {"ok": False, "errors": [f"no valid chirps pixels: {source.name}"], "mean_mm": None}
    return {
        "ok": True,
        "errors": [],
        "mean_mm": float(values.mean()),
        "valid_pixels": int(values.size),
        "shape": [int(row_end - row_start + 1), int(col_end - col_start + 1)],
        "min_mm": float(values.min()),
        "max_mm": float(values.max()),
        "pixels": pixels,
        "nodata": float(nodata),
    }


def baseline_p20_threshold(
    rainfall_by_year: Mapping[int, float],
    start_year: int = BASELINE_START,
    end_year: int = BASELINE_END,
    quantile: float = DROUGHT_QUANTILE,
) -> float | None:
    """Percentil linear da baseline; retorna None se a baseline estiver incompleta."""
    values: list[float] = []
    for year in range(int(start_year), int(end_year) + 1):
        value = rainfall_by_year.get(year)
        if value is None:
            return None
        number = float(value)
        if not math.isfinite(number):
            return None
        values.append(number)
    if not values or not 0.0 < float(quantile) < 1.0:
        return None
    return float(np.percentile(values, float(quantile) * 100.0, method="linear"))


def parse_modis_dates(
    payload: Any,
    start_year: int = ANALYSIS_START,
    end_year: int = ANALYSIS_END,
) -> list[dict[str, Any]]:
    """Filtra as datas do TESViS para o período de análise."""
    if not isinstance(payload, dict) or not isinstance(payload.get("dates"), list):
        return []
    result: list[dict[str, Any]] = []
    for item in payload["dates"]:
        if not isinstance(item, dict):
            continue
        modis_date = str(item.get("modis_date", "")).strip()
        calendar_date = str(item.get("calendar_date", "")).strip()
        if not modis_date or not calendar_date:
            continue
        try:
            year = int(calendar_date[:4])
        except ValueError:
            continue
        if int(start_year) <= year <= int(end_year):
            result.append({"modis_date": modis_date, "calendar_date": calendar_date})
    return sorted(result, key=lambda row: (row["calendar_date"], row["modis_date"]))


def date_batches(items: Sequence[dict[str, Any]], size: int = 10) -> list[list[dict[str, Any]]]:
    """Agrupa datas em lotes, preservando a ordem recebida."""
    step = int(size)
    if step <= 0:
        raise ValueError("size deve ser positivo")
    return [list(items[index : index + step]) for index in range(0, len(items), step)]


def decode_modis_subset(payload: Any) -> dict[str, Any]:
    """Converte a resposta do TESViS em matriz, aplicando a escala declarada."""
    if not isinstance(payload, dict) or not isinstance(payload.get("subset"), list):
        return {"ok": False, "errors": ["payload TESViS inválido"], "array": None}
    if not payload["subset"] or not isinstance(payload["subset"][0], dict):
        return {"ok": False, "errors": ["subset TESViS vazio"], "array": None}
    try:
        rows = int(payload["nrows"])
        columns = int(payload["ncols"])
    except (KeyError, TypeError, ValueError) as exc:
        return {"ok": False, "errors": [f"metadados TESViS inválidos: {exc}"], "array": None}
    raw_scale = payload.get("scale", NDVI_SCALE)
    try:
        scale = float(raw_scale)
    except (TypeError, ValueError):
        # TESViS reports "Not Available" for integer quality/reliability bands.
        scale = 1.0
    entry = payload["subset"][0]
    data = entry.get("data")
    if rows <= 0 or columns <= 0 or not isinstance(data, list) or len(data) != rows * columns:
        return {"ok": False, "errors": ["dimensão de dados inconsistente"], "array": None}
    try:
        array = np.asarray(data, dtype=np.float64).reshape(rows, columns) * scale
    except (TypeError, ValueError) as exc:
        return {"ok": False, "errors": [f"dados TESViS inválidos: {exc}"], "array": None}
    return {
        "ok": True,
        "errors": [],
        "array": array,
        "nrows": rows,
        "ncols": columns,
        "scale": scale,
        "cellsize": payload.get("cellsize"),
        "band": str(entry.get("band", payload.get("band", ""))),
        "modis_date": str(entry.get("modis_date", "")),
        "calendar_date": str(entry.get("calendar_date", "")),
        "tile": str(entry.get("tile", "")),
    }


def reliability_mask(
    ndvi: np.ndarray,
    reliability: np.ndarray,
    good_reliability: Sequence[int] = GOOD_RELIABILITY,
) -> np.ndarray:
    """Conserva somente NDVI válido com pixel reliability considerado bom."""
    values = np.asarray(ndvi, dtype=np.float64)
    flags = np.asarray(reliability, dtype=np.float64)
    if values.shape != flags.shape:
        return np.full(values.shape, np.nan, dtype=np.float64)
    good = np.isin(flags, np.asarray(list(good_reliability), dtype=np.float64))
    valid = (
        np.isfinite(values)
        & (values != NDVI_FILL)
        & (values >= NDVI_VALID_MIN)
        & (values <= NDVI_VALID_MAX)
        & np.isfinite(flags)
        & good
    )
    result = np.full(values.shape, np.nan, dtype=np.float64)
    result[valid] = values[valid]
    return result


def date_ndvi_summary(masked: np.ndarray) -> dict[str, Any]:
    """Mediana espacial de uma composição, com contagem de pixels válidos."""
    array = np.asarray(masked, dtype=np.float64)
    values = array[np.isfinite(array)]
    if values.size == 0:
        return {"ok": False, "errors": ["sem pixels válidos"], "ndvi_median": None, "valid_pixels": 0}
    return {
        "ok": True,
        "errors": [],
        "ndvi_median": float(np.median(values)),
        "valid_pixels": int(values.size),
    }


def annual_metric(date_records: Iterable[Mapping[str, Any]]) -> dict[int, dict[str, Any]]:
    """Máximo anual das medianas de composições 16-diais válidas."""
    grouped: dict[int, list[Mapping[str, Any]]] = {}
    for record in date_records:
        year = int(record["year"])
        if math.isfinite(float(record.get("ndvi_median"))):
            grouped.setdefault(year, []).append(record)
    result: dict[int, dict[str, Any]] = {}
    for year in sorted(grouped):
        records = grouped[year]
        result[year] = {
            "ndvi_max": float(max(float(item["ndvi_median"]) for item in records)),
            "valid_dates": len(records),
            "valid_pixels_total": int(sum(int(item.get("valid_pixels", 0)) for item in records)),
        }
    return result


def recovery_rows(
    annual: Mapping[int, Mapping[str, Any]],
    rainfall: Mapping[int, float],
    threshold: float,
) -> list[dict[str, Any]]:
    """Classifica anos secos e compara o NDVI com o ano seguinte disponível."""
    limit = float(threshold)
    rows: list[dict[str, Any]] = []
    for year in sorted(int(value) for value in annual):
        rain = rainfall.get(year)
        rain_value = None if rain is None else float(rain)
        drought = bool(rain_value is not None and math.isfinite(rain_value) and rain_value < limit)
        current = annual[year].get("ndvi_max")
        following = annual.get(year + 1, {}).get("ndvi_max")
        delta = None
        observed = None
        if drought and current is not None and following is not None:
            delta = float(following) - float(current)
            observed = bool(delta > 0.0)
        note = (
            "ano seco; comparado ao ano seguinte"
            if drought and observed is not None
            else "ano seco; ano seguinte indisponível"
            if drought
            else "ano não seco pela regra p20"
        )
        rows.append(
            {
                "year": int(year),
                "rainfall_mm": rain_value,
                "drought_threshold_mm": limit,
                "drought_year": drought,
                "ndvi_max": None if current is None else float(current),
                "valid_dates": int(annual[year].get("valid_dates", 0)),
                "valid_pixels_total": int(annual[year].get("valid_pixels_total", 0)),
                "next_year_ndvi": None if following is None else float(following),
                "recovery_delta": delta,
                "recovery_observed": observed,
                "note": note,
            }
        )
    return rows


def render_svg(
    annual: Mapping[int, Mapping[str, Any]],
    rows: Sequence[Mapping[str, Any]],
    threshold: float,
    bounds: Mapping[str, Any],
) -> str:
    """Figura vetorial determinística da série, com secas marcadas e limites."""
    width, height = 900.0, 540.0
    left, top, plot_w, plot_h = 88.0, 82.0, 720.0, 300.0
    years = sorted(int(year) for year in annual)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.0f} {height:.0f}">',
        '<rect width="100%" height="100%" fill="#fbfaf6"/>',
        '<title>NDVI anual — Crateús–CE</title>',
        '<text x="40" y="38" font-family="sans-serif" font-size="21" font-weight="bold">'
        'NDVI anual — Crateús–CE (MODIS MOD13Q1 + CHIRPS v3)</text>',
        f'<text x="40" y="62" font-family="sans-serif" font-size="12">'
        f'Janela 40 km × 40 km; centro {CENTER_LAT}, {CENTER_LON}; '
        f'lat {float(bounds["lat_min"]):.3f} a {float(bounds["lat_max"]):.3f}; '
        f'lon {float(bounds["lon_min"]):.3f} a {float(bounds["lon_max"]):.3f}.</text>',
        f'<rect x="{left:.0f}" y="{top:.0f}" width="{plot_w:.0f}" height="{plot_h:.0f}" '
        'fill="#f4f1e8" stroke="#8a8577"/>',
    ]
    for tick in range(0, 11):
        value = tick / 10.0
        y = top + plot_h - value * plot_h
        parts.append(
            f'<line x1="{left:.0f}" y1="{y:.1f}" x2="{left + plot_w:.0f}" y2="{y:.1f}" '
            'stroke="#ddd8c8"/>'
            f'<text x="{left - 10:.0f}" y="{y + 4:.1f}" text-anchor="end" '
            f'font-family="sans-serif" font-size="10">{value:.1f}</text>'
        )
    if years:
        year_min, year_max = years[0], years[-1]
        span = max(1, year_max - year_min)
        points = []
        for year in years:
            value = annual[year].get("ndvi_max")
            if value is None:
                continue
            x = left + (year - year_min) / span * plot_w
            y = top + plot_h - min(max(float(value), 0.0), 1.0) * plot_h
            points.append(f"{x:.1f},{y:.1f}")
        if points:
            parts.append(
                '<polyline points="' + " ".join(points) + '" fill="none" '
                'stroke="#2f6b3c" stroke-width="2.4"/>'
            )
        for year in years:
            value = annual[year].get("ndvi_max")
            if value is None:
                continue
            x = left + (year - year_min) / span * plot_w
            y = top + plot_h - min(max(float(value), 0.0), 1.0) * plot_h
            is_dry = any(int(row["year"]) == year and row["drought_year"] for row in rows)
            color = "#b23a2b" if is_dry else "#2f6b3c"
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{color}"/>')
            if year % 2 == 0 or year == year_max:
                parts.append(
                    f'<text x="{x:.1f}" y="{top + plot_h + 18:.1f}" text-anchor="middle" '
                    f'font-family="sans-serif" font-size="10">{year}</text>'
                )
    legend_y = top + plot_h + 44.0
    parts.extend(
        [
            '<circle cx="96" cy="{0:.1f}" r="4.5" fill="#b23a2b"/>'
            '<text x="108" y="{1:.1f}" font-family="sans-serif" font-size="12">'
            "Ano seco (chuva &lt; p20 1991–2020)</text>".format(legend_y - 4, legend_y),
            '<text x="40" y="{0:.1f}" font-family="sans-serif" font-size="12">'
            "Máximo anual das medianas de composições 16-diais válidas; "
            "limiar CHIRPS = {1:.1f} mm.</text>".format(legend_y + 24, float(threshold)),
        ]
    )
    text_y = legend_y + 48.0
    for line in [
        "Recuperação observada = NDVI(y+1) > NDVI(y) em ano seco. Não estabelece causa.",
        "Limites: observacional; sem validação externa; MODIS 250 m; CHIRPS 0,05°.",
        "Fonte NDVI: MODIS MOD13Q1 / ORNL DAAC TESViS. Chuva: CHIRPS v3 / UCSB.",
        "Material didático: Ujaval Gandhi; Spatial Thoughts; CC BY 4.0; obra derivada, sem endosso.",
    ]:
        parts.append(
            f'<text x="40" y="{text_y:.1f}" font-family="sans-serif" font-size="11">'
            f"{html.escape(line)}</text>"
        )
        text_y += 18.0
    parts.append("</svg>")
    return "\n".join(parts)


def _csv_bytes(fieldnames: Sequence[str], rows: Iterable[Mapping[str, Any]]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(fieldnames), extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: _fmt(row.get(key)) for key in fieldnames})
    return stream.getvalue().encode("utf-8")


def _readme_text(summary: Mapping[str, Any], audit: Mapping[str, Any]) -> str:
    dry_years = ", ".join(str(year) for year in summary["dry_years"]) or "nenhum"
    counts = summary["recovery_counts"]
    return f"""# NDVI Crateús–CE — R1342

Série observacional de NDVI entre {ANALYSIS_START} e {ANALYSIS_END} para uma janela de
40 km × 40 km centrada em Crateús–CE ({CENTER_LAT}, {CENTER_LON}).

## Método

- NDVI: MODIS MOD13Q1, composições de 16 dias, 250 m, obtidas pelo serviço REST
  anônimo do ORNL DAAC TESViS. Escala 0,0001; pixels com reliability fora de
  {{0, 1}}, fill value ou valores fora da faixa válida são descartados.
- Métrica anual: maior valor entre as medianas espaciais das composições válidas
  de cada ano.
- Chuva: CHIRPS v3 anual, GeoTIFF latam de 0,05°, média dos pixels da janela.
- Ano seco: precipitação anual menor que o p20 linear de {BASELINE_START}–{BASELINE_END}
  ({float(summary['rainfall_p20_mm']):.1f} mm na janela).
- Recuperação: NDVI(y+1) > NDVI(y) quando y é ano seco. Esta é uma comparação
  observacional, sem alegação causal.

## Achados descritivos

- Anos secos pela regra adotada: {dry_years}.
- Anos secos com aumento de NDVI no ano seguinte: {counts['observed']}.
- Anos secos sem aumento: {counts['not_observed']}.
- Anos secos sem ano seguinte disponível: {counts['unknown']}.
- Composições MODIS válidas usadas: {summary['valid_modis_dates']}.

## Arquivos

- `ndvi_annual.csv`: série anual com chuva, NDVI e classificação.
- `drought_recovery.csv`: somente anos secos e a comparação com o ano seguinte.
- `ndvi_series.npy`: array estruturado com uma linha por composição válida.
- `ndvi_crateus.svg`: figura vetorial da série com anos secos marcados.
- `analysis_summary.json`: resumo numérico e limites da análise.
- `source_audit.json`: URLs, status HTTP, hashes e tamanho de cada origem.
- `ndvi_manifest.json`: hashes das saídas e metadados de reprodutibilidade local.

## Atribuição

- {COURSE_ATTRIBUTION[0]}
- {COURSE_ATTRIBUTION[1]}
- {COURSE_ATTRIBUTION[2]}
- {COURSE_ATTRIBUTION[3]}
- {CHIRPS_CITATION}
- {MODIS_CITATION}

## Limites

- Não estabelece causa nem atribui recuperação à chuva.
- Sem validação externa, sem nota, sem Qualis, sem aceite editorial.
- Nenhuma credencial privada foi usada; autorização de download restrita a MODIS e CHIRPS.

## Repetição local

Com os arquivos já baixados em `chirps/` e `modis/`:

```python
from agentic_geospatial_adaptation.ndvi_pipeline import build_report
build_report(config)  # config igual ao usado na geração, sem operação de rede
```

Os arquivos brutos e a auditoria de origem permanecem nesta pasta; nenhuma
etapa de download é disparada por `build_report`.
"""


def build_report(config: Mapping[str, Any]) -> dict[str, Any]:
    """Gera os artefatos a partir dos arquivos locais já baixados."""
    output = Path(config["output_dir"])
    output.mkdir(parents=True, exist_ok=True)
    bounds = dict(config["bounds"])
    chirps_dir = Path(config["chirps_dir"])
    modis_dir = Path(config["modis_dir"])
    baseline_start = int(config.get("baseline_start", BASELINE_START))
    baseline_end = int(config.get("baseline_end", BASELINE_END))
    analysis_end = int(config.get("analysis_end", ANALYSIS_END))
    quantile = float(config.get("quantile", DROUGHT_QUANTILE))
    tiepoint = tuple(config.get("tiepoint", CHIRPS_TIEPOINT))
    scale = float(config.get("scale", CHIRPS_SCALE))
    nodata = float(config.get("nodata", CHIRPS_NODATA))

    rainfall: dict[int, float] = {}
    for year in range(baseline_start, analysis_end + 1):
        path = chirps_dir / f"chirps-v3.0.{year}.tif"
        loaded = load_chirps_tif(
            path, bounds, tiepoint=tiepoint, scale=scale, nodata=nodata
        )
        if not loaded.get("ok"):
            return {"ok": False, "errors": loaded.get("errors", []), "outputs": {}}
        rainfall[year] = float(loaded["mean_mm"])

    threshold = baseline_p20_threshold(
        rainfall, start_year=baseline_start, end_year=baseline_end, quantile=quantile
    )
    if threshold is None:
        return {"ok": False, "errors": ["baseline p20 indisponível"], "outputs": {}}

    date_records: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for path in sorted(modis_dir.glob(f"A*_{NDVI_BAND}.json.gz")):
        try:
            payload = _read_gzip_json(path)
        except (OSError, ValueError) as exc:
            skipped.append({"path": path.name, "reason": f"invalid json: {exc}"})
            continue
        decoded = decode_modis_subset(payload)
        if not decoded.get("ok"):
            skipped.append({"path": path.name, "reason": "invalid ndvi subset"})
            continue
        calendar_date = str(decoded["calendar_date"])
        try:
            year = int(calendar_date[:4])
        except ValueError:
            skipped.append({"path": path.name, "reason": "invalid calendar date"})
            continue
        if year < ANALYSIS_START or year > analysis_end:
            continue
        reliability_path = path.with_name(
            path.name.replace(NDVI_BAND, RELIABILITY_BAND)
        )
        if not reliability_path.is_file():
            skipped.append({"path": path.name, "reason": "missing reliability"})
            continue
        try:
            reliability_payload = _read_gzip_json(reliability_path)
        except (OSError, ValueError):
            skipped.append({"path": path.name, "reason": "invalid reliability json"})
            continue
        reliability = decode_modis_subset(reliability_payload)
        if (
            not reliability.get("ok")
            or reliability["array"].shape != decoded["array"].shape
            or reliability["modis_date"] != decoded["modis_date"]
        ):
            skipped.append({"path": path.name, "reason": "reliability mismatch"})
            continue
        masked = reliability_mask(decoded["array"], reliability["array"])
        summary = date_ndvi_summary(masked)
        if not summary.get("ok") or int(summary["valid_pixels"]) < 1:
            skipped.append({"path": path.name, "reason": "no valid pixels"})
            continue
        date_records.append(
            {
                "year": year,
                "modis_date": decoded["modis_date"],
                "calendar_date": calendar_date,
                "band": decoded["band"],
                "ndvi_median": float(summary["ndvi_median"]),
                "valid_pixels": int(summary["valid_pixels"]),
                "cellsize": decoded["cellsize"],
                "source_file": path.name,
            }
        )
    date_records.sort(key=lambda row: (row["calendar_date"], row["modis_date"]))
    annual = annual_metric(date_records)
    rows = recovery_rows(annual, rainfall, threshold)
    dry_rows = [row for row in rows if row["drought_year"]]
    counts = {
        "observed": sum(1 for row in dry_rows if row["recovery_observed"] is True),
        "not_observed": sum(1 for row in dry_rows if row["recovery_observed"] is False),
        "unknown": sum(1 for row in dry_rows if row["recovery_observed"] is None),
    }
    ndvi_values = [
        float(value["ndvi_max"])
        for value in annual.values()
        if value.get("ndvi_max") is not None
    ]

    annual_fields = [
        "year",
        "rainfall_mm",
        "drought_threshold_mm",
        "drought_year",
        "ndvi_max",
        "valid_dates",
        "valid_pixels_total",
        "next_year_ndvi",
        "recovery_delta",
        "recovery_observed",
        "note",
    ]
    drought_fields = [
        "year",
        "rainfall_mm",
        "drought_threshold_mm",
        "ndvi_max",
        "next_year_ndvi",
        "recovery_delta",
        "recovery_observed",
        "note",
    ]
    dtype = np.dtype(
        [
            ("year", "i4"),
            ("modis_date", "U8"),
            ("calendar_date", "U10"),
            ("ndvi_median", "f8"),
            ("valid_pixels", "i4"),
        ]
    )
    structured = np.array(
        [
            (
                int(record["year"]),
                str(record["modis_date"]),
                str(record["calendar_date"]),
                float(record["ndvi_median"]),
                int(record["valid_pixels"]),
            )
            for record in date_records
        ],
        dtype=dtype,
    )
    npy_stream = io.BytesIO()
    np.save(npy_stream, structured, allow_pickle=False)

    summary_doc = {
        "spec_id": SPEC_ID,
        "area": {
            "center_lat": CENTER_LAT,
            "center_lon": CENTER_LON,
            "window_half_km": WINDOW_HALF_KM,
            "bounds": bounds,
        },
        "period": {
            "analysis_start": ANALYSIS_START,
            "analysis_end": analysis_end,
            "baseline_start": baseline_start,
            "baseline_end": baseline_end,
            "quantile": quantile,
        },
        "rainfall_p20_mm": round(threshold, 6),
        "annual_records": rows,
        "dry_years": [int(row["year"]) for row in dry_rows],
        "recovery_counts": counts,
        "mean_annual_ndvi": round(float(np.mean(ndvi_values)), 6) if ndvi_values else None,
        "first_year_ndvi": round(float(annual[ANALYSIS_START]["ndvi_max"]), 6)
        if ANALYSIS_START in annual
        else None,
        "last_year_ndvi": round(float(annual[analysis_end]["ndvi_max"]), 6)
        if analysis_end in annual
        else None,
        "valid_modis_dates": len(date_records),
        "skipped_modis_files": skipped,
        "attribution": list(COURSE_ATTRIBUTION),
        "externally_validated": False,
        "limitation": (
            "Comparação observacional; não estabelece causa; sem validação externa, "
            "nota, Qualis ou aceite editorial."
        ),
    }
    audit_doc = dict(config.get("source_audit", {}))
    documents: dict[str, bytes] = {
        "ndvi_annual.csv": _csv_bytes(annual_fields, rows),
        "drought_recovery.csv": _csv_bytes(drought_fields, dry_rows),
        "ndvi_series.npy": npy_stream.getvalue(),
        "ndvi_crateus.svg": (
            render_svg(annual, rows, threshold, bounds) + "\n"
        ).encode("utf-8"),
        "analysis_summary.json": (_canonical(summary_doc) + "\n").encode("utf-8"),
        "source_audit.json": (_canonical(audit_doc) + "\n").encode("utf-8"),
    }
    manifest_core = {
        "spec_id": SPEC_ID,
        "outputs": {name: _sha_bytes(raw) for name, raw in documents.items()},
        "analysis_years": list(range(ANALYSIS_START, analysis_end + 1)),
        "baseline_years": list(range(baseline_start, baseline_end + 1)),
        "rainfall_p20_mm": round(threshold, 6),
        "valid_modis_dates": len(date_records),
        "dry_years": [int(row["year"]) for row in dry_rows],
        "recovery_counts": counts,
        "source_counts": {
            "chirps": len(audit_doc.get("chirps", [])),
            "modis_batches": len(audit_doc.get("modis_batches", [])),
            "modis_files": len(audit_doc.get("modis", [])),
        },
        "attribution": list(COURSE_ATTRIBUTION),
        "externally_validated": False,
        "limitations": list(LIMITATIONS),
    }
    documents["README.md"] = _readme_text(summary_doc, audit_doc).encode("utf-8")
    documents["ndvi_manifest.json"] = b""
    manifest_core["outputs"]["README.md"] = _sha_bytes(documents["README.md"])
    manifest_sha = _sha_bytes(_canonical(manifest_core).encode("utf-8"))
    manifest = {**manifest_core, "manifest_sha256": manifest_sha}
    documents["ndvi_manifest.json"] = (_canonical(manifest) + "\n").encode("utf-8")

    for name, raw in documents.items():
        (output / name).write_bytes(raw)
    return {
        "ok": True,
        "errors": [],
        "outputs": {name: _sha_bytes(raw) for name, raw in documents.items()},
        "manifest_sha256": manifest_sha,
        "valid_modis_dates": len(date_records),
        "skipped_modis_files": skipped,
        "dry_years": [int(row["year"]) for row in dry_rows],
        "rainfall_p20_mm": threshold,
    }


def read_source_audit(path: Path | str) -> dict[str, Any]:
    """Valida a estrutura mínima da auditoria de origens baixadas."""
    source = Path(path)
    if not source.is_file():
        return {"ok": False, "errors": ["missing source audit"], "audit": None}
    try:
        audit = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return {"ok": False, "errors": [f"invalid source audit: {exc}"], "audit": None}
    errors: list[str] = []
    for key in ("chirps", "modis_batches", "modis"):
        if not isinstance(audit.get(key), list):
            errors.append(f"missing {key}")
    if not audit.get("attribution") or audit.get("authorization") != AUTHORIZATION:
        errors.append("missing attribution or authorization")
    for section in ("chirps", "modis"):
        for record in audit.get(section, []) if isinstance(audit.get(section), list) else []:
            if not all(key in record for key in ("path", "sha256", "url")):
                errors.append(f"incomplete {section} record")
                break
    return {"ok": not errors, "errors": errors, "audit": audit if not errors else None}


def download_chirps(config: Mapping[str, Any]) -> dict[str, Any]:
    """Única operação de rede para CHIRPS; grava arquivos e auditoria local."""
    output = Path(config["output_dir"])
    output.mkdir(parents=True, exist_ok=True)
    base = str(config.get("base_url", CHIRPS_BASE)).rstrip("/")
    years = [
        int(year)
        for year in config.get("years", range(BASELINE_START, ANALYSIS_END + 1))
    ]
    prior = _load_prior_audit(output)
    prior_by_path = {
        record.get("path"): record
        for record in prior.get("chirps", [])
        if isinstance(record, dict)
    }
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    for year in years:
        name = f"chirps-v3.0.{year}.tif"
        relative = f"chirps/{name}"
        destination = output / relative
        cached = prior_by_path.get(relative)
        if (
            destination.is_file()
            and cached
            and _sha_file(destination) == cached.get("sha256")
        ):
            records.append(dict(cached))
            continue
        url = f"{base}/{name}"
        try:
            raw, headers, status = _http_get(url, timeout=120)
        except RuntimeError as exc:
            errors.append(f"download failed: {name}: {exc}")
            continue
        if not (raw.startswith(b"II*\x00") or raw.startswith(b"MM\x00*")):
            errors.append(f"invalid tiff response: {name}")
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
        records.append(
            {
                "path": relative,
                "url": url,
                "year": year,
                "http_status": status,
                "http_date": headers.get("date", ""),
                "etag": headers.get("etag", "").strip('"'),
                "content_length": headers.get("content-length", ""),
                "bytes": len(raw),
                "sha256": _sha_bytes(raw),
            }
        )
    _write_audit(
        output,
        records,
        prior.get("modis_batches", []),
        prior.get("modis", []),
        prior.get("modis_dates", {}),
    )
    return {
        "ok": not errors and len(records) == len(years),
        "errors": errors,
        "records": records,
    }


def download_modis(config: Mapping[str, Any]) -> dict[str, Any]:
    """Única operação de rede para MODIS; lotes de até 10 datas e uma banda."""
    output = Path(config["output_dir"])
    output.mkdir(parents=True, exist_ok=True)
    prior = _load_prior_audit(output)
    chirps_records = list(prior.get("chirps", []))
    batch_records = list(prior.get("modis_batches", []))
    file_records = list(prior.get("modis", []))
    batch_by_key = {
        (str(record.get("url")), str(record.get("band"))): record
        for record in batch_records
        if isinstance(record, dict)
    }
    file_by_path = {
        str(record.get("path")): record
        for record in file_records
        if isinstance(record, dict)
    }
    errors: list[str] = []
    latitude = float(config.get("latitude", CENTER_LAT))
    longitude = float(config.get("longitude", CENTER_LON))
    half_km = float(config.get("half_km", WINDOW_HALF_KM))
    dates_url = (
        f"{TESVIS_BASE}/dates?latitude={latitude}&longitude={longitude}"
    )
    try:
        dates_raw, dates_headers, dates_status = _http_get(
            dates_url, headers={"Accept": "application/json"}, timeout=90
        )
        dates_payload = json.loads(_maybe_gunzip(dates_raw).decode("utf-8"))
    except (RuntimeError, ValueError, UnicodeDecodeError) as exc:
        return {"ok": False, "errors": [f"dates endpoint failed: {exc}"]}
    dates_path = output / "modis" / "dates.json.gz"
    dates_path.parent.mkdir(parents=True, exist_ok=True)
    dates_path.write_bytes(_gzip_canonical(dates_payload))
    dates_record = {
        "path": "modis/dates.json.gz",
        "url": dates_url,
        "http_status": dates_status,
        "http_date": dates_headers.get("date", ""),
        "raw_sha256": _sha_bytes(dates_raw),
        "sha256": _sha_file(dates_path),
        "raw_bytes": len(dates_raw),
        "bytes": dates_path.stat().st_size,
        "count": len(parse_modis_dates(dates_payload, ANALYSIS_START, ANALYSIS_END)),
    }
    dates = parse_modis_dates(dates_payload, ANALYSIS_START, ANALYSIS_END)
    if not dates:
        return {"ok": False, "errors": ["nenhuma data MODIS no período"]}

    for year in range(ANALYSIS_START, ANALYSIS_END + 1):
        year_dates = [item for item in dates if int(item["calendar_date"][:4]) == year]
        for batch in date_batches(year_dates, size=10):
            start_date = batch[0]["modis_date"]
            end_date = batch[-1]["modis_date"]
            expected_dates = [item["modis_date"] for item in batch]
            for band in BANDS:
                query = urllib.parse.urlencode(
                    {
                        "latitude": latitude,
                        "longitude": longitude,
                        "startDate": start_date,
                        "endDate": end_date,
                        "kmAboveBelow": int(half_km),
                        "kmLeftRight": int(half_km),
                        "band": band,
                    }
                )
                url = f"{TESVIS_BASE}/subset?{query}"
                cached_batch = batch_by_key.get((url, band))
                cached_paths = list(cached_batch.get("date_files", [])) if cached_batch else []
                cached_ok = bool(
                    cached_batch
                    and cached_paths
                    and all(
                        path in file_by_path
                        and (output / path).is_file()
                        and _sha_file(output / path) == file_by_path[path].get("sha256")
                        for path in cached_paths
                    )
                )
                if cached_ok:
                    batch_records.append(dict(cached_batch))
                    continue
                try:
                    raw, headers, status = _http_get(
                        url,
                        headers={"Accept": "application/json", "Accept-Encoding": "gzip"},
                        timeout=180,
                    )
                except RuntimeError as exc:
                    errors.append(f"subset failed: {start_date}-{end_date} {band}: {exc}")
                    continue
                try:
                    payload = json.loads(_maybe_gunzip(raw).decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    errors.append(f"invalid subset json: {start_date}-{end_date} {band}")
                    continue
                if not isinstance(payload, dict) or not isinstance(payload.get("subset"), list):
                    errors.append(f"subset error response: {start_date}-{end_date} {band}: {str(payload)[:80]}")
                    continue
                received = [
                    str(entry.get("modis_date"))
                    for entry in payload["subset"]
                    if isinstance(entry, dict)
                ]
                if sorted(received) != sorted(expected_dates):
                    errors.append(
                        f"subset date mismatch: {start_date}-{end_date} {band}: "
                        f"{len(received)}/{len(expected_dates)}"
                    )
                    continue
                raw_sha = _sha_bytes(raw)
                written: list[str] = []
                for entry in payload["subset"]:
                    if not isinstance(entry, dict):
                        continue
                    modis_date = str(entry.get("modis_date", ""))
                    data = entry.get("data")
                    try:
                        rows = int(payload.get("nrows"))
                        columns = int(payload.get("ncols"))
                    except (TypeError, ValueError):
                        rows, columns = 0, 0
                    if not modis_date or not isinstance(data, list) or len(data) != rows * columns:
                        errors.append(f"invalid subset entry: {modis_date} {band}")
                        continue
                    single = {
                        key: value
                        for key, value in payload.items()
                        if key != "subset"
                    }
                    single["subset"] = [entry]
                    single["batch_url"] = url
                    single["batch_sha256"] = raw_sha
                    single["source_band"] = band
                    relative = f"modis/{modis_date}_{band}.json.gz"
                    destination = output / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    stored = _gzip_canonical(single)
                    destination.write_bytes(stored)
                    file_record = {
                        "path": relative,
                        "url": url,
                        "modis_date": modis_date,
                        "calendar_date": str(entry.get("calendar_date", "")),
                        "band": band,
                        "batch_url": url,
                        "batch_sha256": raw_sha,
                        "http_status": status,
                        "http_date": headers.get("date", ""),
                        "content_encoding": headers.get("content-encoding", ""),
                        "bytes": len(stored),
                        "raw_bytes": len(raw),
                        "sha256": _sha_bytes(stored),
                        "nrows": rows,
                        "ncols": columns,
                    }
                    file_by_path[relative] = file_record
                    file_records.append(file_record)
                    written.append(relative)
                batch_record = {
                    "url": url,
                    "band": band,
                    "startDate": start_date,
                    "endDate": end_date,
                    "dates": expected_dates,
                    "http_status": status,
                    "http_date": headers.get("date", ""),
                    "content_encoding": headers.get("content-encoding", ""),
                    "raw_sha256": raw_sha,
                    "raw_bytes": len(raw),
                    "date_files": written,
                }
                batch_records.append(batch_record)
                batch_by_key[(url, band)] = batch_record
                time.sleep(0.15)

    _write_audit(output, chirps_records, batch_records, file_records, dates_record)
    return {
        "ok": not errors and len(batch_records) >= 80,
        "errors": errors,
        "dates": dates_record,
        "batches": len(batch_records),
        "files": len(file_records),
    }

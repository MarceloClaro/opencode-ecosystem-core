"""Gera mapas pareados R1359 somente a partir dos GeoTIFFs locais R1344.

Os PNGs de painel são rasterizações da grade existente, ampliadas por vizinho
mais próximo (sem alegar aumento de resolução). Os SVGs acrescentam título,
legenda numérica, coordenadas, norte, barra de escala aproximada, fontes e
limites. Não há downloads, fronteiras administrativas ou validação externa.
"""
from __future__ import annotations

import base64
import hashlib
import html
import json
import math
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1]
SOURCE_MAPS = DATA / "maps"
FIGURES = HERE / "figures"
SPEC_ID = "SPEC-935-R1359"
PAIRS = (
    (2010, 2011, "2010_seco", "2011_seguinte"),
    (2012, 2013, "2012_seco", "2013_seguinte"),
    (2013, 2014, "2013_seco", "2014_seguinte"),
)
CLASS_TABLE = (
    ("[-1, 0)", "#6b7f99"),
    ("[0, 0.2)", "#b99a63"),
    ("[0.2, 0.4)", "#d9c45b"),
    ("[0.4, 0.6)", "#8fbf63"),
    ("[0.6, 0.8)", "#3f8f4a"),
    ("[0.8, 1]", "#1e5c34"),
    ("Sem dados", "#d9d9d9"),
)
ATTRIBUTION = ["Ujaval Gandhi", "Spatial Thoughts", "CC BY 4.0", "Obra derivada, sem endosso."]
CRS = "WGS 84 geográfico (EPSG:4326; grade de intercâmbio)"
SOURCE_NOTE = (
    "MODIS MOD13Q1 local; máximo anual por pixel das composições válidas "
    "(pixel_reliability 0/1); reamostragem por vizinho mais próximo para grade "
    "de 0,002°. Os anos secos foram selecionados pela regra local CHIRPS p20 "
    "(1991–2020), não por este mapa."
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rgb_color(value: str) -> tuple[int, int, int]:
    return tuple(int(value[i : i + 2], 16) for i in (1, 3, 5))


def classified_pixels(values: np.ndarray) -> np.ndarray:
    out = np.zeros((*values.shape, 3), dtype=np.uint8)
    edges = (-1.0, 0.0, 0.2, 0.4, 0.6, 0.8, 1.0000001)
    for index, (_, color) in enumerate(CLASS_TABLE[:6]):
        lower, upper = edges[index], edges[index + 1]
        mask = np.isfinite(values) & (values >= lower) & (values < upper)
        if index == 5:
            mask = np.isfinite(values) & (values >= lower) & (values <= 1.0)
        out[mask] = rgb_color(color)
    no_data = ~np.isfinite(values) | (values < -1.0) | (values > 1.0)
    out[no_data] = rgb_color(CLASS_TABLE[6][1])
    return out


def _cv_text(image: np.ndarray, text: str, origin: tuple[int, int], scale: float = 0.72, color=(38, 42, 47), thick=2) -> None:
    cv2.putText(image, text, origin, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick, cv2.LINE_AA)


def render_panel(slug: str) -> tuple[Path, dict]:
    source = SOURCE_MAPS / f"ndvi_{slug}.tif"
    field = cv2.imread(str(source), cv2.IMREAD_UNCHANGED)
    if field is None or field.ndim != 2:
        raise ValueError(f"raster de entrada ilegível: {source}")
    colors = classified_pixels(field)
    # Ampliação exclusivamente por vizinho mais próximo: pixels originais não
    # são interpolados e a resolução analítica permanece a do raster R1344.
    scale = 6
    enlarged = cv2.resize(
        colors, (field.shape[1] * scale, field.shape[0] * scale), interpolation=cv2.INTER_NEAREST
    )
    canvas = np.full((1350, 1350, 3), 255, dtype=np.uint8)
    x0, y0 = 185, 100
    h, w = enlarged.shape[:2]
    canvas[y0 : y0 + h, x0 : x0 + w] = cv2.cvtColor(enlarged, cv2.COLOR_RGB2BGR)
    # Extensão derivada do world file, anotada em graus decimais.
    tfw = [float(v) for v in (SOURCE_MAPS / f"ndvi_{slug}.tfw").read_text().split()]
    pixel_x, _, _, pixel_y, center_x, center_y = tfw
    left = center_x - pixel_x / 2
    right = center_x + (field.shape[1] - 0.5) * pixel_x
    top = center_y + abs(pixel_y) / 2
    bottom = center_y + (field.shape[0] - 0.5) * pixel_y
    cv2.rectangle(canvas, (x0, y0), (x0 + w - 1, y0 + h - 1), (65, 65, 65), 2, cv2.LINE_AA)
    latitudes = (-5.3, -5.2, -5.1, -5.0)
    longitudes = (-40.8, -40.7, -40.6, -40.5)
    for lat in latitudes:
        yy = y0 + round((top - lat) / (top - bottom) * h)
        cv2.line(canvas, (x0, yy), (x0 + w, yy), (245, 245, 245), 2, cv2.LINE_AA)
        _cv_text(canvas, f"{lat:.1f}", (30, yy + 13), scale=1.65, thick=3)
    for lon in longitudes:
        xx = x0 + round((lon - left) / (right - left) * w)
        cv2.line(canvas, (xx, y0), (xx, y0 + h), (245, 245, 245), 2, cv2.LINE_AA)
        _cv_text(canvas, f"{lon:.1f}", (xx - 48, y0 + h + 34), scale=1.55, thick=3)
    _cv_text(canvas, "Latitude (graus)", (22, 60), scale=1.55, thick=3)
    _cv_text(canvas, "Longitude (graus)", (x0 + 295, y0 + h + 78), scale=1.55, thick=3)
    # Norte geográfico, sem pretensão de orientação de uma fronteira municipal.
    north_x, north_y = x0 + w - 70, y0 + 90
    cv2.arrowedLine(canvas, (north_x, north_y + 72), (north_x, north_y), (30, 35, 39), 5, tipLength=0.3)
    _cv_text(canvas, "N", (north_x - 22, north_y - 18), scale=1.55, thick=3)
    # Distância aproximada no centro da grade geográfica (~5,17° S).
    mean_lat = (top + bottom) / 2.0
    km_per_col = abs(pixel_x) * 111.195 * math.cos(math.radians(mean_lat))
    bar_px = round((5.0 / km_per_col) * scale)
    bx, by = x0 + 38, y0 + h - 58
    cv2.rectangle(canvas, (bx - 24, by - 42), (bx + bar_px + 235, by + 62), (255, 255, 255), -1)
    cv2.line(canvas, (bx, by), (bx + bar_px, by), (20, 20, 20), 9, cv2.LINE_AA)
    cv2.line(canvas, (bx, by - 12), (bx, by + 12), (20, 20, 20), 4, cv2.LINE_AA)
    cv2.line(canvas, (bx + bar_px, by - 12), (bx + bar_px, by + 12), (20, 20, 20), 4, cv2.LINE_AA)
    _cv_text(canvas, "0", (bx - 16, by + 58), scale=1.4, thick=3)
    _cv_text(canvas, "5 km*", (bx + bar_px + 18, by + 58), scale=1.4, thick=3)
    output = FIGURES / f"ndvi_{slug}_panel.png"
    if not cv2.imwrite(str(output), canvas):
        raise RuntimeError(f"falha ao gravar {output}")
    return output, {
        "path": output.name,
        "sha256": sha(output),
        "width_px": int(canvas.shape[1]),
        "height_px": int(canvas.shape[0]),
        "source_raster": str(source.relative_to(DATA)),
        "source_raster_sha256": sha(source),
        "source_world_file": str((SOURCE_MAPS / f"ndvi_{slug}.tfw").relative_to(DATA)),
        "source_world_file_sha256": sha(SOURCE_MAPS / f"ndvi_{slug}.tfw"),
        "ndvi_units": "adimensional",
        "original_grid_shape": list(field.shape),
        "display_upsampling": "nearest-neighbour 6x; no analytical resolution gain",
        "display_grid_resolution_degrees": abs(pixel_x),
        "map_extent": {"west": round(left, 7), "east": round(right, 7), "south": round(bottom, 7), "north": round(top, 7)},
    }


def svg_map(pair: tuple[int, int, str, str], panels: dict[str, Path], width: int = 2400, height: int = 1780) -> str:
    dry, following, dry_slug, following_slug = pair
    x_positions = (150, 1250)
    map_y, map_size = 240, 1000
    panel_width = 1000
    longitude_bounds = (-40.847, -40.485)
    latitude_bounds = (-5.347, -4.987)
    pieces = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fffdf7"/>',
        f'<title>Crateús–CE: NDVI em {dry} e {following}</title>',
        '<style>text{font-family:DejaVu Sans,Arial,sans-serif;fill:#22272b}.title{font-size:48px;font-weight:700}.subtitle{font-size:27px}.panel{font-size:34px;font-weight:700}.tick{font-size:24px}.legend{font-size:26px}.note{font-size:22px}</style>',
        f'<text x="80" y="75" class="title">NDVI em Crateús–CE · {dry} → {following}</text>',
        f'<text x="80" y="120" class="subtitle">Par anual observado: ano classificado como seco ({dry}) e ano seguinte ({following}); não é estimativa causal.</text>',
    ]
    for index, (year, slug, role) in enumerate(((dry, dry_slug, "Ano classificado como seco"), (following, following_slug, "Ano seguinte"))):
        x = x_positions[index]
        png = base64.b64encode(panels[slug].read_bytes()).decode("ascii")
        pieces.extend([
            f'<text x="{x + 120}" y="205" class="panel">{year} · {role}</text>',
            f'<image href="data:image/png;base64,{png}" x="{x}" y="{map_y}" width="{panel_width}" height="{panel_width}" preserveAspectRatio="none"/>',
            f'<text x="{x + 65}" y="{map_y + map_size + 38}" class="tick">WGS 84 · graus decimais</text>',
            f'<text x="{x + 350}" y="{map_y + map_size + 38}" class="tick">Janela local, não limite municipal</text>',
        ])
    pieces.append('<text x="80" y="1305" class="panel">Legenda cartográfica · NDVI adimensional</text>')
    labels = ("[-1, 0)", "[0, 0.2)", "[0.2, 0.4)", "[0.4, 0.6)", "[0.6, 0.8)", "[0.8, 1]", "Sem dados")
    for i, ((_, color), label) in enumerate(zip(CLASS_TABLE, labels)):
        col, row = i % 4, i // 4
        lx = 100 + col * 565
        ly = 1370 + row * 72
        pieces.append(f'<rect x="{lx}" y="{ly - 25}" width="40" height="36" fill="{color}" stroke="#555"/>')
        pieces.append(f'<text x="{lx + 58}" y="{ly + 2}" class="legend">{html.escape(label)}</text>')
    pieces.extend([
        '<text x="80" y="1510" class="note">Cada painel mostra o máximo anual por pixel das composições MOD13Q1 válidas, mascaradas por pixel_reliability 0/1.</text>',
        '<text x="80" y="1550" class="note">Grade de saída: WGS 84 geográfico (EPSG:4326), 0,002°; reamostragem por vizinho mais próximo. Extensão retangular, não limite municipal.</text>',
        '<text x="80" y="1590" class="note">* Barra de 5 km aproximada no centro da grade (~5,17° S); coordenadas transformadas conforme pipeline local R1344. Sem validação geodésica independente.</text>',
        '<text x="80" y="1630" class="note">Fonte: raster MOD13Q1 local; chuva de referência: CHIRPS v3.0 local, regra p20 de 1991–2020. Sem atribuição de mecanismo ou causalidade.</text>',
        '<text x="80" y="1670" class="note">Atribuição da base didática do projeto: Ujaval Gandhi · Spatial Thoughts · CC BY 4.0 · obra derivada, sem endosso.</text>',
        '<text x="80" y="1710" class="note">Limite: intervalos de visualização sem validação ecológica ou de uso/cobertura; não são categorias ecológicas.</text>',
        '</svg>',
    ])
    return "\n".join(pieces) + "\n"


def build() -> dict:
    FIGURES.mkdir(parents=True, exist_ok=True)
    panel_paths: dict[str, Path] = {}
    panel_records: dict[str, dict] = {}
    for _, _, dry_slug, next_slug in PAIRS:
        for slug in (dry_slug, next_slug):
            if slug not in panel_paths:
                panel_paths[slug], panel_records[slug] = render_panel(slug)
    map_records = []
    for dry, following, dry_slug, next_slug in PAIRS:
        svg_path = FIGURES / f"mapa_par_{dry}_{following}_r1359.svg"
        svg_path.write_text(svg_map((dry, following, dry_slug, next_slug), panel_paths), encoding="utf-8")
        map_records.append({
            "id": f"pair_{dry}_{following}",
            "path": str(svg_path.relative_to(HERE)),
            "sha256": sha(svg_path),
            "width_px": 2400,
            "height_px": 1780,
            "year": dry,
            "following_year": following,
            "title": f"NDVI em Crateús–CE: {dry} e {following}",
            "role": "par descritivo seco→seguinte, sem inferência causal",
            "legend": {"units": "NDVI adimensional", "classes": [{"interval": label, "color": color} for label, color in CLASS_TABLE[:6]], "no_data": {"label": "Sem dados", "color": CLASS_TABLE[6][1]}},
            "source": SOURCE_NOTE,
            "crs": CRS,
            "grid_resolution_degrees": 0.002,
            "scale_bar": {"distance_km": 5, "method": "aproximada no centro da grade (~5,17° S) com passo da grade geográfica", "independently_validated": False},
            "attribution": ATTRIBUTION,
            "panels": [panel_records[dry_slug], panel_records[next_slug]],
        })
    manifest = {
        "spec_id": SPEC_ID,
        "generated_by": "build_maps_r1359.py",
        "generated_at": "2026-11-29",
        "new_geospatial_downloads": False,
        "externally_validated": False,
        "input_map_manifest": "maps/maps_manifest.json",
        "input_map_manifest_sha256": sha(SOURCE_MAPS / "maps_manifest.json"),
        "source_rasters": {str((SOURCE_MAPS / f"ndvi_{slug}.tif").relative_to(DATA)): sha(SOURCE_MAPS / f"ndvi_{slug}.tif") for slug in panel_paths},
        "maps": map_records,
        "attribution": ATTRIBUTION,
        "limitations": [
            "O aumento dos painéis é nearest-neighbour e não aumenta a resolução analítica.",
            "Intervalos NDVI são simbologia de visualização, sem validação ecológica.",
            "O mapa é uma janela local, não um mapa de limite municipal.",
            "A barra de escala é aproximada no centro da grade; precisão geodésica não foi conferida independentemente.",
            "A grade e o footprint não resolvem a discrepância espacial documentada em R1353.",
        ],
    }
    manifest_path = HERE / "map_manifest_r1359.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    result = build()
    print(json.dumps({"spec_id": result["spec_id"], "maps": len(result["maps"]), "manifest": str(HERE / "map_manifest_r1359.json")}, ensure_ascii=False))

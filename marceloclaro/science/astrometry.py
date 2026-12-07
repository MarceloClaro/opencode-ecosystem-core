"""Astrometria reproduzível de recortes locais contra catálogo local.

A detecção é deliberadamente simples: pico local, isolamento e centroide em uma
janela pequena. Não é fotometria, deblending ou uma solução WCS ajustada.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

import numpy as np


def _robust_background(image: np.ndarray) -> tuple[np.ndarray, float, float]:
    array = np.asarray(image, dtype=float)
    if array.ndim != 2 or array.size == 0:
        raise ValueError("Imagem deve ser uma matriz 2-D não vazia")
    finite = np.isfinite(array)
    if int(finite.sum()) < 100:
        raise ValueError("Imagem sem pixels finitos suficientes")
    values = array[finite]
    background = float(np.median(values))
    sigma = 1.4826 * float(np.median(np.abs(values - background)))
    if not math.isfinite(sigma) or sigma <= 0.0:
        # MAD pode ser zero em imagens quantizadas; a dispersão robusta por
        # percentis é um fallback medido, nunca uma permissão para sigma zero.
        sigma = float((np.percentile(values, 84.1344746) - np.percentile(values, 15.8655254)) / 2.0)
    if not math.isfinite(sigma) or sigma <= 0.0:
        raise ValueError("Não foi possível estimar ruído positivo e finito")
    filled = np.where(finite, array, background)
    return filled, background, sigma


def detect_stars(
    image: Any,
    *,
    nsigma: float = 10.0,
    peak_window_px: int = 5,
    centroid_half_window_px: int = 3,
    edge_margin_px: int = 8,
    isolation_radius_px: int = 7,
    isolation_peak_ratio: float = 0.15,
) -> np.ndarray:
    """Retorna centroides (x,y) origem-0 de picos isolados, sem ajustar WCS."""
    filled, background, sigma = _robust_background(np.asarray(image, dtype=float))
    for value, name in ((nsigma, "nsigma"), (isolation_peak_ratio, "isolation_peak_ratio")):
        if not math.isfinite(float(value)) or float(value) <= 0.0:
            raise ValueError(f"{name} deve ser positivo e finito")
    for value, name in (
        (peak_window_px, "peak_window_px"),
        (centroid_half_window_px, "centroid_half_window_px"),
        (edge_margin_px, "edge_margin_px"),
        (isolation_radius_px, "isolation_radius_px"),
    ):
        if type(value) is not int or value < 0:
            raise ValueError(f"{name} deve ser inteiro não negativo")
    if peak_window_px < 1 or peak_window_px % 2 == 0:
        raise ValueError("peak_window_px deve ser ímpar e positivo")
    residual = filled - background
    height, width = residual.shape
    radius = peak_window_px // 2
    local_maximum = np.full(residual.shape, -np.inf)
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            ys = slice(max(0, dy), min(height, height + dy))
            xs = slice(max(0, dx), min(width, width + dx))
            yd = slice(max(0, -dy), min(height, height - dy))
            xd = slice(max(0, -dx), min(width, width - dx))
            local_maximum[yd, xd] = np.maximum(local_maximum[yd, xd], residual[ys, xs])
    candidates = np.argwhere((residual == local_maximum) & (residual > nsigma * sigma))
    # Argwhere é (y,x); rejeição de borda antes de qualquer centroide.
    margin = edge_margin_px
    candidates = [
        (int(y), int(x))
        for y, x in candidates
        if margin <= x < width - margin and margin <= y < height - margin
    ]
    candidates.sort(key=lambda yx: (-residual[yx[0], yx[1]], yx[0], yx[1]))
    # O isolamento é mútuo: em um blend, não se escolhe arbitrariamente o pico
    # mais brilhante; ambos são excluídos da referência astrométrica.
    isolated: list[tuple[int, int]] = []
    for y, x in candidates:
        if any(
            (other_y, other_x) != (y, x)
            and (x - other_x) ** 2 + (y - other_y) ** 2 <= isolation_radius_px**2
            and residual[other_y, other_x] >= isolation_peak_ratio * residual[y, x]
            for other_y, other_x in candidates
        ):
            continue
        isolated.append((y, x))
    centroids = []
    half = centroid_half_window_px
    for y, x in isolated:
        y0, y1 = max(0, y - half), min(height, y + half + 1)
        x0, x1 = max(0, x - half), min(width, x + half + 1)
        window = residual[y0:y1, x0:x1]
        weights = np.clip(window, 0.0, None)
        total = float(weights.sum())
        if total <= 0.0 or not math.isfinite(total):
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        cx = float((weights * xx).sum() / total)
        cy = float((weights * yy).sum() / total)
        if math.isfinite(cx) and math.isfinite(cy):
            centroids.append((cx, cy))
    if not centroids:
        return np.empty((0, 2), dtype=float)
    return np.asarray(sorted(centroids), dtype=float)


def propagate_proper_motion(
    ra_deg: Any,
    dec_deg: Any,
    pmra_mas_year: Any,
    pmdec_mas_year: Any,
    from_epoch_year: float,
    to_epoch_year: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Propagação linear; pmra é a componente já multiplicada por cos(dec)."""
    ra = np.asarray(ra_deg, dtype=float)
    dec = np.asarray(dec_deg, dtype=float)
    pmra = np.asarray(pmra_mas_year, dtype=float)
    pmdec = np.asarray(pmdec_mas_year, dtype=float)
    dt = float(to_epoch_year) - float(from_epoch_year)
    if not math.isfinite(dt):
        raise ValueError("Épocas devem ser finitas")
    if np.any(np.isfinite(dec) & (np.abs(dec) > 90.0)):
        raise ValueError("Declinação fora de [-90, 90] graus")
    cosine = np.cos(np.radians(dec))
    if np.any(np.isfinite(dec) & (np.abs(cosine) < 1e-12)):
        raise ValueError("Propagação linear em RA é mal condicionada no polo exato")
    # Gaia pmra é mu_alpha* = d(alpha)/dt * cos(delta), não d(alpha)/dt.
    return ra + pmra * dt / (3_600_000.0 * cosine), dec + pmdec * dt / 3_600_000.0


def _separation_arcsec(ra1: Any, dec1: Any, ra2: Any, dec2: Any) -> np.ndarray:
    a1, d1 = np.radians(ra1), np.radians(dec1)
    a2, d2 = np.radians(ra2), np.radians(dec2)
    da = a1[..., None] - a2[..., None, :]
    sin_d1, cos_d1 = np.sin(d1)[..., None], np.cos(d1)[..., None]
    sin_d2, cos_d2 = np.sin(d2)[..., None, :], np.cos(d2)[..., None, :]
    cosine = sin_d1 * sin_d2 + cos_d1 * cos_d2 * np.cos(da)
    sine = np.sqrt((cos_d2 * np.sin(da)) ** 2 + (cos_d1 * sin_d2 - sin_d1 * cos_d2 * np.cos(da)) ** 2)
    return np.degrees(np.arctan2(sine, cosine)) * 3600.0


def match_mutual_nearest(
    ra1_deg: Any,
    dec1_deg: Any,
    ra2_deg: Any,
    dec2_deg: Any,
    *,
    radius_arcsec: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pares mutuamente mais próximos dentro do raio, sem solução ambígua."""
    ra1, dec1 = np.asarray(ra1_deg, dtype=float), np.asarray(dec1_deg, dtype=float)
    ra2, dec2 = np.asarray(ra2_deg, dtype=float), np.asarray(dec2_deg, dtype=float)
    if ra1.shape != dec1.shape or ra2.shape != dec2.shape:
        raise ValueError("Vetores de coordenadas incompatíveis")
    if not math.isfinite(radius_arcsec) or radius_arcsec <= 0.0:
        raise ValueError("Raio de correspondência deve ser positivo e finito")
    if ra1.size == 0 or ra2.size == 0:
        empty = np.empty(0, dtype=int)
        return empty, empty.copy(), np.empty(0, dtype=float)
    separations = _separation_arcsec(ra1, dec1, ra2, dec2)
    nearest_2 = np.argmin(separations, axis=1)
    nearest_1 = np.argmin(separations, axis=0)
    tie_tolerance = 1e-9  # arcsec: somente degenerescência numérica/geométrica
    pairs = []
    for index1, index2_raw in enumerate(nearest_2):
        index2 = int(index2_raw)
        distance = separations[index1, index2]
        row_tie = np.count_nonzero(separations[index1] <= distance + tie_tolerance) > 1
        column_tie = np.count_nonzero(separations[:, index2] <= distance + tie_tolerance) > 1
        if (
            nearest_1[index2] == index1 and distance <= radius_arcsec
            and not row_tie and not column_tie
        ):
            pairs.append((index1, index2))
    if not pairs:
        empty = np.empty(0, dtype=int)
        return empty, empty.copy(), np.empty(0, dtype=float)
    i1 = np.asarray([pair[0] for pair in pairs], dtype=int)
    i2 = np.asarray([pair[1] for pair in pairs], dtype=int)
    return i1, i2, separations[i1, i2]


def residual_statistics(dra_arcsec: Any, ddec_arcsec: Any) -> dict[str, Any]:
    """Medianas e MAD escalado; valores não finitos nunca são contados."""
    dra = np.asarray(dra_arcsec, dtype=float)
    ddec = np.asarray(ddec_arcsec, dtype=float)
    valid = np.isfinite(dra) & np.isfinite(ddec)
    dra, ddec = dra[valid], ddec[valid]
    if dra.size == 0:
        return {
            "n": 0,
            "median_dra_arcsec": math.nan,
            "median_ddec_arcsec": math.nan,
            "robust_sigma_dra_arcsec": math.nan,
            "robust_sigma_ddec_arcsec": math.nan,
        }
    median_ra, median_dec = float(np.median(dra)), float(np.median(ddec))
    return {
        "n": int(dra.size),
        "median_dra_arcsec": median_ra,
        "median_ddec_arcsec": median_dec,
        "robust_sigma_dra_arcsec": 1.4826 * float(np.median(np.abs(dra - median_ra))),
        "robust_sigma_ddec_arcsec": 1.4826 * float(np.median(np.abs(ddec - median_dec))),
    }


def measure_field(
    image: Any,
    wcs: Any,
    catalogue: Mapping[str, Any],
    analysis: Mapping[str, Any],
) -> dict[str, Any]:
    """Mede um campo com o WCS fornecido, sem corrigir o WCS pelos resíduos."""
    detection = dict(analysis["detection"])
    matching = dict(analysis["matching"])
    stars = detect_stars(image, **detection)
    if len(stars):
        measured_ra, measured_dec = wcs.all_pix2world(stars[:, 0], stars[:, 1], 0)
    else:
        measured_ra, measured_dec = np.empty(0), np.empty(0)
    i1, i2, separations = match_mutual_nearest(
        measured_ra,
        measured_dec,
        catalogue["ra"],
        catalogue["dec"],
        radius_arcsec=float(matching["radius_arcsec"]),
    )
    if i1.size:
        dra = (measured_ra[i1] - catalogue["ra"][i2] + 180.0) % 360.0 - 180.0
        dra *= np.cos(np.radians(catalogue["dec"][i2])) * 3600.0
        ddec = (measured_dec[i1] - catalogue["dec"][i2]) * 3600.0
    else:
        dra, ddec = np.empty(0), np.empty(0)
    result = residual_statistics(dra, ddec)
    result.update({
        "n_detected": len(stars),
        "n_catalogue": len(catalogue["ra"]),
        "n_matched": int(i1.size),
        "median_separation_arcsec": float(np.median(separations)) if separations.size else math.nan,
        "max_separation_arcsec": float(np.max(separations)) if separations.size else math.nan,
    })
    return result

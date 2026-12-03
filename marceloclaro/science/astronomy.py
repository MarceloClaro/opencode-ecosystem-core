"""Astronomia: leitura FITS e ida/volta da componente WCS celeste.

A amostra HST/WFPC2 é um arquivo FITS real aparado para teste. Avisos de
legado FITS são capturados e devolvidos no relatório, não ocultados.
"""
from __future__ import annotations

import warnings
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

from .provenance import sha256_file


def wcs_roundtrip(header: fits.Header, *, pixel_origin: int = 0) -> dict[str, Any]:
    """Converte cinco pixels para o céu e de volta na componente celestial."""
    if pixel_origin != 0:
        raise ValueError("Esta validação usa explicitamente origem de pixel 0")
    full_wcs = WCS(header)
    if not full_wcs.has_celestial:
        raise ValueError("Header sem WCS celeste")
    celestial = full_wcs.celestial
    width, height = int(header["NAXIS1"]), int(header["NAXIS2"])
    points = np.array([
        [0.0, 0.0],
        [width - 1.0, 0.0],
        [0.0, height - 1.0],
        [width - 1.0, height - 1.0],
        [(width - 1.0) / 2.0, (height - 1.0) / 2.0],
    ])
    world = celestial.all_pix2world(points, 0)
    back = celestial.all_world2pix(world, 0)
    error = float(np.max(np.abs(back - points)))
    if not np.isfinite(error):
        raise ValueError("Ida/volta WCS não finita")
    return {
        "has_celestial": True,
        "ctype": [str(value) for value in celestial.wcs.ctype],
        "crval": [float(value) for value in celestial.wcs.crval],
        "crpix": [float(value) for value in celestial.wcs.crpix],
        "pixel_origin": 0,
        "sample_count": len(points),
        "max_roundtrip_error_px": error,
    }


def inspect_fits(path: str | Path) -> dict[str, Any]:
    """Inspeciona o HDU primário e registra avisos do arquivo real."""
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(f"FITS ausente: {target}")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with fits.open(target, memmap=False) as hdus:
            if not hdus:
                raise ValueError("FITS sem HDUs")
            primary = hdus[0]
            if primary.data is None:
                raise ValueError("HDU primário sem dados")
            result = {
                "hdu_count": len(hdus),
                "shape": list(primary.data.shape),
                "dtype": str(primary.data.dtype),
                "telescope": primary.header.get("TELESCOP"),
                "instrument": primary.header.get("INSTRUME"),
                "wcs": wcs_roundtrip(primary.header),
                "sha256": sha256_file(target),
                "bytes": target.stat().st_size,
            }
    result["warnings"] = [
        f"{item.category.__name__}: {item.message}" for item in caught[:20]
    ]
    return result


def validate_real_fits(path: str | Path, expected: Mapping[str, Any]) -> dict[str, Any]:
    """Compara a amostra real aos controles declarados no manifesto."""
    result = inspect_fits(path)
    for field in ("hdu_count", "shape", "dtype", "telescope", "instrument"):
        if field in expected and result[field] != expected[field]:
            raise ValueError(f"FITS divergente em {field}: {result[field]} != {expected[field]}")
    wcs = result["wcs"]
    if expected.get("has_celestial") is not True or not wcs["has_celestial"]:
        raise ValueError("A referência deve ter WCS celeste")
    if "ctype" in expected and wcs["ctype"] != expected["ctype"]:
        raise ValueError("CTYPE WCS divergente")
    threshold = float(expected.get("max_roundtrip_error_px", 1e-6))
    if wcs["max_roundtrip_error_px"] >= threshold:
        raise ValueError("Erro WCS acima do limite declarado")
    return result

"""Geodados: inspeção de GeoTIFF, nodata e transformação CRS.

As funções não baixam dados. O caso real MODIS/Terra é uma imagem verdadeira
georreferenciada, não um produto físico de reflectância.
"""
from __future__ import annotations

import math
import os

os.environ.setdefault("PROJ_NETWORK", "OFF")

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from pyproj import Transformer
from pyproj.network import set_network_enabled

from .provenance import sha256_file

set_network_enabled(False)


def inspect_geotiff(path: str | Path) -> dict[str, Any]:
    """Lê metadados essenciais e exige GeoTIFF com CRS e limites válidos."""
    target = Path(path)
    if not target.is_file():
        raise FileNotFoundError(f"GeoTIFF ausente: {target}")
    with rasterio.open(target) as dataset:
        if dataset.driver != "GTiff":
            raise ValueError(f"Driver não suportado: {dataset.driver}")
        if dataset.crs is None:
            raise ValueError("GeoTIFF sem CRS")
        if dataset.width <= 0 or dataset.height <= 0 or dataset.count <= 0:
            raise ValueError("GeoTIFF com dimensões inválidas")
        bounds = [round(float(value), 6) for value in dataset.bounds]
        if not all(math.isfinite(value) for value in bounds):
            raise ValueError("Limites geográficos não finitos")
        alpha_min = alpha_max = None
        colorinterp = [item.name for item in dataset.colorinterp]
        if len(colorinterp) >= 4 and colorinterp[3] == "alpha":
            alpha = dataset.read(4)
            alpha_min, alpha_max = float(alpha.min()), float(alpha.max())
            if not math.isfinite(alpha_min) or not math.isfinite(alpha_max):
                raise ValueError("Banda alfa contém valores não finitos")
        raw_nodata = dataset.nodata
        if raw_nodata is None:
            nodata = None
        else:
            try:
                nodata = float(raw_nodata) if math.isfinite(float(raw_nodata)) else str(raw_nodata)
            except (TypeError, ValueError):
                nodata = str(raw_nodata)
        return {
            "driver": dataset.driver,
            "width": int(dataset.width),
            "height": int(dataset.height),
            "count": int(dataset.count),
            "crs": dataset.crs.to_string(),
            "bounds": bounds,
            "transform": [float(value) for value in tuple(dataset.transform)[:6]],
            "dtypes": list(dataset.dtypes),
            "colorinterp": colorinterp,
            "nodata": nodata,
            "alpha_min": alpha_min,
            "alpha_max": alpha_max,
            "sha256": sha256_file(target),
            "bytes": target.stat().st_size,
        }


def validate_real_geotiff(path: str | Path, expected: Mapping[str, Any]) -> dict[str, Any]:
    """Compara a leitura real com os controles publicados no manifesto."""
    required = {"driver", "crs", "width", "height", "count", "bounds", "alpha_min", "alpha_max"}
    if not isinstance(expected, Mapping):
        raise TypeError("Controles GeoTIFF esperados devem ser um objeto")
    missing = required - set(expected)
    unknown = set(expected) - required
    if missing:
        raise ValueError(f"Campos obrigatórios ausentes: {sorted(missing)}")
    if unknown:
        raise ValueError(f"Chave esperada desconhecida: {sorted(unknown)}")
    result = inspect_geotiff(path)
    for field in sorted(required - {"bounds"}):
        if field in expected and result[field] != expected[field]:
            raise ValueError(
                f"GeoTIFF divergente em {field}: {result[field]} != {expected[field]}"
            )
    if "bounds" in expected:
        expected_bounds = [round(float(value), 6) for value in expected["bounds"]]
        if result["bounds"] != expected_bounds:
            raise ValueError("GeoTIFF com limites divergentes")
    return result


def masked_raster_summary(values: Any, nodata: float) -> dict[str, Any]:
    """Resumo de pixels válidos; ausência total de dados é erro explícito."""
    array = np.asarray(values)
    if array.size == 0:
        raise ValueError("Raster vazio")
    masked = np.ma.masked_invalid(np.ma.masked_equal(array, nodata))
    valid_count = int(masked.count())
    if valid_count == 0:
        raise ValueError("Não há pixels válidos após aplicar nodata")
    return {
        "valid_count": valid_count,
        "nodata_count": int(array.size - valid_count),
        "valid_mean": float(masked.mean()),
        "valid_min": float(masked.min()),
        "valid_max": float(masked.max()),
    }


def transform_point(
    longitude: float,
    latitude: float,
    source_epsg: int = 4326,
    target_epsg: int = 3857,
) -> dict[str, Any]:
    """Transforma um ponto e retorna o erro da ida/volta em graus."""
    for value, name in ((longitude, "longitude"), (latitude, "latitude")):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{name} deve ser numérica")
        if not math.isfinite(float(value)):
            raise ValueError(f"{name} deve ser finita")
    if not -180.0 <= float(longitude) <= 180.0:
        raise ValueError("longitude fora de [-180, 180]")
    if not -90.0 <= float(latitude) <= 90.0:
        raise ValueError("latitude fora de [-90, 90]")
    if type(source_epsg) is not int or type(target_epsg) is not int:
        raise ValueError("EPSG deve ser inteiro")
    forward = Transformer.from_crs(source_epsg, target_epsg, always_xy=True)
    backward = Transformer.from_crs(target_epsg, source_epsg, always_xy=True)
    x, y = forward.transform(float(longitude), float(latitude))
    lon_back, lat_back = backward.transform(x, y)
    if not all(math.isfinite(float(value)) for value in (x, y, lon_back, lat_back)):
        raise ValueError("Transformação CRS produziu valor não finito")
    return {
        "source_crs": f"EPSG:{source_epsg}",
        "target_crs": f"EPSG:{target_epsg}",
        "input_lon_lat": [float(longitude), float(latitude)],
        "projected": [float(x), float(y)],
        "roundtrip": [float(lon_back), float(lat_back)],
        "roundtrip_error_deg": float(max(
            abs(lon_back - longitude), abs(lat_back - latitude)
        )),
    }

"""Órbitas keplerianas de dois corpos e consistência com campos JPL/SBDB.

Não há integração de perturbações, SPICE, ajuste observacional ou efeméride.
A tolerância para Ceres reflete os campos arredondados publicados pela API.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from astropy import units as u
from astropy.constants.iau2015 import GM_sun

AU_KM = u.au.to(u.km)
GM_SUN_IAU2015_KM3_S2 = GM_sun.to_value(u.km**3 / u.s**2)


def _finite_number(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise TypeError(f"{name} deve ser numérica")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} deve ser numérica") from exc
    if not math.isfinite(number):
        raise ValueError(f"{name} deve ser finita")
    return number


@dataclass(frozen=True)
class KeplerianOrbit:
    """Órbita elíptica heliocêntrica idealizada, sem efeméride."""

    semi_major_axis_au: float
    eccentricity: float
    mu_km3_s2: float = GM_SUN_IAU2015_KM3_S2

    def __post_init__(self) -> None:
        a = _finite_number(self.semi_major_axis_au, "semieixo maior")
        e = _finite_number(self.eccentricity, "excentricidade")
        mu = _finite_number(self.mu_km3_s2, "GM")
        if a <= 0:
            raise ValueError("semieixo maior deve ser positivo")
        if not 0 <= e < 1:
            raise ValueError("excentricidade deve satisfazer 0 <= e < 1")
        if mu <= 0:
            raise ValueError("GM deve ser positivo")

    @property
    def period_days(self) -> float:
        a_km = float(self.semi_major_axis_au) * AU_KM
        return 2 * math.pi * math.sqrt(a_km**3 / float(self.mu_km3_s2)) / 86400.0

    @property
    def perihelion_au(self) -> float:
        return float(self.semi_major_axis_au) * (1 - float(self.eccentricity))

    @property
    def aphelion_au(self) -> float:
        return float(self.semi_major_axis_au) * (1 + float(self.eccentricity))

    @property
    def mean_motion_deg_per_day(self) -> float:
        return 360.0 / self.period_days


def extract_sbdb_elements(record: Mapping[str, Any]) -> dict[str, Any]:
    """Extrai campos necessários de uma resposta SBDB, sem buscar na rede."""
    if not isinstance(record, Mapping):
        raise TypeError("Resposta SBDB deve ser um objeto")
    obj = record.get("object")
    orbit = record.get("orbit")
    if not isinstance(obj, Mapping) or not isinstance(orbit, Mapping):
        raise TypeError("Resposta SBDB sem object/orbit")
    elements = orbit.get("elements")
    if not isinstance(elements, list):
        raise TypeError("Resposta SBDB sem elementos orbitais")
    if not elements:
        raise ValueError("Resposta SBDB sem elementos orbitais")
    values: dict[str, float] = {}
    for item in elements:
        if isinstance(item, Mapping) and item.get("name") in {"a", "e", "q", "ad", "per", "n"}:
            values[str(item["name"])] = _finite_number(item.get("value"), str(item["name"]))
    missing = {"a", "e", "q", "ad", "per", "n"} - set(values)
    if missing:
        raise ValueError(f"Elementos SBDB ausentes: {sorted(missing)}")
    for field in ("per", "n"):
        if values[field] <= 0:
            raise ValueError(f"{field} deve ser positivo")
    fullname = obj.get("fullname")
    orbit_id = orbit.get("orbit_id")
    if not isinstance(fullname, str) or not fullname or not isinstance(orbit_id, str):
        raise ValueError("Objeto/orbit_id SBDB inválidos")
    return {"object": fullname, "orbit_id": orbit_id, "values": values}


def validate_sbdb_consistency(
    record: Mapping[str, Any],
    *,
    period_relative_tolerance: float = 0.005,
    q_ad_tolerance_au: float = 0.002,
    mean_motion_relative_tolerance: float = 0.005,
) -> dict[str, Any]:
    """Verifica consistência aproximada, não ajusta uma órbita aos dados."""
    extracted = extract_sbdb_elements(record)
    values = extracted["values"]
    orbit = KeplerianOrbit(values["a"], values["e"])
    computed_period = orbit.period_days
    reference_period = values["per"]
    period_error = abs(computed_period / reference_period - 1)
    q_error = abs(values["q"] - orbit.perihelion_au)
    ad_error = abs(values["ad"] - orbit.aphelion_au)
    mean_motion_error = abs(orbit.mean_motion_deg_per_day / values["n"] - 1)
    tolerances = {
        "period_relative": _finite_number(period_relative_tolerance, "tolerância de período"),
        "q_ad_au": _finite_number(q_ad_tolerance_au, "tolerância q/ad"),
        "mean_motion_relative": _finite_number(
            mean_motion_relative_tolerance, "tolerância de movimento médio"
        ),
    }
    if any(value <= 0 for value in tolerances.values()):
        raise ValueError("Tolerâncias devem ser positivas")
    passed = (
        period_error < tolerances["period_relative"]
        and q_error <= tolerances["q_ad_au"]
        and ad_error <= tolerances["q_ad_au"]
        and mean_motion_error < tolerances["mean_motion_relative"]
    )
    return {
        "object": extracted["object"],
        "orbit_id": extracted["orbit_id"],
        "model": "two_body_keplerian",
        "a_au": values["a"],
        "eccentricity": values["e"],
        "computed_period_days": computed_period,
        "reference_period_days": reference_period,
        "period_relative_error": period_error,
        "computed_perihelion_au": orbit.perihelion_au,
        "computed_aphelion_au": orbit.aphelion_au,
        "q_error_au": q_error,
        "ad_error_au": ad_error,
        "computed_mean_motion_deg_per_day": orbit.mean_motion_deg_per_day,
        "reference_mean_motion_deg_per_day": values["n"],
        "mean_motion_relative_error": mean_motion_error,
        "tolerances": tolerances,
        "within_tolerance": passed,
        "external_validation": False,
        "scientific_validation": False,
        "limitations": [
            "Campos SBDB estão arredondados; a comparação é de consistência aproximada.",
            "As tolerâncias são específicas deste artefato; outros registros exigem precisão ou σ próprios.",
            "Modelo plano de dois corpos, sem inclinação, perturbações ou observador.",
            "Não é ajuste orbital, solução de efeméride ou validação científica independente.",
        ],
    }

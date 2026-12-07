"""Mecânica kepleriana em dupla precisão, sem efeméride ou perturbações.

Unidades: au, dia e grau na interface; radiano internamente. O referencial dos
elementos é o mesmo do vetor de estado fornecido pelo chamador. Nada aqui abre
rede ou consulta kernels SPICE.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

AU_M = 149_597_870_700.0
DAY_S = 86_400.0
# IAU 2015 Resolution B3: valor nominal, não uma massa solar medida pelo Core.
GM_SUN_IAU2015_M3_S2 = 1.3271244e20
GM_SUN_AU3_D2 = GM_SUN_IAU2015_M3_S2 * DAY_S**2 / AU_M**3
_TAU = 2.0 * math.pi
_DEGENERATE_EPS = 1e-12


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise TypeError(f"{name} deve ser numérico")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} deve ser numérico") from exc
    if not math.isfinite(number):
        raise ValueError(f"{name} deve ser finito")
    return number


def kepler_E(mean_anomaly: float, eccentricity: float) -> float:
    """Resolve E - e sin(E) = M por Newton com bracketing garantido.

    A redução de M preserva o número de voltas. Para alta excentricidade, cada
    passo fora do intervalo é substituído por bisseção; não há convergência
    presumida nem tolerância infinita.
    """
    mean = _finite(mean_anomaly, "anomalia média")
    e = _finite(eccentricity, "excentricidade")
    if not 0.0 <= e < 1.0:
        raise ValueError("A equação elíptica de Kepler exige 0 <= e < 1")
    turns = math.floor((mean + math.pi) / _TAU)
    reduced = mean - turns * _TAU  # [-pi, pi)
    if reduced == 0.0 or e == 0.0:
        return reduced + turns * _TAU
    sign = -1.0 if reduced < 0.0 else 1.0
    target = abs(reduced)
    low, high = 0.0, math.pi
    estimate = min(math.pi, max(0.0, target + e * math.sin(target)))
    for _ in range(100):
        residual = estimate - e * math.sin(estimate) - target
        if residual > 0.0:
            high = estimate
        else:
            low = estimate
        derivative = 1.0 - e * math.cos(estimate)
        step = residual / derivative
        candidate = estimate - step
        if not low <= candidate <= high or not math.isfinite(candidate):
            candidate = 0.5 * (low + high)
        if abs(candidate - estimate) <= 2e-15 * max(1.0, abs(estimate)):
            estimate = candidate
            break
        estimate = candidate
    else:
        raise ArithmeticError("Resolvedor de Kepler não convergiu")
    if abs(estimate - e * math.sin(estimate) - target) > 1e-12:
        raise ArithmeticError("Resíduo da equação de Kepler acima de 1e-12 rad")
    return sign * estimate + turns * _TAU


def state_from_elements(
    *,
    a_au: float,
    e: float,
    inc_deg: float,
    node_deg: float,
    argp_deg: float,
    mean_anomaly_deg: float,
    epoch_jd: float,
    jd: float,
    mu_au3_d2: float = GM_SUN_AU3_D2,
) -> tuple[np.ndarray, np.ndarray]:
    """Propaga elementos osculantes por dois corpos até `jd` (mesma escala TDB)."""
    a = _finite(a_au, "semieixo maior")
    eccentricity = _finite(e, "excentricidade")
    inc = math.radians(_finite(inc_deg, "inclinação"))
    node = math.radians(_finite(node_deg, "nó ascendente"))
    argp = math.radians(_finite(argp_deg, "argumento do periélio"))
    mean0 = math.radians(_finite(mean_anomaly_deg, "anomalia média"))
    epoch = _finite(epoch_jd, "época")
    instant = _finite(jd, "instante")
    mu = _finite(mu_au3_d2, "GM")
    if a <= 0.0 or mu <= 0.0:
        raise ValueError("Semieixo maior e GM devem ser positivos")
    if not 0.0 <= eccentricity < 1.0:
        raise ValueError("Órbita elíptica exige 0 <= e < 1")
    mean_motion = math.sqrt(mu / a**3)
    eccentric_anomaly = kepler_E(mean0 + mean_motion * (instant - epoch), eccentricity)
    cos_e, sin_e = math.cos(eccentric_anomaly), math.sin(eccentric_anomaly)
    root = math.sqrt(1.0 - eccentricity**2)
    denominator = 1.0 - eccentricity * cos_e
    x = a * (cos_e - eccentricity)
    y = a * root * sin_e
    vx = -a * mean_motion * sin_e / denominator
    vy = a * mean_motion * root * cos_e / denominator

    co, so = math.cos(node), math.sin(node)
    ci, si = math.cos(inc), math.sin(inc)
    cw, sw = math.cos(argp), math.sin(argp)
    p = np.array([co * cw - so * sw * ci, so * cw + co * sw * ci, sw * si])
    q = np.array([-co * sw - so * cw * ci, -so * sw + co * cw * ci, cw * si])
    return p * x + q * y, p * vx + q * vy


def _angle(vector: np.ndarray, p: np.ndarray, q: np.ndarray) -> float:
    return math.atan2(float(np.dot(vector, q)), float(np.dot(vector, p))) % _TAU


def elements_from_state(
    position: Any,
    velocity: Any,
    *,
    mu_au3_d2: float = GM_SUN_AU3_D2,
) -> dict[str, float]:
    """Inverte estado cartesiano em elementos elípticos.

    Órbitas circulares ou equatoriais recebem uma convenção explícita para os
    ângulos degenerados; a reconstrução do estado permanece bem definida.
    """
    mu = _finite(mu_au3_d2, "GM")
    if mu <= 0.0:
        raise ValueError("GM deve ser positivo")
    r = np.asarray(position, dtype=float)
    v = np.asarray(velocity, dtype=float)
    if r.shape != (3,) or v.shape != (3,) or not np.all(np.isfinite(r)) or not np.all(np.isfinite(v)):
        raise ValueError("Posição e velocidade devem ser vetores finitos de três componentes")
    radius = float(np.linalg.norm(r))
    speed2 = float(np.dot(v, v))
    if radius <= 0.0:
        raise ValueError("Posição nula não define órbita")
    h = np.cross(r, v)
    h_norm = float(np.linalg.norm(h))
    if h_norm <= 0.0:
        raise ValueError("Momento angular nulo não define elementos keplerianos")
    energy = 0.5 * speed2 - mu / radius
    if energy >= 0.0:
        raise ValueError("Somente órbitas ligadas (energia negativa) são suportadas")
    a = -mu / (2.0 * energy)
    eccentric_vector = np.cross(v, h) / mu - r / radius
    eccentricity = float(np.linalg.norm(eccentric_vector))
    if eccentricity >= 1.0 + 1e-12:
        raise ValueError("Estado não corresponde a uma elipse")
    eccentricity = min(eccentricity, 1.0 - 1e-15)
    h_hat = h / h_norm
    inc = math.acos(max(-1.0, min(1.0, float(h_hat[2]))))

    equatorial = abs(inc) < _DEGENERATE_EPS or abs(math.pi - inc) < _DEGENERATE_EPS
    if equatorial:
        inc = 0.0 if abs(inc) < _DEGENERATE_EPS else math.pi
        node = 0.0
        p = np.array([1.0, 0.0, 0.0])
        q = np.array([0.0, math.cos(inc), math.sin(inc)])
    else:
        node_vector = np.array([-h[1], h[0], 0.0])
        node = math.atan2(float(h[0]), float(-h[1])) % _TAU
        p = node_vector / np.linalg.norm(node_vector)
        q = np.cross(h_hat, p)

    circular = eccentricity < _DEGENERATE_EPS
    if circular:
        eccentricity = 0.0
        argp = 0.0
    else:
        argp = _angle(eccentric_vector, p, q)
    argument_latitude = _angle(r, p, q)
    true_anomaly = (argument_latitude - argp) % _TAU
    eccentric_anomaly = 2.0 * math.atan2(
        math.sqrt(max(0.0, 1.0 - eccentricity)) * math.sin(true_anomaly / 2.0),
        math.sqrt(1.0 + eccentricity) * math.cos(true_anomaly / 2.0),
    )
    mean = eccentric_anomaly - eccentricity * math.sin(eccentric_anomaly)
    return {
        "a_au": a,
        "e": eccentricity,
        "inc_deg": math.degrees(inc) % 360.0,
        "node_deg": math.degrees(node) % 360.0,
        "argp_deg": math.degrees(argp) % 360.0,
        "mean_anomaly_deg": math.degrees(mean) % 360.0,
    }


def mu_from_mean_motion(mean_motion_deg_day: float, a_au: float) -> float:
    """GM em au^3/dia^2 implícito em n^2 a^3 (n em grau/dia)."""
    n = math.radians(_finite(mean_motion_deg_day, "movimento médio"))
    a = _finite(a_au, "semieixo maior")
    if n <= 0.0 or a <= 0.0:
        raise ValueError("Movimento médio e semieixo devem ser positivos")
    return n * n * a**3

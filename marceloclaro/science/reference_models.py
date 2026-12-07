"""Modelos de referência independentes dos módulos operacionais R1430.

Inclui projeções Web Mercator/UTM, arco de meridiano, TAN e dois propagadores
orbitais. A finalidade é confrontar implementações, não substituir bibliotecas
geodésicas ou efemérides de produção.
"""
from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

import numpy as np

WGS84_A_M = 6_378_137.0
WGS84_INVERSE_FLATTENING = 298.257223563
UTM_K0 = 0.9996
UTM_FALSE_EASTING_M = 500_000.0

# Série de Krüger na forma de Karney (2011): termos explícitos até n^5, com
# alguns termos n^6. Não se afirma truncamento uniforme completo em n^6.
# Polinômios do termo constante ao n^6; alpha_j e beta_j começam em n^j.
_ALPHA_POLY = (
    (),
    (0.0, 1 / 2, -2 / 3, 5 / 16, 41 / 180, -127 / 288, 7891 / 37800),
    (0.0, 0.0, 13 / 48, -3 / 5, 557 / 1440, 281 / 630),
    (0.0, 0.0, 0.0, 61 / 240, -103 / 140, 15061 / 26880),
    (0.0, 0.0, 0.0, 0.0, 49561 / 161280, -179 / 168),
    (0.0, 0.0, 0.0, 0.0, 0.0, 34729 / 80640),
)
_BETA_POLY = (
    (),
    (0.0, 1 / 2, -2 / 3, 37 / 96, -1 / 360, -81 / 512, 96199 / 604800),
    (0.0, 0.0, 1 / 48, 1 / 15, -437 / 1440, 46 / 105),
    (0.0, 0.0, 0.0, 17 / 480, -37 / 840, -209 / 4480),
    (0.0, 0.0, 0.0, 0.0, 4397 / 161280, -11 / 504),
    (0.0, 0.0, 0.0, 0.0, 0.0, 4583 / 161280, -108847 / 3991680),
)


def _poly(coefficients: tuple[float, ...], n: float) -> float:
    result = 0.0
    for coefficient in reversed(coefficients):
        result = result * n + coefficient
    return result


def _ellipsoid(a: float, inverse_flattening: float) -> tuple[float, float, float, float]:
    if not math.isfinite(a) or not math.isfinite(inverse_flattening):
        raise ValueError("Elipsoide deve ser finito")
    if a <= 0.0 or inverse_flattening <= 1.0:
        raise ValueError("Elipsoide inválido")
    flattening = 1.0 / inverse_flattening
    n = flattening / (2.0 - flattening)
    e2 = flattening * (2.0 - flattening)
    rectifying_radius = a / (1.0 + n) * (1.0 + n**2 / 4.0 + n**4 / 64.0 + n**6 / 256.0)
    return n, e2, math.sqrt(e2), rectifying_radius


def _finite_array(values: Any, name: str) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{name} contém valor não finito")
    return array


def web_mercator_forward(
    longitude_deg: Any,
    latitude_deg: Any,
    *,
    a: float = WGS84_A_M,
) -> tuple[np.ndarray, np.ndarray]:
    """EPSG:3857 esférico, em metros; não é Mercator elipsoidal."""
    lon = _finite_array(longitude_deg, "longitude")
    lat = _finite_array(latitude_deg, "latitude")
    if np.any(np.abs(lon) > 180.0) or np.any(np.abs(lat) >= 90.0):
        raise ValueError("Web Mercator exige |lon| <= 180 e |lat| < 90 graus")
    if not math.isfinite(a) or a <= 0.0:
        raise ValueError("Raio deve ser positivo e finito")
    lam = np.radians(lon)
    phi = np.radians(lat)
    return a * lam, a * np.arctanh(np.sin(phi))


def web_mercator_inverse(
    x_m: Any,
    y_m: Any,
    *,
    a: float = WGS84_A_M,
) -> tuple[np.ndarray, np.ndarray]:
    x = _finite_array(x_m, "x")
    y = _finite_array(y_m, "y")
    if not math.isfinite(a) or a <= 0.0:
        raise ValueError("Raio deve ser positivo e finito")
    return np.degrees(x / a), np.degrees(np.arctan(np.sinh(y / a)))


def utm_forward(
    longitude_deg: Any,
    latitude_deg: Any,
    central_meridian_deg: Any,
    *,
    false_northing: Any = 0.0,
    k0: float = UTM_K0,
    a: float = WGS84_A_M,
    inverse_flattening: float = WGS84_INVERSE_FLATTENING,
) -> tuple[np.ndarray, np.ndarray]:
    """Transverse Mercator elipsoidal pela série truncada de Krüger."""
    lon = _finite_array(longitude_deg, "longitude")
    lat = _finite_array(latitude_deg, "latitude")
    lon0 = _finite_array(central_meridian_deg, "meridiano central")
    fn = _finite_array(false_northing, "falso norte")
    if np.any(np.abs(lat) > 90.0):
        raise ValueError("Latitude fora de [-90, 90]")
    if np.any(np.abs(lat) == 90.0):
        raise ValueError("Polos exatos estão fora do envelope UTM validado (-80 a 84 graus)")
    if not math.isfinite(k0) or k0 <= 0.0:
        raise ValueError("k0 deve ser positivo e finito")
    n, _, eccentricity, rectifying_radius = _ellipsoid(a, inverse_flattening)
    lam = np.radians((lon - lon0 + 180.0) % 360.0 - 180.0)
    phi = np.radians(lat)
    conformal_arg = np.arctanh(np.sin(phi)) - eccentricity * np.arctanh(eccentricity * np.sin(phi))
    xi0 = np.arctan2(np.sinh(conformal_arg), np.cos(lam))
    eta0 = np.arctanh(np.sin(lam) / np.cosh(conformal_arg))
    xi, eta = xi0.copy(), eta0.copy()
    for order in range(1, 6):
        coefficient = _poly(_ALPHA_POLY[order], n)
        xi += coefficient * np.sin(2 * order * xi0) * np.cosh(2 * order * eta0)
        eta += coefficient * np.cos(2 * order * xi0) * np.sinh(2 * order * eta0)
    return (
        UTM_FALSE_EASTING_M + k0 * rectifying_radius * eta,
        fn + k0 * rectifying_radius * xi,
    )


def utm_inverse(
    easting_m: Any,
    northing_m: Any,
    central_meridian_deg: Any,
    *,
    false_northing: Any = 0.0,
    k0: float = UTM_K0,
    a: float = WGS84_A_M,
    inverse_flattening: float = WGS84_INVERSE_FLATTENING,
) -> tuple[np.ndarray, np.ndarray]:
    easting = _finite_array(easting_m, "easting")
    northing = _finite_array(northing_m, "northing")
    lon0 = _finite_array(central_meridian_deg, "meridiano central")
    fn = _finite_array(false_northing, "falso norte")
    if not math.isfinite(k0) or k0 <= 0.0:
        raise ValueError("k0 deve ser positivo e finito")
    n, _, eccentricity, rectifying_radius = _ellipsoid(a, inverse_flattening)
    xi = (northing - fn) / (k0 * rectifying_radius)
    eta = (easting - UTM_FALSE_EASTING_M) / (k0 * rectifying_radius)
    xi0, eta0 = xi.copy(), eta.copy()
    for order in range(1, 6):
        coefficient = _poly(_BETA_POLY[order], n)
        xi0 -= coefficient * np.sin(2 * order * xi) * np.cosh(2 * order * eta)
        eta0 -= coefficient * np.cos(2 * order * xi) * np.sinh(2 * order * eta)
    chi = np.arcsin(np.clip(np.sin(xi0) / np.cosh(eta0), -1.0, 1.0))
    lam = np.arctan2(np.sinh(eta0), np.cos(xi0))
    # Inversão Newton-independentemente iterada da latitude conforme.
    phi = chi.copy()
    target = np.arctanh(np.sin(chi))
    for _ in range(20):
        residual = (
            np.arctanh(np.sin(phi)) - eccentricity * np.arctanh(eccentricity * np.sin(phi)) - target
        )
        derivative = (1.0 - eccentricity**2) / (np.cos(phi) * (1.0 - eccentricity**2 * np.sin(phi) ** 2))
        step = residual / derivative
        phi -= step
        if float(np.max(np.abs(step), initial=0.0)) < 2e-15:
            break
    lon = lon0 + np.degrees(lam)
    return (lon + 180.0) % 360.0 - 180.0, np.degrees(phi)


def meridian_arc_length(
    latitude1_deg: float,
    latitude2_deg: float,
    *,
    a: float = WGS84_A_M,
    inverse_flattening: float = WGS84_INVERSE_FLATTENING,
    gauss_legendre_order: int = 64,
) -> float:
    """Integral do raio de curvatura meridiano por quadratura Gauss-Legendre."""
    lat1 = float(latitude1_deg)
    lat2 = float(latitude2_deg)
    if not math.isfinite(lat1) or not math.isfinite(lat2) or abs(lat1) > 90 or abs(lat2) > 90:
        raise ValueError("Latitudes do arco devem ser finitas e estar em [-90, 90]")
    if type(gauss_legendre_order) is not int or gauss_legendre_order < 2:
        raise ValueError("Ordem da quadratura deve ser inteira >= 2")
    _, e2, _, _ = _ellipsoid(a, inverse_flattening)
    nodes, weights = np.polynomial.legendre.leggauss(gauss_legendre_order)
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    midpoint, half = 0.5 * (phi1 + phi2), 0.5 * (phi2 - phi1)
    phi = midpoint + half * nodes
    integrand = a * (1.0 - e2) / (1.0 - e2 * np.sin(phi) ** 2) ** 1.5
    return float(half * np.dot(weights, integrand))


def _tan_basis(crval: tuple[float, float]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    alpha, delta = np.radians(crval)
    center = np.array([np.cos(delta) * np.cos(alpha), np.cos(delta) * np.sin(alpha), np.sin(delta)])
    east = np.array([-np.sin(alpha), np.cos(alpha), 0.0])
    north = np.array([-np.sin(delta) * np.cos(alpha), -np.sin(delta) * np.sin(alpha), np.cos(delta)])
    return center, east, north


def tan_pix2world(
    x_px: Any,
    y_px: Any,
    *,
    crpix: tuple[float, float],
    crval: tuple[float, float],
    cd: Any,
) -> tuple[np.ndarray, np.ndarray]:
    """TAN em pixels origem-0, com CRPIX FITS origem-1 e LONPOLE=180."""
    x = _finite_array(x_px, "x")
    y = _finite_array(y_px, "y")
    matrix = _finite_array(cd, "CD")
    if matrix.shape != (2, 2) or abs(float(np.linalg.det(matrix))) < 1e-30:
        raise ValueError("Matriz CD deve ser 2x2 e invertível")
    pixel_offsets = np.stack((x - (crpix[0] - 1.0), y - (crpix[1] - 1.0)), axis=0)
    delta = np.einsum("ij,j...->i...", matrix, pixel_offsets)
    xi, eta = np.radians(delta[0]), np.radians(delta[1])
    center, east, north = _tan_basis(crval)
    vector = center + xi[..., None] * east + eta[..., None] * north
    longitude = np.degrees(np.arctan2(vector[..., 1], vector[..., 0])) % 360.0
    latitude = np.degrees(np.arctan2(vector[..., 2], np.hypot(vector[..., 0], vector[..., 1])))
    return longitude, latitude


def tan_world2pix(
    longitude_deg: Any,
    latitude_deg: Any,
    *,
    crpix: tuple[float, float],
    crval: tuple[float, float],
    cd: Any,
) -> tuple[np.ndarray, np.ndarray]:
    longitude = np.radians(_finite_array(longitude_deg, "longitude"))
    latitude = np.radians(_finite_array(latitude_deg, "latitude"))
    matrix = _finite_array(cd, "CD")
    if matrix.shape != (2, 2) or abs(float(np.linalg.det(matrix))) < 1e-30:
        raise ValueError("Matriz CD deve ser 2x2 e invertível")
    vector = np.stack(
        (
            np.cos(latitude) * np.cos(longitude),
            np.cos(latitude) * np.sin(longitude),
            np.sin(latitude) * np.ones_like(np.broadcast_arrays(longitude, latitude)[0]),
        ),
        axis=-1,
    )
    center, east, north = _tan_basis(crval)
    denominator = vector @ center
    if np.any(denominator <= 0.0):
        raise ValueError("TAN indefinida no hemisfério oposto ou no horizonte da projeção")
    xi = vector @ east / denominator
    eta = vector @ north / denominator
    degrees = np.degrees(np.stack((xi, eta), axis=0))
    pixels = np.einsum("ij,j...->i...", np.linalg.inv(matrix), degrees)
    return pixels[0] + crpix[0] - 1.0, pixels[1] + crpix[1] - 1.0


def tan_params_from_header(header: Mapping[str, Any]) -> dict[str, Any]:
    """Extrai somente TAN puro; rejeita distorções e convenções ambíguas."""
    ctype1, ctype2 = str(header.get("CTYPE1", "")), str(header.get("CTYPE2", ""))
    if not ctype1.startswith("RA---TAN") or not ctype2.startswith("DEC--TAN"):
        raise ValueError("Somente eixos RA---TAN/DEC--TAN são suportados")
    if ctype1 != "RA---TAN" or ctype2 != "DEC--TAN":
        raise ValueError("TAN com SIP ou sufixos não é admitido neste validador")
    if "LONPOLE" in header and abs(float(header["LONPOLE"]) - 180.0) > 1e-10:
        raise ValueError("Somente LONPOLE=180 é suportado")
    crpix = (float(header["CRPIX1"]), float(header["CRPIX2"]))
    crval = (float(header["CRVAL1"]), float(header["CRVAL2"]))
    if all(f"CD{i}_{j}" in header for i in (1, 2) for j in (1, 2)):
        cd = [[float(header[f"CD{i}_{j}"]) for j in (1, 2)] for i in (1, 2)]
    else:
        cdelt = (float(header["CDELT1"]), float(header["CDELT2"]))
        pc = [
            [float(header.get(f"PC{i}_{j}", 1.0 if i == j else 0.0)) for j in (1, 2)]
            for i in (1, 2)
        ]
        cd = [[pc[i - 1][j - 1] * cdelt[j - 1] for j in (1, 2)] for i in (1, 2)]
    return {"crpix": crpix, "crval": crval, "cd": cd}


def _stumpff(z: float) -> tuple[float, float]:
    # z = chi^2/a: positivo no ramo elíptico; negativo no hiperbólico.
    if z > 1e-6:
        root = math.sqrt(z)
        return (1.0 - math.cos(root)) / z, (root - math.sin(root)) / (root**3)
    if z < -1e-6:
        root = math.sqrt(-z)
        return (math.cosh(root) - 1.0) / (-z), (math.sinh(root) - root) / (root**3)
    c2 = 1 / 2 - z / 24 + z**2 / 720 - z**3 / 40320 + z**4 / 3628800
    c3 = 1 / 6 - z / 120 + z**2 / 5040 - z**3 / 362880 + z**4 / 39916800
    return c2, c3


def universal_propagate(
    position: Any,
    velocity: Any,
    dt_days: float,
    mu_au3_d2: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Variáveis universais com funções de Stumpff, somente para elipses."""
    r0 = np.asarray(position, dtype=float)
    v0 = np.asarray(velocity, dtype=float)
    if r0.shape != (3,) or v0.shape != (3,) or not np.all(np.isfinite(r0)) or not np.all(np.isfinite(v0)):
        raise ValueError("Estado inicial deve conter dois vetores finitos de três componentes")
    dt, mu = float(dt_days), float(mu_au3_d2)
    if not math.isfinite(dt) or not math.isfinite(mu) or mu <= 0.0:
        raise ValueError("dt deve ser finito e GM positivo e finito")
    if dt == 0.0:
        return r0.copy(), v0.copy()
    r0_norm = float(np.linalg.norm(r0))
    if r0_norm <= 0.0:
        raise ValueError("Posição inicial nula")
    sqrt_mu = math.sqrt(mu)
    radial_velocity = float(np.dot(r0, v0)) / sqrt_mu
    alpha = 2.0 / r0_norm - float(np.dot(v0, v0)) / mu
    if alpha <= 0.0:
        raise ValueError("Propagador universal deste validador aceita somente órbitas elípticas")
    h = np.cross(r0, v0)
    eccentric_vector = np.cross(v0, h) / mu - r0 / r0_norm
    eccentricity = float(np.linalg.norm(eccentric_vector))
    perihelion = float(np.dot(h, h)) / (mu * (1.0 + eccentricity))
    if perihelion <= 0.0:
        raise ValueError("Periélio não positivo")

    def equation(chi: float) -> tuple[float, float, float, float]:
        z = alpha * chi * chi
        c2, c3 = _stumpff(z)
        value = (
            radial_velocity * chi * chi * c2
            + (1.0 - alpha * r0_norm) * chi**3 * c3
            + r0_norm * chi
            - sqrt_mu * dt
        )
        radius = chi * chi * c2 + radial_velocity * chi * (1.0 - z * c3) + r0_norm * (1.0 - z * c2)
        return value, radius, c2, c3

    bound = sqrt_mu * dt / perihelion
    low, high = (0.0, bound) if dt > 0.0 else (bound, 0.0)
    f_low = equation(low)[0]
    f_high = equation(high)[0]
    if f_low * f_high > 0.0:
        raise ArithmeticError("Não foi possível delimitar a variável universal")
    chi = min(high, max(low, sqrt_mu * dt / r0_norm))
    for _ in range(200):
        value, radius, _, _ = equation(chi)
        if value > 0.0:
            high = chi
        else:
            low = chi
        if radius <= 0.0 or not math.isfinite(radius):
            candidate = 0.5 * (low + high)
        else:
            candidate = chi - value / radius
            if not low <= candidate <= high or not math.isfinite(candidate):
                candidate = 0.5 * (low + high)
        if abs(candidate - chi) <= 2e-15 * max(1.0, abs(chi)):
            chi = candidate
            break
        chi = candidate
    else:
        raise ArithmeticError("Propagador universal não convergiu")
    _, radius, c2, c3 = equation(chi)
    z = alpha * chi * chi
    f = 1.0 - chi * chi * c2 / r0_norm
    g = dt - chi**3 * c3 / sqrt_mu
    position_new = f * r0 + g * v0
    new_radius = float(np.linalg.norm(position_new))
    if new_radius <= 0.0 or not math.isfinite(new_radius):
        raise ArithmeticError("Propagação universal produziu posição inválida")
    fdot = sqrt_mu * chi * (z * c3 - 1.0) / (r0_norm * new_radius)
    gdot = 1.0 - chi * chi * c2 / new_radius
    velocity_new = fdot * r0 + gdot * v0
    if not np.all(np.isfinite(velocity_new)):
        raise ArithmeticError("Propagação universal produziu velocidade inválida")
    return position_new, velocity_new


def rk4_propagate(
    position: Any,
    velocity: Any,
    dt_days: float,
    mu_au3_d2: float,
    *,
    eta: float = 5e-4,
    max_steps: int = 2_000_000,
) -> tuple[np.ndarray, np.ndarray]:
    """RK4 clássico com passo local h = eta*sqrt(r^3/GM), sem perturbações."""
    state = [float(value) for value in position] + [float(value) for value in velocity]
    if len(state) != 6 or not all(math.isfinite(value) for value in state):
        raise ValueError("Estado inicial deve ter seis valores finitos")
    dt, mu = float(dt_days), float(mu_au3_d2)
    if not math.isfinite(dt) or not math.isfinite(mu) or mu <= 0.0 or not 0.0 < eta <= 0.1:
        raise ValueError("dt/GM/eta inválidos")
    remaining = dt
    steps = 0
    while abs(remaining) > 0.0:
        steps += 1
        if steps > max_steps:
            raise ArithmeticError("RK4 excedeu o orçamento de passos")
        x, y, z, vx, vy, vz = state
        radius = math.sqrt(x * x + y * y + z * z)
        if radius <= 0.0 or not math.isfinite(radius):
            raise ArithmeticError("RK4 atingiu raio inválido")
        natural_step = eta * math.sqrt(radius**3 / mu)
        step = math.copysign(min(natural_step, abs(remaining)), remaining)
        half = 0.5 * step

        def acceleration(px: float, py: float, pz: float) -> tuple[float, float, float]:
            rr = px * px + py * py + pz * pz
            factor = -mu / (rr * math.sqrt(rr))
            return factor * px, factor * py, factor * pz

        ax1, ay1, az1 = acceleration(x, y, z)
        k1 = (vx, vy, vz, ax1, ay1, az1)
        ax2, ay2, az2 = acceleration(x + half * k1[0], y + half * k1[1], z + half * k1[2])
        k2 = (vx + half * k1[3], vy + half * k1[4], vz + half * k1[5], ax2, ay2, az2)
        ax3, ay3, az3 = acceleration(x + half * k2[0], y + half * k2[1], z + half * k2[2])
        k3 = (vx + half * k2[3], vy + half * k2[4], vz + half * k2[5], ax3, ay3, az3)
        ax4, ay4, az4 = acceleration(x + step * k3[0], y + step * k3[1], z + step * k3[2])
        k4 = (vx + step * k3[3], vy + step * k3[4], vz + step * k3[5], ax4, ay4, az4)
        initial = (x, y, z, vx, vy, vz)
        state = [
            initial[index] + step / 6.0 * (k1[index] + 2.0 * k2[index] + 2.0 * k3[index] + k4[index])
            for index in range(6)
        ]
        if not all(math.isfinite(value) for value in state):
            raise ArithmeticError("RK4 produziu estado não finito")
        remaining -= step
        if abs(remaining) < 1e-12 * max(1.0, abs(dt)):
            remaining = 0.0
    return np.asarray(state[:3]), np.asarray(state[3:])

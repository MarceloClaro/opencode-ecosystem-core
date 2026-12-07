"""Validação offline contra referências independentes e protocolo registrado."""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import stat
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import numpy as np

from . import FRAMEWORK_VERSION
from .datasets import DATA_ROOT
from .ephemeris import (
    GM_SUN_AU3_D2,
    elements_from_state,
    mu_from_mean_motion,
    state_from_elements,
)
from .provenance import (
    load_json_file,
    safe_artifact_path,
    sha256_file,
    validate_validation_manifest_document,
)
from .refdata import (
    parse_gaia_csv,
    parse_horizons_elements,
    parse_horizons_vectors,
    parse_sbdb_fullprec,
)
from .reference_models import (
    meridian_arc_length,
    rk4_propagate,
    tan_params_from_header,
    tan_pix2world,
    tan_world2pix,
    universal_propagate,
    utm_forward,
    utm_inverse,
    web_mercator_forward,
    web_mercator_inverse,
)

VALIDATION_ROOT = DATA_ROOT / "validation"
REGISTERED_PROTOCOL_SHA256 = "6226767f93ec06fe43b33ca25bfb685beb34ce649eb97ca3a7e7212413c9ed0d"
_REQUIRED_PROTOCOL_DOMAINS = {"planetary", "astronomy", "geospatial"}


def load_protocol(root: str | Path = VALIDATION_ROOT) -> dict[str, Any]:
    protocol = load_json_file(Path(root) / "protocol.json")
    if type(protocol.get("schema_version")) is not int or protocol["schema_version"] != 1:
        raise ValueError("schema_version do protocolo deve ser 1")
    if not _REQUIRED_PROTOCOL_DOMAINS <= set(protocol):
        raise ValueError("Protocolo sem os três domínios científicos")
    for domain in sorted(_REQUIRED_PROTOCOL_DOMAINS):
        gates = protocol[domain].get("gates")
        if not isinstance(gates, Mapping) or not gates:
            raise ValueError(f"Gates ausentes em {domain}")
        for name, value in gates.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"Limiar não numérico: {name}")
            if not math.isfinite(value) or value <= 0.0:
                raise ValueError(f"Limiar deve ser finito e positivo: {name}")
    reproducibility = protocol.get("reproducibility", {}).get("gates", {})
    if reproducibility.get("R1_two_runs_identical_fingerprint") is not True:
        raise ValueError("Protocolo deve exigir reprodutibilidade R1")
    return protocol


def protocol_sha256(root: str | Path = VALIDATION_ROOT) -> str:
    return sha256_file(Path(root) / "protocol.json")


def load_validation_manifest(root: str | Path = VALIDATION_ROOT) -> dict[str, Any]:
    return validate_validation_manifest_document(load_json_file(Path(root) / "manifest.json"))


def _read_artifact(root: str | Path, artifact: Mapping[str, Any]) -> bytes:
    path = safe_artifact_path(root, artifact["local_path"])
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Artefato não é arquivo regular: {artifact['id']}")
        if info.st_size > 64 * 1024 * 1024:
            raise ValueError("Artefato de validação excede o limite de leitura")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            data = stream.read(64 * 1024 * 1024 + 1)
    finally:
        os.close(descriptor)
    if len(data) != artifact["bytes"] or len(data) != info.st_size:
        raise ValueError(f"Tamanho divergente: {artifact['id']}")
    if hashlib.sha256(data).hexdigest() != artifact["sha256"]:
        raise ValueError(f"SHA-256 divergente: {artifact['id']}")
    return data


def verify_validation_manifest(*, root: str | Path = VALIDATION_ROOT) -> dict[str, Any]:
    manifest = load_validation_manifest(root)
    checked = []
    for artifact in manifest["artifacts"]:
        data = _read_artifact(root, artifact)
        checked.append({"id": artifact["id"], "sha256": hashlib.sha256(data).hexdigest()})
    return {
        "ok": True,
        "artifact_count": len(checked),
        "artifacts": checked,
        "external_validation": False,
        "scientific_validation": False,
    }


def _artifact(manifest: Mapping[str, Any], kind: str, subject: str) -> Mapping[str, Any]:
    matches = [a for a in manifest["artifacts"] if a["kind"] == kind and a["subject"] == subject]
    if len(matches) != 1:
        raise ValueError(f"Referência ausente ou ambígua: {kind}/{subject}")
    return matches[0]


def _nearest(rows: list[dict[str, float]], jd: float) -> dict[str, float]:
    row = min(rows, key=lambda item: abs(item["jd"] - jd))
    if abs(row["jd"] - jd) > 1e-6:
        raise ValueError(f"Referência não contém o instante JD {jd}")
    return row


def load_planetary_object(root: str | Path, object_id: str) -> dict[str, Any]:
    manifest = load_validation_manifest(root)
    sbdb = parse_sbdb_fullprec(_read_artifact(root, _artifact(manifest, "sbdb_fullprec", object_id)))
    vectors = parse_horizons_vectors(_read_artifact(root, _artifact(manifest, "horizons_vectors", object_id)))
    element_rows = parse_horizons_elements(
        _read_artifact(root, _artifact(manifest, "horizons_elements", object_id))
    )
    epoch = sbdb["epoch_jd"]
    elements = _nearest(element_rows, epoch)
    vector = _nearest(vectors, epoch)
    return {
        "id": object_id,
        "epoch_jd": epoch,
        "sbdb": sbdb,
        "elements": elements,
        "element_rows": element_rows,
        "vector": vector,
        "vectors": vectors,
        "mu_au3_d2": mu_from_mean_motion(elements["mean_motion_deg_day"], elements["a_au"]),
    }


def _element_kwargs(elements: Mapping[str, float]) -> dict[str, float]:
    return {
        "a_au": elements["a_au"], "e": elements["e"], "inc_deg": elements["inc_deg"],
        "node_deg": elements["node_deg"], "argp_deg": elements["argp_deg"],
        "mean_anomaly_deg": elements["ma_deg"],
    }


def epoch_state_error(
    elements: Mapping[str, float],
    vector: Mapping[str, float],
    *,
    mu_au3_d2: float | None = None,
) -> dict[str, float]:
    mu = mu_au3_d2 or mu_from_mean_motion(elements["mean_motion_deg_day"], elements["a_au"])
    position, velocity = state_from_elements(
        **_element_kwargs(elements), epoch_jd=vector["jd"], jd=vector["jd"], mu_au3_d2=mu,
    )
    reference_position = np.array([vector["x"], vector["y"], vector["z"]])
    reference_velocity = np.array([vector["vx"], vector["vy"], vector["vz"]])
    return {
        "position_au": float(np.linalg.norm(position - reference_position)),
        "velocity_au_day": float(np.linalg.norm(velocity - reference_velocity)),
        "velocity_relative": float(np.linalg.norm(velocity - reference_velocity) / np.linalg.norm(reference_velocity)),
    }


def _angle_difference(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def _check(name: str, value: float, threshold: float, protocol_key: str, *, mode: str = "max") -> dict[str, Any]:
    finite = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
    passed = bool(finite and (value <= threshold if mode == "max" else value >= threshold))
    return {
        "name": name, "value": float(value), "threshold": float(threshold),
        "comparison": "<=" if mode == "max" else ">=", "protocol_key": protocol_key,
        "passed": passed,
    }


def _gate(identifier: str, checks: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "id": identifier,
        "passed": all(check["passed"] for check in checks),
        "check_count": len(checks),
        "checks": checks,
    }


def validate_planetary(root: str | Path, protocol: Mapping[str, Any]) -> dict[str, Any]:
    cfg = protocol["planetary"]
    limits = cfg["gates"]
    objects = {str(obj["id"]): load_planetary_object(root, str(obj["id"])) for obj in cfg["objects"]}
    output: dict[str, Any] = {}
    maxima = {key: 0.0 for key in (
        "epoch_position", "epoch_velocity", "universal", "rk4", "drift",
        "inverse_a", "inverse_e", "inverse_angles", "period", "motion", "q_ad",
    )}
    implied_gm = []
    eccentricities = []
    for oid, obj in objects.items():
        elements, epoch, mu = obj["elements"], obj["epoch_jd"], obj["mu_au3_d2"]
        implied_gm.append(mu)
        eccentricities.append(elements["e"])
        base = epoch_state_error(elements, obj["vector"], mu_au3_d2=mu)
        maxima["epoch_position"] = max(maxima["epoch_position"], base["position_au"])
        maxima["epoch_velocity"] = max(maxima["epoch_velocity"], base["velocity_relative"])
        propagation, universal_errors, rk4_errors = {}, {}, {}
        energy0 = math.nan
        h0 = math.nan
        drift = 0.0
        r0, v0 = state_from_elements(
            **_element_kwargs(elements), epoch_jd=epoch, jd=epoch, mu_au3_d2=mu,
        )
        energy0 = 0.5 * float(np.dot(v0, v0)) - mu / float(np.linalg.norm(r0))
        h0 = float(np.linalg.norm(np.cross(r0, v0)))
        for offset_raw in cfg["offsets_days"]:
            offset = float(offset_raw)
            reference = _nearest(obj["vectors"], epoch + offset)
            reference_position = np.array([reference["x"], reference["y"], reference["z"]])
            position, velocity = state_from_elements(
                **_element_kwargs(elements), epoch_jd=epoch, jd=epoch + offset, mu_au3_d2=mu,
            )
            propagation[str(offset_raw)] = float(np.linalg.norm(position - reference_position))
            universal_position, _ = universal_propagate(r0, v0, offset, mu)
            universal_errors[str(offset_raw)] = float(np.linalg.norm(universal_position - position))
            energy = 0.5 * float(np.dot(velocity, velocity)) - mu / float(np.linalg.norm(position))
            angular_momentum = float(np.linalg.norm(np.cross(position, velocity)))
            drift = max(
                drift,
                abs(energy / energy0 - 1.0),
                abs(angular_momentum / h0 - 1.0),
            )
        maxima["universal"] = max(maxima["universal"], max(universal_errors.values()))
        maxima["drift"] = max(maxima["drift"], drift)
        for offset_raw in cfg["rk4"]["offsets_days"]:
            offset = float(offset_raw)
            reference_position, _ = state_from_elements(
                **_element_kwargs(elements), epoch_jd=epoch, jd=epoch + offset, mu_au3_d2=mu,
            )
            integrated, _ = rk4_propagate(r0, v0, offset, mu, eta=float(cfg["rk4"]["eta"]))
            rk4_errors[str(offset_raw)] = float(np.linalg.norm(integrated - reference_position))
        maxima["rk4"] = max(maxima["rk4"], max(rk4_errors.values()))
        inverse_a = inverse_e = inverse_angles = 0.0
        # Elementos osculantes do Horizons só são comparáveis na época. Nas
        # demais épocas, invertemos estados da MESMA órbita kepleriana; comparar
        # com vetores perturbados mediria perturbação, não erro da inversão.
        inverse_inputs = []
        mean_motion_deg = math.degrees(math.sqrt(mu / elements["a_au"] ** 3))
        for vector in obj["vectors"]:
            own_position, own_velocity = state_from_elements(
                **_element_kwargs(elements), epoch_jd=epoch, jd=vector["jd"], mu_au3_d2=mu,
            )
            expected_mean = elements["ma_deg"] + mean_motion_deg * (vector["jd"] - epoch)
            inverse_inputs.append((own_position, own_velocity, expected_mean))
        inverse_inputs.append((
            np.array([obj["vector"]["x"], obj["vector"]["y"], obj["vector"]["z"]]),
            np.array([obj["vector"]["vx"], obj["vector"]["vy"], obj["vector"]["vz"]]),
            elements["ma_deg"],
        ))
        for position, velocity, expected_mean in inverse_inputs:
            inverse = elements_from_state(position, velocity, mu_au3_d2=mu)
            inverse_a = max(inverse_a, abs(inverse["a_au"] / elements["a_au"] - 1.0))
            inverse_e = max(inverse_e, abs(inverse["e"] - elements["e"]))
            inverse_angles = max(
                inverse_angles,
                _angle_difference(inverse["inc_deg"], elements["inc_deg"]),
                _angle_difference(inverse["node_deg"], elements["node_deg"]),
                _angle_difference(inverse["argp_deg"], elements["argp_deg"]),
                _angle_difference(inverse["mean_anomaly_deg"], expected_mean),
            )
        maxima["inverse_a"] = max(maxima["inverse_a"], inverse_a)
        maxima["inverse_e"] = max(maxima["inverse_e"], inverse_e)
        maxima["inverse_angles"] = max(maxima["inverse_angles"], inverse_angles)
        sbdb_elements = obj["sbdb"]["elements"]
        computed_period = 2.0 * math.pi * math.sqrt(sbdb_elements["a"] ** 3 / GM_SUN_AU3_D2)
        period_error = abs(computed_period / sbdb_elements["per"] - 1.0)
        motion_error = abs((360.0 / computed_period) / sbdb_elements["n"] - 1.0)
        q_error = abs(sbdb_elements["q"] - sbdb_elements["a"] * (1.0 - sbdb_elements["e"])) / sbdb_elements["q"]
        ad_error = abs(sbdb_elements["ad"] - sbdb_elements["a"] * (1.0 + sbdb_elements["e"])) / sbdb_elements["ad"]
        maxima["period"] = max(maxima["period"], period_error)
        maxima["motion"] = max(maxima["motion"], motion_error)
        maxima["q_ad"] = max(maxima["q_ad"], q_error, ad_error)
        sbdb_mu = mu_from_mean_motion(sbdb_elements["n"], sbdb_elements["a"])
        sbdb_position, _ = state_from_elements(
            a_au=sbdb_elements["a"], e=sbdb_elements["e"], inc_deg=sbdb_elements["i"],
            node_deg=sbdb_elements["om"], argp_deg=sbdb_elements["w"],
            mean_anomaly_deg=sbdb_elements["ma"], epoch_jd=epoch, jd=epoch, mu_au3_d2=sbdb_mu,
        )
        horizon_position = np.array([obj["vector"]["x"], obj["vector"]["y"], obj["vector"]["z"]])
        output[oid] = {
            "epoch_jd": epoch, "a_au": elements["a_au"], "e": elements["e"],
            "implied_gm_au3_d2": mu, "epoch_position_error_au": base["position_au"],
            "epoch_velocity_relative_error": base["velocity_relative"],
            "propagation_error_au": propagation, "universal_error_au": universal_errors,
            "rk4_error_au": rk4_errors, "invariants_relative_drift": drift,
            "inverse_a_relative_max": inverse_a, "inverse_e_abs_max": inverse_e,
            "inverse_angle_deg_max": inverse_angles,
            "sbdb_vs_horizons_position_au": float(np.linalg.norm(sbdb_position - horizon_position)),
        }
    gm_reference = float(np.mean(implied_gm))
    gm_spread = (max(implied_gm) - min(implied_gm)) / gm_reference
    gm_iau = max(abs(value / GM_SUN_AU3_D2 - 1.0) for value in implied_gm)
    gates = [
        _gate("P1", [_check("erro de posição na época (au)", maxima["epoch_position"], limits["P1_epoch_position_au_max"], "P1_epoch_position_au_max")]),
        _gate("P2", [_check("erro relativo de velocidade na época", maxima["epoch_velocity"], limits["P2_epoch_velocity_relative_max"], "P2_epoch_velocity_relative_max")]),
        _gate("P3", [_check("variáveis universais x Kepler (au)", maxima["universal"], limits["P3_universal_vs_kepler_position_au_max"], "P3_universal_vs_kepler_position_au_max")]),
        _gate("P4", [_check("RK4 x Kepler (au)", maxima["rk4"], limits["P4_rk4_vs_kepler_position_au_max"], "P4_rk4_vs_kepler_position_au_max")]),
        _gate("P5", [_check("deriva relativa de invariantes", maxima["drift"], limits["P5_invariants_relative_drift_max"], "P5_invariants_relative_drift_max")]),
        _gate("P6", [
            _check("número de objetos", len(objects), limits["P6_min_objects"], "P6_min_objects", mode="min"),
            _check("maior excentricidade", max(eccentricities), limits["P6_max_eccentricity_at_least"], "P6_max_eccentricity_at_least", mode="min"),
            _check("menor excentricidade", min(eccentricities), limits["P6_min_eccentricity_at_most"], "P6_min_eccentricity_at_most"),
        ]),
        _gate("P7", [
            _check("inversão: semieixo relativo", maxima["inverse_a"], limits["P7_inverse_a_relative_max"], "P7_inverse_a_relative_max"),
            _check("inversão: excentricidade", maxima["inverse_e"], limits["P7_inverse_e_abs_max"], "P7_inverse_e_abs_max"),
            _check("inversão: ângulos (grau)", maxima["inverse_angles"], limits["P7_inverse_angle_deg_max"], "P7_inverse_angle_deg_max"),
        ]),
        _gate("P8", [
            _check("dispersão do GM implícito", gm_spread, limits["P8_implied_gm_relative_spread_max"], "P8_implied_gm_relative_spread_max"),
            _check("GM implícito x IAU 2015", gm_iau, limits["P8_implied_gm_vs_iau2015_relative_max"], "P8_implied_gm_vs_iau2015_relative_max"),
        ]),
        _gate("P9", [
            _check("SBDB: período relativo", maxima["period"], limits["P9_sbdb_period_relative_max"], "P9_sbdb_period_relative_max"),
            _check("SBDB: movimento médio relativo", maxima["motion"], limits["P9_sbdb_mean_motion_relative_max"], "P9_sbdb_mean_motion_relative_max"),
            _check("SBDB: q/ad relativo", maxima["q_ad"], limits["P9_sbdb_q_ad_relative_max"], "P9_sbdb_q_ad_relative_max"),
        ]),
    ]
    envelope: dict[str, dict[str, int]] = {}
    absolute_offsets = sorted({abs(int(value)) for value in cfg["offsets_days"]})
    for oid, data in output.items():
        envelope[oid] = {}
        for requirement in cfg["informational"]["envelope_position_requirements_au"]:
            reached = 0
            for offset in absolute_offsets:
                if all(data["propagation_error_au"][str(sign * offset)] <= requirement for sign in (-1, 1)):
                    reached = offset
                else:
                    break
            envelope[oid][repr(requirement)] = reached
    return {
        "gates": gates, "all_passed": all(gate["passed"] for gate in gates), "objects": output,
        "informational": {"gated": False, "envelope": envelope, "envelope_unit": "days_abs"},
    }


def geospatial_sample(protocol: Mapping[str, Any]) -> dict[str, Any]:
    sampling = protocol["geospatial"]["sampling"]
    rng = np.random.default_rng(int(sampling["seed"]))
    n = int(sampling["n_points"])
    lon = rng.uniform(-180.0, 180.0, n)
    lat = rng.uniform(float(sampling["lat_range_deg"][0]), float(sampling["lat_range_deg"][1]), n)
    zone = np.clip(np.floor((lon + 180.0) / 6.0).astype(int) + 1, 1, 60)
    lon0 = (zone - 1) * 6.0 - 180.0 + float(protocol["geospatial"]["utm"]["half_width_deg"])
    south = lat < 0.0
    return {"lon": lon, "lat": lat, "zone": zone, "lon0": lon0, "south": south, "n_points": n}


def web_mercator_forward_max_error_m(sample: Mapping[str, Any], *, a: float = 6_378_137.0) -> float:
    import pyproj
    transformer = pyproj.Transformer.from_crs(4326, 3857, always_xy=True)
    x_ref, y_ref = transformer.transform(sample["lon"], sample["lat"])
    x, y = web_mercator_forward(sample["lon"], sample["lat"], a=a)
    return float(np.max(np.hypot(x - x_ref, y - y_ref)))


def utm_forward_max_error_m(
    sample: Mapping[str, Any], *, k0: float = 0.9996, a: float = 6_378_137.0,
) -> float:
    import pyproj
    easting = np.empty(len(sample["lon"]))
    northing = np.empty(len(sample["lon"]))
    fn = np.where(sample["south"], 10_000_000.0, 0.0)
    own_e, own_n = utm_forward(
        sample["lon"], sample["lat"], sample["lon0"], false_northing=fn, k0=k0, a=a,
    )
    for zone in sorted({int(value) for value in sample["zone"]}):
        for south in (False, True):
            mask = (sample["zone"] == zone) & (sample["south"] == south)
            if not np.any(mask):
                continue
            transformer = pyproj.Transformer.from_crs(4326, (32700 if south else 32600) + zone, always_xy=True)
            easting[mask], northing[mask] = transformer.transform(sample["lon"][mask], sample["lat"][mask])
    return float(np.max(np.hypot(own_e - easting, own_n - northing)))


def validate_geospatial(protocol: Mapping[str, Any]) -> dict[str, Any]:
    import pyproj
    pyproj.network.set_network_enabled(False)
    cfg = protocol["geospatial"]
    limits = cfg["gates"]
    sample = geospatial_sample(protocol)
    g1 = web_mercator_forward_max_error_m(sample)
    x, y = web_mercator_forward(sample["lon"], sample["lat"])
    lon_back, lat_back = web_mercator_inverse(x, y)
    g2 = max(
        float(np.max(np.abs((lon_back - sample["lon"] + 180.0) % 360.0 - 180.0))),
        float(np.max(np.abs(lat_back - sample["lat"]))),
    )
    g3 = utm_forward_max_error_m(sample)
    fn = np.where(sample["south"], 10_000_000.0, 0.0)
    easting, northing = utm_forward(sample["lon"], sample["lat"], sample["lon0"], false_northing=fn)
    lon_i, lat_i = utm_inverse(easting, northing, sample["lon0"], false_northing=fn)
    g4 = max(
        float(np.max(np.abs((lon_i - sample["lon"] + 180.0) % 360.0 - 180.0))),
        float(np.max(np.abs(lat_i - sample["lat"]))),
    )
    geod = pyproj.Geod(a=cfg["ellipsoid"]["a_m"], rf=cfg["ellipsoid"]["inverse_flattening"])
    rng = np.random.default_rng(int(cfg["sampling"]["seed"]) + 1)
    lat1 = rng.uniform(*cfg["sampling"]["lat_range_deg"], int(cfg["meridian_arc"]["n_pairs"]))
    lat2 = rng.uniform(*cfg["sampling"]["lat_range_deg"], int(cfg["meridian_arc"]["n_pairs"]))
    arc_errors = []
    for first, second in zip(lat1, lat2, strict=True):
        _, _, reference = geod.inv(7.0, float(first), 7.0, float(second))
        measured = meridian_arc_length(
            float(first), float(second), a=cfg["ellipsoid"]["a_m"],
            inverse_flattening=cfg["ellipsoid"]["inverse_flattening"],
            gauss_legendre_order=int(cfg["meridian_arc"]["gauss_legendre_order"]),
        )
        arc_errors.append(abs(abs(measured) - abs(reference)))
    g5 = max(arc_errors)
    gates = [
        _gate("G1", [_check("Web Mercator direta (m)", g1, limits["G1_web_mercator_forward_m_max"], "G1_web_mercator_forward_m_max")]),
        _gate("G2", [_check("Web Mercator inversa (grau)", g2, limits["G2_web_mercator_inverse_deg_max"], "G2_web_mercator_inverse_deg_max")]),
        _gate("G3", [_check("UTM direta (m)", g3, limits["G3_utm_forward_m_max"], "G3_utm_forward_m_max")]),
        _gate("G4", [_check("UTM inversa (grau)", g4, limits["G4_utm_inverse_deg_max"], "G4_utm_inverse_deg_max")]),
        _gate("G5", [_check("arco de meridiano (m)", g5, limits["G5_meridian_arc_m_max"], "G5_meridian_arc_m_max")]),
    ]
    return {
        "gates": gates, "all_passed": all(gate["passed"] for gate in gates),
        "sample": {"n_points": sample["n_points"], "seed": cfg["sampling"]["seed"]},
        "metrics": {"G1_m": g1, "G2_deg": g2, "G3_m": g3, "G4_deg": g4, "G5_m": g5},
    }


def load_astronomy_field(root: str | Path, field_id: str, protocol: Mapping[str, Any]) -> dict[str, Any]:
    from astropy.io import fits
    from astropy.wcs import WCS

    from .astrometry import propagate_proper_motion
    manifest = load_validation_manifest(root)
    fits_data = _read_artifact(root, _artifact(manifest, "hips2fits_fits", field_id))
    with fits.open(io.BytesIO(fits_data), memmap=False) as hdus:
        image = np.asarray(hdus[0].data, dtype=float)
        header = hdus[0].header.copy()
    wcs = WCS(header)
    if not wcs.has_celestial:
        raise ValueError(f"Campo {field_id} sem WCS celeste")
    catalogue = parse_gaia_csv(_read_artifact(root, _artifact(manifest, "gaia_csv", field_id)))
    cfg = protocol["astronomy"]["catalogue"]
    matching = protocol["astronomy"]["analysis"]["matching"]
    proper_motion = np.hypot(catalogue["pmra"], catalogue["pmdec"])
    valid = (
        np.isfinite(catalogue["ra"]) & np.isfinite(catalogue["dec"])
        & np.isfinite(catalogue["g"]) & np.isfinite(proper_motion)
        & (catalogue["g"] >= cfg["g_min"]) & (catalogue["g"] <= cfg["g_max"])
        & (proper_motion <= matching["max_pm_mas_per_yr"])
    )
    filtered = {key: value[valid] for key, value in catalogue.items()}
    ra, dec = propagate_proper_motion(
        filtered["ra"], filtered["dec"], filtered["pmra"], filtered["pmdec"],
        float(cfg["ref_epoch"]), float(protocol["astronomy"]["analysis"]["survey_epoch_year"]),
    )
    filtered["ra"], filtered["dec"] = ra, dec
    return {"id": field_id, "image": image, "header": header, "wcs": wcs, "catalogue": filtered}


def _independent_wcs_result(label: str, header: Any, wcs: Any, grid_points: int) -> dict[str, float]:
    params = tan_params_from_header(header)
    width, height = int(header["NAXIS1"]), int(header["NAXIS2"])
    gx, gy = np.meshgrid(
        np.linspace(0.0, width - 1.0, grid_points), np.linspace(0.0, height - 1.0, grid_points),
    )
    reference_lon, reference_lat = wcs.all_pix2world(gx, gy, 0)
    lon, lat = tan_pix2world(gx, gy, **params)
    dlon = (lon - reference_lon + 180.0) % 360.0 - 180.0
    pix_error = max(
        float(np.max(np.abs(dlon * np.cos(np.radians(reference_lat))))),
        float(np.max(np.abs(lat - reference_lat))),
    )
    back_x, back_y = tan_world2pix(reference_lon, reference_lat, **params)
    roundtrip = float(np.max(np.hypot(back_x - gx, back_y - gy)))
    return {"pix2world_deg_max": pix_error, "world2pix_px_max": roundtrip}


def validate_astronomy(root: str | Path, protocol: Mapping[str, Any]) -> dict[str, Any]:
    from astropy.io import fits
    from astropy.wcs import WCS

    from .astrometry import measure_field
    from .datasets import artifact_path, artifact_record
    cfg = protocol["astronomy"]
    limits = cfg["gates"]
    fields: dict[str, Any] = {}
    independent: dict[str, Any] = {}
    for field_cfg in cfg["fields"]:
        fid = str(field_cfg["id"])
        field = load_astronomy_field(root, fid, protocol)
        fields[fid] = measure_field(field["image"], field["wcs"], field["catalogue"], cfg["analysis"])
        independent[fid] = _independent_wcs_result(
            fid, field["header"], field["wcs"], int(cfg["independent_wcs"]["grid_points_per_axis"]),
        )
    hst_id = "hst_wfpc2_u5780205r"
    hst_path = artifact_path(hst_id, root=DATA_ROOT)
    hst_record = artifact_record(hst_id, root=DATA_ROOT)
    hst_data = hst_path.read_bytes()
    if len(hst_data) != hst_record["bytes"] or hashlib.sha256(hst_data).hexdigest() != hst_record["sha256"]:
        raise ValueError("Referência HST divergente do manifesto R1430")
    with fits.open(io.BytesIO(hst_data), memmap=False) as hdus:
        hst_header = hdus[0].header.copy()
    independent["HST_WFPC2"] = _independent_wcs_result(
        "HST_WFPC2", hst_header, WCS(hst_header).celestial,
        int(cfg["independent_wcs"]["grid_points_per_axis"]),
    )
    a1 = max(max(abs(data["median_dra_arcsec"]), abs(data["median_ddec_arcsec"])) for data in fields.values())
    a2 = max(max(data["robust_sigma_dra_arcsec"], data["robust_sigma_ddec_arcsec"]) for data in fields.values())
    a3 = min(data["n_matched"] for data in fields.values())
    a4_world = max(data["pix2world_deg_max"] for data in independent.values())
    a4_pixel = max(data["world2pix_px_max"] for data in independent.values())
    gates = [
        _gate("A1", [_check("maior offset mediano (arcsec)", a1, limits["A1_median_offset_arcsec_max"], "A1_median_offset_arcsec_max")]),
        _gate("A2", [_check("maior dispersão robusta (arcsec)", a2, limits["A2_robust_scatter_arcsec_max"], "A2_robust_scatter_arcsec_max")]),
        _gate("A3", [_check("mínimo de estrelas por campo", a3, limits["A3_min_matched_stars"], "A3_min_matched_stars", mode="min")]),
        _gate("A4", [
            _check("TAN independente: pixel-céu (grau)", a4_world, limits["A4_pix2world_deg_max"], "A4_pix2world_deg_max"),
            _check("TAN independente: céu-pixel (px)", a4_pixel, limits["A4_world2pix_px_max"], "A4_world2pix_px_max"),
        ]),
        _gate("A5", [_check("campos analisados", len(fields), limits["A5_min_fields"], "A5_min_fields", mode="min")]),
    ]
    return {
        "gates": gates, "all_passed": all(gate["passed"] for gate in gates),
        "fields": fields, "independent_wcs": independent,
        "catalogue_reference": "Gaia DR3", "image_reference": "2MASS J via CDS HiPS",
    }


def _json_safe(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        return float(value) if math.isfinite(float(value)) else None
    return value


def _fingerprint(protocol_hash: str, integrity: Mapping[str, Any], gates: list[dict[str, Any]]) -> str:
    payload = {
        "protocol_sha256": protocol_hash,
        "artifacts": sorted((item["id"], item["sha256"]) for item in integrity["artifacts"]),
        "gates": sorted((gate["id"], bool(gate["passed"])) for gate in gates),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return hashlib.sha256(raw).hexdigest()


def run_validation(*, root: str | Path = VALIDATION_ROOT) -> dict[str, Any]:
    """Recomputa todos os gates; relatórios gravados não são entrada de confiança."""
    root_path = Path(root)
    protocol = load_protocol(root_path)
    actual_protocol_hash = protocol_sha256(root_path)
    integrity = verify_validation_manifest(root=root_path)
    manifest = load_validation_manifest(root_path)
    if manifest["protocol_sha256"] != actual_protocol_hash:
        raise ValueError("Protocolo não coincide com o hash declarado no manifesto")

    def compute() -> dict[str, Any]:
        return {
            "planetary": validate_planetary(root_path, protocol),
            "astronomy": validate_astronomy(root_path, protocol),
            "geospatial": validate_geospatial(protocol),
        }

    first = compute()
    second = compute()
    first_gates = [gate for domain in first.values() for gate in domain["gates"]]
    second_gates = [gate for domain in second.values() for gate in domain["gates"]]
    fingerprint = _fingerprint(actual_protocol_hash, integrity, first_gates)
    second_fingerprint = _fingerprint(actual_protocol_hash, integrity, second_gates)
    first_numeric = hashlib.sha256(json.dumps(
        _json_safe(first), sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode()).hexdigest()
    second_numeric = hashlib.sha256(json.dumps(
        _json_safe(second), sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode()).hexdigest()
    identical = fingerprint == second_fingerprint and first_numeric == second_numeric
    reproducibility_gate = _gate("R1", [{
        "name": "duas execuções com fingerprint e valores idênticos",
        "value": 1.0 if identical else 0.0, "threshold": 1.0, "comparison": ">=",
        "protocol_key": "R1_two_runs_identical_fingerprint", "passed": identical,
    }])
    gates = first_gates + [reproducibility_gate]
    gates_total = sum(int(gate["check_count"]) for gate in gates)
    gates_passed = sum(
        int(gate["check_count"]) for gate in gates if gate["passed"]
    )
    return _json_safe({
        "framework_version": FRAMEWORK_VERSION,
        "protocol_version": protocol.get("protocol_version"),
        "protocol_sha256": actual_protocol_hash,
        "registered_protocol_sha256": REGISTERED_PROTOCOL_SHA256,
        "protocol_registered": actual_protocol_hash == REGISTERED_PROTOCOL_SHA256,
        "protocol_amendments": protocol.get("pre_registration", {}).get("amendments", []),
        "fingerprint": fingerprint,
        "domains": first,
        "gates": gates,
        "all_gates_passed": all(gate["passed"] for gate in gates),
        "gates_passed": gates_passed,
        "gates_total": gates_total,
        "manifest": integrity,
        "reproducibility": {
            "second_fingerprint": second_fingerprint,
            "numeric_results_identical": first_numeric == second_numeric,
            "numeric_digest": first_numeric,
        },
        "network_access": "not_used",
        "external_validation": False,
        "scientific_validation": False,
        "certified": False,
        "production_ready": False,
    })

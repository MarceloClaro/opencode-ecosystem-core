"""Critérios R1436: validação contra referências independentes e fail-closed de certificação.

Os dados de referência (JPL Horizons/SBDB, Gaia DR3, 2MASS via hips2fits) estão
persistidos e com hash em data/science_framework/validation; nenhum teste abre rede.
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import math
import os
import re
import shutil
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from marceloclaro.science import FRAMEWORK_VERSION
from marceloclaro.science.acquire import build_horizons_params, run_acquisition
from marceloclaro.science.astrometry import (
    detect_stars,
    match_mutual_nearest,
    measure_field,
    propagate_proper_motion,
    residual_statistics,
)
from marceloclaro.science.cli import main
from marceloclaro.science.ephemeris import (
    GM_SUN_AU3_D2,
    elements_from_state,
    kepler_E,
    state_from_elements,
)
from marceloclaro.science.maturity import LEVELS, assess, validate_record
from marceloclaro.science.refdata import (
    parse_gaia_csv,
    parse_horizons_elements,
    parse_horizons_vectors,
    parse_sbdb_fullprec,
)
from marceloclaro.science.reference_models import (
    _BETA_POLY,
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
from marceloclaro.science.validation import (
    VALIDATION_ROOT,
    epoch_state_error,
    geospatial_sample,
    load_astronomy_field,
    load_planetary_object,
    load_protocol,
    load_validation_manifest,
    protocol_sha256,
    run_validation,
    utm_forward_max_error_m,
    validate_astronomy,
    validate_geospatial,
    validate_planetary,
    verify_validation_manifest,
    web_mercator_forward_max_error_m,
)

SPEC = Path("specs/SPEC-935-R1436-science-validation-protocol.md")
REPO_ROOT = Path(__file__).resolve().parents[1]

HORIZONS_VECTORS_SNIPPET = """\
API VERSION: 1.2
Target body name: Ceres (2000001)                 {source: dawn_final}
            JDTDB,            Calendar Date (TDB),                      X,                      Y,                      Z,                     VX,                     VY,                     VZ,
**************************************************************************************************************************************************************************
$$SOE
2461110.500000000, A.D. 2026-Mar-11 00:00:00.0000,  2.140076061329149E+00,  1.833283774900445E+00, -3.362187866791926E-01, -6.915179457262002E-03,  7.174031245469704E-03,  1.501099863648365E-03,
2461200.500000000, A.D. 2026-Jun-09 00:00:00.0000,  1.414905435197765E+00,  2.369595266393477E+00, -1.856420483518955E-01, -9.080926894903739E-03,  4.602695995262421E-03,  1.818684682900894E-03,
$$EOE
"""

HORIZONS_ELEMENTS_SNIPPET = """\
            JDTDB,            Calendar Date (TDB),                     EC,                     QR,                     IN,                     OM,                      W,                     Tp,                      N,                     MA,                     TA,                      A,                     AD,                     PR,
**************************************************************************************************************************************************************************
$$SOE
2461200.500000000, A.D. 2026-Jun-09 00:00:00.0000,  7.969229702336697E-02,  2.545159357727311E+00,  1.058802796729089E+01,  8.024862707544311E+01,  7.329421549193709E+01,  2.461599841478651E+06,  2.143044505057033E-01,  2.744193438534516E+02,  2.652829287562520E+02,  2.765552595000000E+00,  2.985945833000000E+00,  1.679853119000000E+03,
$$EOE
"""

SBDB_SNIPPET = json.dumps({
    "signature": {"source": "NASA/JPL Small-Body Database (SBDB) API", "version": "1.3"},
    "object": {"fullname": "1 Ceres (A801 AA)", "spkid": "20000001"},
    "orbit": {
        "orbit_id": "48", "epoch": "2461200.5", "equinox": "J2000",
        "elements": [
            {"name": "e", "value": ".07969229514816586"},
            {"name": "a", "value": "2.765552595034094"},
            {"name": "q", "value": "2.545159361382861"},
            {"name": "i", "value": "10.58802780183462"},
            {"name": "om", "value": "80.24862682043221"},
            {"name": "w", "value": "73.29421453021587"},
            {"name": "ma", "value": "274.4193463761342"},
            {"name": "tp", "value": "2461599.841466614066"},
            {"name": "per", "value": "1679.853119758983"},
            {"name": "n", "value": ".21430445064843"},
            {"name": "ad", "value": "2.985945828685327"},
        ],
    },
}).encode()

GAIA_SNIPPET = (
    "source_id,ra,dec,pmra,pmdec,phot_g_mean_mag,ref_epoch\n"
    "4602678819173259648,270.00184416383473,30.018159369077015,-7.001276745472095,-0.6337550847787754,15.411085,2016.0\n"
    "4596674012513343104,269.9950716025653,29.997225755618658,-1.1575515015361115,-0.702062088449926,16.807255,2016.0\n"
)


def _angdiff(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def _tan_wcs(crpix, crval, cd):
    from astropy.wcs import WCS
    wcs = WCS(naxis=2)
    wcs.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    wcs.wcs.crpix = list(crpix)
    wcs.wcs.crval = list(crval)
    wcs.wcs.cd = [list(row) for row in cd]
    return wcs


# --------------------------------------------------------------------------- C1
def _fake_fetch(calls):
    from astropy.io import fits

    def horizons(params):
        start = float(params["START_TIME"].strip("'").split()[1]) if "START_TIME" in params else 0.0
        if params["EPHEM_TYPE"] == "'ELEMENTS'":
            text = HORIZONS_ELEMENTS_SNIPPET.replace("2461200.500000000", f"{start:.9f}")
            return text.encode()
        stop = float(params["STOP_TIME"].strip("'").split()[1])
        step = float(params["STEP_SIZE"].strip("'").split()[0])
        rows, jd = [], start
        while jd <= stop + 1e-9:
            rows.append(
                f"{jd:.9f}, A.D. 2026-Jun-09 00:00:00.0000,  1.0E+00,  2.0E+00, -1.0E-01,"
                "  1.0E-03,  2.0E-03,  3.0E-04,"
            )
            jd += step
        header = HORIZONS_VECTORS_SNIPPET.split("$$SOE")[0]
        return (header + "$$SOE\n" + "\n".join(rows) + "\n$$EOE\n").encode()

    def fits_bytes():
        hdu = fits.PrimaryHDU(np.zeros((360, 360), dtype=">f4"))
        for key, value in (("CRPIX1", 180.0), ("CRPIX2", 180.0), ("CRVAL1", 284.038), ("CRVAL2", 29.403),
                           ("CDELT1", -2.7777e-4), ("CDELT2", 2.7777e-4)):
            hdu.header[key] = value
        hdu.header["CTYPE1"], hdu.header["CTYPE2"] = "RA---TAN", "DEC--TAN"
        buffer = io.BytesIO()
        hdu.writeto(buffer)
        return buffer.getvalue()

    def fetch(url, params):
        calls.append((url, dict(params)))
        if url.startswith("https://ssd-api.jpl.nasa.gov/sbdb.api"):
            return SBDB_SNIPPET
        if url.startswith("https://ssd.jpl.nasa.gov/api/horizons.api"):
            return horizons(params)
        if url.startswith("https://gea.esac.esa.int/tap-server/tap/sync"):
            return GAIA_SNIPPET.encode()
        if url.startswith("https://alasky.cds.unistra.fr/hips-image-services/hips2fits"):
            return fits_bytes()
        raise AssertionError(f"host não autorizado: {url}")

    return fetch


def test_c1_protocol_preregistration_and_provenance(tmp_path):
    assert FRAMEWORK_VERSION == "0.2.0"
    protocol = load_protocol()
    assert protocol["schema_version"] == 1
    for domain in ("planetary", "astronomy", "geospatial"):
        gates = protocol[domain]["gates"]
        assert gates
        for name, value in gates.items():
            assert isinstance(value, (int, float)) and not isinstance(value, bool), name
            assert math.isfinite(value) and value > 0, name
    assert protocol["reproducibility"]["gates"]["R1_two_runs_identical_fingerprint"] is True

    declared = re.search(r"PROTOCOL_SHA256:\s*([0-9a-f]{64})", SPEC.read_text(encoding="utf-8")).group(1)
    assert protocol_sha256() == declared

    # protocolo inválido é recusado
    for label, mutate in {
        "limiar zero": lambda p: p["geospatial"]["gates"].__setitem__("G1_web_mercator_forward_m_max", 0),
        "limiar negativo": lambda p: p["planetary"]["gates"].__setitem__("P1_epoch_position_au_max", -1e-11),
        "limiar booleano": lambda p: p["astronomy"]["gates"].__setitem__("A1_median_offset_arcsec_max", True),
        "domínio ausente": lambda p: p.pop("astronomy"),
    }.items():
        broken = copy.deepcopy(protocol)
        mutate(broken)
        root = tmp_path / label.replace(" ", "_")
        root.mkdir()
        (root / "protocol.json").write_text(json.dumps(broken), encoding="utf-8")
        with pytest.raises((TypeError, ValueError)):
            load_protocol(root)
    duplicate = tmp_path / "duplicado"
    duplicate.mkdir()
    (duplicate / "protocol.json").write_text('{"schema_version": 1, "schema_version": 1}', encoding="utf-8")
    with pytest.raises(ValueError, match="duplicado"):
        load_protocol(duplicate)

    # proveniência de TODAS as referências: hash, tamanho, termos e licença
    integrity = verify_validation_manifest()
    manifest = load_validation_manifest()
    assert integrity["ok"] is True
    assert integrity["artifact_count"] == len(manifest["artifacts"])
    kinds = {(a["kind"], a["subject"]) for a in manifest["artifacts"]}
    for obj in protocol["planetary"]["objects"]:
        for kind in ("sbdb_fullprec", "horizons_vectors", "horizons_elements"):
            assert (kind, obj["id"]) in kinds
    for field in protocol["astronomy"]["fields"]:
        for kind in ("hips2fits_fits", "gaia_csv"):
            assert (kind, field["id"]) in kinds
    for artifact in manifest["artifacts"]:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", artifact["retrieved_at"])
        assert artifact["credit"].strip() and artifact["terms_note"].strip()
        assert artifact["role"] == "validation_reference"
    for artifact in manifest["artifacts"]:
        if artifact["kind"] == "gaia_csv":
            assert "CC BY-NC 3.0 IGO" in artifact["license"]
            assert "third_party_nc" in artifact["local_path"]

    # rede só com execute=True; com injeção de fetch, grava e o manifesto verifica
    with pytest.raises(PermissionError, match="execute"):
        run_acquisition(root=tmp_path / "sem-execute", protocol=protocol, execute=False)
    reduced = copy.deepcopy(protocol)
    reduced["planetary"]["objects"] = reduced["planetary"]["objects"][:1]
    reduced["astronomy"]["fields"] = reduced["astronomy"]["fields"][:1]
    calls: list = []
    acq_root = tmp_path / "acq"
    summary = run_acquisition(
        root=acq_root, protocol=reduced, execute=True, fetch=_fake_fetch(calls),
        pause_seconds=0.0, now="2026-12-04",
    )
    assert summary["artifact_count"] == 5
    assert verify_validation_manifest(root=acq_root)["ok"] is True
    hosts = {re.match(r"https://([^/]+)/", url).group(1) for url, _ in calls}
    assert hosts <= {"ssd-api.jpl.nasa.gov", "ssd.jpl.nasa.gov", "gea.esac.esa.int", "alasky.cds.unistra.fr"}
    with pytest.raises(FileExistsError):
        run_acquisition(root=acq_root, protocol=reduced, execute=True, fetch=_fake_fetch([]),
                        pause_seconds=0.0, now="2026-12-04")
    mismatch_calls: list = []
    with pytest.raises(ValueError, match="SHA-256"):
        run_acquisition(
            root=tmp_path / "hash-divergente", protocol=reduced, execute=True,
            fetch=_fake_fetch(mismatch_calls), pause_seconds=0.0, now="2026-12-04",
            protocol_sha256_value="0" * 64, protocol_source=VALIDATION_ROOT / "protocol.json",
        )
    assert mismatch_calls == []  # procedência inválida impede qualquer rede
    params = build_horizons_params(2000001, "VECTORS", 2461200.5 - 360, 2461200.5 + 360, 30)
    assert params["COMMAND"] == "'2000001'" and params["CENTER"] == "'500@10'"
    assert params["REF_PLANE"] == "'ECLIPTIC'" and params["STEP_SIZE"] == "'30 d'"

    # a verificação roda com rede bloqueada
    with patch.object(socket, "socket", side_effect=AssertionError("rede proibida")), \
         patch.object(urllib.request, "urlopen", side_effect=AssertionError("rede proibida")):
        report = run_validation()
    assert report["network_access"] == "not_used"


# --------------------------------------------------------------------------- C2
def test_c2_independent_reference_models_and_math_core():
    import pyproj
    from astropy.wcs import WCS  # noqa: F401  (usado em _tan_wcs)

    rng = np.random.default_rng(1436)

    # parsers contra amostras reais de formato
    vectors = parse_horizons_vectors(HORIZONS_VECTORS_SNIPPET)
    assert [round(row["jd"], 1) for row in vectors] == [2461110.5, 2461200.5]
    assert vectors[1]["x"] == pytest.approx(1.414905435197765)
    assert vectors[1]["vz"] == pytest.approx(1.818684682900894e-3)
    elements = parse_horizons_elements(HORIZONS_ELEMENTS_SNIPPET)[0]
    assert elements["e"] == pytest.approx(7.969229702336697e-2)
    assert elements["node_deg"] == pytest.approx(80.24862707544311)
    assert elements["ma_deg"] == pytest.approx(274.4193438534516)
    sbdb = parse_sbdb_fullprec(SBDB_SNIPPET.decode())
    assert sbdb["epoch_jd"] == 2461200.5 and sbdb["orbit_id"] == "48"
    assert sbdb["elements"]["per"] == pytest.approx(1679.853119758983)
    gaia = parse_gaia_csv(GAIA_SNIPPET)
    assert len(gaia["ra"]) == 2 and gaia["g"][0] == pytest.approx(15.411085)
    with pytest.raises(ValueError):
        parse_horizons_vectors("sem marcadores")
    with pytest.raises(ValueError):
        parse_sbdb_fullprec(json.dumps({"orbit": {"elements": []}}))

    # equação de Kepler
    for e in (0.0, 1e-6, 0.08, 0.3, 0.6, 0.89, 0.99, 0.999):
        for mean in np.linspace(-7.0, 7.0, 57):
            anomaly = kepler_E(float(mean), e)
            wrapped = ((anomaly - e * math.sin(anomaly) - mean + math.pi) % (2 * math.pi)) - math.pi
            assert abs(wrapped) < 1e-12, (e, mean)
    with pytest.raises(ValueError):
        kepler_E(1.0, 1.0)

    # ida e volta elementos -> estado -> elementos (inclui retrógrada e e alto)
    cases = [
        {"a_au": 2.77, "e": 0.08, "inc_deg": 10.6, "node_deg": 80.2, "argp_deg": 73.3, "mean_anomaly_deg": 274.4},
        {"a_au": 1.0, "e": 0.5, "inc_deg": 135.0, "node_deg": 300.0, "argp_deg": 10.0, "mean_anomaly_deg": 5.0},
        {"a_au": 30.0, "e": 0.9, "inc_deg": 89.0, "node_deg": 1.0, "argp_deg": 359.0, "mean_anomaly_deg": 359.9},
    ]
    for _ in range(40):
        cases.append({
            "a_au": float(rng.uniform(0.4, 40.0)), "e": float(rng.uniform(0.02, 0.95)),
            "inc_deg": float(rng.uniform(0.5, 179.0)), "node_deg": float(rng.uniform(0, 360)),
            "argp_deg": float(rng.uniform(0, 360)), "mean_anomaly_deg": float(rng.uniform(0, 360)),
        })
    for case in cases:
        r0, v0 = state_from_elements(**case, epoch_jd=2461200.5, jd=2461200.5)
        back = elements_from_state(r0, v0)
        assert back["a_au"] == pytest.approx(case["a_au"], rel=1e-11)
        assert back["e"] == pytest.approx(case["e"], abs=1e-11)
        assert back["inc_deg"] == pytest.approx(case["inc_deg"], abs=1e-9)
        for key in ("node_deg", "argp_deg", "mean_anomaly_deg"):
            assert _angdiff(back[key], case[key]) < 1e-8, (key, case)
        # conservação de energia e momento angular ao longo da propagação
        mu = GM_SUN_AU3_D2
        for dt in (-300.0, -17.0, 91.0, 400.0):
            r, v = state_from_elements(**case, epoch_jd=2461200.5, jd=2461200.5 + dt)
            energy = 0.5 * sum(c * c for c in v) - mu / math.sqrt(sum(c * c for c in r))
            assert energy == pytest.approx(-mu / (2 * case["a_au"]), rel=1e-11)
            h = np.cross(r, v)
            assert float(np.linalg.norm(h)) == pytest.approx(
                math.sqrt(mu * case["a_au"] * (1 - case["e"] ** 2)), rel=1e-11)
    # casos degenerados preservam o estado mesmo sem ângulos únicos
    for degenerate in (
        {"a_au": 1.0, "e": 0.0, "inc_deg": 0.0, "node_deg": 0.0, "argp_deg": 0.0, "mean_anomaly_deg": 90.0},
        {"a_au": 1.3, "e": 0.2, "inc_deg": 0.0, "node_deg": 0.0, "argp_deg": 40.0, "mean_anomaly_deg": 10.0},
    ):
        r0, v0 = state_from_elements(**degenerate, epoch_jd=0.0, jd=0.0)
        r1, v1 = state_from_elements(**elements_from_state(r0, v0), epoch_jd=0.0, jd=0.0)
        assert np.allclose(r0, r1, atol=1e-12) and np.allclose(v0, v1, atol=1e-13)
    with pytest.raises(ValueError):
        elements_from_state((1.0, 0.0, 0.0), (0.0, 0.5, 0.0))  # ilimitada (energia > 0)

    # propagador universal e RK4 (algoritmos separados) contra Kepler em E
    for case in cases[:12]:
        r0, v0 = state_from_elements(**case, epoch_jd=0.0, jd=0.0)
        period = 2 * math.pi * math.sqrt(case["a_au"] ** 3 / GM_SUN_AU3_D2)
        for dt in (-1.4 * period, -0.37 * period, 0.2 * period, 2.3 * period):
            r_ref, v_ref = state_from_elements(**case, epoch_jd=0.0, jd=dt)
            r_u, v_u = universal_propagate(r0, v0, dt, GM_SUN_AU3_D2)
            assert np.linalg.norm(np.subtract(r_u, r_ref)) < 1e-10 * max(1.0, case["a_au"])
            assert np.linalg.norm(np.subtract(v_u, v_ref)) < 1e-10 * np.linalg.norm(v_ref) * 100
    case = {"a_au": 1.5, "e": 0.6, "inc_deg": 20.0, "node_deg": 40.0, "argp_deg": 60.0, "mean_anomaly_deg": 80.0}
    r0, v0 = state_from_elements(**case, epoch_jd=0.0, jd=0.0)
    for dt in (300.0, -200.0):
        r_ref, _ = state_from_elements(**case, epoch_jd=0.0, jd=dt)
        r_rk, _ = rk4_propagate(r0, v0, dt, GM_SUN_AU3_D2, eta=5e-4)
        assert np.linalg.norm(np.subtract(r_rk, r_ref)) < 1e-8

    # Web Mercator, UTM e arco de meridiano contra PROJ/Geod
    lon = rng.uniform(-180, 180, 500)
    lat = rng.uniform(-80, 84, 500)
    to_3857 = pyproj.Transformer.from_crs(4326, 3857, always_xy=True)
    x_ref, y_ref = to_3857.transform(lon, lat)
    x, y = web_mercator_forward(lon, lat)
    assert float(np.max(np.hypot(x - x_ref, y - y_ref))) < 1e-6
    lon_b, lat_b = web_mercator_inverse(x_ref, y_ref)
    assert float(np.max(np.abs(lon_b - lon))) < 1e-8 and float(np.max(np.abs(lat_b - lat))) < 1e-8
    for zone, south in ((33, False), (19, True), (60, False), (1, True)):
        lon0 = (zone - 1) * 6 - 180 + 3
        lon_u = rng.uniform(lon0 - 3, lon0 + 3, 300)
        lat_u = rng.uniform(-80, 84, 300)
        epsg = (32700 if south else 32600) + zone
        to_utm = pyproj.Transformer.from_crs(4326, epsg, always_xy=True)
        e_ref, n_ref = to_utm.transform(lon_u, lat_u)
        fn = 10_000_000.0 if south else 0.0
        e_calc, n_calc = utm_forward(lon_u, lat_u, lon0, false_northing=fn)
        assert float(np.max(np.hypot(e_calc - e_ref, n_calc - n_ref))) < 1e-3
        lon_i, lat_i = utm_inverse(e_ref, n_ref, lon0, false_northing=fn)
        assert float(np.max(np.abs(lon_i - lon_u))) < 1e-8 and float(np.max(np.abs(lat_i - lat_u))) < 1e-8
        # Regressão amostral abaixo do gate G4: o beta_5 errado produzia cerca
        # de 1,4e-13 grau e passava despercebido no limiar 1e-8.
        assert float(np.max(np.abs(lon_i - lon_u))) < 1e-13
        assert float(np.max(np.abs(lat_i - lat_u))) < 1e-13
    # Pin direto do coeficiente, pois o efeito antigo estava perto do piso de
    # representação em graus e uma tolerância amostral não é um limite global.
    assert _BETA_POLY[5][5] == 4583 / 161280
    assert _BETA_POLY[5][6] == -108847 / 3991680
    geod = pyproj.Geod(a=6378137.0, rf=298.257223563)
    for lat1, lat2 in ((0.0, 45.0), (-30.0, 60.0), (10.0, 10.5), (-80.0, 84.0)):
        _, _, distance = geod.inv(7.0, lat1, 7.0, lat2)
        assert abs(meridian_arc_length(lat1, lat2) - abs(distance)) < 1e-6

    # TAN independente contra o astropy (CD com rotação, paridade invertida e polos)
    for crval in ((10.0, 20.0), (284.038, 29.403), (300.0, 80.0), (45.0, -89.0), (0.0, 89.9)):
        for cd in (
            [[-2.7777e-4, 0.0], [0.0, 2.7777e-4]],
            [[-2.5e-4, 1.1e-4], [1.0e-4, 2.4e-4]],
            [[2.7777e-4, 0.0], [0.0, 2.7777e-4]],
        ):
            crpix = (180.0, 175.5)
            wcs = _tan_wcs(crpix, crval, cd)
            gx, gy = np.meshgrid(np.linspace(0, 359, 21), np.linspace(0, 359, 21))
            lon_a, lat_a = wcs.all_pix2world(gx, gy, 0)
            lon_i, lat_i = tan_pix2world(gx, gy, crpix=crpix, crval=crval, cd=cd)
            dlon = (lon_i - lon_a + 180.0) % 360.0 - 180.0
            assert float(np.max(np.abs(dlon) * np.cos(np.radians(lat_a)))) < 1e-9
            assert float(np.max(np.abs(lat_i - lat_a))) < 1e-9
            back_x, back_y = tan_world2pix(lon_a, lat_a, crpix=crpix, crval=crval, cd=cd)
            assert float(np.max(np.hypot(back_x - gx, back_y - gy))) < 1e-6
    ref_lon, ref_lat = tan_pix2world(179.0, 174.5, crpix=(180.0, 175.5), crval=(12.0, -34.0),
                                     cd=[[-2.7777e-4, 0], [0, 2.7777e-4]])
    assert (float(ref_lon), float(ref_lat)) == pytest.approx((12.0, -34.0), abs=1e-12)
    header = _tan_wcs((10.5, 20.5), (30.0, 40.0), [[-1e-3, 0], [0, 1e-3]]).to_header()
    assert tan_params_from_header(header)["crval"] == (30.0, 40.0)

    # astrometria: detecção, correspondência, movimento próprio e estatística robusta
    yy, xx = np.mgrid[0:120, 0:120]
    image = 100.0 + rng.normal(0.0, 2.0, (120, 120))
    truth = [(30.3, 40.7, 600.0), (80.6, 25.2, 300.0), (60.1, 90.4, 800.0), (116.0, 114.0, 500.0)]
    for cx, cy, amp in truth + [(40.0, 70.0, 700.0), (45.0, 70.0, 650.0)]:  # os dois últimos formam um blend
        image += amp * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (3.0 / 2.355) ** 2))
    stars = detect_stars(
        image, nsigma=10.0, peak_window_px=5, centroid_half_window_px=3,
        edge_margin_px=8, isolation_radius_px=7, isolation_peak_ratio=0.15,
    )
    for cx, cy, _ in truth[:3]:
        distances = np.hypot(stars[:, 0] - cx, stars[:, 1] - cy)
        assert float(distances.min()) < 0.15, (cx, cy)
    assert not np.any(np.hypot(stars[:, 0] - 116.0, stars[:, 1] - 114.0) < 3.0)  # margem da borda
    assert not np.any(np.hypot(stars[:, 0] - 42.5, stars[:, 1] - 70.0) < 4.0)  # blend rejeitado
    i1, i2, sep = match_mutual_nearest(
        np.array([10.0, 10.001]), np.array([20.0, 20.0]),
        np.array([10.0001, 11.0]), np.array([20.0, 20.0]), radius_arcsec=2.0)
    assert list(i1) == [0] and list(i2) == [0] and sep[0] < 1.0
    ra, dec = propagate_proper_motion(
        np.array([100.0]), np.array([0.0]), np.array([36.0]), np.array([-72.0]), 2016.0, 1999.5)
    assert abs(ra[0] - (100.0 + 36.0 * (1999.5 - 2016.0) / 3.6e6)) < 1e-12
    assert abs(dec[0] - (-72.0 * (1999.5 - 2016.0) / 3.6e6)) < 1e-12
    ra_polar, dec_polar = propagate_proper_motion(
        np.array([100.0]), np.array([80.0]), np.array([36.0]), np.array([-72.0]), 2016.0, 1999.5,
    )
    expected_polar = 100.0 + 36.0 * (1999.5 - 2016.0) / (3.6e6 * math.cos(math.radians(80.0)))
    assert abs(ra_polar[0] - expected_polar) < 1e-12
    assert abs(dec_polar[0] - (80.0 - 72.0 * (1999.5 - 2016.0) / 3.6e6)) < 1e-12
    with pytest.raises(ValueError, match="polo"):
        propagate_proper_motion(np.array([0.0]), np.array([90.0]), np.array([1.0]), np.array([0.0]), 2016.0, 1999.5)
    # Empates equidistantes são ambíguos e não podem virar um par arbitrário.
    tie1, tie2, tie_sep = match_mutual_nearest(
        np.array([10.0]), np.array([20.0]),
        np.array([9.9999, 10.0001]), np.array([20.0, 20.0]), radius_arcsec=2.0,
    )
    assert len(tie1) == len(tie2) == len(tie_sep) == 0
    stats = residual_statistics(np.array([0.1] * 50 + [30.0]), np.array([-0.2] * 50 + [-40.0]))
    assert stats["median_dra_arcsec"] == pytest.approx(0.1) and stats["median_ddec_arcsec"] == pytest.approx(-0.2)
    assert stats["robust_sigma_dra_arcsec"] < 0.05 and stats["n"] == 51


# --------------------------------------------------------------------------- C3
def test_c3_planetary_validation_against_horizons():
    protocol = load_protocol()
    result = validate_planetary(VALIDATION_ROOT, protocol)
    gates = {gate["id"]: gate for gate in result["gates"]}
    assert set(gates) == {f"P{i}" for i in range(1, 10)}
    for gate in gates.values():
        assert gate["passed"] is True, gate
    assert result["all_passed"] is True
    objects = {obj["id"] for obj in protocol["planetary"]["objects"]}
    assert set(result["objects"]) == objects
    offsets = [str(o) for o in protocol["planetary"]["offsets_days"]]
    eccentricities = []
    for oid, data in result["objects"].items():
        assert set(data["propagation_error_au"]) == set(offsets)
        assert all(math.isfinite(v) and v >= 0 for v in data["propagation_error_au"].values())
        assert math.isfinite(data["sbdb_vs_horizons_position_au"])
        eccentricities.append(data["e"])
    assert min(eccentricities) <= 0.1 and max(eccentricities) >= 0.8
    envelope = result["informational"]["envelope"]
    for oid in objects:
        assert set(envelope[oid]) == {repr(r) for r in protocol["planetary"]["informational"]["envelope_position_requirements_au"]}
        values = [envelope[oid][key] for key in sorted(envelope[oid], key=float)]
        assert values == sorted(values)  # requisito mais frouxo nunca reduz o envelope
    assert result["informational"]["gated"] is False

    # controle negativo: perturbar o nó ascendente deve reprovar P1
    obj = load_planetary_object(VALIDATION_ROOT, "ceres")
    threshold = protocol["planetary"]["gates"]["P1_epoch_position_au_max"]
    base = epoch_state_error(obj["elements"], obj["vector"])
    assert base["position_au"] <= threshold
    bad = dict(obj["elements"])
    bad["node_deg"] = bad["node_deg"] + 1e-6
    assert epoch_state_error(bad, obj["vector"])["position_au"] > threshold
    swapped = dict(obj["elements"])
    swapped["node_deg"], swapped["argp_deg"] = obj["elements"]["argp_deg"], obj["elements"]["node_deg"]
    assert epoch_state_error(swapped, obj["vector"])["position_au"] > 1e-3


# --------------------------------------------------------------------------- C4
def test_c4_astronomy_validation_against_gaia():
    protocol = load_protocol()
    result = validate_astronomy(VALIDATION_ROOT, protocol)
    gates = {gate["id"]: gate for gate in result["gates"]}
    assert set(gates) == {"A1", "A2", "A3", "A4", "A5"}
    for gate in gates.values():
        assert gate["passed"] is True, gate
    assert result["all_passed"] is True
    gate_cfg = protocol["astronomy"]["gates"]
    assert set(result["fields"]) == {f["id"] for f in protocol["astronomy"]["fields"]}
    for fid, data in result["fields"].items():
        assert data["n_matched"] >= gate_cfg["A3_min_matched_stars"], fid
        assert max(abs(data["median_dra_arcsec"]), abs(data["median_ddec_arcsec"])) <= gate_cfg["A1_median_offset_arcsec_max"], fid
        assert math.isfinite(data["robust_sigma_dra_arcsec"]) and math.isfinite(data["robust_sigma_ddec_arcsec"])
    assert "HST_WFPC2" in result["independent_wcs"]
    for label, data in result["independent_wcs"].items():
        assert data["pix2world_deg_max"] <= gate_cfg["A4_pix2world_deg_max"], label

    # controle negativo: deslocar CRPIX em meio pixel deve reprovar A1 no mesmo campo
    field = load_astronomy_field(VALIDATION_ROOT, "F1", protocol)
    analysis = protocol["astronomy"]["analysis"]
    base = measure_field(field["image"], field["wcs"], field["catalogue"], analysis)
    threshold = gate_cfg["A1_median_offset_arcsec_max"]
    assert max(abs(base["median_dra_arcsec"]), abs(base["median_ddec_arcsec"])) <= threshold
    for shift in ((0.5, 0.0), (0.0, 0.5), (-0.5, 0.5)):
        shifted = field["wcs"].deepcopy()
        shifted.wcs.crpix = shifted.wcs.crpix + np.array(shift)
        bad = measure_field(field["image"], shifted, field["catalogue"], analysis)
        assert max(abs(bad["median_dra_arcsec"]), abs(bad["median_ddec_arcsec"])) > threshold, shift
    # e um erro de convenção origem-0/origem-1 (um pixel) também seria denunciado
    off_by_one = field["wcs"].deepcopy()
    off_by_one.wcs.crpix = off_by_one.wcs.crpix + np.array([1.0, 1.0])
    worse = measure_field(field["image"], off_by_one, field["catalogue"], analysis)
    assert max(abs(worse["median_dra_arcsec"]), abs(worse["median_ddec_arcsec"])) > 2 * threshold


# --------------------------------------------------------------------------- C5
def test_c5_geospatial_validation_against_independent_crs():
    protocol = load_protocol()
    result = validate_geospatial(protocol)
    gates = {gate["id"]: gate for gate in result["gates"]}
    assert set(gates) == {"G1", "G2", "G3", "G4", "G5"}
    for gate in gates.values():
        assert gate["passed"] is True, gate
    assert result["all_passed"] is True
    assert result["sample"]["n_points"] == protocol["geospatial"]["sampling"]["n_points"]
    cfg = protocol["geospatial"]["gates"]
    sample = geospatial_sample(protocol)
    assert utm_forward_max_error_m(sample, k0=0.9996) <= cfg["G3_utm_forward_m_max"]
    assert web_mercator_forward_max_error_m(sample) <= cfg["G1_web_mercator_forward_m_max"]
    # controles negativos: k0 e raio errados precisam ser denunciados em metros
    assert utm_forward_max_error_m(sample, k0=0.9995) > 1.0
    assert web_mercator_forward_max_error_m(sample, a=6371007.0) > 1.0
    # a amostra é determinística (semente do protocolo)
    again = geospatial_sample(protocol)
    assert np.array_equal(sample["lon"], again["lon"]) and np.array_equal(sample["lat"], again["lat"])


# --------------------------------------------------------------------------- C6
def _record_base(kind: str, fingerprint: str) -> dict:
    if kind == "replication":
        return {
            "kind": "replication", "replicator": "Laboratório Independente de Teste",
            "organization": "Instituição Externa", "independent_of_authors": True,
            "date": "2026-12-20", "command": "python -m marceloclaro.science.cli validate",
            "environment": {"os": "Linux", "python": "3.12", "packages": {"numpy": "2.5.5"}},
            "report_fingerprint": fingerprint, "notes": "registro de teste",
        }
    return {
        "kind": "certification", "issuer": "Organismo Externo de Avaliação",
        "issuer_type": "accredited_body", "certificate_id": "TESTE-0001",
        "scope": ["geospatial", "astronomy", "planetary"], "issued_at": "2026-12-20",
        "valid_until": "2099-12-31", "verification_url": "https://exemplo.invalid/certificado/TESTE-0001",
        "subject_fingerprint": fingerprint,
        "human_verification": {"verified_by": "Revisora Humana", "verified_at": "2026-12-21",
                               "method": "conferência no portal do emissor"},
    }


def _copy_root(tmp_path: Path, name: str) -> Path:
    root = tmp_path / name
    shutil.copytree(VALIDATION_ROOT, root)
    return root


def test_c6_maturity_assessment_fails_closed_on_certification(tmp_path):
    result = assess()
    assert result["levels"] == list(LEVELS)
    assert result["level"] == "engineering_beta", result
    assert result["externally_certified"] is False and result["validation_candidate"] is False
    assert result["production_ready"] is False and result["scientific_validation"] is False
    assert result["external_validation"] is False and result["blocking"] == []
    fingerprint = result["fingerprint"]
    assert re.fullmatch(r"[0-9a-f]{64}", fingerprint)
    assert assess()["fingerprint"] == fingerprint  # estável entre execuções
    assert result["basis"]["gates_passed"] == result["basis"]["gates_total"] >= 28
    assert result["basis"]["protocol_sha256"] == protocol_sha256()

    # a avaliação recomputa a validação: adulterar protocolo, dado ou gate derruba o nível
    root = _copy_root(tmp_path, "protocolo")
    protocol = json.loads((root / "protocol.json").read_text(encoding="utf-8"))
    protocol["geospatial"]["gates"]["G3_utm_forward_m_max"] = 1.0  # relaxa um gate
    (root / "protocol.json").write_text(json.dumps(protocol), encoding="utf-8")
    tampered = assess(root=root)
    assert tampered["level"] == "engineering_alpha" and "protocol_not_registered" in tampered["blocking"]

    root = _copy_root(tmp_path, "dados")
    target = next(root.glob("planetary/horizons_vectors_ceres*.txt"))
    target.write_bytes(target.read_bytes() + b" ")
    broken = assess(root=root)
    assert broken["level"] == "engineering_alpha" and "manifest_integrity_failed" in broken["blocking"]

    # registros externos: formato, autoria, vínculo e atestado humano
    good_cert = _record_base("certification", fingerprint)
    assert validate_record(good_cert, "certification", expected_fingerprint=fingerprint)["valid"] is True
    for label, mutate, problem in (
        ("autoemitido", lambda r: r.__setitem__("issuer", "Core Science Framework"), "self_issued"),
        ("IA", lambda r: r.__setitem__("issuer", "Claude AI"), "self_issued"),
        ("outro fingerprint", lambda r: r.__setitem__("subject_fingerprint", "0" * 64), "fingerprint_mismatch"),
        ("sem atestado", lambda r: r.pop("human_verification"), "missing_human_verification"),
        ("escopo parcial", lambda r: r.__setitem__("scope", ["geospatial"]), "partial_scope"),
        ("expirado", lambda r: r.__setitem__("valid_until", "2020-01-01"), "expired"),
        ("url insegura", lambda r: r.__setitem__("verification_url", "http://x.invalid/c"), "insecure_verification_url"),
    ):
        record = copy.deepcopy(good_cert)
        mutate(record)
        verdict = validate_record(record, "certification", expected_fingerprint=fingerprint)
        assert verdict["valid"] is False and problem in verdict["problems"], (label, verdict)
    author_replication = _record_base("replication", fingerprint)
    author_replication["independent_of_authors"] = False
    assert "not_independent" in validate_record(
        author_replication, "replication", expected_fingerprint=fingerprint)["problems"]

    root = _copy_root(tmp_path, "registros")
    (root / "certification").mkdir()
    (root / "certification" / "auto.json").write_text(
        json.dumps({**good_cert, "issuer": "Core Science Framework"}), encoding="utf-8")
    only_self = assess(root=root)
    assert only_self["level"] == "engineering_beta" and only_self["externally_certified"] is False
    assert only_self["certification"]["self_issued_rejected"] == 1

    (root / "replications").mkdir()
    (root / "replications" / "lab.json").write_text(
        json.dumps(_record_base("replication", fingerprint)), encoding="utf-8")
    replicated = assess(root=root)
    assert replicated["level"] == "validation_candidate" and replicated["validation_candidate"] is True
    assert replicated["externally_certified"] is False

    (root / "certification" / "externo.json").write_text(json.dumps(good_cert), encoding="utf-8")
    certified = assess(root=root)
    assert certified["level"] == "externally_certified" and certified["externally_certified"] is True
    assert certified["certification"]["authenticity_verified_by_core"] is False
    assert certified["production_ready"] is False

    # certificado não "lava" evidência adulterada: o fingerprint muda e o vínculo cai
    root = _copy_root(tmp_path, "lavagem")
    (root / "certification").mkdir()
    (root / "certification" / "externo.json").write_text(json.dumps(good_cert), encoding="utf-8")
    protocol = json.loads((root / "protocol.json").read_text(encoding="utf-8"))
    protocol["astronomy"]["gates"]["A3_min_matched_stars"] = 1
    (root / "protocol.json").write_text(json.dumps(protocol), encoding="utf-8")
    laundered = assess(root=root)
    assert laundered["level"] == "engineering_alpha" and laundered["externally_certified"] is False


# --------------------------------------------------------------------------- C7
def test_c7_cli_docs_and_honest_claims(tmp_path, capsys):
    output = tmp_path / "report.json"
    assert main(["validate", "--output", str(output)]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed == json.loads(output.read_text(encoding="utf-8"))
    assert printed["all_gates_passed"] is True
    assert printed["external_validation"] is False and printed["scientific_validation"] is False
    assert printed["certified"] is False and printed["network_access"] == "not_used"
    assert printed["protocol_registered"] is True

    # Mesmo com todos os gates verdes, um protocolo não registrado não recebe
    # código de sucesso no CLI validate.
    unregistered = tmp_path / "protocolo-nao-registrado"
    shutil.copytree(VALIDATION_ROOT, unregistered)
    changed = json.loads((unregistered / "protocol.json").read_text(encoding="utf-8"))
    changed["astronomy"]["analysis"]["detection"]["nsigma"] = 7.0
    (unregistered / "protocol.json").write_text(json.dumps(changed), encoding="utf-8")
    changed_hash = hashlib.sha256((unregistered / "protocol.json").read_bytes()).hexdigest()
    changed_manifest = json.loads((unregistered / "manifest.json").read_text(encoding="utf-8"))
    changed_manifest["protocol_sha256"] = changed_hash
    (unregistered / "manifest.json").write_text(json.dumps(changed_manifest), encoding="utf-8")
    assert main(["validate", "--root", str(unregistered)]) == 1
    unregistered_result = json.loads(capsys.readouterr().out)
    assert unregistered_result["all_gates_passed"] is True
    assert unregistered_result["protocol_registered"] is False

    assert main(["assess"]) == 0
    assessed = json.loads(capsys.readouterr().out)
    assert assessed["level"] == "engineering_beta" and assessed["externally_certified"] is False

    assert main(["status"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["framework_version"] == FRAMEWORK_VERSION == "0.2.0"
    assert status["maturity"]["scientific_validation"] is False and status["maturity"]["production_ready"] is False
    assert "assess" in status["assessment_hint"]

    assert main(["acquire", "--root", str(tmp_path / "acq")]) == 2
    refusal = json.loads(capsys.readouterr().out)
    assert refusal["status"] == "error" and "--execute" in refusal["error"]
    with patch.object(urllib.request, "urlopen", side_effect=OSError("rede bloqueada")):
        assert main(["acquire", "--execute", "--root", str(tmp_path / "acq2")]) == 2
    network_error = json.loads(capsys.readouterr().out)
    assert network_error["status"] == "error" and "rede bloqueada" in network_error["error"]

    # documentação honesta
    doc = (REPO_ROOT / "docs" / "SCIENCE_VALIDATION.md").read_text(encoding="utf-8")
    for needle in (
        "pré-registr", protocol_sha256()[:16], "engineering_beta", "externally_certified",
        "não é certificação", "envelope de validade", "CC BY-NC 3.0 IGO", "Horizons", "Gaia",
        "Lacunas", "certificação externa", "replicação independente",
    ):
        assert needle in doc, needle
    framework_doc = (REPO_ROOT / "docs" / "SCIENCE_FRAMEWORK.md").read_text(encoding="utf-8")
    for needle in ("python -m marceloclaro.science.cli validate", "python -m marceloclaro.science.cli assess",
                   "SCIENCE_VALIDATION.md", "engineering_beta"):
        assert needle in framework_doc, needle
    for text in (doc, framework_doc):
        assert not re.findall(r"(?i)(?<!não )(?:está|foi) (?:cientificamente )?certificad[oa]", text)
        assert not re.search(r"(?i)\bqualis\s*a1\b(?!.*não)", text) or "não" in text

    # a R1430 permanece verde (mesma suíte, processo separado). O subprocesso
    # herda o PYTHONPATH do pai: o runner SDD expõe as dependências científicas
    # por PYTHONPATH, e não pela instalação base do interpretador.
    inherited_path = os.environ.get("PYTHONPATH", "")
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_r1430_science_framework.py", "-q", "-p", "no:cacheprovider"],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=300, check=False,
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join(part for part in (str(REPO_ROOT), inherited_path) if part),
            "PYTHONDONTWRITEBYTECODE": "1",
        },
    )
    assert completed.returncode == 0, completed.stdout[-2000:] + completed.stderr[-1000:]

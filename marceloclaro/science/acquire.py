"""Aquisição explícita das referências públicas, separada da validação offline.

Nenhum teste chama a rede. O único caminho que baixa dados exige execute=True,
restringe hosts HTTPS, não envia credenciais/dados pessoais e grava hashes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .provenance import (
    SHA256_RE,
    load_json_file,
    sha256_file,
    validate_validation_manifest_document,
)
from .refdata import (
    parse_gaia_csv,
    parse_horizons_elements,
    parse_horizons_vectors,
    parse_sbdb_fullprec,
)

SBDB_URL = "https://ssd-api.jpl.nasa.gov/sbdb.api"
HORIZONS_URL = "https://ssd.jpl.nasa.gov/api/horizons.api"
GAIA_URL = "https://gea.esac.esa.int/tap-server/tap/sync"
HIPS_URL = "https://alasky.cds.unistra.fr/hips-image-services/hips2fits"
ALLOWED_HOSTS = {
    "ssd-api.jpl.nasa.gov", "ssd.jpl.nasa.gov", "gea.esac.esa.int", "alasky.cds.unistra.fr",
}
MAX_DOWNLOAD_BYTES = 8 * 1024 * 1024
Fetch = Callable[[str, Mapping[str, str]], bytes]

_JPL_TERMS = (
    "Dados obtidos da API pública oficial NASA/JPL; manter atribuição. O Core não "
    "relicencia os dados nem afirma uma licença geral ausente na resposta."
)
_HIPS_TERMS = (
    "Recorte 2MASS servido pelo CDS HiPS/hips2fits; exige reconhecimento 2MASS e "
    "CDS. Dados de terceiros não são relicenciados pelo Core."
)
_GAIA_TERMS = (
    "ESA/Gaia/DPAC sob CC BY-NC 3.0 IGO; atribuição e uso não comercial. "
    "Licença: https://www.cosmos.esa.int/web/gaia-users/license"
)


def build_horizons_params(
    spkid: int | str,
    ephem_type: str,
    start_jd: float,
    stop_jd: float,
    step_days: float,
) -> dict[str, str]:
    if type(spkid) is int and spkid > 0:
        command = str(spkid)
    elif isinstance(spkid, str) and re.fullmatch(r"(?:DES=)?[0-9]+;", spkid):
        command = spkid
    else:
        raise ValueError("SPK-ID ou comando Horizons inválido")
    if ephem_type not in {"VECTORS", "ELEMENTS"}:
        raise ValueError("Tipo Horizons inválido")
    if not all(math.isfinite(float(value)) for value in (start_jd, stop_jd, step_days)):
        raise ValueError("Tempo Horizons deve ser finito")
    params = {
        "format": "text",
        "COMMAND": f"'{command}'",
        "OBJ_DATA": "'NO'",
        "MAKE_EPHEM": "'YES'",
        "EPHEM_TYPE": f"'{ephem_type}'",
        "CENTER": "'500@10'",
        "REF_PLANE": "'ECLIPTIC'",
        "REF_SYSTEM": "'ICRF'",
        "START_TIME": f"'JD {start_jd:.9f}'",
        "STOP_TIME": f"'JD {stop_jd:.9f}'",
        "STEP_SIZE": f"'{step_days:g} d'",
        "TIME_TYPE": "'TDB'",
        "OUT_UNITS": "'AU-D'",
        "CSV_FORMAT": "'YES'",
        "VEC_CORR": "'NONE'",
    }
    if ephem_type == "VECTORS":
        params["VEC_TABLE"] = "'2'"
        params["VEC_LABELS"] = "'NO'"
    else:
        params["ELM_LABELS"] = "'NO'"
    return params


def _http_fetch(url: str, params: Mapping[str, str], *, timeout: float = 60.0) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise PermissionError(f"Host de aquisição não autorizado: {url}")
    full_url = url + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(
        full_url,
        headers={"User-Agent": "OpenCode-Core-Science-Validation/0.2 (public research data)"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        final = urllib.parse.urlparse(response.geturl())
        if final.scheme != "https" or final.hostname not in ALLOWED_HOSTS:
            raise PermissionError("Redirecionamento para host não autorizado")
        data = response.read(MAX_DOWNLOAD_BYTES + 1)
    if len(data) > MAX_DOWNLOAD_BYTES:
        raise ValueError("Resposta excede o limite de download")
    return data


def _fits_header(data: bytes) -> dict[str, Any]:
    if not data.startswith(b"SIMPLE  =") or len(data) % 2880:
        raise ValueError("Resposta hips2fits não é FITS primário válido")
    cards: dict[str, Any] = {}
    for offset in range(0, len(data), 2880):
        block = data[offset:offset + 2880]
        for index in range(0, 2880, 80):
            card = block[index:index + 80].decode("ascii")
            key = card[:8].strip()
            if key == "END":
                return cards
            if card[8:10] == "= ":
                raw = card[10:].split("/")[0].strip()
                if raw.startswith("'"):
                    value: Any = raw.strip("'").strip()
                else:
                    try:
                        value = int(raw)
                    except ValueError:
                        try:
                            value = float(raw.replace("D", "E"))
                        except ValueError:
                            value = raw
                cards[key] = value
    raise ValueError("Cabeçalho FITS sem cartão END")


def _source_url(url: str, params: Mapping[str, str]) -> str:
    return url + "?" + urllib.parse.urlencode(params)


def run_acquisition(
    *,
    root: str | Path,
    protocol: Mapping[str, Any],
    execute: bool = False,
    fetch: Fetch | None = None,
    pause_seconds: float = 1.5,
    now: str | None = None,
    protocol_sha256_value: str | None = None,
    protocol_source: str | Path | None = None,
) -> dict[str, Any]:
    """Baixa, confere e só depois grava o conjunto completo de referências."""
    if not execute:
        raise PermissionError("Rede recusada: aquisição exige execute=True (CLI: --execute)")
    if pause_seconds < 0.0 or not math.isfinite(pause_seconds):
        raise ValueError("Pausa entre requisições inválida")
    root_path = Path(root)
    manifest_path = root_path / "manifest.json"
    if manifest_path.exists():
        raise FileExistsError(f"Manifesto já existe; aquisição não sobrescreve: {manifest_path}")
    if now is None:
        retrieved_at = datetime.now(timezone.utc).date().isoformat()
    else:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", now):
            raise ValueError("Data de aquisição deve ser YYYY-MM-DD")
        datetime.fromisoformat(now)
        retrieved_at = now
    canonical_digest = hashlib.sha256(
        json.dumps(protocol, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    if protocol_sha256_value is None:
        digest = canonical_digest
    else:
        if not SHA256_RE.fullmatch(protocol_sha256_value):
            raise ValueError("SHA-256 de protocolo inválido")
        if protocol_source is None:
            raise ValueError("Hash de protocolo externo exige protocol_source para verificação")
        source = Path(protocol_source)
        if sha256_file(source) != protocol_sha256_value:
            raise ValueError("SHA-256 fornecido diverge do arquivo do protocolo")
        if load_json_file(source) != dict(protocol):
            raise ValueError("Protocolo efetivo diverge do documento associado ao hash")
        digest = protocol_sha256_value
    downloader = fetch or _http_fetch
    pending: list[dict[str, Any]] = []
    requests = 0

    def download(
        *,
        kind: str,
        subject: str,
        domain: str,
        local_path: str,
        url: str,
        params: Mapping[str, str],
        credit: str,
        terms_note: str,
        license_note: str,
        data_kind: str,
        limitations: list[str],
    ) -> bytes:
        nonlocal requests
        if requests:
            time.sleep(pause_seconds)
        requests += 1
        data = downloader(url, params)
        if not isinstance(data, bytes) or not data or len(data) > MAX_DOWNLOAD_BYTES:
            raise ValueError(f"Resposta vazia ou excessiva para {kind}/{subject}")
        artifact = {
            "id": f"{kind}_{subject}",
            "kind": kind,
            "subject": subject,
            "domain": domain,
            "local_path": local_path,
            "source_url": _source_url(url, params),
            "retrieved_at": retrieved_at,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "role": "validation_reference",
            "data_kind": data_kind,
            "credit": credit,
            "terms_note": terms_note,
            "license": license_note,
            "limitations": limitations,
        }
        pending.append({"artifact": artifact, "data": data})
        return data

    for obj in protocol["planetary"]["objects"]:
        oid, spkid = str(obj["id"]), int(obj["spkid"])
        sbdb_params = {"sstr": str(spkid), "full-prec": "true"}
        sbdb_raw = download(
            kind="sbdb_fullprec", subject=oid, domain="planetary",
            local_path=f"planetary/sbdb_fullprec_{oid}.json", url=SBDB_URL, params=sbdb_params,
            credit="NASA/JPL Solar System Dynamics — Small-Body Database API (SBDB)",
            terms_note=_JPL_TERMS, license_note="Termos NASA/JPL; nenhuma relicença pelo Core",
            data_kind="json", limitations=["Solução orbital e época específicas; não é efeméride de precisão."],
        )
        sbdb = parse_sbdb_fullprec(sbdb_raw)
        epoch = sbdb["epoch_jd"]
        horizons = protocol["planetary"]["horizons"]
        span, step = float(horizons["span_days"]), float(horizons["step_days"])
        horizons_command = obj.get("horizons_command", spkid)
        vector_params = build_horizons_params(horizons_command, "VECTORS", epoch - span, epoch + span, step)
        vector_raw = download(
            kind="horizons_vectors", subject=oid, domain="planetary",
            local_path=f"planetary/horizons_vectors_{oid}.txt", url=HORIZONS_URL, params=vector_params,
            credit="NASA/JPL Horizons On-Line Ephemeris System, vetores heliocêntricos J2000",
            terms_note=_JPL_TERMS, license_note="Termos NASA/JPL; nenhuma relicença pelo Core",
            data_kind="text", limitations=["Produto e solução orbital dependentes da data da consulta."],
        )
        vectors = parse_horizons_vectors(vector_raw)
        expected_rows = round(2 * span / step) + 1
        if len(vectors) != expected_rows or abs(vectors[0]["jd"] - (epoch - span)) > 1e-6:
            raise ValueError(f"Grade Horizons VECTORS divergente para {oid}")
        element_params = build_horizons_params(horizons_command, "ELEMENTS", epoch, epoch + 1.0, 1.0)
        element_raw = download(
            kind="horizons_elements", subject=oid, domain="planetary",
            local_path=f"planetary/horizons_elements_{oid}.txt", url=HORIZONS_URL, params=element_params,
            credit="NASA/JPL Horizons On-Line Ephemeris System, elementos osculantes J2000",
            terms_note=_JPL_TERMS, license_note="Termos NASA/JPL; nenhuma relicença pelo Core",
            data_kind="text", limitations=["Elementos osculantes válidos na época; não são elementos médios."],
        )
        elements = parse_horizons_elements(element_raw)
        if not any(abs(row["jd"] - epoch) < 1e-6 for row in elements):
            raise ValueError(f"Horizons ELEMENTS não contém a época SBDB de {oid}")

    imaging = protocol["astronomy"]["imaging"]
    catalogue_cfg = protocol["astronomy"]["catalogue"]
    for field in protocol["astronomy"]["fields"]:
        fid, ra, dec = str(field["id"]), float(field["ra_deg"]), float(field["dec_deg"])
        fits_params = {
            "hips": str(imaging["hips"]), "width": str(imaging["width_px"]),
            "height": str(imaging["height_px"]), "fov": str(imaging["fov_deg"]),
            "projection": str(imaging["projection"]), "coordsys": str(imaging["coordsys"]),
            "ra": f"{ra:.9f}", "dec": f"{dec:.9f}", "format": str(imaging["format"]),
        }
        fits_raw = download(
            kind="hips2fits_fits", subject=fid, domain="astronomy",
            local_path=f"astronomy/hips2fits_2massj_{fid}.fits", url=HIPS_URL, params=fits_params,
            credit="2MASS (UMass/IPAC-Caltech, NASA/NSF); HiPS e hips2fits do CDS (CNRS/Unistra)",
            terms_note=_HIPS_TERMS, license_note="Termos 2MASS/CDS; nenhuma relicença pelo Core",
            data_kind="fits", limitations=["Recorte de imagem, não catálogo 2MASS nem fotometria calibrada."],
        )
        header = _fits_header(fits_raw)
        if (
            int(header.get("NAXIS1", 0)) != int(imaging["width_px"])
            or int(header.get("NAXIS2", 0)) != int(imaging["height_px"])
            or header.get("CTYPE1") != "RA---TAN" or header.get("CTYPE2") != "DEC--TAN"
        ):
            raise ValueError(f"Cabeçalho FITS inesperado no campo {fid}")
        query = (
            "SELECT source_id,ra,dec,pmra,pmdec,phot_g_mean_mag,ref_epoch "
            f"FROM {catalogue_cfg['table']} WHERE 1=CONTAINS(POINT('ICRS',ra,dec),"
            f"CIRCLE('ICRS',{ra:.9f},{dec:.9f},{float(catalogue_cfg['radius_deg']):.9f})) "
            f"AND phot_g_mean_mag BETWEEN {float(catalogue_cfg['g_min']):.6f} "
            f"AND {float(catalogue_cfg['g_max']):.6f} AND pmra IS NOT NULL AND pmdec IS NOT NULL"
        )
        gaia_params = {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": query}
        gaia_raw = download(
            kind="gaia_csv", subject=fid, domain="astronomy",
            local_path=f"third_party_nc/gaia_dr3_{fid}.csv", url=GAIA_URL, params=gaia_params,
            credit="ESA/Gaia/DPAC, Gaia Data Release 3 (Gaia Collaboration, 2023)",
            terms_note=_GAIA_TERMS, license_note="CC BY-NC 3.0 IGO — uso não comercial e atribuição",
            data_kind="csv", limitations=["Posições propagadas linearmente; sem paralaxe radial ou covariância."],
        )
        parse_gaia_csv(gaia_raw)

    manifest = {
        "schema_version": 1,
        "package": "science_validation_references",
        "protocol_sha256": digest,
        "external_validation": False,
        "scientific_validation": False,
        "artifacts": [item["artifact"] for item in pending],
        "global_limitations": [
            "Hashes comprovam bytes locais, não autenticidade criptográfica da origem.",
            "Aquisição é uma captura datada de serviços externos, não uma replicação independente.",
        ],
    }
    validate_validation_manifest_document(manifest)
    for item in pending:
        target = root_path / item["artifact"]["local_path"]
        if target.exists():
            raise FileExistsError(f"Artefato já existe; aquisição não sobrescreve: {target}")
    created: list[Path] = []
    try:
        for item in pending:
            target = root_path / item["artifact"]["local_path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                created.append(target)
                stream.write(item["data"])
        with manifest_path.open("x", encoding="utf-8") as stream:
            created.append(manifest_path)
            json.dump(manifest, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write("\n")
    except Exception:
        # Só remove arquivos criados com modo exclusivo nesta transação. Uma
        # interrupção fatal ainda pode deixar resíduo, que falha fechado.
        for path in reversed(created):
            path.unlink(missing_ok=True)
        raise
    return {
        "status": "acquired",
        "root": str(root_path),
        "artifact_count": len(pending),
        "request_count": requests,
        "retrieved_at": retrieved_at,
        "protocol_sha256": digest,
        "network_access": "explicit_execute",
        "external_validation": False,
        "scientific_validation": False,
    }

"""Descoberta e validação dos artefatos de referência persistentes."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import FRAMEWORK_VERSION
from .astronomy import validate_real_fits
from .geospatial import validate_real_geotiff
from .planetary import validate_sbdb_consistency
from .provenance import (
    load_json_artifact,
    safe_artifact_path,
    validate_manifest_document,
    verify_artifact,
)

DATA_ROOT = Path(__file__).resolve().parents[2] / "data" / "science_framework"


def load_manifest(root: str | Path = DATA_ROOT) -> dict[str, Any]:
    """Carrega e valida o manifesto local, sem executar código ou abrir rede."""
    path = Path(root) / "manifest.json"
    if not path.is_file():
        raise FileNotFoundError(f"Manifesto ausente: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    return validate_manifest_document(value)


def artifact_record(artifact_id: str, *, root: str | Path = DATA_ROOT) -> dict[str, Any]:
    for artifact in load_manifest(root)["artifacts"]:
        if artifact["id"] == artifact_id:
            return dict(artifact)
    raise KeyError(f"Artefato não registrado: {artifact_id}")


def artifact_path(artifact_id: str, *, root: str | Path = DATA_ROOT) -> Path:
    try:
        artifact = artifact_record(artifact_id, root=root)
    except KeyError as exc:
        raise FileNotFoundError(str(exc)) from exc
    return safe_artifact_path(root, artifact["local_path"])


def verify_manifest(*, root: str | Path = DATA_ROOT) -> dict[str, Any]:
    """Verifica integridade de todos os artefatos e seus caminhos contidos."""
    manifest = load_manifest(root)
    checked = []
    for artifact in manifest["artifacts"]:
        path = safe_artifact_path(root, artifact["local_path"])
        result = verify_artifact(path, artifact["sha256"], artifact["bytes"])
        checked.append({"id": artifact["id"], "sha256": result["sha256"]})
    return {
        "ok": True,
        "artifact_count": len(checked),
        "artifacts": checked,
        "external_validation": False,
        "scientific_validation": False,
    }


def validate_reference_datasets(*, root: str | Path = DATA_ROOT) -> dict[str, Any]:
    """Valida os três domínios usando exclusivamente arquivos locais."""
    integrity = verify_manifest(root=root)
    manifest = load_manifest(root)
    domains: dict[str, Any] = {}
    for artifact in manifest["artifacts"]:
        path = safe_artifact_path(root, artifact["local_path"])
        expected = artifact["expected"]
        domain = artifact["domain"]
        if domain == "geospatial":
            result = validate_real_geotiff(path, expected)
        elif domain == "astronomy":
            result = validate_real_fits(path, expected)
        elif domain == "planetary":
            record = load_json_artifact(path, artifact["sha256"], artifact["bytes"])
            result = validate_sbdb_consistency(
                record,
                period_relative_tolerance=expected["period_relative_tolerance"],
                q_ad_tolerance_au=expected["q_ad_tolerance_au"],
                mean_motion_relative_tolerance=expected["mean_motion_relative_tolerance"],
            )
            if result["object"] != expected["object_fullname"] or result["orbit_id"] != expected["orbit_id"]:
                raise ValueError("Referência SBDB divergente do objeto esperado")
            if result["within_tolerance"] is not True:
                raise ValueError("Referência SBDB fora das tolerâncias declaradas")
        else:
            raise ValueError(f"Domínio não suportado: {domain}")
        domains[domain] = {"passed": True, "artifact_id": artifact["id"], "result": result}
    return {
        "framework_version": FRAMEWORK_VERSION,
        "status": "local_engineering_validated",
        "scope": "local_engineering_validation",
        "external_validation": False,
        "scientific_validation": False,
        "network_access": "not_used",
        "domains": domains,
        "manifest": integrity,
        "limitations": manifest.get("global_limitations", []),
    }

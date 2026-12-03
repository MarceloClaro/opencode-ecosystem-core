"""Descoberta e validação dos artefatos de referência persistentes."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from . import FRAMEWORK_VERSION
from .provenance import (
    ALLOWED_DOMAINS,
    load_json_artifact,
    load_json_file,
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
    return validate_manifest_document(load_json_file(path))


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
    """Valida os três domínios usando exclusivamente arquivos locais.

    Uma falha de domínio é registrada como falha, nunca convertida em sucesso.
    A cobertura completa e a aprovação dos três domínios são exigidas para o
    status `local_engineering_validated`.
    """
    integrity = verify_manifest(root=root)
    manifest = load_manifest(root)
    domains: dict[str, Any] = {}
    for artifact in manifest["artifacts"]:
        path = safe_artifact_path(root, artifact["local_path"])
        expected = artifact["expected"]
        domain = artifact["domain"]
        try:
            if domain == "geospatial":
                from .geospatial import validate_real_geotiff
                result = validate_real_geotiff(path, expected)
            elif domain == "astronomy":
                from .astronomy import validate_real_fits
                result = validate_real_fits(path, expected)
            elif domain == "planetary":
                from .planetary import validate_sbdb_consistency
                required = {
                    "object_fullname", "orbit_id", "period_relative_tolerance",
                    "q_ad_tolerance_au", "mean_motion_relative_tolerance",
                }
                if set(expected) != required:
                    raise ValueError("Campos SBDB esperados ausentes ou desconhecidos")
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
        except (ValueError, TypeError, OSError, ImportError, KeyError, ArithmeticError) as exc:
            domains[domain] = {
                "passed": False,
                "artifact_id": artifact["id"],
                "error": str(exc),
            }
    complete = set(domains) == ALLOWED_DOMAINS and all(item["passed"] for item in domains.values())
    return {
        "framework_version": FRAMEWORK_VERSION,
        "status": "local_engineering_validated" if complete else "failed",
        "all_passed": complete,
        "scope": "local_engineering_validation",
        "external_validation": False,
        "scientific_validation": False,
        "network_access": "not_used",
        "domains": domains,
        "manifest": integrity,
        "limitations": manifest.get("global_limitations", []),
    }

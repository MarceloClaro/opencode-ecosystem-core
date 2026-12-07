"""Escada de maturidade com evidência recomputada e certificação fail-closed.

O Core valida a forma e o vínculo dos registros, jamais a autenticidade do
emissor. O nível externally_certified significa apenas que existe um registro
externo bem formado, vinculado e com atestado humano; não é uma certificação
emitida ou verificada criptograficamente pelo Core.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from . import FRAMEWORK_VERSION
from .provenance import ALLOWED_DOMAINS, SHA256_RE, load_json_file
from .validation import (
    REGISTERED_PROTOCOL_SHA256,
    VALIDATION_ROOT,
    protocol_sha256,
    run_validation,
    verify_validation_manifest,
)

LEVELS = ("engineering_alpha", "engineering_beta", "validation_candidate", "externally_certified")
_SELF_ISSUERS = {
    "core", "core science framework", "marceloclaro", "marcelo claro", "opencode",
    "opencode ecosystem", "opencode ecosystem core", "claude ai", "claude", "kimi",
    "openai", "chatgpt", "gemini", "codex", "antigravity",
}
_ISSUER_TYPES = {"accredited_body", "peer_review_venue", "data_certification_body", "independent_auditor"}


def _normalized(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def _date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _fingerprint_problem(value: Any, expected: str | None) -> list[str]:
    if not isinstance(value, str) or not SHA256_RE.fullmatch(value):
        return ["invalid_fingerprint"]
    if expected is not None and value != expected:
        return ["fingerprint_mismatch"]
    return []


def validate_record(
    record: Any,
    kind: str,
    *,
    expected_fingerprint: str | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Valida registro externo sem jamais verificar autenticidade pelo Core."""
    problems: list[str] = []
    if not isinstance(record, Mapping):
        return {"valid": False, "problems": ["not_an_object"], "authenticity_verified_by_core": False}
    if record.get("kind") != kind:
        problems.append("kind_mismatch")
    if kind == "certification":
        issuer = record.get("issuer")
        if not isinstance(issuer, str) or not issuer.strip():
            problems.append("missing_issuer")
        elif _normalized(issuer) in _SELF_ISSUERS:
            problems.append("self_issued")
        if record.get("issuer_type") not in _ISSUER_TYPES:
            problems.append("invalid_issuer_type")
        if not isinstance(record.get("certificate_id"), str) or not record["certificate_id"].strip():
            problems.append("missing_certificate_id")
        scope = record.get("scope")
        if not isinstance(scope, list) or set(scope) != ALLOWED_DOMAINS:
            problems.append("partial_scope")
        if _date(record.get("issued_at")) is None:
            problems.append("invalid_issued_at")
        valid_until = _date(record.get("valid_until"))
        if valid_until is None:
            problems.append("invalid_valid_until")
        elif valid_until < (today or datetime.now(timezone.utc).date()):
            problems.append("expired")
        url = record.get("verification_url")
        if not isinstance(url, str) or not url.startswith("https://") or not re.match(r"https://[^/]+/.+", url):
            problems.append("insecure_verification_url")
        problems.extend(_fingerprint_problem(record.get("subject_fingerprint"), expected_fingerprint))
        human = record.get("human_verification")
        if not isinstance(human, Mapping):
            problems.append("missing_human_verification")
        else:
            if not isinstance(human.get("verified_by"), str) or not human["verified_by"].strip():
                problems.append("missing_human_verification")
            if _date(human.get("verified_at")) is None:
                problems.append("missing_human_verification")
            if not isinstance(human.get("method"), str) or not human["method"].strip():
                problems.append("missing_human_verification")
    elif kind == "replication":
        for field in ("replicator", "organization", "command"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                problems.append(f"missing_{field}")
        if record.get("independent_of_authors") is not True:
            problems.append("not_independent")
        if _date(record.get("date")) is None:
            problems.append("invalid_date")
        if not isinstance(record.get("environment"), Mapping) or not record["environment"]:
            problems.append("missing_environment")
        problems.extend(_fingerprint_problem(record.get("report_fingerprint"), expected_fingerprint))
    else:
        problems.append("unknown_record_kind")
    return {
        "valid": not problems,
        "problems": sorted(set(problems)),
        "authenticity_verified_by_core": False,
    }


def _base_result() -> dict[str, Any]:
    return {
        "framework_version": FRAMEWORK_VERSION,
        "levels": list(LEVELS),
        "level": "engineering_alpha",
        "externally_certified": False,
        "validation_candidate": False,
        "production_ready": False,
        "scientific_validation": False,
        "external_validation": False,
        "blocking": [],
        "fingerprint": None,
    }


def _records(root: Path, folder: str, expected_fingerprint: str) -> tuple[int, list[dict[str, Any]]]:
    directory = root / folder
    if not directory.exists():
        return 0, []
    if not directory.is_dir() or directory.is_symlink():
        return 0, [{"file": folder, "valid": False, "problems": ["invalid_record_directory"]}]
    verdicts = []
    paths = sorted(directory.glob("*.json"))
    for path in paths:
        try:
            record = load_json_file(path)
            verdict = validate_record(record, folder.removesuffix("s"),
                                      expected_fingerprint=expected_fingerprint)
        except (ValueError, TypeError, OSError) as exc:
            verdict = {"valid": False, "problems": ["invalid_record"], "error": str(exc)}
        verdicts.append({"file": path.name, **verdict})
    return len(paths), verdicts


def assess(*, root: str | Path = VALIDATION_ROOT) -> dict[str, Any]:
    """Atribui somente o nível sustentado pela evidência local recomputada."""
    root_path = Path(root)
    result = _base_result()
    try:
        actual_protocol_hash = protocol_sha256(root_path)
    except (ValueError, OSError, TypeError) as exc:
        result["blocking"] = ["protocol_unreadable"]
        result["error"] = str(exc)
        return result
    if actual_protocol_hash != REGISTERED_PROTOCOL_SHA256:
        result["blocking"] = ["protocol_not_registered"]
        result["basis"] = {"protocol_sha256": actual_protocol_hash}
        return result
    try:
        verify_validation_manifest(root=root_path)
    except (ValueError, OSError, TypeError, KeyError) as exc:
        result["blocking"] = ["manifest_integrity_failed"]
        result["error"] = str(exc)
        return result
    try:
        report = run_validation(root=root_path)
    except (ValueError, OSError, TypeError, KeyError, ImportError, ArithmeticError) as exc:
        result["blocking"] = ["validation_failed"]
        result["error"] = str(exc)
        return result
    result["fingerprint"] = report["fingerprint"]
    result["basis"] = {
        "protocol_sha256": actual_protocol_hash,
        "registered_protocol_sha256": REGISTERED_PROTOCOL_SHA256,
        "protocol_version": report.get("protocol_version"),
        "protocol_amendments": report.get("protocol_amendments", []),
        "gates_passed": report["gates_passed"],
        "gates_total": report["gates_total"],
        "all_gates_passed": report["all_gates_passed"],
        "network_access": "not_used",
    }
    if not report["all_gates_passed"]:
        result["blocking"] = ["gates_failed"]
        result["failed_gates"] = [gate["id"] for gate in report["gates"] if not gate["passed"]]
        return result
    result["level"] = "engineering_beta"
    replication_count, replications = _records(root_path, "replications", report["fingerprint"])
    certification_count, certifications = _records(root_path, "certification", report["fingerprint"])
    valid_replications = sum(1 for verdict in replications if verdict["valid"])
    valid_certifications = sum(1 for verdict in certifications if verdict["valid"])
    self_issued_rejected = sum(
        1 for verdict in certifications if "self_issued" in verdict.get("problems", [])
    )
    result["replication"] = {
        "records": replication_count, "valid": valid_replications,
        "rejected": replication_count - valid_replications, "verdicts": replications,
    }
    result["certification"] = {
        "records": certification_count, "valid": valid_certifications,
        "rejected": certification_count - valid_certifications,
        "self_issued_rejected": self_issued_rejected,
        "authenticity_verified_by_core": False,
        "human_attestation_required": True,
        "verdicts": certifications,
    }
    if valid_replications:
        result["level"] = "validation_candidate"
        result["validation_candidate"] = True
    if valid_certifications:
        result["level"] = "externally_certified"
        result["externally_certified"] = True
    return result

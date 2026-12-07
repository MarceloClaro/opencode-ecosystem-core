"""Integridade e procedência de artefatos científicos locais.

Nenhuma função baixa dados. O manifesto declara origem e termos; o hash verifica
somente os bytes locais, não a qualidade científica nem a licença.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_ARTIFACT_FIELDS = {
    "id", "domain", "local_path", "source_url", "retrieved_at", "sha256",
    "bytes", "role", "data_kind", "credit", "terms_note", "limitations",
    "expected",
}
ALLOWED_DOMAINS = {"geospatial", "astronomy", "planetary"}
ALLOWED_ROLES = {"validation", "reference", "context"}
VALIDATION_ARTIFACT_FIELDS = {
    "id", "kind", "subject", "domain", "local_path", "source_url",
    "retrieved_at", "sha256", "bytes", "role", "data_kind", "credit",
    "terms_note", "license", "limitations",
}
VALIDATION_KINDS = {
    "sbdb_fullprec", "horizons_vectors", "horizons_elements",
    "hips2fits_fits", "gaia_csv",
}
MAX_ARTIFACT_BYTES = 64 * 1024 * 1024


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Campo JSON duplicado: {key}")
        result[key] = value
    return result


def _reject_nonfinite_constant(value: str) -> None:
    raise ValueError(f"Constante JSON não finita: {value}")


def load_json_file(path: str | Path) -> dict[str, Any]:
    """JSON estrito: objeto, sem chaves duplicadas nem NaN/Infinity."""
    raw = Path(path).read_text(encoding="utf-8")
    value = json.loads(
        raw,
        object_pairs_hook=_no_duplicate_keys,
        parse_constant=_reject_nonfinite_constant,
    )
    if not isinstance(value, dict):
        raise TypeError("O artefato JSON deve ser um objeto")
    return value


def sha256_file(path: str | Path, *, max_bytes: int = MAX_ARTIFACT_BYTES) -> str:
    """SHA-256 de arquivo regular, com limite para impedir leitura desmedida."""
    target = Path(path)
    if target.is_symlink() or not target.is_file():
        raise FileNotFoundError(f"Artefato regular ausente: {target}")
    size = target.stat().st_size
    if size > max_bytes:
        raise ValueError(f"Artefato excede o limite de {max_bytes} bytes")
    digest = hashlib.sha256()
    with target.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_artifact(
    path: str | Path,
    expected_sha256: str,
    expected_bytes: int | None = None,
) -> dict[str, Any]:
    """Confere bytes e SHA-256; qualquer divergência interrompe a validação."""
    if not isinstance(expected_sha256, str) or not SHA256_RE.fullmatch(expected_sha256):
        raise ValueError("SHA-256 esperado inválido")
    target = Path(path)
    actual_bytes = target.stat().st_size
    if expected_bytes is not None:
        if type(expected_bytes) is not int or expected_bytes < 0:
            raise ValueError("Tamanho esperado inválido")
        if actual_bytes != expected_bytes:
            raise ValueError(
                f"Tamanho divergente em {target.name}: {actual_bytes} != {expected_bytes}"
            )
    actual_hash = sha256_file(target)
    if actual_hash != expected_sha256:
        raise ValueError(f"SHA-256 divergente em {target.name}")
    return {
        "path": str(target),
        "bytes": actual_bytes,
        "sha256": actual_hash,
    }


def load_json_artifact(
    path: str | Path,
    expected_sha256: str,
    expected_bytes: int | None = None,
) -> dict[str, Any]:
    """Lê JSON somente após verificar o artefato e rejeita chaves duplicadas."""
    verify_artifact(path, expected_sha256, expected_bytes)
    return load_json_file(path)


def safe_artifact_path(root: str | Path, relative: str) -> Path:
    """Resolve caminho contido na raiz, sem absoluto, escape ou symlink."""
    base = Path(root).resolve()
    if (
        not isinstance(relative, str)
        or not relative.strip()
        or relative != relative.strip()
        or "\\" in relative
        or any(ord(char) < 32 for char in relative)
    ):
        raise ValueError("caminho local inválido")
    candidate = Path(relative)
    if candidate.is_absolute() or any(part in {"", ".", ".."} for part in candidate.parts):
        raise ValueError(f"caminho fora da raiz ou não canônico: {relative}")
    current = base
    for part in candidate.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError(f"caminho não pode conter symlink: {relative}")
    resolved = (base / candidate).resolve()
    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise ValueError(f"caminho fora da raiz: {relative}") from exc
    return resolved


def validate_manifest_document(manifest: Any) -> dict[str, Any]:
    """Valida o contrato documental antes de tocar nos arquivos."""
    if not isinstance(manifest, Mapping):
        raise TypeError("Manifesto deve ser um objeto")
    if type(manifest.get("schema_version")) is not int or manifest.get("schema_version") != 1:
        raise ValueError("schema_version do manifesto deve ser 1")
    if manifest.get("external_validation") is not False:
        raise ValueError("Manifesto não pode alegar validação externa")
    if manifest.get("scientific_validation") is not False:
        raise ValueError("Manifesto não pode alegar validação científica")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise ValueError("Manifesto precisa de artifacts não vazio")
    identifiers: set[str] = set()
    for artifact in artifacts:
        if not isinstance(artifact, Mapping):
            raise TypeError("Cada artefato deve ser um objeto")
        missing = REQUIRED_ARTIFACT_FIELDS - set(artifact)
        if missing:
            raise ValueError(f"Campos obrigatórios ausentes: {sorted(missing)}")
        identifier = artifact["id"]
        if not isinstance(identifier, str) or not identifier or identifier in identifiers:
            raise ValueError("Identificador de artefato ausente ou duplicado")
        identifiers.add(identifier)
        if artifact["domain"] not in ALLOWED_DOMAINS:
            raise ValueError(f"Domínio não autorizado: {artifact['domain']}")
        if artifact["role"] not in ALLOWED_ROLES:
            raise ValueError(f"Papel analítico não autorizado: {artifact['role']}")
        if not SHA256_RE.fullmatch(str(artifact["sha256"])):
            raise ValueError(f"SHA-256 inválido no manifesto: {identifier}")
        if type(artifact["bytes"]) is not int or artifact["bytes"] < 0:
            raise ValueError(f"Tamanho inválido no manifesto: {identifier}")
        for field in ("source_url", "retrieved_at", "data_kind", "credit", "terms_note"):
            if not isinstance(artifact[field], str) or not artifact[field].strip():
                raise ValueError(f"Campo textual vazio: {field}")
        if not str(artifact["source_url"]).startswith("https://"):
            raise ValueError("Fonte deve usar HTTPS")
        if not isinstance(artifact["limitations"], list) or not artifact["limitations"]:
            raise ValueError("Limitações obrigatórias")
        if not isinstance(artifact["expected"], Mapping):
            raise TypeError("Controles esperados devem ser um objeto")
    domains = [artifact["domain"] for artifact in artifacts]
    if len(domains) != len(set(domains)) or set(domains) != ALLOWED_DOMAINS:
        raise ValueError(
            "Manifesto deve conter domínios únicos e completos: "
            "geospatial, astronomy e planetary"
        )
    return dict(manifest)


def validate_validation_manifest_document(manifest: Any) -> dict[str, Any]:
    """Contrato do manifesto de referências independentes (R1436).

    Difere do manifesto R1430: há vários artefatos por domínio e nenhum deles é
    usado como validação sintética. A licença NC do Gaia é obrigatória e sua
    localização separada impede herdá-la silenciosamente sob a licença do Core.
    """
    if not isinstance(manifest, Mapping):
        raise TypeError("Manifesto de validação deve ser um objeto")
    if type(manifest.get("schema_version")) is not int or manifest.get("schema_version") != 1:
        raise ValueError("schema_version do manifesto de validação deve ser 1")
    if manifest.get("external_validation") is not False:
        raise ValueError("Manifesto não pode alegar validação externa")
    if manifest.get("scientific_validation") is not False:
        raise ValueError("Manifesto não pode alegar validação científica")
    if not SHA256_RE.fullmatch(str(manifest.get("protocol_sha256", ""))):
        raise ValueError("Manifesto de validação sem SHA-256 do protocolo")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        raise ValueError("Manifesto de validação precisa de artifacts não vazio")
    identifiers: set[str] = set()
    subjects: set[tuple[str, str]] = set()
    for artifact in artifacts:
        if not isinstance(artifact, Mapping):
            raise TypeError("Cada artefato deve ser um objeto")
        missing = VALIDATION_ARTIFACT_FIELDS - set(artifact)
        if missing:
            raise ValueError(f"Campos obrigatórios ausentes: {sorted(missing)}")
        identifier = artifact["id"]
        if not isinstance(identifier, str) or not identifier or identifier in identifiers:
            raise ValueError("Identificador de artefato ausente ou duplicado")
        identifiers.add(identifier)
        kind, subject = artifact["kind"], artifact["subject"]
        if kind not in VALIDATION_KINDS:
            raise ValueError(f"Tipo de referência não autorizado: {kind}")
        if not isinstance(subject, str) or not subject.strip():
            raise ValueError("Sujeito do artefato ausente")
        if (kind, subject) in subjects:
            raise ValueError(f"Referência duplicada: {(kind, subject)}")
        subjects.add((kind, subject))
        if artifact["domain"] not in ALLOWED_DOMAINS:
            raise ValueError(f"Domínio não autorizado: {artifact['domain']}")
        if artifact["role"] != "validation_reference":
            raise ValueError("Artefato de validação deve ter role=validation_reference")
        if not SHA256_RE.fullmatch(str(artifact["sha256"])):
            raise ValueError(f"SHA-256 inválido no manifesto: {identifier}")
        if type(artifact["bytes"]) is not int or artifact["bytes"] < 0:
            raise ValueError(f"Tamanho inválido no manifesto: {identifier}")
        for field in ("source_url", "retrieved_at", "data_kind", "credit", "terms_note", "license"):
            if not isinstance(artifact[field], str) or not artifact[field].strip():
                raise ValueError(f"Campo textual vazio: {field}")
        if not str(artifact["source_url"]).startswith("https://"):
            raise ValueError("Fonte deve usar HTTPS")
        try:
            date.fromisoformat(artifact["retrieved_at"])
        except ValueError as exc:
            raise ValueError("retrieved_at deve ser uma data ISO válida") from exc
        if not isinstance(artifact["limitations"], list) or not artifact["limitations"]:
            raise ValueError("Limitações obrigatórias")
        if not isinstance(artifact["local_path"], str):
            raise TypeError("local_path deve ser textual")
        if kind == "gaia_csv":
            if "CC BY-NC 3.0 IGO" not in artifact["license"]:
                raise ValueError("CSV Gaia exige declaração CC BY-NC 3.0 IGO")
            if "third_party_nc" not in Path(artifact["local_path"]).parts:
                raise ValueError("CSV Gaia CC BY-NC deve ficar em third_party_nc")
    return dict(manifest)

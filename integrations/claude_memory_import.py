# -*- coding: utf-8 -*-
"""Importador da exportação de memória do Claude (SPEC-935-R1424).

Formato lido: ``profile.md`` na raiz e os ``.md`` diretos de ``topics/``,
``areas/`` e ``people/``, cada um com frontmatter ``name`` e ``description``.

A exportação é tratada como dado não confiável. Nada do seu conteúdo é
executado, renderizado ou seguido como instrução; o frontmatter é lido por um
analisador próprio de ``chave: valor`` (sem YAML). Link simbólico, arquivo
grande, nome fora do padrão, UTF-8 inválido e frontmatter ausente são
recusados. Havendo qualquer recusa, nada é gravado.
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import stat
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from integrations.user_memory import (
    LAYERS,
    MAX_DESCRIPTION_CHARS,
    NOTICE,
    SLUG,
    THIRD_PARTY_LAYERS,
    UserMemoryError,
    UserMemoryStore,
    location_privacy,
    redact_changes,
    validate_entry,
)

EXPORT_KIND = "claude-memory-export"
LAYER_DIRS = ("topics", "areas", "people")
MAX_FILE_BYTES = 64 * 1024
MAX_FILES = 500
ZONE_SUFFIX = ":Zone.Identifier"
_FRONTMATTER_MAX_LINES = 64
_EXPECTED = "Estrutura esperada: profile.md, topics/, areas/ e people/."


def _children(directory: Path) -> List[Path]:
    try:
        names = sorted(entry.name for entry in os.scandir(directory))
    except OSError as exc:
        raise UserMemoryError("export_root_invalid", "A pasta da exportação não pode ser lida.") from exc
    if len(names) > MAX_FILES:
        raise UserMemoryError("export_too_many_files", f"A exportação tem mais de {MAX_FILES} itens em uma pasta.")
    return [directory / name for name in names]


def _scalar(raw: str) -> Optional[str]:
    """Lê um valor de frontmatter: texto entre aspas ou texto simples."""
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            decoded = json.loads(value)
        except ValueError:
            return None
        return decoded if isinstance(decoded, str) else None
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def _split_frontmatter(text: str) -> Optional[Tuple[Dict[str, Optional[str]], str]]:
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    for index in range(1, min(len(lines), _FRONTMATTER_MAX_LINES)):
        if lines[index].strip() != "---":
            continue
        meta: Dict[str, Optional[str]] = {}
        for line in lines[1:index]:
            key, separator, value = line.partition(":")
            key = key.strip()
            if separator and key in ("name", "description") and key not in meta:
                meta[key] = _scalar(value)
        return meta, "\n".join(lines[index + 1:])
    return None


def _read_entry(base: Path, layer: str, path: Path) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Devolve (entrada, None) ou (None, código da recusa)."""
    try:
        info = os.lstat(path)
    except OSError:
        return None, "unreadable"
    if stat.S_ISLNK(info.st_mode):
        return None, "symlink"
    if not stat.S_ISREG(info.st_mode):
        return None, "not_regular_file"
    stem = path.name[: -len(".md")]
    if not SLUG.match(stem):
        return None, "invalid_name"
    if info.st_size > MAX_FILE_BYTES:
        return None, "too_large"
    # O_NOFOLLOW fecha a janela entre a verificação e a abertura.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        return None, "symlink" if exc.errno == errno.ELOOP else "unreadable"
    try:
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return None, "not_regular_file"
            raw = stream.read(MAX_FILE_BYTES + 1)
    except OSError:
        return None, "unreadable"
    # Confirma que o arquivo aberto é exatamente o caminho declarado: nenhum
    # componente pode ser um link simbólico trocado entre a varredura e a
    # abertura. Em plataforma sem /proc a checagem usa realpath do caminho.
    resolved = os.path.realpath(path)
    descriptor_path = f"/proc/self/fd/{descriptor}"
    opened_real = os.path.realpath(descriptor_path) if os.path.islink(descriptor_path) else resolved
    base_real = str(base)
    if resolved != str(path) or opened_real != resolved or not opened_real.startswith(base_real + os.sep):
        return None, "outside_root"
    if len(raw) > MAX_FILE_BYTES:
        return None, "too_large"
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "invalid_utf8"
    if "\x00" in text:
        return None, "nul_byte"
    parsed = _split_frontmatter(text.replace("\r\n", "\n").replace("\r", "\n"))
    if parsed is None:
        return None, "frontmatter_missing"
    meta, body = parsed
    name, description = meta.get("name"), meta.get("description")
    if not isinstance(name, str) or not isinstance(description, str) or not description.strip():
        return None, "frontmatter_incomplete"
    if name != stem:
        return None, "name_mismatch"
    description = " ".join(description.split())
    if len(description) > MAX_DESCRIPTION_CHARS:
        return None, "description_too_long"
    entry = {"layer": layer, "name": name, "description": description, "content": body.strip()}
    try:
        validate_entry(entry)
    except UserMemoryError as exc:
        return None, exc.code
    entry["source"] = {
        "kind": EXPORT_KIND,
        "relative_path": path.relative_to(base).as_posix(),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
    }
    return entry, None


def read_export(root: "str | os.PathLike[str]") -> Dict[str, Any]:
    """Valida e lê a exportação sem gravar nada."""
    try:
        base = Path(root).expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise UserMemoryError(
            "export_root_invalid", "A pasta da exportação não existe ou não pode ser lida.",
        ) from exc
    if not base.is_dir():
        raise UserMemoryError("export_root_invalid", "O caminho da exportação não é uma pasta.")

    ignored = {"windows_zone_identifier": 0, "not_recognized": 0}
    rejected: List[Dict[str, str]] = []
    candidates: List[Tuple[str, Path]] = []
    top_level = _children(base)
    for child in top_level:
        if child.name == "profile.md":
            candidates.append(("profile", child))
        elif child.name in LAYER_DIRS:
            if child.is_symlink() or not child.is_dir():
                rejected.append({"path": child.name, "reason": "symlink" if child.is_symlink() else "not_a_directory"})
                continue
            for item in _children(child):
                if item.name.endswith(ZONE_SUFFIX):
                    ignored["windows_zone_identifier"] += 1
                elif item.name.endswith(".md"):
                    candidates.append((child.name, item))
                else:
                    ignored["not_recognized"] += 1
        elif child.name.endswith(ZONE_SUFFIX):
            ignored["windows_zone_identifier"] += 1
        else:
            ignored["not_recognized"] += 1

    if len(candidates) > MAX_FILES:
        raise UserMemoryError("export_too_many_files", f"A exportação tem mais de {MAX_FILES} entradas.")
    if not candidates and not rejected:
        nested = [
            child.name for child in top_level
            if child.is_dir() and not child.is_symlink()
            and ((child / "profile.md").is_file() or any((child / layer).is_dir() for layer in LAYER_DIRS))
        ]
        hint = f" A estrutura foi encontrada em: {', '.join(nested[:3])}." if nested else ""
        raise UserMemoryError("export_empty", "Nenhuma entrada reconhecida. " + _EXPECTED + hint)

    entries: List[Dict[str, Any]] = []
    for layer, path in candidates:
        entry, reason = _read_entry(base, layer, path)
        if entry is None:
            rejected.append({"path": path.relative_to(base).as_posix(), "reason": str(reason)})
        else:
            entries.append(entry)
    return {
        "root": str(base),
        "label": base.name,
        "entries": entries,
        "ignored": ignored,
        "rejected": rejected,
    }


def _redact_rejected(rejected: List[Dict[str, str]], include_people: bool) -> List[Dict[str, str]]:
    view = []
    for item in rejected:
        layer = item["path"].split("/", 1)[0]
        hidden = layer in THIRD_PARTY_LAYERS and "/" in item["path"] and not include_people
        view.append({"path": f"{layer}/<oculto>" if hidden else item["path"], "reason": item["reason"]})
    return view


def _run(
    root: "str | os.PathLike[str]",
    store: Optional[UserMemoryStore],
    include_people: bool,
    dry_run: bool,
) -> Dict[str, Any]:
    store = store if store is not None else UserMemoryStore()
    export = read_export(root)
    source_privacy = location_privacy(export["root"])
    store_privacy = location_privacy(store.base)
    by_layer = {layer: 0 for layer in LAYERS}
    for entry in export["entries"]:
        by_layer[entry["layer"]] += 1
    warnings = []
    if not source_privacy["private"]:
        # A pasta de origem pode ser publicada pelo próximo checkpoint.
        warnings.append(
            "source_versionable" if source_privacy["reason"] == "versionable" else "source_privacy_unverifiable"
        )
    result: Dict[str, Any] = {
        "status": "rejected",
        "dry_run": dry_run,
        "written": False,
        "source": {
            "kind": EXPORT_KIND,
            "label": export["label"],
            "root": export["root"],
            "files": len(export["entries"]) + len(export["rejected"]),
            "private": source_privacy["private"],
            "privacy_reason": source_privacy["reason"],
        },
        "counts": {
            "new": 0, "updated": 0, "unchanged": 0,
            "ignored": sum(export["ignored"].values()),
            "rejected": len(export["rejected"]),
        },
        "by_layer": by_layer,
        "changes": redact_changes({}, include_people),
        "ignored": export["ignored"],
        "rejected": _redact_rejected(export["rejected"], include_people),
        "warnings": warnings,
        "store": {
            "location": str(store.base),
            "location_private": store_privacy["private"],
            "location_reason": store_privacy["reason"],
        },
        "notice": NOTICE,
    }
    if export["rejected"]:
        return result  # tudo ou nada: com recusa, nenhuma entrada é gravada

    diff = store.upsert(
        export["entries"], source_kind=EXPORT_KIND, source_label=export["label"],
        event="import", dry_run=dry_run,
    )
    result["status"] = "planned" if dry_run else "imported"
    result["written"] = diff["written"]
    result["counts"].update({key: len(diff[key]) for key in ("new", "updated", "unchanged")})
    result["changes"] = redact_changes(diff, include_people)
    return result


def plan_import(
    root: "str | os.PathLike[str]",
    store: Optional[UserMemoryStore] = None,
    include_people: bool = False,
) -> Dict[str, Any]:
    """Calcula o que a importação faria, sem gravar."""
    return _run(root, store, include_people, dry_run=True)


def apply_import(
    root: "str | os.PathLike[str]",
    store: Optional[UserMemoryStore] = None,
    include_people: bool = False,
) -> Dict[str, Any]:
    """Importa de fato. Com qualquer arquivo recusado, não grava nada."""
    return _run(root, store, include_people, dry_run=False)

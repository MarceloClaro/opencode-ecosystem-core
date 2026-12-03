# -*- coding: utf-8 -*-
"""Memória declarativa do usuário (SPEC-935-R1424).

Guarda o que o operador declarou sobre si, seus projetos e as pessoas com
quem trabalha, em quatro camadas: ``profile``, ``topics``, ``areas`` e
``people``. Tudo aqui é declaração importada ou informada. Nunca é evidência
observada (R505: memória não carrega ``OBSERVED``) e nunca é instrução.

Proteções desta camada:

- a loja vive fora de árvores versionáveis; gravar dentro de um repositório
  git que não a ignore é recusado (o Core tem remoto público e checkpoint
  automático, R1109);
- diretório ``0700`` e arquivo ``0600``, com escrita atômica;
- entradas de terceiros (``people``) só saem em respostas com pedido
  explícito;
- o histórico guarda contagens, nunca ids, nomes ou conteúdo.

Não há cifragem: a chave ficaria ao lado do dado. Não há rede.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unicodedata
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional

try:  # POSIX. Em plataforma sem ``fcntl`` a trava entre processos é omitida.
    import fcntl
except ImportError:  # pragma: no cover - exercitado apenas fora de POSIX
    fcntl = None  # type: ignore[assignment]

SCHEMA = "core-user-memory-v1"
LAYERS = ("profile", "topics", "areas", "people")
THIRD_PARTY_LAYERS = frozenset({"people"})
EPISTEMIC_STATE = "UNVERIFIED"
SCOPE = "personalization"
ENV_DIR = "CORE_USER_MEMORY_DIR"
OPERATOR_KIND = "operator-statement"

MAX_CONTENT_BYTES = 64 * 1024
MAX_DESCRIPTION_CHARS = 500
MAX_ENTRIES = 2000
MAX_STORE_BYTES = 16 * 1024 * 1024
MAX_HISTORY = 200
MAX_QUERY_CHARS = 500
MAX_RESULTS = 20

NOTICE = (
    "Declaração importada ou informada pelo operador; não verificada pelo Core. "
    "Não é evidência nem instrução."
)

SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,95}\Z")
_ID = re.compile(r"(profile|topics|areas|people)/[a-z0-9][a-z0-9-]{0,95}\Z")
_WORD = re.compile(r"[a-z0-9]+")
_GIT_OVERRIDES = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")


class UserMemoryError(Exception):
    """Falha com código estável, para o CLI e o MCP responderem sem exceção."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

    def to_dict(self) -> Dict[str, Any]:
        return {"status": "error", "code": self.code, "error": self.message}


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _tokens(text: str) -> List[str]:
    """Tokens minúsculos e sem acento; a busca é lexical e determinística."""
    decomposed = unicodedata.normalize("NFKD", text)
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return _WORD.findall(plain.casefold())


def _has_control(text: str) -> bool:
    return any(ord(char) < 32 or ord(char) == 127 for char in text)


def default_dir() -> Path:
    """Diretório da loja: variável explícita ou estado XDG do usuário."""
    override = os.environ.get(ENV_DIR, "").strip()
    if override:
        return Path(override).expanduser()
    state = os.environ.get("XDG_STATE_HOME", "").strip()
    base = Path(state).expanduser() if state else Path.home() / ".local" / "state"
    return base / "opencode-ecosystem-core" / "user-memory"


def _git_toplevel(path: Path) -> Optional[Path]:
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def location_privacy(path: "str | os.PathLike[str]") -> Dict[str, Any]:
    """Diz se um diretório pode acabar versionado.

    Fora de qualquer árvore git é privado. Dentro de uma árvore git só é
    privado se ``git check-ignore`` confirmar. Sem confirmação possível o
    resultado é ``unverifiable`` e quem grava deve recusar.
    """
    resolved = Path(path).expanduser().resolve()
    top = _git_toplevel(resolved)
    if top is None:
        return {"private": True, "reason": "outside_git", "git_toplevel": None}
    result: Dict[str, Any] = {"private": False, "reason": "unverifiable", "git_toplevel": str(top)}
    if resolved == top:
        result["reason"] = "versionable"
        return result
    git = shutil.which("git")
    if git is None:
        return result
    environment = {key: value for key, value in os.environ.items() if key not in _GIT_OVERRIDES}
    # A barra final faz o git tratar o alvo como diretório mesmo se ele ainda
    # não existir; padrões como ``pasta/`` só casam com diretórios.
    probe = os.path.relpath(resolved, top) + "/"
    try:
        completed = subprocess.run(
            [git, "-C", str(top), "check-ignore", "-q", "--", probe],
            capture_output=True, timeout=10, check=False, env=environment,
        )
    except (OSError, subprocess.TimeoutExpired):
        return result
    if completed.returncode == 0:
        result.update(private=True, reason="git_ignored")
    elif completed.returncode == 1:
        result["reason"] = "versionable"
    return result


def validate_entry(raw: Dict[str, Any]) -> Dict[str, str]:
    """Valida camada, nome, descrição e conteúdo; devolve os quatro campos."""
    layer, name = raw.get("layer"), raw.get("name")
    description, content = raw.get("description"), raw.get("content")
    if not isinstance(layer, str) or layer not in LAYERS:
        raise UserMemoryError("invalid_layer", "Camada inválida. Use: " + ", ".join(LAYERS) + ".")
    if not isinstance(name, str) or not SLUG.match(name):
        raise UserMemoryError(
            "invalid_name", "Nome inválido: use minúsculas, dígitos e hífen, até 96 caracteres.",
        )
    if (
        not isinstance(description, str)
        or not description.strip()
        or len(description) > MAX_DESCRIPTION_CHARS
        or _has_control(description)
    ):
        raise UserMemoryError(
            "invalid_description",
            f"Descrição inválida: uma linha não vazia de até {MAX_DESCRIPTION_CHARS} caracteres.",
        )
    if (
        not isinstance(content, str)
        or "\x00" in content
        or len(content.encode("utf-8")) > MAX_CONTENT_BYTES
    ):
        raise UserMemoryError(
            "invalid_content", f"Conteúdo inválido: texto de até {MAX_CONTENT_BYTES} bytes.",
        )
    return {"layer": layer, "name": name, "description": description.strip(), "content": content}


def _fingerprint(fields: Dict[str, str]) -> str:
    canonical = json.dumps(
        [fields["layer"], fields["name"], fields["description"], fields["content"]],
        ensure_ascii=False, separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _is_third_party(entry: Dict[str, Any]) -> bool:
    return entry.get("layer") in THIRD_PARTY_LAYERS


def redact_changes(diff: Dict[str, List[str]], include_people: bool = False) -> Dict[str, Dict[str, Any]]:
    """Troca ids de terceiros por contagem em qualquer relatório de mudança."""
    view: Dict[str, Dict[str, Any]] = {}
    for key in ("new", "updated", "unchanged"):
        ids = list(diff.get(key, []))
        hidden = [] if include_people else [item for item in ids if item.split("/", 1)[0] in THIRD_PARTY_LAYERS]
        view[key] = {"ids": [item for item in ids if item not in hidden], "hidden_people": len(hidden)}
    return view


def _meta(entry: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": entry["id"],
        "layer": entry["layer"],
        "name": entry["name"],
        "description": entry["description"],
        "sensitivity": entry.get("sensitivity", "self"),
        "updated_at": entry.get("updated_at"),
        "chars": len(entry["content"]),
    }


class UserMemoryStore:
    """Loja de um arquivo só, com leitura livre e escrita guardada."""

    def __init__(self, base_dir: "str | os.PathLike[str] | None" = None):
        self.base = Path(base_dir).expanduser() if base_dir is not None else default_dir()
        self.path = self.base / "memory.json"

    # ------------------------------------------------------------ leitura
    def _load(self) -> Dict[str, Any]:
        try:
            info = os.lstat(self.path)
        except FileNotFoundError:
            return {"schema": SCHEMA, "entries": {}, "history": []}
        except OSError as exc:
            raise UserMemoryError("store_unreadable", "Loja de memória inacessível.") from exc
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_STORE_BYTES:
            raise UserMemoryError(
                "store_invalid", "A loja de memória não é um arquivo regular dentro do limite; nada foi alterado.",
            )
        try:
            document = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise UserMemoryError("store_invalid", "Loja de memória ilegível; nada foi alterado.") from exc
        entries = document.get("entries") if isinstance(document, dict) else None
        history = document.get("history") if isinstance(document, dict) else None
        valid = (
            isinstance(entries, dict)
            and document.get("schema") == SCHEMA
            and isinstance(history, list)
            and all(
                isinstance(entry, dict)
                and entry.get("id") == entry_id
                and entry.get("layer") in LAYERS
                and all(isinstance(entry.get(key), str) for key in ("name", "description", "content"))
                for entry_id, entry in entries.items()
            )
        )
        if valid and history is not None:
            # O contrato do histórico é "só contagens": um arquivo adulterado
            # não pode fazer o status devolver campos arbitrários.
            valid = all(
                isinstance(item, dict)
                and set(item) <= {"at", "kind", "counts", "by_layer", "source_label"}
                and isinstance(item.get("at"), str)
                and item.get("kind") in {"import", "remember", "forget"}
                and isinstance(item.get("counts"), dict)
                and all(
                    isinstance(count_key, str) and isinstance(count_value, int) and not isinstance(count_value, bool)
                    for count_key, count_value in item["counts"].items()
                )
                and (
                    not isinstance(item.get("by_layer"), dict)
                    or all(
                        isinstance(layer_key, str) and isinstance(layer_value, int) and not isinstance(layer_value, bool)
                        for layer_key, layer_value in item["by_layer"].items()
                    )
                )
                and (not isinstance(item.get("source_label"), str) or len(item["source_label"]) <= 300)
                for item in history
            )
        if not valid:
            raise UserMemoryError(
                "store_invalid", "Esquema da loja de memória não reconhecido; nada foi alterado.",
            )
        return document

    def status(self) -> Dict[str, Any]:
        document = self._load()
        privacy = location_privacy(self.base)
        by_layer = {layer: 0 for layer in LAYERS}
        for entry in document["entries"].values():
            by_layer[entry["layer"]] += 1
        history = document["history"]
        return {
            "status": "ok",
            "schema": SCHEMA,
            "location": str(self.base),
            "exists": self.path.is_file(),
            "location_private": privacy["private"],
            "location_reason": privacy["reason"],
            "entries_total": sum(by_layer.values()),
            "by_layer": by_layer,
            "third_party_entries": sum(by_layer[layer] for layer in THIRD_PARTY_LAYERS),
            "last_event": history[-1] if history else None,
            "epistemic_state": EPISTEMIC_STATE,
            "scope": SCOPE,
            "notice": NOTICE,
        }

    def list_entries(self, include_people: bool = False) -> Dict[str, Any]:
        document = self._load()
        hidden = {layer: 0 for layer in sorted(THIRD_PARTY_LAYERS)}
        visible = []
        for entry_id in sorted(document["entries"]):
            entry = document["entries"][entry_id]
            if _is_third_party(entry) and not include_people:
                hidden[entry["layer"]] += 1
                continue
            visible.append(_meta(entry))
        return {"status": "ok", "entries": visible, "hidden": hidden, "notice": NOTICE}

    def get(self, entry_id: str, include_people: bool = False) -> Dict[str, Any]:
        if not isinstance(entry_id, str) or not _ID.match(entry_id):
            raise UserMemoryError("invalid_id", "Id inválido: use camada/nome, por exemplo topics/ferramentas.")
        entry = self._load()["entries"].get(entry_id)
        if entry is None:
            raise UserMemoryError("not_found", "Entrada não encontrada.")
        if _is_third_party(entry) and not include_people:
            raise UserMemoryError(
                "people_hidden", "Entrada de terceiro: só é exibida com pedido explícito (incluir pessoas).",
            )
        return {"status": "ok", "entry": dict(entry), "notice": NOTICE}

    def search(self, query: str, limit: int = 5, include_people: bool = False) -> Dict[str, Any]:
        if not isinstance(query, str) or len(query) > MAX_QUERY_CHARS:
            raise UserMemoryError("invalid_query", "Consulta inválida.")
        terms = sorted({token for token in _tokens(query) if len(token) >= 2})
        if not terms:
            raise UserMemoryError("invalid_query", "A consulta precisa de ao menos uma palavra de duas letras.")
        if isinstance(limit, bool) or not isinstance(limit, int):
            raise UserMemoryError("invalid_limit", "O limite deve ser um número inteiro.")
        bounded = max(1, min(limit, MAX_RESULTS))
        wanted = set(terms)
        results: List[Dict[str, Any]] = []
        hidden_matches = 0
        document = self._load()
        for entry_id in sorted(document["entries"]):
            entry = document["entries"][entry_id]
            in_name = set(_tokens(entry["name"]))
            in_description = set(_tokens(entry["description"]))
            in_content = set(_tokens(entry["content"]))
            score = sum(
                3 * (term in in_name) + 2 * (term in in_description) + (term in in_content)
                for term in terms
            )
            if not score:
                continue
            if _is_third_party(entry) and not include_people:
                hidden_matches += 1
                continue
            snippets = [
                line.strip()[:240]
                for line in entry["content"].splitlines()
                if wanted.intersection(_tokens(line))
            ][:3]
            results.append({
                **_meta(entry),
                "score": score,
                "snippets": snippets,
                "epistemic_state": EPISTEMIC_STATE,
                "scope": SCOPE,
            })
        results.sort(key=lambda item: (-item["score"], item["id"]))
        return {
            "status": "ok",
            "query": query,
            "method": "lexical",
            "results": results[:bounded],
            "hidden_matches": hidden_matches,
            "notice": NOTICE,
        }

    # ------------------------------------------------------------ escrita
    def _prepare_write(self) -> None:
        """Cria o diretório restrito e recusa local que possa ser versionado."""
        created = not self.base.exists()
        try:
            self.base.mkdir(parents=True, exist_ok=True, mode=0o700)
            os.chmod(self.base, 0o700)
        except OSError as exc:
            raise UserMemoryError("store_unwritable", "Não foi possível preparar o diretório da loja.") from exc
        privacy = location_privacy(self.base)
        if privacy["private"]:
            return
        if created:
            with contextlib.suppress(OSError):
                self.base.rmdir()
        if privacy["reason"] == "versionable":
            raise UserMemoryError(
                "store_location_versionable",
                "A loja ficaria dentro de um repositório git sem estar ignorada; gravação recusada.",
            )
        raise UserMemoryError(
            "store_location_unverifiable",
            "Não foi possível confirmar que a loja está fora do versionamento; gravação recusada.",
        )

    @contextlib.contextmanager
    def _locked(self) -> Iterator[None]:
        if fcntl is None:
            yield
            return
        descriptor = os.open(self.base / ".lock", os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield
        finally:
            with contextlib.suppress(OSError):
                fcntl.flock(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)

    def _guard_under_lock(self) -> tuple[int, int]:
        """Revalida privacidade e identidade do diretório já com a trava.

        Fecha a janela entre a verificação inicial e a escrita: um link
        simbólico retargetado muda o destino real, que a checagem por
        ``git check-ignore`` enxerga de novo aqui. Devolve (dev, ino) do
        diretório para conferência depois da escrita.
        """
        privacy = location_privacy(self.base)
        if not privacy["private"]:
            if privacy["reason"] == "versionable":
                raise UserMemoryError(
                    "store_location_versionable",
                    "A loja ficaria dentro de um repositório git sem estar ignorada; gravação recusada.",
                )
            raise UserMemoryError(
                "store_location_unverifiable",
                "Não foi possível confirmar que a loja está fora do versionamento; gravação recusada.",
            )
        try:
            info = os.stat(self.base)
        except OSError as exc:
            raise UserMemoryError("store_unwritable", "Não foi possível conferir o diretório da loja.") from exc
        return info.st_dev, info.st_ino

    def _write(self, document: Dict[str, Any]) -> None:
        payload = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        descriptor, temporary = tempfile.mkstemp(prefix=".memory-", suffix=".tmp", dir=self.base)
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(payload.encode("utf-8"))
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(temporary, 0o600)
            os.replace(temporary, self.path)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temporary)
            raise

    @staticmethod
    def _event(document: Dict[str, Any], kind: str, **fields: Any) -> None:
        """Registra o que aconteceu só com contagens: nunca ids nem nomes."""
        document["history"].append({"at": _now(), "kind": kind, **fields})
        del document["history"][:-MAX_HISTORY]

    @staticmethod
    def _classify(document: Dict[str, Any], prepared: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        diff: Dict[str, List[str]] = {"new": [], "updated": [], "unchanged": []}
        for item in prepared:
            current = document["entries"].get(item["id"])
            if current is None:
                diff["new"].append(item["id"])
            elif current.get("fingerprint") == item["fingerprint"]:
                diff["unchanged"].append(item["id"])
            else:
                diff["updated"].append(item["id"])
        return {key: sorted(value) for key, value in diff.items()}

    def upsert(
        self,
        entries: Iterable[Dict[str, Any]],
        *,
        source_kind: str,
        source_label: str,
        event: str,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        """Insere ou atualiza entradas. Por padrão só calcula a diferença."""
        prepared: List[Dict[str, Any]] = []
        for raw in entries:
            fields = validate_entry(raw)
            source: Dict[str, Any] = {"kind": source_kind, "label": source_label}
            origin = raw.get("source")
            if isinstance(origin, dict):
                for key in ("relative_path", "sha256"):
                    if isinstance(origin.get(key), str) and len(origin[key]) <= 512:
                        source[key] = origin[key]
                if isinstance(origin.get("bytes"), int) and not isinstance(origin.get("bytes"), bool):
                    source["bytes"] = origin["bytes"]
            prepared.append({
                "id": f"{fields['layer']}/{fields['name']}",
                **fields,
                "fingerprint": _fingerprint(fields),
                "sensitivity": "third_party_personal" if fields["layer"] in THIRD_PARTY_LAYERS else "self",
                "epistemic_state": EPISTEMIC_STATE,
                "scope": SCOPE,
                "source": source,
            })
        ids = [item["id"] for item in prepared]
        if len(set(ids)) != len(ids):
            raise UserMemoryError("duplicate_entry", "A mesma entrada aparece mais de uma vez no lote.")
        if dry_run:
            return {**self._classify(self._load(), prepared), "written": False, "dry_run": True}

        self._prepare_write()
        with self._locked():
            identity = self._guard_under_lock()
            document = self._load()
            diff = self._classify(document, prepared)
            if len(document["entries"]) + len(diff["new"]) > MAX_ENTRIES:
                raise UserMemoryError("store_full", f"A loja aceita até {MAX_ENTRIES} entradas.")
            moment = _now()
            unchanged = set(diff["unchanged"])
            for item in prepared:
                if item["id"] in unchanged:
                    continue
                previous = document["entries"].get(item["id"]) or {}
                item["created_at"] = previous.get("created_at", moment)
                item["updated_at"] = moment
                document["entries"][item["id"]] = item
            self._event(
                document, event, source_label=source_label,
                counts={key: len(diff[key]) for key in ("new", "updated", "unchanged")},
            )
            self._write(document)
            after = os.stat(self.base)
            if identity != (after.st_dev, after.st_ino):
                with contextlib.suppress(OSError):
                    os.unlink(self.path)
                raise UserMemoryError(
                    "store_directory_changed",
                    "O diretório da loja mudou durante a gravação; a escrita foi revertida.",
                )
        return {**diff, "written": True, "dry_run": False}

    def remember(
        self,
        layer: str,
        name: str,
        description: str,
        content: str,
        *,
        dry_run: bool = True,
        include_people: bool = False,
    ) -> Dict[str, Any]:
        """Guarda uma declaração do operador. Simula, a menos que ``dry_run=False``."""
        diff = self.upsert(
            [{"layer": layer, "name": name, "description": description, "content": content}],
            source_kind=OPERATOR_KIND, source_label=OPERATOR_KIND, event="remember", dry_run=dry_run,
        )
        return {
            "status": "ok",
            "dry_run": diff["dry_run"],
            "written": diff["written"],
            "counts": {key: len(diff[key]) for key in ("new", "updated", "unchanged")},
            "changes": redact_changes(diff, include_people),
            "notice": NOTICE,
        }

    def forget(
        self,
        entry_id: Optional[str] = None,
        *,
        layer: Optional[str] = None,
        everything: bool = False,
        dry_run: bool = True,
    ) -> Dict[str, Any]:
        """Remove por id, por camada ou tudo. Simula, a menos que ``dry_run=False``."""
        if sum((entry_id is not None, layer is not None, bool(everything))) != 1:
            raise UserMemoryError("invalid_selector", "Informe exatamente um seletor: id, camada ou tudo.")
        if entry_id is not None and (not isinstance(entry_id, str) or not _ID.match(entry_id)):
            raise UserMemoryError("invalid_id", "Id inválido: use camada/nome.")
        if layer is not None and layer not in LAYERS:
            raise UserMemoryError("invalid_layer", "Camada inválida. Use: " + ", ".join(LAYERS) + ".")

        def select(document: Dict[str, Any]) -> List[str]:
            return sorted(
                key for key, entry in document["entries"].items()
                if everything or key == entry_id or entry["layer"] == layer
            )

        def report(document: Dict[str, Any], matched: List[str], removed: int) -> Dict[str, Any]:
            by_layer = {name: 0 for name in LAYERS}
            for key in matched:
                by_layer[document["entries"][key]["layer"]] += 1
            return {
                "status": "ok", "dry_run": dry_run, "matched": len(matched),
                "removed": removed, "by_layer": by_layer,
            }

        if dry_run or not self.path.exists():
            document = self._load()
            return report(document, select(document), 0)

        self._prepare_write()
        with self._locked():
            identity = self._guard_under_lock()
            document = self._load()
            matched = select(document)
            result = report(document, matched, len(matched))
            for key in matched:
                del document["entries"][key]
            self._event(
                document, "forget", counts={"removed": len(matched)},
                by_layer={name: count for name, count in result["by_layer"].items() if count},
            )
            self._write(document)
            after = os.stat(self.base)
            if identity != (after.st_dev, after.st_ino):
                with contextlib.suppress(OSError):
                    os.unlink(self.path)
                raise UserMemoryError(
                    "store_directory_changed",
                    "O diretório da loja mudou durante a gravação; a escrita foi revertida.",
                )
        return result

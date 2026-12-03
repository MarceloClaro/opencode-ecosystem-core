# -*- coding: utf-8 -*-
"""Vínculo sessão-tarefa para a voz (SPEC-935-R1414).

O plugin TUI grava um heartbeat da sessão visível; o Core lê no momento da
delegação e carimba ``origin_session`` na tarefa. O arquivo é local e de
melhor esforço: nada aqui autoriza execução, promove confiança ou prova
identidade. Sessão inválida/velha/arquivo corrompido resultam em silêncio.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional

SAFE_SESSION_RE = re.compile(r"^[A-Za-z0-9._-]{1,96}$")
SAFE_TASK_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
SAFE_AGENT_RE = re.compile(r"^[A-Za-z0-9._-]{1,48}$")
SAFE_SPEC_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
SAFE_ARTIFACT_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
DEFAULT_MAX_AGE_S = 600
_CLOCK_SKEW_S = 5.0


def _safe_count(value: Any, maximum: int = 9999) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= maximum:
        return None
    return value


def build_dossier_payload(
    task_id: str,
    agent_id: str,
    success: bool,
    verification: Any = None,
    origin_session: Optional[str] = None,
    *,
    spec_id: Optional[str] = None,
    artifacts: Any = None,
) -> Optional[dict]:
    """Monta o evento ``task.dossier`` sem texto livre (SPEC-935-R1416/R1420).

    Apenas ids whitelisted, status booleano, contagens consistentes e nomes
    de artefato (basename) validados. Resultado, descrição e erro nunca são
    copiados; hashes não são vocalizados.
    """
    if not isinstance(task_id, str) or not SAFE_TASK_RE.fullmatch(task_id):
        return None
    payload: dict = {"task_id": task_id, "status": "completed" if success is True else "failed"}
    if isinstance(agent_id, str) and SAFE_AGENT_RE.fullmatch(agent_id):
        payload["agent_id"] = agent_id
    if isinstance(spec_id, str) and SAFE_SPEC_RE.fullmatch(spec_id):
        payload["spec_id"] = spec_id
    if isinstance(verification, dict):
        sdd: dict = {}
        verified = verification.get("verified")
        if isinstance(verified, bool):
            sdd["verified"] = verified
        passed = _safe_count(verification.get("passed_count"))
        total = _safe_count(verification.get("total_count"))
        if passed is not None and total is not None and passed <= total:
            sdd["passed_count"] = passed
            sdd["total_count"] = total
        if sdd:
            payload["sdd"] = sdd
    items = artifacts if isinstance(artifacts, list) else []
    count = min(len(items), 99)
    if count:
        names = []
        for item in items:
            candidate = None
            if isinstance(item, dict):
                candidate = item.get("name") or item.get("path")
            elif isinstance(item, str):
                candidate = item
            if isinstance(candidate, str):
                base = Path(candidate).name
                if SAFE_ARTIFACT_RE.fullmatch(base) and len(names) < 3:
                    names.append(base)
        payload["artifacts"] = {"count": count, "names": names}
    if isinstance(origin_session, str) and SAFE_SESSION_RE.fullmatch(origin_session):
        payload["origin_session"] = origin_session
    return payload


def default_path(env: Optional[Mapping[str, str]] = None) -> Path:
    """Resolve o caminho no mesmo state root do progresso da voz."""
    environment = os.environ if env is None else env
    state_root = environment.get("XDG_STATE_HOME")
    if not state_root:
        home = environment.get("HOME") or str(Path.home())
        state_root = str(Path(home) / ".local" / "state")
    return Path(state_root) / "opencode-ecosystem-core" / "voice-active-session.json"


def _parse_stamp(value: Any) -> Optional[datetime]:
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp


def write_active_session(
    session_id: str,
    *,
    path: Optional[Path | str] = None,
    pid: Optional[int] = None,
    now: Optional[datetime] = None,
) -> bool:
    """Grava o heartbeat atomicamente; qualquer falha retorna False."""
    if not isinstance(session_id, str) or not SAFE_SESSION_RE.fullmatch(session_id):
        return False
    target = Path(path) if path is not None else default_path()
    stamp = (now or datetime.now(timezone.utc)).isoformat()
    payload = {
        "session_id": session_id,
        "pid": os.getpid() if pid is None else int(pid),
        "updated_at": stamp,
    }
    temporary = None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent)
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False)
            stream.write("\n")
        os.replace(temporary, target)
        return True
    except (OSError, ValueError, TypeError):
        if temporary is not None:
            try:
                os.unlink(temporary)
            except OSError:
                pass
        return False


def read_active_session(
    *,
    path: Optional[Path | str] = None,
    max_age_s: float = DEFAULT_MAX_AGE_S,
    now: Optional[datetime] = None,
) -> Optional[str]:
    """Lê o heartbeat fresco; ausente, velho, corrompido ou inválido → None."""
    target = Path(path) if path is not None else default_path()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(data, dict):
        return None
    session_id = data.get("session_id")
    if not isinstance(session_id, str) or not SAFE_SESSION_RE.fullmatch(session_id):
        return None
    updated = _parse_stamp(data.get("updated_at"))
    if updated is None:
        return None
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    try:
        age = (reference - updated).total_seconds()
    except TypeError:
        return None
    if age < -_CLOCK_SKEW_S or age > max_age_s:
        return None
    return session_id

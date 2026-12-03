"""R1331: cliente de convite com cofre local e endpoint configurável.

Nenhuma rede é feita por iniciativa deste módulo: o ``opener`` é sempre
fornecido pelo chamador. Valores de convite nunca entram em repr, mensagens de
erro ou resultado redigido. A existência de uma API pública em
``share.yoosee.com`` não é afirmada por este módulo.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence
from urllib.parse import parse_qs, urlsplit

from integrations.mediamtx_adapter import SecretRef, SecretUnavailable

__all__ = [
    "SecretUnavailable",
    "InviteRef",
    "InviteMetadata",
    "AcceptResult",
    "parse_invite",
    "accept_invite",
]

_REQUIRED_FIELDS = ("InviteCode", "DeviceID", "Permission", "ExpireTime")


class InviteRef:
    """Referência ao segredo que contém a URL de convite."""

    __slots__ = ("_secret",)

    def __init__(self, secret: SecretRef) -> None:
        if not isinstance(secret, SecretRef):
            raise TypeError("InviteRef exige SecretRef")
        object.__setattr__(self, "_secret", secret)

    @classmethod
    def from_env(cls, name: str) -> "InviteRef":
        return cls(SecretRef(env=name))

    @classmethod
    def from_file(cls, path: str | Path) -> "InviteRef":
        return cls(SecretRef(file=Path(path)))

    def resolve(self, environ: Optional[Mapping[str, str]] = None) -> str:
        return self._secret.resolve(environ)

    def __repr__(self) -> str:
        return "<InviteRef redacted>"

    __str__ = __repr__


@dataclass(frozen=True)
class InviteMetadata:
    """Metadados não sensíveis extraídos de uma URL de convite."""

    fields_present: tuple[str, ...]
    expired: bool

    def __repr__(self) -> str:
        return (
            f"<InviteMetadata fields={len(self.fields_present)} "
            f"expired={self.expired}>"
        )

    __str__ = __repr__


@dataclass(frozen=True)
class AcceptResult:
    """Resultado de um aceite: somente estado, nunca valores do convite."""

    accepted: bool
    status: Optional[int] = None

    def redacted(self) -> dict:
        return {"accepted": self.accepted, "status": self.status}


def _host_and_scheme(url: str) -> tuple[str, str]:
    if not isinstance(url, str) or not url.strip() or url != url.strip():
        raise ValueError("url de convite inválida")
    parts = urlsplit(url)
    if parts.scheme.lower() != "https" or not parts.netloc or not parts.hostname:
        raise ValueError("url de convite exige HTTPS")
    return parts.hostname.lower(), parts.scheme.lower()


def _params(url: str) -> dict[str, str]:
    parsed = parse_qs(urlsplit(url).query, keep_blank_values=True)
    return {key: values[0] for key, values in parsed.items() if values}


def _integer(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        # Não reenviamos o valor original: mensagens de int() podem ecoá-lo.
        raise ValueError("parâmetro numérico inválido") from None


def parse_invite(
    url: str,
    *,
    now: Optional[float] = None,
    allowed_hosts: Sequence[str] = (),
) -> InviteMetadata:
    """Valida a URL e devolve somente metadados não sensíveis."""
    host, _ = _host_and_scheme(url)
    allowed = tuple(item.lower() for item in allowed_hosts)
    if allowed and host not in allowed:
        raise ValueError("host de convite não autorizado")

    values = _params(url)
    for field in _REQUIRED_FIELDS:
        if not values.get(field):
            raise ValueError("convite incompleto")

    permission = _integer(values["Permission"])
    expire_time = _integer(values["ExpireTime"])
    if permission < 0 or expire_time <= 0:
        raise ValueError("parâmetros de convite fora do intervalo")

    moment = time.time() if now is None else now
    return InviteMetadata(
        fields_present=tuple(
            field for field in _REQUIRED_FIELDS if values.get(field)
        ),
        expired=expire_time <= moment,
    )


def accept_invite(
    *,
    url: str,
    endpoint: str,
    opener: Any,
    timeout: float = 5.0,
    allowed_hosts: Sequence[str] = (),
) -> AcceptResult:
    """Envia o convite ao endpoint configurado usando somente ``opener``."""
    if opener is None:
        raise RuntimeError("opener explícito obrigatório; rede não é implícita")
    if not allowed_hosts:
        raise ValueError("allowlist de hosts obrigatória para aceite")
    _host_and_scheme(endpoint)

    metadata = parse_invite(url, allowed_hosts=allowed_hosts)
    if metadata.expired:
        raise ValueError("convite expirado")

    payload = _params(url)
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    try:
        from urllib.request import Request

        request = Request(
            endpoint,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with opener.open(request, timeout=timeout) as response:
            status = getattr(response, "status", None)
            if status is None and hasattr(response, "getcode"):
                status = response.getcode()
            status_code = int(status) if status is not None else None
    except Exception:
        # A origem da falha pode conter a URL e seus parâmetros; não a propagamos.
        return AcceptResult(accepted=False, status=None)

    accepted = status_code is not None and 200 <= status_code < 300
    return AcceptResult(accepted=accepted, status=status_code)

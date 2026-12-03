# -*- coding: utf-8 -*-
"""Adaptador MediaMTX para câmeras RTSP (SPEC-935-R1329).

A configuração gerada nunca contém credencial: a URL completa, com senha vinda
de um cofre local, é entregue somente no mapa ``env`` para ser passada ao
processo do MediaMTX como variáveis ``MTX_PATHS_<NOME>_SOURCE``.

Este módulo não baixa, instala nem executa o MediaMTX e não contacta câmeras.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import html
import json
import os
from pathlib import Path
import re
from typing import Iterable, Mapping, Optional
from urllib.parse import quote, urlsplit
import urllib.error
import urllib.request

__all__ = [
    "CameraSource",
    "HealthStatus",
    "RenderedConfig",
    "SecretRef",
    "SecretUnavailable",
    "probe_health",
    "render_config",
    "viewer_html",
    "whep_url",
]

_NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_TRANSPORTS = frozenset({"automatic", "udp", "multicast", "tcp"})
_INVITE_HOSTS = ("yoosee.com", "share.yoosee.com")
# Leitura anônima e API/métricas apenas para loopback, conforme mediamtx.yml oficial.
_AUTH_LINES = (
    "authMethod: internal",
    "authInternalUsers:",
    "  - user: any",
    "    pass:",
    "    ips: []",
    "    permissions:",
    "      - action: read",
    "        path:",
    "  - user: any",
    "    pass:",
    '    ips: ["127.0.0.1", "::1"]',
    "    permissions:",
    "      - action: api",
    "      - action: metrics",
    "      - action: pprof",
)


class SecretUnavailable(RuntimeError):
    """Cofre ausente, ilegível ou com permissão insegura."""


@dataclass(frozen=True)
class SecretRef:
    """Referência a um segredo: variável de ambiente ou arquivo local 0600."""

    env: Optional[str] = None
    file: Optional[Path] = None

    def __post_init__(self) -> None:
        if bool(self.env) == bool(self.file):
            raise ValueError("SecretRef exige exatamente uma origem: env ou file")

    def resolve(self, environ: Optional[Mapping[str, str]] = None) -> str:
        if self.env is not None:
            source = os.environ if environ is None else environ
            value = source.get(self.env)
            if not value:
                raise SecretUnavailable(
                    f"segredo ausente na variável {self.env}"
                )
            return value

        assert self.file is not None
        path = Path(self.file)
        if not path.is_file():
            raise SecretUnavailable("arquivo de cofre inexistente")
        mode = path.stat().st_mode & 0o777
        if mode & 0o077:
            raise SecretUnavailable("arquivo de cofre exige modo 0600")
        value = path.read_text(encoding="utf-8").strip()
        if not value:
            raise SecretUnavailable("arquivo de cofre vazio")
        return value


@dataclass(frozen=True)
class CameraSource:
    """Câmera RTSP/RTSPS; a senha fica apenas na referência ao cofre."""

    name: str
    host: str
    port: int = 554
    path: str = ""
    query: str = ""
    scheme: str = "rtsp"
    username: str = ""
    password_ref: Optional[SecretRef] = None
    transport: str = "tcp"

    def __post_init__(self) -> None:
        if not _NAME_RE.match(self.name or ""):
            raise ValueError("nome de caminho inválido; use [A-Za-z0-9_-]+")
        if not self.host or any(char.isspace() for char in self.host):
            raise ValueError("host inválido")
        if not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise ValueError("porta inválida")
        if self.scheme not in {"rtsp", "rtsps"}:
            raise ValueError("somente rtsp e rtsps são aceitos")
        if self.transport not in _TRANSPORTS:
            raise ValueError("transporte RTSP inválido")

    @classmethod
    def from_url(
        cls,
        url: str,
        name: str,
        *,
        password_ref: Optional[SecretRef] = None,
        transport: str = "tcp",
    ) -> "CameraSource":
        """Converte uma URL RTSP declarativa, recusando links de convite."""
        parts = urlsplit(url.strip())
        scheme = parts.scheme.lower()
        host = (parts.hostname or "").lower()
        if (
            scheme in {"http", "https"}
            or host in _INVITE_HOSTS
            or "invitecode" in parts.query.lower()
        ):
            raise ValueError(
                "link de convite não é fonte RTSP; forneça uma URL rtsp:// autorizada"
            )
        if scheme not in {"rtsp", "rtsps"} or not host:
            raise ValueError("URL de câmera inválida; use rtsp:// ou rtsps://")
        if "@" in parts.netloc:
            raise ValueError("credencial deve vir de SecretRef, não da URL")
        try:
            port = parts.port or 554
        except ValueError as exc:
            raise ValueError("porta inválida na URL") from exc
        return cls(
            name=name,
            host=host,
            port=port,
            path=parts.path.lstrip("/"),
            query=parts.query,
            scheme=scheme,
            password_ref=password_ref,
            transport=transport,
        )

    def source_url(self, environ: Optional[Mapping[str, str]] = None) -> str:
        password = (
            self.password_ref.resolve(environ) if self.password_ref else ""
        )
        userinfo = ""
        if self.username or password:
            user = quote(self.username, safe="")
            secret = quote(password, safe="")
            userinfo = f"{user}:{secret}@"
        url = f"{self.scheme}://{userinfo}{self.host}:{self.port}"
        if self.path:
            url += "/" + self.path.lstrip("/")
        if self.query:
            url += "?" + self.query
        return url


@dataclass(frozen=True)
class RenderedConfig:
    """Texto YAML inerte e variáveis de ambiente com os segredos."""

    yaml_text: str
    env: Mapping[str, str] = field(default_factory=dict)
    paths: tuple[str, ...] = ()

    def __repr__(self) -> str:
        return (
            f"RenderedConfig(paths={list(self.paths)!r}, "
            f"env_keys={list(self.env)!r}, secrets=<redacted>)"
        )

    __str__ = __repr__

    def redacted(self) -> dict:
        return {
            "env": {key: "<redacted>" for key in self.env},
            "paths": list(self.paths),
        }


def _validate_base_url(base_url: str) -> str:
    parts = urlsplit(base_url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError("base_url inválida; use http:// ou https:// com host")
    if parts.username or parts.password:
        raise ValueError("base_url não pode conter credenciais")
    return base_url.rstrip("/")


def render_config(
    cameras: Iterable[CameraSource],
    *,
    environ: Optional[Mapping[str, str]] = None,
    api_address: str = "127.0.0.1:9997",
    rtsp_address: str = ":8554",
    webrtc_address: str = ":8889",
) -> RenderedConfig:
    """Gera YAML sem segredos e o mapa de variáveis MTX_* com as URLs reais."""
    seen: set[str] = set()
    env: dict[str, str] = {}
    path_lines: list[str] = []

    for camera in cameras:
        if camera.name in seen:
            raise ValueError(f"caminho duplicado: {camera.name}")
        seen.add(camera.name)
        env[f"MTX_PATHS_{camera.name.upper()}_SOURCE"] = camera.source_url(environ)
        path_lines.extend(
            [
                f"  {camera.name}:",
                "    source: publisher",
                f"    rtspTransport: {camera.transport}",
            ]
        )

    lines = [
        "# Gerado por SPEC-935-R1329. Credenciais somente via MTX_*.",
        "logLevel: info",
        *_AUTH_LINES,
        "api: true",
        f"apiAddress: {api_address}",
        "metrics: false",
        "pprof: false",
        "playback: false",
        "rtsp: true",
        f"rtspAddress: {rtsp_address}",
        "rtmp: false",
        "hls: false",
        "srt: false",
        "moq: false",
        "webrtc: true",
        f"webrtcAddress: {webrtc_address}",
        "webrtcLocalUDPAddress: :8189",
        "paths:",
    ]
    lines.extend(path_lines)
    return RenderedConfig(
        yaml_text="\n".join(lines) + "\n",
        env=env,
        paths=tuple(seen),
    )


def viewer_html(names: Iterable[str], base_url: str = "http://127.0.0.1:8889") -> str:
    """Página mínima com um iframe WebRTC por câmera, sem credenciais."""
    base = _validate_base_url(base_url)
    blocks = []
    for name in names:
        safe = html.escape(str(name), quote=True)
        src = html.escape(f"{base}/{name}", quote=True)
        blocks.append(f'<iframe src="{src}" scrolling="no"></iframe> <!-- {safe} -->')
    return "\n".join(blocks)


def whep_url(name: str, base_url: str = "http://127.0.0.1:8889") -> str:
    base = _validate_base_url(base_url)
    return f"{base}/{quote(str(name), safe='')}/whep"


@dataclass(frozen=True)
class HealthStatus:
    """Estado observado da Control API; não prova que o vídeo está visível."""

    path: str
    state: str
    online: bool = False
    available: bool = False
    reader_count: int = 0
    source_type: str = ""
    detail: str = ""


def probe_health(
    name: str,
    *,
    api_url: str = "http://127.0.0.1:9997",
    opener=None,
    timeout: float = 2.0,
) -> HealthStatus:
    """Consulta `/v3/paths/get/<name>` sem autenticação e sem lançar exceção."""
    if not _NAME_RE.match(name or ""):
        raise ValueError("nome de caminho inválido; use [A-Za-z0-9_-]+")
    base = _validate_base_url(api_url)
    request = urllib.request.Request(
        f"{base}/v3/paths/get/{quote(name, safe='')}", method="GET"
    )
    client = opener if opener is not None else urllib.request
    try:
        with client.open(request, timeout=timeout) as response:
            status_code = getattr(response, "status", None)
            if status_code is None and hasattr(response, "getcode"):
                status_code = response.getcode()
            if status_code == 404:
                return HealthStatus(path=name, state="not_configured")
            if status_code is not None and int(status_code) >= 400:
                return HealthStatus(path=name, state="unreachable", detail="http_error")
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return HealthStatus(path=name, state="not_configured")
        return HealthStatus(path=name, state="unreachable", detail="http_error")
    except Exception:
        return HealthStatus(path=name, state="unreachable", detail="network_error")

    online = payload.get("online") is True
    available = payload.get("available") is True
    source = payload.get("source") or {}
    return HealthStatus(
        path=name,
        state="online" if online else "configured_offline",
        online=online,
        available=available,
        reader_count=int(payload.get("readerCount") or 0),
        source_type=str(source.get("type") or ""),
    )

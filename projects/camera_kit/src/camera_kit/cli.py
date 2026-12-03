"""CLI offline do kit de câmeras (SPEC-935-R1333).

Gera artefatos a partir de um JSON local que nunca contém senha. A credencial
é lida exclusivamente das variáveis de ambiente indicadas em ``secret_env``.
Nenhuma rede é utilizada.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Optional, Sequence

_CORE_ROOT = Path(__file__).resolve().parents[3]
if str(_CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(_CORE_ROOT))

from integrations.mediamtx_adapter import (  # noqa: E402
    CameraSource,
    SecretRef,
    render_config,
    viewer_html,
    whep_url,
)

DEFAULT_BASE_URL = "http://127.0.0.1:8889"
DEFAULT_API_ADDRESS = "127.0.0.1:9997"


def _load_config(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise ValueError("configuração JSON inválida ou ilegível") from None
    if not isinstance(data, dict):
        raise ValueError("configuração deve ser um objeto JSON")
    cameras = data.get("cameras")
    if not isinstance(cameras, list) or not cameras:
        raise ValueError("configuração exige lista 'cameras' não vazia")
    return data


def _build_sources(data: dict[str, Any]) -> list[CameraSource]:
    sources: list[CameraSource] = []
    for item in data["cameras"]:
        if not isinstance(item, dict):
            raise ValueError("câmera inválida na configuração")
        secret_env = item.get("secret_env")
        if not isinstance(secret_env, str) or not secret_env:
            raise ValueError("câmera exige 'secret_env'")
        sources.append(
            CameraSource(
                name=item.get("name", ""),
                host=item.get("host", ""),
                port=int(item.get("port", 554)),
                path=item.get("path", ""),
                username=item.get("username", ""),
                password_ref=SecretRef(env=secret_env),
            )
        )
    return sources


def _write_artifacts(
    out: Path,
    sources: Sequence[CameraSource],
    *,
    base_url: str,
    api_address: str,
) -> dict[str, Any]:
    rendered = render_config(sources, api_address=api_address)
    out.mkdir(parents=True, exist_ok=True)

    (out / "mediamtx.yml").write_text(rendered.yaml_text, encoding="utf-8")

    env_path = out / "mediamtx.env"
    lines = [f"{key}={value}" for key, value in sorted(rendered.env.items())]
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.chmod(env_path, 0o600)

    names = [source.name for source in sources]
    (out / "viewer.html").write_text(
        viewer_html(names, base_url=base_url), encoding="utf-8"
    )

    report = {
        "spec": "SPEC-935-R1333",
        "cameras": [
            {"name": name, "whep": whep_url(name, base_url=base_url)}
            for name in names
        ],
        "artifacts": ["mediamtx.yml", "mediamtx.env", "viewer.html", "report.json"],
        "secrets": "redacted",
        "network": "none",
    }
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="camera-kit",
        description="Gera artefatos MediaMTX offline, sem gravar credenciais.",
    )
    parser.add_argument("--config", required=True, help="JSON local de câmeras")
    parser.add_argument("--out", required=True, help="diretório de saída")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--api-address", default=DEFAULT_API_ADDRESS)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        data = _load_config(Path(args.config))
        sources = _build_sources(data)
        report = _write_artifacts(
            Path(args.out),
            sources,
            base_url=args.base_url,
            api_address=args.api_address,
        )
    except Exception as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 1
    print(
        f"artefatos gerados em {args.out}: "
        f"{len(report['cameras'])} câmera(s); segredos redigidos; rede não usada."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

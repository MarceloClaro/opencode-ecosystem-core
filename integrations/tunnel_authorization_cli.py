"""CLI local e offline para emitir grants MCP exatos após confirmação humana."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import stat
import sys

from integrations.tunnel_tool_policy import (
    MAX_FRAME_BYTES,
    PolicyDenied,
    ToolPolicy,
    canonical,
    strict_json,
)


def _read_arguments(path: str) -> dict:
    descriptor = None
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        info = os.fstat(descriptor)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600
                or not 0 < info.st_size <= MAX_FRAME_BYTES):
            raise PolicyDenied("Arquivo de argumentos deve ser regular, privado e limitado.")
        payload = os.read(descriptor, MAX_FRAME_BYTES + 1)
        value = strict_json(payload)
        if type(value) is not dict:
            raise PolicyDenied("Argumentos devem ser um objeto JSON.")
        return value
    except (OSError, ValueError, TypeError) as exc:
        raise PolicyDenied("Não foi possível ler argumentos JSON locais.") from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m integrations.tunnel_authorization_cli",
        description="Emite grants privados de uso único somente após aprovação local.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    issue = subparsers.add_parser("issue", help="revisar e emitir um grant exato")
    issue.add_argument("--tool", required=True)
    issue.add_argument("--spec-id", required=True)
    issue.add_argument("--arguments-file", required=True)
    issue.add_argument("--ttl-seconds", type=int, default=900)
    return parser


def main(argv: list[str] | None = None, *, policy: ToolPolicy | None = None,
         input_fn=None, output_fn=None) -> int:
    output = print if output_fn is None else output_fn
    try:
        options = _parser().parse_args(argv)
        if input_fn is None:
            if not sys.stdin.isatty():
                output("Negado: emissão exige confirmação em terminal interativo.")
                return 2
            input_fn = input
        policy = policy or ToolPolicy()
        arguments = _read_arguments(options.arguments_file)
        record = policy.create_grant_record(
            options.tool, arguments, options.spec_id, options.ttl_seconds)
        output("Revisão local do grant (nenhum efeito foi executado):")
        output(f"tool: {record['tool']}")
        output(f"spec_id: {record['spec_id']}")
        output(f"spec_sha256: {record['spec_sha256']}")
        output(f"arguments_sha256: {record['arguments_sha256']}")
        output(f"scope: {canonical(record['scope'])}")
        output(f"expires_at: {record['expires_at']}")
        output(f"arguments: {canonical(arguments)}")
        challenge = f"AUTORIZAR {record['grant_id']}"
        answer = input_fn(f"Digite exatamente {challenge} para persistir: ")
        if answer != challenge:
            output("Cancelado; nenhum grant foi gravado.")
            return 2
        policy.publish_grant(record)
        output(f"Grant local de uso único persistido: {record['grant_id']}")
        return 0
    except (PolicyDenied, OSError, ValueError, TypeError, KeyError) as exc:
        # Não ecoa conteúdo de argumentos nem caminhos privados no erro.
        output(f"Grant não emitido: {exc if isinstance(exc, PolicyDenied) else 'entrada inválida.'}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

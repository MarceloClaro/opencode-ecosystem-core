"""CLI da memória declarativa do usuário (SPEC-935-R1424).

Importar, lembrar e esquecer são atos do operador: por padrão apenas simulam e
só gravam com ``--execute``. Entradas de terceiros só aparecem com
``--incluir-pessoas``. A saída é sempre JSON.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from integrations.user_memory import LAYERS, MAX_CONTENT_BYTES, UserMemoryError, UserMemoryStore


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError(message)


def _emit(value: dict[str, Any]) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))


def _read_text_file(path: str) -> str:
    source = Path(path).expanduser()
    try:
        if not source.is_file() or source.stat().st_size > MAX_CONTENT_BYTES:
            raise UserMemoryError(
                "invalid_content", f"O arquivo precisa existir e ter até {MAX_CONTENT_BYTES} bytes.",
            )
        return source.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise UserMemoryError("invalid_content", "Não foi possível ler o arquivo como UTF-8.") from exc


def _build_parser() -> _Parser:
    parser = _Parser(prog="memoria", description="Memória declarativa do usuário (SPEC-935-R1424).")
    sub = parser.add_subparsers(dest="operation", required=True)
    sub.add_parser("status", help="contagens, local da loja e último evento")

    importar = sub.add_parser("importar", help="lê uma exportação de memória do Claude")
    importar.add_argument("pasta")
    importar.add_argument("--execute", action="store_true", help="grava; sem isto, apenas planeja")
    importar.add_argument("--incluir-pessoas", action="store_true")

    listar = sub.add_parser("listar", help="lista entradas com descrição")
    listar.add_argument("--incluir-pessoas", action="store_true")

    ver = sub.add_parser("ver", help="abre uma entrada por camada/nome")
    ver.add_argument("id")
    ver.add_argument("--incluir-pessoas", action="store_true")

    buscar = sub.add_parser("buscar", help="busca lexical, sem acento")
    buscar.add_argument("consulta")
    buscar.add_argument("--top-k", type=int, default=5)
    buscar.add_argument("--incluir-pessoas", action="store_true")

    lembrar = sub.add_parser("lembrar", help="guarda uma declaração do operador")
    lembrar.add_argument("--camada", required=True, choices=LAYERS)
    lembrar.add_argument("--nome", required=True)
    lembrar.add_argument("--descricao", required=True)
    texto = lembrar.add_mutually_exclusive_group(required=True)
    texto.add_argument("--texto")
    texto.add_argument("--arquivo")
    lembrar.add_argument("--execute", action="store_true", help="grava; sem isto, apenas simula")
    lembrar.add_argument("--incluir-pessoas", action="store_true")

    esquecer = sub.add_parser("esquecer", help="remove por id, por camada ou tudo")
    esquecer.add_argument("id", nargs="?")
    esquecer.add_argument("--camada", choices=LAYERS)
    esquecer.add_argument("--tudo", action="store_true")
    esquecer.add_argument("--execute", action="store_true", help="remove; sem isto, apenas simula")
    return parser


def run_memory_cli(argv: list[str]) -> int:
    """Executa uma operação. Retorna 0 (ok), 1 (recusa ou erro) ou 2 (uso)."""
    try:
        args = _build_parser().parse_args(argv)
    except ValueError as exc:
        _emit({"status": "error", "code": "usage", "error": str(exc)})
        return 2
    try:
        store = UserMemoryStore()
        operation = args.operation
        if operation == "status":
            result = store.status()
        elif operation == "importar":
            from integrations.claude_memory_import import apply_import, plan_import

            runner = apply_import if args.execute else plan_import
            result = runner(args.pasta, store, include_people=args.incluir_pessoas)
        elif operation == "listar":
            result = store.list_entries(include_people=args.incluir_pessoas)
        elif operation == "ver":
            result = store.get(args.id, include_people=args.incluir_pessoas)
        elif operation == "buscar":
            result = store.search(args.consulta, limit=args.top_k, include_people=args.incluir_pessoas)
        elif operation == "lembrar":
            content = args.texto if args.texto is not None else _read_text_file(args.arquivo)
            result = store.remember(
                args.camada, args.nome, args.descricao, content,
                dry_run=not args.execute, include_people=args.incluir_pessoas,
            )
        else:
            result = store.forget(
                args.id, layer=args.camada, everything=args.tudo, dry_run=not args.execute,
            )
    except UserMemoryError as exc:
        _emit(exc.to_dict())
        return 1
    except Exception:  # nenhuma exceção inesperada vira traceback no CLI
        _emit({"status": "error", "code": "internal", "error": "erro interno; consulte o log da aplicação"})
        return 1
    _emit(result)
    return 1 if result.get("status") in {"error", "rejected"} else 0

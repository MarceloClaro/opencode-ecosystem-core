"""R1431 — hooks PreToolUse que protegem a suíte congelada e o livro-razão.

Duas superfícies:

* ``matchers()`` → ``HookMatcher`` para o motor R653 (``hooks.engine``);
* ``python3 -m learning.hooks claude-pretooluse`` → protocolo do Claude Code
  (JSON na entrada padrão; saída 0 permite, 2 bloqueia com motivo em stderr).

A leitura é sempre permitida. Escrita, edição, remoção ou movimentação dos
alvos protegidos é negada. JSON inválido bloqueia (fail-closed).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

from learning.ledger import default_directory

ROOT = Path(__file__).resolve().parents[1]
PROTECTED_FILES = ("benchmarks/autonomy_tasks.json", "benchmarks/autonomy_suite.lock")
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit", "edit", "write", "patch"}
_BASH_WRITE = re.compile(
    r"(>{1,2}|\bsed\s+(-[a-zA-Z]*i|--in-place)|\btee\b|\bmv\b|\bcp\b|\brm\b|\btruncate\b|"
    r"\bdd\b|\bchmod\b|\bln\b|\bpython3?\s+-c\b|\bperl\s+-[a-zA-Z]*i|\bgit\s+(checkout|restore|rm)\b)")
REASON = "R1431: suíte heldout, trava e livro-razão de lições são congelados; mude por spec e decisão humana."


def _protected_paths() -> List[Path]:
    paths = [(ROOT / rel).resolve() for rel in PROTECTED_FILES]
    paths.append(default_directory().expanduser().resolve())
    return paths


def _is_protected(raw: Any) -> bool:
    if not isinstance(raw, str) or not raw.strip():
        return False
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    resolved = candidate.resolve()
    for target in _protected_paths():
        if resolved == target or target in resolved.parents:
            return True
    return False


def _mentions_protected(command: str) -> bool:
    tokens = set(re.findall(r"[^\s'\"=;|&<>()]+", command))
    if any(_is_protected(token) for token in tokens):
        return True
    names = [Path(rel).name for rel in PROTECTED_FILES] + ["ledger.jsonl"]
    return any(name in command for name in names)


def pretooluse(tool_name: str, args: Dict[str, Any], context: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Veredito R653: ``{"allow": bool, "reason": str}``."""
    if not isinstance(args, dict):
        return {"allow": False, "reason": "argumentos inválidos"}
    if tool_name in WRITE_TOOLS:
        for key in ("file_path", "path", "notebook_path", "filePath"):
            if _is_protected(args.get(key)):
                return {"allow": False, "reason": REASON}
        return {"allow": True, "reason": ""}
    if tool_name in ("Bash", "bash"):
        command = args.get("command")
        if not isinstance(command, str):
            return {"allow": False, "reason": "comando Bash inválido"}
        if _mentions_protected(command) and _BASH_WRITE.search(command):
            return {"allow": False, "reason": REASON}
    return {"allow": True, "reason": ""}


def matchers():
    from hooks.engine import HookMatcher

    return [HookMatcher(name, [pretooluse]) for name in
            ("Edit", "Write", "MultiEdit", "NotebookEdit", "Bash", "edit", "write", "patch", "bash")]


def claude_pretooluse(stream=None) -> int:
    stream = stream if stream is not None else sys.stdin
    try:
        payload = json.loads(stream.read())
        tool = payload["tool_name"]
        args = payload.get("tool_input") or {}
    except (ValueError, KeyError, TypeError):
        print("R1431: entrada de hook inválida; bloqueado por segurança.", file=sys.stderr)
        return 2
    verdict = pretooluse(tool, args)
    if verdict["allow"]:
        return 0
    print(verdict["reason"], file=sys.stderr)
    return 2


def main(argv: List[str]) -> int:
    if argv[:1] == ["claude-pretooluse"]:
        return claude_pretooluse()
    print("uso: python3 -m learning.hooks claude-pretooluse", file=sys.stderr)
    return 64


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

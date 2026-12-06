"""R1441 — uma mutação por regra do gate das adoções no orquestrador, com o motor do R1439.

Desliga cada condição de ``marceloclaro/adoption_gates.py`` e reexecuta ``tests/test_r1441_gate_rules.py``.
Se tudo continuar verde, nenhum caso protege aquela regra. "Condição" é só o que o motor instrumenta
(``if``, expressão condicional, ``and``/``or`` em teste, filtro de compreensão): predicados devolvidos
ou atribuídos diretamente e chamadas como ``all()`` não são mutados. O motor e a tabela dos sete
portões do R1439 ficam como estão; este arquivo só aponta o mesmo motor para outro módulo.

    python scripts/gate_mutation_adocoes.py
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = "marceloclaro.adoption_gates"
CASES = "tests/test_r1441_gate_rules.py"

# Regras que repetem outra: desligá-las não muda nenhum resultado. Cada uma traz a base verificável.
REDUNDANT: set[str] = set()


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts import gate_mutation as engine

    source = (ROOT / "marceloclaro/adoption_gates.py").read_text(encoding="utf-8")
    functions = {node.name for node in ast.walk(ast.parse(source)) if isinstance(node, ast.FunctionDef)}
    engine.GATES = {"adocoes": (MODULE, functions)}
    engine.CASES = CASES
    engine.REDUNDANT = REDUNDANT
    total, alive = engine.survivors("adocoes")
    print(f"{total} regras, {len(alive)} sem proteção")
    print(*alive, sep="\n")
    return int(bool(alive))


if __name__ == "__main__":
    raise SystemExit(main())

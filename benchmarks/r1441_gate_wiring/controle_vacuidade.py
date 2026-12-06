"""R1441: controle de vacuidade do motor de mutação sobre o gate das adoções.

Com um único caso que só importa o módulo, toda regra tem de sobreviver: se alguma morresse sem caso
que a proteja, o motor estaria mentindo. Roda em processo próprio, porque o motor só funciona uma
vez por processo (deixa o módulo carregado com o carregador da primeira chamada).

    .venv/bin/python benchmarks/r1441_gate_wiring/controle_vacuidade.py
"""
from __future__ import annotations

import ast
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CASE = 'def test_adocoes_importa():\n    import importlib\n    assert importlib.import_module("marceloclaro.adoption_gates")\n'


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts import gate_mutation as engine

    source = (ROOT / "marceloclaro/adoption_gates.py").read_text(encoding="utf-8")
    functions = {node.name for node in ast.walk(ast.parse(source)) if isinstance(node, ast.FunctionDef)}
    engine.GATES = {"adocoes": ("marceloclaro.adoption_gates", functions)}
    engine.REDUNDANT = set()
    with tempfile.TemporaryDirectory(prefix="r1441-controle-") as tmp:
        case = Path(tmp) / "test_unico.py"
        case.write_text(CASE, encoding="utf-8")
        engine.CASES = str(case)
        total, alive = engine.survivors("adocoes")
    print(f"{total} regras, {len(alive)} sobrevivem")
    return int(not (total > 0 and len(alive) == total))


if __name__ == "__main__":
    raise SystemExit(main())

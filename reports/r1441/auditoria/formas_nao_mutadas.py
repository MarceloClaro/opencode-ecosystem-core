"""R1441: conta, nas funções dos portões, as formas de decisão que o motor de mutação NÃO instrumenta.

O motor (``scripts/gate_mutation.py``, ``arm``) desliga ``if``, expressão condicional, ``and``/``or``
dentro de um teste e filtro de compreensão. A auditoria cruzada (achados codex_b/A2 e claude/C8) mostrou
exemplos de formas que ficam de fora; o revisor cruzado disse não ter medido o alcance nos portões. Esta
contagem mede. Ela mostra o tamanho da zona sem prova de mutação, não diz que cada forma é decisiva.

    .venv/bin/python reports/r1441/auditoria/formas_nao_mutadas.py reports/r1441/auditoria/formas-nao-mutadas.json
"""
from __future__ import annotations

import ast
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

FORMS = {
    "retorno_de_predicado": "return a > b / not x / a and b / a or b",
    "atribuicao_de_predicado": "ok = a > b / not x / a and b",
    "chamada_all_any": "all(...) / any(...)",
    "assert": "assert",
    "while": "while",
    "match": "match",
    "or_fora_de_teste": "x or padrao (valor padrão)",
    "excecao_que_decide": "try/except que muda o resultado",
    "limite_superior_expressoes_booleanas_fora_de_teste": (
        "Compare / not / or / all-any de topo fora de teste e fora de and, em qualquer posição (inclui as "
        "que não decidem nada); as outras linhas contam só return e atribuição diretos, que é o limite inferior"),
}


def is_predicate(node: ast.AST | None) -> bool:
    """Predicado que o motor não liga: o ``and`` é ligado em qualquer posição, então não entra."""
    if isinstance(node, ast.BoolOp):
        return isinstance(node.op, ast.Or)
    if isinstance(node, ast.Compare):
        return True
    return isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not)


def is_all_any(node: ast.AST | None) -> bool:
    return isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("all", "any")


def tests_of(function: ast.FunctionDef) -> set[int]:
    nodes = list(ast.walk(function))
    tests = [n.test for n in nodes if isinstance(n, (ast.If, ast.IfExp))]
    tests += [t for n in nodes if isinstance(n, ast.comprehension) for t in n.ifs]
    return {id(part) for test in tests for part in ast.walk(test)}


def loose_booleans(function: ast.FunctionDef, in_test: set[int]) -> int:
    """Expressões booleanas de topo fora de teste e fora de ``and`` (o motor liga todo ``and``).

    É um limite superior das formas de decisão sem mutação: inclui as que não decidem nada, como
    uma comparação usada só para montar uma mensagem. ``or`` conta; ``and`` não.
    """
    nodes = list(ast.walk(function))
    covered = {id(part) for node in nodes if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And)
               for part in ast.walk(node)}

    def loose(node: ast.AST) -> bool:
        boolean = (isinstance(node, (ast.Compare, ast.BoolOp)) or is_all_any(node)
                   or (isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not)))
        return boolean and id(node) not in in_test and id(node) not in covered

    candidates = [node for node in nodes if loose(node)]
    inner = {id(part) for node in candidates for part in ast.walk(node) if part is not node}
    return sum(id(node) not in inner for node in candidates)


def count(path: Path, functions: set[str]) -> Counter:
    found: Counter = Counter()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for function in ast.walk(tree):
        if not (isinstance(function, ast.FunctionDef) and function.name in functions):
            continue
        in_test = tests_of(function)
        found["limite_superior_expressoes_booleanas_fora_de_teste"] += loose_booleans(function, in_test)
        for node in ast.walk(function):
            if isinstance(node, ast.Return) and (is_predicate(node.value) or is_all_any(node.value)):
                found["retorno_de_predicado" if is_predicate(node.value) else "chamada_all_any"] += 1
            elif isinstance(node, ast.Assign) and (is_predicate(node.value) or is_all_any(node.value)):
                found["atribuicao_de_predicado" if is_predicate(node.value) else "chamada_all_any"] += 1
            elif isinstance(node, ast.Assert):
                found["assert"] += 1
            elif isinstance(node, ast.While):
                found["while"] += 1
            elif isinstance(node, ast.Match):
                found["match"] += 1
            elif isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or) and id(node) not in in_test:
                found["or_fora_de_teste"] += 1
            elif isinstance(node, ast.ExceptHandler):
                found["excecao_que_decide"] += 1
    return found


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit(__doc__)
    from scripts import gate_mutation as engine

    targets = {gate: (Path(module.replace(".", "/") + ".py"), set(functions))
               for gate, (module, functions) in engine.GATES.items()}
    source = ROOT / "marceloclaro/adoption_gates.py"
    targets["adocoes (R1441)"] = (Path("marceloclaro/adoption_gates.py"),
                                  {n.name for n in ast.walk(ast.parse(source.read_text(encoding="utf-8")))
                                   if isinstance(n, ast.FunctionDef)})
    table, total = {}, Counter()
    for gate, (path, functions) in targets.items():
        counts = count(ROOT / path, functions)
        rules = len(engine.arm(ast.parse((ROOT / path).read_text(encoding="utf-8")), functions))
        table[gate] = {"modulo": path.as_posix(), "regras_instrumentadas": rules, "formas_nao_instrumentadas": dict(counts)}
        if gate != "adocoes (R1441)":
            total.update(counts)
    receipt = {"schema": "formas-nao-mutadas-v1", "spec": "SPEC-935-R1441", "formas": FORMS, "portoes": table,
               "total_nos_7_portoes_do_r1439": dict(total),
               "limite": "conta formas sintáticas; não diz se cada uma é decisiva nem se há caso que a exercite. "
                         "As linhas de retorno/atribuição são limite inferior; a de expressões booleanas é limite superior."}
    Path(argv[1]).write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    width = max(len(g) for g in table)
    for gate, row in table.items():
        forms = ", ".join(f"{k}={v}" for k, v in sorted(row["formas_nao_instrumentadas"].items())) or "nenhuma"
        print(f"{gate:{width}s} regras={row['regras_instrumentadas']:3d}  não instrumentadas: {forms}")
    print("TOTAL nos 7 portões do R1439:", dict(total))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

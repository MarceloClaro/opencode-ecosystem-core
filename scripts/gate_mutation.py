"""R1439 — uma mutação por regra dos portões.

Desliga uma condição do portão de cada vez e roda os casos dele em
``tests/test_r1439_gate_rules.py``. Se tudo continuar verde, nenhum caso
protege aquela regra.

    python scripts/gate_mutation.py publicacao
"""
from __future__ import annotations

import ast
import builtins
import contextlib
import importlib.abc
import importlib.machinery
import io
import sys
from pathlib import Path

import pytest
from _pytest.runner import runtestprotocol

ROOT = Path(__file__).resolve().parents[1]
CASES = "tests/test_r1439_gate_rules.py"

# portão: (módulo, funções que decidem)
GATES = {
    "publicacao": ("scientific_lab.external_validation", {
        "_load_json", "_manuscript", "attach_external_validation", "attach_acceptance",
        "attach_authorization", "publication_gate"}),
    "submissao": ("scientific_lab.submission_portal", {"_load", "preflight", "submit"}),
    "alegacoes": ("mci.metacognitive_gate", {
        "_number", "_text", "_evidence", "_external", "evaluate_claim", "aggregate"}),
    "auditoria": ("evolution.audit_gate", {
        "resolve_artifacts", "merkle_root", "verify_cycle", "verify_tamper"}),
    "registro": ("evolution.cycles", {"record_audited"}),
    "guardiao": ("scientific_lab.blind_guardian", {
        "_paths", "_check_numbers", "_files_showing", "seal", "judge",
        "_valid_role_id", "_seal_roles", "_judge_roles", "_append_judgment"}),
    "entrega": ("sdd.spec_engine", {
        "_matches_trusted_test_evidence", "_strict_contract_targets_for_spec",
        "_record_has_passing_runtime_outcome", "_validate_criterion_runtime_evidence",
        "_consume_strict_runtime_execution"}),
}

# Regras que repetem outra do mesmo portão: desligá-las não muda nenhum resultado.
REDUNDANT = {
    "_load: not path.exists()",  # a leitura de arquivo ausente já devolve vazio
    "_number: not math.isfinite(value)",  # o intervalo já barra NaN e infinito
    "_evidence: not items",  # lista vazia já resulta em nenhuma evidência
    # o hash do contrato e o número mínimo de alvos já reprovam estes casos
    "_strict_contract_targets_for_spec: not _SHA256_HEX_RE.fullmatch(spec.evidence_contract_sha256)",
    "_strict_contract_targets_for_spec: canonical_test_file is None",
    "_strict_contract_targets_for_spec: canonical_target is None",
    "_strict_contract_targets_for_spec: canonical_target != target",
    "_validate_criterion_runtime_evidence: expected_test_file is None",
    "_validate_criterion_runtime_evidence: bool(criterion_results)",
    "_validate_criterion_runtime_evidence: bool(records)",
    # contagem negativa já falha nas comparações com zero e com um
    "_record_has_passing_runtime_outcome: any((getattr(record, name) < 0 for name in count_names))",
}


def arm(tree: ast.Module, functions: set[str]) -> list[str]:
    """Troca cada condição ``c`` por ``(c if MUTANT != n else neutro)``."""
    rules = []

    def switch(condition: ast.expr, neutral: bool) -> ast.IfExp:
        rules.append(f"{function.name}: {ast.unparse(condition)}")
        active = ast.Compare(ast.Name("MUTANT", ast.Load()), [ast.NotEq()],
                             [ast.Constant(len(rules) - 1)])
        return ast.IfExp(active, condition, ast.Constant(neutral))

    for function in ast.walk(tree):
        if not (isinstance(function, ast.FunctionDef) and function.name in functions):
            continue
        nodes = list(ast.walk(function))
        tests = [node.test for node in nodes if isinstance(node, (ast.If, ast.IfExp))]
        tests += [test for node in nodes if isinstance(node, ast.comprehension) for test in node.ifs]
        in_test = {id(part) for test in tests for part in ast.walk(test)}
        for node in nodes:
            # `x or padrão` fora de um teste é valor padrão, não regra.
            if isinstance(node, ast.BoolOp) and (isinstance(node.op, ast.And) or id(node) in in_test):
                node.values = [switch(value, isinstance(node.op, ast.And)) for value in node.values]
            elif isinstance(node, (ast.If, ast.IfExp)) and not isinstance(node.test, ast.BoolOp):
                node.test = switch(node.test, False)
            elif isinstance(node, ast.comprehension):
                node.ifs = [test if isinstance(test, ast.BoolOp) else switch(test, False)
                            for test in node.ifs]
    ast.fix_missing_locations(tree)
    return rules


def _refuse_mutant_probe(cases: str) -> None:
    """Um caso que lê a chave da mutação falha em todo mutante e não protege regra nenhuma."""
    for name in (cases, "tests/conftest.py"):
        path = Path(name) if Path(name).is_absolute() else ROOT / name
        if not path.is_file():
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if "MUTANT" in (getattr(node, "id", None), getattr(node, "attr", None), getattr(node, "value", None)):
                raise SystemExit(f"{name} lê a chave da mutação (MUTANT): o caso mataria qualquer mutante")


def survivors(gate: str) -> tuple[int, list[str]]:
    """Total de regras do portão e as que nenhum caso protege."""
    _refuse_mutant_probe(CASES)
    module, functions = GATES[gate]
    rules: list[str] = []
    alive: list[str] = []
    absent: list[str] = []

    class Loader(importlib.machinery.SourceFileLoader):
        def get_code(self, name):
            tree = ast.parse(self.get_data(self.path))
            absent.extend(sorted(functions - {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}))
            rules.extend(arm(tree, functions))
            return compile(tree, self.path, "exec")

    class Finder(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path, target=None):
            if name != module:
                return None
            spec = importlib.machinery.PathFinder.find_spec(name, path)
            spec.loader = Loader(name, spec.origin)
            return spec

    class Rerun:
        def pytest_runtestloop(self, session):
            def passes(mutant: int | None) -> bool:
                builtins.MUTANT = mutant
                reports = [report for item in session.items
                           for report in runtestprotocol(item, log=False)]
                # ``skipped`` também conta como proteção perdida: um mutante que
                # faz o caso sumir não pode passar por verde.
                return bool(reports) and all(report.outcome == "passed" for report in reports)

            if not session.items or not passes(None):
                pytest.exit("os casos do portão faltam, falham ou são pulados sem mutação",
                            returncode=2)
            alive.extend(rule for number, rule in enumerate(rules)
                         if rule not in REDUNDANT and passes(number))
            return True

    sys.meta_path.insert(0, Finder())
    with contextlib.redirect_stdout(io.StringIO()) as output:
        code = pytest.main(["-q", "-p", "no:cacheprovider", CASES, "-k", f"test_{gate}_"], plugins=[Rerun()])
    if code:
        raise SystemExit(output.getvalue())
    if absent:  # um nome errado na tabela faria o portão "passar" sem mutação nenhuma
        raise SystemExit("funções do portão ausentes no módulo: " + ", ".join(absent))
    if not rules:
        raise SystemExit("o portão não gerou nenhuma regra: o módulo não foi carregado pelos casos")
    declared = {rule for rule in REDUNDANT if rule.split(":", 1)[0] in functions}
    missing = sorted(declared - set(rules))
    if missing:
        raise SystemExit("redundância declarada que não existe mais:\n" + "\n".join(missing))
    return len(rules), alive


def main() -> int:
    total, alive = survivors(sys.argv[1])
    print(f"{total} regras, {len(alive)} sem proteção")
    print(*alive, sep="\n")
    return int(bool(alive))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    raise SystemExit(main())

"""R1447: scikit-learn e SymPy carregados só quando usados.

As verificações de `sys.modules` rodam em processo novo, porque a suíte já pode ter
importado as bibliotecas. Os valores de referência foram gravados com o código da
R1446 (`a23d2e9`), em que o roteador treinava a árvore no construtor.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _modulos_carregados_apos(codigo: str) -> list[str]:
    """Roda `codigo` num processo novo e devolve quais bibliotecas pesadas carregou."""
    script = (
        codigo
        + "\nimport json, sys\n"
        + "print(json.dumps([m for m in ('sklearn', 'sympy') if m in sys.modules]))\n"
    )
    resultado = subprocess.run(
        [sys.executable, "-c", script],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=True,
    )
    return json.loads(resultado.stdout.strip().splitlines()[-1])


# ── R1447-1 ──────────────────────────────────────────────────────────────


def test_importar_orquestrador_nao_carrega_sklearn_nem_sympy():
    assert _modulos_carregados_apos("import marceloclaro.orchestrator") == []


def test_roteamento_por_regra_e_classificador_sem_treino_nao_carregam_sklearn():
    codigo = (
        "from skills.tooling.rule_based_router import RuleBasedRouter\n"
        "from skills.tooling.local_classifier import LocalClassifier\n"
        "router = RuleBasedRouter()\n"
        "assert router.route('revisar o código do módulo de pagamento')['method'] == 'rule_match'\n"
        "LocalClassifier()\n"
    )
    assert _modulos_carregados_apos(codigo) == []


# ── R1447-2 ──────────────────────────────────────────────────────────────

# (texto, agente, método, confiança) gravados com o treino no construtor (a23d2e9).
ROTAS_DE_REFERENCIA = [
    ("preciso de uma biblioteca python para baixar papers do scihub", "pypi-searcher", "rule_match", 0.95),
    ("revisar o código do módulo de pagamento", "reviewer", "rule_match", 0.95),
    ("fazer deploy do container docker", "docs-writer", "rule_match", 0.9),
    ("quero entender melhor o assunto", "medico-virtual-supremo", "decision_tree", 0.1667),
    ("organizar as finanças da escola municipal", "medico-virtual-supremo", "decision_tree", 0.1667),
    ("escrever um poema sobre o sertão", "academic_writer", "rule_match", 0.85),
    ("xyz", "medico-virtual-supremo", "decision_tree", 0.1667),
]


def test_roteador_devolve_os_mesmos_resultados_de_antes():
    from skills.tooling.rule_based_router import RuleBasedRouter

    router = RuleBasedRouter()
    obtido = []
    for texto, *_ in ROTAS_DE_REFERENCIA:
        rota = router.route(texto)
        obtido.append((texto, rota["agent"], rota["method"], rota["confidence"]))
    assert obtido == ROTAS_DE_REFERENCIA
    assert router.get_stats()["tree_matches"] == 3


def test_roteador_conta_os_mesmos_agentes_sem_treinar():
    codigo = (
        "from skills.tooling.rule_based_router import RuleBasedRouter\n"
        "assert RuleBasedRouter().get_stats()['agents'] == 21\n"
    )
    assert _modulos_carregados_apos(codigo) == []


def test_classificador_treinado_devolve_as_mesmas_previsoes_de_antes():
    from skills.tooling.local_classifier import LocalClassifier

    classificador = LocalClassifier(add_default_rules=False).fit(
        ["baixar artigo doi", "baixar paper pdf", "deploy servidor",
         "subir container", "revisar codigo", "code review pr"],
        ["download", "download", "devops", "devops", "review", "review"],
    )
    obtido = [
        (texto, classificador.predict(texto)["label"], classificador.predict(texto)["confidence"])
        for texto in ["baixar doi agora", "subir servidor", "revisar pr"]
    ]
    assert obtido == [
        ("baixar doi agora", "download", 0.4556),
        ("subir servidor", "devops", 0.4799),
        ("revisar pr", "review", 0.4581),
    ]


# ── R1447-3 ──────────────────────────────────────────────────────────────


def test_sympy_engine_informa_disponibilidade_sem_importar():
    codigo = (
        "from reasoning.engines import SymPyEngine\n"
        "assert SymPyEngine().available is True\n"
    )
    assert _modulos_carregados_apos(codigo) == []


def test_sympy_engine_indisponivel_quando_sympy_nao_existe(monkeypatch):
    from reasoning.engines import SymPyEngine

    find_spec_original = importlib.util.find_spec

    def sem_sympy(nome, *args, **kwargs):
        if nome == "sympy":
            return None
        return find_spec_original(nome, *args, **kwargs)

    monkeypatch.setattr(importlib.util, "find_spec", sem_sympy)
    motor = SymPyEngine()
    assert motor.available is False
    resultado = motor.reason("cálculo", expression="2 + 3*4")
    assert resultado.conclusion == "avaliação numérica: 14.0"
    assert resultado.confidence == 0.6


def test_sympy_engine_continua_resolvendo_equacoes():
    from reasoning.engines import SymPyEngine

    motor = SymPyEngine()
    assert motor.reason("cálculo", expression="x**2 = 4").conclusion == "soluções para x: [-2, 2]"
    assert motor.reason("cálculo", expression="sin(x)**2 + cos(x)**2").conclusion == "forma simplificada: 1"


# ── R1447-4 ──────────────────────────────────────────────────────────────


def test_lint_do_ci_passa_no_orquestrador():
    if importlib.util.find_spec("ruff") is None:
        pytest.skip("ruff não instalado; o job lint do CI o instala via requirements-dev.txt")
    resultado = subprocess.run(
        [sys.executable, "-m", "ruff", "check", "--select", "E4,E7,E9,F",
         "marceloclaro/orchestrator.py"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr

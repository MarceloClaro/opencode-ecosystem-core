# -*- coding: utf-8 -*-
"""Aceite da SPEC-935-R1518: notas honestas (U1) e ficha PIP real (U2)."""

from __future__ import annotations

import builtins
import random
import re
import subprocess
import sys
from pathlib import Path

import pytest

import airam
from agentic_science_v2.agents import (
    EvolutionManagerAgent,
    MentorAgent,
    PrimeResearcherAgent,
    ProblemCluster,
    ResearchIdea,
    ReviewerAgent,
)
from agentic_science_v2 import deep_research

CHAVES = {"novelty", "feasibility", "excitement", "effectiveness", "overall"}
ALUNO = {"id": 7, "nome": "Pessoa Teste", "frequencia": 81.5, "media": 6.3, "status": "Atenção"}


def _ideia(**extra):
    base = {"title": "T", "hypothesis": "Uma hipótese qualquer", "concepts": ["a", "b", "c"]}
    return ResearchIdea(**{**base, **extra})


# ---------------------------------------------------------------- U1
def test_notas_repetiveis_mesmo_com_sementes_diferentes():
    vistos = []
    for semente in range(5):
        random.seed(semente)
        vistos.append(ReviewerAgent(strictness=0.5).review(_ideia()).scores)
    assert all(v == vistos[0] for v in vistos)


def test_notas_seguem_a_formula_do_desenho():
    notas = ReviewerAgent(strictness=0.5).review(_ideia(hypothesis="x" * 100)).scores
    novelty = (0.3 * 3 / 5 + 0.4 * 0.85) / 0.7
    feasibility = (0.5 * 0.8 + 0.3 * 0.5) / 0.8
    excitement = (0.4 * novelty + 0.3 * 3 / 4) / 0.7
    effectiveness = (0.5 * feasibility + 0.3 * novelty) / 0.8
    overall = 0.3 * novelty + 0.25 * feasibility + 0.25 * excitement + 0.2 * effectiveness
    assert notas == pytest.approx(
        {"novelty": novelty, "feasibility": feasibility, "excitement": excitement,
         "effectiveness": effectiveness, "overall": overall}, abs=0.006)


@pytest.mark.parametrize("strictness", [0.0, 1.0])
@pytest.mark.parametrize("conceitos", [[], ["a"], [str(i) for i in range(40)]])
def test_notas_ficam_entre_zero_e_um(strictness, conceitos):
    notas = ReviewerAgent(strictness).review(_ideia(concepts=conceitos, hypothesis="h" * 900)).scores
    assert set(notas) == CHAVES
    assert all(isinstance(v, (int, float)) and 0.0 <= v <= 1.0 for v in notas.values())


def test_notas_trazem_aviso_de_heuristica():
    ideia = ReviewerAgent().review(_ideia())
    assert ideia.scores_meta["score_kind"] == "heuristic_unvalidated"
    assert ideia.scores_meta["evidence_eligible"] is False
    assert ideia.to_dict()["scores_meta"] == ideia.scores_meta
    assert "heurística não validada" in ideia.rationale.lower()
    EvolutionManagerAgent().distill_ideation([ideia])  # a média das notas continua funcionando


def test_notas_meta_nao_e_compartilhado_entre_ideias():
    a, b = _ideia(), _ideia()
    ReviewerAgent().review(a)
    assert b.scores_meta == {}


def test_notas_do_mentor_sao_neutras_sem_evidencia():
    for c in MentorAgent().construct_problem_space(num_clusters=4):
        assert (c.feasibility, c.novelty_potential, c.embedding) == (0.5, 0.5, [])
        assert c.to_dict()["score_basis"] == "sem_evidencia"


def test_notas_semente_repete_a_exploracao_entre_processos():
    codigo = (
        "from agentic_science_v2.agents import MentorAgent, PrimeResearcherAgent\n"
        "m = MentorAgent(knowledge_graph={'concepts': ['k1','k2','k3','k4']}, seed=11)\n"
        "cs = m.construct_problem_space(num_clusters=3)\n"
        "p = PrimeResearcherAgent(seed=11)\n"
        "print([(c.title, c.concepts) for c in cs])\n"
        "print([(i.hypothesis, i.concepts) for i in p.generate_ideas(cs[0])])\n"
    )
    raiz = Path(__file__).resolve().parents[1]
    saidas = set()
    for hash_seed in ("1", "2", "3"):
        r = subprocess.run([sys.executable, "-c", codigo], cwd=raiz, capture_output=True, text=True,
                           timeout=60, env={"PYTHONHASHSEED": hash_seed, "PATH": "/usr/bin:/bin"})
        assert r.returncode == 0, r.stderr
        saidas.add(r.stdout)
    assert len(saidas) == 1


def test_notas_sem_semente_a_exploracao_continua_variada():
    vistos = {tuple(c.title for c in MentorAgent().construct_problem_space(num_clusters=3))
              for _ in range(25)}
    assert len(vistos) > 1


def test_notas_campos_novos_nao_quebram_construcao_posicional():
    assert ProblemCluster("id", "t", [], [], "d", [], 0.7, 0.8).novelty_potential == 0.8


def test_notas_simulacao_nao_inventa_numeros():
    classe = next(v for v in vars(deep_research).values()
                  if isinstance(v, type) and hasattr(v, "query_api") and hasattr(v, "cross_validate"))
    caixa = classe()
    resposta = caixa.query_api("pubmed", {"q": "x"})
    assert [r["value"] for r in resposta["results"]] == [None] * 3
    assert resposta["evidence_eligible"] is False
    validada = caixa.cross_validate([{"text": "x"}])[0]
    assert validada["simulation_score"] is None
    assert validada["verified"] is False


# ---------------------------------------------------------------- U2
def test_ficha_cria_arquivo_com_os_dados_recebidos(tmp_path):
    caminho = airam.gerar_ficha_pip(ALUNO, tmp_path / "nova")
    texto = Path(caminho).read_text(encoding="utf-8")
    assert Path(caminho).name == "ficha_pip_aluno_7.md"
    for valor in ("Pessoa Teste", "81.5", "6.3", "Atenção", "[PREENCHER]"):
        assert valor in texto
    assert "rascunho" in texto.lower() and "revis" in texto.lower()


def test_ficha_nao_inventa_diagnostico_nem_dado_ausente(tmp_path):
    texto = Path(airam.gerar_ficha_pip({"id": 9}, tmp_path)).read_text(encoding="utf-8")
    assert not re.search(r"\b(TEA|TDAH|TOD|F\d{2}|CID)\b", texto)
    assert "None" not in texto
    assert texto.count("[PREENCHER]") >= 4


def test_ficha_nao_sobrescreve(tmp_path):
    primeira = Path(airam.gerar_ficha_pip(ALUNO, tmp_path))
    primeira.write_text("editada à mão", encoding="utf-8")
    nomes = [Path(airam.gerar_ficha_pip(ALUNO, tmp_path)).name for _ in range(2)]
    assert nomes == ["ficha_pip_aluno_7_2.md", "ficha_pip_aluno_7_3.md"]
    assert primeira.read_text(encoding="utf-8") == "editada à mão"


@pytest.mark.parametrize("ruim", ["../../fora", "/etc/x", "a\\..\\b"])
def test_ficha_fica_dentro_do_destino(tmp_path, ruim):
    destino = tmp_path / "fichas"
    caminho = Path(airam.gerar_ficha_pip({"id": ruim}, destino)).resolve()
    assert caminho.parent == destino.resolve()


@pytest.mark.parametrize("vazio", [{}, {"id": None}, {"id": ""}, {"id": "../"}])
def test_ficha_sem_id_e_recusada(tmp_path, vazio):
    with pytest.raises(ValueError):
        airam.gerar_ficha_pip(vazio, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_ficha_destino_padrao_vem_do_ambiente(tmp_path, monkeypatch):
    monkeypatch.setenv("AIRAM_FICHAS_DIR", str(tmp_path / "env"))
    assert Path(airam.gerar_ficha_pip(ALUNO)).parent == tmp_path / "env"
    monkeypatch.delenv("AIRAM_FICHAS_DIR")
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path / "casa"))
    monkeypatch.setenv("HOME", str(tmp_path / "casa"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "casa"))
    assert Path(airam.gerar_ficha_pip(ALUNO)).parent == tmp_path / "casa" / "airam_fichas"


def _menu(monkeypatch, capsys, *respostas):
    fila = iter([*respostas, *["0"] * 6])
    monkeypatch.setattr(builtins, "input", lambda *_: next(fila))
    monkeypatch.setattr(airam, "limpar_tela", lambda: None)
    airam.menu_principal()
    return capsys.readouterr().out


def test_ficha_menu_anuncia_so_o_que_existe(tmp_path, monkeypatch, capsys):
    pytest.importorskip("fastapi")
    monkeypatch.setenv("AIRAM_FICHAS_DIR", str(tmp_path))
    saida = _menu(monkeypatch, capsys, "4", "101", "")
    arquivos = list(tmp_path.glob("*.md"))
    assert [a.name for a in arquivos] == ["ficha_pip_aluno_101.md"]
    assert str(arquivos[0]) in saida
    assert ".pdf" not in saida


def test_ficha_menu_relata_falha_sem_anunciar_sucesso(tmp_path, monkeypatch, capsys):
    pytest.importorskip("fastapi")

    def falha(*_a, **_k):
        raise OSError("disco cheio")

    monkeypatch.setattr(airam, "gerar_ficha_pip", falha)
    saida = _menu(monkeypatch, capsys, "4", "101", "")
    assert "disco cheio" in saida
    assert "✅" not in saida


@pytest.mark.parametrize("opcao", ["2", "3"])
def test_ficha_menu_rotula_demonstracao(monkeypatch, capsys, opcao):
    assert "DADOS DE DEMONSTRAÇÃO" in _menu(monkeypatch, capsys, opcao, "")


def test_ficha_import_nao_exige_fastapi():
    codigo = "import sys; sys.modules['fastapi'] = None; import airam; print('ok')"
    r = subprocess.run([sys.executable, "-c", codigo], cwd=Path(__file__).resolve().parents[1],
                       capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == "ok", r.stderr

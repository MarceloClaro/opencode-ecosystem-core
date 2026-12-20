"""Testes RED/GREEN do suporte de redação R1467 (SPEC-935-R1467)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from integrations.artigo_guia_suporte_r1467 import (
    SECOES,
    AprovacaoObrigatoria,
    WorkflowGuia,
    validar_suporte,
)

ROOT = Path(__file__).resolve().parent.parent
PASTA = ROOT / "habilidades/artigos-cientificos"
GUIA = PASTA / "GUIA-REDACAO-ALTO-IMPACTO.md"
REFERENCIAS = PASTA / "REFERENCIAS-GUIA.json"
PROVENIENCIA = PASTA / "PROVENIENCIA-R1467.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_guia_tem_doze_secoes_em_portugues_sem_chines() -> None:
    texto = GUIA.read_text(encoding="utf-8")
    cabecalhos = re.findall(r"^## (\d+)\. ", texto, flags=re.MULTILINE)
    assert cabecalhos == [str(n) for n in range(1, 13)]
    assert not re.search(r"[\u4e00-\u9fff]", texto), "guia não pode conter caracteres chineses"
    assert "Nunca avançar sem aprovação explícita" in texto
    assert [secao["id"] for secao in SECOES] == [str(n) for n in range(1, 13)]


def test_referencias_sao_229_e_nao_auditadas() -> None:
    dados = json.loads(REFERENCIAS.read_text(encoding="utf-8"))
    entradas = dados["referencias"]
    assert dados["total"] == 229
    assert len(entradas) == 229
    assert [item["n"] for item in entradas] == list(range(1, 230))
    for item in entradas:
        assert item["titulo"].strip()
        assert item["url"].startswith(("http://", "https://"))
        assert item["acessado_em"] == "2025-04-19"
        assert item["auditado"] is False
        assert item.get("doi") in (None, ""), "DOI não pode ser inferido"


def test_proveniencia_registra_hashes_e_ausencia_de_auditoria() -> None:
    dados = json.loads(PROVENIENCIA.read_text(encoding="utf-8"))
    assert dados["origem"] == "operador"
    assert dados["data"] == "2026-12-20"
    assert dados["secoes"] == 12
    assert dados["referencias"] == 229
    assert dados["referencias_auditadas"] == 0
    assert dados["sha256"]["guia"] == _sha(GUIA)
    assert dados["sha256"]["referencias"] == _sha(REFERENCIAS)


def test_workflow_bloqueia_avanco_sem_aprovacao_explicita() -> None:
    fluxo = WorkflowGuia()
    assert fluxo.secao_atual["id"] == "1"
    assert fluxo.estado == "AGUARDANDO_APROVACAO"
    with pytest.raises(AprovacaoObrigatoria):
        fluxo.avancar()
    assert fluxo.tentativas_bloqueadas == 1
    assert fluxo.secao_atual["id"] == "1"


def test_workflow_só_avanca_com_aprovacao_da_secao_atual() -> None:
    fluxo = WorkflowGuia()
    assert fluxo.aprovar("2") is False
    assert fluxo.estado == "AGUARDANDO_APROVACAO"
    assert fluxo.aprovar("1") is True
    fluxo.avancar()
    assert fluxo.secao_atual["id"] == "2"
    assert fluxo.estado == "AGUARDANDO_APROVACAO"

    for secao in SECOES[1:]:
        assert fluxo.aprovar(secao["id"]) is True
        fluxo.avancar()
    assert fluxo.estado == "CONCLUIDO"
    assert len(fluxo.aprovacoes) == 12
    assert fluxo.tentativas_bloqueadas == 0


def test_validador_confere_promessas_e_hashes() -> None:
    resultado = validar_suporte()
    assert resultado["valido"] is True
    assert resultado["promessas_proibidas"] == []
    assert resultado["secoes"] == 12
    assert resultado["referencias"] == 229
    assert resultado["referencias_auditadas"] == 0
    assert resultado["caracteres_chineses"] == 0
    assert resultado["workflow_regra_presente"] is True


def test_config_e_skills_registradas_permanecem_inalteradas() -> None:
    assert _sha(ROOT / "opencode.json") == (
        "1c055dea8d2c1906799775145c04a142f8763acb1362822075ed142cb5d583d8"
    )
    assert _sha(ROOT / "federation/activated.json") == (
        "f88eff64f56910b35ec0bf461b6c846d1bb3062cc60dd14fda42dcf820a6cbd4"
    )
    assert not (ROOT / ".opencode/skills/guia-redacao-alto-impacto").exists()
    # O prompt legado em chinês é preservado por proveniência; a camada nova
    # é aditiva e não substitui a skill registrada em R1425.
    assert _sha(PASTA / "SKILL.md") == (
        "e9489043f85bc7381d475560d83ac0a9147b66a6a46c01c6df26dd73bd67a6dc"
    )

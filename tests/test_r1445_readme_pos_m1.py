"""Contrato documental da atualização pós-M1 (SPEC-935-R1445)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- pos-m1-r1445:start -->"
END = "<!-- pos-m1-r1445:end -->"


def section() -> str:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert readme.count(START) == readme.count(END) == 1, "falta bloco pós-M1 delimitado e único"
    text = readme.split(START, 1)[1].split(END, 1)[0]
    return re.sub(r"\s+", " ", text)


def test_readme_explica_as_implementacoes_pos_m1():
    text = section()
    for term in ("R1439", "R1440", "R1441", "R1443", "guardião", "orquestrador", "papéis",
                 "especialistas", "custódia", "legados", "governança"):
        assert term in text, term


def test_medicao_pareada_confere_com_o_recibo_r1441():
    text = section()
    receipt = json.loads((ROOT / "reports/r1441/comparacao.json").read_text(encoding="utf-8"))
    metrics = receipt["metricas"]
    assert metrics["antes"]["M1_deteccao_A"] == "0/11"
    assert metrics["depois"]["M1_deteccao_A"] == "11/11"
    assert metrics["depois"]["M2_falsos_positivos_C"] == "0/8"
    assert metrics["depois"]["M3_controle_B"] == "2/2"
    for fraction in ("0/11", "11/11", "0/8", "2/2"):
        assert fraction in text
    assert "corpus" in text and "medição" in text


def test_resultados_r1443_conferem_com_manifesto_e_recibos():
    text = section()
    manifest = json.loads((ROOT / "reports/r1443/manifest.json").read_text(encoding="utf-8"))
    assert manifest["regression"]["tests"] == 538
    assert manifest["regression"]["failures"] == manifest["regression"]["errors"] == 0
    assert manifest["mutation"]["guardiao"] == {"conditions": 42, "survivors": 0}
    assert manifest["mutation"]["adocoes"] == {"conditions": 102, "survivors": 0}
    sdd = json.loads((ROOT / "reports/r1443/recibos/spec-verifier.json").read_text(encoding="utf-8"))
    assert sdd["verification_scope"] == "criteria_only" and sdd["red_history_valid"] is False
    for term in ("40 testes", "538 testes", "42 condições", "102 condições", "zero sobreviventes",
                 "snapshot", "não é a suíte global"):
        assert term in text, term


def test_avaliacao_distingue_rigor_interno_de_validacao_externa():
    text = section()
    for term in ("revisão interna", "não é validação externa", "mesma conta", "A5",
                 "histórico TDD formal", "pendente", "duas falhas preexistentes",
                 "não promove L4", "não demonstra superioridade", "identidade ou execução"):
        assert term in text, term
    assert "Qualis A1 garantido" not in text and "validação externa aprovada" not in text


def test_links_locais_da_atualizacao_apontam_para_artefatos():
    text = section()
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", text)
    assert len(links) >= 5
    for link in links:
        assert "://" not in link, "fontes do bloco devem ser os recibos locais"
        path = (ROOT / link.split("#", 1)[0]).resolve()
        assert path.is_relative_to(ROOT) and path.is_file(), link


def test_spec_tem_tres_criterios_executaveis():
    from sdd.spec_engine import SpecRegistry

    registry = SpecRegistry()
    registry.load_formal_specs()
    spec = registry.get("SPEC-935-R1445")
    assert spec is not None
    assert {criterion.criterion_id for criterion in spec.criteria} == {"R1445-1", "R1445-2", "R1445-3"}
    assert spec.evidence_contract_valid is True

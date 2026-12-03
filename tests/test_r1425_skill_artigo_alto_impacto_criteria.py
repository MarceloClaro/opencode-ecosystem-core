# -*- coding: utf-8 -*-
"""SPEC-935-R1425 — critérios executáveis da skill de artigo de alto impacto.

A skill é híbrida: frontmatter e regras auditáveis em PT-BR, corpo com o
prompt-mestre original do operador (em chinês) entre marcadores. Arquivo
ausente vira falha de asserção, para que a fase RED registre ausência de
comportamento.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILL_ID = "artigo-cientifico-alto-impacto"
SKILL_DIR = ROOT / ".opencode" / "skills" / SKILL_ID
SKILL = SKILL_DIR / "SKILL.md"
MANIFEST = SKILL_DIR / "references" / "PROVENIENCIA.json"
GATE = SKILL_DIR / "scripts" / "verificar_saida_ptbr.py"
BEGIN = "<!-- PROMPT-ORIGINAL:INICIO -->"
END = "<!-- PROMPT-ORIGINAL:FIM -->"
CJK = re.compile(r"[\u3000-\u303f\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]")


def _text() -> str:
    assert SKILL.is_file(), f"skill ausente: {SKILL.relative_to(ROOT)}"
    return SKILL.read_text(encoding="utf-8")


def _frontmatter(text: str) -> dict:
    match = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "frontmatter YAML ausente"
    meta = yaml.safe_load(match.group(1))
    assert isinstance(meta, dict)
    return meta


def _parts(text: str) -> tuple[str, str]:
    """Devolve (cabeçalho em PT-BR, corpo original entre os marcadores)."""
    assert text.count(BEGIN) == 1 and text.count(END) == 1, "marcadores do prompt original ausentes ou repetidos"
    header, rest = text.split(BEGIN + "\n", 1)
    body, _tail = rest.split("\n" + END, 1)
    return header, body


def _gate():
    assert GATE.is_file(), f"gate de idioma ausente: {GATE.relative_to(ROOT)}"
    spec = importlib.util.spec_from_file_location("verificar_saida_ptbr_r1425", GATE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --------------------------------------------------------------------- C1
def test_c1_skill_structure_and_routable_ptbr_description():
    meta = _frontmatter(_text())
    assert meta["name"] == SKILL_ID == SKILL_DIR.name
    description = meta["description"]
    assert isinstance(description, str)
    assert 80 <= len(description) <= 1024
    assert not CJK.search(description), "descrição em chinês fica invisível ao roteador do Core"
    from transformer.embedder import _tokenize

    assert len(_tokenize(description)) >= 12
    assert not CJK.search(meta["name"])


# --------------------------------------------------------------------- C2
def test_c2_original_prompt_preserved_and_hashed():
    _header, body = _parts(_text())
    assert MANIFEST.is_file(), "manifesto de proveniência ausente"
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    raw = body.encode("utf-8")
    assert manifest["sha256"] == hashlib.sha256(raw).hexdigest()
    assert manifest["caracteres"] == len(body)
    assert manifest["bytes_utf8"] == len(raw)
    assert manifest["idioma_do_corpo"] == "zh-CN"
    assert manifest["idioma_de_saida"] == "pt-BR"
    assert manifest["spec"] == "SPEC-935-R1425"
    assert len(CJK.findall(body)) > len(body) * 0.5, "o corpo deveria ser majoritariamente chinês"
    assert body.count("巴西葡萄牙语") >= 2
    assert "PT-BR" in body
    assert "[VERIFICAR]" in body
    assert not body.startswith("\n") and not body.endswith("\n")


# --------------------------------------------------------------------- C3
def test_c3_header_states_auditable_rules_in_ptbr():
    header, _body = _parts(_text())
    rules = header.split("\n---\n", 1)[1]
    assert not CJK.search(rules), "as regras auditáveis devem estar em português"
    folded = rules.casefold()
    for required in (
        "português do brasil",
        "[verificar]",
        "nunca inventar",
        "doi",
        "sem promessa",
        "qualis",
        "gates do core",
        "prevalecem",
        "revisão humana",
        "scripts/verificar_saida_ptbr.py",
        "pesquisa-artigo-qualis-a1",
        "artigo-academico-abnt",
        "references/proveniencia.json",
    ):
        assert required in folded, f"regra ausente no cabeçalho: {required}"
    assert len(rules) < 2600, "o cabeçalho é carregado a cada uso: deve permanecer curto"


# --------------------------------------------------------------------- C4
def test_c4_output_language_gate(tmp_path):
    gate = _gate()

    approved = gate.analisar(
        "Título: Efeitos do brincar livre na atenção\n\n"
        "Palavras-chave: atenção. infância. brincar livre.\n"
        "Abstract: Free play and attention in preschoolers."
    )
    assert approved["aprovado"] is True
    assert approved["erros"] == []
    assert "não garante" in approved["limites"]

    rejected = gate.analisar("Introdução\n本研究探讨注意力。\nConclusão，fim")
    assert rejected["aprovado"] is False
    assert [item["linha"] for item in rejected["erros"]] == [2, 3]
    assert all(item["tipo"] == "cjk" for item in rejected["erros"])

    warned = gate.analisar("A equipa abriu o ficheiro.\nA equipe abriu o arquivo.")
    assert warned["aprovado"] is True
    assert sorted(item["termo"] for item in warned["avisos"]) == ["equipa", "ficheiro"]
    assert all(item["linha"] == 1 for item in warned["avisos"])

    good = tmp_path / "bom.md"
    good.write_text("Resumo em português do Brasil.\n", encoding="utf-8")
    bad = tmp_path / "ruim.md"
    bad.write_text("Resumo\n摘要\n", encoding="utf-8")
    assert gate.main([str(good)]) == 0
    assert gate.main([str(bad)]) == 1
    assert gate.main([]) == 2
    assert gate.main([str(tmp_path / "inexistente.md")]) == 2


# --------------------------------------------------------------------- C5
def test_c5_acquisition_policy_stated_without_new_authorization():
    header, body = _parts(_text())
    rules = header.split("\n---\n", 1)[1]
    folded = rules.casefold()
    assert "open_science_only" in folded
    assert "paywall" in folded
    assert "r469" in folded and "r470" in folded
    assert "sci-hub" not in folded and "scihub" not in folded
    assert "sci-hub" not in body.casefold() and "scihub" not in body.casefold()

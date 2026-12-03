"""Acceptance tests for the v16 manuscript remediation roadmap."""

from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "specs/SPEC-935-R1320-plano-remediacao-artigo-v16.md"
PLAN = ROOT / "producao_cientifica/auditoria/artigo_v16/M9_plano_remediacao_10_10.md"


def _normalized_plan() -> str:
    return re.sub(r"\s+", " ", PLAN.read_text(encoding="utf-8").casefold())


def test_spec_and_plan_exist_and_are_nonempty() -> None:
    for path in (SPEC, PLAN):
        assert path.is_file(), f"artefato ausente: {path}"
        assert path.stat().st_size > 0, f"artefato vazio: {path}"


def test_plan_preserves_scope_and_known_sample_counts() -> None:
    plan = _normalized_plan()
    required = (
        "1.960 pares",
        "566 registros vgg19",
        "fora da comparação",
        "não recalcular",
        "importância condicional da mlp",
        "não é vazamento confirmado",
    )
    for marker in required:
        assert marker in plan, f"invariante ausente do plano: {marker}"


def test_plan_keeps_unverified_ethics_and_provenance_as_blockers() -> None:
    plan = _normalized_plan()
    for marker in (
        "fonte e versão exatas",
        "licença",
        "consentimento",
        "aprovação/dispensa institucional",
        "critérios dos rótulos",
        "vínculo imagem–participante",
        "10.17632/nfcv6x8n7h.1",
        "não confirmada",
    ):
        assert marker in plan, f"bloqueador ou limite ausente: {marker}"


def test_plan_has_gated_analysis_and_operator_input_checklist() -> None:
    plan = _normalized_plan()
    for marker in (
        "g0",
        "g1",
        "g2",
        "g3",
        "divisão por participante",
        "dimensões de entrada são diferentes",
        "lista de insumos",
        "não envie imagens",
        "não promete nota 10/10",
        "não pronto para submissão",
    ):
        assert marker in plan, f"gate ou condição de parada ausente: {marker}"

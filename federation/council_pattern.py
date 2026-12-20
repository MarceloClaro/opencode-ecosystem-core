"""Padrão nativo de deliberação estruturada (SPEC-935-R1462).

Reimplementa a *forma* do conselho (múltiplas perspectivas, rodadas, decisão
rastreável) usando apenas capacidades do Core. Não importa agentes, skills,
scripts ou runtime do `agentic-council`; não chama LLM, A2A real nem rede.
A conclusão é sempre submetida ao operador — nunca autoaprovada.
"""

from __future__ import annotations

from typing import Any

# Perspectiva -> capacidade já existente no Core. A perspectiva é um ângulo de
# análise, não uma identidade persistente de agente de terceiros.
PERSPECTIVES: dict[str, str] = {
    "architect": "architect (agents/catalog)",
    "skeptic": "31_agente_blind_peer_review_emulado",
    "security-auditor": "security-auditor",
    "coder": "coder",
    "reviewer": "reviewer",
    "prioritization-engine": "prioritization-engine",
    "scientific-review": "scientific-review",
    "etica": "32_agente_etica_open_science",
}


class CouncilPattern:
    """Deliberação em duas rodadas com decisão registrada e não autoaprovada."""

    def convene(
        self,
        *,
        question: str,
        perspectives: list[str],
        evidence: list[str],
    ) -> dict[str, Any]:
        if not question or not question.strip():
            raise ValueError("question não pode ser vazia")
        if not perspectives:
            raise ValueError("perspectives não pode ser vazio")
        unknown = [p for p in perspectives if p not in PERSPECTIVES]
        if unknown:
            raise ValueError(f"perspectivas não mapeadas no Core: {unknown}")

        positions = [
            {
                "perspective": p,
                "core_capability": PERSPECTIVES[p],
                "position": None,
                "evidence": list(evidence),
            }
            for p in perspectives
        ]
        rounds = [
            {
                "round": 1,
                "kind": "positions",
                "participants": [r["perspective"] for r in positions],
                "decision": None,
                "evidence": list(evidence),
            },
            {
                "round": 2,
                "kind": "cross_exam_and_synthesis",
                "participants": [r["perspective"] for r in positions],
                "decision": None,
                "evidence": list(evidence),
            },
        ]
        return {
            "mode": "native_pattern",
            "question": question,
            "positions": positions,
            "rounds": rounds,
            "third_party_agents": [],
            "external_runtime_required": False,
            "conclusion": {
                "auto_approved": False,
                "requires_operator_decision": True,
                "evidence": list(evidence),
            },
        }

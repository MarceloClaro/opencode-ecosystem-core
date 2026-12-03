"""Reconstrói o recibo R1347 a partir do corpus retido e das saídas MCP já obtidas.

Uso:
    python build_r1347_receipt.py

O script não chama os scanners MCP: suas saídas integrais ficam em
``scanner_mcp_results.json``, gravadas pela ponte MCP com o mesmo corpus.
Aqui elas são normalizadas e combinadas com o ``DiagnosticPipeline`` local.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))

from scanners.pipeline import DiagnosticPipeline  # noqa: E402
CORPUS = HERE / "r1347_corpus.txt"
MCP_RESULTS = HERE / "scanner_mcp_results.json"
OUTPUT = HERE / "scanner_receipts.json"
CORPUS_ID = "R1347-article-crateus"

AUTHORITY_MCP = {
    "scope": "lexical_triage_only",
    "scientific_certification": False,
    "publication_allowed": False,
    "confidence_promotion_allowed": False,
    "can_request_review": True,
    "policy_changes_allowed": False,
}


def normalize_mcp(raw: dict, tool: str, corpus_sha256: str) -> dict:
    result = raw["result"]
    triage = result.get("triage", {})
    return {
        "tool": tool,
        "score_kind": "lexical_heuristic",
        "raw_score_kind": result["score_kind"],
        "status": result["status"],
        "scientific_quality_assessed": bool(result.get("scientific_quality_assessed", False)),
        "external_validation": bool(result.get("external_validation", False)),
        "human_review_required": bool(
            result.get("human_review_required", triage.get("human_review_required", False))
        ),
        "authority": result.get("authority", AUTHORITY_MCP),
        "recommendations": result.get("recommendations", []),
        "input_sha256": triage.get("input_sha256", corpus_sha256),
        "raw": result,
    }


def build() -> dict:
    corpus = CORPUS.read_text(encoding="utf-8")
    corpus_sha256 = hashlib.sha256(corpus.encode("utf-8")).hexdigest()
    mcp = json.loads(MCP_RESULTS.read_text(encoding="utf-8"))
    if mcp["scientific_reasoning_scan"].get("ok") is not True:
        raise ValueError("scientific_reasoning_scan sem resultado válido")
    if mcp["super_rigor_audit"].get("ok") is not True:
        raise ValueError("super_rigor_audit sem resultado válido")

    scientific = normalize_mcp(
        mcp["scientific_reasoning_scan"],
        "scanners-mcp.scientific_reasoning_scan",
        corpus_sha256,
    )
    rigor = normalize_mcp(
        mcp["super_rigor_audit"], "scanners-mcp.super_rigor_audit", corpus_sha256
    )
    if scientific["human_review_required"] is not True:
        raise ValueError("scanner científico sem exigência de revisão humana")
    if rigor["external_validation"] is not False:
        raise ValueError("super_rigor_audit alegou validação externa")

    goals = [
        {
            "name": "Auditar manuscrito observacional",
            "description": "Avaliar cobertura, lacunas e hipóteses sem alegar validação externa",
            "weight": 1.0,
        }
    ]
    social_params = {
        "titulo": "Variação observada do NDVI anual máximo em Crateús-CE",
        "resumo": "Artigo observacional descritivo.",
        "metodologia": "Séries MOD13Q1 e CHIRPS.",
        "resultados": "Três pares, dois com aumento e um com queda.",
        "conclusoes": "Sem causalidade.",
        "orcamento_estimado": 0.0,
        "num_pesquisadores": 0,
        "anos_projeto": 0,
    }
    pipeline = DiagnosticPipeline(domain="geography")
    full = pipeline.run(
        corpus,
        domain="geography",
        goals=goals,
        include_social=True,
        social_params=social_params,
        corpus_mode="retained",
        corpus_id=CORPUS_ID,
        expected_corpus_sha256=corpus_sha256,
    )
    json.dumps(full)
    summary = {
        "verification": full.get("verification"),
        "noological_coverage_pct": full["noological"].get("summary", {}).get("overall_coverage_pct"),
        "noological_grade": full["noological"].get("summary", {}).get("completeness_grade"),
        "teleological_score": full["teleological"].get("score"),
        "potentiality_score_kind": full["potentiality"].get("score_kind"),
        "potentiality_hypothesis_only": full["potentiality"].get("hypothesis_only"),
        "evolutionary_total_gaps": full["evolutionary"].get("total_gaps"),
    }
    local = {
        "tool": "scanners.pipeline.DiagnosticPipeline.run",
        "score_kind": "local_heuristic",
        "status": "local_diagnostic_only",
        "scientific_quality_assessed": False,
        "external_validation": False,
        "human_review_required": True,
        "authority": {**AUTHORITY_MCP, "scope": "local_heuristic_triage_only"},
        "recommendations": [
            "Tratar cobertura e scores como triagem lexical local, não como qualidade científica."
        ],
        "input_sha256": corpus_sha256,
        "corpus_mode": "retained",
        "corpus_id": CORPUS_ID,
        "summary": summary,
        "raw": full,
    }
    return {
        "spec_id": "SPEC-935-R1347",
        "generated_at": "2026-11-28",
        "corpus_mode": "retained",
        "corpus_id": CORPUS_ID,
        "corpus_sha256": corpus_sha256,
        "corpus_chars": len(corpus),
        "corpus_file": "r1347_corpus.txt",
        "normalization_note": (
            "Campos human_review_required, external_validation, scientific_quality_assessed e a "
            "família score_kind são normalizados a partir dos campos brutos; o objeto raw preserva "
            "a saída integral, inclusive raw_score_kind. Scores são heurísticos e não avaliam "
            "qualidade científica."
        ),
        "scientific_reasoning_scan": scientific,
        "super_rigor_audit": rigor,
        "diagnostic_pipeline": local,
        "editorial_action": {
            "anchor": (
                "Recomendação real dos scanners: explicite hipótese, previsão mensurável e "
                "critérios de refutação."
            ),
            "applied": True,
            "target": "modules/03_metodo.tex",
            "causal_claim_added": False,
            "numbers_changed": False,
        },
        "externally_validated": False,
        "overall_grade_claimed": False,
    }


if __name__ == "__main__":
    receipt = build()
    OUTPUT.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("corpus_sha256:", receipt["corpus_sha256"])
    print("receipt_sha256:", hashlib.sha256(OUTPUT.read_bytes()).hexdigest())

"""Executa o pipeline local sem SROI e sela recibos dos scanners R1359.

Os dois scanners MCP são executados separadamente pela ponte e preservados em
scanner_mcp_results_r1359.json. O pipeline local roda apenas sobre o corpus
R1359 retido; SocialImpactScanner fica deliberadamente desativado porque seus
valores monetários padrão não estão ancorados nos dados do estudo.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
CORPUS = HERE / "corpus_r1359.txt"
MCP_RESULTS = HERE / "scanner_mcp_results_r1359.json"
HISTORICAL_R1353 = HERE / "historical_r1353_core_scan_baseline.json"
HISTORICAL_CORPUS = HERE.parent / "r1347_corpus.txt"
PIPELINE_SOURCE = ROOT / "scanners" / "pipeline.py"
OUTPUT_RAW = HERE / "scanner_local_pipeline_r1359.json"
OUTPUT_RECEIPTS = HERE / "scanner_receipts_r1359.json"
sys.path.insert(0, str(ROOT))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local_pipeline_run(corpus: str, corpus_sha: str) -> dict[str, Any]:
    from scanners.pipeline import DiagnosticPipeline

    pipeline = DiagnosticPipeline(domain="remote_sensing")
    return pipeline.run(
        corpus,
        domain="remote_sensing",
        include_social=False,
        corpus_mode="retained",
        corpus_id="R1359-crateus-article",
        expected_corpus_sha256=corpus_sha,
    )


def build() -> dict[str, Any]:
    corpus = CORPUS.read_text(encoding="utf-8")
    corpus_sha = hashlib.sha256(corpus.encode("utf-8")).hexdigest()
    mcp = json.loads(MCP_RESULTS.read_text(encoding="utf-8"))
    if mcp.get("corpus_chars") != len(corpus):
        raise ValueError("resultado MCP não corresponde ao corpus R1359")
    for key in ("scientific_reasoning_scan", "super_rigor_audit"):
        if mcp.get("runs", {}).get(key, {}).get("ok") is not True:
            raise ValueError(f"resultado MCP inválido: {key}")
        raw = mcp["runs"][key]["result"]
        nested = raw.get("result", {})
        triage = nested.get("triage") or nested.get("scientific_rigor", {}).get("triage")
        if not isinstance(triage, dict) or triage.get("input_sha256") != corpus_sha:
            raise ValueError(f"scanner MCP usa entrada divergente: {key}")
    local = local_pipeline_run(corpus, corpus_sha)
    if local.get("measurement", {}).get("measured_corpus_sha256") != corpus_sha:
        raise ValueError("pipeline local não mediu o corpus retido exato")
    if "social_impact" in local:
        raise ValueError("SROI não autorizado para este artigo")
    OUTPUT_RAW.write_text(
        json.dumps(local, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    historical = json.loads(HISTORICAL_R1353.read_text(encoding="utf-8"))
    historical_measurement = historical.get("measurement", {})
    historical_corpus_sha = hashlib.sha256(
        HISTORICAL_CORPUS.read_bytes()
    ).hexdigest()
    if historical_measurement.get("measured_corpus_sha256") != historical_corpus_sha:
        raise ValueError("artefato histórico não corresponde ao corpus R1353 retido")

    input_paths = [CORPUS, HISTORICAL_CORPUS, HERE / "main.tex", *(HERE / "modules" / name for name in (
        "00_preamulo.tex", "01_introducao.tex", "02_area_e_dados.tex",
        "03_metodo.tex", "04_resultados_ndvi.tex", "05_resultados_chirps.tex",
        "06_mapas_r1359.tex", "07_discussao.tex", "08_conclusao_r1359.tex",
        "09_referencias.tex",
    ))]
    inputs = {
        str(path.relative_to(ROOT)): sha(path)
        for path in input_paths
    }
    runs = []
    sci_raw = mcp["runs"]["scientific_reasoning_scan"]["result"]["result"]
    rigor_raw = mcp["runs"]["super_rigor_audit"]["result"]["result"]
    runs.append({
        "id": "scientific_reasoning_scan",
        "tool": "scanners-mcp.scientific_reasoning_scan",
        "status": "completed",
        "version": sci_raw.get("score_version"),
        "triage_version": sci_raw.get("triage", {}).get("version"),
        "input_sha256": corpus_sha,
        "output_file": "scanner_mcp_results_r1359.json",
        "output_observed": {
            "sri_score": sci_raw.get("sri_score"),
            "falsifiability_score": sci_raw.get("falsifiability_score"),
            "methodology_score": sci_raw.get("methodology_score"),
            "status": sci_raw.get("status"),
        },
        "limitations": sci_raw.get("limitations", []),
    })
    runs.append({
        "id": "diagnostic_pipeline_historical_r1353",
        "tool": "scanners.pipeline.DiagnosticPipeline.run (recibo histórico preservado)",
        "status": "completed",
        "version": "execução histórica; versão de código não retida junto ao JSON",
        "input_path": str(HISTORICAL_CORPUS.relative_to(ROOT)),
        "input_sha256": historical_corpus_sha,
        "output_file": "historical_r1353_core_scan_baseline.json",
        "output_observed": {
            "verification": historical.get("verification"),
            "noological_coverage_pct": historical.get("noological", {}).get("coverage"),
            "evolutionary": historical.get("evolutionary"),
            "social_sroi_ratio_excluded": 2.5548331,
        },
        "limitations": [
            "É resultado histórico sobre o corpus R1353, não sobre o manuscrito R1359.",
            "A execução veio de um artefato JSON preexistente; a versão exata do código da época não foi preservada.",
            "O SROI numérico deriva de valores monetários padrão sem base local e é explicitamente excluído como evidência/resultado.",
            "O output é triagem heurística local, não valida qualidade científica ou risco de viés.",
        ],
    })
    runs.append({
        "id": "super_rigor_audit",
        "tool": "scanners-mcp.super_rigor_audit",
        "status": "completed",
        "version": "score schema reported by MCP; no separate version field",
        "input_sha256": corpus_sha,
        "output_file": "scanner_mcp_results_r1359.json",
        "output_observed": {
            "excellence_score": rigor_raw.get("excellence_score"),
            "passed": rigor_raw.get("passed"),
            "status": rigor_raw.get("status"),
            "external_validation": rigor_raw.get("external_validation"),
        },
        "limitations": rigor_raw.get("scientific_rigor", {}).get("limitations", []),
    })
    local_tool = local.get("noological", {})
    runs.append({
        "id": "diagnostic_pipeline_local",
        "tool": "scanners.pipeline.DiagnosticPipeline.run",
        "status": "completed",
        "version": f"source sha256 {sha(PIPELINE_SOURCE)}",
        "input_sha256": corpus_sha,
        "output_file": "scanner_local_pipeline_r1359.json",
        "output_observed": {
            "verification": local.get("verification"),
            "noological_coverage_pct": local_tool.get("coverage"),
            "noological_summary": local_tool.get("summary"),
            "teleological": local.get("teleological"),
            "evolutionary": local.get("evolutionary"),
            "potentiality": local.get("potentiality"),
            "reversa": local.get("reversa"),
            "social_impact_invoked": "social_impact" in local,
        },
        "limitations": [
            "Triagem heurística local; não avalia qualidade científica, validade, risco de viés ou adequação editorial.",
            "Cobertura noológica é presença lexical de categorias do scanner, não lacuna da literatura.",
            "Teleologia depende da meta de auditoria explicitamente fornecida e não avalia hipótese causal.",
            "Potentiality e reversa tratam componentes/estrutura textual do Core, não o mérito científico do artigo.",
            "O scanner social/SROI não foi executado: premissas monetárias padrão não têm base nos dados e foram deliberadamente excluídas.",
            "Execução local não é revisão independente nem validação externa.",
        ],
    })
    runs.append({
        "id": "social_impact_sroi",
        "tool": "scanners.pipeline.DiagnosticPipeline.run(include_social=True)",
        "status": "blocked",
        "output_observed": None,
        "limitations": [
            "Bloqueado deliberadamente: o scanner usa monetização sem premissas locais validadas; não apresentar SROI como resultado do estudo."
        ],
    })
    receipts = {
        "spec_id": "SPEC-935-R1359",
        "generated_at": date.today().isoformat(),
        "corpus_id": "R1359-crateus-article",
        "corpus_mode": "retained",
        "corpus_path": str(CORPUS.relative_to(ROOT)),
        "corpus_sha256": corpus_sha,
        "corpus_characters": len(corpus),
        "inputs": inputs,
        "runs": runs,
        "externally_validated": False,
        "scientific_quality_assessed": False,
        "sroi_included_as_result": False,
        "human_review_required": True,
    }
    OUTPUT_RECEIPTS.write_text(
        json.dumps(receipts, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return receipts


if __name__ == "__main__":
    result = build()
    print("corpus_sha256:", result["corpus_sha256"])
    print("runs:", [(item["id"], item["status"]) for item in result["runs"]])
    print("externally_validated:", result["externally_validated"])

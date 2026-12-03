"""Reancora o manifesto do artigo aos artefatos verificados de R1353.

Não recalcula ciência nem executa scanners; exige os recibos atualizados,
verifica o PDF/corpus e preserva os hashes de artefatos anteriores.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

from pypdf import PdfReader

ARTICLE = Path(__file__).resolve().parent
MODULES = ARTICLE / "modules"
MANIFEST = ARTICLE / "article_manifest.json"
PDF = ARTICLE / "build" / "artigo_crateus.pdf"
LOG = ARTICLE / "build" / "main.log"
CORPUS = ARTICLE / "r1347_corpus.txt"
SCANNER_MCP = ARTICLE / "scanner_mcp_results.json"
SCANNER_RECEIPT = ARTICLE / "scanner_receipts.json"
MARGIN_AUDIT = ARTICLE / "margin_audit.json"
CHIRPS_AUDIT = ARTICLE / "chirps_support_audit_r1353.json"
EDITORIAL_DOSSIER = ARTICLE / "editorial_readiness_r1353.md"
SPEC = ARTICLE.parents[3] / "specs" / "SPEC-935-R1353-revisao-editorial-suporte-espacial.md"
TEST = ARTICLE.parents[3] / "tests" / "test_r1353_revisao_editorial_suporte_espacial.py"

MODULE_NAMES = (
    "00_preamulo",
    "01_introducao",
    "02_area_e_dados",
    "03_metodo",
    "04_resultados_ndvi",
    "05_resultados_chirps",
    "06_mapas",
    "07_discussao",
    "08_conclusao",
    "09_referencias",
)
FROZEN_HASHES = {
    "ml_areas_r1350_sha256": ARTICLE / "ml_areas_r1350.json",
    "literature_audit_r1350_sha256": ARTICLE / "literature_audit_r1350.json",
    "references_r1350_sha256": ARTICLE / "references_r1350.bib",
    "abnt_version_check_r1350_sha256": ARTICLE / "abnt_version_check_r1350.json",
    "lean_proof_receipt_r1351_sha256": ARTICLE / "lean_proof_receipt_r1351.json",
    "numeric_audit_r1351_sha256": ARTICLE / "numeric_audit_r1351.json",
    "sensitivity_r1351_sha256": ARTICLE / "sensitivity_r1351.json",
    "oracle_defect_receipt_r1351_sha256": ARTICLE / "oracle_defect_receipt_r1351.json",
    "cluster_percentages_r1352_sha256": ARTICLE / "cluster_percentages_r1352.json",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical_corpus() -> str:
    parts = [(ARTICLE / "main.tex").read_text(encoding="utf-8")]
    parts.extend(
        (MODULES / f"{name}.tex").read_text(encoding="utf-8")
        for name in MODULE_NAMES
    )
    return "\n".join(parts)


def build_manifest() -> dict:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for key, path in FROZEN_HASHES.items():
        if not path.is_file() or manifest.get(key) != sha256(path):
            raise ValueError(f"recibo congelado R1350–R1352 divergente: {key}")

    corpus_text = canonical_corpus()
    corpus_hash = hashlib.sha256(corpus_text.encode("utf-8")).hexdigest()
    if CORPUS.read_text(encoding="utf-8") != corpus_text:
        raise ValueError("r1347_corpus.txt não corresponde à fonte atual")

    scanner_mcp = json.loads(SCANNER_MCP.read_text(encoding="utf-8"))
    scanner_receipt = json.loads(SCANNER_RECEIPT.read_text(encoding="utf-8"))
    for scanner_name in ("scientific_reasoning_scan", "super_rigor_audit"):
        raw = scanner_mcp[scanner_name]
        if raw.get("ok") is not True:
            raise ValueError(f"scanner MCP sem resultado: {scanner_name}")
        triage = raw["result"].get("triage") or raw["result"].get(
            "scientific_rigor", {}
        ).get("triage")
        if triage is None or triage.get("input_sha256") != corpus_hash:
            raise ValueError(f"scanner MCP usa corpus antigo: {scanner_name}")
        if scanner_receipt.get(scanner_name, {}).get("input_sha256") != corpus_hash:
            raise ValueError(f"recibo de scanner usa corpus antigo: {scanner_name}")
    if scanner_mcp["super_rigor_audit"]["result"].get("external_validation") is not False:
        raise ValueError("scanner não pode afirmar validação externa")

    reader = PdfReader(str(PDF))
    pages = len(reader.pages)
    if pages != 24:
        raise ValueError(f"PDF deve permanecer em 24 páginas; observado: {pages}")
    log_text = LOG.read_text(encoding="utf-8", errors="replace")
    forbidden_log_tokens = (
        "Citation", "undefined", "Overfull", "Underfull",
        "destination with the same identifier", "duplicate ignored",
    )
    for token in forbidden_log_tokens:
        if token.lower() in log_text.lower():
            raise ValueError(f"aviso bloqueador no log LaTeX: {token}")
    for source in (ARTICLE / "main.tex", *MODULES.glob("*.tex")):
        content = source.read_text(encoding="utf-8")
        if "\\newpage" in content or "\\clearpage" in content:
            raise ValueError(f"quebra artificial de página encontrada: {source.name}")

    margin = json.loads(MARGIN_AUDIT.read_text(encoding="utf-8"))
    if margin.get("pdf_sha256") != sha256(PDF):
        raise ValueError("auditoria de margens não corresponde ao PDF final")
    if margin.get("all_inside_margins") is not True or len(margin.get("images", [])) != 6:
        raise ValueError("auditoria de margens incompleta ou reprovada")
    if not CHIRPS_AUDIT.is_file() or not EDITORIAL_DOSSIER.is_file():
        raise ValueError("artefatos R1353 obrigatórios ausentes")

    manifest.update(
        {
            "spec_id": "SPEC-935-R1353",
            "generated_at": date.today().isoformat(),
            "compilation": "latexmk -g -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex",
            "pdf": "build/artigo_crateus.pdf",
            "pdf_sha256": sha256(PDF),
            "pdf_pages": pages,
            "r1347_corpus_sha256": corpus_hash,
            "corpus_sha256": corpus_hash,
            "scanner_corpus_sha256": corpus_hash,
            "scanner_receipts_sha256": sha256(SCANNER_RECEIPT),
            "scanner_mcp_results_sha256": sha256(SCANNER_MCP),
            "margin_audit_sha256": sha256(MARGIN_AUDIT),
            "chirps_support_audit_r1353_sha256": sha256(CHIRPS_AUDIT),
            "editorial_readiness_r1353_sha256": sha256(EDITORIAL_DOSSIER),
            "externally_validated": False,
            "new_geospatial_downloads": False,
            "synthetic_rasters": False,
        }
    )
    files = dict(manifest.get("files", {}))
    candidates = [
        ARTICLE / "main.tex",
        *(MODULES / f"{name}.tex" for name in MODULE_NAMES),
        ARTICLE / "references.bib",
        ARTICLE / "build_r1350_ml.py",
        ARTICLE / "build_r1353_chirps_support_audit.py",
        ARTICLE / "build_r1353_manifest.py",
        CORPUS,
        CHIRPS_AUDIT,
        EDITORIAL_DOSSIER,
        SPEC,
        TEST,
    ]
    for path in candidates:
        try:
            relative = str(path.relative_to(ARTICLE))
        except ValueError:
            relative = str(path.relative_to(ARTICLE.parents[3]))
        files[relative] = sha256(path)
    manifest["files"] = files
    return manifest


def main() -> None:
    payload = build_manifest()
    MANIFEST.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("spec_id:", payload["spec_id"])
    print("pdf_pages:", payload["pdf_pages"])
    print("pdf_sha256:", payload["pdf_sha256"])
    print("corpus_sha256:", payload["corpus_sha256"])
    print("manifest_sha256:", sha256(MANIFEST))


if __name__ == "__main__":
    main()

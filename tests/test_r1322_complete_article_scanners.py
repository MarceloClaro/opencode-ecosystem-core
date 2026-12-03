"""Local structural acceptance; not a test of scientific merit or ethical approval."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "producao_cientifica/auditoria/artigo_v16"
OUT = BASE / "artigo_completo_r1322"
SOURCE = OUT / "ARTIGO_COMPLETO.md"


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("**", "")).strip().casefold()


def test_full_manuscript_and_support_files_exist() -> None:
    for name in (
        "ARTIGO_COMPLETO.md", "SUPLEMENTO_RASTREABILIDADE.md", "build_article.py",
        "run_scanners.py", "artigo_completo_v16.pdf", "artigo_completo_v16.docx",
        "artigo_completo_v16.tex", "MANIFESTO.json", "SCANNERS_RESULTADO.json",
        "RELATORIO_SCANNERS.md", "QA_ENTREGA.md", "GATES_RESULTADO.json",
    ):
        path = OUT / name
        assert path.is_file(), f"artefato ausente: {name}"
        assert path.stat().st_size > 0, f"artefato vazio: {name}"


def test_article_is_continuous_and_complete_not_a_roadmap() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    assert len(re.findall(r"\b[\wÀ-ÿ]+\b", text)) >= 4000
    assert text.count("\n# ") == 0  # only one H1, at the start
    for section in (
        "## Resumo", "## Abstract", "## 1 Introdução", "## 2 Fundamentação",
        "## 3 Método", "## 4 Resultados", "## 5 Discussão", "## 6 Conclusão",
        "## Declarações editoriais", "## Referências",
    ):
        assert section in text, section
    assert "M9 — Plano" not in text


def test_metric_values_and_confusion_counts_match_documented_results() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    m4 = (BASE / "M4_resultados.md").read_text(encoding="utf-8")
    metric_rows = re.findall(r"^\| [^|]+ \| 0,\d{6} \| 0,\d{6} \| 0,\d{6} \|$", m4, re.M)
    assert len(metric_rows) == 6
    for row in metric_rows:
        assert row in text, row
    for row in (
        "| OpenFace | 713 | 311 | 320 | 616 |",
        "| VGG19 | 786 | 238 | 256 | 680 |",
        "| Híbrida | 789 | 235 | 245 | 691 |",
    ):
        assert row in text, row


def test_scientific_limits_and_editorial_declarations_are_preserved() -> None:
    text = norm(SOURCE.read_text(encoding="utf-8"))
    for marker in (
        "1.960 pares", "936", "1.024", "566 registros vgg19 sem par",
        "fora da comparação", "não pronto para submissão", "[a confirmar]",
        "não demonstra superioridade estatística", "não é vazamento confirmado",
        "64", "128", "early_stopping", "validação externa",
        "não foram recalculadas em python", "importância condicional da mlp",
        "consentimento", "dispensa ética", "inteligência artificial",
    ):
        assert marker in text, marker
    assert "10.17632/nfcv6x8n7h.1" not in text  # candidate stays in supplement only


def test_citation_reference_map_is_bidirectional() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    body, references = text.split("## Referências", 1)
    supplement = (OUT / "SUPLEMENTO_RASTREABILIDADE.md").read_text(encoding="utf-8")
    # All first-author/year keys of the retained bibliography must occur in body.
    keys = (
        ("CARVALHO", "2016"), ("COLLINS", "2024"), ("GEBRU", "2021"),
        ("KAPOOR", "2023"), ("KURNIAWAN", "2024"), ("LU", "2021"),
        ("PAPANIKOLAOU", "2009"), ("PEREIRA", "2008"), ("RAPIN", "2008"),
        ("SASSE", "2025"), ("SCIKIT-LEARN", "2026"), ("SIMONYAN", "2014"),
        ("VAROQUAUX", "2018"), ("VAROQUAUX", "2022"),
    )
    for author, year in keys:
        assert re.search(rf"\b{author}\b.{{0,120}}?\b{year}\b", body, re.I | re.S), (author, year)
        assert re.search(rf"{author}[^\n]*(?:\n[^\n]+)*?{year}", references), (author, year)
    dois = re.findall(r"https://doi\.org/([^>\s]+)", references)
    assert len(dois) == 13
    assert len(dois) == len(set(dois))
    for doi in dois:
        assert doi in supplement, f"fonte sem trilha no suplemento: {doi}"


def test_exports_are_readable_and_conserve_tables_numbers_and_sections() -> None:
    reader = PdfReader(OUT / "artigo_completo_v16.pdf")
    pdf_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    doc = Document(OUT / "artigo_completo_v16.docx")
    docx_text = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])
    assert len(reader.pages) >= 8
    assert len(doc.tables) == 5
    captions = [p for p in doc.paragraphs if re.match(r"Tabela [1-5] —", p.text)]
    assert len(captions) == 5
    assert all(p.paragraph_format.keep_with_next for p in captions), "legenda de tabela pode ficar órfã"
    assert len(pdf_text) > 18000 and len(docx_text) > 18000
    for token in ("não pronto para submissão", "1.960", "566", "0,755102", "0,822146", "Referências", "inteligência artificial"):
        assert norm(token) in norm(pdf_text), token
        assert norm(token) in norm(docx_text), token
    assert "Acurácia=(TP+TN)/(TP+TN+FP+FN)" in docx_text
    assert "F₁=2(Precisão · Sensibilidade)/(Precisão + Sensibilidade)." in docx_text


def test_scanner_receipt_binds_actual_retained_input_and_distinguishes_scopes() -> None:
    receipt = json.loads((OUT / "SCANNERS_RESULTADO.json").read_text(encoding="utf-8"))
    assert receipt["spec_id"] == "SPEC-935-R1322"
    assert receipt["input"]["sha256"] == hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    measurement = receipt["diagnostic"]["measurement"]
    assert measurement["corpus_mode"] == "retained"
    assert measurement["input_sha256"] == measurement["measured_corpus_sha256"] == receipt["input"]["sha256"]
    assert receipt["diagnostic"]["domain"] == "machine_learning"
    for component in ("noological", "teleological", "evolutionary", "potentiality", "social_impact"):
        result = receipt["diagnostic"][component]
        assert "error" not in result, (component, result)
        assert "skipped" not in result, (component, result)
    assert receipt["scientific_reasoning"]["status"] == "executed"
    assert receipt["claim_strength"]["status"] == "executed"
    assert receipt["external_validation"] is False
    report = norm((OUT / "RELATORIO_SCANNERS.md").read_text(encoding="utf-8"))
    for token in ("heurístic", "potencialidade", "ecossistema", "social", "não pronto para submissão", "revisão humana"):
        assert token in report


def test_manifest_and_previous_artifacts_remain_consistent() -> None:
    manifest = json.loads((OUT / "MANIFESTO.json").read_text(encoding="utf-8"))
    assert manifest["spec_id"] == "SPEC-935-R1322"
    assert manifest["status"] == "draft_not_submission_ready"
    assert manifest["checks"]["submission_readiness"] is False
    for filename, metadata in manifest["files"].items():
        assert hashlib.sha256((OUT / filename).read_bytes()).hexdigest() == metadata["sha256"], filename
    assert len(manifest["protected_files"]) == 18
    for relative, expected in manifest["protected_files"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == expected, relative

"""Acceptance tests for the local PDF/DOCX export of the v16 draft article."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[1]
ARTICLE_DIR = ROOT / "producao_cientifica/auditoria/artigo_v16"
SOURCE = ARTICLE_DIR / "MANUSCRITO_rascunho.md"
EXPORT_DIR = ARTICLE_DIR / "exports"
PDF = EXPORT_DIR / "artigo_v16_rascunho.pdf"
DOCX = EXPORT_DIR / "artigo_v16_rascunho.docx"
TEX = EXPORT_DIR / "artigo_v16_rascunho.tex"
MANIFEST = EXPORT_DIR / "MANIFESTO_EXPORTACAO.json"


def _normalized(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def _pdf_text() -> tuple[str, PdfReader]:
    reader = PdfReader(str(PDF))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    return text, reader


def _docx_text() -> tuple[str, Document]:
    document = Document(DOCX)
    chunks = [paragraph.text for paragraph in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            chunks.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(chunks), document


def test_exports_and_reproducible_sources_exist() -> None:
    for path in (PDF, DOCX, TEX, MANIFEST, EXPORT_DIR / "build_exports.py"):
        assert path.is_file(), f"artefato ausente: {path}"
        assert path.stat().st_size > 0, f"artefato vazio: {path}"


def test_manifest_binds_exports_to_the_unchanged_markdown_source() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert manifest["spec_id"] == "SPEC-935-R1318"
    assert manifest["status"] == "draft_not_submission_ready"
    assert manifest["source"]["sha256"] == source_hash
    assert manifest["source"]["path"].endswith("MANUSCRITO_rascunho.md")
    assert manifest["outputs"]["pdf"]["sha256"] == hashlib.sha256(PDF.read_bytes()).hexdigest()
    assert manifest["outputs"]["docx"]["sha256"] == hashlib.sha256(DOCX.read_bytes()).hexdigest()
    assert manifest["outputs"]["tex"]["sha256"] == hashlib.sha256(TEX.read_bytes()).hexdigest()
    assert manifest["checks"]["latex_compile"] is True
    assert manifest["checks"]["docx_openxml"] is True
    assert manifest["checks"]["source_unchanged"] is True


def test_pdf_and_docx_are_structurally_readable_and_a4() -> None:
    pdf_text, reader = _pdf_text()
    docx_text, document = _docx_text()
    assert len(reader.pages) > 1
    assert len(pdf_text.strip()) > 5000
    assert len(docx_text.strip()) > 5000
    assert len(document.tables) == 2

    page = reader.pages[0]
    assert abs(float(page.mediabox.width) - 595.28) < 2
    assert abs(float(page.mediabox.height) - 841.89) < 2
    section = document.sections[0]
    assert abs(section.page_width.inches - 8.2677) < 0.05
    assert abs(section.page_height.inches - 11.6929) < 0.05


def test_exports_preserve_all_article_sections_claim_limits_and_references() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    pdf_text, _ = _pdf_text()
    docx_text, _ = _docx_text()
    pdf_norm = _normalized(pdf_text)
    docx_norm = _normalized(docx_text)

    required = [
        "Representações OpenFace e VGG19 em uma comparação exploratória",
        "Versão provisória para confirmação humana",
        "não pronto para submissão",
        "resumo",
        "abstract",
        "1 introdução",
        "2 método",
        "3 resultados",
        "4 discussão",
        "5 conclusão",
        "referências citadas no rascunho",
        "declarações editoriais",
        "1.960",
        "566",
        "0,678061",
        "0,747959",
        "0,755102",
        "10.22456/2175-2745.60234",
        "10.1136/bmj-2023-078378",
        "[a confirmar]",
        "não estabelecem superioridade estatística",
        "não como diagnóstico",
    ]
    # Every marker must occur in the source and both renderings.
    for marker in required:
        normalized_marker = _normalized(marker)
        assert normalized_marker in _normalized(source), f"marcador ausente da fonte: {marker}"
        assert normalized_marker in pdf_norm, f"marcador ausente do PDF: {marker}"
        assert normalized_marker in docx_norm, f"marcador ausente do DOCX: {marker}"

    dois = re.findall(r"https://doi\.org/[A-Za-z0-9./-]+", source)
    assert len(dois) == 12
    pdf_compact = re.sub(r"\s+", "", pdf_text).casefold()
    for doi in dois:
        doi_norm = _normalized(doi)
        assert re.sub(r"\s+", "", doi).casefold() in pdf_compact, f"DOI ausente do PDF: {doi}"
        assert doi_norm in docx_norm, f"DOI ausente do DOCX: {doi}"

    assert "Acurácia=(TP+TN)/(TP+TN+FP+FN)" in docx_text
    assert "F₁=2(Precisão · Sensibilidade)/(Precisão + Sensibilidade)." in docx_text

    assert "M8_proveniencia_dataset_etica" not in pdf_text
    assert "M8_proveniencia_dataset_etica" not in docx_text

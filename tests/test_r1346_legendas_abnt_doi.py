"""R1346: legendas ABNT e DOI ativo/auditável no artigo de Crateús-CE."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTICLE = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus" / "article"
MODULES = ARTICLE / "modules"
PDF = ARTICLE / "build" / "artigo_crateus.pdf"
MANIFEST = ARTICLE / "article_manifest.json"
AUDIT = ARTICLE / "reference_audit.json"
ACADEMIC_KEYS = ("funk2015", "tucker1979", "huete2002", "fayech2020", "soares2024")


def _read(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return path.read_text(encoding="utf-8")


def _module(name: str) -> str:
    return _read(MODULES / f"{name}.tex")


def _blocks(text: str, kind: str) -> list[str]:
    return re.findall(
        rf"\\begin{{{kind}}}(.*?)\\end{{{kind}}}", text, flags=re.DOTALL
    )


def test_caption_delimiter_is_abnt_in_compiled_pdf() -> None:
    from pypdf import PdfReader

    reader = PdfReader(str(PDF))
    text = "\n".join((page.extract_text() or "") for page in reader.pages)
    assert re.search(r"Figura\s+\d+\s*[–—-]", text), "separador ABNT de figura ausente"
    assert re.search(r"Tabela\s+\d+\s*[–—-]", text), "separador ABNT de tabela ausente"
    assert not re.search(r"(?:Figura|Tabela)\s+\d+\s*:", text), "dois-pontos em legenda"


def test_figure_sources_are_below_caption() -> None:
    blocks = _blocks(_module("06_mapas"), "figure")
    assert len(blocks) == 6, len(blocks)
    for index, block in enumerate(blocks, start=1):
        captions = re.findall(r"\\caption\{(.*?)\}", block, flags=re.DOTALL)
        assert len(captions) == 1, (index, "caption")
        assert "Fonte:" not in captions[0], (index, "fonte dentro da legenda")
        assert re.search(r"\\footnotesize\s+Fonte:", block), (index, "fonte ausente")
        caption_at = block.find("\\caption")
        source_at = block.find("Fonte:")
        assert caption_at >= 0 and source_at > caption_at, (index, "ordem legenda-fonte")


def test_table_sources_are_below_caption() -> None:
    blocks = _blocks(_module("04_resultados_ndvi"), "table")
    assert len(blocks) == 2, len(blocks)
    for index, block in enumerate(blocks, start=1):
        captions = re.findall(r"\\caption\{(.*?)\}", block, flags=re.DOTALL)
        assert len(captions) == 1, (index, "caption")
        assert "Fonte:" not in captions[0], (index, "fonte dentro da legenda")
        assert re.search(r"\\footnotesize\s+Fonte:", block), (index, "fonte ausente")


def test_no_certified_ibge_norm_claim() -> None:
    manuscript = "\n".join(
        _module(name)
        for name in (
            "02_area_e_dados",
            "03_metodo",
            "06_mapas",
            "07_discussao",
            "08_conclusao",
            "09_referencias",
        )
    )
    lower = manuscript.lower()
    assert "não são norma certificada do ibge" in lower
    for token in (
        "conforme norma ibge",
        "norma ibge certificada",
        "certificado pelo ibge",
        "conformidade ibge atestada",
    ):
        assert token not in lower, token


def test_all_academic_dois_revalidated_active() -> None:
    audit = json.loads(_read(AUDIT))
    assert audit["source"] == "Crossref REST API"
    assert audit["retrieved_at"] == "2026-11-28"
    revalidated = audit.get("revalidated_at")
    assert revalidated == "2026-11-28", revalidated
    entries = {item["doi"]: item for item in audit["verified_dois"]}
    assert len(entries) >= 5
    for doi in entries:
        assert entries[doi].get("http_status") == 200, (doi, entries[doi].get("http_status"))
        assert entries[doi].get("doi_active") is True, doi
        assert entries[doi].get("type") == "journal-article", doi
    bib = _read(ARTICLE / "references.bib")
    for doi in re.findall(r"doi\s*=\s*\{([^}]+)\}", bib):
        assert doi in entries, doi


def test_academic_citations_used_in_body() -> None:
    body = "\n".join(
        _module(name)
        for name in (
            "01_introducao",
            "02_area_e_dados",
            "03_metodo",
            "04_resultados_ndvi",
            "05_resultados_chirps",
            "06_mapas",
            "07_discussao",
            "08_conclusao",
        )
    )
    keys = set()
    for match in re.finditer(r"\\cite(?:online)?\{([^}]+)\}", body):
        keys.update(part.strip() for part in match.group(1).split(",") if part.strip())
    for key in ACADEMIC_KEYS:
        assert key in keys, key


def test_pdf_and_manifest_remain_consistent() -> None:
    raw = PDF.read_bytes()
    assert raw.startswith(b"%PDF") and len(raw) > 20000
    pages = len(re.findall(rb"/Type\s*/Page(?![s])", raw))
    manifest = json.loads(_read(MANIFEST))
    assert manifest["pdf_pages"] == pages
    assert manifest["pdf_sha256"] == hashlib.sha256(raw).hexdigest()
    assert manifest["externally_validated"] is False

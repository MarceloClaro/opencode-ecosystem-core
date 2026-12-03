"""R1345: artigo geográfico modular a partir dos dados reais de Crateús-CE."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
ARTICLE = DATA / "article"
MODULES = ARTICLE / "modules"
BUILD = ARTICLE / "build"
SPEC_ID = "SPEC-935-R1345"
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


def _read(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return path.read_text(encoding="utf-8")


def _manuscript() -> str:
    parts = [_read(ARTICLE / "main.tex")]
    parts.extend(_read(MODULES / f"{name}.tex") for name in MODULE_NAMES)
    return "\n".join(parts)


def _sha(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _br(number: float, digits: int = 3) -> str:
    return f"{number:.{digits}f}".replace(".", ",")


def test_spec_is_loadable_and_declares_anti_overclaim():
    from sdd.spec_engine import spec_registry

    spec = spec_registry.get(SPEC_ID)
    assert spec is not None
    assert spec.to_dict()["spec_id"] == SPEC_ID
    text = _read(ROOT / "specs" / f"{SPEC_ID}-artigo-geografico-crateus.md")
    assert "não estabelece causalidade" in text
    assert "externally_validated` deve permanecer `false" in text
    assert "Nenhum novo download" in text


def test_main_includes_every_topic_module():
    main = _read(ARTICLE / "main.tex")
    assert "\\documentclass" in main and "abntex2" in main
    for name in MODULE_NAMES:
        target = f"\\input{{modules/{name}.tex}}"
        assert target in main, target


def test_every_module_has_substantive_content():
    for name in MODULE_NAMES:
        path = MODULES / f"{name}.tex"
        assert path.is_file(), name
        text = _read(path)
        assert len(text.encode("utf-8")) >= 800, name
        assert "\\section" in text or "\\subsection" in text, name


def test_article_numbers_match_r1342_evidence():
    summary = json.loads(_read(DATA / "analysis_summary.json"))
    manifest = json.loads(_read(DATA / "maps" / "maps_manifest.json"))
    text = _manuscript()
    assert summary["rainfall_p20_mm"] == 545.392853
    assert _br(summary["rainfall_p20_mm"], 2) in text
    assert summary["period"]["baseline_start"] == 1991
    assert summary["period"]["baseline_end"] == 2020
    assert summary["period"]["quantile"] == 0.2
    assert "1991--2020" in text
    assert str(summary["valid_modis_dates"]) in text
    assert summary["dry_years"] == [2010, 2012, 2013]
    assert "2010, 2012 e 2013" in text
    assert summary["recovery_counts"] == {"observed": 2, "not_observed": 1, "unknown": 0}
    assert "recuperação observada em 2" in text
    assert _br(summary["mean_annual_ndvi"], 5) in text
    assert _br(summary["first_year_ndvi"], 4) in text
    assert _br(summary["last_year_ndvi"], 4) in text
    assert manifest["manifest_sha256"] in text


def test_annual_table_reproduces_real_csv():
    with (DATA / "ndvi_annual.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 20
    text = _read(MODULES / "04_resultados_ndvi.tex")
    for row in rows:
        year = row["year"]
        assert year in text, year
        assert _br(float(row["rainfall_mm"])) in text, (year, "rainfall")
        assert _br(float(row["ndvi_max"])) in text, (year, "ndvi")
    assert "\\begin{table}" in text and "\\end{table}" in text


def test_map_module_references_six_real_maps():
    manifest = json.loads(_read(DATA / "maps" / "maps_manifest.json"))
    text = _read(MODULES / "06_mapas.tex")
    assert len(manifest["slots"]) == 6
    for slug in manifest["slots"]:
        assert slug in text, slug
        name = f"ndvi_{slug}.png"
        assert (DATA / "maps" / name).is_file(), name
        assert _sha(DATA / "maps" / name) == manifest["outputs"][name]
    assert "máximo por pixel" in text
    assert "mediana" in text
    assert "SIRGAS2000/WGS84" in text
    assert "limiares adotados" in text


def test_attribution_is_exact_in_manuscript():
    text = _manuscript()
    for token in ("Ujaval Gandhi", "Spatial Thoughts", "CC BY 4.0", "Obra derivada, sem endosso."):
        assert token in text, token


def test_manuscript_avoid_external_validation_language():
    text = _manuscript().lower()
    forbidden = (
        "qualis",
        "nota 10",
        "aceite",
        "validado externamente",
        "validação externa",
        "causa comprovada",
        "comprovadamente",
        "conformidade certificada",
    )
    for token in forbidden:
        assert token not in text, token
    for line in _manuscript().splitlines():
        if "causalidade" in line.lower():
            assert "não" in line.lower() or "sem" in line.lower(), line
    manifest = json.loads(_read(ARTICLE / "article_manifest.json"))
    assert manifest["externally_validated"] is False


def test_citations_resolve_and_reference_audit_exists():
    text = _manuscript()
    keys = set()
    for match in re.finditer(r"\\cite(?:online)?\{([^}]+)\}", text):
        keys.update(part.strip() for part in match.group(1).split(",") if part.strip())
    assert len(keys) >= 5
    bib = _read(ARTICLE / "references.bib")
    bib_keys = set(re.findall(r"@[A-Za-z]+\{([^,]+),", bib))
    assert keys <= bib_keys, sorted(keys - bib_keys)
    audit = json.loads(_read(ARTICLE / "reference_audit.json"))
    verified = {item["doi"] for item in audit["verified_dois"]}
    assert len(verified) >= 5
    for doi in re.findall(r"doi\s*=\s*\{([^}]+)\}", bib):
        assert doi in verified, doi
    assert audit["source"] == "Crossref REST API"
    assert audit["retrieved_at"] == "2026-11-28"


def test_pdf_is_compiled_and_free_of_undefined_marks():
    pdf = BUILD / "artigo_crateus.pdf"
    assert pdf.is_file()
    raw = pdf.read_bytes()
    assert raw.startswith(b"%PDF") and len(raw) > 20000
    pages = len(re.findall(rb"/Type\s*/Page(?![s])", raw))
    assert pages >= 4, pages
    log = _read(BUILD / "main.log")
    assert "Citation" not in log or "undefined" not in log
    assert "Reference" not in log or "undefined" not in log
    assert "undefined references" not in log.lower()
    manifest = json.loads(_read(ARTICLE / "article_manifest.json"))
    assert manifest["pdf_sha256"] == _sha(pdf)
    assert manifest["pdf_pages"] == pages
    for name in MODULE_NAMES:
        relative = f"modules/{name}.tex"
        assert manifest["files"][relative] == _sha(ARTICLE / relative)

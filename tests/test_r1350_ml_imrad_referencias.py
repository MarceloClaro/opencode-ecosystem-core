"""R1350: IMRAD, agrupamento NDVI e 24 referências auditáveis em Crateús-CE."""
from __future__ import annotations

import gzip
import hashlib
import json
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "projects" / "agentic-geospatial-adaptation" / "ndvi-crateus"
ARTICLE = DATA / "article"
MODIS = DATA / "modis"
MODULES = ARTICLE / "modules"
BUILD = ARTICLE / "build"
PDF = BUILD / "artigo_crateus.pdf"
LOG = BUILD / "main.log"
MANIFEST = ARTICLE / "article_manifest.json"
ML_RECEIPT = ARTICLE / "ml_areas_r1350.json"
LITERATURE = ARTICLE / "literature_audit_r1350.json"
REFS_R1350 = ARTICLE / "references_r1350.bib"
REFS = ARTICLE / "references.bib"
REF_AUDIT = ARTICLE / "reference_audit.json"
ABNT_CHECK = ARTICLE / "abnt_version_check_r1350.json"
MARGIN_AUDIT = ARTICLE / "margin_audit.json"
SPEC_ID = "SPEC-935-R1350"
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
YEARS = (2010, 2011, 2012, 2013, 2014)


def _read(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return path.read_text(encoding="utf-8")


def _json(path: Path) -> dict:
    return json.loads(_read(path))


def _sha(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _manuscript() -> str:
    parts = [_read(ARTICLE / "main.tex")]
    parts.extend(_read(MODULES / f"{name}.tex") for name in MODULE_NAMES)
    return "\n".join(parts)


def _body() -> str:
    return "\n".join(_read(MODULES / f"{name}.tex") for name in MODULE_NAMES[1:9])


def _keys(text: str) -> set[str]:
    keys: set[str] = set()
    for match in re.finditer(r"\\cite(?:online)?\{([^}]+)\}", text):
        keys.update(part.strip() for part in match.group(1).split(",") if part.strip())
    return keys


def _real_annual_medians() -> dict[int, np.ndarray]:
    """Recomputação independente, a partir dos gzip reais, das medianas anuais."""
    pairs: dict[str, dict[str, Path]] = {}
    for path in sorted(MODIS.glob("A*.json.gz")):
        name = path.name
        date = name.split("_")[0]
        if name.endswith("_NDVI.json.gz"):
            pairs.setdefault(date, {})["ndvi"] = path
        elif name.endswith("_pixel_reliability.json.gz"):
            pairs.setdefault(date, {})["reliability"] = path
    annual: dict[int, list[np.ndarray]] = {}
    for date, pair in sorted(pairs.items()):
        year = int(date[1:5])
        if year not in YEARS or set(pair) != {"ndvi", "reliability"}:
            continue
        with gzip.open(pair["ndvi"], "rt", encoding="utf-8") as handle:
            ndvi = json.load(handle)
        with gzip.open(pair["reliability"], "rt", encoding="utf-8") as handle:
            reliability = json.load(handle)
        raw = np.asarray(ndvi["subset"][0]["data"], dtype=np.int16)
        rel = np.asarray(reliability["subset"][0]["data"], dtype=np.int8)
        valid = np.isin(rel, [0, 1]) & (raw != -3000)
        values = np.where(valid, raw.astype(np.float64) * float(ndvi["scale"]), np.nan)
        annual.setdefault(year, []).append(values)
    return {year: np.nanmedian(np.stack(frames), axis=0) for year, frames in annual.items()}


def test_spec_is_loadable_and_declares_scope() -> None:
    from sdd.spec_engine import spec_registry

    spec = spec_registry.get(SPEC_ID)
    assert spec is not None
    assert spec.to_dict()["spec_id"] == SPEC_ID
    text = _read(ROOT / "specs" / f"{SPEC_ID}-ml-imrad-referencias.md")
    assert "`externally_validated` permanece `false`" in text
    assert "Nenhum novo download" in text
    assert "nenhuma alegação causal" in text
    assert "Não é mapeamento pedológico" in text or "não é mapeamento pedológico" in text
    assert "24" in text


def test_ml_receipt_exists_and_is_self_describing() -> None:
    receipt = _json(ML_RECEIPT)
    for key in (
        "schema_version",
        "created_at",
        "source",
        "samples",
        "parameters",
        "classes",
        "centroids",
        "boundaries",
        "areas_km2",
        "transitions",
        "fit",
        "hashes",
        "limitations",
    ):
        assert key in receipt, key
    assert receipt["source"]["dataset"] == "MODIS MOD13Q1"
    assert receipt["source"]["scale"] == 0.0001
    assert receipt["source"]["cellsize_m"] == 231.656358264
    assert receipt["externally_validated"] is False
    assert receipt["causal_claim"] is False


def test_ml_parameters_are_reproducible() -> None:
    receipt = _json(ML_RECEIPT)
    params = receipt["parameters"]
    assert params["algorithm"] == "KMeans"
    assert params["n_clusters"] == 5
    assert params["random_state"] == 42
    assert params["n_init"] == 10
    assert params["aggregation"] == "temporal_median_per_pixel"
    assert params["reliability_values"] == [0, 1]
    assert params["fill_value"] == -3000
    assert params["years"] == list(YEARS)
    assert receipt["samples"]["valid_dates"] == 115
    assert receipt["samples"]["files"] == 230
    assert receipt["fit"]["silhouette_sample"] > 0
    assert len(receipt["centroids"]) == 5
    assert len(receipt["boundaries"]) == 6
    assert all(a < b for a, b in zip(receipt["centroids"], receipt["centroids"][1:]))


def test_ml_areas_recompute_from_real_rasters() -> None:
    receipt = _json(ML_RECEIPT)
    medians = _real_annual_medians()
    assert set(medians) == set(YEARS)
    boundaries = np.asarray(receipt["boundaries"], dtype=float)
    cell_area = 231.656358264**2 / 1e6
    for year in YEARS:
        frame = medians[year]
        labels = np.digitize(frame, boundaries) - 1
        counts = np.bincount(labels[np.isfinite(frame)], minlength=5)
        recomputed = np.round(counts * cell_area, 3)
        recorded = np.asarray(receipt["areas_km2"][str(year)], dtype=float)
        assert recomputed.shape == recorded.shape, year
        assert np.allclose(recomputed, recorded, atol=1.0), (year, recomputed, recorded)


def test_vegetation_quality_levels_and_soil_proxy_disclaimer() -> None:
    receipt = _json(ML_RECEIPT)
    classes = receipt["classes"]
    assert len(classes) == 5
    assert "Muito baixo" in classes[0]
    assert "proxy" in classes[0].lower()
    assert "solo" in classes[0].lower()
    assert any("Muito alto" in item for item in classes)
    text = _manuscript().lower()
    assert "níveis de qualidade" in text
    assert "não é mapeamento pedológico" in text
    assert "agrupamento não supervisionado" in text


def test_dry_year_transitions_are_quantified_observationally() -> None:
    receipt = _json(ML_RECEIPT)
    transitions = receipt["transitions"]
    for pair in ("2010_2011", "2012_2013", "2013_2014"):
        assert pair in transitions, pair
        entry = transitions[pair]
        assert np.isfinite(entry["delta_km2"]).all()
        assert np.isfinite(entry["delta_pp"]).all()
        assert entry["interpretation"] == "mudanca_observada"
    text = _manuscript().lower()
    assert "mudança observada" in text
    assert "não estabelece causalidade" in text
    for token in ("prova causal", "causa comprovada", "recuperação comprovada"):
        assert token not in text, token


def test_24_active_dois_and_legal_oa() -> None:
    audit = _json(LITERATURE)
    assert audit["source"] == "Crossref REST API"
    assert audit["retrieved_at"] == "2026-11-28"
    assert audit["externally_validated"] is False
    entries = audit["dois"]
    assert len(entries) >= 24
    DOIs = [item["doi"] for item in entries]
    assert len(set(DOIs)) == len(DOIs)
    for item in entries:
        assert re.match(r"^10\.\d{4,9}/\S+$", item["doi"]), item["doi"]
        assert item["http_status"] == 200, item["doi"]
        assert item["active"] is True, item["doi"]
        assert item["title"] and item["authors"] and item["year"], item["doi"]
        assert item["journal"] and item["type"] == "journal-article", item["doi"]
        assert item["relevance_note"], item["doi"]
        if item["oa_status"] == "download realizado":
            assert item["oa_license"] in ("cc-by", "cc-by-sa", "cc0"), item
            assert re.fullmatch(r"[0-9a-f]{64}", item["oa_sha256"] or ""), item
            assert Path(item["oa_folder"]).is_dir(), item
    assert audit["summary"]["active"] >= 24
    assert audit["summary"]["oa_downloads"] >= 12


def test_bibtex_and_reference_audit_cover_24() -> None:
    bib = _read(REFS)
    bib_keys = set(re.findall(r"@[A-Za-z]+\{([^,]+),", bib))
    assert len(bib_keys) >= 24
    bib_dois = re.findall(r"doi\s*=\s*\{([^}]+)\}", bib)
    assert len(bib_dois) >= 24
    assert Path(REFS_R1350).is_file()
    audit = _json(REF_AUDIT)
    entries = {item["doi"]: item for item in audit["verified_dois"]}
    for doi in bib_dois:
        assert doi in entries, doi
        assert entries[doi]["http_status"] == 200, doi
        assert entries[doi]["doi_active"] is True, doi
    assert len(entries) >= 24
    for legacy in ("funk2015chirps", "tucker1979ndvi", "huete2002modisvi", "fayech2020semiarid", "soares2024chirpsne"):
        assert legacy in bib_keys, legacy


def test_all_bib_keys_are_cited_in_body() -> None:
    bib_keys = set(re.findall(r"@[A-Za-z]+\{([^,]+),", _read(REFS)))
    cited = _keys(_body())
    assert bib_keys <= cited, sorted(bib_keys - cited)
    assert len(cited) >= 24


def test_imrad_section_structure_is_explicit() -> None:
    text = _manuscript()
    for heading in (
        r"\section{Introdução}",
        r"\section{Materiais e métodos}",
        r"\section{Resultados",
        r"\section{Discussão}",
        r"\section{Conclusão}",
    ):
        assert re.search(re.escape(heading), text), heading
    assert "IMRAD" in text


def test_abnt_version_claim_is_recorded_as_inconclusive() -> None:
    check = _json(ABNT_CHECK)
    assert check["claim_status"] == "inconclusive"
    assert check["nbr_14724_2026_certified"] is False
    assert check["externally_validated"] is False
    assert len(check["evidence"]) >= 3
    assert any("402" in item for item in check["evidence"])
    assert any("LINK EXPIRED" in item for item in check["evidence"])
    text = _manuscript().lower()
    assert "abnt 2026" not in text or "não" in text


def test_pdf_log_and_margin_audit_remain_clean() -> None:
    raw = PDF.read_bytes()
    assert raw.startswith(b"%PDF") and len(raw) > 20000
    log = _read(LOG).lower()
    for token in ("citation", "undefined", "overfull", "underfull"):
        assert token not in log, token
    audit = _json(MARGIN_AUDIT)
    assert audit["pdf_sha256"] == _sha(PDF)
    assert len(audit["images"]) == 6
    assert audit["all_inside_margins"] is True
    assert audit["overfull_boxes"] == 0
    assert audit["underfull_boxes"] == 0


def test_manifest_records_r1350_artifacts() -> None:
    manifest = _json(MANIFEST)
    for key, path in (
        ("ml_areas_r1350_sha256", ML_RECEIPT),
        ("literature_audit_r1350_sha256", LITERATURE),
        ("references_r1350_sha256", REFS_R1350),
        ("abnt_version_check_r1350_sha256", ABNT_CHECK),
    ):
        assert key in manifest, key
        assert manifest[key] == _sha(path), key
    assert manifest["externally_validated"] is False
    assert manifest["imrad_revision"] is True

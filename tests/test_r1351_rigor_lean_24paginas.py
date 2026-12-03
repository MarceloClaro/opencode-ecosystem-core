"""R1351: rigor ampliado, provas Lean 4 e PDF de exatamente 24 páginas."""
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
MODULES = ARTICLE / "modules"
BUILD = ARTICLE / "build"
PDF = BUILD / "artigo_crateus.pdf"
LOG = BUILD / "main.log"
MODIS = DATA / "modis"
MANIFEST = ARTICLE / "article_manifest.json"
CORPUS = ARTICLE / "r1347_corpus.txt"
SCANNER_RECEIPT = ARTICLE / "scanner_receipts.json"
MCP_RESULTS = ARTICLE / "scanner_mcp_results.json"
MARGIN_AUDIT = ARTICLE / "margin_audit.json"
LEAN_SOURCE = ARTICLE / "lean" / "crateus_r1351.lean"
LEAN_RECEIPT = ARTICLE / "lean_proof_receipt_r1351.json"
NUMERIC_AUDIT = ARTICLE / "numeric_audit_r1351.json"
SENSITIVITY = ARTICLE / "sensitivity_r1351.json"
ML_RECEIPT = ARTICLE / "ml_areas_r1350.json"
SPEC_ID = "SPEC-935-R1351"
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
PAIRS = ("2010_2011", "2012_2013", "2013_2014")


def _read(path: Path) -> str:
    assert path.is_file(), f"artefato ausente: {path}"
    return path.read_text(encoding="utf-8")


def _json(path: Path) -> dict:
    return json.loads(_read(path))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _corpus() -> str:
    parts = [_read(ARTICLE / "main.tex")]
    parts.extend(_read(MODULES / f"{name}.tex") for name in MODULE_NAMES)
    return "\n".join(parts)


def _real_annual_medians() -> dict[int, np.ndarray]:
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
    text = _read(ROOT / "specs" / f"{SPEC_ID}-rigor-lean-24paginas.md")
    assert "`externally_validated` permanece `false`" in text
    assert "Nenhum download geoespacial novo" in text
    assert "Qualis, nota, aceite, endosso, causalidade" in text
    assert "24 páginas" in text
    assert "machine_checked" in text


def test_lean_sources_exist_and_are_self_contained() -> None:
    source = _read(LEAN_SOURCE)
    assert "import Mathlib.Tactic" in source
    for forbidden in ("sorry", "admit", "axiom", "by_contra!"):
        assert forbidden not in source, forbidden
    names = re.findall(r"(?:theorem|example)\s+(crateus_[A-Za-z0-9_]+)", source)
    assert len(names) >= 8, names
    assert len(set(names)) == len(names)
    for token in (
        "cell_area",
        "boundary",
        "sum_areas",
        "delta",
        "percentage_points",
    ):
        assert any(token in name for name in names), token
    assert "norm_num" in source


def test_lean_receipt_is_machine_checked() -> None:
    receipt = _json(LEAN_RECEIPT)
    for key in (
        "schema_version",
        "created_at",
        "machine_checked",
        "compiler",
        "version",
        "command",
        "exit_code",
        "source_sha256",
        "log_sha256",
        "proof_count",
        "log_excerpt",
        "externally_validated",
    ):
        assert key in receipt, key
    assert receipt["machine_checked"] is True
    assert receipt["exit_code"] == 0
    assert receipt["proof_count"] >= 8
    assert receipt["source_sha256"] == _sha(LEAN_SOURCE)
    assert re.fullmatch(r"[0-9a-f]{64}", receipt["log_sha256"])
    assert "lean" in receipt["compiler"].lower()
    assert receipt["externally_validated"] is False
    log = receipt["log_excerpt"].lower()
    for token in ("error", "unsolved goals", "unknown tactic", "declaration uses 'sorry'"):
        assert token not in log, token


def test_lean_claims_match_numeric_audit() -> None:
    audit = _json(NUMERIC_AUDIT)
    receipt = _json(LEAN_RECEIPT)
    for key in (
        "schema_version",
        "created_at",
        "source_receipt_sha256",
        "cell_area_km2_exact",
        "cell_area_km2_rounded",
        "boundaries_exact",
        "boundaries_rounded",
        "areas_by_year_km2",
        "area_sums_by_year_km2",
        "deltas_km2",
        "deltas_pp",
        "pixel_count",
        "lean_claim_ids",
    ):
        assert key in audit, key
    assert audit["source_receipt_sha256"] == _sha(ML_RECEIPT)
    assert audit["pixel_count"] == 161 * 161
    assert audit["cell_area_km2_rounded"] == 0.053664668
    assert len(audit["boundaries_exact"]) == 6
    assert len(audit["boundaries_rounded"]) == 6
    assert set(audit["areas_by_year_km2"]) == {str(y) for y in YEARS}
    assert set(audit["area_sums_by_year_km2"]) == {str(y) for y in YEARS}
    assert set(audit["deltas_km2"]) == set(PAIRS)
    assert set(audit["deltas_pp"]) == set(PAIRS)
    source = _read(LEAN_SOURCE)
    for claim in audit["lean_claim_ids"]:
        assert claim in source, claim
    assert receipt["proof_count"] >= len(audit["lean_claim_ids"])


def test_numeric_audit_recomputes_from_real_rasters() -> None:
    audit = _json(NUMERIC_AUDIT)
    medians = _real_annual_medians()
    boundaries = np.asarray(audit["boundaries_exact"], dtype=float)
    cell_area = 231.656358264**2 / 1e6
    for year in YEARS:
        frame = medians[year]
        labels = np.digitize(frame, boundaries) - 1
        counts = np.bincount(labels[np.isfinite(frame)], minlength=5)
        recomputed = np.round(counts * cell_area, 3).tolist()
        recorded = audit["areas_by_year_km2"][str(year)]
        assert np.allclose(recomputed, recorded, atol=1.0), (year, recomputed, recorded)
        assert abs(sum(recorded) - audit["area_sums_by_year_km2"][str(year)]) < 1e-9
    for pair in PAIRS:
        a, b = (int(part) for part in pair.split("_"))
        recorded = np.asarray(audit["deltas_km2"][pair], dtype=float)
        expected = np.asarray(audit["areas_by_year_km2"][str(b)], dtype=float) - np.asarray(
            audit["areas_by_year_km2"][str(a)], dtype=float
        )
        assert np.allclose(recorded, expected, atol=1e-9), pair
        pp = np.asarray(audit["deltas_pp"][pair], dtype=float)
        valid = audit["area_sums_by_year_km2"][str(a)]
        assert np.allclose(pp, recorded / valid * 100.0, atol=1e-6), pair


def test_pixel_transition_matrix_is_recomputed() -> None:
    audit = _json(NUMERIC_AUDIT)
    assert "transition_matrices" in audit
    matrices = audit["transition_matrices"]
    assert set(matrices) == set(PAIRS)
    medians = _real_annual_medians()
    boundaries = np.asarray(audit["boundaries_exact"], dtype=float)
    cell_area = 231.656358264**2 / 1e6
    for pair in PAIRS:
        a, b = (int(part) for part in pair.split("_"))
        labels_a = np.digitize(medians[a], boundaries) - 1
        labels_b = np.digitize(medians[b], boundaries) - 1
        valid = np.isfinite(medians[a]) & np.isfinite(medians[b])
        matrix = np.zeros((5, 5), dtype=float)
        for i in range(5):
            for j in range(5):
                matrix[i, j] = np.count_nonzero(valid & (labels_a == i) & (labels_b == j)) * cell_area
        recorded = np.asarray(matrices[pair]["matrix_km2"], dtype=float)
        assert recorded.shape == (5, 5)
        assert np.allclose(matrix, recorded, atol=1.0), pair
        assert abs(recorded.sum() - matrices[pair]["valid_area_km2"]) < 1.0
        assert np.allclose(recorded.sum(axis=1), audit["areas_by_year_km2"][str(a)], atol=1.0)
        assert np.allclose(recorded.sum(axis=0), audit["areas_by_year_km2"][str(b)], atol=1.0)


def test_sensitivity_analysis_is_local_and_non_causal() -> None:
    sens = _json(SENSITIVITY)
    for key in (
        "schema_version",
        "created_at",
        "source_data",
        "percentiles",
        "thresholds_mm",
        "dry_years_by_percentile",
        "recovery_counts_by_percentile",
        "interpretation",
        "externally_validated",
        "causal_claim",
    ):
        assert key in sens, key
    assert set(sens["percentiles"]) == {"p10", "p15", "p20", "p25", "p30"}
    assert set(sens["dry_years_by_percentile"]) == set(sens["percentiles"])
    assert set(sens["recovery_counts_by_percentile"]) == set(sens["percentiles"])
    assert sens["dry_years_by_percentile"]["p20"] == [2010, 2012, 2013]
    assert sens["recovery_counts_by_percentile"]["p20"] == {
        "observed": 2,
        "not_observed": 1,
        "unknown": 0,
    }
    assert sens["interpretation"] == "descriptive_sensitivity_only"
    assert sens["causal_claim"] is False
    assert sens["externally_validated"] is False
    thresholds = [float(value) for value in sens["thresholds_mm"].values()]
    assert thresholds == sorted(thresholds)


def test_method_rigor_sections_are_explicit() -> None:
    method = _read(MODULES / "03_metodo.tex")
    for token in (
        "Auditoria numérica independente",
        "Análise de sensibilidade",
        "Verificação formal em Lean 4",
        "critério de refutação",
        "Matriz de transição por pixel",
        "não estabelece causalidade",
    ):
        assert token in method, token
    assert "proposição descritiva" in method
    assert "previsão mensurável" in method


def test_results_rigor_tables_are_present() -> None:
    ndvi = _read(MODULES / "04_resultados_ndvi.tex")
    chirps = _read(MODULES / "05_resultados_chirps.tex")
    maps = _read(MODULES / "06_mapas.tex")
    assert "tab:estatistica_serie" in ndvi
    assert "tab:fluxo_anual" in ndvi
    assert "tab:deltas_vigor" in chirps
    assert "tab:transicao_pixels" in chirps
    assert "tab:metadados_mapas" in maps
    for token in ("km$^2$", "p.p.", "persistência"):
        assert token in chirps, token


def test_single_disclaimer_and_attribution_are_preserved() -> None:
    corpus = _corpus()
    assert corpus.count("não é mapeamento pedológico") == 1
    assert "não é mapeamento pedológico" in _read(MODULES / "03_metodo.tex")
    attribution = "Ujaval Gandhi, Spatial Thoughts, CC BY 4.0, Obra derivada, sem endosso"
    assert attribution in _read(MODULES / "02_area_e_dados.tex")
    assert attribution in _read(MODULES / "06_mapas.tex")
    for token in ("prova causal", "causa comprovada", "recuperação comprovada", "Qualis A1"):
        assert token.lower() not in corpus.lower(), token


def test_pdf_has_exactly_24_pages_and_clean_log() -> None:
    raw = PDF.read_bytes()
    assert raw.startswith(b"%PDF") and len(raw) > 20000
    pages = len(re.findall(rb"/Type\s*/Page(?![s])", raw))
    assert pages == 24, pages
    log = _read(LOG).lower()
    for token in ("citation", "undefined", "overfull", "underfull"):
        assert token not in log, token
    corpus = _corpus()
    for token in ("\\newpage", "\\clearpage"):
        assert token not in corpus, token
    manifest = _json(MANIFEST)
    assert manifest["pdf_pages"] == 24
    assert manifest["pdf_sha256"] == hashlib.sha256(raw).hexdigest()


def test_manifest_and_receipts_are_reanchored() -> None:
    manifest = _json(MANIFEST)
    corpus_sha = hashlib.sha256(_corpus().encode("utf-8")).hexdigest()
    assert "corpus_sha256" in manifest
    assert manifest["corpus_sha256"] == corpus_sha
    receipt = _json(SCANNER_RECEIPT)
    assert "corpus_sha256" in receipt
    assert receipt["corpus_sha256"] == corpus_sha
    for key in ("scientific_reasoning_scan", "super_rigor_audit", "diagnostic_pipeline"):
        assert key in receipt, key
        assert "input_sha256" in receipt[key], key
        assert receipt[key]["input_sha256"] == corpus_sha
    mcp = _json(MCP_RESULTS)
    for key in ("scientific_reasoning_scan", "super_rigor_audit"):
        assert key in mcp, key
        assert "result" in mcp[key], key
        assert "triage" in mcp[key]["result"], key
        assert "input_sha256" in mcp[key]["result"]["triage"], key
        assert mcp[key]["result"]["triage"]["input_sha256"] == corpus_sha
    margin = _json(MARGIN_AUDIT)
    assert "pdf_sha256" in margin
    assert margin["pdf_sha256"] == _sha(PDF)
    assert "images" in margin
    assert len(margin["images"]) == 6
    assert "all_inside_margins" in margin
    assert margin["all_inside_margins"] is True
    for key in (
        "lean_proof_receipt_r1351_sha256",
        "numeric_audit_r1351_sha256",
        "sensitivity_r1351_sha256",
        "r1347_corpus_sha256",
        "scanner_receipts_sha256",
        "margin_audit_sha256",
    ):
        if key == "r1347_corpus_sha256":
            expected = corpus_sha
        else:
            key_paths = {
                "lean_proof_receipt_r1351_sha256": LEAN_RECEIPT,
                "numeric_audit_r1351_sha256": NUMERIC_AUDIT,
                "sensitivity_r1351_sha256": SENSITIVITY,
                "scanner_receipts_sha256": SCANNER_RECEIPT,
                "margin_audit_sha256": MARGIN_AUDIT,
            }
            assert key in key_paths, key
            expected = _sha(key_paths[key])
        assert key in manifest, key
        assert manifest[key] == expected, key
    assert "externally_validated" in manifest
    assert manifest["externally_validated"] is False


def test_no_new_downloads_and_no_overclaim() -> None:
    manifest = _json(MANIFEST)
    for key in ("new_geospatial_downloads", "synthetic_rasters", "externally_validated"):
        assert key in manifest, key
        assert manifest[key] is False
    assert len(list(MODIS.glob("A*.json.gz"))) == 920
    assert len(list((DATA / "chirps").glob("*.tif"))) == 35
    receipt = _json(LEAN_RECEIPT)
    audit = _json(NUMERIC_AUDIT)
    sens = _json(SENSITIVITY)
    for item in (receipt, audit, sens):
        assert "externally_validated" in item
        assert item["externally_validated"] is False
        assert item.get("causal_claim", False) is False

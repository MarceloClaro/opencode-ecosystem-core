"""R1351: auditoria numérica independente e análise de sensibilidade local.

Recalcula, sem download e sem raster sintético:

* áreas e deltas por nível de vigor a partir dos rasters MODIS reais;
* matriz de transição por pixel entre os três pares seco--seguinte;
* limiares alternativos de precipitação a partir dos rasters CHIRPS reais.

Os resultados são confrontados com os recibos R1350 e R1342. Nenhuma
afirmação causal, externa ou editorial é produzida.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
from datetime import date
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")

import cv2  # noqa: E402

ARTICLE = Path(__file__).resolve().parent
DATA = ARTICLE.parent
MODIS = DATA / "modis"
CHIRPS = DATA / "chirps"
ROOT = DATA.parents[2]
ML_RECEIPT = ARTICLE / "ml_areas_r1350.json"
SUMMARY = DATA / "analysis_summary.json"
OUTPUT_AUDIT = ARTICLE / "numeric_audit_r1351.json"
OUTPUT_SENS = ARTICLE / "sensitivity_r1351.json"

YEARS = (2010, 2011, 2012, 2013, 2014)
PAIRS = ("2010_2011", "2012_2013", "2013_2014")
N_CLUSTERS = 5
CELLSIZE_M = 231.656358264
SCALE = 0.0001
FILL = -3000
VALID_RELIABILITY = (0, 1)

# Janela CHIRPS inferida dos seis valores ancorados em R1342 e confirmada
# com erro nulo na reconstrução integral da série 1991--2025.
CHIRPS_ROWS = slice(799, 808)
CHIRPS_COLS = slice(1583, 1592)
BASELINE = (1991, 2020)
PERCENTILES = ("p10", "p15", "p20", "p25", "p30")

LEAN_CLAIMS = (
    "crateus_cell_area_exact",
    "crateus_cell_area_rounded",
    "crateus_boundary_midpoints",
    "crateus_sum_areas_2010",
    "crateus_sum_areas_2011",
    "crateus_sum_areas_2012",
    "crateus_sum_areas_2013",
    "crateus_sum_areas_2014",
    "crateus_delta_2010_2011",
    "crateus_delta_2012_2013",
    "crateus_delta_2013_2014",
    "crateus_percentage_points",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def digest_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def collect_modis_pairs() -> dict[str, dict[str, Path]]:
    pairs: dict[str, dict[str, Path]] = {}
    for path in sorted(MODIS.glob("A*.json.gz")):
        name = path.name
        date_id = name.split("_")[0]
        if name.endswith("_NDVI.json.gz"):
            pairs.setdefault(date_id, {})["ndvi"] = path
        elif name.endswith("_pixel_reliability.json.gz"):
            pairs.setdefault(date_id, {})["reliability"] = path
    return pairs


def annual_medians(pairs: dict[str, dict[str, Path]]) -> tuple[dict[int, np.ndarray], list[Path]]:
    frames: dict[int, list[np.ndarray]] = {}
    used: list[Path] = []
    for date_id, pair in sorted(pairs.items()):
        year = int(date_id[1:5])
        if year not in YEARS or set(pair) != {"ndvi", "reliability"}:
            continue
        with gzip.open(pair["ndvi"], "rt", encoding="utf-8") as handle:
            ndvi = json.load(handle)
        with gzip.open(pair["reliability"], "rt", encoding="utf-8") as handle:
            reliability = json.load(handle)
        raw = np.asarray(ndvi["subset"][0]["data"], dtype=np.int16)
        rel = np.asarray(reliability["subset"][0]["data"], dtype=np.int8)
        valid = np.isin(rel, VALID_RELIABILITY) & (raw != FILL)
        values = np.where(valid, raw.astype(np.float64) * float(ndvi["scale"]), np.nan)
        frames.setdefault(year, []).append(values)
        used.extend((pair["ndvi"], pair["reliability"]))
    return {year: np.nanmedian(np.stack(items), axis=0) for year, items in frames.items()}, used


def chirps_series() -> tuple[dict[int, float], list[Path]]:
    series: dict[int, float] = {}
    used: list[Path] = []
    for path in sorted(CHIRPS.glob("chirps-v3.0.*.tif")):
        year = int(path.stem.rsplit(".", 1)[1])
        array = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
        if array is None:
            raise RuntimeError(f"falha ao ler raster CHIRPS real: {path}")
        window = array[CHIRPS_ROWS, CHIRPS_COLS]
        series[year] = float(np.nanmean(window.astype(np.float64)))
        used.append(path)
    return series, used


def main() -> None:
    ml = json.loads(ML_RECEIPT.read_text(encoding="utf-8"))
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))

    pairs = collect_modis_pairs()
    medians, modis_files = annual_medians(pairs)
    assert set(medians) == set(YEARS), sorted(medians)

    pooled = np.concatenate([frame[np.isfinite(frame)] for frame in medians.values()])
    boundaries = np.asarray(ml["boundaries"], dtype=float)
    cell_area = CELLSIZE_M**2 / 1e6

    areas: dict[str, list[float]] = {}
    transitions: dict[str, dict[str, object]] = {}
    for year in YEARS:
        frame = medians[year]
        labels = np.digitize(frame, boundaries) - 1
        finite = np.isfinite(frame)
        counts = np.bincount(labels[finite], minlength=N_CLUSTERS)
        areas[str(year)] = [round(float(value), 3) for value in counts * cell_area]
    assert areas == ml["areas_km2"], "áreas recalculadas divergem do recibo R1350"

    area_sums = {str(year): round(float(np.sum(areas[str(year)])), 3) for year in YEARS}
    deltas: dict[str, list[float]] = {}
    deltas_pp: dict[str, list[float]] = {}
    deltas_pp_rounded: dict[str, list[float]] = {}
    for pair in PAIRS:
        first, second = (int(part) for part in pair.split("_"))
        before = np.asarray(areas[str(first)], dtype=float)
        after = np.asarray(areas[str(second)], dtype=float)
        delta = [round(float(v), 3) for v in after - before]
        deltas[pair] = delta
        deltas_pp[pair] = [100.0 * float(v) / area_sums[str(first)] for v in delta]
        deltas_pp_rounded[pair] = [round(float(v), 3) for v in deltas_pp[pair]]
    for pair in PAIRS:
        assert deltas[pair] == ml["transitions"][pair]["delta_km2"], pair
        assert deltas_pp_rounded[pair] == ml["transitions"][pair]["delta_pp"], pair

    matrices: dict[str, dict[str, object]] = {}
    for pair in PAIRS:
        first, second = (int(part) for part in pair.split("_"))
        before = np.digitize(medians[first], boundaries) - 1
        after = np.digitize(medians[second], boundaries) - 1
        valid = np.isfinite(medians[first]) & np.isfinite(medians[second])
        matrix = np.zeros((N_CLUSTERS, N_CLUSTERS), dtype=float)
        for i in range(N_CLUSTERS):
            for j in range(N_CLUSTERS):
                count = int(np.count_nonzero(valid & (before == i) & (after == j)))
                matrix[i, j] = round(count * cell_area, 3)
        matrices[pair] = {
            "from_year": first,
            "to_year": second,
            "matrix_km2": [[round(float(v), 3) for v in row] for row in matrix],
            "valid_area_km2": round(float(matrix.sum()), 3),
            "persistence_km2": round(float(np.trace(matrix)), 3),
            "interpretation": "contagem_de_pixels_observada;_sem_inferencia_causal",
        }

    audit = {
        "schema_version": "R1351.1",
        "created_at": date.today().isoformat(),
        "title": "Auditoria numérica independente das áreas, deltas e transições de Crateús-CE",
        "source_receipt_sha256": sha256_file(ML_RECEIPT),
        "source_summary_sha256": sha256_file(SUMMARY),
        "r1350_agreement": {
            "areas_match": True,
            "deltas_match": True,
            "percentage_points_match": True,
            "method": "mediana temporal por pixel; limites reaproveitados do recibo R1350",
        },
        "pixel_count": 161 * 161,
        "pooled_observations": int(pooled.size),
        "cell_area_km2_exact": "838510442564667517089/15625000000000000000000",
        "cell_area_km2_rounded": round(cell_area, 9),
        "centroids_exact": [
            "300722/1000000",
            "364588/1000000",
            "422620/1000000",
            "487112/1000000",
            "580583/1000000",
        ],
        "boundaries_exact": [
            float("-inf"),
            66531 / 200000,
            98401 / 250000,
            227433 / 500000,
            213539 / 400000,
            float("inf"),
        ],
        "boundaries_rational": [
            "-inf",
            "66531/200000",
            "98401/250000",
            "227433/500000",
            "213539/400000",
            "inf",
        ],
        "boundaries_rounded": [
            float("-inf"),
            0.332655,
            0.393604,
            0.454866,
            0.533848,
            float("inf"),
        ],
        "areas_by_year_km2": areas,
        "area_sums_by_year_km2": area_sums,
        "deltas_km2": deltas,
        "deltas_pp": deltas_pp,
        "deltas_pp_rounded": deltas_pp_rounded,
        "transition_matrices": matrices,
        "lean_claim_ids": list(LEAN_CLAIMS),
        "hashes": {
            "modis_inputs_sha256": digest_text(
                "".join(f"{p.name}:{sha256_file(p)}\n" for p in modis_files)
            ),
            "script_sha256": sha256_file(Path(__file__)),
        },
        "limitations": [
            "Áreas derivadas da contagem de pixels e da área da célula; arredondamento a 0,001 km².",
            "Limites são pontos médios dos centróides ordenados do agrupamento R1350.",
            "A soma dos deltas é igual à diferença das somas anuais, com dívida de arredondamento explícita.",
            "Matriz de transição descreve persistência e mudança observadas, não mecanismo.",
        ],
        "externally_validated": False,
        "causal_claim": False,
    }
    OUTPUT_AUDIT.write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    rain, chirps_files = chirps_series()
    anchor = {r["year"]: r["rainfall_mm"] for r in summary["annual_records"]}
    for year, value in anchor.items():
        assert abs(rain[year] - value) < 1e-9, (year, rain[year], value)
    baseline = np.array([rain[y] for y in range(BASELINE[0], BASELINE[1] + 1)])
    thresholds: dict[str, float] = {}
    dry_years: dict[str, list[int]] = {}
    counts: dict[str, dict[str, int]] = {}
    for label, quantile in zip(PERCENTILES, (10, 15, 20, 25, 30)):
        threshold = float(np.percentile(baseline, quantile))
        thresholds[label] = threshold
        selected = [r for r in summary["annual_records"] if r["rainfall_mm"] < threshold]
        dry_years[label] = [int(r["year"]) for r in selected]
        observed = sum(1 for r in selected if r["recovery_observed"] is True)
        not_observed = sum(1 for r in selected if r["recovery_observed"] is False)
        unknown = sum(1 for r in selected if r["recovery_observed"] is None)
        counts[label] = {
            "observed": observed,
            "not_observed": not_observed,
            "unknown": unknown,
        }
    assert dry_years["p20"] == summary["dry_years"]
    assert counts["p20"] == summary["recovery_counts"]
    assert abs(thresholds["p20"] - summary["rainfall_p20_mm"]) < 1e-6

    sensitivity = {
        "schema_version": "R1351.1",
        "created_at": date.today().isoformat(),
        "title": "Sensibilidade descritiva da regra de anos secos a percentis alternativos",
        "source_data": {
            "chirps_files": len(chirps_files),
            "chirps_years": [min(rain), max(rain)],
            "window_rows": [CHIRPS_ROWS.start, CHIRPS_ROWS.stop],
            "window_cols": [CHIRPS_COLS.start, CHIRPS_COLS.stop],
            "pixels_per_year": (CHIRPS_ROWS.stop - CHIRPS_ROWS.start)
            * (CHIRPS_COLS.stop - CHIRPS_COLS.start),
            "baseline": list(BASELINE),
            "analysis_years": [2006, 2025],
            "annual_rainfall_mm": {str(y): rain[y] for y in sorted(rain)},
            "recovery_source": "analysis_summary.json (R1342)",
        },
        "percentiles": list(PERCENTILES),
        "thresholds_mm": thresholds,
        "dry_years_by_percentile": dry_years,
        "recovery_counts_by_percentile": counts,
        "interpretation": "descriptive_sensitivity_only",
        "causal_claim": False,
        "externally_validated": False,
        "hashes": {
            "chirps_inputs_sha256": digest_text(
                "".join(f"{p.name}:{sha256_file(p)}\n" for p in chirps_files)
            ),
            "summary_sha256": sha256_file(SUMMARY),
            "script_sha256": sha256_file(Path(__file__)),
        },
        "limitations": [
            "A mudança de limiar altera o conjunto de anos rotulados como secos; nenhum mecanismo é inferido.",
            "As contagens de recuperação seguem a regra observacional de R1342: NDVI do ano seguinte maior que o do ano seco.",
            "Percentis alternativos são cenários descritivos, não tests de hipótese nem validação externa.",
        ],
    }
    OUTPUT_SENS.write_text(
        json.dumps(sensitivity, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "audit": str(OUTPUT_AUDIT),
                "sensitivity": str(OUTPUT_SENS),
                "p20_threshold": thresholds["p20"],
                "p20_dry_years": dry_years["p20"],
                "p20_counts": counts["p20"],
                "area_sums": area_sums,
                "persistence": {
                    pair: matrices[pair]["persistence_km2"] for pair in PAIRS
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

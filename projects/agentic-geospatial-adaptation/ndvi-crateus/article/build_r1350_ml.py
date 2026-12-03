"""R1350: agrupamento não supervisionado do NDVI real de Crateús-CE.

Executa KMeans sobre medianas temporais por pixel de 2010--2014, calcula áreas
por nível de vigor e quantifica transições seco--seguinte. Nenhum dado sintético,
nenhuma alegação causal e nenhuma validação externa.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

ARTICLE = Path(__file__).resolve().parent
DATA = ARTICLE.parent
MODIS = DATA / "modis"
OUTPUT = ARTICLE / "ml_areas_r1350.json"
YEARS = (2010, 2011, 2012, 2013, 2014)
DRY_PAIRS = ((2010, 2011), (2012, 2013), (2013, 2014))
N_CLUSTERS = 5
RANDOM_STATE = 42
N_INIT = 10
CELLSIZE_M = 231.656358264
SCALE = 0.0001
FILL = -3000
VALID_RELIABILITY = (0, 1)

CLASSES = [
    "Muito baixo - solo exposto/vegetação esparcida (proxy NDVI)",
    "Baixo - vegetação rala ou estressada",
    "Médio - vigor vegetativo intermediário",
    "Alto - vigor vegetativo elevado",
    "Muito alto - vigor vegetativo muito elevado",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def collect_pairs() -> dict[str, dict[str, Path]]:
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


def main() -> None:
    pairs = collect_pairs()
    medians, used = annual_medians(pairs)
    assert set(medians) == set(YEARS), sorted(medians)
    pooled = np.concatenate([frame[np.isfinite(frame)] for frame in medians.values()])

    model = KMeans(n_clusters=N_CLUSTERS, random_state=RANDOM_STATE, n_init=N_INIT)
    model.fit(pooled.reshape(-1, 1))
    order = np.argsort(model.cluster_centers_.ravel())
    centroids = model.cluster_centers_.ravel()[order]
    boundaries = np.concatenate(
        [[float(pooled.min()) - 1.0], (centroids[:-1] + centroids[1:]) / 2.0, [float(pooled.max()) + 1.0]]
    )

    cell_area_km2 = CELLSIZE_M**2 / 1e6
    areas: dict[str, list[float]] = {}
    valid_pixels: dict[str, int] = {}
    for year in YEARS:
        frame = medians[year]
        labels = np.digitize(frame, boundaries) - 1
        finite = np.isfinite(frame)
        counts = np.bincount(labels[finite], minlength=N_CLUSTERS)
        areas[str(year)] = [round(float(value), 3) for value in counts * cell_area_km2]
        valid_pixels[str(year)] = int(finite.sum())

    transitions: dict[str, dict[str, object]] = {}
    for first, second in DRY_PAIRS:
        before = np.asarray(areas[str(first)], dtype=float)
        after = np.asarray(areas[str(second)], dtype=float)
        total_before = float(before.sum())
        total_after = float(after.sum())
        transitions[f"{first}_{second}"] = {
            "from_year": first,
            "to_year": second,
            "dry_year_classification": "p20_1991_2020",
            "delta_km2": [round(float(v), 3) for v in after - before],
            "delta_pp": [round(100.0 * float(v) / total_before, 3) for v in after - before],
            "valid_area_km2_from": round(total_before, 3),
            "valid_area_km2_to": round(total_after, 3),
            "interpretation": "mudanca_observada",
        }

    sample = pooled.reshape(-1, 1)[::20]
    receipt = {
        "schema_version": "R1350.1",
        "created_at": date.today().isoformat(),
        "title": "Agrupamento não supervisionado de níveis de vigor vegetativo em Crateús-CE",
        "source": {
            "dataset": "MODIS MOD13Q1",
            "bands": ["250m_16_days_NDVI", "250m_16_days_pixel_reliability"],
            "scale": SCALE,
            "cellsize_m": CELLSIZE_M,
            "cell_area_km2": round(cell_area_km2, 9),
            "subset": "161x161 pixels, 40 km x 40 km, centro -5.1667/-40.6667",
            "data_dir": str(MODIS.relative_to(ARTICLE.parent.parent)),
            "fill_value": FILL,
            "valid_reliability": list(VALID_RELIABILITY),
        },
        "samples": {
            "valid_dates": len([key for key, pair in pairs.items() if set(pair) == {"ndvi", "reliability"} and int(key[1:5]) in YEARS]),
            "files": len(used),
            "pixels_per_date": 25921,
            "valid_pixels_by_year": valid_pixels,
            "pooled_observations": int(pooled.size),
        },
        "parameters": {
            "algorithm": "KMeans",
            "n_clusters": N_CLUSTERS,
            "random_state": RANDOM_STATE,
            "n_init": N_INIT,
            "aggregation": "temporal_median_per_pixel",
            "reliability_values": list(VALID_RELIABILITY),
            "fill_value": FILL,
            "years": list(YEARS),
            "assignment": "sorted_centroid_midpoints",
        },
        "classes": CLASSES,
        "centroids": [round(float(v), 6) for v in centroids],
        "boundaries": [round(float(v), 6) for v in boundaries],
        "areas_km2": areas,
        "transitions": transitions,
        "fit": {
            "inertia": round(float(model.inertia_), 6),
            "silhouette_score": round(float(silhouette_score(sample, model.predict(sample))), 6),
            "silhouette_sample": int(sample.shape[0]),
        },
        "hashes": {
            "inputs_sha256": hashlib.sha256(
                "".join(f"{path.name}:{sha256_file(path)}\n" for path in used).encode("utf-8")
            ).hexdigest(),
            "script_sha256": sha256_file(Path(__file__)),
        },
        "limitations": [
            "A classe mais baixa é proxy NDVI de solo exposto/vegetação esparcida, não mapeamento pedológico.",
            "O agrupamento é não supervisionado; rótulos são interpretáveis, não validados em campo.",
            "As transições quantificam mudança observada entre anos, sem inferência causal.",
            "A métrica difere da série R1342 e dos mapas R1344: mediana temporal por pixel.",
            "Nenhuma validação externa, endosso, nota ou aceite é afirmado.",
        ],
        "externally_validated": False,
        "causal_claim": False,
    }
    OUTPUT.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT),
        "dates": receipt["samples"]["valid_dates"],
        "files": receipt["samples"]["files"],
        "centroids": receipt["centroids"],
        "areas_km2": areas,
        "silhouette": receipt["fit"]["silhouette_score"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

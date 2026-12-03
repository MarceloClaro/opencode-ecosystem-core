"""Deriva percentuais dos cinco clusters a partir do recibo R1350, sem alterá-lo.

Uso:
    python build_r1352_cluster_percentages.py

O script somente lê ``ml_areas_r1350.json`` e registra a composição percentual
de cada ano em relação à área válida anual. Não recalcula o agrupamento, não
acessa rasters e não altera artefatos de ciclos anteriores. Os percentuais são
descritivos da amostra observada, sem interpretação causal.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "ml_areas_r1350.json"
OUTPUT = HERE / "cluster_percentages_r1352.json"
SHORT_NAMES = [
    "Muito baixo",
    "Baixo",
    "Médio",
    "Alto",
    "Muito alto",
]
YEARS = [2010, 2011, 2012, 2013, 2014]


def main() -> None:
    raw = SOURCE.read_bytes()
    source = json.loads(raw)
    areas = source["areas_km2"]
    percentages: dict[str, list[float]] = {}
    area_sums: dict[str, float] = {}
    for year in YEARS:
        values = areas[str(year)]
        total = sum(values)
        area_sums[str(year)] = round(total, 3)
        percentages[str(year)] = [round(100.0 * value / total, 3) for value in values]
    payload = {
        "schema_version": "R1352.1",
        "created_at": "2026-11-28",
        "spec_id": "SPEC-935-R1352",
        "title": "Composição percentual dos cinco clusters de vigor em Crateús-CE",
        "source_receipt": SOURCE.name,
        "source_receipt_sha256": hashlib.sha256(raw).hexdigest(),
        "class_short_names": SHORT_NAMES,
        "class_full_names": source["classes"],
        "years": YEARS,
        "areas_km2": areas,
        "percentages": percentages,
        "area_sums_km2": area_sums,
        "valid_pixels": source["samples"]["pixels_per_date"],
        "cell_area_km2": source["source"]["cell_area_km2"],
        "method": "area_km2 / soma_das_cinco_classes_do_ano * 100",
        "limitations": [
            "Percentuais descritivos da composição observada; não estabelecem causalidade.",
            "Áreas arredondadas a 0,001 km² no recibo R1350; a soma anual varia de 1391,041 a 1391,043 km².",
            "Cinco clusters KMeans por mediana temporal; não equivalem aos sete limiares cartográficos por máximo por pixel.",
            "Sem validação externa, sem alegação de Qualis, nota ou aceite editorial.",
        ],
        "externally_validated": False,
        "causal_claim": False,
    }
    OUTPUT.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("source_sha256:", payload["source_receipt_sha256"])
    for year in YEARS:
        key = str(year)
        print(key, "sum_pct", round(sum(percentages[key]), 3), percentages[key])


if __name__ == "__main__":
    main()

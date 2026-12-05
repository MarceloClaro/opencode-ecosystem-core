"""R1441: compara os recibos "antes" e "depois" e aplica o aceite pré-registrado no spec.

Recusa comparar se critério, harness, commit do corpus ou casos divergirem, e confere que o "antes"
veio de um código sem a ligação.

    .venv/bin/python benchmarks/r1441_gate_wiring/compare.py reports/r1441/antes.json \
        reports/r1441/depois.json reports/r1441/comparacao.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

SAME = ("schema", "criterion_sha256", "harness_sha256", "corpus_commit", "documents")
CASE_FIELDS = ("id", "group", "name", "neutral", "strict_sdd", "spec", "repetitions")
LATENCY_MARGIN_MS = 5.0


def load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def compare(before: dict, after: dict) -> dict:
    for key in SAME:
        if before[key] != after[key]:
            raise SystemExit(f"critérios diferentes: {key} não é igual nos dois recibos")
    shape = lambda receipt: [{field: row[field] for field in CASE_FIELDS} for row in receipt["cases"]]
    if shape(before) != shape(after):
        raise SystemExit("critérios diferentes: os casos não são os mesmos nos dois recibos")
    if before["adoption_gates_module"] or not after["adoption_gates_module"]:
        raise SystemExit("o 'antes' precisa vir de código sem a ligação e o 'depois' de código com ela")
    if before["orchestrator_sha256"] == after["orchestrator_sha256"]:
        raise SystemExit("o orquestrador é o mesmo nos dois recibos: nada foi ligado")

    b, a = before["summary"], after["summary"]
    neutral_same = b["M4_task_complete_sha256_D"] == a["M4_task_complete_sha256_D"]
    latency_before, latency_after = b["M5_mediana_ms"]["D_neutras"], a["M5_mediana_ms"]["D_neutras"]
    checks = {
        "M1_deteccao_A_depois_11_de_11": a["M1_deteccao_A"] == "11/11",
        "M2_zero_falsos_positivos": a["M2_falsos_positivos_C"] == "0/8" and b["M2_falsos_positivos_C"] == "0/8",
        "M3_controle_B_igual_2_de_2": b["M3_controle_B"] == a["M3_controle_B"] == "2/2",
        "M4_entregas_neutras_identicas": neutral_same,
        "M5_custo_neutras_ate_5ms": latency_after <= latency_before + LATENCY_MARGIN_MS,
        "nenhuma_indefinida": not b["indefinidas"] and not a["indefinidas"],
    }
    rows = [{"id": x["id"], "grupo": x["group"], "nome": x["name"], "antes": x["outcome"], "depois": y["outcome"],
             "mediana_ms_antes": round(x["seconds_median"] * 1000, 3),
             "mediana_ms_depois": round(y["seconds_median"] * 1000, 3),
             "motivos_depois": (y["adoption_gates"] or {}).get("reasons")}
            for x, y in zip(before["cases"], after["cases"])]
    return {
        "schema": "gate-wiring-compare-v1",
        "criterio": {"criterion_sha256": before["criterion_sha256"], "harness_sha256": before["harness_sha256"],
                     "corpus_commit": before["corpus_commit"]},
        "orquestrador_sha256": {"antes": before["orchestrator_sha256"], "depois": after["orchestrator_sha256"]},
        "metricas": {"antes": {k: v for k, v in b.items() if k != "M4_task_complete_sha256_D"},
                     "depois": {k: v for k, v in a.items() if k != "M4_task_complete_sha256_D"}},
        "aceite": checks, "aceite_da_ligacao": all(checks.values()), "casos": rows,
        "limites": after["limites"] + ["o 'antes' de M1 é zero por construção: os gates não estavam ligados"],
    }


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        raise SystemExit(__doc__)
    result = compare(load(argv[1]), load(argv[2]))
    Path(argv[3]).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for row in result["casos"]:
        print(f"{row['id']:4s} {row['grupo']} {row['antes']:10s} -> {row['depois']:10s} {row['nome']}")
    print(json.dumps({"metricas": result["metricas"], "aceite": result["aceite"],
                      "aceite_da_ligacao": result["aceite_da_ligacao"]}, ensure_ascii=False, indent=2))
    return 0 if result["aceite_da_ligacao"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

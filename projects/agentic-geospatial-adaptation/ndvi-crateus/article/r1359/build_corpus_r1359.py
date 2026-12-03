"""Monta corpus canônico de varredura lexical a partir das fontes R1359."""
from __future__ import annotations

import hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODULE_ORDER = (
    "00_preamulo",
    "01_introducao",
    "02_area_e_dados",
    "03_metodo",
    "04_resultados_ndvi",
    "05_resultados_chirps",
    "06_mapas_r1359",
    "07_discussao",
    "08_conclusao_r1359",
    "09_referencias",
)
OUTPUT = HERE / "corpus_r1359.txt"


def canonical_corpus() -> str:
    parts = [(HERE / "main.tex").read_text(encoding="utf-8")]
    parts.extend(
        (HERE / "modules" / f"{name}.tex").read_text(encoding="utf-8")
        for name in MODULE_ORDER
    )
    return "\n".join(parts)


def build() -> tuple[str, str]:
    corpus = canonical_corpus()
    OUTPUT.write_text(corpus, encoding="utf-8", newline="\n")
    return corpus, hashlib.sha256(corpus.encode("utf-8")).hexdigest()


if __name__ == "__main__":
    content, digest = build()
    print(f"corpus={OUTPUT}")
    print(f"characters={len(content)}")
    print(f"sha256={digest}")

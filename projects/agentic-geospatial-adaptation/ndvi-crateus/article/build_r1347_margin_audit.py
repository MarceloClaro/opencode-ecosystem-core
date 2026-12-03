"""Auditoria determinística do enquadramento entre margens no PDF do artigo.

Uso:
    python build_r1347_margin_audit.py

Lê o PDF com objetos não comprimidos, reconstrói a matriz de transformação de
cada imagem XObject no fluxo de conteúdo e verifica se a caixa resultante cabe
na área textual delimitada pelas margens ABNT declaradas (3 cm à esquerda e
acima; 2 cm à direita e abaixo, em A4). Também contabiliza ``Overfull`` e
``Underfull`` no log de compilação. Não é validação externa nem avaliação
estética: apenas geometria verificável.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))

from pypdf import PdfReader  # noqa: E402
from pypdf.generic import ContentStream  # noqa: E402

PDF = HERE / "build" / "artigo_crateus.pdf"
LOG = HERE / "build" / "main.log"
OUTPUT = HERE / "margin_audit.json"
CM_TO_PT = 72.0 / 2.54
MARGINS_CM = {"left": 3.0, "right": 2.0, "top": 3.0, "bottom": 2.0}
TOLERANCE_PT = 1.0
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _mul(m1: tuple[float, ...], m2: tuple[float, ...]) -> tuple[float, ...]:
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (
        a1 * a2 + b1 * c2,
        a1 * b2 + b1 * d2,
        c1 * a2 + d1 * c2,
        c1 * b2 + d1 * d2,
        e1 * a2 + f1 * c2 + e2,
        e1 * b2 + f1 * d2 + f2,
    )


def _apply(matrix: tuple[float, ...], x: float, y: float) -> tuple[float, float]:
    a, b, c, d, e, f = matrix
    return (a * x + c * y + e, b * x + d * y + f)


def _image_names(page, reader: PdfReader) -> set[str]:
    resources = page.get("/Resources", {})
    xobjects = resources.get("/XObject", {})
    obj = xobjects.get_object() if hasattr(xobjects, "get_object") else xobjects
    names = set()
    for name, reference in (obj.items() if hasattr(obj, "items") else []):
        xobject = reference.get_object()
        if xobject.get("/Subtype") == "/Image":
            names.add(str(name))
    return names


def _image_boxes(page, reader: PdfReader) -> list[dict]:
    names = _image_names(page, reader)
    stream = ContentStream(page.get_contents(), reader)
    stack: list[tuple[float, ...]] = []
    current = IDENTITY
    boxes: list[dict] = []
    for operands, operator in stream.operations:
        if operator == b"q":
            stack.append(current)
        elif operator == b"Q":
            current = stack.pop() if stack else IDENTITY
        elif operator == b"cm" and len(operands) == 6:
            # PDF `cm` pré-multiplica a CTM na convenção de vetor-linha;
            # assim a translação inicial não é escalada por `cm` posteriores.
            current = _mul(tuple(float(value) for value in operands), current)
        elif operator == b"Do" and operands and str(operands[0]) in names:
            corners = [
                _apply(current, x, y) for x, y in ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0))
            ]
            xs = [point[0] for point in corners]
            ys = [point[1] for point in corners]
            boxes.append(
                {
                    "xobject": str(operands[0]),
                    "bbox_pt": [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)],
                }
            )
    return boxes


def build() -> dict:
    reader = PdfReader(str(PDF))
    page_width = round(float(reader.pages[0].mediabox.width), 3)
    page_height = round(float(reader.pages[0].mediabox.height), 3)
    if [page_width, page_height] != [595.276, 841.89]:
        raise ValueError(f"tamanho de página inesperado: {page_width} x {page_height}")

    left = round(MARGINS_CM["left"] * CM_TO_PT, 3)
    right = round(MARGINS_CM["right"] * CM_TO_PT, 3)
    top = round(MARGINS_CM["top"] * CM_TO_PT, 3)
    bottom = round(MARGINS_CM["bottom"] * CM_TO_PT, 3)
    area = [left, bottom, top, right]

    images = []
    for number, page in enumerate(reader.pages, start=1):
        for box in _image_boxes(page, reader):
            x0, y0, x1, y1 = box["bbox_pt"]
            inside = (
                x0 >= left - TOLERANCE_PT
                and y0 >= bottom - TOLERANCE_PT
                and x1 <= page_width - right + TOLERANCE_PT
                and y1 <= page_height - top + TOLERANCE_PT
            )
            images.append({"page": number, **box, "inside_margins": inside})

    log = LOG.read_text(encoding="utf-8", errors="replace")
    overfull = len(re.findall(r"Overfull", log))
    underfull = len(re.findall(r"Underfull", log))

    module = (HERE / "modules" / "06_mapas.tex").read_text(encoding="utf-8")
    widths = [float(value) for value in re.findall(r"width=([0-9.]+)\\linewidth", module)]

    return {
        "spec_id": "SPEC-935-R1347",
        "generated_at": "2026-11-28",
        "pdf_sha256": hashlib.sha256(PDF.read_bytes()).hexdigest(),
        "page_size_pt": [page_width, page_height],
        "margins_cm": MARGINS_CM,
        "text_area_pt": area,
        "text_area_order": ["left", "bottom", "top", "right"],
        "tolerance_pt": TOLERANCE_PT,
        "images": images,
        "all_inside_margins": bool(images) and all(item["inside_margins"] for item in images),
        "overfull_boxes": overfull,
        "underfull_boxes": underfull,
        "source_graphics_widths_linewidth": widths,
        "all_widths_within_linewidth": bool(widths) and all(value <= 1.0 for value in widths),
        "externally_validated": False,
        "measurement_kind": "pdf_content_stream_ctm_and_compilation_log",
    }


if __name__ == "__main__":
    audit = build()
    OUTPUT.write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("images:", len(audit["images"]))
    print("all_inside_margins:", audit["all_inside_margins"])
    print("overfull:", audit["overfull_boxes"], "underfull:", audit["underfull_boxes"])
    print("audit_sha256:", hashlib.sha256(OUTPUT.read_bytes()).hexdigest())

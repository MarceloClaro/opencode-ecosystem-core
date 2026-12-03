"""Audita proveniência, referências, margens e pacote candidato R1364."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from datetime import date
from pathlib import Path
from typing import Any

from pypdf import PdfReader
from pypdf.generic import ContentStream

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
MODULES = HERE / "modules"
BUILD = HERE / "build"
PDF_SOURCE = BUILD / "main.pdf"
PDF = BUILD / "artigo_crateus.pdf"
LOG = BUILD / "main.log"
MARGIN_AUDIT = HERE / "margin_audit_r1364.json"
MANIFEST = HERE / "article_manifest_r1364.json"
MAP_MANIFEST = HERE / "map_manifest_r1364.json"
SUPPORT_AUDIT = HERE / "support_harmonization_audit_r1362.json"
R1362_SUPPORT_AUDIT = HERE.parents[0] / "r1362" / "support_harmonization_audit_r1362.json"
R1353_MANIFEST = HERE.parents[0] / "article_manifest.json"
R1359_MANIFEST = HERE.parents[0] / "r1359" / "article_manifest_r1359.json"
CM_TO_PT = 72.0 / 2.54
MARGINS_CM = {"left": 3.0, "right": 2.0, "top": 3.0, "bottom": 2.0}
TOLERANCE_PT = 1.0
IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
MODULES_ORDER = (
    "00_preamulo", "01_introducao", "02_area_e_dados", "03_metodo",
    "04_resultados_ndvi", "05_resultados_chirps", "06_mapas_r1364",
    "07_discussao", "08_conclusao_r1364", "09_referencias",
)
EXPECTED_PAIRS = ((2010, 2011), (2012, 2013), (2013, 2014))


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _mul(m1: tuple[float, ...], m2: tuple[float, ...]) -> tuple[float, ...]:
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (
        a1 * a2 + b1 * c2, a1 * b2 + b1 * d2,
        c1 * a2 + d1 * c2, c1 * b2 + d1 * d2,
        e1 * a2 + f1 * c2 + e2, e1 * b2 + f1 * d2 + f2,
    )


def _apply(matrix: tuple[float, ...], x: float, y: float) -> tuple[float, float]:
    a, b, c, d, e, f = matrix
    return (a * x + c * y + e, b * x + d * y + f)


def _image_names(page) -> set[str]:
    resources = page.get("/Resources", {})
    xobjects = resources.get("/XObject", {})
    obj = xobjects.get_object() if hasattr(xobjects, "get_object") else xobjects
    names: set[str] = set()
    for name, reference in (obj.items() if hasattr(obj, "items") else []):
        xobject = reference.get_object()
        if xobject.get("/Subtype") == "/Image":
            names.add(str(name))
    return names


def _image_boxes(page, reader: PdfReader) -> list[dict[str, Any]]:
    names = _image_names(page)
    contents = page.get_contents()
    if contents is None:
        return []
    stream = ContentStream(contents, reader)
    stack: list[tuple[float, ...]] = []
    current = IDENTITY
    boxes: list[dict[str, Any]] = []
    for operands, operator in stream.operations:
        if operator == b"q":
            stack.append(current)
        elif operator == b"Q":
            current = stack.pop() if stack else IDENTITY
        elif operator == b"cm" and len(operands) == 6:
            current = _mul(tuple(float(value) for value in operands), current)
        elif operator == b"Do" and operands and str(operands[0]) in names:
            corners = [_apply(current, x, y) for x, y in ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0))]
            xs = [point[0] for point in corners]
            ys = [point[1] for point in corners]
            boxes.append({
                "xobject": str(operands[0]),
                "bbox_pt": [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)],
            })
    return boxes


def _citation_audit() -> dict[str, Any]:
    sources = [HERE / "main.tex", *(MODULES / f"{name}.tex" for name in MODULES_ORDER)]
    citations: set[str] = set()
    for source in sources:
        text = source.read_text(encoding="utf-8")
        for group in re.findall(r"\\cite[a-zA-Z*]*\{([^}]*)\}", text):
            citations.update(item.strip() for item in group.split(",") if item.strip())
    bib = (HERE / "references.bib").read_text(encoding="utf-8")
    keys = set(re.findall(r"@\w+\s*\{\s*([^,]+)", bib))
    missing = sorted(citations - keys)
    all_keys = re.findall(r"@\w+\s*\{\s*([^,]+)", bib)
    return {
        "citation_keys": sorted(citations),
        "bibliography_keys": sorted(keys),
        "missing_citation_keys": missing,
        "citation_keys_unique": len(keys) == len(all_keys),
        "all_citations_resolved_to_bib": not missing,
    }


def _verify_preservation() -> dict[str, Any]:
    r1362 = json.loads(R1362_SUPPORT_AUDIT.read_text(encoding="utf-8"))
    expected = r1362["prechange_hashes"]
    before = {
        "r1353_manifest_sha256": sha(R1353_MANIFEST),
        "r1359_manifest_sha256": sha(R1359_MANIFEST),
    }
    if before["r1353_manifest_sha256"] != expected["r1353_manifest_sha256"]:
        raise ValueError("manifesto R1353 não corresponde ao hash congelado em R1362")
    if before["r1359_manifest_sha256"] != expected["r1359_manifest_sha256"]:
        raise ValueError("manifesto R1359 não corresponde ao hash congelado em R1362")
    return before


def _verify_map_manifest() -> dict[str, Any]:
    data = json.loads(MAP_MANIFEST.read_text(encoding="utf-8"))
    if data.get("spec_id") != "SPEC-935-R1364":
        raise ValueError("map_manifest sem SPEC R1364")
    observed = tuple((int(item["year"]), int(item["following_year"])) for item in data.get("maps", []))
    if observed != EXPECTED_PAIRS:
        raise ValueError(f"pares cartográficos divergentes: {observed}")
    for item in data["maps"]:
        svg = HERE / item["path"]
        if not svg.is_file() or sha(svg) != item["sha256"]:
            raise ValueError(f"SVG cartográfico ausente/hash divergente: {item['path']}")
        for panel in item["panels"]:
            image = HERE / "figures" / panel["path"]
            if not image.is_file() or sha(image) != panel["sha256"]:
                raise ValueError(f"painel ausente/hash divergente: {panel['path']}")
    return data


def build_margin_audit() -> dict[str, Any]:
    reader = PdfReader(str(PDF))
    width = round(float(reader.pages[0].mediabox.width), 3)
    height = round(float(reader.pages[0].mediabox.height), 3)
    if [width, height] != [595.276, 841.89]:
        raise ValueError(f"tamanho A4 inesperado: {width} x {height} pt")
    left = round(MARGINS_CM["left"] * CM_TO_PT, 3)
    right = round(MARGINS_CM["right"] * CM_TO_PT, 3)
    top = round(MARGINS_CM["top"] * CM_TO_PT, 3)
    bottom = round(MARGINS_CM["bottom"] * CM_TO_PT, 3)
    images = []
    for number, page in enumerate(reader.pages, start=1):
        for box in _image_boxes(page, reader):
            x0, y0, x1, y1 = box["bbox_pt"]
            inside = (
                x0 >= left - TOLERANCE_PT
                and y0 >= bottom - TOLERANCE_PT
                and x1 <= width - right + TOLERANCE_PT
                and y1 <= height - top + TOLERANCE_PT
            )
            images.append({"page": number, **box, "inside_margins": inside})
    log = LOG.read_text(encoding="utf-8", errors="replace")
    overfull = len(re.findall(r"Overfull", log, flags=re.IGNORECASE))
    underfull = len(re.findall(r"Underfull", log, flags=re.IGNORECASE))
    module = (MODULES / "06_mapas_r1364.tex").read_text(encoding="utf-8")
    widths = [float(value) for value in re.findall(r"width=([0-9.]+)\\linewidth", module)]
    widths.extend(1.0 for _ in re.findall(r"width=\\linewidth", module))
    widths.extend(float(value) for value in re.findall(
        r"\\begin\{minipage\}(?:\[[^]]*\])?\{([0-9.]+)\\linewidth\}", module
    ))
    return {
        "spec_id": "SPEC-935-R1364",
        "generated_at": date.today().isoformat(),
        "pdf_sha256": sha(PDF),
        "pdf_pages": len(reader.pages),
        "page_size_pt": [width, height],
        "margins_cm": MARGINS_CM,
        "text_area_pt": [left, bottom, height - top, width - right],
        "tolerance_pt": TOLERANCE_PT,
        "images": images,
        "all_inside_margins": bool(images) and all(item["inside_margins"] for item in images),
        "overfull_boxes": overfull,
        "underfull_boxes": underfull,
        "source_graphics_widths_linewidth": widths,
        "all_widths_within_linewidth": bool(widths) and all(value <= 1.0 for value in widths),
        "measurement_kind": "PDF image content-stream CTM and compilation log; not aesthetic review",
        "externally_validated": False,
    }


def build() -> dict[str, Any]:
    if not PDF_SOURCE.is_file() or not LOG.is_file():
        raise FileNotFoundError("compile main.tex with latexmk before building R1364 manifest")
    if not SUPPORT_AUDIT.is_file() or sha(SUPPORT_AUDIT) != sha(R1362_SUPPORT_AUDIT):
        raise ValueError("cópia local da auditoria R1362 ausente ou divergente")
    preservation = _verify_preservation()
    map_manifest = _verify_map_manifest()
    shutil.copyfile(PDF_SOURCE, PDF)
    margin = build_margin_audit()
    MARGIN_AUDIT.write_text(json.dumps(margin, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    reader = PdfReader(str(PDF))
    page_count = len(reader.pages)
    if page_count > 24:
        raise ValueError(f"PDF excede 24 páginas: {page_count}")
    if margin["all_inside_margins"] is not True or len(margin["images"]) != 6:
        raise ValueError(f"margens/contagem de imagens não atendem ao contrato: {len(margin['images'])}")
    if margin["overfull_boxes"] or margin["underfull_boxes"]:
        raise ValueError("log LaTeX tem Overfull/Underfull")
    if not margin["all_widths_within_linewidth"]:
        raise ValueError("há imagem com largura acima da largura textual")
    citations = _citation_audit()
    if not citations["all_citations_resolved_to_bib"] or not citations["citation_keys_unique"]:
        raise ValueError("citações sem referência ou chaves bibliográficas duplicadas")
    log = LOG.read_text(encoding="utf-8", errors="replace")
    unresolved = re.findall(r"(?:Citation|Reference) `[^']+' .*undefined|There were undefined references", log, flags=re.IGNORECASE)
    if unresolved:
        raise ValueError(f"referência/citação não resolvida: {unresolved[:3]}")
    after = _verify_preservation()
    if preservation != after:
        raise RuntimeError("manifesto R1353/R1359 alterado durante a construção do pacote")

    files = [
        HERE / "main.tex", HERE / "references.bib", SUPPORT_AUDIT,
        MAP_MANIFEST, Path(__file__).resolve(), MARGIN_AUDIT, PDF,
        ROOT / "specs" / "SPEC-935-R1364-pdf-suporte-harmonizado.md",
        ROOT / "tests" / "test_r1364_pdf_suporte_harmonizado.py",
        R1353_MANIFEST, R1359_MANIFEST,
        *(MODULES / f"{name}.tex" for name in MODULES_ORDER),
        *(HERE / "figures" / path.name for path in sorted((HERE / "figures").glob("*.png"))),
        *(HERE / item["path"] for item in map_manifest["maps"]),
    ]
    file_hashes: dict[str, str] = {}
    for path in files:
        if not path.is_file():
            raise FileNotFoundError(f"arquivo de entrada do manifesto ausente: {path}")
        file_hashes[str(path.relative_to(ROOT))] = sha(path)

    manifest = {
        "spec_id": "SPEC-935-R1364",
        "generated_at": date.today().isoformat(),
        "status": "candidate_for_human_review",
        "compilation": "latexmk -g -pdf -interaction=nonstopmode -halt-on-error -outdir=build main.tex",
        "pdf": "build/artigo_crateus.pdf",
        "pdf_sha256": sha(PDF),
        "pdf_pages": page_count,
        "page_limit": 24,
        "support_audit": "support_harmonization_audit_r1362.json",
        "support_audit_sha256": sha(SUPPORT_AUDIT),
        "p20_footprint_mm": 560.7906800060799,
        "dry_years": [2010, 2012, 2013],
        "map_manifest": MAP_MANIFEST.name,
        "map_manifest_sha256": sha(MAP_MANIFEST),
        "margin_audit": MARGIN_AUDIT.name,
        "margin_audit_sha256": sha(MARGIN_AUDIT),
        "citation_audit": citations,
        "all_citations_resolved": citations["all_citations_resolved_to_bib"],
        "all_bibliography_keys_unique": citations["citation_keys_unique"],
        "all_images_inside_margins": margin["all_inside_margins"],
        "overfull_boxes": margin["overfull_boxes"],
        "underfull_boxes": margin["underfull_boxes"],
        "author": {
            "name": "Marcelo Claro Laranjeira",
            "orcid": "0000-0001-8996-2887",
            "email": "marceloclaro@gmail.com",
            "affiliation": None,
            "identity_confirmed_externally": False,
        },
        "new_geospatial_downloads": False,
        "externally_validated": False,
        "independent_review_completed": False,
        "independent_review_status": "blocked_before_execution; no eligible internal reviewer completed a review",
        "r1353_preserved": True,
        "r1359_preserved": True,
        "preservation": preservation,
        "prechange_hashes": preservation,
        "files": file_hashes,
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


if __name__ == "__main__":
    data = build()
    print("pdf_pages:", data["pdf_pages"])
    print("pdf_sha256:", data["pdf_sha256"])
    print("citations_resolved:", data["all_citations_resolved"])
    print("images_inside_margins:", data["all_images_inside_margins"])
    print("external_review_completed:", data["independent_review_completed"])
    print("manifest:", MANIFEST)

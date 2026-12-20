from __future__ import annotations

import os
from pathlib import Path

from federation.inventory_audit import build_report

DUMP = Path(os.environ.get("INVENTARIO_DUMP", "/tmp/opencode/inventario.txt"))


def test_every_candidate_gap_was_reviewed_item_by_item() -> None:
    report = build_report(DUMP)
    gaps = [r for r in report["items"] if r["category"] == "candidate_gap"]
    assert gaps
    assert all(r["evidence"].get("review") == report["review"] for r in gaps)
    assert all(r["confidence"] == "reviewed" for r in gaps)


def test_reviewed_dispositions() -> None:
    report = build_report(DUMP)
    rows = {(r["group"], r["name"]): r for r in report["items"]}
    assert rows[("skills", "cp-direcao-de-edicao:cp-direcao-de-edicao")]["category"] == "already_native"
    assert rows[("skills", "code-review")]["category"] == "functional_overlap"
    assert rows[("skills", "pdf")]["category"] == "functional_overlap"
    assert rows[("agents", "month-end-closer:month-end-closer")]["category"] == "candidate_gap"
    assert rows[("skills", "agentic-council:council")]["category"] == "candidate_gap"
    assert rows[("skills", "agentic-council:threat-model")]["category"] == "functional_overlap"

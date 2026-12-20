from __future__ import annotations

import hashlib
import os
from pathlib import Path

from federation.inventory_audit import build_report, parse_dump

DUMP = Path(os.environ.get("INVENTARIO_DUMP", "/tmp/opencode/inventario.txt"))


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_parse_dump_counts_and_preserves_unlabeled_annotations() -> None:
    doc = parse_dump(DUMP.read_text(encoding="utf-8"))
    assert doc["duplicate_blocks"] == 2
    first = doc["blocks"][0]
    by_title = {s["title"]: s for s in first["sections"]}
    assert by_title["Ferramentas MCP"]["declared"] == 38
    assert by_title["Ferramentas MCP"]["enumerated"] == 0
    assert by_title["Agentes personalizados"]["declared"] == 104
    assert by_title["Agentes personalizados"]["enumerated"] == 104
    assert by_title["Skills"]["declared"] == 903
    assert by_title["Skills"]["enumerated"] == 903
    deferred = by_title["Ferramentas MCP (carregamento adiado)"]
    assert deferred["declared"] == 933
    assert deferred["enumerated"] == 933
    mil = [i for i in deferred["items"] if "mil" in (i["annotation"] or "").lower()]
    assert len(mil) == 212
    assert any(i["annotation"] == "1,6 mil" for i in mil)


def test_classification_examples() -> None:
    report = build_report(DUMP)
    rows = {(r["group"], r["name"]): r for r in report["items"]}
    assert rows[("deferred_mcp", "plugin playwright playwright · browser_click")]["category"] == "already_native"
    assert rows[("agents", "pr-review-toolkit:code-simplifier")]["category"] == "functional_overlap"
    assert rows[("skills", "dataviz")]["category"] == "functional_overlap"
    assert rows[("deferred_mcp", "Canva · Generate Image")]["category"] == "out_of_scope"
    assert rows[("deferred_mcp", "plugin animatedwebs animatedwebs · get_account")]["category"] == "out_of_scope"


def test_report_has_one_row_per_unique_item_and_is_side_effect_free() -> None:
    before = (_digest(Path("opencode.json")), _digest(Path("federation/activated.json")))
    report = build_report(DUMP)
    after = (_digest(Path("opencode.json")), _digest(Path("federation/activated.json")))
    assert before == after
    assert len(report["items"]) == 104 + 903 + 933
    assert report["summary"]["duplicate_blocks"] == 2
    assert report["summary"]["declared_mcp_tools"] == 38
    assert report["summary"]["enumerated_mcp_tools"] == 0
    assert report["summary"]["mcp_tools_auditable"] is False
    assert report["side_effects"] == []

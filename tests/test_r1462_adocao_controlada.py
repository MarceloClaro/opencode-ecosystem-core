from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from federation.adoption_r1462 import build_search_record, write_search_record
from federation.council_pattern import CouncilPattern


ROOT = Path(__file__).resolve().parent.parent


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_search_record_covers_four_environments_without_inventing_spdx() -> None:
    record = build_search_record()
    envs = {e["environment"] for e in record["environments"]}
    assert {"claude_code", "antigravity_cli", "claude_cli", "github"} <= envs
    firecrawl = next(g for g in record["groups"] if g["group"] == "firecrawl")
    assert firecrawl["declared_license"] == "MIT"
    assert firecrawl["readme_license"] == "AGPL-3.0"
    assert firecrawl["cli_license_spdx"] is None
    assert firecrawl["reviewed_commit_has_license"] is False
    assert record["licenses_are_unambiguous"] is False


def test_adoption_dispositions_match_search_evidence() -> None:
    record = build_search_record()
    by_group = {g["group"]: g for g in record["groups"]}
    assert by_group["firecrawl"]["disposition"] == "blocked"
    assert by_group["agentic_council"]["disposition"] == "native_pattern"
    assert by_group["financial_advisors"]["disposition"] == "out_of_scope"
    assert by_group["agentic_council"]["imported_third_party_agents"] == 0
    assert by_group["agentic_council"]["imported_third_party_skills"] == 0
    assert by_group["financial_advisors"]["third_party_connectors"] == 30
    assert by_group["financial_advisors"]["maintained"] is False


def test_writing_search_record_is_side_effect_free_on_core_config() -> None:
    before = (_sha(ROOT / "opencode.json"), _sha(ROOT / "federation/activated.json"))
    path = write_search_record()
    after = (_sha(ROOT / "opencode.json"), _sha(ROOT / "federation/activated.json"))
    assert before == after
    assert path.exists()
    assert path.stat().st_size > 0


def test_council_pattern_is_native_and_records_evidence() -> None:
    pattern = CouncilPattern()
    plan = pattern.convene(
        question="Adotar crawler dedicado no Core?",
        perspectives=["architect", "skeptic", "security-auditor"],
        evidence=["SPEC-935-R1462", "R1461 shortlist"],
    )
    assert plan["mode"] == "native_pattern"
    assert plan["external_runtime_required"] is False
    assert plan["third_party_agents"] == []
    assert len(plan["rounds"]) == 2
    assert all(r["decision"] is None or r["evidence"] for r in plan["rounds"])
    assert plan["conclusion"]["auto_approved"] is False
    assert plan["conclusion"]["evidence"] == ["SPEC-935-R1462", "R1461 shortlist"]


def test_council_pattern_rejects_unknown_perspective_and_empty_question() -> None:
    pattern = CouncilPattern()
    with pytest.raises(ValueError):
        pattern.convene(question="", perspectives=["architect"], evidence=[])
    with pytest.raises(ValueError):
        pattern.convene(question="Q?", perspectives=["not-a-core-capability"], evidence=[])

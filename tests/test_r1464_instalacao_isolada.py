from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from federation.video_studio_install_r1464 import (
    EXPECTED_COMMITS,
    build_installation_record,
    write_installation_record,
)

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "external/video-studios"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_all_four_repositories_are_installed_at_pinned_commits() -> None:
    for name, commit in EXPECTED_COMMITS.items():
        path = BASE / name
        assert (path / ".git").is_dir(), f"clone ausente: {name}"
        import subprocess

        head = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True, timeout=30,
        ).stdout.strip()
        assert head == commit, (name, head, commit)


def test_installation_record_tracks_license_and_absence_of_execution() -> None:
    record = build_installation_record()
    assert len(record["repositories"]) == 4
    by_name = {item["name"]: item for item in record["repositories"]}
    assert set(by_name) == set(EXPECTED_COMMITS)
    assert all(item["installed"] for item in by_name.values())
    assert all(item["authorization_date"] == "2026-12-20" for item in by_name.values())
    assert by_name["ai-short-drama"]["spdx"] == "MIT"
    assert by_name["ViMax"]["spdx"] == "MIT"
    assert by_name["Toonflow-app"]["spdx"] == "MIT"
    assert by_name["COR-DO-SOLO"]["spdx"] == "NO_LICENSE_DETECTED"
    assert by_name["COR-DO-SOLO"]["branch"] == "master"
    assert (BASE / "COR-DO-SOLO" / "README.md").exists()
    assert (BASE / "COR-DO-SOLO" / "CITATION.cff").exists()
    assert record["scripts_executed"] == []
    assert record["package_managers_executed"] == []
    assert record["models_downloaded"] == []


def test_installation_has_no_core_config_side_effects() -> None:
    before = (_sha(ROOT / "opencode.json"), _sha(ROOT / "federation/activated.json"))
    path = write_installation_record()
    after = (_sha(ROOT / "opencode.json"), _sha(ROOT / "federation/activated.json"))
    assert before == after
    assert path.exists() and path.stat().st_size > 0


def test_no_external_capability_was_registered() -> None:
    record = build_installation_record()
    assert record["mcp_installed"] == []
    assert record["agents_registered"] == []
    assert record["skills_registered"] == []
    skills = {p.name for p in (ROOT / ".opencode/skills").iterdir() if p.is_dir()}
    for name in ("ai-short-drama", "vimax", "toonflow-app", "cor-do-solo"):
        assert name not in skills

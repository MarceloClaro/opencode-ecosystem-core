# -*- coding: utf-8 -*-
"""Pytest entrypoints para o contrato granular R1407 (ferramenta/terminal)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE_SUITE = ROOT / "tests" / "test_r1407_tool_terminal_voice.mjs"


def _run_node_case(name: str) -> None:
    result = subprocess.run(
        [
            "node",
            "--test",
            "--test-reporter=tap",
            f"--test-name-pattern=^{re.escape(name)}$",
            str(NODE_SUITE),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert result.returncode == 0, result.stdout + "\n" + result.stderr
    assert re.search(rf"(?m)^ok \d+ - {re.escape(name)}$", result.stdout), (
        f"O filtro Node não executou/aprovou o teste {name!r}:\n"
        + result.stdout
        + "\n"
        + result.stderr
    )


def test_c1_outcome_speech():
    _run_node_case("C1 completion speaks only for announced categories and never leaks payload")
    _run_node_case("C1 failure speaks even for unannounced tools with dedup")


def test_c2_configurable_cap():
    _run_node_case("C2 toolAnnouncementsPerTurn opt-in raises the cap")
    _run_node_case("C2 invalid cap falls back to two")


def test_c3_tool_names():
    _run_node_case("C3 toolNames opt-in speaks whitelisted names")
    _run_node_case("C3 unsafe names keep canonical text")


def test_c4_malformed_safety():
    _run_node_case("C4 malformed and proxied events are discarded without breaking")


def test_c5_regressions_green():
    for suite in (
        "tests/test_r1377_opencode_voice_tui.mjs",
        "tests/test_r1379_opencode_voice_tui_v2.mjs",
        "tests/test_r1395_core_progress_narration.mjs",
        "tests/test_r1397_jarvis_voice_style.mjs",
        "tests/test_r1399_voice_briefing.mjs",
        "tests/test_r1401_voice_mitigations.mjs",
        "tests/test_r1402_voice_hardening.mjs",
    ):
        result = subprocess.run(
            ["node", "--test", str(ROOT / suite)],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        assert result.returncode == 0, (
            f"Regressão {suite} falhou:\n" + result.stdout + "\n" + result.stderr
        )
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "tests/test_r1395_core_narrator.py",
            "tests/test_r1395_core_voice_narration_criteria.py",
            "tests/test_r1397_jarvis_voice_style.py",
            "tests/test_r1397_jarvis_voice_style_criteria.py",
            "tests/test_r1399_voice_briefing.py",
            "tests/test_r1399_voice_briefing_criteria.py",
            "tests/test_r1401_voice_mitigations.py",
            "tests/test_r1401_voice_mitigations_criteria.py",
            "tests/test_r1402_voice_hardening.py",
            "tests/test_r1402_voice_hardening_criteria.py",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode == 0, (
        "Regressão R1395/R1397/R1399/R1401/R1402 (pytest) falhou:\n"
        + result.stdout
        + "\n"
        + result.stderr
    )

# -*- coding: utf-8 -*-
"""Pytest entrypoints para o contrato granular R1399 (briefing de processo)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE_SUITE = ROOT / "tests" / "test_r1399_voice_briefing.mjs"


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


def test_c3_watcher_turn_counts():
    _run_node_case("C3 watcher turn counts and reset")


def test_c4_jarvis_briefing_after_consolidated():
    _run_node_case("C4 jarvis turn briefing after consolidated final")


def test_c5_discreta_silence_and_no_activity_silence():
    _run_node_case("C5 discreta silence and no activity silence")


def test_c6_regressions_green():
    for suite in (
        "tests/test_r1379_opencode_voice_tui_v2.mjs",
        "tests/test_r1377_opencode_voice_tui.mjs",
        "tests/test_r1395_core_progress_narration.mjs",
        "tests/test_r1397_jarvis_voice_style.mjs",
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
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, (
        "Regressão R1395/R1397 (pytest) falhou:\n"
        + result.stdout
        + "\n"
        + result.stderr
    )

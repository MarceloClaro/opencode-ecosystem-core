# -*- coding: utf-8 -*-
"""Pytest entrypoints para o contrato granular R1395 (narração do Core)."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE_SUITE = ROOT / "tests" / "test_r1395_core_progress_narration.mjs"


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


def test_c5_watcher_cooldown_cap_and_truncation():
    _run_node_case("C5 core progress applies cooldown, per-turn cap, and truncation")


def test_c6_watcher_silent_and_robust_lifecycle():
    _run_node_case(
        "C6 core progress is silent on missing file, skips malformed, survives restarts, stops on dispose"
    )
    _run_node_case("C6b core progress disabled never polls")
    _run_node_case("C6c default progress path resolves override and state home")


def test_c7_plugin_default_on_opt_out():
    _run_node_case("C7 core progress default enabled with opt-out and safe fallbacks")


def test_c8_r1379_r1377_regressions_green():
    for suite in (
        "tests/test_r1379_opencode_voice_tui_v2.mjs",
        "tests/test_r1377_opencode_voice_tui.mjs",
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

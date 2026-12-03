# -*- coding: utf-8 -*-
"""Pytest entrypoints para o contrato granular R1402 (endurecimento da voz)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE_SUITE = ROOT / "tests" / "test_r1402_voice_hardening.mjs"
PY_SUITE = "tests/test_r1402_voice_hardening.py"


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


def _run_python(names: list[str]) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", *[f"{PY_SUITE}::{name}" for name in names]],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, (
        "Testes Python R1402 falharam:\n" + result.stdout + "\n" + result.stderr
    )


def test_c1_abort_normalization():
    _run_node_case("C1 defaultNormalizer aborts fetch on external signal")
    _run_node_case("C1 turn start aborts in-flight normalization and skips stale speech")


def test_c2_bridge_stderr_diagnostic():
    _run_node_case("C2 bridge stderr diagnostic is sanitized and payload-free")
    _run_node_case("C2 plugin warn carries bridge diagnostic without payload")


def test_c3_visible_toast():
    _run_node_case("C3 real failure toasts fixed message once; abort stays silent")
    _run_node_case("C3 without api.ui the current flow is preserved")


def test_c4_spd_say_fallback():
    _run_python(
        [
            "test_spd_say_speak_direct_without_shell",
            "test_spd_say_unavailable_paths",
            "test_build_plan_spd_say_direct_play",
            "test_build_plan_spd_say_not_requested",
            "test_auto_chain_piper_espeak_spd_say",
            "test_auto_chain_exhausted_to_none",
            "test_cli_accepts_spd_say_and_rejects_unknown",
        ]
    )


def test_c5_bounded_sem_shell():
    _run_python(
        [
            "test_spd_say_speak_direct_without_shell",
            "test_spd_say_unavailable_paths",
        ]
    )
    # Sem shell, sem payload, sem caracteres de controle: M8 (ponte) e M6 (toast).
    _run_node_case("C2 bridge stderr diagnostic is sanitized and payload-free")
    _run_node_case("C3 real failure toasts fixed message once; abort stays silent")


def test_c6_regressions_green():
    for suite in (
        "tests/test_r1377_opencode_voice_tui.mjs",
        "tests/test_r1379_opencode_voice_tui_v2.mjs",
        "tests/test_r1395_core_progress_narration.mjs",
        "tests/test_r1397_jarvis_voice_style.mjs",
        "tests/test_r1399_voice_briefing.mjs",
        "tests/test_r1401_voice_mitigations.mjs",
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
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert result.returncode == 0, (
        "Regressão R1395/R1397/R1399/R1401 (pytest) falhou:\n"
        + result.stdout
        + "\n"
        + result.stderr
    )

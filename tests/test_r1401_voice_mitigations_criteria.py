# -*- coding: utf-8 -*-
"""Pytest entrypoints para o contrato granular R1401 (mitigações de voz)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE_SUITE = ROOT / "tests" / "test_r1401_voice_mitigations.mjs"
PY_SUITE = "tests/test_r1401_voice_mitigations.py"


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
        "Testes Python R1401 falharam:\n" + result.stdout + "\n" + result.stderr
    )


def test_c1_interruption():
    _run_node_case("C1 in-flight speech aborts silently at turn start")
    _run_node_case("C1 queued stale speech is skipped")


def test_c2_streaming():
    _run_python(
        [
            "test_stream_raw_speak_pipes_raw_pcm_without_shell",
            "test_stream_raw_speak_ffplay_branch",
            "test_stream_raw_speak_raises_without_player",
            "test_stream_raw_speak_kills_player_on_synthesis_error",
            "test_build_plan_stream_falls_back_to_wav_when_player_missing",
            "test_build_plan_streamed_plan_shape",
        ]
    )
    _run_node_case("C2 streamAudio opt-in adds --stream only when enabled")


def test_c3_fallback_engine():
    _run_python(
        [
            "test_espeak_engine_writes_valid_wav_without_shell",
            "test_espeak_engine_unavailable_paths",
            "test_build_plan_auto_piper_first",
            "test_build_plan_auto_falls_back_to_none_without_exception",
            "test_build_plan_auto_piper_then_espeak",
            "test_cli_engine_choices_and_stream_flag",
            "test_auto_explicit_engine_missing_still_raises",
        ]
    )
    _run_node_case("C3 fallbackEngine opt-in passes --engine auto")


def test_c4_normalization():
    _run_node_case("C4 normalizer applied only when enabled")


def test_c5_bounded_sem_shell():
    _run_python(
        [
            "test_stream_raw_speak_pipes_raw_pcm_without_shell",
            "test_espeak_engine_writes_valid_wav_without_shell",
        ]
    )
    _run_node_case("C5 bounded and no raw logs")


def test_c6_regressions_green():
    for suite in (
        "tests/test_r1379_opencode_voice_tui_v2.mjs",
        "tests/test_r1377_opencode_voice_tui.mjs",
        "tests/test_r1395_core_progress_narration.mjs",
        "tests/test_r1397_jarvis_voice_style.mjs",
        "tests/test_r1399_voice_briefing.mjs",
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
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, (
        "Regressão R1395/R1397/R1399 (pytest) falhou:\n"
        + result.stdout
        + "\n"
        + result.stderr
    )

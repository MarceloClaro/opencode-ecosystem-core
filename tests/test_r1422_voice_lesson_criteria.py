"""Pontes do contrato R1422 para SpecVerifier."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = str(ROOT / "tests/test_r1422_voice_lesson.mjs")


def _node_case(name):
    proc = subprocess.run(["node", "--test", "--test-reporter=tap", f"--test-name-pattern=^{re.escape(name)}$", NODE],
                          cwd=ROOT, capture_output=True, text=True, timeout=90)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert re.search(rf"(?m)^ok \d+ - {re.escape(name)}$", proc.stdout), proc.stdout


def test_c1_start_justification():
    _node_case("C1 lesson mode explains why each category starts; default unchanged")


def test_c2_outcome_justification():
    _node_case("C2 lesson mode justifies each outcome without raw output")


def test_c3_turn_trace():
    _node_case("C3 lesson mode narrates the observed turn chain at close")


def test_c4_default_and_privacy():
    _node_case("C1 lesson mode explains why each category starts; default unchanged")
    _node_case("C2 lesson mode justifies each outcome without raw output")


def test_c5_regressions():
    for suite in (
        "tests/test_r1420_voice_dossier_plus.mjs",
        "tests/test_r1416_voice_dossier.mjs",
        "tests/test_r1414_voice_session_link.mjs",
        "tests/test_r1410_voice_didactic.mjs",
        "tests/test_r1407_tool_terminal_voice.mjs",
        "tests/test_r1402_voice_hardening.mjs",
        "tests/test_r1401_voice_mitigations.mjs",
        "tests/test_r1399_voice_briefing.mjs",
        "tests/test_r1395_core_progress_narration.mjs",
        "tests/test_r1379_opencode_voice_tui_v2.mjs",
        "tests/test_r1377_opencode_voice_tui.mjs",
    ):
        proc = subprocess.run(["node", "--test", str(ROOT / suite)], cwd=ROOT, capture_output=True, text=True, timeout=120)
        assert proc.returncode == 0, suite + "\n" + proc.stdout + proc.stderr
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q",
                           "tests/test_r1420_voice_dossier_plus.py",
                           "tests/test_r1416_voice_dossier.py",
                           "tests/test_r1414_voice_session_link.py",
                           "tests/test_r1410_voice_didactic.py",
                           "tests/test_r1395_core_narrator.py",
                           "tests/test_r1399_voice_briefing.py",
                           "tests/test_r886_metacognitive_loop.py"],
                          cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert proc.returncode == 0, proc.stdout + proc.stderr

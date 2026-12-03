"""Pontes do contrato R1420 para SpecVerifier."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = str(ROOT / "tests/test_r1420_voice_dossier_plus.mjs")
PYTHON = "tests/test_r1420_voice_dossier_plus.py"


def _python_case(name):
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", f"{PYTHON}::{name}"],
                          cwd=ROOT, capture_output=True, text=True, timeout=300)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "1 passed" in proc.stdout, proc.stdout


def _node_case(name):
    proc = subprocess.run(["node", "--test", "--test-reporter=tap", f"--test-name-pattern=^{re.escape(name)}$", NODE],
                          cwd=ROOT, capture_output=True, text=True, timeout=90)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert re.search(rf"(?m)^ok \d+ - {re.escape(name)}$", proc.stdout), proc.stdout


def test_c1_payload():
    _python_case("test_payload_spec_and_safe_artifacts")


def test_c2_orchestrator():
    _python_case("test_report_completion_includes_spec_and_artifacts")


def test_c3_narrator():
    _python_case("test_narrator_propagates_spec_and_artifacts")


def test_c4_closing():
    _node_case("C4 dossier with spec and artifacts closes in six honest lines")
    _node_case("C4 without spec/artifacts keeps five lines; malformed names rejected")


def test_c5_plugin():
    _node_case("C5 plugin speaks six lines with dossier opt-in and no payload")


def test_c6_regressions():
    for suite in (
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
                           "tests/test_r1416_voice_dossier.py",
                           "tests/test_r1414_voice_session_link.py",
                           "tests/test_r1410_voice_didactic.py",
                           "tests/test_r1395_core_narrator.py",
                           "tests/test_r1399_voice_briefing.py",
                           "tests/test_r886_metacognitive_loop.py"],
                          cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert proc.returncode == 0, proc.stdout + proc.stderr

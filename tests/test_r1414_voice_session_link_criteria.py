"""Pontes do contrato R1414 para SpecVerifier."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = str(ROOT / "tests/test_r1414_voice_session_link.mjs")
PYTHON = "tests/test_r1414_voice_session_link.py"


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


def test_c1_store():
    _python_case("test_default_path_uses_xdg_state")
    _python_case("test_write_and_read_fresh_heartbeat")
    _python_case("test_read_rejects_old_corrupt_or_invalid")
    _python_case("test_write_rejects_invalid_session_and_fails_silently")


def test_c2_orchestrator_stamp():
    _python_case("test_orchestrator_stamps_origin_session")


def test_c3_narrator_propagation():
    _python_case("test_narrator_propagates_only_valid_session")


def test_c4_watcher_auto():
    _node_case("C4 auto mode follows the visible session and latest task only")


def test_c5_plugin_heartbeat():
    _node_case("C5 plugin writes heartbeat only for visible active sessions and never blocks")


def test_c6_regressions():
    for suite in (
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
                           "tests/test_r1410_voice_didactic.py",
                           "tests/test_r1410_voice_didactic_criteria.py",
                           "tests/test_r1395_core_narrator.py",
                           "tests/test_r1399_voice_briefing.py",
                           "tests/test_r886_metacognitive_loop.py"],
                          cwd=ROOT, capture_output=True, text=True, timeout=600)
    assert proc.returncode == 0, proc.stdout + proc.stderr

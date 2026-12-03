"""Pontes do contrato R1410 para SpecVerifier (sem sucesso por filtro vazio)."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = str(ROOT / "tests/test_r1410_voice_didactic.mjs")
PYTHON = "tests/test_r1410_voice_didactic.py"


def _python_case(name):
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", f"{PYTHON}::{name}"],
                          cwd=ROOT, capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "1 passed" in proc.stdout, proc.stdout


def _node_case(name):
    proc = subprocess.run(["node", "--test", "--test-reporter=tap", f"--test-name-pattern=^{re.escape(name)}$", NODE],
                          cwd=ROOT, capture_output=True, text=True, timeout=90)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert re.search(rf"(?m)^ok \d+ - {re.escape(name)}$", proc.stdout), proc.stdout


def test_c1_source_events():
    _python_case("test_guide_opt_in_and_isolated_payload")
    _python_case("test_default_narrator_does_not_emit_guide")
    _python_case("test_failed_task_never_uses_success_pool")


def test_c2_memory_evidence():
    _python_case("test_learning_code_from_persisted_next_action_only")
    _python_case("test_no_learning_when_persistence_fails_or_replay")


def test_c3_reader_boundaries():
    _node_case("C3 guide reads only correlated enums; skipped live entries still count in closing")
    _node_case("C3 no taskId/no mode is fail closed and preserves legacy watcher")
    _node_case("C3 prototype keys cannot create fictitious lessons or agent names")


def test_c4_end_to_end():
    _python_case("test_python_narrator_to_node_watcher_real_jsonl")
    _node_case("C4 didactic closing describes evidence and limits after final answer without blocking")
    _node_case("C4 pending and absent receipt never claim learning or execution")
    _node_case("C4 progress speaks only in active visible session and remains non-blocking")
    _node_case("C4 real V2 toast.show reports voice failure without payload")


def test_c5_regressions():
    for suite in (
        "tests/test_r1377_opencode_voice_tui.mjs",
        "tests/test_r1379_opencode_voice_tui_v2.mjs",
        "tests/test_r1395_core_progress_narration.mjs",
        "tests/test_r1399_voice_briefing.mjs",
        "tests/test_r1407_tool_terminal_voice.mjs",
    ):
        proc = subprocess.run(["node", "--test", str(ROOT / suite)], cwd=ROOT, capture_output=True, text=True, timeout=120)
        assert proc.returncode == 0, suite + "\n" + proc.stdout + proc.stderr
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests/test_r1395_core_narrator.py", "tests/test_r1399_voice_briefing.py", "tests/test_r886_metacognitive_loop.py"],
                          cwd=ROOT, capture_output=True, text=True, timeout=420)
    assert proc.returncode == 0, proc.stdout + proc.stderr

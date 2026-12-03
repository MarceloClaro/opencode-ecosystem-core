"""Pytest entrypoints for the granular R1379 SDD evidence contract."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from integrations import install_opencode_voice_tui as install
from integrations.opencode_voice_bridge import interpret_message

ROOT = Path(__file__).resolve().parents[1]
NODE_TEST = ROOT / "tests" / "test_r1379_opencode_voice_tui_v2.mjs"


def _run_node_case(name: str) -> None:
    result = subprocess.run(
        [
            "node",
            "--test",
            "--test-reporter=tap",
            f"--test-name-pattern=^{name}$",
            str(NODE_TEST),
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


def test_c1_v2_export_shape():
    _run_node_case("C1 default export is a V2 TUI definition")


def test_c2_v2_setup_options_greeting_cleanup():
    _run_node_case("C2 setup greets once, reads V2 options, and disposes its subscription")


def test_c3_v2_visible_progress_and_tool_announcements():
    _run_node_case("C3 uses V2 session events and limits progress to the visible session")


def test_c4_v2_final_visible_text_and_current_idle_status():
    _run_node_case("C4 speaks only the latest visible assistant text after session.idle")


def test_c5_v2_failure_retry_and_tts_are_nonfatal():
    _run_node_case("C5 V2 failures, interruption, retry, and Piper errors are safe")


def test_c6_local_piper_subprocess_contract():
    _run_node_case("C6 local Piper subprocess remains argument-safe and receives text on stdin")


def test_c7_v2_cli_config_merge_preserves_existing_settings(tmp_path):
    plugin_dir = tmp_path / "voice-plugin"
    unrelated = {"package": "@example/other-plugin", "options": {"enabled": True}}
    obsolete_local = {"package": "./voice-plugin", "options": {"old": True}}
    entry = install.voice_plugin_entry(
        plugin_dir=plugin_dir,
        python_path=tmp_path / "venv" / "bin" / "python",
        bridge_path=tmp_path / "bridge.py",
    )
    original = {
        "$schema": "https://example.test/cli.json",
        "theme": "dark",
        "plugins": [unrelated, obsolete_local],
    }

    merged = install.merge_cli_config(
        original,
        plugin_entry=entry,
        plugin_dir=plugin_dir,
        config_dir=tmp_path,
    )
    merged = install.merge_cli_config(
        merged,
        plugin_entry=entry,
        plugin_dir=plugin_dir,
        config_dir=tmp_path,
    )

    assert merged["$schema"] == original["$schema"]
    assert merged["theme"] == "dark"
    assert merged["plugins"] == [unrelated, entry]
    assert json.loads(json.dumps(original))["plugins"] == [unrelated, obsolete_local]


def test_c8_v2_raw_tool_output_stays_silent():
    _run_node_case("C8 never vocalizes raw success or failed tool outputs")


def test_c9_v2_raw_terminal_output_stays_silent():
    _run_node_case("C9 never vocalizes raw terminal output or shell metadata")


def test_c10_v2_consolidated_final_speech():
    _run_node_case("C10 speaks one consolidated final answer and marks local truncation")
    labeled = f"Consolidado final parcial: {'👨‍👩‍👧‍👦' * 4}…"
    interpreted = interpret_message(labeled, max_chars=64)
    assert interpreted["spoken_text"] == labeled
    assert interpreted["spoken_chars"] <= 64
    assert interpreted["truncated"] is False


def test_c11_v2_voice_is_nonblocking_side_channel():
    _run_node_case("C11 voice is a non-blocking side channel for core event dispatch")


def test_node_wrapper_rejects_a_pattern_that_matches_no_test(monkeypatch):
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=0,
            stdout="ℹ tests 0\nℹ pass 0\nℹ fail 0\n",
            stderr="",
        ),
    )

    with pytest.raises(AssertionError, match="não executou/aprovou"):
        _run_node_case("no test with this title")

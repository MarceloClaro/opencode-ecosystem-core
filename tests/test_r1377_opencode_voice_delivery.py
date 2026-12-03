"""Pytest gate for the R1377 Node contract, installer, and V1.19.5 smoke."""
from __future__ import annotations

import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from integrations.install_opencode_voice_tui import merge_cli_config

ROOT = Path(__file__).resolve().parents[1]
NODE_TEST = ROOT / "tests" / "test_r1377_opencode_voice_tui.mjs"
PLUGIN_DIR = ROOT / "integrations" / "opencode_voice_tui"
BRIDGE = ROOT / "integrations" / "opencode_voice_bridge.py"


def _run_node_pattern(pattern: str) -> None:
    result = subprocess.run(
        [
            "node",
            "--test",
            f"--test-name-pattern={pattern}",
            str(NODE_TEST),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert result.returncode == 0, result.stdout + "\n" + result.stderr


def test_c1_v1_tui_api_greeting_and_disposal():
    source = (PLUGIN_DIR / "tui.js").read_text(encoding="utf-8")
    assert 'export const GREETING = "Olá, professor Marcelo Claro!"' in source
    _run_node_pattern("C1")


def test_c2_observed_progress_and_visible_session_filter():
    _run_node_pattern("C2")


def test_c3_only_latest_final_assistant_text_is_spoken():
    _run_node_pattern("C3")


def test_c4_failures_are_safe_and_nonfatal():
    _run_node_pattern("C4")


def test_c5_local_piper_subprocess_and_serial_queue():
    _run_node_pattern("C5")


def test_c6_tui_config_merge_preserves_existing_settings():
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_r1377_opencode_voice_install.py", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert result.returncode == 0, result.stdout + "\n" + result.stderr


def test_c7_opencode_1195_loads_tui_plugin_without_model_prompt(tmp_path):
    opencode = shutil.which("opencode")
    script = shutil.which("script")
    if os.name != "posix" or not (opencode and script):
        pytest.skip("smoke TUI requer OpenCode, script e pseudo-terminal POSIX")

    version = subprocess.run(
        [opencode, "--version"], capture_output=True, text=True, timeout=15, check=False
    )
    if version.returncode != 0 or version.stdout.strip() != "1.19.5":
        pytest.skip("smoke vinculado ao contrato OpenCode 1.19.5")

    isolated_home = tmp_path / "home"
    isolated_home.mkdir()
    config_home = tmp_path / "config"
    xdg_data = tmp_path / "data"
    xdg_state = tmp_path / "state"
    xdg_config_dir = config_home / "opencode"
    xdg_config_dir.mkdir(parents=True)
    fake_python = tmp_path / "fake-python"
    marker = tmp_path / "voice-invoked.marker"
    fake_python.write_text(
        "#!/bin/sh\n"
        "cat >/dev/null\n"
        "printf 'voice-process-invoked\\n' >> \"$OPENCODE_VOICE_SMOKE_MARKER\"\n"
        "exit 0\n",
        encoding="utf-8",
    )
    fake_python.chmod(0o700)

    # This isolated legacy smoke validates the retained V1 tui.json adapter.
    # The installer path itself is tested against cli.json/V2 separately.
    plugin_entry = [
        str(PLUGIN_DIR.resolve()),
        {
            "python": str(fake_python),
            "bridge": str(BRIDGE),
            "projectRoot": str(ROOT),
            "voice": "faber-medium",
            "maxChars": 5000,
        },
    ]
    (xdg_config_dir / "tui.json").write_text(
        json.dumps({"plugin": [plugin_entry]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    assert plugin_entry[0] == str(PLUGIN_DIR.resolve())

    log_path = tmp_path / "tui-smoke.log"
    command = f"cd {shlex.quote(str(tmp_path))} && {shlex.quote(opencode)} --print-logs --log-level INFO"
    # Do not leak the caller's OpenCode session, config overrides, credentials,
    # or user-level XDG paths into this smoke. The plugin and all state are local.
    path_entries = dict.fromkeys(
        [str(Path(opencode).resolve().parent), str(Path(script).resolve().parent), "/usr/bin", "/bin"]
    )
    env = {
        "PATH": os.pathsep.join(path_entries),
        "HOME": str(isolated_home),
        "XDG_CONFIG_HOME": str(config_home),
        "XDG_DATA_HOME": str(xdg_data),
        "XDG_STATE_HOME": str(xdg_state),
        "OPENCODE_VOICE_SMOKE_MARKER": str(marker),
        "TERM": "xterm-256color",
    }
    for name in ("LANG", "LC_ALL", "LC_CTYPE", "TZ"):
        if name in os.environ:
            env[name] = os.environ[name]

    process = subprocess.Popen(
        [script, "-q", "-e", "-c", command, str(log_path)],
        cwd=tmp_path,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )

    deadline = time.monotonic() + 30
    while process.poll() is None and not marker.is_file() and time.monotonic() < deadline:
        time.sleep(0.1)
    marker_seen = marker.is_file()

    # The successful smoke stops immediately after the fake runner completes;
    # Ctrl-C is sent only to the PTY, never a prompt or model request.
    if process.poll() is None and process.stdin is not None:
        try:
            process.stdin.write(b"\x03")
            process.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
    try:
        returncode = process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGINT)
        except ProcessLookupError:
            pass
        try:
            returncode = process.wait(timeout=4)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            returncode = process.wait(timeout=3)
    finally:
        if process.stdin is not None:
            process.stdin.close()

    log = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    assert marker_seen, (
        "plugin TUI não concluiu o runner falso em 30 s; "
        f"returncode={returncode}; log_tail={log[-4000:]}"
    )
    assert returncode == 0, "TUI smoke deve encerrar normalmente após Ctrl-C no pseudo-terminal"
    assert marker.read_text(encoding="utf-8").splitlines() == ["voice-process-invoked"]
    assert f"loading tui config" in log
    assert str(xdg_config_dir / "tui.json") in log
    for real_config_dir in (Path.home() / ".opencode", Path.home() / ".config" / "opencode"):
        assert str(real_config_dir) not in log, "smoke leu configuração real do usuário"
    assert "failed to load tui plugins" not in log.casefold()

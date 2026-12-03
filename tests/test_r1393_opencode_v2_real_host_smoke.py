"""Auditoria local do recibo do smoke OpenCode V2 R1393.

O smoke real é executado explicitamente fora do pytest para evitar download ou
início acidental de uma TUI em execuções gerais. Estes testes validam o recibo e
os artefatos isolados; C1 executa somente ``--version`` no binário oficial.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest


ROOT = Path("/tmp/opencode/r1393-v2-real")
EXPECTED_RELEASE_SHA256 = "1bf509e8055b00693bf14d1623fd74712a7c6c107565e2acf38044944e7535d7"
EXPECTED_RELEASE_API_SHA256 = "2d2be2ea0987c89da9a291d8ef9d03e20e6bfee3799f6a21b8e54f941bfa1ff1"
EXPECTED_GLOBAL_BEFORE_SHA256 = "f9d01a8d3bb61e22a94d1a10c88ec1170968210e99706a24ddbd44054c472946"
EXPECTED_MANIFEST_SHA256 = "850645a120dd3af2d8b26752af29b22353de1ae1ae3f977cf1cb49f243a0ff5c"
EXPECTED_REGRESSION_RECEIPT_SHA256 = "01f14cca811d4b5ee2ec88c70c97008aeb0e3a174248274d114edc5f96ffbef1"
EXPECTED_GLOBAL_V1_SHA256 = "7df4e4136301f16589b0f30bf91a61380fca5f8ef22dd36570f5ebe1d4ec802c"
REPO_ROOT = Path(__file__).resolve().parents[1]


def _isolated_version_environment():
    return {
        "HOME": str(ROOT / "home"),
        "XDG_CONFIG_HOME": str(ROOT / "xdg/config"),
        "XDG_DATA_HOME": str(ROOT / "xdg/data"),
        "XDG_STATE_HOME": str(ROOT / "xdg/state"),
        "XDG_CACHE_HOME": str(ROOT / "xdg/cache"),
        "TMPDIR": str(ROOT / "tmp"),
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "TERM": "xterm-256color",
        "LANG": "C.UTF-8",
    }


@pytest.fixture(scope="module")
def manifest():
    path = ROOT / "host-smoke-manifest.json"
    if not path.is_file():
        pytest.skip("recibo local do smoke OpenCode V2 R1393 indisponível")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == EXPECTED_MANIFEST_SHA256
    return json.loads(path.read_text(encoding="utf-8"))


def test_release_bundle_and_binary_identity(manifest):
    archive = ROOT / "download" / "opencode-linux-x64.tar.gz"
    binary = ROOT / "opencode"
    release_api_path = ROOT / "release-v2.4.3.json"
    assert archive.is_file() and binary.is_file()
    assert hashlib.sha256(release_api_path.read_bytes()).hexdigest() == EXPECTED_RELEASE_API_SHA256
    release = json.loads(release_api_path.read_text(encoding="utf-8"))
    assert release["tag_name"] == "v2.4.3"
    assert release["html_url"] == "https://github.com/anomalyco/opencode/releases/tag/v2.4.3"
    asset = next(item for item in release["assets"] if item["name"] == archive.name)
    assert asset["digest"] == f"sha256:{EXPECTED_RELEASE_SHA256}"
    assert asset["browser_download_url"] == manifest["release"]["source"]
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert digest == EXPECTED_RELEASE_SHA256
    assert manifest["release"]["repository"] == "anomalyco/opencode"
    assert manifest["release"]["tag"] == "v2.4.3"
    assert manifest["release"]["source"].endswith("/v2.4.3/opencode-linux-x64.tar.gz")
    assert manifest["release"]["archive_path"] == str(archive)
    assert manifest["release"]["binary_path"] == str(binary)
    assert manifest["release"]["archive_sha256"] == digest
    assert manifest["release"]["archive_size_bytes"] == archive.stat().st_size
    assert manifest["release"]["version"] == "2.4.3"
    assert hashlib.sha256(binary.read_bytes()).hexdigest() == manifest["release"]["binary_sha256"]
    with tempfile.TemporaryDirectory(prefix="r1393-version-check-", dir="/tmp/opencode") as scratch:
        env = _isolated_version_environment()
        for key in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "TMPDIR"):
            env[key] = str(Path(scratch) / key.lower())
        result = subprocess.run(
            [str(binary), "--version"],
            check=False,
            capture_output=True,
            text=True,
            env=env,
            timeout=20,
        )
    assert result.returncode == 0
    assert result.stdout.strip() == "opencode v2.4.3"


def test_real_host_launch_was_isolated_and_promptless(manifest):
    host = manifest["host_execution"]
    assert host["status"] == "plugin_greeting_captured"
    assert host["returncode"] == 0
    assert host["standalone"] is True
    assert host["pseudo_terminal"] is True
    assert host["environment_isolated"] is True
    assert host["prompt_sent"] is False
    assert host["command"] == [
        str(ROOT / "opencode"),
        "--standalone",
        "--print-logs",
        "--log-level",
        "debug",
        str(ROOT / "project"),
    ]
    assert host["input_bytes_sent"] == ["03"]
    assert host["selective_log_markers"] == ["stage=read", "stage=setup"]
    assert host["raw_terminal_output_vocalized"] is False
    expected_roots = {
        "HOME": ROOT / "home",
        "XDG_CONFIG_HOME": ROOT / "xdg/config",
        "XDG_DATA_HOME": ROOT / "xdg/data",
        "XDG_STATE_HOME": ROOT / "xdg/state",
        "XDG_CACHE_HOME": ROOT / "xdg/cache",
        "TMPDIR": ROOT / "tmp",
    }
    for key, expected in expected_roots.items():
        assert Path(host["environment_roots"][key]).resolve() == expected.resolve()
        assert expected.is_dir()
    assert host["environment_keys"] == [
        "HOME",
        "LANG",
        "NO_COLOR",
        "OPENCODE_CLI_CONFIG_CONTENT",
        "OPENCODE_V2_SPEECH_CAPTURE",
        "PATH",
        "TERM",
        "TMPDIR",
        "XDG_CACHE_HOME",
        "XDG_CONFIG_HOME",
        "XDG_DATA_HOME",
        "XDG_STATE_HOME",
    ]
    capture_path = ROOT / "speech-capture.jsonl"
    records = [json.loads(line) for line in capture_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(records) == 1
    assert records[0]["environment_keys"] == host["child_environment_keys"]
    assert set(host["environment_keys"]).issubset(records[0]["environment_keys"])
    assert set(records[0]["environment_keys"]) - set(host["environment_keys"]) == {
        "NO_PROXY",
        "OPENCODE_PRINT_LOGS",
        "no_proxy",
    }
    assert not {
        "OPENAI_API_KEY",
        "OPENCODE_API_KEY",
        "OPENCODE_ZEN_API_KEY",
        "ANTHROPIC_API_KEY",
    }.intersection(records[0]["environment_keys"])
    assert records[0]["cli_config_content_sha256"] == host["cli_config_content_sha256"]
    assert records[0]["capture_path_env"] == host["capture_environment_path"]
    config = json.loads(host["cli_config_content"])
    assert set(config) == {"$schema", "plugins"}
    assert len(config["plugins"]) == 1
    assert config["plugins"][0]["package"] == host["plugin_package"]
    assert config["plugins"][0]["options"] == host["plugin_options"]


def test_real_host_loaded_plugin_and_delivered_only_greeting(manifest):
    host = manifest["host_execution"]
    capture_path = ROOT / "speech-capture.jsonl"
    assert hashlib.sha256(capture_path.read_bytes()).hexdigest() == host["capture_sha256"]
    pty_log = ROOT / "host-pty.log"
    assert pty_log.stat().st_size == host["pty_log_size_bytes"]
    assert hashlib.sha256(pty_log.read_bytes()).hexdigest() == host["pty_log_sha256"]
    lines = pty_log.read_text(encoding="utf-8", errors="replace").splitlines()
    plugin_package = Path(host["plugin_package"]).resolve()
    assert plugin_package == (REPO_ROOT / "integrations/opencode_voice_tui").resolve()
    tui_entrypoint = (plugin_package / "tui.js").as_posix()
    assert any(
        "stage=read" in line and "entrypoint=" in line and tui_entrypoint in line
        for line in lines
    )
    assert any(
        "stage=setup" in line
        and "plugin=marceloclaro.voice-tui" in line
        and "plugin operation completed" in line
        for line in lines
    )
    records = [
        json.loads(line)
        for line in capture_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(records) == 1
    source = (REPO_ROOT / "integrations/opencode_voice_tui/tui.js").read_text(encoding="utf-8")
    greeting_match = re.search(r'^export const GREETING = "([^"]+)"$', source, re.MULTILINE)
    assert greeting_match is not None
    assert records[0]["stdin"] == greeting_match.group(1)
    stub_path = (ROOT / "bridge-capture.py").resolve()
    assert records[0]["stub_path"] == str(stub_path)
    assert host["stub_path"] == manifest["plugin_source"]["bridge_stub_path"] == str(stub_path)
    assert records[0]["argv"] == [
        host["bridge_path"],
        "--stdin",
        "--engine",
        "piper",
        "--voice",
        "faber-medium",
        "--max-chars",
        "5000",
        "--out",
        records[0]["synthetic_output_path"],
    ]
    output_path = Path(records[0]["synthetic_output_path"]).resolve()
    assert output_path.is_relative_to((ROOT / "tmp").resolve())
    assert not output_path.exists(), "o TUI deve remover o artefato sintético do stub"
    assert host["capture_record_count"] == 1
    assert host["captured_texts"] == [records[0]["stdin"]]
    assert records[0]["stub_path"] != records[0]["argv"][0]
    assert records[0]["cwd"] == str((ROOT / "project").resolve())
    assert output_path.name.startswith(f"voice-{host['host_pid']}-")
    config_text = host["cli_config_content"]
    assert hashlib.sha256(config_text.encode("utf-8")).hexdigest() == host["cli_config_content_sha256"]
    config = json.loads(config_text)
    plugin_entry = config["plugins"][0]
    assert plugin_entry["package"] == str(plugin_package)
    assert plugin_entry["options"]["python"] == str(stub_path)
    assert plugin_entry["options"]["bridge"] == host["bridge_path"]
    assert plugin_entry["options"]["projectRoot"] == str((ROOT / "project").resolve())
    assert plugin_entry["options"] == host["plugin_options"]
    assert host["capture_environment_path"] == str(capture_path)
    temp_output_dir = ROOT / "tmp/opencode"
    assert temp_output_dir.is_dir()
    assert not list(temp_output_dir.glob("*.wav"))
    assert manifest["plugin_source"]["package_json_sha256"] == hashlib.sha256(
        (REPO_ROOT / "integrations/opencode_voice_tui/package.json").read_bytes()
    ).hexdigest()
    assert manifest["plugin_source"]["tui_js_sha256"] == hashlib.sha256(
        (REPO_ROOT / "integrations/opencode_voice_tui/tui.js").read_bytes()
    ).hexdigest()
    assert manifest["plugin_source"]["bridge_stub_sha256"] == hashlib.sha256(
        (ROOT / "bridge-capture.py").read_bytes()
    ).hexdigest()


def test_global_v1_install_and_existing_service_remained_untouched(manifest):
    before = manifest["global_state"]["before"]
    after = manifest["global_state"]["after"]
    assert before == after
    assert before["global_binary"]["version"] == "1.19.5"
    assert before["global_binary"]["sha256"] == EXPECTED_GLOBAL_V1_SHA256
    assert before["global_cli_json"]["exists"] is True
    assert before["global_tui_json"]["exists"] is True
    for name in ("global_binary", "global_cli_json", "global_tui_json"):
        assert before[name]["sha256"] == after[name]["sha256"]
    baseline_path = ROOT / "global-before-final.json"
    assert hashlib.sha256(baseline_path.read_bytes()).hexdigest() == EXPECTED_GLOBAL_BEFORE_SHA256
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    assert baseline["global_state"] == before
    assert baseline["service"] == manifest["preexisting_service"]["before"]
    before_time = baseline["captured_at_utc"]
    host = manifest["host_execution"]
    after_time = manifest["global_state"]["after_captured_at_utc"]
    assert before_time < host["started_at_utc"] < host["completed_at_utc"] < after_time
    global_paths = manifest["global_paths"]
    assert global_paths["global_binary"] == "/usr/local/bin/opencode"
    assert global_paths["global_cli_json"] == str(Path.home() / ".config/opencode/cli.json")
    assert global_paths["global_tui_json"] == str(Path.home() / ".config/opencode/tui.json")
    global_binary = Path(global_paths["global_binary"])
    assert hashlib.sha256(global_binary.read_bytes()).hexdigest() == EXPECTED_GLOBAL_V1_SHA256
    global_version = subprocess.run(
        [str(global_binary), "--version"],
        check=False,
        capture_output=True,
        text=True,
        env=_isolated_version_environment(),
        timeout=20,
    )
    assert global_version.returncode == 0
    assert global_version.stdout.strip() == "1.19.5"
    for name, path in (
        ("global_cli_json", Path(global_paths["global_cli_json"])),
        ("global_tui_json", Path(global_paths["global_tui_json"])),
    ):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == after[name]["sha256"]
        stat = path.stat()
        assert stat.st_size == after[name]["size"]
        assert stat.st_mtime_ns == after[name]["mtime_ns"]
        assert stat.st_ino == after[name]["inode"]
    service = manifest["preexisting_service"]
    assert service["pid"] == 848
    assert service["before"] == service["after"]
    assert service["before"]["alive"] is True
    assert "opencode-2.2.7/opencode serve --service" in service["command"]
    proc = Path(f"/proc/{service['pid']}")
    assert proc.exists()
    stat = proc.joinpath("stat").read_text(encoding="utf-8")
    fields = stat[stat.rfind(")") + 2 :].split()
    assert fields[19] == service["after"]["starttime_ticks"]
    live_command = proc.joinpath("cmdline").read_bytes().replace(b"\0", b" ").decode().strip()
    assert live_command == service["command"]


def test_r1379_regression_suites_have_a_separate_sanitized_receipt():
    path = ROOT / "regression-test-result.json"
    if not path.is_file():
        pytest.skip("recibo local das regressões R1377/R1379 indisponível")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == EXPECTED_REGRESSION_RECEIPT_SHA256
    receipt = json.loads(path.read_text(encoding="utf-8"))
    assert receipt["raw_test_output_persisted"] is False
    assert not (ROOT / "regression-output.log").exists()
    assert receipt["results"] == {
        "node_v2": {"returncode": 0, "tests": 10, "passed": 10, "failed": 0},
        "node_v1": {"returncode": 0, "tests": 8, "passed": 8, "failed": 0},
        "pytest": {"returncode": 0, "passed": 32, "failed": 0},
    }
    for filename, digest in receipt["test_source_sha256"].items():
        assert hashlib.sha256((REPO_ROOT / filename).read_bytes()).hexdigest() == digest

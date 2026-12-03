"""R1386: BrowserBridge fail-closed checks and isolated runtime contract."""
import json
from pathlib import Path
import shutil

import pytest


EXPECTED_INTEGRITY = (
    "sha512-oNcl+Ae2/IAjhfPeP46BfIkSakfmprY+aOtkv5MjrQ4lPav4/"
    "yNtPhL0iq8SlIM90oApWgBDUxaNKvktazUKOg=="
)


def _fake_runtime(tmp_path, monkeypatch, missing_module=None):
    from integrations import browser_bridge

    home = tmp_path / "playwright-mcp"
    node = tmp_path / "node"
    node.write_text("#!/bin/sh\nexit 0\n")
    node.chmod(0o755)
    package = home / "node_modules/@playwright/mcp"
    package.mkdir(parents=True)
    (package / "package.json").write_text(json.dumps({
        "name": "@playwright/mcp", "version": "0.0.83", "license": "Apache-2.0"
    }))
    (package / "cli.js").write_text("// isolated test fixture\n")
    chromium = home / "browsers/chromium-1252/chrome-linux64/chrome"
    chromium.parent.mkdir(parents=True)
    chromium.write_text("test fixture; never executed\n")
    chromium.chmod(0o755)

    monkeypatch.setenv("CORE_BROWSER_HOME", str(home))
    monkeypatch.setenv("CORE_BROWSER_NODE_BIN", str(node))
    original_find_spec = browser_bridge.importlib.util.find_spec

    def find_spec(name, *args, **kwargs):
        if name == missing_module:
            return None
        if name in {"mcp", "anyio", "sniffio"}:
            return object()
        return original_find_spec(name, *args, **kwargs)

    monkeypatch.setattr(browser_bridge.importlib.util, "find_spec", find_spec)
    return browser_bridge.BrowserBridge(tmp_path), home, node, chromium


@pytest.mark.parametrize("missing_module, label", [
    ("mcp", "sdk mcp python"),
    ("anyio", "anyio python"),
    ("sniffio", "sniffio python"),
])
def test_status_fails_closed_when_action_dependency_is_missing(
    tmp_path, monkeypatch, missing_module, label
):
    instance, _, _, _ = _fake_runtime(
        tmp_path, monkeypatch, missing_module=missing_module
    )

    result = instance.status()

    assert result["status"] == "unavailable"
    assert result["available"] is False
    assert label in result["error"].lower()
    assert result["browser_executed"] is False


def test_status_checks_isolated_paths_without_launching(tmp_path, monkeypatch):
    instance, home, node, chromium = _fake_runtime(tmp_path, monkeypatch)
    before = chromium.read_bytes()

    result = instance.status()

    assert result["status"] == "completed", result["error"]
    assert result["available"] is True
    assert result["verification"] == "installation_only"
    assert result["browser_executed"] is False
    assert result["provenance"]["version"] == "0.0.83"
    assert Path(result["runtime"]["home"]) == home.resolve()
    assert Path(result["runtime"]["launcher"]).is_file()
    assert Path(result["runtime"]["node"]).resolve() == node.resolve()
    assert Path(result["runtime"]["browser"]).resolve() == chromium.resolve()
    assert chromium.read_bytes() == before


def test_installed_runtime_matches_pinned_package_when_provisioned(monkeypatch):
    """Acceptance check for this host; clean CI environments may skip it."""
    from integrations import browser_bridge

    home = Path.home() / ".local/share/opencode-core/playwright-mcp"
    package = home / "node_modules/@playwright/mcp/package.json"
    lockfile = home / "package-lock.json"
    node = Path(shutil.which("node") or "/absent-node")
    if not package.is_file() or not lockfile.is_file() or not node.is_file():
        pytest.skip("Runtime Playwright host-local não está provisionado")

    monkeypatch.setenv("CORE_BROWSER_HOME", str(home))
    monkeypatch.setenv("CORE_BROWSER_NODE_BIN", str(node))
    original_find_spec = browser_bridge.importlib.util.find_spec
    monkeypatch.setattr(
        browser_bridge.importlib.util,
        "find_spec",
        lambda name, *args, **kwargs: object()
        if name in {"mcp", "anyio", "sniffio"}
        else original_find_spec(name, *args, **kwargs),
    )

    result = browser_bridge.BrowserBridge(Path(__file__).resolve().parents[1]).status()
    metadata = json.loads(package.read_text())
    lock = json.loads(lockfile.read_text())
    locked = lock["packages"]["node_modules/@playwright/mcp"]

    assert result["status"] == "completed", result["error"]
    assert result["browser_executed"] is False
    assert metadata["name"] == "@playwright/mcp"
    assert metadata["version"] == "0.0.83"
    assert locked["version"] == "0.0.83"
    assert locked["integrity"] == EXPECTED_INTEGRITY
    requirements = (Path(__file__).resolve().parents[1] / "requirements.txt").read_text()
    assert "anyio==4.16.0" in requirements
    assert "sniffio==1.3.1" in requirements

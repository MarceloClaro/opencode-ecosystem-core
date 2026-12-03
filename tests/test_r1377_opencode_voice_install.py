import json

import pytest

from integrations.install_opencode_voice_tui import (
    configure,
    default_config_path,
    merge_cli_config,
    voice_plugin_entry,
)


def test_c6_default_path_targets_global_v2_cli_config(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    assert default_config_path() == tmp_path / "xdg" / "opencode" / "cli.json"


def test_c6_merge_preserves_existing_cli_settings_and_plugins(tmp_path):
    plugin_dir = tmp_path / "voice-plugin"
    other_plugin = {"package": "@example/other-plugin", "options": {"enabled": True}}
    existing = {
        "$schema": "https://example.test/cli.json",
        "theme": "custom",
        "keybinds": {"leader": "ctrl+x"},
        "plugins": ["opencode.example", other_plugin],
    }
    entry = {
        "package": str(plugin_dir.resolve()),
        "options": {"voice": "faber-medium"},
    }

    result = merge_cli_config(existing, plugin_dir=plugin_dir, plugin_entry=entry)

    assert result["$schema"] == existing["$schema"]
    assert result["theme"] == existing["theme"]
    assert result["keybinds"] == existing["keybinds"]
    assert result["plugins"][:2] == ["opencode.example", other_plugin]
    assert result["plugins"][2] == entry


def test_c6_merge_is_idempotent_for_same_local_plugin(tmp_path):
    plugin_dir = tmp_path / "voice-plugin"
    existing = {"plugins": [
        {"package": str(plugin_dir), "options": {"voice": "old"}},
        "opencode.example",
        str(plugin_dir),
    ]}
    entry = voice_plugin_entry(
        plugin_dir=plugin_dir,
        python_path=tmp_path / "python",
        bridge_path=tmp_path / "bridge.py",
    )

    result = merge_cli_config(existing, plugin_dir=plugin_dir, plugin_entry=entry)
    result = merge_cli_config(result, plugin_dir=plugin_dir, plugin_entry=entry)

    assert result["plugins"].count(entry) == 1
    assert "opencode.example" in result["plugins"]
    assert len(result["plugins"]) == 2
    assert entry["package"] == str(plugin_dir.resolve())
    assert entry["options"]["python"] == str((tmp_path / "python").absolute())
    assert entry["options"]["bridge"] == str((tmp_path / "bridge.py").resolve())


def test_c6_entry_preserves_a_virtualenv_python_symlink(tmp_path):
    venv_bin = tmp_path / "venv" / "bin"
    venv_bin.mkdir(parents=True)
    interpreter = tmp_path / "python3"
    interpreter.touch()
    python_link = venv_bin / "python"
    python_link.symlink_to(interpreter)

    entry = voice_plugin_entry(
        plugin_dir=tmp_path / "plugin",
        python_path=python_link,
        bridge_path=tmp_path / "bridge.py",
    )

    assert entry["options"]["python"] == str(python_link.absolute())


def test_c6_configure_writes_valid_cli_json_and_keeps_original_mode(tmp_path):
    config = tmp_path / "cli.json"
    config.write_text(json.dumps({"theme": "dark", "plugins": ["existing"]}), encoding="utf-8")
    config.chmod(0o640)

    result = configure(config, apply=True)

    written = json.loads(config.read_text(encoding="utf-8"))
    assert written == result
    assert written["theme"] == "dark"
    assert written["plugins"][0] == "existing"
    assert (config.stat().st_mode & 0o777) == 0o640
    assert len(written["plugins"]) == 2


def test_c6_malformed_config_is_not_overwritten(tmp_path):
    config = tmp_path / "cli.json"
    original = '{"theme": /* broken */}'
    config.write_text(original, encoding="utf-8")

    with pytest.raises(ValueError, match="Não foi possível ler cli.json"):
        configure(config, apply=True)

    assert config.read_text(encoding="utf-8") == original


def test_c6_invalid_plugin_type_is_rejected_without_mutation():
    existing = {"theme": "dark", "plugins": "not-a-list"}
    before = json.loads(json.dumps(existing))

    with pytest.raises(ValueError, match="deve ser uma lista"):
        merge_cli_config(existing)

    assert existing == before

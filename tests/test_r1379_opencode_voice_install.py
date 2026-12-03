import json

import pytest

from integrations import install_opencode_voice_tui as install


def test_c7_default_path_targets_global_v2_cli_config(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    assert install.default_config_path() == tmp_path / "xdg" / "opencode" / "cli.json"


def test_c7_v2_plugin_entry_uses_package_options_object(tmp_path):
    entry = install.voice_plugin_entry(
        plugin_dir=tmp_path / "voice-plugin",
        python_path=tmp_path / "venv" / "bin" / "python",
        bridge_path=tmp_path / "bridge.py",
    )

    assert entry["package"] == str((tmp_path / "voice-plugin").resolve())
    assert entry["options"]["python"] == str((tmp_path / "venv" / "bin" / "python").absolute())
    assert entry["options"]["bridge"] == str((tmp_path / "bridge.py").resolve())
    assert entry["options"]["voice"] == "faber-medium"


def test_c7_cli_config_merge_preserves_unrelated_plugins_and_is_idempotent(tmp_path):
    plugin_dir = tmp_path / "voice-plugin"
    unrelated = {"package": "@example/other-plugin", "options": {"enabled": True}}
    existing_entry = {
        "package": str(plugin_dir),
        "options": {"voice": "old-voice", "custom": "preserve only for replacement?"},
    }
    entry = install.voice_plugin_entry(
        plugin_dir=plugin_dir,
        python_path=tmp_path / "python",
        bridge_path=tmp_path / "bridge.py",
    )
    existing = {"$schema": "https://example.test/cli.json", "theme": "dark", "plugins": [unrelated, existing_entry]}

    result = install.merge_cli_config(existing, plugin_entry=entry, plugin_dir=plugin_dir)
    result = install.merge_cli_config(result, plugin_entry=entry, plugin_dir=plugin_dir)

    assert result["$schema"] == existing["$schema"]
    assert result["theme"] == "dark"
    assert result["plugins"] == [unrelated, entry]


def test_c7_cli_config_relative_plugin_paths_resolve_from_config_directory(tmp_path):
    config_dir = tmp_path / "config" / "opencode"
    plugin_dir = config_dir / "voice-plugin"
    existing = {
        "plugins": [
            {"package": "./voice-plugin", "options": {"old": True}},
            "@example/other-plugin",
        ]
    }
    replacement = install.voice_plugin_entry(
        plugin_dir=plugin_dir,
        python_path=tmp_path / "python",
        bridge_path=tmp_path / "bridge.py",
    )

    result = install.merge_cli_config(
        existing,
        plugin_entry=replacement,
        plugin_dir=plugin_dir,
        config_dir=config_dir,
    )

    assert result["plugins"] == ["@example/other-plugin", replacement]


def test_c7_malformed_cli_config_is_not_overwritten(tmp_path):
    config = tmp_path / "cli.json"
    original = '{"plugins": /* broken */}'
    config.write_text(original, encoding="utf-8")

    with pytest.raises(ValueError, match="Não foi possível ler cli.json"):
        install.configure(config, apply=True)

    assert config.read_text(encoding="utf-8") == original


def test_c7_invalid_plugins_type_is_rejected_without_mutation():
    existing = {"theme": "dark", "plugins": "not-a-list"}
    before = json.loads(json.dumps(existing))

    with pytest.raises(ValueError, match="deve ser uma lista"):
        install.merge_cli_config(existing)

    assert existing == before

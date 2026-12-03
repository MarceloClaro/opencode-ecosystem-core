"""Configura explicitamente o plugin Piper no CLI/TUI V2 do OpenCode."""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_DIR = ROOT / "integrations" / "opencode_voice_tui"
BRIDGE_PATH = ROOT / "integrations" / "opencode_voice_bridge.py"
PYTHON_PATH = ROOT / ".venv" / "bin" / "python"


def default_config_path() -> Path:
    """Return the global V2 CLI config path, honoring XDG_CONFIG_HOME."""
    config_home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return config_home / "opencode" / "cli.json"


def _plugin_spec(entry: Any) -> Any:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict) and isinstance(entry.get("package"), str):
        return entry["package"]
    return None


def _same_local_path(value: Any, target: Path, *, config_dir: Path | None = None) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        raw = unquote(parsed.path) if parsed.scheme == "file" else value
        candidate = Path(raw).expanduser()
        if not candidate.is_absolute():
            candidate = (config_dir or Path.cwd()) / candidate
        return candidate.resolve() == target.resolve()
    except (OSError, RuntimeError, ValueError):
        return False


def voice_plugin_entry(
    *,
    plugin_dir: Path = PLUGIN_DIR,
    python_path: Path = PYTHON_PATH,
    bridge_path: Path = BRIDGE_PATH,
    voice: str = "faber-medium",
    max_chars: int = 5000,
) -> dict[str, Any]:
    """Create the V2 package/options object for a local TUI-only plugin."""
    return {
        "package": str(plugin_dir.resolve()),
        "options": {
            # Preserve a virtualenv's python symlink; resolving it may escape the venv.
            "python": str(python_path.expanduser().absolute()),
            "bridge": str(bridge_path.resolve()),
            "projectRoot": str(ROOT.resolve()),
            "voice": voice,
            "maxChars": max_chars,
        },
    }


def merge_cli_config(
    existing: dict[str, Any],
    *,
    plugin_entry: dict[str, Any] | None = None,
    plugin_dir: Path = PLUGIN_DIR,
    config_dir: Path | None = None,
) -> dict[str, Any]:
    """Add/replace this V2 local plugin without changing unrelated CLI settings."""
    if not isinstance(existing, dict):
        raise ValueError("cli.json deve conter um objeto JSON.")
    current_plugins = existing.get("plugins", [])
    if not isinstance(current_plugins, list):
        raise ValueError("A chave 'plugins' de cli.json deve ser uma lista.")

    target = plugin_dir.resolve()
    retained = [
        item for item in current_plugins
        if not _same_local_path(_plugin_spec(item), target, config_dir=config_dir)
    ]
    entry = plugin_entry if plugin_entry is not None else voice_plugin_entry(plugin_dir=target)
    updated = dict(existing)
    updated["plugins"] = [*retained, entry]
    return updated


def write_config_atomic(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary_name, mode)
        os.replace(temporary_name, path)
    except Exception:
        try:
            os.unlink(temporary_name)
        except OSError:
            pass
        raise


def configure(path: Path, *, apply: bool) -> dict[str, Any]:
    if path.exists():
        try:
            current = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(f"Não foi possível ler cli.json sem perda: {exc}") from exc
    else:
        current = {}
    updated = merge_cli_config(current, config_dir=path.parent)
    if apply:
        write_config_atomic(path, updated)
    return updated


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=default_config_path())
    parser.add_argument(
        "--apply", action="store_true",
        help="grava cli.json atomicamente; sem esta opção, apenas mostra o plano",
    )
    args = parser.parse_args(argv)
    try:
        updated = configure(args.config, apply=args.apply)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({
        "applied": args.apply,
        "config": str(args.config),
        "plugin": updated["plugins"][-1],
        "existing_keys_preserved": True,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

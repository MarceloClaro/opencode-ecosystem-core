"""R1333: CLI offline do kit de câmeras; sem rede e sem segredo gravado."""
import importlib.util
import json
import os
import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "projects" / "camera_kit" / "src"
MODULE = "camera_kit.cli"


def cli_module():
    if str(SRC) not in sys.path:
        sys.path.insert(0, str(SRC))
    try:
        spec = importlib.util.find_spec(MODULE)
    except ModuleNotFoundError:
        spec = None
    assert spec is not None, "CLI do kit de câmeras ausente (SPEC-935-R1333)"
    return importlib.import_module(MODULE)


def config_for(tmp_path, *, names=("portao", "quintal"), env_names=None):
    env_names = env_names or [f"R1333_PASS_{i}" for i in range(len(names))]
    cameras = []
    for index, name in enumerate(names):
        cameras.append(
            {
                "name": name,
                "host": f"192.0.2.{10 + index}",
                "port": 554,
                "path": "Streaming/Channels/101",
                "username": "viewer",
                "secret_env": env_names[index],
            }
        )
    path = tmp_path / "cameras.json"
    path.write_text(json.dumps({"cameras": cameras}), encoding="utf-8")
    return path, env_names


def test_cli_generates_artifacts_without_secrets(tmp_path, monkeypatch):
    cli = cli_module()
    config, env_names = config_for(tmp_path)
    for name in env_names:
        monkeypatch.setenv(name, "senha-ficticia-r1333")
    out = tmp_path / "out"
    assert cli.main(["--config", str(config), "--out", str(out)]) == 0

    yaml_text = (out / "mediamtx.yml").read_text(encoding="utf-8")
    assert "apiAddress: 127.0.0.1:9997" in yaml_text
    assert "  portao:" in yaml_text and "  quintal:" in yaml_text
    assert "senha-ficticia-r1333" not in yaml_text

    env_path = out / "mediamtx.env"
    body = env_path.read_text(encoding="utf-8")
    assert "MTX_PATHS_PORTAO_SOURCE=" in body
    assert "MTX_PATHS_QUINTAL_SOURCE=" in body
    assert os.stat(env_path).st_mode & 0o077 == 0

    html = (out / "viewer.html").read_text(encoding="utf-8")
    assert 'src="http://127.0.0.1:8889/portao"' in html
    assert "senha-ficticia-r1333" not in html


def test_cli_fails_closed_on_missing_secret(tmp_path, monkeypatch, capsys):
    cli = cli_module()
    config, env_names = config_for(tmp_path)
    for name in env_names:
        monkeypatch.delenv(name, raising=False)
    assert cli.main(["--config", str(config), "--out", str(tmp_path / "out")]) != 0
    stream = capsys.readouterr()
    captured = stream.out + stream.err
    assert env_names[0] in captured
    assert "rtsp://" not in captured


def test_cli_is_idempotent(tmp_path, monkeypatch):
    cli = cli_module()
    config, env_names = config_for(tmp_path)
    for name in env_names:
        monkeypatch.setenv(name, "valor-r1333")
    out = tmp_path / "out"
    for _ in range(2):
        assert cli.main(["--config", str(config), "--out", str(out)]) == 0
    body = (out / "mediamtx.env").read_text(encoding="utf-8")
    assert body.count("MTX_PATHS_PORTAO_SOURCE=") == 1
    assert body.count("MTX_PATHS_QUINTAL_SOURCE=") == 1


def test_cli_rejects_invalid_camera_config(tmp_path, monkeypatch):
    cli = cli_module()
    config, env_names = config_for(tmp_path, names=("portao", "portao"))
    for name in env_names:
        monkeypatch.setenv(name, "valor-r1333")
    assert cli.main(["--config", str(config), "--out", str(tmp_path / "out")]) != 0


def test_cli_report_is_redacted_and_offline(tmp_path, monkeypatch):
    cli = cli_module()
    config, env_names = config_for(tmp_path)
    for name in env_names:
        monkeypatch.setenv(name, "segredo-invisivel-r1333")

    def blocked(*args, **kwargs):
        raise AssertionError("CLI tentou abrir socket")

    monkeypatch.setattr(socket, "socket", blocked)
    out = tmp_path / "out"
    assert cli.main(["--config", str(config), "--out", str(out)]) == 0
    report_text = (out / "report.json").read_text(encoding="utf-8")
    assert "segredo-invisivel-r1333" not in report_text
    report = json.loads(report_text)
    assert report["secrets"] == "redacted"
    assert report["network"] == "none"
    assert [camera["name"] for camera in report["cameras"]] == ["portao", "quintal"]

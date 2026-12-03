"""R1329: adaptador MediaMTX offline; sem câmera real, rede ou convite Yoosee."""
import importlib
import importlib.util
import json
import os
from pathlib import Path
import urllib.error

import pytest

MODULE = "integrations.mediamtx_adapter"


def adapter():
    spec = importlib.util.find_spec(MODULE)
    assert spec is not None, "adaptador MediaMTX ausente (SPEC-935-R1329)"
    return importlib.import_module(MODULE)


class _Response:
    def __init__(self, status, payload):
        self.status = status
        self._body = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self._body


class _FakeOpener:
    def __init__(self, status=200, payload=None, error=None):
        self.status = status
        self.payload = payload or {}
        self.error = error
        self.request = None
        self.timeout = None

    def open(self, request, timeout=None):
        self.request = request
        self.timeout = timeout
        if self.error is not None:
            raise self.error
        return _Response(self.status, self.payload)


def test_config_is_generated_without_credentials_and_loopback_api():
    mod = adapter()
    secret = "segredo-ficticio-r1329"
    camera = mod.CameraSource(
        name="portao",
        host="192.0.2.10",
        port=554,
        path="Streaming/Channels/101",
        username="viewer",
        password_ref=mod.SecretRef(env="R1329_CAMERA_PASS"),
    )

    rendered = mod.render_config([camera], environ={"R1329_CAMERA_PASS": secret})

    text = rendered.yaml_text
    assert "apiAddress: 127.0.0.1:9997" in text
    assert "webrtc: true" in text
    assert "paths:" in text and "  portao:" in text
    assert "source: publisher" in text
    assert "rtspTransport: tcp" in text
    for off in ("hls: false", "rtmp: false", "srt: false", "moq: false",
                "playback: false", "pprof: false", "metrics: false"):
        assert off in text
    assert secret not in text
    assert "192.0.2.10" not in text
    assert rendered.env == {
        "MTX_PATHS_PORTAO_SOURCE": (
            "rtsp://viewer:segredo-ficticio-r1329@192.0.2.10:554/"
            "Streaming/Channels/101"
        )
    }
    assert rendered.redacted()["env"] == {
        "MTX_PATHS_PORTAO_SOURCE": "<redacted>"
    }
    assert secret not in repr(rendered)
    assert secret not in str(rendered)


def test_publisher_paths_omit_source_on_demand():
    """MediaMTX v1.21.4 rejeita sourceOnDemand com source publisher (achado real)."""
    mod = adapter()
    camera = mod.CameraSource(
        name="portao",
        host="192.0.2.10",
        port=554,
        path="Streaming/Channels/101",
        username="viewer",
        password_ref=mod.SecretRef(env="R1329_CAMERA_PASS"),
    )
    rendered = mod.render_config([camera], environ={"R1329_CAMERA_PASS": "ficticio"})
    assert "source: publisher" in rendered.yaml_text
    assert "sourceOnDemand" not in rendered.yaml_text


def test_secret_ref_reads_env_and_file_but_redaction_hides_value():
    mod = adapter()
    secret = "valor-de-teste"

    from_env = mod.SecretRef(env="R1329_ENV_SECRET")
    assert from_env.resolve(environ={"R1329_ENV_SECRET": secret}) == secret

    vault = Path(os.environ.get("TMPDIR", "/tmp")) / "r1329-vault.txt"
    vault.write_text(secret + "\n", encoding="utf-8")
    try:
        os.chmod(vault, 0o600)
        from_file = mod.SecretRef(file=vault)
        assert from_file.resolve() == secret
        assert secret not in repr(from_file)
        os.chmod(vault, 0o644)
        with pytest.raises(mod.SecretUnavailable):
            from_file.resolve()
    finally:
        vault.unlink(missing_ok=True)


def test_missing_secret_fails_closed():
    mod = adapter()
    camera = mod.CameraSource(
        name="sem_segredo",
        host="192.0.2.11",
        password_ref=mod.SecretRef(env="R1329_AUSENTE"),
    )
    with pytest.raises(mod.SecretUnavailable) as excinfo:
        mod.render_config([camera], environ={})
    message = str(excinfo.value)
    assert "R1329_AUSENTE" in message
    assert "rtsp://" not in message
    assert "192.0.2.11" not in message


def test_invite_link_and_invalid_path_are_rejected():
    mod = adapter()
    invite = (
        "https://share.yoosee.com/share/index.html"
        "?InviteCode=EXAMPLE&DeviceID=EXAMPLE"
    )
    with pytest.raises(ValueError) as excinfo:
        mod.CameraSource.from_url(invite, name="portao")
    assert "convite" in str(excinfo.value).lower()

    with pytest.raises(ValueError):
        mod.CameraSource.from_url(
            "rtsp://viewer@192.0.2.10:554/live", name="portao"
        )

    with pytest.raises(ValueError):
        mod.CameraSource(
            name="por tao", host="192.0.2.10", password_ref=mod.SecretRef(env="X")
        )

    camera = mod.CameraSource(
        name="portao", host="192.0.2.10", password_ref=mod.SecretRef(env="X")
    )
    with pytest.raises(ValueError) as excinfo:
        mod.render_config([camera, camera], environ={"X": "abc"})
    assert "duplicado" in str(excinfo.value).lower()


def test_viewer_html_and_whep_url_are_built_without_secrets():
    mod = adapter()
    secret = "segredo-do-viewer"
    html = mod.viewer_html(["portao", "a&b"], base_url="http://127.0.0.1:8889")
    assert '<iframe src="http://127.0.0.1:8889/portao"' in html
    assert "a&amp;b" in html
    assert "a&b" not in html
    assert secret not in html

    assert (
        mod.whep_url("portao", base_url="http://127.0.0.1:8889")
        == "http://127.0.0.1:8889/portao/whep"
    )
    assert mod.whep_url("a&b").endswith("/a%26b/whep")


def test_health_probe_distinguishes_online_offline_not_configured_unreachable():
    mod = adapter()
    base = {"name": "portao", "readerCount": 0, "source": {"type": "rtspSource"}}

    online = _FakeOpener(payload=dict(base, online=True, available=True))
    status = mod.probe_health("portao", opener=online)
    assert status.state == "online"
    assert status.source_type == "rtspSource"
    assert online.request.full_url == (
        "http://127.0.0.1:9997/v3/paths/get/portao"
    )
    assert online.request.get_header("Authorization") is None
    assert online.timeout <= 5

    offline = _FakeOpener(payload=dict(base, online=False, available=True))
    assert mod.probe_health("portao", opener=offline).state == "configured_offline"

    missing = _FakeOpener(
        status=404,
        payload={"status": "error", "error": "not found"},
    )
    assert mod.probe_health("portao", opener=missing).state == "not_configured"

    broken = _FakeOpener(error=urllib.error.URLError("connection refused"))
    unreachable = mod.probe_health("portao", opener=broken)
    assert unreachable.state == "unreachable"
    assert unreachable.online is False

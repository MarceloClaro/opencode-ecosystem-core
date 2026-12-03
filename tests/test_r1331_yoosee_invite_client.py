"""R1331: cliente de convite offline; sem rede, câmera ou valores reais."""
import importlib.util
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

MODULE = "integrations.yoosee_invite_client"
INVITE = (
    "https://share.example.invalid/share/index.html"
    "?InviteCode=EXemplo&DeviceID=DISPOSITIVO&Permission=117"
    "&SharerName=COMPARTILHADOR&ExpireTime=2000000000"
)


def adapter():
    spec = importlib.util.find_spec(MODULE)
    assert spec is not None, "cliente de convite ausente (SPEC-935-R1331)"
    return importlib.import_module(MODULE)


class _Response:
    def __init__(self, status=204, payload=b""):
        self.status = status
        self._body = payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self):
        return self._body


class _FakeOpener:
    def __init__(self, status=204, error=None):
        self.status = status
        self.error = error
        self.request = None
        self.timeout = None
        self.bodies = []

    def open(self, request, timeout=None):
        self.request = request
        self.timeout = timeout
        if self.error is not None:
            raise self.error
        self.bodies.append(request.data)
        return _Response(self.status)


def _params(url):
    return {key: values[0] for key, values in parse_qs(urlsplit(url).query).items()}


def test_invite_ref_reads_secret_and_redacts():
    mod = adapter()
    secret = "url-ficticia-r1331"

    from_env = mod.InviteRef.from_env("R1331_INVITE")
    assert from_env.resolve(environ={"R1331_INVITE": secret}) == secret
    assert secret not in repr(from_env)
    assert secret not in str(from_env)

    vault = Path(os.environ.get("TMPDIR", "/tmp")) / "r1331-invite.txt"
    vault.write_text(secret + "\n", encoding="utf-8")
    try:
        os.chmod(vault, 0o600)
        assert mod.InviteRef.from_file(vault).resolve() == secret
        os.chmod(vault, 0o644)
        with pytest.raises(mod.SecretUnavailable):
            mod.InviteRef.from_file(vault).resolve()
    finally:
        vault.unlink(missing_ok=True)

    with pytest.raises(mod.SecretUnavailable):
        mod.InviteRef.from_env("R1331_AUSENTE").resolve(environ={})


def test_parse_invite_exposes_only_non_sensitive_metadata():
    mod = adapter()
    meta = mod.parse_invite(
        INVITE,
        now=1_900_000_000,
        allowed_hosts=("share.example.invalid",),
    )
    assert meta.expired is False
    assert meta.fields_present == (
        "InviteCode",
        "DeviceID",
        "Permission",
        "ExpireTime",
    )
    for value in _params(INVITE).values():
        assert value not in repr(meta)
        assert value not in str(meta)
    assert mod.parse_invite(
        INVITE, now=2_100_000_000, allowed_hosts=("share.example.invalid",)
    ).expired is True


def test_parse_invite_rejects_unsafe_or_incomplete_urls():
    mod = adapter()
    hosts = ("share.example.invalid",)
    with pytest.raises(ValueError):
        mod.parse_invite(INVITE.replace("https://", "http://"), allowed_hosts=hosts)
    with pytest.raises(ValueError):
        mod.parse_invite(INVITE.replace("&DeviceID=DISPOSITIVO", ""), allowed_hosts=hosts)
    with pytest.raises(ValueError):
        mod.parse_invite(
            INVITE.replace("Permission=117", "Permission=abc"), allowed_hosts=hosts
        )
    with pytest.raises(ValueError):
        mod.parse_invite(INVITE, allowed_hosts=("outro.example.invalid",))


def test_accept_invite_uses_injected_opener_without_network():
    mod = adapter()
    opener = _FakeOpener(status=204)
    result = mod.accept_invite(
        url=INVITE,
        endpoint="https://accept.example.invalid/api/invite/accept",
        opener=opener,
        allowed_hosts=("share.example.invalid",),
        timeout=4.0,
    )
    assert result.accepted is True
    assert result.status == 204
    assert result.redacted() == {"accepted": True, "status": 204}
    assert opener.timeout == 4.0
    body = json.loads(opener.bodies[0])
    assert body == _params(INVITE)
    assert "EXemplo" not in repr(result)
    assert "EXemplo" not in str(result)

    failed = mod.accept_invite(
        url=INVITE,
        endpoint="https://accept.example.invalid/api/invite/accept",
        opener=_FakeOpener(status=500),
        allowed_hosts=("share.example.invalid",),
    )
    assert failed.accepted is False

    broken = mod.accept_invite(
        url=INVITE,
        endpoint="https://accept.example.invalid/api/invite/accept",
        opener=_FakeOpener(error=RuntimeError("EXemplo")),
        allowed_hosts=("share.example.invalid",),
    )
    assert broken.accepted is False
    assert "EXemplo" not in repr(broken)


def test_accept_invite_requires_https_endpoint_and_explicit_opener():
    mod = adapter()
    with pytest.raises(ValueError):
        mod.accept_invite(
            url=INVITE,
            endpoint="http://accept.example.invalid/api/invite/accept",
            opener=_FakeOpener(),
            allowed_hosts=("share.example.invalid",),
        )
    with pytest.raises(RuntimeError):
        mod.accept_invite(
            url=INVITE,
            endpoint="https://accept.example.invalid/api/invite/accept",
            opener=None,
            allowed_hosts=("share.example.invalid",),
        )
    with pytest.raises(ValueError):
        mod.accept_invite(
            url=INVITE,
            endpoint="https://accept.example.invalid/api/invite/accept",
            opener=_FakeOpener(),
            allowed_hosts=(),
        )

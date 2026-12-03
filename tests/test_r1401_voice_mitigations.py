# -*- coding: utf-8 -*-
"""Testes das mitigações de robustez da voz (SPEC-935-R1401)."""
from __future__ import annotations

import hashlib
import io
import subprocess
import sys
import types
import wave
from pathlib import Path
from unittest import mock

import pytest

from integrations import opencode_voice_bridge as bridge


def _fake_piper_module():
    class FakeChunk:
        def __init__(self, data: bytes):
            self.audio_int16_bytes = data

    class FakeSynthesizer:
        def __init__(self, chunks, fail_on_iterate=False):
            self.chunks = chunks
            self.fail_on_iterate = fail_on_iterate

        def synthesize(self, text):
            if self.fail_on_iterate:
                raise RuntimeError("synthesis exploded")
            return iter(self.chunks)

    class FakeVoiceClass:
        @staticmethod
        def load(path, **kwargs):
            return FakeSynthesizer(
                [FakeChunk(b"\x01\x02\x03\x04"), FakeChunk(b"\x05\x06")]
            )

    module = types.SimpleNamespace(PiperVoice=FakeVoiceClass)
    return module, FakeSynthesizer


class _FakeStream(io.BytesIO):
    """Stream de teste que tolera close() mantendo o conteúdo legível."""

    def close(self):
        pass


class FakePopen:
    instances: list["FakePopen"] = []

    def __init__(self, argv, **kwargs):
        self.argv = list(argv)
        self.kwargs = dict(kwargs)
        self.stdin = _FakeStream()
        self.stdout = _FakeStream()
        self.stderr = _FakeStream()
        self.killed = False
        FakePopen.instances.append(self)

    def wait(self, timeout=None):
        return 0

    def kill(self):
        self.killed = True


def _wav_bytes(rate: int = 22050, frames: int = 10) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(rate)
        stream.writeframes(b"\x00\x00" * frames)
    return buffer.getvalue()


def test_stream_raw_speak_pipes_raw_pcm_without_shell():
    FakePopen.instances.clear()
    module, _ = _fake_piper_module()
    importer = lambda name: module if name == "piper" else (_ for _ in ()).throw(
        ImportError(name)
    )
    resolve = {"paplay": "/usr/bin/paplay", "ffplay": None}.get

    result = bridge.stream_raw_speak(
        "Olá, mundo.",
        importer=importer,
        resolve=resolve,
        popen=FakePopen,
    )

    assert len(FakePopen.instances) == 1
    instance = FakePopen.instances[0]
    assert instance.argv == [
        "/usr/bin/paplay",
        "--raw",
        "--rate=22050",
        "--format=s16le",
        "--channels=1",
    ]
    assert instance.kwargs.get("stdin") == subprocess.PIPE
    assert "shell" not in instance.kwargs or instance.kwargs["shell"] is False
    assert instance.stdin.getvalue() == b"\x01\x02\x03\x04\x05\x06"
    assert result["engine"] == "piper"
    assert result["stream"] is True
    assert result["wav_path"] is None
    assert result["sample_rate"] == 22050
    assert result["frames"] == 3
    assert result["player"] == "paplay"
    assert result["sha256"] == hashlib.sha256(b"\x01\x02\x03\x04\x05\x06").hexdigest()


def test_stream_raw_speak_ffplay_branch():
    FakePopen.instances.clear()
    module, _ = _fake_piper_module()
    importer = lambda name: module if name == "piper" else (_ for _ in ()).throw(
        ImportError(name)
    )
    resolve = {"paplay": None, "ffplay": "/usr/bin/ffplay"}.get

    result = bridge.stream_raw_speak("Oi.", importer=importer, resolve=resolve, popen=FakePopen)

    instance = FakePopen.instances[0]
    assert instance.argv[0] == "/usr/bin/ffplay"
    assert instance.argv[1:3] == ["-nodisp", "-autoexit"]
    assert instance.argv[3:5] == ["-loglevel", "error"]
    assert "-f" in instance.argv and "s16le" in instance.argv
    assert "-ar" in instance.argv and "22050" in instance.argv
    assert instance.argv[-2:] == ["-i", "pipe:0"]
    assert result["player"] == "ffplay"


def test_stream_raw_speak_raises_without_player():
    module, _ = _fake_piper_module()
    importer = lambda name: module if name == "piper" else (_ for _ in ()).throw(
        ImportError(name)
    )

    with pytest.raises(bridge.EngineUnavailable):
        bridge.stream_raw_speak(
            "Oi.",
            importer=importer,
            resolve=lambda name: None,
            popen=FakePopen,
        )


def test_stream_raw_speak_kills_player_on_synthesis_error():
    FakePopen.instances.clear()
    module, FakeSynthesizer = _fake_piper_module()

    class FailingVoiceClass:
        @staticmethod
        def load(path, **kwargs):
            return FakeSynthesizer([], fail_on_iterate=True)

    module.PiperVoice = FailingVoiceClass
    importer = lambda name: module if name == "piper" else (_ for _ in ()).throw(
        ImportError(name)
    )
    resolve = {"paplay": "/usr/bin/paplay", "ffplay": None}.get

    with pytest.raises(RuntimeError):
        bridge.stream_raw_speak("Oi.", importer=importer, resolve=resolve, popen=FakePopen)
    assert FakePopen.instances[0].killed is True


def test_espeak_engine_writes_valid_wav_without_shell():
    resolve = {"espeak-ng": "/usr/bin/espeak-ng"}.get
    data = _wav_bytes(rate=16000, frames=100)

    def run(argv, **kwargs):
        assert argv == ["/usr/bin/espeak-ng", "-v", "pt-br", "--stdout", "Olá."]
        assert kwargs.get("shell") is not True
        return subprocess.CompletedProcess(argv, 0, stdout=data, stderr=b"")

    engine = bridge.select_engine("espeak")
    target = Path("/tmp/opencode/r1401-espeak-test.wav")
    result = engine.synthesize_wav(
        "Olá.", target, voice="faber-medium", resolve=resolve, run=run
    )
    assert target.read_bytes() == data
    assert result["engine"] == "espeak"
    assert result["sample_rate"] == 16000
    assert result["frames"] == 100
    assert result["sha256"] == hashlib.sha256(data).hexdigest()


def test_espeak_engine_unavailable_paths(tmp_path):
    engine = bridge.select_engine("espeak")
    target = tmp_path / "out.wav"

    with pytest.raises(bridge.EngineUnavailable):
        engine.synthesize_wav("Oi.", target, resolve=lambda name: None, run=lambda *a, **k: None)

    def run_bad(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 1, stdout=b"", stderr=b"boom")

    with pytest.raises(bridge.EngineUnavailable):
        engine.synthesize_wav(
            "Oi.", target, resolve=lambda name: "/bin/espeak-ng", run=run_bad
        )

    def run_garbage(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 0, stdout=b"not a wav", stderr=b"")

    with pytest.raises(bridge.EngineUnavailable):
        engine.synthesize_wav(
            "Oi.", target, resolve=lambda name: "/bin/espeak-ng", run=run_garbage
        )


def test_build_plan_auto_piper_first(tmp_path):
    module, _ = _fake_piper_module()
    importer = lambda name: module if name == "piper" else (_ for _ in ()).throw(
        ImportError(name)
    )
    out = tmp_path / "auto.wav"

    plan = bridge.build_plan(
        "Olá.", engine="auto", voice="faber-medium", out=out, play=False, importer=importer
    )
    assert plan["engine"] == "piper"
    assert plan["wav_path"] == str(out)
    assert plan["stream"] is False
    assert out.exists() and out.stat().st_size > 44


def test_build_plan_auto_falls_back_to_none_without_exception(tmp_path):
    importer = lambda name: (_ for _ in ()).throw(ImportError(name))
    out = tmp_path / "auto.wav"

    plan = bridge.build_plan(
        "Olá.",
        engine="auto",
        voice="faber-medium",
        out=out,
        play=False,
        importer=importer,
        resolve=lambda name: None,
        run=lambda *a, **k: subprocess.CompletedProcess([], 1),
    )
    assert plan["engine"] == "none"
    assert plan["wav_path"] is None
    assert plan["played"]["executed"] is False
    assert plan["spoken_text"] == "Olá."
    assert not out.exists()


def test_build_plan_auto_piper_then_espeak(tmp_path):
    # piper importa mas o modelo não carrega (OSError) -> exceção honesta
    # propaga em auto (falha de ambiente não é silenciada).
    class BrokenVoiceClass:
        @staticmethod
        def load(path, **kwargs):
            raise FileNotFoundError(path)

    module = types.SimpleNamespace(PiperVoice=BrokenVoiceClass)
    importer = lambda name: module if name == "piper" else (_ for _ in ()).throw(
        ImportError(name)
    )

    with pytest.raises(OSError):
        bridge.build_plan(
            "Olá.",
            engine="auto",
            out=tmp_path / "auto.wav",
            play=False,
            importer=importer,
        )


def test_build_plan_stream_falls_back_to_wav_when_player_missing(tmp_path):
    module, _ = _fake_piper_module()
    importer = lambda name: module if name == "piper" else (_ for _ in ()).throw(
        ImportError(name)
    )
    out = tmp_path / "stream.wav"

    plan = bridge.build_plan(
        "Olá.",
        engine="piper",
        out=out,
        play=True,
        stream=True,
        importer=importer,
        resolve=lambda name: None,
        run=lambda *a, **k: subprocess.CompletedProcess([], 0),
    )
    assert plan["engine"] == "piper"
    assert plan["stream"] is False
    assert plan["wav_path"] == str(out)
    assert out.exists()


def test_build_plan_streamed_plan_shape(tmp_path):
    FakePopen.instances.clear()
    module, _ = _fake_piper_module()
    importer = lambda name: module if name == "piper" else (_ for _ in ()).throw(
        ImportError(name)
    )
    resolve = {"paplay": "/usr/bin/paplay", "ffplay": None}.get

    plan = bridge.build_plan(
        "Olá.",
        engine="piper",
        voice="faber-medium",
        out=tmp_path / "stream.wav",
        play=True,
        stream=True,
        importer=importer,
        resolve=resolve,
        popen=FakePopen,
    )
    assert plan["stream"] is True
    assert plan["wav_path"] is None
    assert plan["played"]["executed"] is True
    assert plan["played"]["player"] == "paplay"
    assert plan["frames"] == 3
    assert not (tmp_path / "stream.wav").exists()


def test_cli_engine_choices_and_stream_flag(tmp_path):
    message = tmp_path / "msg.txt"
    message.write_text("Olá.", encoding="utf-8")

    # Motor inválido é rejeitado pelo parser (exit 2).
    with pytest.raises(SystemExit) as excinfo:
        bridge.main(["--message-file", str(message), "--engine", "bogus"])
    assert excinfo.value.code == 2

    # --stream e --engine auto chegam ao build_plan; espeak explícito ausente
    # vira EngineUnavailable (exit 3) sem shell e sem exceção crua.
    with mock.patch.object(bridge, "build_plan", wraps=bridge.build_plan) as spy:
        code = bridge.main(
            [
                "--message-file",
                str(message),
                "--engine",
                "piper",
                "--stream",
                "--no-play",
                "--out",
                str(tmp_path / "cli.wav"),
            ]
        )
        assert code == 0
        kwargs = spy.call_args.kwargs
        assert kwargs["stream"] is True
        assert kwargs["engine"] == "piper"

    with mock.patch.object(bridge, "select_engine", side_effect=bridge.EngineUnavailable("sem espeak")):
        code = bridge.main(
            ["--message-file", str(message), "--engine", "espeak", "--no-play"]
        )
        assert code == 3


def test_auto_explicit_engine_missing_still_raises(tmp_path):
    importer = lambda name: (_ for _ in ()).throw(ImportError(name))
    with pytest.raises(bridge.EngineUnavailable):
        bridge.build_plan(
            "Olá.", engine="piper", out=tmp_path / "x.wav", play=False, importer=importer
        )

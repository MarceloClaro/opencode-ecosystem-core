"""R1371: testes da ponte de voz OpenCode/WSL2 com interpretação de mensagens."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import wave
from pathlib import Path

import pytest

from integrations import opencode_voice_bridge as ovb

ROOT = Path(__file__).resolve().parents[1]

SAMPLE = """Resposta **importante** para você.
```python
print("segredo")
```
Veja [a doc](https://example.com/docs) e também https://example.com/raw.
- Primeiro passo
1. Segundo passo
Use `código` aqui. <span>Prosa final.</span>
"""


def test_c1_interpreter_removes_code_and_markdown_but_keeps_prose():
    result = ovb.interpret_message(SAMPLE)

    spoken = result["spoken_text"]
    assert "segredo" not in spoken
    assert "print" not in spoken
    assert "https://" not in spoken
    assert "`" not in spoken
    assert "**" not in spoken
    assert "a doc" in spoken
    assert "Primeiro passo" in spoken
    assert "Segundo passo" in spoken
    assert "Prosa final." in spoken
    assert result["removed"]["code_blocks"] >= 1
    assert result["removed"]["inline_code"] >= 1
    assert result["removed"]["links"] >= 1
    assert result["removed"]["urls"] >= 1


def test_c2_interpreter_truncates_at_sentence_boundary_and_hashes():
    text = "Frase curta número um. " * 80
    result = ovb.interpret_message(text, max_chars=120)

    assert result["truncated"] is True
    assert result["spoken_chars"] <= 120
    assert result["spoken_text"].endswith("…")
    assert result["sha256"] == hashlib.sha256(result["spoken_text"].encode("utf-8")).hexdigest()
    assert ovb.interpret_message(text, max_chars=120)["spoken_text"] == result["spoken_text"]


def test_c2b_interpreter_empty_message_is_explicit():
    result = ovb.interpret_message("```py\nprint(1)\n```")
    assert result["spoken_text"] == ""
    assert result["removed"]["empty"] == 1


def test_c3_dry_engine_writes_valid_wav_and_metadata(tmp_path):
    target = tmp_path / "fala.wav"
    plan = ovb.build_plan("Olá mundo.", engine="dry", voice="faber-medium", out=target)

    assert plan["engine"] == "dry"
    wav_path = Path(plan["wav_path"])
    assert wav_path.exists()
    with wave.open(str(wav_path), "rb") as stream:
        assert stream.getnchannels() == 1
        assert stream.getsampwidth() == 2
        assert stream.getframerate() == 22050
        assert stream.getnframes() > 0
    assert plan["sha256"] == hashlib.sha256(wav_path.read_bytes()).hexdigest()


def test_c3b_piper_without_dependency_reports_install_or_falls_back():
    def unavailable(_name):
        raise ImportError("sem onnxruntime")

    try:
        ovb.select_engine("piper", importer=unavailable)
    except ovb.EngineUnavailable as exc:
        assert "piper-tts" in str(exc)
    else:
        assert False, "select_engine deveria recusar piper sem dependência"

    engine = ovb.select_engine("piper", importer=unavailable, allow_missing=True)
    assert engine.name == "dry"
    assert "piper-tts" in engine.reason


def test_c4_dry_run_never_executes_subprocess(tmp_path):
    wav = tmp_path / "audio.wav"
    wav.write_bytes(b"RIFFfake")

    def forbidden(*_args, **_kwargs):
        raise AssertionError("subprocess não deveria ser chamado")

    result = ovb.play_wav(wav, dry_run=True, run=forbidden)
    assert result["player"] == "dry"
    assert result["executed"] is False


def test_c4b_paplay_is_preferred_over_ffplay(tmp_path):
    wav = tmp_path / "audio.wav"
    wav.write_bytes(b"RIFFfake")
    calls = []

    def which(name):
        return "/usr/bin/paplay" if name == "paplay" else None

    def run(cmd, **_kwargs):
        calls.append(list(cmd))

        class Done:
            returncode = 0

        return Done()

    result = ovb.play_wav(wav, which=which, run=run, powershell_path=None)
    assert result["player"] == "paplay"
    assert result["executed"] is True
    assert calls[0][0] == "/usr/bin/paplay"


def test_c4c_ffplay_is_used_when_paplay_is_missing(tmp_path):
    wav = tmp_path / "audio.wav"
    wav.write_bytes(b"RIFFfake")
    calls = []

    def which(name):
        return "/usr/bin/ffplay" if name == "ffplay" else None

    def run(cmd, **_kwargs):
        calls.append(list(cmd))

        class Done:
            returncode = 0

        return Done()

    result = ovb.play_wav(wav, which=which, run=run, powershell_path=None)
    assert result["player"] == "ffplay"
    assert "-autoexit" in calls[0]


def test_c5_cli_end_to_end_uses_dry_engine_and_prints_json(tmp_path):
    message = tmp_path / "mensagem.txt"
    message.write_text("Olá. Tudo bem?", encoding="utf-8")
    out = tmp_path / "resposta.wav"

    process = subprocess.run(
        [
            sys.executable,
            "-m",
            "integrations.opencode_voice_bridge",
            "--message-file",
            str(message),
            "--engine",
            "dry",
            "--voice",
            "faber-medium",
            "--out",
            str(out),
            "--no-play",
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert process.returncode == 0, process.stderr
    data = json.loads(process.stdout)
    assert data["spoken_text"] == "Olá. Tudo bem?"
    assert Path(data["wav_path"]).exists()
    assert data["played"]["executed"] is False


def test_c5b_cli_without_message_returns_exit_code_two(tmp_path):
    process = subprocess.run(
        [sys.executable, "-m", "integrations.opencode_voice_bridge"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert process.returncode == 2
    assert "message" in process.stderr.lower()


def test_c6_catalog_records_verified_sources_and_adoption_status():
    catalog = ovb.VOICE_CATALOG
    faber = catalog["faber-medium"]

    assert faber["repo"] == "rhasspy/piper-voices"
    assert faber["path"].endswith("pt_BR-faber-medium.onnx")
    assert faber["size_bytes"] == 63221984
    assert faber["sample_rate"] == 22050
    assert faber["license"] == "mit"
    assert faber["dataset_license"] == "cc0"
    assert catalog["mms-por"]["license"] == "cc-by-nc-4.0"
    assert catalog["kokoro-82m"]["adopted"] is False
    assert catalog["melotts"]["status"] == "unknown"


def test_c3c_voice_files_supports_official_flat_download_layout(tmp_path):
    flat = tmp_path / "flat"
    flat.mkdir()
    (flat / "pt_BR-faber-medium.onnx").write_bytes(b"onnx")
    (flat / "pt_BR-faber-medium.onnx.json").write_text("{}", encoding="utf-8")

    model, config = ovb.voice_files("faber-medium", root=flat)

    assert model == flat / "pt_BR-faber-medium.onnx"
    assert config == flat / "pt_BR-faber-medium.onnx.json"

"""Ponte de voz local para OpenCode CLI em WSL2 (SPEC-935-R1371).

Interpreta mensagens do assistente antes da síntese: remove código, ruído de
Markdown e URLs, trunca em fronteira de sentença e registra hash SHA-256.
O motor padrão ``dry`` não tem dependência externa; o motor ``piper`` usa
``piper-tts`` + uma voz ONNX pt_BR do Hugging Face, ambos instalados pelo
operador. Nenhum modelo é baixado ou executado por este módulo por padrão.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

DEFAULT_MAX_CHARS = 600
DEFAULT_VOICE = "faber-medium"
POWERSHELL = Path("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
PIPER_ENGINE_LICENSE = "gpl-3.0-or-later"
PIPER_LICENSE_SOURCE = (
    "https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md"
)
PIPER_COMMERCIAL_SOURCE = (
    "https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md"
)
_AUTO = object()

# Proveniência observada em 2026-11-29 nas APIs públicas do Hugging Face e PyPI.
VOICE_CATALOG: dict[str, dict[str, Any]] = {
    "faber-medium": {
        "engine": "piper",
        "repo": "rhasspy/piper-voices",
        "path": "pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx",
        "config_path": "pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx.json",
        "size_bytes": 63221984,
        "sample_rate": 22050,
        "license": "mit",
        "license_scope": "repositório rhasspy/piper-voices; não cobre os pesos",
        "dataset_license": "cc0",
        "base_voice": "en_US-hifi_tts_92-medium",
        "base_dataset_license": "cc-by-4.0",
        "commercial_chain": "permissiva_com_atribuição",
        "attribution": "Hi-Fi TTS / Reader 92 (Cori Samuel), CC BY 4.0",
        "engine_license": PIPER_ENGINE_LICENSE,
        "license_source": PIPER_LICENSE_SOURCE,
        "commercial_source": PIPER_COMMERCIAL_SOURCE,
        "adopted": True,
        "source": "https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/faber/medium",
    },
    "edresson-low": {
        "engine": "piper",
        "repo": "rhasspy/piper-voices",
        "path": "pt/pt_BR/edresson/low/pt_BR-edresson-low.onnx",
        "config_path": "pt/pt_BR/edresson/low/pt_BR-edresson-low.onnx.json",
        "size_bytes": None,
        "sample_rate": 16000,
        "license": "mit",
        "license_scope": "repositório rhasspy/piper-voices; não cobre os pesos",
        "dataset_license": "cc-by-4.0",
        "base_voice": "en_US-ryan-low",
        "commercial_chain": "não_listada_na_lista_comercial_oficial",
        "engine_license": PIPER_ENGINE_LICENSE,
        "license_source": PIPER_LICENSE_SOURCE,
        "commercial_source": PIPER_COMMERCIAL_SOURCE,
        "adopted": True,
        "source": "https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/edresson/low",
    },
    "cadu-medium": {
        "engine": "piper",
        "repo": "rhasspy/piper-voices",
        "path": "pt/pt_BR/cadu/medium/pt_BR-cadu-medium.onnx",
        "config_path": "pt/pt_BR/cadu/medium/pt_BR-cadu-medium.onnx.json",
        "size_bytes": None,
        "sample_rate": None,
        "license": "mit",
        "license_scope": "repositório rhasspy/piper-voices; não cobre os pesos",
        "dataset_license": "cc0",
        "base_voice": "nl_BE-rdh-medium",
        "base_dataset_license": "cc0",
        "commercial_chain": "permissiva",
        "engine_license": PIPER_ENGINE_LICENSE,
        "license_source": PIPER_LICENSE_SOURCE,
        "commercial_source": PIPER_COMMERCIAL_SOURCE,
        "adopted": True,
        "source": "https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/cadu/medium",
    },
    "jeff-medium": {
        "engine": "piper",
        "repo": "rhasspy/piper-voices",
        "path": "pt/pt_BR/jeff/medium/pt_BR-jeff-medium.onnx",
        "config_path": "pt/pt_BR/jeff/medium/pt_BR-jeff-medium.onnx.json",
        "size_bytes": None,
        "sample_rate": None,
        "license": "mit",
        "license_scope": "repositório rhasspy/piper-voices; não cobre os pesos",
        "dataset_license": "cc0",
        "base_voice": "nl_BE-rdh-medium",
        "base_dataset_license": "cc0",
        "commercial_chain": "permissiva",
        "engine_license": PIPER_ENGINE_LICENSE,
        "license_source": PIPER_LICENSE_SOURCE,
        "commercial_source": PIPER_COMMERCIAL_SOURCE,
        "adopted": True,
        "source": "https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/jeff/medium",
    },
    "mms-por": {
        "engine": "transformers",
        "repo": "facebook/mms-tts-por",
        "path": "model.safetensors",
        "size_bytes": 145231352,
        "parameters": 36285552,
        "sample_rate": None,
        "license": "cc-by-nc-4.0",
        "adopted": False,
        "reason_not_adopted": "Exige torch+transformers e licença não comercial.",
        "source": "https://huggingface.co/facebook/mms-tts-por",
    },
    "xtts-v2": {
        "engine": "coqui",
        "repo": "coqui/XTTS-v2",
        "path": "model.pth",
        "size_bytes": None,
        "license": "coqui-public-model-license",
        "adopted": False,
        "reason_not_adopted": "Integração R1045 existente, mas dependências pesadas e licença restritiva.",
        "source": "https://huggingface.co/coqui/XTTS-v2",
    },
    "kokoro-82m": {
        "engine": "kokoro",
        "repo": "hexgrad/Kokoro-82M",
        "path": "kokoro-v1_0.pth",
        "size_bytes": None,
        "license": "apache-2.0",
        "adopted": False,
        "reason_not_adopted": "O card declara language=['en']; sem voz pt_BR oficial verificada.",
        "source": "https://huggingface.co/hexgrad/Kokoro-82M",
    },
    "melotts": {
        "engine": "melotts",
        "repo": "myshell-ai/MeloTTS",
        "status": "unknown",
        "adopted": False,
        "reason_not_adopted": "Consulta à API retornou 401; sem evidência suficiente nesta sessão.",
        "source": "https://huggingface.co/myshell-ai/MeloTTS",
    },
}

_FENCE_RE = re.compile(r"(?ms)^[ \t]*(?:```|~~~).*?^[ \t]*(?:```|~~~)[ \t]*$")
_TOOL_BLOCK_RE = re.compile(
    r"(?ms)<(?:tool_call|tool_result|function)[^>]*>.*?</(?:tool_call|tool_result|function)>"
)
_SPECIAL_TOKEN_RE = re.compile(r"<\|[^|]+\|>")
_INLINE_CODE_RE = re.compile(r"`+[^`\n]*`+")
_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_HTML_RE = re.compile(r"<[^>]+>")
_HEADING_RE = re.compile(r"(?m)^[ \t]{0,3}#{1,6}[ \t]*")
_LIST_RE = re.compile(r"(?m)^[ \t]*(?:[-*+]|\d+[.)])[ \t]+")
_QUOTE_RE = re.compile(r"(?m)^[ \t]*>[ \t]?")
_EMPHASIS_RE = re.compile(r"(\*\*|__|~~)")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?…])[ \t]+")


class EngineUnavailable(RuntimeError):
    """Motor solicitado não está disponível no ambiente."""


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def interpret_message(text: str, max_chars: int = DEFAULT_MAX_CHARS) -> dict[str, Any]:
    """Converte uma mensagem do assistente em texto seguro para síntese."""
    if not isinstance(text, str):
        raise TypeError("text deve ser str")
    if type(max_chars) is not int or max_chars < 8:
        raise ValueError("max_chars deve ser inteiro >= 8")

    removed = {
        "code_blocks": 0,
        "tool_blocks": 0,
        "special_tokens": 0,
        "inline_code": 0,
        "links": 0,
        "urls": 0,
        "html": 0,
        "markdown": 0,
        "empty": 0,
    }
    work = text

    def apply(pattern: re.Pattern[str], replacement: Any, key: str) -> None:
        nonlocal work
        work, count = pattern.subn(replacement, work)
        removed[key] += count

    apply(_FENCE_RE, " ", "code_blocks")
    apply(_TOOL_BLOCK_RE, " ", "tool_blocks")
    apply(_SPECIAL_TOKEN_RE, " ", "special_tokens")
    apply(_INLINE_CODE_RE, " ", "inline_code")
    apply(_LINK_RE, lambda match: match.group(1), "links")
    apply(_URL_RE, " ", "urls")
    apply(_HTML_RE, " ", "html")
    apply(_HEADING_RE, "", "markdown")
    apply(_LIST_RE, "", "markdown")
    apply(_QUOTE_RE, "", "markdown")
    apply(_EMPHASIS_RE, "", "markdown")

    work = " ".join(work.split())
    sentences = [part.strip() for part in _SENTENCE_SPLIT_RE.split(work) if part.strip()]
    truncated = False

    if sentences:
        chosen: list[str] = []
        for index, sentence in enumerate(sentences):
            candidate = " ".join(chosen + [sentence])
            reserve = 0 if index == len(sentences) - 1 else 1
            if len(candidate) + reserve <= max_chars:
                chosen.append(sentence)
            else:
                truncated = True
                break
        if not chosen:
            head = sentences[0][: max_chars - 1]
            words = head.rsplit(" ", 1)
            cut = words[0] if len(words) == 2 and words[0] else head
            chosen = [cut.rstrip(" ,;:")]
            truncated = True
        spoken = " ".join(chosen)
        if truncated:
            spoken = spoken.rstrip() + "…"
    else:
        spoken = ""
        removed["empty"] = 1

    return {
        "spoken_text": spoken,
        "raw_chars": len(text),
        "spoken_chars": len(spoken),
        "removed": removed,
        "truncated": truncated,
        "sha256": _sha256_text(spoken),
    }


@dataclass
class DryEngine:
    """Motor determinístico de teste: WAV PCM sem áudio inteligível."""

    name: str = "dry"
    reason: str = "sem_dependencia_externa"

    def synthesize_wav(
        self,
        text: str,
        out_path: Path | str,
        *,
        voice: str = DEFAULT_VOICE,
        sample_rate: Optional[int] = None,
    ) -> dict[str, Any]:
        target = Path(out_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        rate = sample_rate or VOICE_CATALOG.get(voice, {}).get("sample_rate") or 22050
        duration = min(max(0.35, len(text) / 14.0), 12.0)
        frames = int(rate * duration)
        with wave.open(str(target), "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(rate)
            stream.writeframes(b"\x00\x00" * frames)
        return {
            "engine": self.name,
            "voice": voice,
            "wav_path": str(target),
            "sample_rate": rate,
            "frames": frames,
            "duration_seconds": round(duration, 3),
            "sha256": _sha256_file(target),
        }


@dataclass
class PiperEngine:
    """Motor Piper com import lazy; o modelo é carregado pelo chamador."""

    voice_class: Any
    name: str = "piper"
    reason: str = ""

    def synthesize_wav(
        self,
        text: str,
        out_path: Path | str,
        *,
        voice: str = DEFAULT_VOICE,
        model_path: Optional[Path | str] = None,
        config_path: Optional[Path | str] = None,
        sample_rate: Optional[int] = None,
    ) -> dict[str, Any]:
        target = Path(out_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        if model_path is None:
            model_path, config_path = voice_files(voice)
        kwargs: dict[str, Any] = {}
        if config_path is not None:
            kwargs["config_path"] = str(config_path)
        synthesizer = self.voice_class.load(str(model_path), **kwargs)
        rate = sample_rate or VOICE_CATALOG.get(voice, {}).get("sample_rate") or 22050
        with wave.open(str(target), "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(rate)
            if hasattr(synthesizer, "synthesize_wav"):
                synthesizer.synthesize_wav(text, stream)
            else:
                for chunk in synthesizer.synthesize(text):
                    stream.writeframes(chunk.audio_int16_bytes)
        with wave.open(str(target), "rb") as stream:
            frames = stream.getnframes()
            rate = stream.getframerate()
        return {
            "engine": self.name,
            "voice": voice,
            "wav_path": str(target),
            "sample_rate": rate,
            "frames": frames,
            "duration_seconds": round(frames / rate, 3) if rate else None,
            "sha256": _sha256_file(target),
        }


@dataclass
class EspeakEngine:
    """Motor espeak-ng local: sintetiza WAV via stdout, sem shell."""

    name: str = "espeak"
    reason: str = "espeak-ng"

    def synthesize_wav(
        self,
        text: str,
        out_path: Path | str,
        *,
        voice: str = DEFAULT_VOICE,
        sample_rate: Optional[int] = None,
        resolve: Optional[Callable[[str], Optional[str]]] = None,
        run: Optional[Callable[..., Any]] = None,
    ) -> dict[str, Any]:
        find = resolve or shutil.which
        binary = find("espeak-ng") or find("espeak")
        if not binary:
            raise EngineUnavailable(
                "espeak-ng não instalado; instale espeak-ng para o fallback local"
            )
        execute = run or subprocess.run
        try:
            completed = execute(
                [binary, "-v", "pt-br", "--stdout", text],
                capture_output=True,
                check=False,
                timeout=60,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise EngineUnavailable(
                f"espeak-ng indisponível: {type(exc).__name__}"
            ) from exc
        if completed.returncode != 0:
            raise EngineUnavailable(
                f"espeak-ng falhou com código {completed.returncode}"
            )
        data = completed.stdout or b""
        if not data.startswith(b"RIFF"):
            raise EngineUnavailable("espeak-ng não produziu WAV válido")
        target = Path(out_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        with wave.open(str(target), "rb") as stream:
            frames = stream.getnframes()
            rate = stream.getframerate()
        return {
            "engine": self.name,
            "voice": voice,
            "wav_path": str(target),
            "sample_rate": rate,
            "frames": frames,
            "duration_seconds": round(frames / rate, 3) if rate else None,
            "sha256": _sha256_file(target),
        }


@dataclass
class SpdSayEngine:
    """Motor spd-say local (speech-dispatcher): fala direta, sem WAV nem shell."""

    name: str = "spd-say"
    reason: str = "spd-say"

    def speak_direct(
        self,
        text: str,
        *,
        resolve: Optional[Callable[[str], Optional[str]]] = None,
        run: Optional[Callable[..., Any]] = None,
    ) -> dict[str, Any]:
        """Fala ``text`` via spd-say (`-w -l pt -e`), sem arquivo intermediário.

        Nunca usa shell; falhas viram EngineUnavailable para a cadeia ``auto``.
        """
        find = resolve or shutil.which
        binary = find("spd-say")
        if not binary:
            raise EngineUnavailable(
                "spd-say não instalado; instale speech-dispatcher para o fallback local"
            )
        execute = run or subprocess.run
        try:
            completed = execute(
                [binary, "-w", "-l", "pt", "-e", text],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=120,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise EngineUnavailable(
                f"spd-say indisponível: {type(exc).__name__}"
            ) from exc
        if completed.returncode != 0:
            raise EngineUnavailable(
                f"spd-say falhou com código {completed.returncode}"
            )
        return {
            "player": self.name,
            "executed": True,
            "returncode": completed.returncode,
            "binary": binary,
        }


def select_engine(
    name: str = "dry",
    *,
    importer: Optional[Callable[[str], Any]] = None,
    allow_missing: bool = False,
) -> DryEngine | PiperEngine | EspeakEngine | SpdSayEngine:
    """Seleciona um motor sem importar dependências no caminho ``dry``."""
    load = importer or importlib.import_module
    if name == "dry":
        return DryEngine()
    if name == "espeak":
        return EspeakEngine()
    if name == "spd-say":
        return SpdSayEngine()
    if name == "piper":
        try:
            module = load("piper")
        except Exception as exc:
            message = "piper-tts não instalado; use: pip install 'piper-tts>=1.8,<2'"
            if allow_missing:
                return DryEngine(reason=f"{message} ({type(exc).__name__})")
            raise EngineUnavailable(message) from exc
        if not hasattr(module, "PiperVoice"):
            message = "módulo piper sem PiperVoice; verifique a instalação de piper-tts"
            if allow_missing:
                return DryEngine(reason=message)
            raise EngineUnavailable(message)
        return PiperEngine(module.PiperVoice)
    raise EngineUnavailable(f"motor desconhecido: {name}")


def voice_files(voice: str, root: Optional[Path | str] = None) -> tuple[Path, Optional[Path]]:
    """Resolve arquivos locais da voz; não baixa nada do Hub."""
    entry = VOICE_CATALOG.get(voice)
    if entry is None or entry.get("engine") != "piper":
        raise ValueError(f"voz piper desconhecida: {voice}")
    env_model = os.environ.get("PIPER_MODEL_PATH")
    if env_model:
        return Path(env_model), (
            Path(os.environ["PIPER_CONFIG_PATH"]) if os.environ.get("PIPER_CONFIG_PATH") else None
        )
    base = Path(root or os.environ.get("PIPER_VOICES_ROOT", Path.home() / ".cache" / "piper-voices"))
    model = base / entry["path"]
    config = base / entry["config_path"] if entry.get("config_path") else None

    # `python -m piper.download_voices` grava os arquivos de forma plana no
    # diretório escolhido; o caminho acima espelha a árvore do Hub. Aceitar
    # ambos evita exigir que o operador reorganize os arquivos baixados.
    flat_model = base / Path(entry["path"]).name
    flat_config = (
        base / Path(entry["config_path"]).name if entry.get("config_path") else None
    )
    if not model.exists() and flat_model.exists():
        model = flat_model
    if config is not None and not config.exists() and flat_config is not None and flat_config.exists():
        config = flat_config
    return model, config


def _to_windows_path(path: Path, wslpath: Optional[str] = None) -> str:
    if wslpath:
        try:
            converted = subprocess.check_output([wslpath, "-w", str(path)], text=True).strip()
            if converted:
                return converted
        except (OSError, subprocess.SubprocessError):
            pass
    raw = str(path)
    if raw.startswith("/mnt/"):
        tail = raw[5:]
        drive, _, rest = tail.partition("/")
        return f"{drive.upper()}:\\" + rest.replace("/", "\\")
    return raw


def play_wav(
    path: Path | str,
    *,
    dry_run: bool = False,
    which: Optional[Callable[[str], Optional[str]]] = None,
    run: Optional[Callable[..., Any]] = None,
    powershell_path: Any = _AUTO,
    wslpath: Optional[str] = None,
) -> dict[str, Any]:
    """Toca um WAV no WSL2: paplay → ffplay → PowerShell (sem shell=True)."""
    if dry_run:
        return {"player": "dry", "executed": False, "reason": "dry_run"}
    target = Path(path)
    if not target.exists():
        return {"player": None, "executed": False, "reason": "missing_wav"}

    resolve = which or shutil.which
    execute = run or subprocess.run
    candidates: list[tuple[str, list[str]]] = []

    paplay = resolve("paplay")
    if paplay:
        candidates.append(("paplay", [paplay, str(target)]))
    ffplay = resolve("ffplay")
    if ffplay:
        candidates.append((
            "ffplay",
            [ffplay, "-nodisp", "-autoexit", "-loglevel", "error", str(target)],
        ))

    powershell = POWERSHELL if powershell_path is _AUTO else powershell_path
    if powershell is not None and Path(powershell).exists():
        windows_path = _to_windows_path(target, wslpath=wslpath or resolve("wslpath"))
        script = f"(New-Object Media.SoundPlayer '{windows_path}').PlaySync()"
        candidates.append(("powershell", [str(powershell), "-NoProfile", "-Command", script]))

    for name, command in candidates:
        try:
            completed = execute(
                command,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=120,
            )
        except (OSError, subprocess.SubprocessError):
            continue
        return {
            "player": name,
            "executed": True,
            "returncode": getattr(completed, "returncode", None),
            "binary": command[0],
        }
    return {"player": None, "executed": False, "reason": "no_player"}


def stream_raw_speak(
    text: str,
    *,
    voice: str = DEFAULT_VOICE,
    engine: Optional[Any] = None,
    model_path: Optional[Path | str] = None,
    config_path: Optional[Path | str] = None,
    sample_rate: Optional[int] = None,
    importer: Optional[Callable[[str], Any]] = None,
    resolve: Optional[Callable[[str], Optional[str]]] = None,
    popen: Optional[Callable[..., Any]] = None,
) -> dict[str, Any]:
    """Sintetiza e reproduz PCM raw em streaming, sem WAV temporário.

    Canaliza os chunks ``audio_int16_bytes`` do Piper para o stdin de
    paplay/ffplay com listas de argumentos; nunca usa shell. Sem player raw,
    levanta EngineUnavailable para o chamador cair no caminho WAV.
    """
    if engine is None:
        engine = select_engine("piper", importer=importer)
    if getattr(engine, "name", None) != "piper":
        raise EngineUnavailable("streaming raw requer o motor piper")
    if model_path is None:
        model_path, config_path = voice_files(voice)
    kwargs: dict[str, Any] = {}
    if config_path is not None:
        kwargs["config_path"] = str(config_path)
    synthesizer = engine.voice_class.load(str(model_path), **kwargs)
    rate = sample_rate or VOICE_CATALOG.get(voice, {}).get("sample_rate") or 22050

    find = resolve or shutil.which
    start = popen or subprocess.Popen
    paplay = find("paplay")
    ffplay = find("ffplay")
    if paplay:
        command = [
            paplay,
            "--raw",
            f"--rate={rate}",
            "--format=s16le",
            "--channels=1",
        ]
        player_name = "paplay"
    elif ffplay:
        command = [
            ffplay,
            "-nodisp",
            "-autoexit",
            "-loglevel",
            "error",
            "-f",
            "s16le",
            "-ar",
            str(rate),
            "-ac",
            "1",
            "-i",
            "pipe:0",
        ]
        player_name = "ffplay"
    else:
        raise EngineUnavailable("nenhum player raw disponível (paplay/ffplay)")

    try:
        player = start(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise EngineUnavailable(f"player raw indisponível: {type(exc).__name__}") from exc

    digest = hashlib.sha256()
    total_bytes = 0
    try:
        for chunk in synthesizer.synthesize(text):
            data = chunk.audio_int16_bytes
            if data:
                player.stdin.write(data)
                digest.update(data)
                total_bytes += len(data)
        player.stdin.close()
    except Exception:
        try:
            player.kill()
        except Exception:
            pass
        raise
    try:
        player.wait(timeout=120)
    except subprocess.TimeoutExpired:
        try:
            player.kill()
        except Exception:
            pass
        raise EngineUnavailable("player raw excedeu o tempo limite")

    frames = total_bytes // 2
    return {
        "engine": "piper",
        "voice": voice,
        "stream": True,
        "wav_path": None,
        "sample_rate": rate,
        "frames": frames,
        "duration_seconds": round(frames / rate, 3) if rate else None,
        "sha256": digest.hexdigest(),
        "player": player_name,
    }


def build_plan(
    text: str,
    *,
    engine: str = "dry",
    voice: str = DEFAULT_VOICE,
    out: Optional[Path | str] = None,
    max_chars: int = DEFAULT_MAX_CHARS,
    play: bool = False,
    dry_run: bool = False,
    stream: bool = False,
    importer: Optional[Callable[[str], Any]] = None,
    resolve: Optional[Callable[[str], Optional[str]]] = None,
    popen: Optional[Callable[..., Any]] = None,
    run: Optional[Callable[..., Any]] = None,
    **player_options: Any,
) -> dict[str, Any]:
    """Interpreta, sintetiza e opcionalmente reproduz; retorna plano auditável.

    ``engine="auto"`` tenta piper → espeak → spd-say → plano neutro
    (``engine:"none"``) sem exceção. Motor explícito indisponível continua
    levantando EngineUnavailable. ``stream=True`` usa streaming raw (M2) e
    cai no caminho WAV quando não há player raw.
    """
    interpretation = interpret_message(text, max_chars=max_chars)
    spoken = interpretation["spoken_text"]
    target = Path(out) if out is not None else Path.cwd() / f"opencode-voice-{interpretation['sha256'][:12]}.wav"

    if engine == "auto":
        last_reason = ""
        for candidate in ("piper", "espeak", "spd-say"):
            try:
                return _build_plan_explicit(
                    spoken,
                    interpretation,
                    candidate,
                    voice,
                    target,
                    play=play,
                    dry_run=dry_run,
                    stream=stream,
                    importer=importer,
                    resolve=resolve,
                    popen=popen,
                    run=run,
                    **player_options,
                )
            except EngineUnavailable as exc:
                last_reason = str(exc)
        return {
            "spoken_text": spoken,
            "interpretation": interpretation,
            "engine": "none",
            "engine_reason": last_reason or "piper, espeak e spd-say indisponíveis",
            "voice": voice,
            "wav_path": None,
            "stream": False,
            "sample_rate": None,
            "duration_seconds": None,
            "frames": 0,
            "sha256": None,
            "text_sha256": interpretation["sha256"],
            "played": {"player": None, "executed": False, "reason": "no_engine"},
        }
    return _build_plan_explicit(
        spoken,
        interpretation,
        engine,
        voice,
        target,
        play=play,
        dry_run=dry_run,
        stream=stream,
        importer=importer,
        resolve=resolve,
        popen=popen,
        run=run,
        **player_options,
    )


def _build_plan_explicit(
    spoken: str,
    interpretation: dict[str, Any],
    engine: str,
    voice: str,
    target: Path,
    *,
    play: bool,
    dry_run: bool,
    stream: bool,
    importer: Optional[Callable[[str], Any]],
    resolve: Optional[Callable[[str], Optional[str]]],
    popen: Optional[Callable[..., Any]],
    run: Optional[Callable[..., Any]],
    **player_options: Any,
) -> dict[str, Any]:
    selected = select_engine(engine, importer=importer)

    if play and stream and not dry_run and selected.name == "piper":
        try:
            streamed = stream_raw_speak(
                spoken,
                voice=voice,
                engine=selected,
                importer=importer,
                resolve=resolve,
                popen=popen,
            )
        except EngineUnavailable:
            streamed = None
        if streamed is not None:
            return {
                "spoken_text": spoken,
                "interpretation": interpretation,
                "engine": selected.name,
                "engine_reason": selected.reason,
                "voice": voice,
                "wav_path": None,
                "stream": True,
                "sample_rate": streamed["sample_rate"],
                "duration_seconds": streamed["duration_seconds"],
                "frames": streamed["frames"],
                "sha256": streamed["sha256"],
                "text_sha256": interpretation["sha256"],
                "played": {
                    "player": streamed["player"],
                    "executed": True,
                    "reason": "streamed_raw",
                },
            }

    if selected.name == "spd-say":
        # M10 (SPEC-935-R1402): spd-say fala o texto direto; não há WAV nem
        # streaming. A disponibilidade é verificada SEMPRE (a cadeia ``auto``
        # só vence com o binário presente); a fala em si só ocorre com play.
        find = resolve or shutil.which
        if not find("spd-say"):
            raise EngineUnavailable(
                "spd-say não instalado; instale speech-dispatcher para o fallback local"
            )
        if play and not dry_run:
            played = selected.speak_direct(spoken, resolve=resolve, run=run)
        elif play:
            played = {"player": selected.name, "executed": False, "reason": "dry_run"}
        else:
            played = {"player": None, "executed": False, "reason": "not_requested"}
        return {
            "spoken_text": spoken,
            "interpretation": interpretation,
            "engine": selected.name,
            "engine_reason": selected.reason,
            "voice": voice,
            "wav_path": None,
            "stream": False,
            "sample_rate": None,
            "duration_seconds": None,
            "frames": 0,
            "sha256": None,
            "text_sha256": interpretation["sha256"],
            "played": played,
        }

    engine_kwargs: dict[str, Any] = {}
    if selected.name == "espeak":
        engine_kwargs.update(resolve=resolve, run=run)
    audio = selected.synthesize_wav(spoken, target, voice=voice, **engine_kwargs)
    played = (
        play_wav(target, dry_run=dry_run, which=resolve, run=run, **player_options)
        if play
        else {"player": None, "executed": False, "reason": "not_requested"}
    )
    return {
        "spoken_text": spoken,
        "interpretation": interpretation,
        "engine": selected.name,
        "engine_reason": selected.reason,
        "voice": voice,
        "wav_path": str(target),
        "stream": False,
        "sample_rate": audio["sample_rate"],
        "duration_seconds": audio["duration_seconds"],
        "frames": audio["frames"],
        "sha256": audio["sha256"],
        "text_sha256": interpretation["sha256"],
        "played": played,
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="opencode-voice-bridge",
        description="Interpreta e vocaliza mensagens do OpenCode em WSL2.",
    )
    parser.add_argument("--message-file", help="arquivo UTF-8 com a mensagem")
    parser.add_argument("--stdin", action="store_true", help="lê a mensagem da stdin")
    parser.add_argument("--engine", default="dry", choices=("dry", "piper", "espeak", "spd-say", "auto"))
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--out", default=None)
    parser.add_argument("--max-chars", type=int, default=DEFAULT_MAX_CHARS)
    parser.add_argument("--no-play", action="store_true", help="não reproduz o WAV")
    parser.add_argument("--dry-run", action="store_true", help="não executa player")
    parser.add_argument(
        "--stream",
        action="store_true",
        help="reproduz em streaming raw (PCM) sem WAV temporário",
    )
    args = parser.parse_args(argv)

    if not args.message_file and not args.stdin:
        print("É necessário --message-file ou --stdin", file=sys.stderr)
        return 2
    try:
        text = Path(args.message_file).read_text(encoding="utf-8") if args.message_file else sys.stdin.read()
    except OSError as exc:
        print(f"falha ao ler mensagem: {exc}", file=sys.stderr)
        return 2
    try:
        plan = build_plan(
            text,
            engine=args.engine,
            voice=args.voice,
            out=args.out,
            max_chars=args.max_chars,
            play=not args.no_play,
            dry_run=args.dry_run,
            stream=args.stream,
        )
    except EngineUnavailable as exc:
        print(str(exc), file=sys.stderr)
        return 3
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

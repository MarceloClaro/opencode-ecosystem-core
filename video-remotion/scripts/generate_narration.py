#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera narração neural pt-BR sincronizada cena a cena + trilha ambiente para o projeto Remotion.
Atualiza `src/narration-manifest.json` com a duração exata em frames (30 fps) de cada cena.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path
from typing import List, Tuple

FPS = 30
MIN_SCENE_SEC = 4.2
PAD_TAIL_SEC = 0.65

SCENES_SPEC: List[Tuple[str, str, str]] = [
    (
        "scene_1",
        "Conheça o OpenCode Ecosystem Core versão 4 ponto 0: uma arquitetura cognitiva multiagente com 456 agentes roteáveis e 28 servidores MCP ativos em produção.",
        "OpenCode Ecosystem Core v4.0: 456 agentes roteáveis e 28 servidores MCP ativos em produção.",
    ),
    (
        "scene_2",
        "Em vez de prompts soltos que travam ou perdem contexto, o núcleo entrega governança formal, memória persistente e zero alucinação.",
        "Governança formal, memória persistente e zero alucinação — sem prompts soltos.",
    ),
    (
        "scene_3",
        "O orquestrador MarceloClaro conduz cada tarefa em seis etapas: perceber, especificar em SDD, delegar, executar, verificar com testes e refletir.",
        "Ciclo cognitivo MarceloClaro: Perceber → SDD → Delegar → Executar → TDD/Lean → Refletir.",
    ),
    (
        "scene_4",
        "O roteador semântico ativa automaticamente oito domínios especializados: ciência, quântica, engenharia reversa, geoprocessamento, educação, vídeo e dados.",
        "Roteador semântico ativa 8 domínios especializados com 28 servidores MCP conectados.",
    ),
    (
        "scene_5",
        "O roteador econômico combina múltiplos provedores com failover automático contra limites de cota, reduzindo custos sem interromper a execução.",
        "Roteador econômico + failover automático contra rate limits sem parar a execução.",
    ),
    (
        "scene_6",
        "No Pesquisador Universal de Gaps, cada hipótese passa por verificação formal real no kernel do Lean 4, gerando recibo auditável de prova.",
        "Pesquisador Universal de Gaps: prova real no kernel do Lean 4.33.1 com recibo auditável.",
    ),
    (
        "scene_7",
        "Do ciclo SDD e TDD ao código verificado com 95 testes verdes. OpenCode Ecosystem Core: ciência, engenharia e rigor formal em código aberto.",
        "SDD + TDD (95/95 verdes) · OpenCode Ecosystem Core v4.0.0 — Ciência e Rigor Formal.",
    ),
]


def probe_duration(path: Path) -> float:
    ffprobe = shutil.which("ffprobe") or "/usr/bin/ffprobe"
    if os.path.isfile(ffprobe):
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return float(proc.stdout.strip())
    return MIN_SCENE_SEC


def synthesize_ambient(wav_path: Path, scene_durations: List[float]) -> None:
    sample_rate = 22050
    total_sec = sum(scene_durations)
    total_samples = int(total_sec * sample_rate)
    boundaries: List[float] = []
    acc = 0.0
    for d in scene_durations:
        boundaries.append(acc)
        acc += d

    chords = [
        (146.83, 220.00, 293.66, 349.23),
        (174.61, 261.63, 349.23, 440.00),
        (130.81, 196.00, 261.63, 329.63),
        (164.81, 246.94, 329.63, 392.00),
    ]
    buf = bytearray()
    si = 0
    for i in range(total_samples):
        t = i / sample_rate
        while si + 1 < len(boundaries) and t >= boundaries[si + 1]:
            si += 1
        chord = chords[si % len(chords)]
        pad = sum(math.sin(2.0 * math.pi * f * t) for f in chord) / len(chord)
        lfo = 0.72 + 0.28 * math.sin(2.0 * math.pi * 0.45 * t)
        val = 0.14 * pad * lfo

        local_t = t - boundaries[si]
        if local_t < 0.42:
            env = math.exp(-local_t * 9.0) * math.sin(math.pi * min(1.0, local_t / 0.04))
            val += 0.15 * env * math.sin(2.0 * math.pi * (chord[-1] * 2.0) * local_t)

        if t < 0.8:
            val *= t / 0.8
        elif t > total_sec - 1.2:
            val *= max(0.0, (total_sec - t) / 1.2)

        sample = max(-32767, min(32767, int(val * 32767)))
        buf.extend(struct.pack("<h", sample))

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(buf))


async def generate_edge_tts(text: str, out_path: Path, voice: str, rate: str) -> None:
    import edge_tts  # type: ignore

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    await comm.save(str(out_path))


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera narração pt-BR sincronizada para Remotion")
    parser.add_argument("--voice", default="pt-BR-AntonioNeural", help="Voz edge-tts (ex: pt-BR-AntonioNeural, pt-BR-FranciscaNeural)")
    parser.add_argument("--rate", default="+6%", help="Velocidade da narração (ex: +6%, +0%)")
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent.parent
    audio_dir = project_root / "public" / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = project_root / "src" / "narration-manifest.json"

    scenes_out = []
    durations: List[float] = []

    for scene_id, spoken, caption in SCENES_SPEC:
        mp3_path = audio_dir / f"{scene_id}.mp3"
        try:
            asyncio.run(generate_edge_tts(spoken, mp3_path, args.voice, args.rate))
        except Exception as exc:
            print(f"[ERRO] Falha no edge-tts ({scene_id}): {exc}", file=sys.stderr)
            print("Instale com: pip install edge-tts", file=sys.stderr)
            sys.exit(1)

        dur = probe_duration(mp3_path)
        scene_sec = max(MIN_SCENE_SEC, dur + PAD_TAIL_SEC)
        frames = int(math.ceil(scene_sec * FPS))
        durations.append(frames / FPS)
        scenes_out.append(
            {
                "id": scene_id,
                "durationInFrames": frames,
                "audioFile": f"audio/{scene_id}.mp3",
                "caption": caption,
            }
        )
        print(f"[OK] {scene_id}: fala={dur:.2f}s -> cena={frames / FPS:.2f}s ({frames} frames)")

    ambient_path = audio_dir / "ambient.wav"
    synthesize_ambient(ambient_path, durations)

    manifest = {
        "fps": FPS,
        "voice": args.voice,
        "hasAudio": True,
        "ambientFile": "audio/ambient.wav",
        "scenes": scenes_out,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Manifesto sincronizado salvo em {manifest_path} (total: {sum(durations):.1f}s)")


if __name__ == "__main__":
    main()

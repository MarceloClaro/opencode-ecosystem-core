"""Narração do vídeo R1437 com Piper local (sem rede, sem clonagem de voz).

Executar com o venv do Core (que tem `piper-tts` e o modelo já baixado):
  .venv/bin/python pilots/r1437-core-apresentacao/audio.py

A duração de cada cena é derivada do áudio sintetizado: é isso que garante a
sincronia por construção. Voz sintética identificada; nenhuma voz humana clonada.
"""
from __future__ import annotations

import json
import os
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
PILOT = ROOT / "pilots" / "r1437-core-apresentacao"
OUT = PILOT / "out"
AUDIO = OUT / "audio"
LEAD, GAP, TAIL = 0.45, 0.35, 0.60


def duracao(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def main() -> None:
    os.environ.setdefault("PIPER_VOICES_ROOT", str(Path.home() / ".cache" / "piper-voices"))
    from integrations.opencode_voice_bridge import voice_files
    from piper import PiperVoice
    from piper.config import SynthesisConfig

    modelo, config = voice_files("faber-medium")
    voz = PiperVoice.load(str(modelo), config_path=str(config) if config else None)
    # Ritmo mais lento: mantém a leitura da legenda abaixo de 17 caracteres/segundo.
    sintese = SynthesisConfig(length_scale=1.22)
    amostra = 22050

    roteiro = json.loads((PILOT / "roteiro.json").read_text(encoding="utf-8"))
    AUDIO.mkdir(parents=True, exist_ok=True)
    cenas, cursor = [], 0.0
    for cena in roteiro["cenas"]:
        partes, dentro = [], LEAD
        for i, texto in enumerate(cena["narracao"]):
            wav = AUDIO / f"{cena['id']}_{i:02d}.wav"
            if not wav.exists():
                with wave.open(str(wav), "wb") as stream:
                    stream.setnchannels(1)
                    stream.setsampwidth(2)
                    stream.setframerate(amostra)
                    voz.synthesize_wav(texto, stream, syn_config=sintese)
            dur = duracao(wav)
            partes.append({"texto": texto, "wav": wav.name, "inicio": dentro, "duracao": dur})
            dentro += dur + GAP
        duracao_cena = dentro - GAP + TAIL
        cenas.append({"id": cena["id"], "titulo": cena["titulo"], "inicio": cursor,
                      "duracao": duracao_cena, "partes": partes,
                      "audio_cena": f"{cena['id']}.wav"})
        cursor += duracao_cena
        print(f"{cena['id']}: {duracao_cena:6.2f}s | {len(partes)} falas")

    indice = {"cenas": cenas, "duracao_total": cursor,
              "voz": "sintetica_piper_pt_BR-faber-medium",
              "lead": LEAD, "gap": GAP, "tail": TAIL}
    (OUT / "audio_index.json").write_text(json.dumps(indice, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    minutos, segundos = divmod(cursor, 60)
    print(f"Duração total prevista: {int(minutos)}min{segundos:04.1f}s")


if __name__ == "__main__":
    main()

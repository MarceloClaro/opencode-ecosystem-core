"""Montagem do vídeo R1437: cenas em Pillow + FFmpeg, narração Piper já gerada.

Executar com o venv de renderização (Pillow):
  /tmp/opencode/render-core-venv/bin/python pilots/r1437-core-apresentacao/build.py [--cena S01]

Sem rede, sem Remotion, sem publicação. O QC técnico não substitui revisão humana.
"""
from __future__ import annotations

import argparse
import concurrent.futures as futures
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import render

ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "pilots" / "r1437-core-apresentacao"
OUT = PILOT / "out"
SEG = OUT / "segmentos"
W, H, FPS = render.W, render.H, render.FPS
FFMPEG = os.environ.get("FFMPEG_BIN", "ffmpeg")
CORE_PY = ROOT / ".venv" / "bin" / "python"


def sh(args: list[str], *, entrada=None) -> subprocess.CompletedProcess:
    return subprocess.run(args, input=entrada, capture_output=True, check=True)


def _silencio(segundos: float, rate: int) -> bytes:
    return b"\x00\x00" * int(round(segundos * rate))


def audio_da_cena(cena: dict) -> Path:
    alvo = OUT / "audio" / cena["audio_cena"]
    if alvo.exists():
        return alvo
    alvo.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / "audio" / cena["partes"][0]["wav"]), "rb") as primeira:
        rate = primeira.getframerate()
    quadros = int(round(cena["duracao"] * FPS))
    frames_alvo = int(round((quadros / FPS) * rate))
    with wave.open(str(alvo), "wb") as saida:
        saida.setnchannels(1)
        saida.setsampwidth(2)
        saida.setframerate(rate)
        saida.writeframes(_silencio(0.45, rate))
        for i, parte in enumerate(cena["partes"]):
            with wave.open(str(OUT / "audio" / parte["wav"]), "rb") as w:
                if w.getframerate() != rate:
                    raise ValueError("Taxa de amostragem divergente na narração")
                saida.writeframes(w.readframes(w.getnframes()))
            if i + 1 < len(cena["partes"]):
                saida.writeframes(_silencio(0.35, rate))
        saida.writeframes(_silencio(0.60, rate))
    # A cena é fechada num número inteiro de quadros: áudio e vídeo têm a mesma duração.
    with wave.open(str(alvo), "rb") as w:
        dados = w.readframes(w.getnframes())
    if len(dados) < frames_alvo * 2:
        dados += _silencio((frames_alvo * 2 - len(dados)) / 2, rate)
    else:
        dados = dados[:frames_alvo * 2]
    with wave.open(str(alvo), "wb") as saida:
        saida.setnchannels(1)
        saida.setsampwidth(2)
        saida.setframerate(rate)
        saida.writeframes(dados)
    return alvo


def renderiza_cena(pacote: dict) -> str:
    cena = pacote["cena"]
    indice, total = pacote["indice"], pacote["total"]
    inicio, duracao = pacote["inicio"], pacote["duracao"]
    alvo = SEG / f"{cena['id']}.mp4"
    quadros = int(round(duracao * FPS))
    if not (alvo.exists() and alvo.stat().st_size > 10000):
        camadas = render.camadas(cena, indice, total)
        wav = audio_da_cena(pacote["audio"])
        args = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
                "-i", str(wav), "-c:v", "libopenh264", "-b:v", "4M", "-maxrate", "6M",
                "-bufsize", "8M", "-pix_fmt", "yuv420p", "-threads", "1", "-c:a", "aac", "-b:a", "128k",
                "-t", f"{quadros / FPS:.3f}", "-movflags", "+faststart", str(alvo)]
        proc = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            for i in range(quadros):
                t = i / FPS
                img = render.frame(camadas, t, (inicio + t) / pacote["total_geral"])
                proc.stdin.write(img.tobytes())
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError(proc.stderr.read().decode("utf-8", "replace")[-2000:])
        except Exception:
            proc.kill()
            erro = proc.stderr.read().decode("utf-8", "replace")[-2000:]
            (OUT / f"ffmpeg-{cena['id']}.err.log").write_text(erro, encoding="utf-8")
            raise RuntimeError(f"FFmpeg falhou em {cena['id']}: {erro[-800:]}")
    # Reempacotamento determinístico: vídeo copiado, áudio com duração exata da cena
    # e timescale múltiplo de 30, para que a taxa média de quadros seja 30/1.
    wav = audio_da_cena(pacote["audio"])
    temporario = alvo.with_suffix(".alinhado.mp4")
    sh([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(alvo), "-i", str(wav),
        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "apad", "-c:a", "aac", "-b:a", "128k",
        "-t", f"{quadros / FPS:.3f}", "-video_track_timescale", "15360", str(temporario)])
    temporario.replace(alvo)
    return f"{cena['id']}: {quadros} quadros"


def _quebra_legenda(texto: str) -> list[str]:
    palavras = texto.split()
    linhas, atual = [], ""
    for p in palavras:
        teste = f"{atual} {p}".strip()
        if atual and len(teste) > 46:
            linhas.append(atual)
            atual = p
        else:
            atual = teste
    if atual:
        linhas.append(atual)
    return linhas


def _cues_de_linha(texto: str, inicio: float, duracao: float) -> list[dict]:
    palavras = texto.split()
    total = len(texto) or 1
    # número de blocos necessário, balanceado por caracteres (evita caudas mínimas)
    blocos = max(1, math.ceil(total / 92))
    alvo = total / blocos
    grupos, atual = [], ""
    for p in palavras:
        teste = f"{atual} {p}".strip()
        if atual and len(grupos) < blocos - 1 and len(atual) >= alvo:
            grupos.append(atual)
            atual = p
        else:
            atual = teste
    if atual:
        grupos.append(atual)
    grupos = [g for g in grupos if g]
    peso = sum(len(g) for g in grupos) or 1
    cues, cursor = [], inicio
    for grupo in grupos:
        dur = duracao * len(grupo) / peso
        cues.append({"texto": grupo, "inicio": cursor, "fim": cursor + dur})
        cursor += dur
    return cues


def escreve_srt(indice: dict) -> Path:
    cues = []
    for cena in indice["cenas"]:
        for i, parte in enumerate(cena["partes"]):
            inicio = cena["inicio"] + parte["inicio"]
            # a legenda usa também o silêncio seguinte, sem invadir a fala seguinte
            extra = indice["gap"] if i + 1 < len(cena["partes"]) else indice["tail"]
            cues += _cues_de_linha(parte["texto"], inicio, parte["duracao"] + extra)
    cues.sort(key=lambda c: c["inicio"])
    # Nenhuma legenda fica curta demais para ser lida: funde com a vizinha.
    fundidas: list[dict] = []
    for cue in cues:
        dur = cue["fim"] - cue["inicio"]
        if dur < 0.8 and fundidas:
            anterior = fundidas[-1]
            texto = (anterior["texto"] + " " + cue["texto"]).replace("\n", " ")
            if len(_quebra_legenda(texto)) <= 2:
                anterior["texto"] = "\n".join(_quebra_legenda(texto))
                anterior["fim"] = cue["fim"]
                continue
        fundidas.append(dict(cue))
    cues = fundidas

    def ts(t: float) -> str:
        t = max(0.0, t)
        ms = int(round((t - int(t)) * 1000))
        total = int(t)
        return f"{total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d},{ms:03d}"

    blocos = [f"{i}\n{ts(c['inicio'])} --> {ts(c['fim'])}\n{c['texto']}" for i, c in enumerate(cues, 1)]
    alvo = OUT / "core-apresentacao.srt"
    alvo.write_text("\n\n".join(blocos) + "\n", encoding="utf-8")
    return alvo


def escreve_capitulos(indice: dict) -> Path:
    def ts(t: float) -> str:
        total = int(t)
        ms = int(round((t - total) * 1000))
        return f"{total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d}.{ms:03d}"

    partes = [";FFMETADATA1", "title=OpenCode Ecosystem Core — orquestração com evidência"]
    for cena in indice["cenas"]:
        partes += ["[CHAPTER]", "TIMEBASE=1/1000",
                   f"START={int(cena['inicio'] * 1000)}",
                   f"END={int((cena['inicio'] + cena['duracao']) * 1000)}",
                   f"title={cena['id']} · {cena['titulo']}"]
    alvo = OUT / "capitulos.ffmeta"
    alvo.write_text("\n".join(partes) + "\n", encoding="utf-8")
    return alvo


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cena", help="renderiza apenas uma cena (amostra)")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--montar", action="store_true", help="pula a renderização e só monta o vídeo final")
    args = parser.parse_args()

    roteiro = json.loads((PILOT / "roteiro.json").read_text(encoding="utf-8"))
    indice = json.loads((OUT / "audio_index.json").read_text(encoding="utf-8"))
    SEG.mkdir(parents=True, exist_ok=True)
    # Fecha cada cena num número inteiro de quadros e recalcula os inícios: a soma
    # passa a ser exatamente a duração do vídeo final.
    cursor = 0.0
    for c in indice["cenas"]:
        c["duracao"] = int(round(c["duracao"] * FPS)) / FPS
        c["inicio"] = cursor
        cursor += c["duracao"]
    indice["duracao_total"] = cursor
    (OUT / "audio_index.json").write_text(json.dumps(indice, ensure_ascii=False, indent=2) + "\n",
                                          encoding="utf-8")
    total_geral = indice["duracao_total"]
    por_id = {c["id"]: c for c in roteiro["cenas"]}
    pacotes = []
    for i, cena in enumerate(indice["cenas"], 1):
        pacotes.append({"cena": por_id[cena["id"]], "audio": cena,
                        "indice": i, "total": len(indice["cenas"]),
                        "inicio": cena["inicio"], "duracao": cena["duracao"],
                        "total_geral": total_geral})
    if args.cena:
        pacotes = [p for p in pacotes if p["cena"]["id"] == args.cena]
        with futures.ProcessPoolExecutor(max_workers=1) as pool:
            for r in pool.map(renderiza_cena, pacotes):
                print(r)
        return

    if not args.montar:
        with futures.ProcessPoolExecutor(max_workers=args.workers) as pool:
            for r in pool.map(renderiza_cena, pacotes):
                print(r, flush=True)

    lista = OUT / "concat.txt"
    lista.write_text("".join(f"file '{SEG / (c['id'] + '.mp4')}'\n" for c in indice["cenas"]), encoding="utf-8")
    bruto = OUT / "bruto.mp4"
    sh([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
        "-i", str(lista), "-c", "copy", str(bruto)])

    srt = escreve_srt(indice)
    caps = escreve_capitulos(indice)
    final = OUT / "core-apresentacao.mp4"
    sh([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(bruto),
        "-i", str(srt), "-f", "ffmetadata", "-i", str(caps),
        "-map", "0:v", "-map", "0:a", "-map", "1", "-map_metadata", "2", "-map_chapters", "2",
        "-c:v", "libopenh264", "-b:v", "4M", "-maxrate", "6M", "-bufsize", "8M",
        "-pix_fmt", "yuv420p", "-r", "30", "-fps_mode", "cfr",
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,alimiter=limit=0.80:level=false",
        "-c:a", "aac", "-b:a", "128k", "-video_track_timescale", "15360",
        "-c:s", "mov_text", "-metadata", "title=OpenCode Ecosystem Core — orquestração com evidência",
        "-metadata:s:s:0", "language=por", "-disposition:s:0", "0", str(final)])

    timeline = {"duracao_total": total_geral, "fps": FPS, "largura": W, "altura": H,
                "cenas": [{"id": c["id"], "inicio": c["inicio"], "duracao": c["duracao"]} for c in indice["cenas"]]}
    (OUT / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    qc = subprocess.run([str(CORE_PY), "scripts/video_qa.py", "--video", str(final),
                         "--out", str(OUT / "qa.json"), "--expect-fps", "30/1",
                         "--loudness-target", "-16", "--loudness-tolerance", "2.0",
                         "--max-black", "0.4", "--contact-sheet", str(OUT / "contato.png")],
                        cwd=ROOT, capture_output=True, text=True)
    print(qc.stdout[-1200:] or qc.stderr[-1200:])

    hashes = {}
    for rel in ("roteiro.json", "claims.json", "render.py", "build.py", "audio.py"):
        hashes[rel] = hashlib.sha256((PILOT / rel).read_bytes()).hexdigest()
    manifesto = {
        "spec": "SPEC-935-R1437", "publicado": False, "revisao_humana": "pendente",
        "voz": indice["voz"], "rede": False, "remotion": False,
        "video": {"largura": W, "altura": H, "fps": FPS, "duracao": total_geral},
        "hashes": hashes,
        "saida": {"arquivo": final.name, "sha256": hashlib.sha256(final.read_bytes()).hexdigest(),
                  "bytes": final.stat().st_size, "legenda": srt.name, "capitulos": caps.name},
    }
    (OUT / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    print(f"OK: {final} ({total_geral/60:.1f} min)")


if __name__ == "__main__":
    main()

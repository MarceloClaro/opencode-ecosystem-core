#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gate de idioma da saída (SPEC-935-R1425).

O prompt-mestre desta skill está em chinês e obriga saída em português do
Brasil. Instrução não garante obediência: este gate confere o texto produzido.

Reprova linha com escrita chinesa, japonesa ou coreana, ou com pontuação de
largura total. Avisa sobre os usos de português europeu que o prompt proíbe.
Detecta violação; não garante que o texto esteja em português do Brasil
(inglês, por exemplo, não é detectado, pois Abstract e Keywords são legítimos).

Uso: python3 scripts/verificar_saida_ptbr.py <arquivo>
Saída: 0 aprovado, 1 reprovado, 2 erro de uso ou de leitura.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CJK = re.compile(
    r"[\u1100-\u11ff\u3000-\u303f\u3040-\u30ff\u3100-\u312f\u3130-\u318f\u31a0-\u31bf"
    r"\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef"
    r"\U00020000-\U0002b81f]"
)
PT_PT = re.compile(r"\b(ficheiros?|equipas?)\b", re.IGNORECASE)
MAX_BYTES = 20 * 1024 * 1024
LIMITES = (
    "Detecta escrita chinesa, japonesa ou coreana (inclui jamo, bopomofo e extensões CJK B/C) e "
    "dois usos de português europeu; reprova também referências com título nesses alfabetos; "
    "não garante que o texto esteja em português do Brasil e não detecta inglês."
)


def analisar(texto: str) -> dict:
    """Confere um texto e devolve erros por linha, avisos e o limite do gate."""
    erros = []
    avisos = []
    for numero, linha in enumerate(texto.splitlines(), start=1):
        achados = CJK.findall(linha)
        if achados:
            erros.append({
                "linha": numero,
                "tipo": "cjk",
                "ocorrencias": len(achados),
                "trecho": linha.strip()[:80],
            })
        for termo in sorted({achado.group(1).lower() for achado in PT_PT.finditer(linha)}):
            avisos.append({"linha": numero, "tipo": "pt-pt", "termo": termo})
    return {"aprovado": not erros, "erros": erros, "avisos": avisos, "limites": LIMITES}


def main(argv: "list[str] | None" = None) -> int:
    argumentos = list(sys.argv[1:] if argv is None else argv)
    if len(argumentos) != 1 or argumentos[0] in ("-h", "--help"):
        print("uso: verificar_saida_ptbr.py <arquivo>", file=sys.stderr)
        return 2
    caminho = Path(argumentos[0])
    try:
        if not caminho.is_file() or caminho.stat().st_size > MAX_BYTES:
            raise OSError("arquivo ausente ou acima do limite de 20 MiB")
        texto = caminho.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as erro:
        print(json.dumps({"aprovado": False, "erro": str(erro)}, ensure_ascii=False), file=sys.stderr)
        return 2
    resultado = analisar(texto)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["aprovado"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

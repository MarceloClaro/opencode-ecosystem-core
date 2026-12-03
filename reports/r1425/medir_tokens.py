#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mede tokens do prompt-mestre em chinês contra a tradução PT-BR (SPEC-935-R1425).

Não faz parte da suíte de testes e não é importado pelo Core. Exige
``tiktoken`` e ``tokenizers``, que devem ser instalados em ambiente
descartável, fora do ambiente do Core:

    python3 -m venv /tmp/tok && /tmp/tok/bin/pip install tiktoken tokenizers
    /tmp/tok/bin/python reports/r1425/medir_tokens.py \
        --hf Qwen3=/caminho/Qwen3/tokenizer.json \
        --hf DeepSeek-V3=/caminho/DeepSeek-V3/tokenizer.json

Os ``tokenizer.json`` são os publicados pelos modelos no Hugging Face. A
amostra em chinês é o trecho do prompt-mestre que vai do início até o marcador
de corte; a amostra em português é a tradução fiel desse mesmo trecho.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SKILL = ROOT / ".opencode" / "skills" / "artigo-cientifico-alto-impacto" / "SKILL.md"
BEGIN = "<!-- PROMPT-ORIGINAL:INICIO -->\n"
END = "\n<!-- PROMPT-ORIGINAL:FIM -->"
CUT = "【证据纪律（强制）】"  # a amostra termina antes deste título


def load_texts() -> tuple[str, str, str]:
    body = SKILL.read_text(encoding="utf-8").split(BEGIN, 1)[1].split(END, 1)[0]
    chinese = body[: body.index(CUT)].rstrip("\n")
    portuguese = (HERE / "amostra_ptbr.txt").read_text(encoding="utf-8").rstrip("\n")
    return body, chinese, portuguese


def build_counters(hf_specs: list[str]) -> dict:
    counters = {}
    try:
        import tiktoken

        for name in ("o200k_base", "cl100k_base"):
            encoding = tiktoken.get_encoding(name)
            counters[f"OpenAI {name}"] = lambda text, encoding=encoding: len(encoding.encode(text))
    except ImportError:
        print("aviso: tiktoken ausente; tokenizadores OpenAI não medidos", file=sys.stderr)
    if hf_specs:
        from tokenizers import Tokenizer

        for spec in hf_specs:
            label, _, path = spec.partition("=")
            tokenizer = Tokenizer.from_file(path)
            counters[label] = lambda text, tokenizer=tokenizer: len(
                tokenizer.encode(text, add_special_tokens=False).ids
            )
    return counters


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--hf", action="append", default=[], metavar="NOME=tokenizer.json")
    parser.add_argument("--json", action="store_true", help="imprime o resultado em JSON")
    args = parser.parse_args()

    body, chinese, portuguese = load_texts()
    counters = build_counters(args.hf)
    if not counters:
        print("nenhum tokenizador disponível", file=sys.stderr)
        return 2

    rows = []
    for label, count in counters.items():
        zh, pt, full = count(chinese), count(portuguese), count(body)
        rows.append({
            "tokenizador": label,
            "tokens_zh": zh,
            "tokens_pt": pt,
            "economia_zh_pct": round(100 * (1 - zh / pt), 1),
            "prompt_inteiro_zh": full,
            "prompt_inteiro_pt_estimado": round(full * pt / zh),
        })
    result = {
        "amostra": {
            "caracteres_zh": len(chinese), "bytes_zh": len(chinese.encode()),
            "caracteres_pt": len(portuguese), "bytes_pt": len(portuguese.encode()),
        },
        "prompt_inteiro": {"caracteres_zh": len(body), "bytes_zh": len(body.encode())},
        "linhas": rows,
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    sample = result["amostra"]
    print(
        f"amostra: chinês {sample['caracteres_zh']} caracteres / {sample['bytes_zh']} bytes; "
        f"PT-BR {sample['caracteres_pt']} caracteres / {sample['bytes_pt']} bytes"
    )
    print(f"{'tokenizador':22s} {'ZH':>6s} {'PT':>6s} {'economia':>9s} {'prompt ZH':>10s} {'prompt PT~':>11s}")
    for row in rows:
        print(
            f"{row['tokenizador']:22s} {row['tokens_zh']:6d} {row['tokens_pt']:6d} "
            f"{row['economia_zh_pct']:8.1f}% {row['prompt_inteiro_zh']:10d} {row['prompt_inteiro_pt_estimado']:11d}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

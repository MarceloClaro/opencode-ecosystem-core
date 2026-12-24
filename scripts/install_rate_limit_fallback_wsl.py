#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Instalador não destrutivo do plugin @azumag/opencode-rate-limit-fallback no WSL2
===============================================================================
1. Copia .opencode/rate-limit-fallback.json e .opencode/rate-limit-fallback.free.json
   para ~/opencode-ecosystem-core/.opencode/.
2. Registra @azumag/opencode-rate-limit-fallback@2.1.0 na chave "plugins" (OpenCode v2,
   ex.: 2.2.7) removendo qualquer entrada v1 antiga ("plugin" / @1.70.11).
   Use --v1 apenas se precisar explicitamente da versão legado 1.x.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

WIN_REPO = Path("/mnt/c/Users/marce/opencode-ecosystem-core")
WSL_REPO = Path.home() / "opencode-ecosystem-core"


def main() -> int:
    free_only = "--free-only" in sys.argv
    force_v1 = "--v1" in sys.argv
    if not WSL_REPO.is_dir():
        print(f"[ERRO] Repositório WSL2 não encontrado em {WSL_REPO}")
        return 1

    dst_dir = WSL_REPO / ".opencode"
    dst_dir.mkdir(parents=True, exist_ok=True)

    for fname in ("rate-limit-fallback.json", "rate-limit-fallback.free.json"):
        src = WIN_REPO / ".opencode" / fname
        if src.is_file():
            shutil.copy2(src, dst_dir / fname)

    if free_only:
        shutil.copy2(dst_dir / "rate-limit-fallback.free.json", dst_dir / "rate-limit-fallback.json")
        print("[MODO] Preset FREE-ONLY ativado em .opencode/rate-limit-fallback.json")
    else:
        print("[MODO] Preset BALANCEADO (ChatGPT/OpenAI -> Gemini -> Anthropic -> Ollama Cloud -> Free) ativado.")

    key = "plugin" if force_v1 else "plugins"
    pkg = "@azumag/opencode-rate-limit-fallback@1.70.11" if force_v1 else "@azumag/opencode-rate-limit-fallback@2.1.0"

    cfg_path = WSL_REPO / "opencode.json"
    if not cfg_path.is_file():
        print(f"[ERRO] {cfg_path} não encontrado")
        return 1

    shutil.copy2(cfg_path, str(cfg_path) + ".pre_plugin_v2.bak")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))

    # Remove entradas antigas (v1 e v2) para evitar conflito
    for k in ("plugins", "plugin"):
        if isinstance(cfg.get(k), list):
            cleaned = [p for p in cfg[k] if "@azumag/opencode-rate-limit-fallback" not in str(p)]
            if cleaned:
                cfg[k] = cleaned
            else:
                cfg.pop(k, None)

    entries = list(cfg.get(key) or [])
    entries.append(pkg)
    cfg[key] = entries

    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Registrado {pkg} na chave '{key}' de {cfg_path} (OpenCode v{'1' if force_v1 else '2'}, backup .pre_plugin_v2.bak criado).")
    print(f"[OK] MCPs preservados: {len(cfg.get('mcp', {}))} | Agentes: {len(cfg.get('agent', {}))} | Comandos: {len(cfg.get('command', {}))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

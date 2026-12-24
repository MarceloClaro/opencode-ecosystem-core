#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Remove chaves V1 incompatíveis com OpenCode v2 ('tools', 'permission' V1, 'permissions')."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, List


def strip_legacy_keys(obj: Any, path: str, found: List[str]) -> None:
    if isinstance(obj, dict):
        for bad_key in ("tools", "permission", "permissions"):
            if bad_key in obj:
                val = obj[bad_key]
                found.append(f"{path}.{bad_key}={val!r}" if path else f"{bad_key}={val!r}")
                obj.pop(bad_key, None)
        for key, val in list(obj.items()):
            strip_legacy_keys(val, f"{path}.{key}" if path else key, found)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            strip_legacy_keys(item, f"{path}[{idx}]", found)


def clean_file(cfg_path: Path) -> None:
    if not cfg_path.is_file():
        print(f"[SKIP] Não encontrado: {cfg_path}")
        return
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    found: List[str] = []
    strip_legacy_keys(data, "", found)
    print(f"[AUDIT] {cfg_path}: {len(found)} chave(s) legada(s) removida(s):")
    for item in found[:20]:
        print("  -", item)
    if found:
        shutil.copy2(cfg_path, str(cfg_path) + ".pre_v2_perm_clean.bak")
        cfg_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"[OK] Config limpa para OpenCode v2 (backup em {cfg_path}.pre_v2_perm_clean.bak)")


def main() -> None:
    targets = [
        Path.home() / "opencode-ecosystem-core" / "opencode.json",
        Path.home() / ".config" / "opencode" / "opencode.json",
    ]
    for target in targets:
        clean_file(target)


if __name__ == "__main__":
    main()

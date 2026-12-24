#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auditoria Completa & Integrador Não Destrutivo — OpenCode CLI ↔ Ecosystem Core (WSL2)
====================================================================================
1. Sincroniza APENAS os arquivos de integração seguros do Windows para o WSL2
   (preservando integralmente orchestrator.py, metabus.py e blackboard.py R999+).
2. Executa merge NÃO DESTRUTIVO em ~/opencode-ecosystem-core/opencode.json
   (com backup .bak), preservando todos os 29+ MCPs instalados, providers e modelo.
3. Varre:
   - AGENTS.md na raiz
   - Integridade de todos os {file:...} de agentes em opencode.json
   - Saúde dos comandos/executáveis de todos os MCPs ativos
   - Possíveis conflitos ou sombreamento em ~/.config/opencode/opencode.json
   - Roteador de domínios + ModelRouter + MetaBus
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List

WIN_REPO = Path("/mnt/c/Users/marce/opencode-ecosystem-core")
WSL_REPO = Path.home() / "opencode-ecosystem-core"

# Arquivos seguros para copiar do Windows -> WSL2 (NUNCA sobrescreve orchestrator/metabus/blackboard R999+)
SAFE_SYNC_FILES = [
    "AGENTS.md",
    "academic/universal_gap_solver.py",
    "integrations/opencode_cli.py",
    "integrations/model_router.py",
    "marceloclaro/cli.py",
    "tests/test_opencode_cli_integration.py",
    "tests/test_model_cost_orchestration.py",
    "tests/test_universal_gap_solver.py",
]


def sync_safe_files() -> List[str]:
    synced: List[str] = []
    if not WIN_REPO.is_dir():
        print(f"[AVISO] Repositório Windows não encontrado em {WIN_REPO}; pulando cópia.")
        return synced
    for rel in SAFE_SYNC_FILES:
        src = WIN_REPO / rel
        dst = WSL_REPO / rel
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.is_file():
                shutil.copy2(dst, str(dst) + ".pre_cli_sync.bak")
            shutil.copy2(src, dst)
            synced.append(rel)
    return synced


def audit_mcp_executables(config: Dict[str, Any], repo_dir: Path) -> Dict[str, Any]:
    mcps = config.get("mcp", {})
    healthy: List[str] = []
    disabled: List[str] = []
    issues: List[Dict[str, str]] = []

    for name, cfg in sorted(mcps.items()):
        if not isinstance(cfg, dict):
            continue
        if cfg.get("enabled", True) is False:
            disabled.append(name)
            continue
        mtype = cfg.get("type", "local")
        if mtype == "remote":
            if cfg.get("url"):
                healthy.append(name)
            else:
                issues.append({"mcp": name, "reason": "MCP remoto sem 'url'"})
            continue

        cmd = cfg.get("command") or []
        if not cmd:
            issues.append({"mcp": name, "reason": "MCP local sem 'command'"})
            continue

        exe = cmd[0]
        exe_ok = False
        extra_path = os.pathsep.join([
            os.environ.get("PATH", ""),
            str(Path.home() / ".local" / "bin"),
            str(Path.home() / ".elan" / "bin"),
            str(Path.home() / ".cargo" / "bin"),
            str(Path.home() / ".bun" / "bin"),
            "/usr/local/bin",
        ])
        if os.path.isabs(exe):
            exe_ok = os.path.isfile(exe) and os.access(exe, os.X_OK)
        else:
            exe_ok = shutil.which(exe, path=extra_path) is not None

        if not exe_ok:
            issues.append({"mcp": name, "reason": f"Executável não encontrado: {exe}"})
            continue

        # Se o 2º argumento for um arquivo .py/.js/.sh relativo ou absoluto, verifica existência
        script_issue = None
        if len(cmd) >= 2 and not cmd[1].startswith("-"):
            arg1 = cmd[1]
            if arg1.endswith((".py", ".js", ".mjs", ".cjs", ".sh")):
                p = Path(arg1) if os.path.isabs(arg1) else (repo_dir / arg1)
                if not p.is_file():
                    script_issue = f"Script não encontrado: {arg1}"

        if script_issue:
            issues.append({"mcp": name, "reason": script_issue})
        else:
            healthy.append(name)

    return {
        "total": len(mcps),
        "enabled_healthy": len(healthy),
        "disabled": disabled,
        "issues": issues,
    }


def audit_global_opencode_config(repo_mcps: Dict[str, Any]) -> Dict[str, Any]:
    global_paths = [
        Path.home() / ".config" / "opencode" / "opencode.json",
        Path.home() / ".config" / "opencode" / "config.json",
    ]
    found: List[Dict[str, Any]] = []
    for gp in global_paths:
        if gp.is_file():
            try:
                data = json.loads(gp.read_text(encoding="utf-8"))
                g_mcps = set((data.get("mcp") or {}).keys())
                overlap = sorted(g_mcps.intersection(set(repo_mcps.keys())))
                found.append({
                    "path": str(gp),
                    "mcp_count": len(g_mcps),
                    "shadowed_by_repo_mcps": overlap,
                    "has_model": data.get("model"),
                })
            except Exception as exc:
                found.append({"path": str(gp), "error": str(exc)})
    return {"global_configs": found}


def main() -> int:
    if not WSL_REPO.is_dir():
        print(f"[ERRO] Repositório WSL2 não encontrado em {WSL_REPO}")
        return 1

    synced = sync_safe_files()
    print(f"[SYNC] Arquivos integrados (R999+ preservado): {', '.join(synced)}")

    sys.path.insert(0, str(WSL_REPO))
    os.chdir(str(WSL_REPO))

    from integrations import opencode_cli
    from marceloclaro.cli import run_doctor

    # Merge NÃO DESTRUTIVO em ~/opencode-ecosystem-core/opencode.json
    cfg_path = str(WSL_REPO / "opencode.json")
    merged = opencode_cli.write_config(cfg_path, preserve_existing=True, create_backup=True)
    print(
        f"[MERGE] opencode.json atualizado (backup .bak criado): "
        f"{len(merged['agent'])} agentes roteáveis, "
        f"{len(merged['mcp'])} MCPs preservados, "
        f"{len(merged['command'])} comandos slash."
    )

    doctor = run_doctor()
    mcp_audit = audit_mcp_executables(merged, WSL_REPO)
    global_audit = audit_global_opencode_config(merged.get("mcp", {}))

    report = {
        "doctor_ok": doctor["ok"],
        "opencode_cli": doctor["opencode_cli"],
        "domains_count": len(doctor["domains_available"]),
        "metabus": doctor["metabus"],
        "mcp_executables": mcp_audit,
        "global_config_audit": global_audit,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if (doctor["ok"] and len(mcp_audit["issues"]) == 0) else 1


if __name__ == "__main__":
    sys.exit(main())

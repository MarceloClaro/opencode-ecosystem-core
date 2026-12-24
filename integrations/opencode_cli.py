# -*- coding: utf-8 -*-
"""
OpenCode CLI Integration — Integração com o OpenCode CLI (opencode.ai)
======================================================================
Gera, valida e sincroniza de forma NÃO DESTRUTIVA a configuração `opencode.json`
do repositório para que o OpenCode CLI reconheça:

1. O arquivo de instruções raiz `AGENTS.md`
2. O orquestrador primário `marceloclaro` + agentes essenciais e catálogo roteável
   (filtrando utilitários de documentação como README/TEMPLATE_HANDOFF)
3. Os servidores MCP do núcleo (`metacognitive-interconnect`, `antigravity-bridge`)
   preservando integralmente todos os demais MCPs e providers configurados pelo usuário
4. Comandos customizados integrados ao `.venv/bin/python` (`/doctor`, `/route-mcp`,
   `/mcp-profile`, `/metabus`, `/diagnose`, `/maswos`, `/reason`, `/route`, `/sdd`, `/tdd`, `/models`, `/economy`)

Uso:
    python3 -m integrations.opencode_cli            # mescla de forma não destrutiva em opencode.json
    python3 -m integrations.opencode_cli --check    # auditoria completa da configuração
    python3 -m integrations.opencode_cli --fresh    # gera estrutura limpa sem mesclar arquivo anterior
"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import sys
from typing import Any, Dict, List, Optional, Set

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(ROOT, "opencode.json")

# Arquivos de suporte/documentação no catálogo que NÃO são agentes executáveis
NON_ROUTABLE_AGENT_IDS: Set[str] = {
    "README",
    "TEMPLATE_HANDOFF",
    "DISPATCHER_ATIVACAO",
    "eval-runner",
    "literary-smoke-minimal",
}

# Wrapper portátil que prioriza .venv/bin/python no WSL2/Linux e cai para python3
_PY = "$([ -x .venv/bin/python ] && echo .venv/bin/python || echo python3)"

_FILE_REF_RE = re.compile(r"^\{file:(.+)\}$")


def _detect_python_executable(root: str = ROOT) -> str:
    """Retorna o caminho do Python do .venv se existir, ou 'python3'."""
    venv_py = os.path.join(root, ".venv", "bin", "python")
    if os.path.isfile(venv_py) and os.access(venv_py, os.X_OK):
        return venv_py
    return "python3"


def _catalog_agents() -> Dict[str, Any]:
    """Mapeia o catálogo de agentes roteáveis para o formato do OpenCode CLI."""
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    from marceloclaro.catalog_loader import load_catalog_definitions

    agents: Dict[str, Any] = {}
    for d in load_catalog_definitions():
        agent_id = d["agent_id"]
        if agent_id in NON_ROUTABLE_AGENT_IDS:
            continue
        agents[agent_id] = {
            "description": d["description"][:200],
            "mode": "subagent",
            "prompt": "{file:./agents/catalog/" + os.path.basename(d["source_file"]) + "}",
        }
    return agents


def _essential_agents() -> Dict[str, Any]:
    """Agentes essenciais do Core (researcher, coder, reviewer, writer, auditor)."""
    agents: Dict[str, Any] = {}
    agents_dir = os.path.join(ROOT, "agents")
    if not os.path.isdir(agents_dir):
        return agents
    for name in sorted(os.listdir(agents_dir)):
        if name.endswith(".md"):
            agent_id = os.path.splitext(name)[0]
            if agent_id in NON_ROUTABLE_AGENT_IDS:
                continue
            agents[agent_id] = {
                "description": f"Agente essencial do Core com protocolo SDD/TDD: {agent_id}",
                "mode": "subagent",
                "prompt": "{file:./agents/" + name + "}",
            }
    return agents


def _default_commands() -> Dict[str, Dict[str, str]]:
    """Comandos slash integrados ao OpenCode CLI usando .venv/bin/python quando disponível."""
    return {
        "doctor": {
            "template": (
                f"{_PY} -m marceloclaro.cli doctor"
            ),
            "description": "Audita a integração OpenCode CLI ↔ Ecosystem Core (AGENTS.md, opencode.json, MCPs e MetaBus)",
        },
        "route-mcp": {
            "template": (
                f"{_PY} -m marceloclaro.mcp_domain_router --task \"$ARGUMENTS\" --json"
            ),
            "description": "Detecta domínios, agentes especialistas e MCPs recomendados para uma tarefa",
        },
        "mcp-profile": {
            "template": (
                f"{_PY} -c \"import sys, json; sys.path.insert(0,'.'); "
                "from marceloclaro.mcp_domain_router import DOMAIN_PROFILES, apply_mcp_profile; "
                "arg = '$ARGUMENTS'.strip(); "
                "print(json.dumps(list(DOMAIN_PROFILES.keys()) + ['all_healthy'], ensure_ascii=False, indent=2) if not arg else "
                "json.dumps(apply_mcp_profile('opencode.json', [p.strip() for p in arg.split(',') if p.strip()], dry_run=True), ensure_ascii=False, indent=2))\""
            ),
            "description": "Lista perfis de MCP ou simula ativação (ex: /mcp-profile quantum, /mcp-profile video, /mcp-profile all_healthy)",
        },
        "metabus": {
            "template": (
                f"{_PY} -m marceloclaro.cli metabus"
            ),
            "description": "Exibe o status atual do MetaBus e da memória metacognitiva",
        },
        "cost-route": {
            "template": (
                f"{_PY} -m marceloclaro.cli cost-route $ARGUMENTS"
            ),
            "description": "Orquestra modelo ideal por custo, profundidade e qualidade com fallbacks pagos e free (ex: /cost-route --mode free_first revisar artigo prisma)",
        },
        "fallback-status": {
            "template": (
                f"{_PY} -m marceloclaro.cli fallback-status"
            ),
            "description": "Exibe saúde dos provedores, cooldowns ativos de rate-limit (429/quota) e modos de orçamento",
        },
        "gap-solve": {
            "template": (
                f"{_PY} -m marceloclaro.cli gap-solve $ARGUMENTS"
            ),
            "description": "Minera gaps científicos, correlaciona áreas convencionais/não convencionais, gera prova Lean 4 e contra-prova adversarial",
        },
        "lean-check": {
            "template": (
                f"{_PY} -m marceloclaro.cli lean-check $ARGUMENTS"
            ),
            "description": "Gera e verifica teorema formal em Lean 4 com recibo SHA-256 fail-closed (ex: /lean-check monotonic_error_bound)",
        },
        "diagnose": {
            "template": (
                f"{_PY} -c \"import sys; sys.path.insert(0,'.'); from scanners import diagnostic_pipeline; "
                "import json; print(json.dumps(diagnostic_pipeline.run(open('$ARGUMENTS').read() if '$ARGUMENTS' else 'ecosystem'), ensure_ascii=False, indent=2))\""
            ),
            "description": "Roda o pipeline de diagnóstico (5 scanners) sobre um arquivo",
        },
        "maswos": {
            "template": (
                f"{_PY} -c \"import sys; sys.path.insert(0,'.'); from academic import maswos_pipeline; "
                "print(maswos_pipeline.run('$ARGUMENTS').summary())\""
            ),
            "description": "Executa o pipeline acadêmico MASWOS Qualis A1 para um tópico",
        },
        "reason": {
            "template": (
                f"{_PY} -c \"import sys; sys.path.insert(0,'.'); from reasoning import multi_reasoning; "
                "r = multi_reasoning.reason('$ARGUMENTS'); print(r.engine, '->', r.conclusion)\""
            ),
            "description": "Raciocina sobre uma consulta com roteamento automático de motor",
        },
        "economy": {
            "template": (
                f"{_PY} -c \"import sys; sys.path.insert(0,'.'); from economy import token_economy; "
                "import json; print(json.dumps(token_economy.report(), ensure_ascii=False, indent=2))\""
            ),
            "description": "Relatório da economia de tokens (staking, slashing, fees)",
        },
        "models": {
            "template": (
                f"{_PY} -c \"import sys; sys.path.insert(0,'.'); from integrations.model_router import model_router; "
                "import json; print(json.dumps(model_router.list_all_models(), ensure_ascii=False, indent=2))\""
            ),
            "description": "Lista todos os modelos disponíveis nos providers OpenCode Go e OpenCode Zen",
        },
        "route": {
            "template": (
                f"{_PY} -c \"import sys; sys.path.insert(0,'.'); from integrations.model_router import model_router; "
                "import json; r = model_router.route('$ARGUMENTS' or 'coding'); "
                "print(json.dumps({'task_type': r.task_type, 'provider': r.provider_id, 'model': r.model_id, 'reason': r.reason, 'alternatives': [f'{p}/{m}' for p,m in r.alternatives]}, ensure_ascii=False, indent=2))\""
            ),
            "description": "Roteia uma tarefa para o melhor modelo (ex: /route quantum, /route video, /route coding, /route academic)",
        },
        "sdd": {
            "template": (
                f"{_PY} -c \"import sys; sys.path.insert(0,'.'); from sdd.spec_engine import spec_registry; "
                "import json; print(json.dumps(spec_registry.coverage_report(), ensure_ascii=False, indent=2))\""
            ),
            "description": "Relatório de cobertura SDD: specs formais e dinâmicas do ecossistema",
        },
        "tdd": {
            "template": (
                f"{_PY} -m pytest '$ARGUMENTS' -v --tb=short 2>&1 | tail -40"
            ),
            "description": "Executa a bateria de testes TDD (ex: /tdd tests/test_opencode_cli_integration.py)",
        },
    }


def _default_core_mcps(python_bin: Optional[str] = None) -> Dict[str, Any]:
    py = python_bin or _detect_python_executable(ROOT)
    return {
        "metacognitive-interconnect": {
            "type": "local",
            "command": [py, "mci/mcp_server.py"],
            "enabled": True,
        },
        "antigravity-bridge": {
            "type": "local",
            "command": [py, "integrations/antigravity/antigravity_mcp_server.py"],
            "enabled": True,
        },
    }


def build_config(
    existing_config: Optional[Dict[str, Any]] = None,
    preserve_existing: bool = True,
) -> Dict[str, Any]:
    """
    Monta o opencode.json completo do ecossistema.

    Quando `existing_config` é fornecido e `preserve_existing=True`, realiza
    uma mesclagem NÃO DESTRUTIVA: preserva todos os MCPs, providers, modelo
    ativo, tema e chaves customizadas do usuário, atualizando apenas os agentes
    do ecossistema (removendo utilitários não roteáveis), instruções e comandos.
    """
    agents = _essential_agents()
    agents.update(_catalog_agents())
    # O orquestrador primário prevalece sobre eventuais homônimos do catálogo
    agents.pop("marceloclaro", None)

    marceloclaro_agent = {
        "description": (
            "Orquestrador central metacognitivo do ecossistema: percebe "
            "(memória global), delega (attention routing + blackboard A2A + "
            "roteamento de domínios MCP), executa (SDD/TDD) e reflete "
            "(Reflexion). Ponto de entrada de todas as tarefas."
        ),
        "mode": "primary",
        "prompt": "{file:./marceloclaro/PROMPT.md}",
    }

    default_providers = {
        "opencode-go": {
            "options": {
                "apiKey": "{env:OPENCODE_API_KEY}",
                "baseURL": "https://opencode.ai/zen/go/v1",
            }
        },
        "opencode-zen": {
            "options": {
                "apiKey": "{env:OPENCODE_ZEN_API_KEY}",
                "baseURL": "https://opencode.ai/zen/v1",
            }
        },
    }

    base: Dict[str, Any] = copy.deepcopy(existing_config) if (existing_config and preserve_existing) else {}
    # OpenCode v2 removeu a chave raiz legada "tools" em favor de "permission"
    base.pop("tools", None)

    base.setdefault("$schema", "https://opencode.ai/config.json")
    base.setdefault("theme", "opencode")
    base.setdefault("model", "opencode-go/kimi-k2.7-code")
    base.setdefault("small_model", "opencode-go/deepseek-v4-flash")

    # Garante AGENTS.md nas instruções preservando demais instruções customizadas
    instructions = list(base.get("instructions", []))
    if "AGENTS.md" not in instructions:
        instructions.insert(0, "AGENTS.md")
    base["instructions"] = instructions

    # Preserva providers do usuário e garante opencode-go / opencode-zen
    providers = copy.deepcopy(base.get("provider", {}))
    for pid, pcfg in default_providers.items():
        providers.setdefault(pid, pcfg)
    base["provider"] = providers

    # Preserva agentes customizados do usuário, remove utilitários não roteáveis
    # e atualiza marceloclaro + essenciais + catálogo
    existing_agents = copy.deepcopy(base.get("agent", {}))
    for bad_id in NON_ROUTABLE_AGENT_IDS:
        existing_agents.pop(bad_id, None)
    merged_agents: Dict[str, Any] = {"marceloclaro": marceloclaro_agent}
    for aid, acfg in agents.items():
        merged_agents[aid] = acfg
    for aid, acfg in existing_agents.items():
        if aid not in merged_agents:
            if isinstance(acfg, dict) and "tools" in acfg:
                # OpenCode v2 removeu agent.*.tools em favor de permission rules
                acfg = {k: v for k, v in acfg.items() if k != "tools"}
            merged_agents[aid] = acfg
    base["agent"] = merged_agents

    # Preserva TODOS os MCPs instalados pelo usuário e garante os 2 MCPs do núcleo
    mcps = copy.deepcopy(base.get("mcp", {}))
    for mid, mcfg in _default_core_mcps().items():
        mcps.setdefault(mid, mcfg)
    base["mcp"] = mcps

    # Preserva comandos customizados e adiciona/atualiza os comandos do ecossistema
    commands = copy.deepcopy(base.get("command", {}))
    commands.update(_default_commands())
    base["command"] = commands

    return base


def write_config(
    path: str = CONFIG_PATH,
    preserve_existing: bool = True,
    create_backup: bool = True,
) -> Dict[str, Any]:
    existing: Optional[Dict[str, Any]] = None
    if preserve_existing and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            existing = json.load(f)
        if create_backup:
            shutil.copy2(path, path + ".bak")

    config = build_config(existing_config=existing, preserve_existing=preserve_existing)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return config


def audit_config(path: str = CONFIG_PATH, root: Optional[str] = None) -> Dict[str, Any]:
    """Executa auditoria estrutural profunda do opencode.json e artefatos ligados."""
    base_dir = root or os.path.dirname(os.path.abspath(path))
    report: Dict[str, Any] = {
        "ok": True,
        "config_path": path,
        "agents_count": 0,
        "mcp_count": 0,
        "mcp_enabled_count": 0,
        "commands_count": 0,
        "errors": [],
        "warnings": [],
    }

    if not os.path.exists(path):
        report["ok"] = False
        report["errors"].append("opencode.json não existe")
        return report

    try:
        with open(path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except Exception as exc:
        report["ok"] = False
        report["errors"].append(f"JSON inválido em opencode.json: {exc}")
        return report

    # 0. Verificar chaves raiz legadas removidas no OpenCode v2
    if "tools" in config:
        report["ok"] = False
        report["errors"].append(
            "Chave legada raiz 'tools' removida no OpenCode v2 presente em opencode.json"
        )

    # 1. Verificar instruções (AGENTS.md etc.)
    instructions = config.get("instructions", [])
    if "AGENTS.md" not in instructions:
        report["warnings"].append("AGENTS.md não está listado em instructions")
    for instr in instructions:
        instr_path = os.path.join(base_dir, instr)
        if not os.path.exists(instr_path):
            report["ok"] = False
            report["errors"].append(f"Arquivo de instrução ausente: {instr}")

    # 2. Verificar agentes e referências {file:...}
    agents = config.get("agent", {})
    report["agents_count"] = len(agents)
    if "marceloclaro" not in agents:
        report["ok"] = False
        report["errors"].append("Agente primário 'marceloclaro' ausente em agent")
    elif agents["marceloclaro"].get("mode") != "primary":
        report["warnings"].append("Agente 'marceloclaro' não está com mode='primary'")

    for bad_id in NON_ROUTABLE_AGENT_IDS:
        if bad_id in agents:
            report["warnings"].append(f"Arquivo utilitário não roteável registrado como agente: {bad_id}")

    missing_prompts: List[str] = []
    legacy_tools_agents: List[str] = []
    for aid, acfg in agents.items():
        if isinstance(acfg, dict) and "tools" in acfg:
            legacy_tools_agents.append(aid)
        prompt = acfg.get("prompt", "") if isinstance(acfg, dict) else ""
        if isinstance(prompt, str):
            m = _FILE_REF_RE.match(prompt.strip())
            if m:
                rel = m.group(1)
                target = os.path.normpath(os.path.join(base_dir, rel))
                if not os.path.exists(target):
                    missing_prompts.append(f"{aid} -> {rel}")
    if legacy_tools_agents:
        report["ok"] = False
        report["errors"].append(
            f"Chave legada 'tools' removida no OpenCode v2 presente em {len(legacy_tools_agents)} agente(s): "
            + ", ".join(legacy_tools_agents[:10])
        )
    if missing_prompts:
        report["ok"] = False
        report["errors"].append(
            f"Prompts de agentes inexistentes ({len(missing_prompts)}): "
            + ", ".join(missing_prompts[:10])
        )

    # 3. Verificar MCPs
    mcps = config.get("mcp", {})
    report["mcp_count"] = len(mcps)
    report["mcp_enabled_count"] = sum(
        1 for m in mcps.values() if isinstance(m, dict) and m.get("enabled", True)
    )
    if "metacognitive-interconnect" not in mcps:
        report["ok"] = False
        report["errors"].append("MCP nuclear 'metacognitive-interconnect' ausente")

    # 4. Verificar comandos essenciais
    commands = config.get("command", {})
    report["commands_count"] = len(commands)
    for req_cmd in ("doctor", "route-mcp", "mcp-profile", "metabus", "route", "sdd", "tdd"):
        if req_cmd not in commands:
            report["warnings"].append(f"Comando slash recomendado ausente: /{req_cmd}")

    if report["agents_count"] == 0:
        report["ok"] = False
        report["errors"].append("Nenhum agente configurado em opencode.json")

    return report


def check_config(path: str = CONFIG_PATH) -> bool:
    report = audit_config(path)
    if report["ok"]:
        print(
            f"opencode.json OK: {report['agents_count']} agentes, "
            f"{report['mcp_count']} MCP servers ({report['mcp_enabled_count']} ativos), "
            f"{report['commands_count']} comandos"
        )
    else:
        print("opencode.json COM ERROS:")
        for err in report["errors"]:
            print(f"  [ERRO] {err}")
    for warn in report["warnings"]:
        print(f"  [AVISO] {warn}")
    return bool(report["ok"])


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if check_config() else 1)
    fresh = "--fresh" in sys.argv
    cfg = write_config(preserve_existing=not fresh)
    print(
        f"opencode.json {'gerado do zero' if fresh else 'atualizado (merge não destrutivo)'} com "
        f"{len(cfg['agent'])} agentes, {len(cfg['mcp'])} MCP servers e {len(cfg['command'])} comandos."
    )

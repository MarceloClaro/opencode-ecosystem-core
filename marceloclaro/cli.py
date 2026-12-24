# -*- coding: utf-8 -*-
"""
CLI do Orquestrador MarceloClaro
================================
Interface de terminal (direta e interativa) para operar o ecossistema
OpenCode Ecosystem Core e auditar sua integração com o OpenCode CLI.

Uso:
    python3 -m marceloclaro.cli                 # menu interativo
    python3 -m marceloclaro.cli status          # status geral do ecossistema
    python3 -m marceloclaro.cli agents          # lista agentes registrados
    python3 -m marceloclaro.cli domains         # lista perfis de domínio MCP
    python3 -m marceloclaro.cli route <tarefa>  # roteia tarefa para domínios/agentes/MCPs
    python3 -m marceloclaro.cli metabus         # estado do MetaBus e memória metacognitiva
    python3 -m marceloclaro.cli doctor          # auditoria completa CLI ↔ Core

SAÍDA OBRIGATÓRIA: PORTUGUÊS BRASILEIRO FORMAL
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional

from marceloclaro.orchestrator import MarceloClaroOrchestrator

BANNER = r"""
==============================================================
   OPENCODE ECOSYSTEM CORE — Orquestrador MARCELOCLARO
   Metacognição distribuída: MetaBus + Blackboard + Reflexion
==============================================================
"""

MENU = """
[1] Listar agentes registrados (Agent Cards)
[2] Postar tarefa no Blackboard
[3] Reportar conclusão de tarefa
[4] Consultar memória metacognitiva (Global Workspace)
[5] Status geral do ecossistema
[6] Rotear tarefa por domínio (Agentes + MCPs)
[7] Executar diagnóstico de integração (doctor)
[0] Sair
"""


def _get_metabus_snapshot() -> Dict[str, Any]:
    """Retorna snapshot compatível com MetaBus (Core e R999+)."""
    from mci.metabus import metabus

    stats = metabus.get_stats() if hasattr(metabus, "get_stats") else {}
    recent = (
        metabus.memory.get_recent_context(5)
        if hasattr(metabus, "memory") and hasattr(metabus.memory, "get_recent_context")
        else []
    )
    return {
        "stats": stats,
        "recent_reflections_count": len(recent),
        "recent_reflections": recent,
    }


def run_doctor() -> Dict[str, Any]:
    """Executa diagnóstico unificado entre OpenCode CLI, MetaBus e Roteador de Domínios."""
    from integrations.opencode_cli import audit_config
    from marceloclaro.mcp_domain_router import DOMAIN_PROFILES

    cli_audit = audit_config()
    mb = _get_metabus_snapshot()
    return {
        "ok": bool(cli_audit.get("ok")),
        "opencode_cli": cli_audit,
        "domains_available": list(DOMAIN_PROFILES.keys()),
        "metabus": {
            "stats": mb["stats"],
            "recent_reflections_count": mb["recent_reflections_count"],
        },
    }


def dispatch_cli(argv: Optional[List[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)

    if args:
        cmd = args[0].lower()

        if cmd == "domains":
            from marceloclaro.mcp_domain_router import DOMAIN_PROFILES
            summary = {
                k: {
                    "label": v["label"],
                    "mcps": v["mcps"],
                    "agents_count": len(v["agents"]),
                }
                for k, v in DOMAIN_PROFILES.items()
            }
            print(json.dumps(summary, indent=2, ensure_ascii=False))
            return 0

        if cmd == "route":
            from marceloclaro.mcp_domain_router import build_routing_plan
            task = " ".join(args[1:]).strip() or "orquestrar tarefa geral"
            print(json.dumps(build_routing_plan(task), indent=2, ensure_ascii=False))
            return 0

        if cmd == "metabus":
            print(json.dumps(_get_metabus_snapshot(), indent=2, ensure_ascii=False))
            return 0

        if cmd == "cost-route":
            from integrations.model_router import model_router
            rest = args[1:]
            mode = "balanced"
            depth = None
            allow_paid = True
            task_parts: List[str] = []
            i = 0
            while i < len(rest):
                tok = rest[i]
                if tok == "--mode" and i + 1 < len(rest):
                    mode = rest[i + 1]
                    i += 2
                elif tok == "--depth" and i + 1 < len(rest):
                    depth = rest[i + 1]
                    i += 2
                elif tok == "--no-paid-fallback":
                    allow_paid = False
                    i += 1
                else:
                    task_parts.append(tok)
                    i += 1
            task_text = " ".join(task_parts).strip() or "implementar e testar modulo python"
            plan = model_router.route_for_demand(
                task_text,
                budget_mode=mode,
                depth=depth,
                allow_paid_fallback=allow_paid,
            )
            print(json.dumps(plan, indent=2, ensure_ascii=False))
            return 0

        if cmd == "fallback-status":
            from integrations.model_router import model_router
            print(json.dumps(model_router.status(), indent=2, ensure_ascii=False))
            return 0

        if cmd == "gap-solve":
            from academic.universal_gap_solver import synthesize_universal_gap_report
            proposal = " ".join(args[1:]).strip() or (
                "Proposta científica com vies metodologico, gap de replicacao externa e verificacao formal"
            )
            print(json.dumps(synthesize_universal_gap_report(proposal), indent=2, ensure_ascii=False))
            return 0

        if cmd == "lean-check":
            from dataclasses import asdict
            from academic.universal_gap_solver import verify_lean4_property
            prop = args[1].strip() if len(args) > 1 else "nonnegative_mitigation_gain"
            receipt = verify_lean4_property(prop)
            print(json.dumps(asdict(receipt), indent=2, ensure_ascii=False))
            return 0 if receipt.status in ("lean4_verified", "lean4_generated_unverified") else 1

        if cmd == "doctor":
            report = run_doctor()
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return 0 if report["ok"] else 1

        orchestrator = MarceloClaroOrchestrator()
        if cmd == "status":
            print(json.dumps(orchestrator.status(), indent=2, ensure_ascii=False))
            return 0
        if cmd == "agents":
            print(json.dumps(orchestrator.list_agents(), indent=2, ensure_ascii=False))
            return 0

        print(
            f"Comando desconhecido: {cmd}. "
            "Use: status, agents, domains, route, cost-route, fallback-status, gap-solve, lean-check, metabus ou doctor."
        )
        return 1

    orchestrator = MarceloClaroOrchestrator()
    print(BANNER)
    while True:
        print(MENU)
        choice = input("Escolha uma opção: ").strip()

        if choice == "1":
            print(json.dumps(orchestrator.list_agents(), indent=2, ensure_ascii=False))

        elif choice == "2":
            desc = input("Descrição da tarefa: ").strip()
            caps = input("Capacidades requeridas (separadas por vírgula, vazio = qualquer): ").strip()
            cap_list = [c.strip() for c in caps.split(",") if c.strip()]
            task_id = orchestrator.delegate(desc, cap_list)
            print(f"Tarefa postada: {task_id}")

        elif choice == "3":
            task_id = input("ID da tarefa: ").strip()
            agent_id = input("ID do agente executor: ").strip()
            result = input("Resultado (texto): ").strip()
            success = input("Sucesso? (s/n): ").strip().lower() != "n"
            orchestrator.report_completion(task_id, agent_id, result, success)
            print("Conclusão reportada. Reflexão metacognitiva disparada.")

        elif choice == "4":
            awareness = orchestrator.perceive()
            print(json.dumps(awareness, indent=2, ensure_ascii=False))

        elif choice == "5":
            print(json.dumps(orchestrator.status(), indent=2, ensure_ascii=False))

        elif choice == "6":
            from marceloclaro.mcp_domain_router import build_routing_plan
            task = input("Descreva a tarefa para roteamento: ").strip()
            print(json.dumps(build_routing_plan(task), indent=2, ensure_ascii=False))

        elif choice == "7":
            print(json.dumps(run_doctor(), indent=2, ensure_ascii=False))

        elif choice == "0":
            print("Encerrando o orquestrador. Até logo.")
            break

        else:
            print("Opção inválida.")
    return 0


def main():
    sys.exit(dispatch_cli())


if __name__ == "__main__":
    main()

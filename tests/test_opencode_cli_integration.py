# -*- coding: utf-8 -*-
"""
Testes TDD — Integração OpenCode CLI ↔ OpenCode Ecosystem Core
==============================================================
Valida:
  1. Presença de AGENTS.md na raiz do repositório
  2. Merge não destrutivo de opencode.json (preserva MCPs, providers e modelo)
  3. Filtragem de utilitários não roteáveis (README, TEMPLATE_HANDOFF, etc.)
  4. Backup .bak automático ao gravar opencode.json
  5. Auditoria profunda (audit_config) detectando arquivos/prompts ausentes
  6. Comandos slash integrados ao .venv (/doctor, /route-mcp, /mcp-profile, /metabus)
  7. Perfis de domínio no ModelRouter (quantum, video, geoprocessing, etc.)
  8. Novos subcomandos do CLI MarceloClaro (domains, route, metabus, doctor)
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from integrations import opencode_cli
from integrations.model_router import ModelRouter
from marceloclaro import cli as mc_cli


def test_agents_md_exists_at_repo_root():
    agents_md = Path(opencode_cli.ROOT) / "AGENTS.md"
    assert agents_md.is_file(), "AGENTS.md deve existir na raiz do repositório"
    content = agents_md.read_text(encoding="utf-8")
    assert "marceloclaro" in content
    assert "/route-mcp" in content
    assert "/doctor" in content


def test_build_config_non_destructive_merge_preserves_user_mcps_and_providers():
    existing = {
        "$schema": "https://opencode.ai/config.json",
        "theme": "custom-dark",
        "model": "openai/gpt-5.5",
        "instructions": ["CUSTOM_GUIDE.md"],
        "provider": {
            "openai": {"options": {"apiKey": "{env:OPENAI_API_KEY}"}},
        },
        "agent": {
            "README": {"mode": "subagent", "prompt": "{file:./agents/catalog/README.md}"},
            "TEMPLATE_HANDOFF": {"mode": "subagent", "prompt": "{file:./agents/catalog/TEMPLATE_HANDOFF.md}"},
            "meu-agente-custom": {"mode": "subagent", "description": "Custom", "prompt": "Olá"},
        },
        "mcp": {
            "polymath-labs-mcp": {"type": "local", "command": [".venv/bin/python", "polymath.py"], "enabled": True},
            "gis-analysis": {"type": "local", "command": [".venv/bin/python", "gis.py"], "enabled": True},
            "editor-local": {"type": "local", "command": [".venv/bin/python", "editor.py"], "enabled": True},
            "burp": {"type": "local", "command": ["burp-mcp"], "enabled": False},
            "metacognitive-interconnect": {
                "type": "local",
                "command": ["/home/user/opencode-ecosystem-core/.venv/bin/python", "mci/mcp_server.py"],
                "enabled": True,
            },
        },
        "command": {
            "meu-cmd": {"template": "echo ok", "description": "Comando do usuário"},
        },
    }

    merged = opencode_cli.build_config(existing_config=existing, preserve_existing=True)

    # Preservações críticas
    assert merged["theme"] == "custom-dark"
    assert merged["model"] == "openai/gpt-5.5"
    assert "AGENTS.md" in merged["instructions"]
    assert "CUSTOM_GUIDE.md" in merged["instructions"]
    assert "openai" in merged["provider"]
    assert "opencode-go" in merged["provider"]
    assert "polymath-labs-mcp" in merged["mcp"]
    assert "gis-analysis" in merged["mcp"]
    assert "editor-local" in merged["mcp"]
    assert merged["mcp"]["burp"]["enabled"] is False
    # Preserva caminho .venv customizado do MCP nuclear
    assert merged["mcp"]["metacognitive-interconnect"]["command"][0].endswith(".venv/bin/python")
    # Preserva agente e comando customizados
    assert "meu-agente-custom" in merged["agent"]
    assert "meu-cmd" in merged["command"]

    # Remoção de utilitários não roteáveis
    for bad in opencode_cli.NON_ROUTABLE_AGENT_IDS:
        assert bad not in merged["agent"], f"Utilitário não roteável não deve virar agente: {bad}"

    # Novos comandos slash com detecção de .venv
    for req in ("doctor", "route-mcp", "mcp-profile", "metabus", "route", "sdd", "tdd"):
        assert req in merged["command"]
        assert ".venv/bin/python" in merged["command"][req]["template"]


def test_write_config_creates_backup_and_preserves_mcps(tmp_path: Path):
    cfg_file = tmp_path / "opencode.json"
    initial = {
        "model": "google/gemini-2.5-pro",
        "mcp": {
            "colab-mcp": {"type": "local", "command": ["python3", "colab.py"], "enabled": True},
        },
    }
    cfg_file.write_text(json.dumps(initial), encoding="utf-8")

    result = opencode_cli.write_config(str(cfg_file), preserve_existing=True, create_backup=True)

    bak_file = tmp_path / "opencode.json.bak"
    assert bak_file.is_file()
    assert json.loads(bak_file.read_text(encoding="utf-8"))["model"] == "google/gemini-2.5-pro"
    assert "colab-mcp" in result["mcp"]
    assert "metacognitive-interconnect" in result["mcp"]
    assert result["model"] == "google/gemini-2.5-pro"


def test_audit_config_detects_missing_instructions_and_prompts(tmp_path: Path):
    cfg_file = tmp_path / "opencode.json"
    bad_cfg = {
        "instructions": ["AGENTS.md"],
        "agent": {
            "marceloclaro": {
                "mode": "primary",
                "prompt": "{file:./marceloclaro/INEXISTENTE.md}",
            }
        },
        "mcp": {},
        "command": {},
    }
    cfg_file.write_text(json.dumps(bad_cfg), encoding="utf-8")

    report = opencode_cli.audit_config(str(cfg_file), root=str(tmp_path))
    assert report["ok"] is False
    joined_errors = " | ".join(report["errors"])
    assert "AGENTS.md" in joined_errors
    assert "INEXISTENTE.md" in joined_errors
    assert "metacognitive-interconnect" in joined_errors


def test_model_router_supports_all_new_domain_profiles():
    router = ModelRouter(prefer_authenticated=False)
    for domain in (
        "quantum",
        "video",
        "geoprocessing",
        "notebooklm_colab",
        "science_maswos",
        "education_br",
        "engineering_rea",
    ):
        res = router.route(domain)
        assert res.profile.task_type == domain
        assert res.provider_id in ("opencode-go", "opencode-zen")
        assert len(res.alternatives) >= 1


def test_marceloclaro_cli_subcommands(capsys):
    rc_domains = mc_cli.dispatch_cli(["domains"])
    assert rc_domains == 0
    out_domains = json.loads(capsys.readouterr().out)
    assert "quantum" in out_domains
    assert "video" in out_domains
    assert "geoprocessing" in out_domains

    rc_route = mc_cli.dispatch_cli(["route", "simular", "circuito", "quantico", "qiskit"])
    assert rc_route == 0
    out_route = json.loads(capsys.readouterr().out)
    assert "quantum" in out_route["detected_domains"]
    assert "polymath-labs-mcp" in out_route["recommended_mcps"]

    rc_metabus = mc_cli.dispatch_cli(["metabus"])
    assert rc_metabus == 0
    out_metabus = json.loads(capsys.readouterr().out)
    assert isinstance(out_metabus, dict)


def test_opencode_v2_strips_legacy_agent_tools_and_audits(tmp_path):
    """OpenCode v2.2.7 rejeita chave raiz 'tools' e 'agent.*.tools'; build_config limpa e audit_config bloqueia."""
    legacy = {
        "tools": {"bash": True, "write": True},
        "agent": {
            "custom_legacy_agent": {
                "description": "Agente legado com chave tools",
                "mode": "subagent",
                "tools": {"write": True, "edit": True, "bash": True},
            }
        },
    }
    merged = opencode_cli.build_config(existing_config=legacy, preserve_existing=True)
    assert "tools" not in merged, "Chave raiz legada 'tools' não pode existir no OpenCode v2"
    for aid, acfg in merged["agent"].items():
        assert "tools" not in acfg, f"Agente {aid} não pode conter chave legada 'tools' no OpenCode v2"

    bad_cfg = tmp_path / "opencode.json"
    bad_cfg.write_text(
        json.dumps(
            {
                "tools": {"bash": True},
                "instructions": [],
                "agent": {
                    "marceloclaro": {
                        "mode": "primary",
                        "tools": {"bash": True},
                    }
                },
                "mcp": {"metacognitive-interconnect": {"enabled": True}},
                "command": {},
            }
        ),
        encoding="utf-8",
    )
    report = opencode_cli.audit_config(str(bad_cfg), root=str(tmp_path))
    assert report["ok"] is False
    assert any("raiz 'tools'" in err for err in report["errors"])
    assert any("agente(s)" in err for err in report["errors"])

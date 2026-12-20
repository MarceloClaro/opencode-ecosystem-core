"""Registro determinístico da busca multi-harness e das disposições de adoção.

SPEC-935-R1462. Somente leitura do Core: nenhuma configuração é alterada.
Os valores abaixo são transcrições das evidências coletadas via cache local,
CLIs e API pública do GitHub em 2026-12-19.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "federation/adoption-r1462.json"

CACHE = str(Path.home() / ".claude/plugins/plugin-directory-cache-v2.json")


def build_search_record() -> dict[str, Any]:
    environments = [
        {
            "environment": "claude_code",
            "evidence": CACHE,
            "cache_listings": 5404,
            "plugins_installed_in_store": 0,
            "findings": [
                "firecrawl v1.0.9; commit ed0161455938240010539e2cefb7b785352b3746; review done/by partner",
                "agentic-council v1.4.0; commit 36cf1d3338993408d5de9b86dcbd61432ca23db8; review none",
            ],
        },
        {
            "environment": "antigravity_cli",
            "evidence": "agy --version; agy mcp list; agy plugin list",
            "version": "1.5.25",
            "mcp_servers": 0,
            "plugins_installed": 0,
        },
        {
            "environment": "claude_cli",
            "evidence": "claude plugin list; claude mcp list; claude plugin marketplace list",
            "builtin_plugins_enabled": 5,
            "target_groups_installed": 0,
            "note": "conectores hospedados claude.ai explicam os 933 MCPs adiados do R1461",
        },
        {
            "environment": "github",
            "evidence": "api.github.com/repos/{owner}/{repo} e raw.githubusercontent.com",
            "auth": "token gh inválido; API pública utilizada",
            "repositories": [
                "firecrawl/firecrawl-claude-plugin",
                "dtsong/agentic-council",
                "anthropics/claude-for-financial-advisors",
            ],
        },
    ]
    groups = [
        {
            "group": "firecrawl",
            "repository": "firecrawl/firecrawl-claude-plugin",
            "version": "1.0.9",
            "reviewed_commit": "ed0161455938240010539e2cefb7b785352b3746",
            "declared_license": "MIT",
            "readme_license": "AGPL-3.0",
            "license_conflict": True,
            "reviewed_commit_has_license": False,
            "cli_repository": "firecrawl/cli",
            "cli_license_spdx": None,
            "requires_api_key": "FIRECRAWL_API_KEY",
            "requires_network": True,
            "license_authorization_date": "2026-12-20",
            "cli_package_license": "ISC",
            "licenses_authorized_by_operator": True,
            "disposition": "blocked",
            "reason": "Licenças AGPL/MIT e ISC autorizadas pelo operador em 2026-12-20; permanece a exigência de FIRECRAWL_API_KEY e rede paga",
        },
        {
            "group": "agentic_council",
            "repository": "dtsong/agentic-council",
            "version": "1.4.0",
            "reviewed_commit": "36cf1d3338993408d5de9b86dcbd61432ca23db8",
            "declared_license": "Apache-2.0",
            "directory_review": "none",
            "declared_platform": "Claude Code only",
            "third_party_agents_in_repo": 38,
            "third_party_skills_in_repo": 66,
            "imported_third_party_agents": 0,
            "imported_third_party_skills": 0,
            "third_party_scripts_executed": 0,
            "external_runtime_required": False,
            "disposition": "native_pattern",
            "reason": "adotar apenas o padrão de deliberação sobre A2A; artefatos do harness não são portáveis",
        },
        {
            "group": "financial_advisors",
            "repository": "anthropics/claude-for-financial-advisors",
            "version": "2.2.1",
            "declared_license": "Apache-2.0",
            "third_party_connectors": 30,
            "connector_with_empty_url": "snowflake",
            "maintained": False,
            "target_platform": "Claude Cowork",
            "handles_client_data": True,
            "disposition": "out_of_scope",
            "reason": "30 conectores SaaS regulados, manutenção encerrada e foco em Cowork",
        },
    ]
    payload: dict[str, Any] = {
        "schema": "opencode-core/adoption-search/v1",
        "spec": "SPEC-935-R1462",
        "date": "2026-12-19",
        "environments": environments,
        "groups": groups,
        "licenses_are_unambiguous": False,
        "installed_artifacts": [],
        "activated_artifacts": [],
        "side_effects": [],
    }
    payload["sha256"] = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload


def write_search_record() -> Path:
    """Persiste o registro. Não toca `opencode.json` nem `activated.json`."""
    OUTPUT.write_text(
        json.dumps(build_search_record(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return OUTPUT

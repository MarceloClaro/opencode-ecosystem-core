"""Ledger determinístico de licenças auditadas na R1463.

Registra apenas decisões de curadoria e evidências públicas. Não instala,
não habilita e não altera `opencode.json` ou `federation/activated.json`.
A autorização do operador é registrada como tal, não como parecer jurídico.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "federation/video-license-ledger-r1463.json"

AUTHORIZED_BY_OPERATOR = [
    "AGPL-3.0",
    "MIT",
    "CC-BY-NC-SA-4.0",
    "Elastic-2.0",
    "NO_LICENSE_DETECTED",
    "Apache-2.0",
    "ISC",
]
OPERATOR_DATE = "2026-12-20"


def _repo(
    repo: str,
    *,
    spdx: str,
    license_source: str,
    disposition: str,
    reason: str,
    evidence: str,
    restriction: str = "none",
    authorized_date: str | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "repo": repo,
        "spdx": spdx,
        "license_source": license_source,
        "disposition": disposition,
        "restriction": restriction,
        "reason": reason,
        "evidence": evidence,
    }
    if authorized_date:
        item["authorization_date"] = authorized_date
    return item


def build_license_ledger() -> dict[str, Any]:
    repositories = [
        _repo(
            "firecrawl/firecrawl-claude-plugin", spdx="MIT",
            license_source="LICENSE + GitHub API",
            disposition="authorized",
            reason="README declara AGPL-3.0; LICENSE e API declaram MIT. Ambos autorizados pelo operador.",
            evidence="https://github.com/firecrawl/firecrawl-claude-plugin/blob/main/LICENSE",
            authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "firecrawl/cli", spdx="ISC",
            license_source="package.json",
            disposition="authorized",
            reason="ISC autorizado pelo operador em 2026-12-20; ausência de LICENSE registrada como complemento.",
            evidence="https://github.com/firecrawl/cli/blob/main/package.json",
            authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "HKUDS/ViMax", spdx="MIT", license_source="LICENSE + GitHub API",
            disposition="authorized", reason="MIT confirmado no repositório oficial.",
            evidence="https://github.com/HKUDS/ViMax/blob/main/LICENSE",
            authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "HBAI-Ltd/Toonflow-app", spdx="MIT", license_source="LICENSE + package.json",
            disposition="authorized",
            reason="Fonte oficial diz MIT, embora o texto colado pelo operador dissesse Apache-2.0.",
            evidence="https://github.com/HBAI-Ltd/Toonflow-app/blob/master/LICENSE",
            authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "Hao0321/ai-short-drama", spdx="MIT", license_source="LICENSE + README",
            disposition="authorized", reason="MIT confirmado; usado apenas como referência conceitual.",
            evidence="https://github.com/Hao0321/ai-short-drama/blob/main/LICENSE",
            authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "chatfire-AI/huobao-drama", spdx="CC-BY-NC-SA-4.0",
            license_source="LICENSE",
            disposition="authorized",
            reason="Autorizado pelo operador em 2026-12-20; restrições de uso preservadas.",
            evidence="https://github.com/chatfire-AI/huobao-drama/blob/master/LICENSE",
            restriction="noncommercial_sharealike", authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "waooAI/waoowaoo", spdx="Elastic-2.0",
            license_source="LICENSE",
            disposition="authorized",
            reason="Autorizado pelo operador em 2026-12-20; restrição de serviço gerenciado preservada.",
            evidence="https://github.com/waooAI/waoowaoo/blob/main/LICENSE",
            restriction="no_hosted_service", authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "dramaclaw/dramaclaw", spdx="NO_LICENSE_DETECTED",
            license_source="nenhum arquivo de licença detectável",
            disposition="authorized",
            reason="Autorizado pelo operador em 2026-12-20; ausência de licença não é domínio público.",
            evidence="https://api.github.com/repos/dramaclaw/dramaclaw",
            authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "showlab/MovieAgent", spdx="NO_LICENSE_DETECTED",
            license_source="nenhum arquivo de licença detectável",
            disposition="authorized",
            reason="Autorizado pelo operador em 2026-12-20; uso restrito ao ambiente local.",
            evidence="https://api.github.com/repos/showlab/MovieAgent",
            authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "Anil-matcha/Open-AI-Micro-Drama-Generator", spdx="NO_LICENSE_DETECTED",
            license_source="nenhum arquivo de licença detectável",
            disposition="authorized",
            reason="Autorizado pelo operador em 2026-12-20; ausência de licença registrada, não presumida.",
            evidence="https://api.github.com/repos/Anil-matcha/Open-AI-Micro-Drama-Generator",
            authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "PAMPAS-Lab/awesome-ai-short-drama", spdx="NO_LICENSE_DETECTED",
            license_source="nenhum arquivo de licença detectável",
            disposition="authorized",
            reason="Autorizado pelo operador em 2026-12-20; curadoria permanece somente leitura.",
            evidence="https://api.github.com/repos/PAMPAS-Lab/awesome-ai-short-drama",
            authorized_date=OPERATOR_DATE,
        ),
        _repo(
            "Lightricks/LTX-Video", spdx="Apache-2.0",
            license_source="LICENSE + GitHub API",
            disposition="authorized",
            reason="Apache-2.0 autorizado pelo operador em 2026-12-20.",
            authorized_date=OPERATOR_DATE,
            evidence="https://github.com/Lightricks/LTX-Video/blob/main/LICENSE",
        ),
        _repo(
            "Wan-Video/Wan2.2", spdx="Apache-2.0",
            license_source="LICENSE.txt + GitHub API",
            disposition="authorized",
            reason="Apache-2.0 autorizado pelo operador em 2026-12-20.",
            authorized_date=OPERATOR_DATE,
            evidence="https://github.com/Wan-Video/Wan2.2/blob/main/LICENSE.txt",
        ),
        _repo(
            "62656456/ai-film-skills", spdx="Apache-2.0",
            license_source="LICENSE + GitHub API",
            disposition="authorized",
            reason="Apache-2.0 autorizado pelo operador em 2026-12-20.",
            authorized_date=OPERATOR_DATE,
            evidence="https://github.com/62656456/ai-film-skills/blob/main/LICENSE",
        ),
    ]
    payload: dict[str, Any] = {
        "schema": "opencode-core/video-license-ledger/v1",
        "spec": "SPEC-935-R1463",
        "date": OPERATOR_DATE,
        "authorized_by_operator": list(AUTHORIZED_BY_OPERATOR),
        "repositories": repositories,
        "installed_artifacts": [],
        "activated_artifacts": [],
        "side_effects": [],
        "legal_notice": "Autorização registrada como decisão do operador, não parecer jurídico.",
    }
    payload["sha256"] = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload


def write_license_ledger() -> Path:
    """Persiste o ledger. Não toca configuração nem instala nada."""
    OUTPUT.write_text(
        json.dumps(build_license_ledger(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return OUTPUT

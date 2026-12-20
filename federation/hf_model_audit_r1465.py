"""Ledger determinístico de metadados de modelos de vídeo no Hugging Face (R1465).

Registra apenas observações da API pública em 2026-12-20. Não baixa pesos,
tokenizers ou configs; não executa scripts; não altera configuração do Core.
`license: other` permanece pending_authorization até decisão explícita.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "federation/hf-model-audit-r1465.json"
OBSERVED_AT = "2026-12-20"
SOURCE = "https://huggingface.co/api/models/{id}"
AUTHORIZED_SPDX = ["apache-2.0", "mit"]


def _entry(
    requested_as: str,
    *,
    hub_id: str | None,
    available: bool,
    license_spdx: str | None,
    disposition: str,
    note: str,
    sha: str | None = None,
    substituted_by: str | None = None,
    substitution_reason: str | None = None,
    gated: Any = False,
    last_modified: str | None = None,
    downloads: int | None = None,
    likes: int | None = None,
    weight_files: int | None = None,
    pipeline: str | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "requested_as": requested_as,
        "hub_id": hub_id,
        "available": available,
        "sha": sha,
        "license": license_spdx,
        "gated": gated,
        "disposition": disposition,
        "last_modified": last_modified,
        "downloads": downloads,
        "likes": likes,
        "weight_files": weight_files,
        "pipeline": pipeline,
        "source": SOURCE.format(id=hub_id) if hub_id else
                  "https://huggingface.co/api/models?search=Kandinsky+6.0+Video",
        "observed_at": OBSERVED_AT,
        "note": note,
    }
    if substituted_by:
        item["substituted_by"] = substituted_by
        item["substitution_reason"] = substitution_reason
    return item


def build_model_audit() -> dict[str, Any]:
    models = [
        _entry(
            "Lightricks/LTX-2.5 (unsloth/LTX-2.5-GGUF)",
            hub_id="Lightricks/LTX-2.5", available=True, license_spdx="other",
            disposition="pending_authorization", sha="69ecadd49325",
            gated="auto", last_modified="2026-11-26", downloads=3407951,
            likes=16372, weight_files=14, pipeline="image-to-video",
            note="Tabela diz 'LTX-2.x / Comercial'; Hub declara license=other e gated=auto. "
                 "Repo distinto de Lightricks/LTX-Video (Apache-2.0, autorizado na R1463).",
        ),
        _entry(
            "Wan-AI/Wan2.2-I2V-A14B (lightx2v / QuantStack GGUF)",
            hub_id="Wan-AI/Wan2.2-I2V-A14B", available=True, license_spdx="apache-2.0",
            disposition="authorized", sha="206a9ee1b7bf", gated=False,
            last_modified="2025-08-07", downloads=9868, likes=1022,
            weight_files=12, pipeline="image-to-video",
            note="Apache-2.0 confirmado; variantes destilada e GGUF auditadas separadamente.",
        ),
        _entry(
            "HunyuanVideo 1.5 (Tencent)",
            hub_id="tencent/HunyuanVideo-1.5", available=True, license_spdx="other",
            disposition="pending_authorization", sha="9b49404b3f5d", gated=False,
            last_modified="2025-12-25", downloads=1918, likes=680,
            weight_files=14, pipeline="text-to-video",
            note="Tabela diz 'Tencent Community (checar termos comerciais)'; Hub declara "
                 "license=other. Regime não listado na autorização do operador.",
        ),
        _entry(
            "Kandinsky 6.0 Video (Lite 3B / Pro 29B)",
            hub_id=None, available=False, license_spdx=None, disposition="not_found",
            note="Não localizado no Hub em 2026-12-20. A busca retornou apenas "
                 "ai-forever/KandinskyVideo (2023) e ai-forever/KandinskyVideo_1_1 (2024), "
                 "ambos apache-2.0. A alegação de MIT na tabela não foi confirmada; "
                 "nenhum modelo '6.0' foi inventado.",
            substituted_by="ai-forever/KandinskyVideo_1_1",
            substitution_reason="operator_decision_2026-12-20",
        ),
        _entry(
            "MiniMax H3 (pesos abertos 33B)",
            hub_id="MiniMaxAI/MiniMax-H3", available=True, license_spdx="other",
            disposition="pending_authorization", sha="12253298adb8", gated=False,
            last_modified="2026-11-24", downloads=6543638, likes=7504,
            weight_files=104, pipeline="image-text-to-video",
            note="Tabela diz 'MiniMax H3 Community'; Hub declara license=other. "
                 "Regime não listado na autorização do operador.",
        ),
        _entry(
            "Lightricks/LTX-2.5", hub_id="Lightricks/LTX-2.5", available=True,
            license_spdx="other", disposition="pending_authorization",
            sha="69ecadd49325", gated="auto", last_modified="2026-11-26",
            downloads=3407951, likes=16372, weight_files=14,
            pipeline="image-to-video",
            note="Registro individual do modelo base; license=other, gated=auto.",
        ),
        _entry(
            "unsloth/LTX-2.5-GGUF", hub_id="unsloth/LTX-2.5-GGUF", available=True,
            license_spdx="other", disposition="pending_authorization",
            sha="ac3c540c6025", gated=False, last_modified="2026-10-16",
            downloads=743235, likes=85, weight_files=28, pipeline="image-to-video",
            note="Quantização GGUF não gated, mas herda license=other do modelo base.",
        ),
        _entry(
            "Wan-AI/Wan2.2-I2V-A14B", hub_id="Wan-AI/Wan2.2-I2V-A14B",
            available=True, license_spdx="apache-2.0", disposition="authorized",
            sha="206a9ee1b7bf", gated=False, last_modified="2025-08-07",
            downloads=9868, likes=1022, weight_files=12, pipeline="image-to-video",
            note="Registro individual; Apache-2.0 confirmado no cardData.",
        ),
        _entry(
            "lightx2v/Wan2.2-Distill-Models", hub_id="lightx2v/Wan2.2-Distill-Models",
            available=True, license_spdx="apache-2.0", disposition="authorized",
            sha="52699089e1da", gated=False, last_modified="2026-10-19",
            downloads=122939, likes=152, weight_files=178, pipeline=None,
            note="Destilação de 4 passos; Apache-2.0 confirmado.",
        ),
    ]

    payload: dict[str, Any] = {
        "schema": "opencode-core/hf-model-audit/v1",
        "spec": "SPEC-935-R1465",
        "observed_at": OBSERVED_AT,
        "authorized_spdx": list(AUTHORIZED_SPDX),
        "models": models,
        "related_authorized": [
            {
                "hub_id": "QuantStack/Wan2.2-I2V-A14B-GGUF",
                "sha": "6c6717459277", "license": "apache-2.0",
                "disposition": "authorized", "gated": False,
                "last_modified": "2025-07-29", "downloads": 1591962,
                "likes": 490, "weight_files": 25, "pipeline": "image-to-video",
                "source": SOURCE.format(id="QuantStack/Wan2.2-I2V-A14B-GGUF"),
            },
            {
                "hub_id": "ai-forever/KandinskyVideo", "sha": "0a918d1e1984",
                "license": "apache-2.0", "disposition": "authorized",
                "gated": False, "last_modified": "2023-11-22", "downloads": 0,
                "likes": 9, "weight_files": 3, "pipeline": None,
                "source": SOURCE.format(id="ai-forever/KandinskyVideo"),
            },
            {
                "hub_id": "ai-forever/KandinskyVideo_1_1", "sha": "44fedf1e8054",
                "license": "apache-2.0", "disposition": "authorized",
                "gated": False, "last_modified": "2024-05-27", "downloads": 0,
                "likes": 9, "weight_files": 5, "pipeline": None,
                "source": SOURCE.format(id="ai-forever/KandinskyVideo_1_1"),
            },
        ],
        "weights_downloaded": [],
        "scripts_executed": [],
        "mcp_installed": [],
        "agents_registered": [],
        "skills_registered": [],
        "opencode_json_sha256": hashlib.sha256(
            (ROOT / "opencode.json").read_bytes()).hexdigest(),
        "activated_json_sha256": hashlib.sha256(
            (ROOT / "federation/activated.json").read_bytes()).hexdigest(),
        "legal_notice": "License=other permanece pendente; autorização é decisão do operador, "
                        "não parecer jurídico. Item não encontrado não é inventado.",
    }
    payload["sha256"] = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload


def write_model_audit() -> Path:
    """Persiste o ledger de metadados. Não baixa nada e não toca configuração."""
    OUTPUT.write_text(
        json.dumps(build_model_audit(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return OUTPUT

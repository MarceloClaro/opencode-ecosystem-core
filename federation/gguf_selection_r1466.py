"""Seleção pinada de GGUF leve e registro de download (R1466).

Baixa somente os três arquivos funcionalmente mínimos do Wan2.2-I2V-A14B
via huggingface_hub. Repositórios `license: other` são rejeitados por decisão
do operador. Nenhum runtime é executado.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "external/models/QuantStack/Wan2.2-I2V-A14B-GGUF"
OUTPUT = ROOT / "federation/gguf-download-r1466.json"
REPO_ID = "QuantStack/Wan2.2-I2V-A14B-GGUF"
REPO_SHA = "6c6717459277"
OBSERVED_AT = "2026-12-20"


def _file(file: str, size: int, sha256: str) -> dict[str, Any]:
    return {
        "repo_id": REPO_ID,
        "file": file,
        "size": size,
        "sha256": sha256,
        "license": "apache-2.0",
        "observed_at": OBSERVED_AT,
    }


SELECTION = [
    _file("HighNoise/Wan2.2-I2V-A14B-HighNoise-Q2_K.gguf", 5_300_957_696,
          "8426c0c02a2878f4f20c28a620a1516787045a7a56301f5b6a1d91198c15a8c1"),
    _file("LowNoise/Wan2.2-I2V-A14B-LowNoise-Q2_K.gguf", 5_300_957_696,
          "384b33bfebf1e3277abc2373b9d55d9672e49f3cfa92887161a6c72dd479ec5d"),
    _file("VAE/Wan2.1_VAE.safetensors", 253_815_318,
          "2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b"),
]

REJECTED = [
    {
        "repo_id": "unsloth/LTX-2.5-GGUF",
        "license": "other",
        "reason": "license=other; operador manteve pending em 2026-12-20; 479 GB no repo",
    },
    {
        "repo_id": "tencent/HunyuanVideo-1.5",
        "license": "other",
        "reason": "license=other; operador manteve pending em 2026-12-20",
    },
    {
        "repo_id": "MiniMaxAI/MiniMax-H3",
        "license": "other",
        "reason": "license=other; operador manteve pending em 2026-12-20",
    },
    {
        "repo_id": "Lightricks/LTX-2.5",
        "license": "other",
        "reason": "license=other e gated=auto; repo distinto de LTX-Video (Apache-2.0)",
    },
]


def download_selection() -> list[Path]:
    """Baixa exatamente os arquivos de SELECTION. Não executa nada além do Hub."""
    from huggingface_hub import hf_hub_download

    paths: list[Path] = []
    for item in SELECTION:
        path = hf_hub_download(
            repo_id=item["repo_id"],
            filename=item["file"],
            local_dir=str(BASE),
            repo_type="model",
        )
        paths.append(Path(path))
    return paths


def build_download_record() -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    for item in SELECTION:
        path = BASE / item["file"]
        present = path.is_file()
        actual_size = path.stat().st_size if present else None
        actual_sha = None
        if present:
            digest = hashlib.sha256()
            with path.open("rb") as handle:
                for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
                    digest.update(chunk)
            actual_sha = digest.hexdigest()
        files.append({
            **item,
            "path": str(path.relative_to(ROOT)),
            "present": present,
            "actual_size": actual_size,
            "size_matches": actual_size == item["size"],
            "actual_sha256": actual_sha,
            "sha256_matches": actual_sha == item["sha256"],
        })

    payload: dict[str, Any] = {
        "schema": "opencode-core/gguf-selection/v1",
        "spec": "SPEC-935-R1466",
        "observed_at": OBSERVED_AT,
        "repo_id": REPO_ID,
        "repo_sha": REPO_SHA,
        "files": files,
        "verified": all(f["size_matches"] and f["sha256_matches"] for f in files),
        "total_bytes": sum(item["size"] for item in SELECTION),
        "rejected": REJECTED,
        "runtime_executed": False,
        "scripts_executed": [],
        "mcp_installed": [],
        "agents_registered": [],
        "skills_registered": [],
        "opencode_json_sha256": hashlib.sha256(
            (ROOT / "opencode.json").read_bytes()).hexdigest(),
        "activated_json_sha256": hashlib.sha256(
            (ROOT / "federation/activated.json").read_bytes()).hexdigest(),
        "legal_notice": "Somente apache-2.0 autorizado; pesos baixados não são runtime integrado.",
    }
    payload["sha256"] = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload


def write_download_record() -> Path:
    OUTPUT.write_text(
        json.dumps(build_download_record(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return OUTPUT

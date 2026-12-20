"""Adoção curada do drama-skills e seu manifesto de proveniência (R1469).

Instala, como referência de bancos criativos, 9 das 12 skills de
``zenstory-ai/drama-skills`` em ``.opencode/skills/short-drama*``. O snapshot
pinado fica em ``external/video-studios/drama-skills``. Este módulo só lê e
hasheia arquivos: não executa scripts do pacote.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = ROOT / ".opencode/skills"
SNAPSHOT = ROOT / "external/video-studios/drama-skills"
OUTPUT = ROOT / "federation/drama-skills-install-r1469.json"

REPO = "zenstory-ai/drama-skills"
URL = "https://github.com/zenstory-ai/drama-skills.git"
COMMIT = "624e9ec85be0450262d1610b43f6cf7ab4ed9337"
COMMIT_DATE = "2026-12-18T23:20:16+08:00"
SPDX = "MIT"
LICENSE_SOURCE = "LICENSE (MIT, Copyright (c) 2026 drama-skills contributors) + GitHub API"
AUTHORIZATION_DATE = "2026-12-20"

SKILLS = (
    "short-drama",
    "short-drama-assets",
    "short-drama-develop",
    "short-drama-image-prompts",
    "short-drama-novel-analyze",
    "short-drama-review",
    "short-drama-storyboard",
    "short-drama-video-prompts",
    "short-drama-write",
)

EXCLUDED = (
    {
        "name": "short-drama-produce",
        "reason": "adaptadores de rede, chaves de API e geração paga; exige consentimento e provedor do operador",
    },
    {
        "name": "short-drama-edit",
        "reason": "subprocess/shutil com ffmpeg; sobrepõe ffmpeg-skill e video-editor-universal",
    },
    {
        "name": "short-drama-breakdown",
        "reason": "subprocess/shutil com ffmpeg/ffprobe para medir vídeo de referência",
    },
)

LIMITS = (
    "Conteúdo upstream em chinês; o agente responde no idioma do usuário, mas as instruções da skill são chinesas.",
    "short-drama/scripts/dashboard_server.py (servidor local com subprocess/urllib) é instalado como arquivo e não deve ser executado sem consentimento explícito.",
    "Nenhum script do pacote foi executado nesta rodada; são skills de referência e autoria.",
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _iter_files(base: Path) -> Iterator[Path]:
    for path in sorted(base.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            yield path


def installed_files() -> list[dict[str, Any]]:
    """Lista os arquivos instalados com hash e tamanho, sem cache de bytecode."""
    files: list[dict[str, Any]] = []
    for name in SKILLS:
        for path in _iter_files(SKILLS_ROOT / name):
            files.append({
                "path": str(path.relative_to(ROOT)),
                "sha256": _sha256(path),
                "bytes": path.stat().st_size,
            })
    return files


def build_manifest() -> dict[str, Any]:
    """Constrói o manifesto determinístico a partir do estado instalado."""
    files = installed_files()
    return {
        "schema": "opencode-core/skill-pack/v1",
        "spec": "SPEC-935-R1469",
        "observed_at": AUTHORIZATION_DATE,
        "authorization": f"operador autorizou a adoção em {AUTHORIZATION_DATE}",
        "source": {
            "repo": REPO,
            "url": URL,
            "commit": COMMIT,
            "commit_date": COMMIT_DATE,
            "spdx": SPDX,
            "license_source": LICENSE_SOURCE,
            "snapshot_path": str(SNAPSHOT.relative_to(ROOT)),
        },
        "skills": list(SKILLS),
        "excluded": [dict(item) for item in EXCLUDED],
        "limits": list(LIMITS),
        "files": files,
        "totals": {
            "files": len(files),
            "bytes": sum(item["bytes"] for item in files),
        },
        "runtime_executed": False,
        "mcp_installed": [],
        "agents_registered": [],
        "home_files_written": [],
        "opencode_json_sha256": _sha256(ROOT / "opencode.json"),
        "activated_json_sha256": _sha256(ROOT / "federation/activated.json"),
    }


def write_manifest() -> Path:
    """Grava o manifesto em ``federation/drama-skills-install-r1469.json``."""
    OUTPUT.write_text(
        json.dumps(build_manifest(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return OUTPUT

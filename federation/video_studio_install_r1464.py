"""Registro determinístico da instalação isolada de estúdios de vídeo (R1464).

Os repositórios são snapshots de código-fonte sob `external/video-studios/`.
Nenhum instalador, hook, pacote, modelo ou runtime de terceiro é executado.
Nenhuma configuração do Core é alterada.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "external/video-studios"
OUTPUT = ROOT / "federation/video-studio-install-r1464.json"

REPOSITORIES: list[dict[str, str]] = [
    {
        "name": "ai-short-drama",
        "repo": "Hao0321/ai-short-drama",
        "url": "https://github.com/Hao0321/ai-short-drama.git",
        "branch": "main",
        "commit": "a1a00d3949fedd74edb6830a79d189a2c76920db",
        "spdx": "MIT",
        "license_source": "LICENSE + GitHub API",
        "authorization_date": "2026-12-20",
        "path": "external/video-studios/ai-short-drama",
        "purpose": "referência de continuidade narrativa e contrato de série",
    },
    {
        "name": "ViMax",
        "repo": "HKUDS/ViMax",
        "url": "https://github.com/HKUDS/ViMax.git",
        "branch": "main",
        "commit": "6a7cccfd9c09e06d225f37ea4f66bdfbeb27dd55",
        "spdx": "MIT",
        "license_source": "LICENSE + GitHub API",
        "authorization_date": "2026-12-20",
        "path": "external/video-studios/ViMax",
        "purpose": "referência de direção agêntica, keyframes e Novel2Video",
    },
    {
        "name": "Toonflow-app",
        "repo": "HBAI-Ltd/Toonflow-app",
        "url": "https://github.com/HBAI-Ltd/Toonflow-app.git",
        "branch": "master",
        "commit": "51faf98863adbcdfce8058bd8cf01cc772f4f53f",
        "spdx": "MIT",
        "license_source": "LICENSE + package.json",
        "authorization_date": "2026-12-20",
        "path": "external/video-studios/Toonflow-app",
        "purpose": "referência de canvas, ativos reutilizáveis e pré-visualização 3D",
    },
    {
        "name": "COR-DO-SOLO",
        "repo": "MarceloClaro/COR-DO-SOLO",
        "url": "https://github.com/MarceloClaro/COR-DO-SOLO.git",
        "branch": "master",
        "commit": "fa212aacbabf831fa11bb393508074577abce379",
        "spdx": "NO_LICENSE_DETECTED",
        "license_source": "sem LICENSE detectável; autorização do operador para instalação",
        "authorization_date": "2026-12-20",
        "path": "external/video-studios/COR-DO-SOLO",
        "purpose": "referência de aplicação de visão computacional e laudo auditável",
    },
]

EXPECTED_COMMITS = {item["name"]: item["commit"] for item in REPOSITORIES}
LICENSE_NAMES = {"license", "license.md", "license.txt", "copying"}
SUSPICIOUS_PARTS = {
    "package.json", "requirements.txt", "pyproject.toml", "setup.sh",
    "install.sh", "postinstall", "hooks", "settings.json", ".mcp.json",
}


def _git(path: Path, *args: str) -> str | None:
    if not path.is_dir():
        return None
    try:
        result = subprocess.run(
            ["git", "-C", str(path), *args],
            capture_output=True, text=True, timeout=30, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_installation_record() -> dict[str, Any]:
    repositories: list[dict[str, Any]] = []
    for spec in REPOSITORIES:
        path = ROOT / spec["path"]
        installed = path.is_dir() and (path / ".git").exists()
        files: list[Path] = []
        if installed:
            files = [
                item for item in path.rglob("*")
                if item.is_file() and ".git" not in item.relative_to(path).parts
            ]
        head = _git(path, "rev-parse", "HEAD") if installed else None
        dirty = _git(path, "status", "--porcelain") if installed else None
        license_files = sorted(
            str(item.relative_to(path)) for item in files
            if item.name.lower() in LICENSE_NAMES
        )
        suspicious = sorted(
            str(item.relative_to(path)) for item in files
            if set(part.lower() for part in item.relative_to(path).parts) & SUSPICIOUS_PARTS
        )
        item = dict(spec)
        item.update({
            "installed": installed,
            "head_commit": head,
            "commit_matches": head == spec["commit"],
            "dirty_file_count": len(dirty.splitlines()) if dirty else 0,
            "file_count": len(files),
            "size_bytes": sum(file.stat().st_size for file in files),
            "license_files": license_files,
            "suspicious_files": suspicious[:40],
        })
        repositories.append(item)

    payload: dict[str, Any] = {
        "schema": "opencode-core/video-studio-install/v1",
        "spec": "SPEC-935-R1464",
        "date": "2026-12-20",
        "repositories": repositories,
        "opencode_json_sha256": _sha(ROOT / "opencode.json"),
        "activated_json_sha256": _sha(ROOT / "federation/activated.json"),
        "scripts_executed": [],
        "package_managers_executed": [],
        "models_downloaded": [],
        "mcp_installed": [],
        "agents_registered": [],
        "skills_registered": [],
        "runtime_integrated": False,
        "legal_notice": "Licenças autorizadas pelo operador; não é parecer jurídico.",
    }
    payload["sha256"] = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return payload


def write_installation_record() -> Path:
    """Persiste o inventário. Não executa nada nos repositórios instalados."""
    OUTPUT.write_text(
        json.dumps(build_installation_record(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return OUTPUT

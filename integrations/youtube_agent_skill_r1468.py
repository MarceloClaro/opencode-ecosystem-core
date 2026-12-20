"""Instalação nativa e proveniência do pacote youtube-agent-skill (R1468).

O pacote é instalado byte a byte em ``.opencode/skills/yt-*`` e o snapshot
pinado fica em ``external/youtube-agent-skill``. Este módulo só calcula
hashes e monta o manifesto: não executa as ferramentas nem altera o pacote.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = ROOT / ".opencode/skills"
SNAPSHOT = ROOT / "external/youtube-agent-skill"
OUTPUT = ROOT / "federation/youtube-agent-skill-r1468.json"

REPO = "MarceloClaro/youtube-agent-skill"
UPSTREAM = "Jakeschincariol/youtube-agent-skill"
URL = "https://github.com/MarceloClaro/youtube-agent-skill.git"
COMMIT = "a2feb2104981a375ffd4f87ee04f4f5344ac43c6"
COMMIT_DATE = "2026-09-16T09:31:59-04:00"
SPDX = "MIT"
LICENSE_SOURCE = "LICENSE (MIT, Copyright (c) 2026 Jake Schincariol) + GitHub API"
AUTHORIZATION_DATE = "2026-12-20"

SKILLS = (
    "yt-audit",
    "yt-chapters",
    "yt-comment",
    "yt-edit",
    "yt-package",
    "yt-plan",
    "yt-retention",
    "yt-script",
    "yt-seo",
    "yt-shorts",
    "yt-viral",
)

TOOLS = (
    "yt-chapters/chapters.py",
    "yt-edit/deadair.py",
    "yt-package/title.py",
    "yt-retention/retention.py",
    "yt-script/hookscore.py",
    "yt-viral/swipe.py",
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
        "spec": "SPEC-935-R1468",
        "observed_at": AUTHORIZATION_DATE,
        "authorization": f"operador autorizou instalação nativa em {AUTHORIZATION_DATE}",
        "source": {
            "repo": REPO,
            "upstream": UPSTREAM,
            "url": URL,
            "commit": COMMIT,
            "commit_date": COMMIT_DATE,
            "spdx": SPDX,
            "license_source": LICENSE_SOURCE,
            "snapshot_path": str(SNAPSHOT.relative_to(ROOT)),
        },
        "skills": list(SKILLS),
        "tools_executed_in_tests": list(TOOLS),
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
    """Grava o manifesto em ``federation/youtube-agent-skill-r1468.json``."""
    OUTPUT.write_text(
        json.dumps(build_manifest(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return OUTPUT

from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
from pathlib import Path

from integrations.drama_skills_r1469 import (
    COMMIT,
    EXCLUDED,
    SKILLS,
    build_manifest,
)

ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = ROOT / ".opencode/skills"
SNAPSHOT = ROOT / "external/video-studios/drama-skills"
MANIFEST = ROOT / "federation/drama-skills-install-r1469.json"

OPENCODE_JSON_SHA = "1c055dea8d2c1906799775145c04a142f8763acb1362822075ed142cb5d583d8"
ACTIVATED_JSON_SHA = "f88eff64f56910b35ec0bf461b6c846d1bb3062cc60dd14fda42dcf820a6cbd4"

FORBIDDEN_TEXT = (
    "api.openai.com",
    "api.minimax.io",
    "ark.cn-beijing.volces.com",
    "provider_adapters",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def installed_files(base: Path) -> list[Path]:
    return sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def test_nove_skills_instaladas_com_frontmatter() -> None:
    assert len(SKILLS) == 9
    for name in SKILLS:
        skill_md = SKILLS_ROOT / name / "SKILL.md"
        assert skill_md.is_file(), name
        frontmatter = skill_md.read_text(encoding="utf-8").split("---", 2)[1]
        match = re.search(r"^name:\s*(\S+)", frontmatter, re.MULTILINE)
        assert match and match.group(1) == name, name


def test_conteudo_identico_ao_snapshot_pinado() -> None:
    head = subprocess.run(["git", "-C", str(SNAPSHOT), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    assert head == COMMIT
    for name in SKILLS:
        upstream = SNAPSHOT / "skills" / name
        installed = SKILLS_ROOT / name
        relative_up = sorted(p.relative_to(upstream) for p in installed_files(upstream))
        relative_in = sorted(p.relative_to(installed) for p in installed_files(installed))
        assert relative_in == relative_up, name
        for rel in relative_up:
            assert sha256(installed / rel) == sha256(upstream / rel), f"{name}/{rel}"


def test_skills_excluidas_ausentes_com_motivo() -> None:
    assert {item["name"] for item in EXCLUDED} == {
        "short-drama-produce", "short-drama-edit", "short-drama-breakdown",
    }
    for item in EXCLUDED:
        assert not (SKILLS_ROOT / item["name"]).exists(), item["name"]
        assert item["reason"].strip()
    manifest = build_manifest()
    recorded = {item["name"]: item["reason"] for item in manifest["excluded"]}
    assert set(recorded) == {item["name"] for item in EXCLUDED}


def test_manifesto_registra_pin_licenca_e_hashes() -> None:
    manifest = build_manifest()
    assert manifest["source"]["commit"] == COMMIT
    assert manifest["source"]["spdx"] == "MIT"
    assert manifest["source"]["repo"] == "zenstory-ai/drama-skills"
    assert set(manifest["skills"]) == set(SKILLS)
    assert manifest["home_files_written"] == []
    assert manifest["runtime_executed"] is False
    for entry in manifest["files"]:
        path = ROOT / entry["path"]
        assert path.is_file(), entry["path"]
        assert sha256(path) == entry["sha256"]
        assert path.stat().st_size == entry["bytes"]
    assert manifest["totals"]["files"] == len(manifest["files"])
    assert manifest["totals"]["bytes"] == sum(f["bytes"] for f in manifest["files"])
    assert json.loads(MANIFEST.read_text(encoding="utf-8")) == manifest


def test_bancos_de_estilos_e_enredos_completos() -> None:
    genre_cards = sorted((SKILLS_ROOT / "short-drama-develop/references/genre-cards").glob("*.md"))
    form_cards = sorted((SKILLS_ROOT / "short-drama/references/form-cards").glob("*.md"))
    assert len(genre_cards) == 15
    assert len(form_cards) == 6
    asset_refs = SKILLS_ROOT / "short-drama-assets/references"
    assert (asset_refs / "asset-design-guide.md").is_file()
    assert (asset_refs / "continuity-and-locks.md").is_file()


def test_sem_provedores_pagos_instalados() -> None:
    for name in SKILLS:
        for path in installed_files(SKILLS_ROOT / name):
            if path.suffix not in {".py", ".md", ".json", ".yaml", ".yml", ".sh", ".mjs", ".ts", ".tsx"}:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for marker in FORBIDDEN_TEXT:
                assert marker not in text, f"{path}: {marker}"
            if path.suffix == ".py":
                tree = ast.parse(text)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            assert alias.name.split(".")[0] != "socket", f"{path}: socket"


def test_configuracao_e_home_inalterados() -> None:
    assert sha256(ROOT / "opencode.json") == OPENCODE_JSON_SHA
    assert sha256(ROOT / "federation/activated.json") == ACTIVATED_JSON_SHA
    manifest = build_manifest()
    assert manifest["opencode_json_sha256"] == OPENCODE_JSON_SHA
    assert manifest["activated_json_sha256"] == ACTIVATED_JSON_SHA
    assert manifest["home_files_written"] == []

"""R1438: extração das skills do Claude (.claude) para o Core.

Oráculo determinístico: lê apenas o repositório (sem rede, sem ``~/.claude``,
sem relógio). Os SHA-1 de blob upstream foram coletados na instalação e
gravados em ``origin.json``; aqui se prova igualdade com esse registro.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from reversa_universal.skill_dispatch import ReversaSkillDispatcher

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".opencode/skills/ffmpeg-skill"
ORIGIN = SKILL / "origin.json"
RECORD = ROOT / "federation/claude-skills-extraction-r1438.json"
UPSTREAM_REPO = "https://github.com/kajisho5/ffmpeg-skill"
UPSTREAM_COMMIT = "1ce2c186bf1dba96132d87274eee46df4f537e0e"
UPSTREAM_TREE = "961d47c243606abc968bb2cc215752f06cf73544"
LICENSE_BLOB = "6d76d5f6cce41e74b6cebdbf013faddf3abb1afe"
PROJECT_SKILLS = (
    "cp-apresentador-em-cena",
    "cp-direcao-de-edicao",
    "cp-estilo-por-referencia",
    "cp-extratora-de-referencia",
    "cp-lettering-com-hierarquia",
    "cp-motion-explicativo",
    "cp-variacoes-controladas",
    "meia-briefing-de-edicao",
    "meia-legendas-e-enquadramento",
    "meia-revisao-economia",
)
ALL_SKILLS = ("ffmpeg-skill", *PROJECT_SKILLS)
REPO_SKILL_ROOTS = (".opencode/skills", ".claude/skills", ".agents/skills", ".kiro/skills")
_FRONT_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
_NAME_RE = re.compile(r"(?m)^name:\s*[\"']?([^\"'\n]+?)[\"']?\s*$")


def git_blob_sha1(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> dict:
    assert path.is_file(), f"ausente: {path.relative_to(ROOT)}"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def installed() -> dict[str, Path]:
    """Árvore instalada, sem o bytecode que o uso normal da skill gera.

    Rodar ``python3 scripts/<nome>.py`` cria ``__pycache__/`` na pasta; o
    ``.gitignore`` raiz o ignora, então ele nunca chega a um clone.
    """
    assert SKILL.is_dir(), "skill ffmpeg-skill ausente em .opencode/skills"
    return {
        p.relative_to(SKILL).as_posix(): p
        for p in SKILL.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"
    }


def skill_name(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8", errors="replace")
    front = _FRONT_RE.match(text)
    if not front:
        return None
    match = _NAME_RE.search(front.group(1))
    return match.group(1).strip() if match else None


# R1438-1 ---------------------------------------------------------------------
def test_inventory_record_covers_all_claude_roots():
    record = load(RECORD)
    assert record["round"] == "R1438"
    assert record["spec"] == "specs/SPEC-935-R1438-extracao-skills-claude.md"
    roots = {root["label"]: root for root in record["roots"]}
    assert {"claude:user", "claude:project", "claude:plugins", "claude:windows"} <= set(roots)
    assert roots["claude:user"]["skills_found"] == 1
    assert roots["claude:project"]["skills_found"] == 10
    assert roots["claude:plugins"]["skills_found"] == 0
    assert roots["claude:windows"]["skills_found"] == 0
    for root in record["roots"]:
        # Caminhos portáteis: nada de diretório pessoal absoluto no registro.
        assert not root["path"].startswith(("/home/", "/mnt/c/Users/marce")), root["path"]

    skills = {item["name"]: item for item in record["skills"]}
    assert set(skills) == set(ALL_SKILLS)
    assert len(record["skills"]) == len(ALL_SKILLS)
    for name, item in skills.items():
        assert item["decision"] in {"installed_core_copy", "already_in_core"}, item
        assert item["federation_artifact_id"].startswith("claude:skill:"), item
        core_path = ROOT / item["core_path"]
        assert core_path.is_file(), item["core_path"]
        assert skill_name(core_path) == name
    ffmpeg = skills["ffmpeg-skill"]
    assert ffmpeg["decision"] == "installed_core_copy"
    assert ffmpeg["core_path"] == ".opencode/skills/ffmpeg-skill/SKILL.md"
    assert ffmpeg["federation_artifact_id"] == "claude:skill:user:ffmpeg-skill"
    for name in PROJECT_SKILLS:
        assert skills[name]["decision"] == "already_in_core"
        assert skills[name]["core_path"] == f".claude/skills/{name}/SKILL.md"
        assert skills[name]["governing_spec"] == "specs/SPEC-935-R1016-caixa-preta-skills.md"


# R1438-2 ---------------------------------------------------------------------
def test_ffmpeg_skill_installed_byte_identical():
    path = SKILL / "SKILL.md"
    assert path.is_file()
    front = _FRONT_RE.match(path.read_text(encoding="utf-8"))
    assert front
    data = yaml.safe_load(front.group(1))
    assert data["name"] == "ffmpeg-skill"
    assert "FFmpeg" in data["description"] and len(data["description"]) >= 40
    origin = load(ORIGIN)
    # Sem frontmatter do Core injetado: o SKILL.md é o blob upstream.
    assert git_blob_sha1(path) == origin["files"]["SKILL.md"]["git_blob_sha1"]
    assert "x-proveniencia" not in path.read_text(encoding="utf-8")


def test_origin_manifest_matches_installed_tree():
    origin = load(ORIGIN)
    assert origin["round"] == "R1438"
    assert origin["skill"] == "ffmpeg-skill"
    assert origin["repository"] == UPSTREAM_REPO
    assert origin["commit"] == UPSTREAM_COMMIT
    assert origin["tree"] == UPSTREAM_TREE
    assert origin["license"] == "MIT"
    assert origin["installed_from"] == "~/.claude/skills/ffmpeg-skill"
    assert origin["federation_artifact_id"] == "claude:skill:user:ffmpeg-skill"
    files = installed()
    manifest = origin["files"]
    assert set(files) - {"origin.json"} == set(manifest), (
        sorted(set(files) ^ set(manifest) - {"origin.json"}))
    for rel, entry in manifest.items():
        assert entry["sha256"] == sha256(files[rel]), rel
        assert entry["bytes"] == files[rel].stat().st_size, rel


def test_installed_files_survive_clone():
    """Nenhum arquivo instalado pode ser ignorado pelo git sem estar rastreado.

    ``.opencode/.gitignore`` (gerado pelo OpenCode) ignora ``package.json`` em
    qualquer profundidade, e os scripts da skill leem a versão desse arquivo.
    Arquivo rastreado não é afetado por regras de ignore.
    """
    if shutil.which("git") is None or not (ROOT / ".git").exists():
        pytest.skip("checkout sem git")
    paths = "\n".join(SKILL.relative_to(ROOT).joinpath(rel).as_posix() for rel in installed())
    result = subprocess.run(["git", "check-ignore", "--stdin"], cwd=ROOT, input=paths,
                            capture_output=True, text=True, check=False)
    assert result.returncode in (0, 1), result.stderr
    assert result.stdout.split() == [], result.stdout
    # O bytecode gerado pelo uso da skill continua fora de qualquer commit.
    bytecode = SKILL.relative_to(ROOT) / "scripts/__pycache__/probe.cpython-312.pyc"
    assert subprocess.run(["git", "check-ignore", "-q", bytecode.as_posix()], cwd=ROOT,
                          check=False).returncode == 0


def test_installed_files_match_pinned_upstream_blobs():
    origin = load(ORIGIN)
    files = installed()
    verification = origin["verification"]
    assert verification["upstream_commit"] == UPSTREAM_COMMIT
    assert verification["source_files"] == verification["identical_to_upstream"] == 156
    for rel, entry in origin["files"].items():
        assert re.fullmatch(r"[0-9a-f]{40}", entry["git_blob_sha1"]), rel
        assert git_blob_sha1(files[rel]) == entry["git_blob_sha1"], rel


# R1438-3 ---------------------------------------------------------------------
def test_mit_license_present_and_pinned():
    path = SKILL / "LICENSE"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert text.startswith("MIT License")
    assert "Copyright (c) 2026 kajisho5" in text
    assert "Permission is hereby granted, free of charge" in text
    assert "The above copyright notice and this permission notice shall be included" in text
    assert git_blob_sha1(path) == LICENSE_BLOB
    assert load(ORIGIN)["files"]["LICENSE"]["git_blob_sha1"] == LICENSE_BLOB


# R1438-4 ---------------------------------------------------------------------
def test_exclusions_declared_and_absent():
    files = installed()
    assert not [rel for rel in files if rel.startswith("docs/demos/")]
    assert "docs/demos.md" not in files
    manifest = load(ORIGIN)["files"]
    assert not [rel for rel in manifest if "__pycache__" in rel or rel.endswith(".pyc")]
    excluded = {item["pattern"]: item for item in load(ORIGIN)["excluded"]}
    assert {"docs/demos/*.gif", "docs/demos.md", "**/__pycache__/"} <= set(excluded)
    for item in excluded.values():
        assert isinstance(item["reason"], str) and len(item["reason"]) >= 20, item
        assert item["files"] >= 1 and item["bytes"] > 0, item
    assert excluded["docs/demos/*.gif"]["files"] == 71
    total = sum(path.stat().st_size for path in files.values())
    assert total < 3 * 1024 * 1024, total
    operational = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
    for path in operational:
        assert "docs/demos" not in path.read_text(encoding="utf-8"), path


# R1438-5 ---------------------------------------------------------------------
def test_project_skills_stay_single_source():
    for name in PROJECT_SKILLS:
        assert (ROOT / ".claude/skills" / name / "SKILL.md").is_file(), name
        assert not (ROOT / ".opencode/skills" / name).exists(), name


def test_no_duplicate_names_across_repo_skill_roots():
    found: dict[str, list[str]] = {name: [] for name in ALL_SKILLS}
    for root in REPO_SKILL_ROOTS:
        base = ROOT / root
        if not base.is_dir():
            continue
        for path in base.rglob("SKILL.md"):
            if ".archive" in path.parts:
                continue
            name = skill_name(path)
            if name in found:
                found[name].append(path.relative_to(ROOT).as_posix())
    assert all(len(paths) == 1 for paths in found.values()), found


# R1438-6 ---------------------------------------------------------------------
def test_dispatcher_resolves_all_extracted_skills():
    dispatcher = ReversaSkillDispatcher(ROOT)
    assert dispatcher.resolve_skill("ffmpeg-skill") == (SKILL / "SKILL.md").resolve()
    for name in PROJECT_SKILLS:
        expected = (ROOT / ".claude/skills" / name / "SKILL.md").resolve()
        assert dispatcher.resolve_skill(name) == expected, name


def test_mcp_server_not_activated():
    config = load(ROOT / "opencode.json")
    for name, entry in (config.get("mcp") or {}).items():
        assert "ffmpeg-skill" not in json.dumps(entry), name
    origin = load(ORIGIN)
    assert origin["activation"]["mcp_registered"] is False
    assert origin["activation"]["scripts_executed"] is False
    assert (SKILL / "mcp/server.py").is_file()

# -*- coding: utf-8 -*-
"""SPEC-935-R1424 — critérios executáveis da memória declarativa do usuário.

Fixtures 100% sintéticas (lições R873/R941): nenhum teste lê a exportação
real nem o diretório real de memória. Módulo ausente vira falha de asserção,
para que a fase RED registre ausência de comportamento, e não erro de coleta.
"""
from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PERSON_SLUG = "fulana-de-tal-sintetica"
PERSON_TOKEN = "zzterceiro"


def _mod(name: str):
    spec = importlib.util.find_spec(name)
    assert spec is not None, f"{name} ausente: comportamento ainda não implementado"
    return importlib.import_module(name)


def _md(name: str, description: str, body: str) -> str:
    return f'---\nname: "{name}"\ndescription: "{description}"\n---\n\n{body}\n'


def _make_export(base: Path) -> Path:
    """Exportação sintética com as quatro camadas, marcadores do Windows e ruído."""
    root = base / "claude-memory-sintetica"
    for layer in ("topics", "areas", "people"):
        (root / layer).mkdir(parents=True)
    (root / "profile.md").write_text(
        _md("profile", "Perfil sintético de teste", "- Programa em Python\n- Atua com Educação básica"),
        encoding="utf-8",
    )
    (root / "topics" / "ferramentas.md").write_text(
        _md("ferramentas", "Ferramentas sintéticas", "- Usa planilhas\n- Usa notebooks"),
        encoding="utf-8",
    )
    (root / "areas" / "projeto-zeta.md").write_text(
        _md("projeto-zeta", "Projeto sintético de exemplo", "- Estudo comparativo fictício\n- Sem dados reais"),
        encoding="utf-8",
    )
    (root / "people" / f"{PERSON_SLUG}.md").write_text(
        _md(PERSON_SLUG, "Pessoa fictícia de teste", f"- Registro {PERSON_TOKEN} fictício"),
        encoding="utf-8",
    )
    for rel in ("profile.md", "topics/ferramentas.md", f"people/{PERSON_SLUG}.md"):
        (root / (rel + ":Zone.Identifier")).write_text("[ZoneTransfer]\nZoneId=3\n", encoding="utf-8")
    (root / "notas.txt").write_text("arquivo não reconhecido", encoding="utf-8")
    return root


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, timeout=30, check=False,
    )


def _dump(value) -> str:
    return json.dumps(value, ensure_ascii=False)


# --------------------------------------------------------------------- C1
def test_c1_store_private_permissions_and_git_guard(tmp_path):
    um = _mod("integrations.user_memory")
    assert shutil.which("git"), "git é pré-requisito do guarda de versionamento"

    outside = um.UserMemoryStore(tmp_path / "estado" / "memoria")
    written = outside.remember("topics", "nota-teste", "Descrição sintética", "- conteúdo", dry_run=False)
    assert written["written"] is True
    assert stat.S_IMODE(outside.path.stat().st_mode) == 0o600
    assert stat.S_IMODE(outside.base.stat().st_mode) == 0o700
    status = outside.status()
    assert status["location_private"] is True
    assert status["location_reason"] == "outside_git"

    repo = tmp_path / "repo"
    repo.mkdir()
    assert _git(repo, "init", "-q").returncode == 0
    exposed = um.UserMemoryStore(repo / "mem")
    with pytest.raises(um.UserMemoryError) as refused:
        exposed.remember("topics", "nota-teste", "Descrição sintética", "- conteúdo", dry_run=False)
    assert refused.value.code == "store_location_versionable"
    assert not exposed.path.exists()
    exposed_status = exposed.status()
    assert exposed_status["location_private"] is False
    assert exposed_status["location_reason"] == "versionable"

    (repo / ".gitignore").write_text("mem/\n", encoding="utf-8")
    accepted = exposed.remember("topics", "nota-teste", "Descrição sintética", "- conteúdo", dry_run=False)
    assert accepted["written"] is True
    assert exposed.status()["location_reason"] == "git_ignored"


# --------------------------------------------------------------------- C2
def test_c2_import_reads_layers_and_ignores_zone_identifier(tmp_path):
    imp = _mod("integrations.claude_memory_import")
    root = _make_export(tmp_path)

    export = imp.read_export(root)

    by_id = {f"{entry['layer']}/{entry['name']}": entry for entry in export["entries"]}
    assert sorted(by_id) == [
        "areas/projeto-zeta",
        f"people/{PERSON_SLUG}",
        "profile/profile",
        "topics/ferramentas",
    ]
    assert export["rejected"] == []
    assert export["ignored"] == {"windows_zone_identifier": 3, "not_recognized": 1}
    profile = by_id["profile/profile"]
    assert profile["description"] == "Perfil sintético de teste"
    assert profile["content"] == "- Programa em Python\n- Atua com Educação básica"
    assert profile["source"]["kind"] == "claude-memory-export"
    assert profile["source"]["relative_path"] == "profile.md"
    assert profile["source"]["sha256"] == hashlib.sha256((root / "profile.md").read_bytes()).hexdigest()
    assert by_id["topics/ferramentas"]["source"]["relative_path"] == "topics/ferramentas.md"


def test_c2_import_rejects_unsafe_files_all_or_nothing(tmp_path):
    imp = _mod("integrations.claude_memory_import")
    um = _mod("integrations.user_memory")
    root = _make_export(tmp_path)
    outside = tmp_path / "fora.md"
    outside.write_text(_md("atalho", "fora da exportação", "- segredo externo"), encoding="utf-8")
    os.symlink(outside, root / "topics" / "atalho.md")
    (root / "topics" / "grande.md").write_text(
        _md("grande", "arquivo grande", "x" * (imp.MAX_FILE_BYTES + 1)), encoding="utf-8",
    )
    (root / "areas" / "sem-cabecalho.md").write_text("- sem frontmatter\n", encoding="utf-8")
    (root / "areas" / "Nome Invalido.md").write_text(_md("nome", "d", "- x"), encoding="utf-8")
    (root / "areas" / "divergente.md").write_text(_md("outro-nome", "d", "- x"), encoding="utf-8")
    (root / "topics" / "binario.md").write_bytes(
        b'---\nname: "binario"\ndescription: "d"\n---\n\xff\xfe\x00'
    )

    export = imp.read_export(root)

    assert {item["path"]: item["reason"] for item in export["rejected"]} == {
        "topics/atalho.md": "symlink",
        "topics/grande.md": "too_large",
        "areas/sem-cabecalho.md": "frontmatter_missing",
        "areas/Nome Invalido.md": "invalid_name",
        "areas/divergente.md": "name_mismatch",
        "topics/binario.md": "invalid_utf8",
    }
    store = um.UserMemoryStore(tmp_path / "estado")
    result = imp.apply_import(root, store)
    assert result["status"] == "rejected"
    assert result["counts"]["rejected"] == 6
    assert result["counts"]["new"] == 0
    assert not store.path.exists()
    assert "segredo externo" not in _dump(result)


def test_c2_empty_or_wrong_root_fails_closed(tmp_path):
    imp = _mod("integrations.claude_memory_import")
    um = _mod("integrations.user_memory")

    with pytest.raises(um.UserMemoryError) as missing:
        imp.read_export(tmp_path / "inexistente")
    assert missing.value.code == "export_root_invalid"

    outer = tmp_path / "externa"
    inner = _make_export(outer)
    with pytest.raises(um.UserMemoryError) as empty:
        imp.read_export(outer)
    assert empty.value.code == "export_empty"
    assert inner.name in empty.value.message


# --------------------------------------------------------------------- C3
def test_c3_plan_then_apply_is_idempotent_with_provenance(tmp_path):
    imp = _mod("integrations.claude_memory_import")
    um = _mod("integrations.user_memory")
    root = _make_export(tmp_path)
    store = um.UserMemoryStore(tmp_path / "estado")

    plan = imp.plan_import(root, store)
    assert plan["status"] == "planned"
    assert plan["dry_run"] is True
    assert plan["counts"] == {"new": 4, "updated": 0, "unchanged": 0, "ignored": 4, "rejected": 0}
    assert not store.path.exists()

    first = imp.apply_import(root, store)
    assert first["status"] == "imported"
    assert first["dry_run"] is False
    assert first["counts"]["new"] == 4

    again = imp.apply_import(root, store)
    assert again["counts"]["new"] == 0
    assert again["counts"]["updated"] == 0
    assert again["counts"]["unchanged"] == 4

    target = root / "areas" / "projeto-zeta.md"
    target.write_text(
        _md("projeto-zeta", "Projeto sintético de exemplo", "- Estudo comparativo fictício\n- Linha nova"),
        encoding="utf-8",
    )
    changed = imp.plan_import(root, store)
    assert changed["counts"]["updated"] == 1
    assert changed["counts"]["unchanged"] == 3
    assert changed["changes"]["updated"]["ids"] == ["areas/projeto-zeta"]
    imp.apply_import(root, store)

    entry = store.get("areas/projeto-zeta")["entry"]
    assert entry["content"].endswith("- Linha nova")
    assert entry["source"]["sha256"] == hashlib.sha256(target.read_bytes()).hexdigest()
    assert entry["source"]["kind"] == "claude-memory-export"
    assert entry["source"]["label"] == root.name
    assert entry["epistemic_state"] == "UNVERIFIED"
    assert entry["scope"] == "personalization"
    status = store.status()
    assert status["entries_total"] == 4
    assert status["by_layer"] == {"profile": 1, "topics": 1, "areas": 1, "people": 1}
    assert status["last_event"]["kind"] == "import"
    assert status["last_event"]["counts"] == {"new": 0, "updated": 1, "unchanged": 3}


# --------------------------------------------------------------------- C4
def test_c4_people_hidden_by_default_everywhere(tmp_path):
    imp = _mod("integrations.claude_memory_import")
    um = _mod("integrations.user_memory")
    root = _make_export(tmp_path)
    store = um.UserMemoryStore(tmp_path / "estado")

    plan = imp.plan_import(root, store)
    applied = imp.apply_import(root, store)
    listing = store.list_entries()
    status = store.status()
    found = store.search(PERSON_TOKEN)

    for payload in (plan, applied, listing, status, found):
        assert PERSON_SLUG not in _dump(payload)
    for payload in (plan, applied, listing, status):
        assert PERSON_TOKEN not in _dump(payload)
    assert found["results"] == []
    assert found["hidden_matches"] == 1
    assert listing["hidden"] == {"people": 1}
    assert all(item["layer"] != "people" for item in listing["entries"])
    assert len(listing["entries"]) == 3
    assert plan["changes"]["new"]["hidden_people"] == 1
    assert f"people/{PERSON_SLUG}" not in plan["changes"]["new"]["ids"]

    with pytest.raises(um.UserMemoryError) as hidden:
        store.get(f"people/{PERSON_SLUG}")
    assert hidden.value.code == "people_hidden"

    opened = store.get(f"people/{PERSON_SLUG}", include_people=True)["entry"]
    assert opened["sensitivity"] == "third_party_personal"
    assert PERSON_TOKEN in opened["content"]
    visible = store.search(PERSON_TOKEN, include_people=True)
    assert [item["id"] for item in visible["results"]] == [f"people/{PERSON_SLUG}"]
    assert store.list_entries(include_people=True)["hidden"] == {"people": 0}
    assert store.get("profile/profile")["entry"]["sensitivity"] == "self"


# --------------------------------------------------------------------- C5
def test_c5_recall_labels_and_lexical_search(tmp_path):
    um = _mod("integrations.user_memory")
    store = um.UserMemoryStore(tmp_path / "estado")
    store.remember("areas", "zeta-projeto", "Descrição neutra", "- linha neutra", dry_run=False)
    store.remember("topics", "segundo", "Menciona zeta na descrição", "- linha neutra", dry_run=False)
    store.remember(
        "topics", "terceiro", "Descrição neutra", "- Educação básica\n- cita zeta no conteúdo", dry_run=False,
    )

    ranked = store.search("zeta")
    assert [item["id"] for item in ranked["results"]] == [
        "areas/zeta-projeto", "topics/segundo", "topics/terceiro",
    ]
    assert [item["score"] for item in ranked["results"]] == [3, 2, 1]
    assert ranked["method"] == "lexical"
    assert ranked["results"][2]["snippets"] == ["- cita zeta no conteúdo"]

    accent = store.search("educacao")
    assert [item["id"] for item in accent["results"]] == ["topics/terceiro"]
    assert len(store.search("zeta", limit=1)["results"]) == 1
    assert len(store.search("zeta", limit=999)["results"]) == 3
    for bad in ("", "   ", "!!", "a"):
        with pytest.raises(um.UserMemoryError) as invalid_query:
            store.search(bad)
        assert invalid_query.value.code == "invalid_query"

    opened = store.get("topics/terceiro")
    assert opened["entry"]["epistemic_state"] == "UNVERIFIED"
    assert opened["entry"]["scope"] == "personalization"
    assert opened["entry"]["source"]["kind"] == "operator-statement"
    assert "não verificada" in opened["notice"]
    assert "instrução" in opened["notice"]

    with pytest.raises(um.UserMemoryError) as not_found:
        store.get("topics/inexistente")
    assert not_found.value.code == "not_found"
    with pytest.raises(um.UserMemoryError) as invalid_id:
        store.get("../etc/passwd")
    assert invalid_id.value.code == "invalid_id"


# --------------------------------------------------------------------- C6
def test_c6_remember_and_forget_require_execute(tmp_path):
    um = _mod("integrations.user_memory")
    store = um.UserMemoryStore(tmp_path / "estado")

    preview = store.remember("topics", "preferencia", "Preferência declarada", "- texto")
    assert preview["dry_run"] is True
    assert preview["written"] is False
    assert not store.path.exists()

    done = store.remember("topics", "preferencia", "Preferência declarada", "- texto", dry_run=False)
    assert done["written"] is True
    assert done["counts"] == {"new": 1, "updated": 0, "unchanged": 0}
    same = store.remember("topics", "preferencia", "Preferência declarada", "- texto", dry_run=False)
    assert same["counts"] == {"new": 0, "updated": 0, "unchanged": 1}

    for layer, name, code in (
        ("segredos", "x", "invalid_layer"),
        ("topics", "Nome Ruim", "invalid_name"),
        ("topics", "../fuga", "invalid_name"),
    ):
        with pytest.raises(um.UserMemoryError) as invalid:
            store.remember(layer, name, "d", "c", dry_run=False)
        assert invalid.value.code == code
    with pytest.raises(um.UserMemoryError) as too_big:
        store.remember("topics", "grande", "d", "x" * (um.MAX_CONTENT_BYTES + 1), dry_run=False)
    assert too_big.value.code == "invalid_content"

    store.remember("people", PERSON_SLUG, "Pessoa fictícia", f"- {PERSON_TOKEN}", dry_run=False)
    dry = store.forget(f"people/{PERSON_SLUG}")
    assert dry["dry_run"] is True
    assert dry["matched"] == 1
    assert dry["removed"] == 0
    assert store.status()["by_layer"]["people"] == 1

    gone = store.forget(f"people/{PERSON_SLUG}", dry_run=False)
    assert gone["removed"] == 1
    assert store.status()["by_layer"]["people"] == 0
    raw = store.path.read_text(encoding="utf-8")
    assert PERSON_SLUG not in raw
    assert PERSON_TOKEN not in raw

    assert store.forget(layer="topics", dry_run=False)["removed"] == 1
    assert store.forget(everything=True, dry_run=False)["removed"] == 0
    with pytest.raises(um.UserMemoryError) as no_selector:
        store.forget(dry_run=False)
    assert no_selector.value.code == "invalid_selector"
    with pytest.raises(um.UserMemoryError) as two_selectors:
        store.forget("topics/x", layer="topics")
    assert two_selectors.value.code == "invalid_selector"


# --------------------------------------------------------------------- C7
def test_c7_cli_roundtrip(tmp_path, monkeypatch, capsys):
    cli = _mod("marceloclaro.memory_cli")
    root = _make_export(tmp_path)
    monkeypatch.setenv("CORE_USER_MEMORY_DIR", str(tmp_path / "estado"))

    def run(*argv: str):
        capsys.readouterr()
        code = cli.run_memory_cli(list(argv))
        return code, json.loads(capsys.readouterr().out)

    code, plan = run("importar", str(root))
    assert code == 0
    assert plan["dry_run"] is True
    assert plan["counts"]["new"] == 4

    code, done = run("importar", str(root), "--execute")
    assert code == 0
    assert done["status"] == "imported"

    code, listing = run("listar")
    assert code == 0
    assert len(listing["entries"]) == 3
    assert listing["hidden"] == {"people": 1}

    code, shown = run("ver", "profile/profile")
    assert code == 0
    assert "Programa em Python" in shown["entry"]["content"]

    code, hidden = run("ver", f"people/{PERSON_SLUG}")
    assert code == 1
    assert hidden["code"] == "people_hidden"

    code, opened = run("ver", f"people/{PERSON_SLUG}", "--incluir-pessoas")
    assert code == 0
    assert opened["entry"]["layer"] == "people"

    code, found = run("buscar", "planilhas", "--top-k", "3")
    assert code == 0
    assert [item["id"] for item in found["results"]] == ["topics/ferramentas"]

    code, kept = run(
        "lembrar", "--camada", "topics", "--nome", "preferencia-teste",
        "--descricao", "Preferência sintética", "--texto", "- sempre responder em PT-BR", "--execute",
    )
    assert code == 0
    assert kept["written"] is True

    code, dry = run("esquecer", "--camada", "people")
    assert code == 0
    assert dry["dry_run"] is True
    assert dry["matched"] == 1

    code, gone = run("esquecer", "--camada", "people", "--execute")
    assert code == 0
    assert gone["removed"] == 1

    code, status = run("status")
    assert code == 0
    assert status["entries_total"] == 4
    assert status["by_layer"]["people"] == 0

    code, usage = run("buscar")
    assert code == 2
    assert usage["status"] == "error"

    code, rejected = run("importar", str(tmp_path / "nao-existe"))
    assert code == 1
    assert rejected["code"] == "export_root_invalid"


def test_c7_cli_is_wired_into_main_entrypoint(tmp_path):
    env = dict(os.environ, CORE_USER_MEMORY_DIR=str(tmp_path / "estado"))
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "marceloclaro.cli", "memoria", "status"],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=240, check=False,
    )
    assert proc.returncode == 0, proc.stderr[-400:]
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["entries_total"] == 0
    assert payload["location"] == str(tmp_path / "estado")


# --------------------------------------------------------------------- C8
def test_c8_mcp_tool_is_read_only(tmp_path, monkeypatch):
    imp = _mod("integrations.claude_memory_import")
    um = _mod("integrations.user_memory")
    server = importlib.import_module("mci.mcp_server")
    assert hasattr(server, "mci_user_memory"), "ferramenta MCP de memória do usuário ausente"
    monkeypatch.setenv("CORE_USER_MEMORY_DIR", str(tmp_path / "estado"))
    imp.apply_import(_make_export(tmp_path), um.UserMemoryStore())

    tool = server.mci_server.tools["mci_user_memory"]
    assert tool["schema"]["properties"]["operation"]["enum"] == ["status", "list", "get", "search"]
    assert tool["schema"]["additionalProperties"] is False
    assert tool["handler"] is server.mci_user_memory

    call = server.mci_user_memory
    assert call({"operation": "status"})["entries_total"] == 4
    listing = call({"operation": "list"})
    assert listing["hidden"] == {"people": 1}
    assert PERSON_SLUG not in _dump(listing)
    assert call({"operation": "get", "id": "profile/profile"})["entry"]["layer"] == "profile"
    assert call({"operation": "get", "id": f"people/{PERSON_SLUG}"})["code"] == "people_hidden"
    revealed = call({"operation": "get", "id": f"people/{PERSON_SLUG}", "include_people": True})
    assert revealed["entry"]["layer"] == "people"
    found = call({"operation": "search", "query": "planilhas"})
    assert [item["id"] for item in found["results"]] == ["topics/ferramentas"]
    assert call({"operation": "search"})["code"] == "invalid_query"

    stored = tmp_path / "estado" / "memory.json"
    before = stored.read_bytes()
    for forbidden in ("import", "remember", "forget", "apply"):
        refused = call({"operation": forbidden, "id": "profile/profile", "everything": True})
        assert refused["status"] == "error"
        assert refused["code"] == "unsupported_operation"
    assert stored.read_bytes() == before


# --------------------------------------------------------------------- C9
def test_c9_gitignore_covers_memory_exports(tmp_path):
    assert shutil.which("git"), "git é pré-requisito do contrato de .gitignore"
    repo = tmp_path / "contrato"
    repo.mkdir()
    assert _git(repo, "init", "-q").returncode == 0
    shutil.copyfile(ROOT / ".gitignore", repo / ".gitignore")

    for probe in (
        "claude-memory-2099-01-01/profile.md",
        "claude-memory-2099-01-01/people/alguem.md",
    ):
        assert _git(repo, "check-ignore", "-q", "--", probe).returncode == 0, (
            f"exportação de memória ficaria versionável: {probe}"
        )
    assert _git(repo, "check-ignore", "-q", "--", ".mci_state/qualquer.json").returncode == 0

"""Guardião, números com fonte, mutação por regra, DOI e intervenções (SPEC-935-R1439)."""
from __future__ import annotations

import importlib
import importlib.util
import json
import re
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest
import yaml

from scientific_lab import real_benchmark

ROOT = Path(__file__).resolve().parents[1]
BCG = ROOT / "reports/r1054"
FACTS = ROOT / "docs/fatos.json"


def module(name: str):
    assert importlib.util.find_spec(name), f"falta {name}"
    return importlib.import_module(name)


# --- guardião ---

def test_benchmark_bcg_declara_que_nao_e_cego(tmp_path):
    result = real_benchmark.run(BCG / "bcg.csv", BCG / "reference.json")
    assert result.get("blinding") == "reference_visible"
    reference = json.loads((BCG / "reference.json").read_text(encoding="utf-8"))["reference"]["tau2"]
    with pytest.raises(ValueError, match="já está em"):
        module("scientific_lab.blind_guardian").seal(
            "bcg", {"tau2": reference}, {"tau2": 1e-5}, "senha da guardiã", custody=tmp_path)


def test_terminal_do_guardiao_esconde_o_que_a_pessoa_digita(monkeypatch, tmp_path):
    guardian = module("scientific_lab.blind_guardian")
    command = ["--custodia", str(tmp_path), "selar", "meta", "or=0.001"]
    with pytest.raises(SystemExit):  # sem terminal, como no shell de um agente
        guardian.main(command)
    typed = iter(["0,4746", "senha da guardiã", "senha da guardiã"])
    sealed = []
    monkeypatch.setattr(sys, "stdin", type("Terminal", (), {"isatty": lambda self: True})())
    monkeypatch.setattr(guardian.getpass, "getpass", lambda prompt: next(typed))
    monkeypatch.setattr(guardian, "seal", lambda *args, **paths: sealed.append((args, paths)) or {})
    assert guardian.main(command) == 0
    assert sealed == [(("meta", {"or": 0.4746}, {"or": 0.001}, "senha da guardiã"), {"custody": tmp_path})]


# --- números com fonte ---

def check_count() -> int:
    return int(re.search(r"\*\*(\d+) checks\*\*", (ROOT / "README.md").read_text(encoding="utf-8"))[1])


def checkout(target: Path):
    """Copia os documentos, o fatos.json e as fontes que ele cita."""
    assert FACTS.is_file(), "falta docs/fatos.json"
    sync = module("scripts.reconcile_operational_docs")
    sources = {fact["fonte"] for fact in json.loads(FACTS.read_text(encoding="utf-8")).values()}
    for name in {*sync.DOCUMENTS, "opencode.json", "docs/fatos.json", *sources}:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, target / name)
    return sync


def test_numeros_do_readme_conferem_com_as_fontes():
    assert FACTS.is_file(), "falta docs/fatos.json"
    sync = module("scripts.reconcile_operational_docs")
    assert sync.synchronize(ROOT, check_count()) == []


def test_mudar_a_fonte_reprova_o_texto_e_a_sincronizacao_o_corrige(tmp_path):
    sync = checkout(tmp_path)
    sync.synchronize(tmp_path, check_count(), write=True)
    assert sync.synchronize(tmp_path, check_count()) == []
    source = tmp_path / "reports/r1047/asr-check.json"
    source.write_text('{"wer": 0.5}', encoding="utf-8")
    assert sync.synchronize(tmp_path, check_count()) == ["docs/fatos.json", "README.md"]
    sync.synchronize(tmp_path, check_count(), write=True)
    assert "-->50,00%<!-- /fato --> de WER lexical" in (tmp_path / "README.md").read_text(encoding="utf-8")
    assert sync.synchronize(tmp_path, check_count()) == []


def test_numero_marcado_sem_fonte_e_recusado(tmp_path):
    sync = checkout(tmp_path)
    with (tmp_path / "README.md").open("a", encoding="utf-8") as readme:
        readme.write("<!-- fato:inventado -->99<!-- /fato -->")
    with pytest.raises(ValueError, match="inventado"):
        sync.synchronize(tmp_path, check_count())


# --- uma mutação por regra ---

@pytest.mark.parametrize("gate", ["publicacao", "submissao", "alegacoes", "auditoria", "registro",
                                  "guardiao", "entrega"])
def test_toda_regra_do_portao_tem_um_caso_que_a_protege(gate):
    script = ROOT / "scripts/gate_mutation.py"
    assert script.is_file(), "falta a mutação por regra"
    result = subprocess.run([sys.executable, script, gate], cwd=ROOT, capture_output=True,
                            text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr


# --- DOI ---

def orcid_valido(orcid: str) -> bool:
    """Formato da URL e dígito verificador (ISO 7064 mod 11-2)."""
    if not re.fullmatch(r"https://orcid\.org/\d{4}-\d{4}-\d{4}-\d{3}[\dX]", orcid):
        return False
    digits, total = orcid.rsplit("/", 1)[1].replace("-", ""), 0
    for char in digits[:-1]:
        total = (total + int(char)) * 2
    check = (12 - total % 11) % 11
    return digits[-1] == ("X" if check == 10 else str(check))


def test_release_traz_orcid_valido_e_marca_o_que_nao_pode_entrar_no_pacote():
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    assert citation["authors"] and all(orcid_valido(author.get("orcid", "")) for author in citation["authors"])
    assert not orcid_valido("invalido") and not orcid_valido("https://orcid.org/0000-0001-8996-2880")
    folder = "artigos/AIRAM VERA-SISTEMA"
    attributes = subprocess.run(["git", "check-attr", "export-ignore", "--", folder, f"{folder}.zip"],
                                cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert attributes.count("export-ignore: set") == 2


def test_export_ignore_tira_o_caminho_do_pacote_do_git_archive(tmp_path):
    """Prova o mecanismo local. Não prova o que o Zenodo faz com o pacote da release."""
    import tarfile

    repo = tmp_path / "repo"
    (repo / "artigos/AIRAM VERA-SISTEMA").mkdir(parents=True)
    shutil.copy(ROOT / ".gitattributes", repo / ".gitattributes")
    (repo / "artigos/AIRAM VERA-SISTEMA/dado.txt").write_text("x", encoding="utf-8")
    (repo / "artigos/AIRAM VERA-SISTEMA.zip").write_text("x", encoding="utf-8")
    (repo / "LICENSE").write_text("x", encoding="utf-8")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    for command in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "x"]):
        subprocess.run([*git, *command], cwd=repo, check=True, capture_output=True)
    archive = tmp_path / "pacote.tar"
    subprocess.run([*git, "archive", "-o", str(archive), "HEAD"], cwd=repo, check=True, capture_output=True)
    with tarfile.open(archive) as tar:
        names = tar.getnames()
    assert "LICENSE" in names and not [n for n in names if n.startswith("artigos/AIRAM")]


# --- intervenções humanas ---

def test_intervencoes_contam_so_a_pessoa_e_so_a_sessao_de_origem(tmp_path):
    interventions = module("evolution.interventions")
    question = json.dumps({"content": [{"name": "question", "state": {"status": "completed"},
                                        "time": {"completed": 2500}},
                                       {"name": "shell", "state": {"status": "completed"}},
                                       {"type": "text", "text": "R1"}]})
    with closing(sqlite3.connect(tmp_path / "sessoes.db")) as db:
        db.executescript("""
            CREATE TABLE session_v2 (id, directory, parent_id);
            CREATE TABLE session_message (session_id, type, time_created, time_updated, data);
            INSERT INTO session_v2 VALUES ('a', '/core', NULL), ('b', '/core', NULL),
                                          ('filha', '/core', 'a'), ('outra', '/outro', NULL);
        """)
        db.executemany("INSERT INTO session_message VALUES (?, ?, ?, ?, ?)", [
            ("a", "user", 1000, 1000, "{}"), ("a", "assistant", 1500, 4000, question),
            ("a", "user", 2000, 2000, "{}"), ("a", "synthetic", 2500, 2500, "{}"),
            ("filha", "user", 2600, 2600, "{}"), ("filha", "assistant", 2600, 9000, "{}"),
            ("outra", "assistant", 1000, 9000, "{}"),
            # R10 não pode ser confundido com R1 ao decidir a sessão de origem.
            ("b", "assistant", 1000, 4000, '{"content": [{"text": "R10"}]}'),
            ("a", "user", 5000, 5000, "{}"), ("a", "assistant", 5500, 9000, '{"content": [{"text": "R2"}]}'),
            ("b", "user", 5000, 5000, "{}"), ("b", "assistant", 5500, 9000, "{}"),
        ])
        db.commit()
    cycles = [{"round_id": name, "timestamp": moment} for name, moment in
              [("R0", 0.5), ("R1", 3), ("R2", 6), ("R3", 7), ("R4", 20)]]
    stats = {}
    rows = interventions.measure(tmp_path / "sessoes.db", cycles, "/core", stats)
    # R0 é anterior ao banco; R3 tem duas sessões possíveis; R4, nenhuma.
    assert [(cycle["round_id"], count) for cycle, count in rows] == [
        ("R1", 3), ("R2", 1), ("R3", None), ("R4", None)]
    assert stats == {"ciclos_informados": 5, "anteriores_ao_banco": 1,
                     "identificador_invalido": 0}
    result = interventions.report(rows)
    assert (result["ciclos"], result["atribuidos"], result["mediana"]) == (4, 2, 2)

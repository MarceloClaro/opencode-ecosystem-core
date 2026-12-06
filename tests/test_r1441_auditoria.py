"""Regressões das correções feitas nos módulos do R1439 depois da auditoria cruzada (SPEC-935-R1441).

Cada teste prende um achado que foi reproduzido por execução antes da correção
(``reports/r1441/auditoria/reproducoes-antes.json``).
"""
from __future__ import annotations

import importlib
import json
import multiprocessing
import re
import sqlite3
import subprocess
import sys
import textwrap
from contextlib import closing
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PASSPHRASE = "senha-de-teste-da-auditoria"


def module(name):
    return importlib.import_module(name)


# --- guardião: julgamentos concorrentes (codex_a/A1) ---

def judge_worker(index, barrier, root, custody, observed, queue):
    guardian = module("scientific_lab.blind_guardian")
    barrier.wait()
    try:
        queue.put((index, "ok", guardian.judge("corrida", observed, PASSPHRASE, root=root, custody=custody)["status"]))
    except ValueError as error:
        queue.put((index, "recusado", str(error)))


def test_dois_julgamentos_concorrentes_deixam_um_unico_veredito_e_um_unico_recibo(tmp_path):
    guardian, context = module("scientific_lab.blind_guardian"), multiprocessing.get_context("fork")
    for attempt in range(4):
        root, custody = tmp_path / f"r{attempt}/repo", tmp_path / f"r{attempt}/custody"
        root.mkdir(parents=True)
        guardian.seal("corrida", {"a": 0.4746}, {"a": 1e-3}, PASSPHRASE, root=root, custody=custody)
        barrier, queue = context.Barrier(2), context.Queue()
        procs = [context.Process(target=judge_worker, args=(i, barrier, root, custody, observed, queue))
                 for i, observed in enumerate(({"a": 0.4746}, {"a": 0.9}))]
        for proc in procs:
            proc.start()
        for proc in procs:
            proc.join(60)
        results = sorted(queue.get(timeout=30) for _ in procs)
        ledger = (custody / "corrida.judgments.jsonl").read_text(encoding="utf-8").splitlines()
        assert [r[1] for r in results].count("ok") == 1 and [r[1] for r in results].count("recusado") == 1, results
        assert len(ledger) == 1
        verdict = json.loads((root / "reports/guardian/corrida/verdict.json").read_text(encoding="utf-8"))
        assert verdict["status"] == json.loads(ledger[0])["status"]
        assert (custody / "corrida.judged").exists() and not (custody / "corrida.judging").exists()


def test_selo_reivindicado_e_interrupcao_nao_deixam_a_referencia_reutilizavel(tmp_path, monkeypatch):
    guardian = module("scientific_lab.blind_guardian")
    root, custody = tmp_path / "repo", tmp_path / "custody"
    root.mkdir()
    guardian.seal("meta", {"a": 0.4746}, {"a": 1e-3}, PASSPHRASE, root=root, custody=custody)

    def falha(*args, **kwargs):
        raise OSError("disco cheio")

    with monkeypatch.context() as patch:
        patch.setattr(guardian, "dump", falha)
        with pytest.raises(OSError, match="disco cheio"):
            guardian.judge("meta", {"a": 0.4746}, PASSPHRASE, root=root, custody=custody)
    assert (custody / "meta.judging").exists() and not (custody / "meta.sealed").exists()
    with pytest.raises(ValueError, match="já foi julgado"):
        guardian.judge("meta", {"a": 0.4746}, PASSPHRASE, root=root, custody=custody)


# --- fatos: marcador partido, fonte fora da raiz, valor que não é número, estilo hostil ---

@pytest.fixture
def docs(tmp_path):
    sync = module("scripts.reconcile_operational_docs")
    facts = json.loads((ROOT / "docs/fatos.json").read_text(encoding="utf-8"))
    for name in {*sync.DOCUMENTS, "opencode.json", "docs/fatos.json", *(f["fonte"] for f in facts.values())}:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes((ROOT / name).read_bytes())
    return tmp_path


def checks_of(root):
    return int(re.search(r"\*\*(\d+) checks\*\*", (root / "README.md").read_text(encoding="utf-8"))[1])


def edit_facts(root, change):
    path = root / "docs/fatos.json"
    facts = json.loads(path.read_text(encoding="utf-8"))
    change(facts)
    path.write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def edit_readme(root, old, new):
    path = root / "README.md"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_marcador_de_fato_partido_em_linhas_e_recusado_em_vez_de_ignorado(docs):
    sync = module("scripts.reconcile_operational_docs")
    edit_readme(docs, "<!-- fato:r1050.nos -->576<!-- /fato -->", "<!-- fato:r1050.nos -->\n584\n<!-- /fato -->")
    with pytest.raises(ValueError, match="sem fechamento"):
        sync.synchronize(docs, checks_of(docs))


def test_marcador_aberto_sem_fechar_e_recusado(docs):
    sync = module("scripts.reconcile_operational_docs")
    with (docs / "README.md").open("a", encoding="utf-8") as readme:
        readme.write("\n<!-- fato:r1050.nos -->999\n")
    with pytest.raises(ValueError, match="sem fechamento"):
        sync.synchronize(docs, checks_of(docs))


@pytest.mark.parametrize("fonte", ["ABSOLUTA", "../fora.json", "elo/fora.json"])
def test_fonte_fora_da_raiz_e_recusada(docs, tmp_path_factory, fonte):
    sync = module("scripts.reconcile_operational_docs")
    outside = tmp_path_factory.mktemp("fora") / "fora.json"
    outside.write_text(json.dumps({"nodes": [1, 2, 3]}), encoding="utf-8")
    if fonte == "ABSOLUTA":
        fonte = str(outside)
    elif fonte == "elo/fora.json":
        (docs / "elo").symlink_to(outside.parent)
    edit_facts(docs, lambda facts: facts["r1050.nos"].update(fonte=fonte))
    with pytest.raises(ValueError, match="fora da raiz"):
        sync.synchronize(docs, checks_of(docs))


def test_valor_que_nao_e_numero_e_recusado_sem_repetir_o_texto_da_fonte(docs):
    sync = module("scripts.reconcile_operational_docs")
    source = docs / "reports/r1050/macro-network.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    data["nodes"] = "SEGREDO-NA-FONTE"
    source.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="número finito") as error:
        sync.synchronize(docs, checks_of(docs))
    assert "SEGREDO" not in str(error.value)


def test_padrao_que_nao_captura_inteiro_nao_vaza_o_texto_capturado(docs):
    sync = module("scripts.reconcile_operational_docs")
    source = docs / "reports/r1054/final-regression.txt"
    source.write_text(source.read_text(encoding="utf-8") + "\nSEGREDO-NA-FONTE\n", encoding="utf-8")
    edit_facts(docs, lambda facts: facts["r1054.aprovados"].update(padrao=r"(SEGREDO-NA-FONTE)"))
    with pytest.raises(ValueError, match="não capturou um inteiro") as error:
        sync.synchronize(docs, checks_of(docs))
    assert "SEGREDO" not in str(error.value)


def test_padrao_que_nao_encontra_o_fato_e_recusado(docs):
    sync = module("scripts.reconcile_operational_docs")
    edit_facts(docs, lambda facts: facts["r1054.aprovados"].update(padrao=r"nada-parecido: (\d+)"))
    with pytest.raises(ValueError, match="não encontrou"):
        sync.synchronize(docs, checks_of(docs))


@pytest.mark.parametrize("change,message", [
    (lambda facts: facts["r1050.nos"].pop("fonte"), "malformado"),
    (lambda facts: facts["r1050.nos"].pop("campo"), "malformado"),
    (lambda facts: facts.update({"x": "texto"}), "malformado"),
    (lambda facts: facts["r1054.aprovados"].update(padrao="a" * 201), "longo demais")])
def test_catalogo_malformado_e_recusado(docs, change, message):
    sync = module("scripts.reconcile_operational_docs")
    edit_facts(docs, change)
    with pytest.raises(ValueError, match=message):
        sync.synchronize(docs, checks_of(docs))


def test_catalogo_que_nao_e_objeto_e_recusado(docs):
    sync = module("scripts.reconcile_operational_docs")
    (docs / "docs/fatos.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="objeto"):
        sync.synchronize(docs, checks_of(docs))


def test_estilo_hostil_vindo_do_readme_e_recusado_sem_alocar_nada(docs):
    sync = module("scripts.reconcile_operational_docs")
    edit_readme(docs, "<!-- fato:r1050.nos -->", "<!-- fato:r1050.nos:>400000000 -->")
    with pytest.raises(ValueError, match="Estilo de número inválido"):
        sync.synchronize(docs, checks_of(docs))


def test_os_estilos_que_os_guias_usam_de_verdade_continuam_aceitos():
    sync = module("scripts.reconcile_operational_docs")
    usados = set(re.findall(r"<!-- fato:[\w.-]+:(\S+) -->", (ROOT / "README.md").read_text(encoding="utf-8")))
    assert usados and all(sync.STYLE.fullmatch(style) for style in usados), usados
    assert not any(sync.STYLE.fullmatch(style) for style in (">9", "0>10", ".123f", "x", ".f", "", "+", "010"))


# --- motor de mutação: caso sentinela, função ausente, zero regras (codex_b/A1, claude/C3) ---

def run_engine(tmp_path, module_source, cases_source, functions=("f",)):
    (tmp_path / "toymod.py").write_text(textwrap.dedent(module_source), encoding="utf-8")
    cases = tmp_path / "test_toy.py"
    cases.write_text(textwrap.dedent(cases_source), encoding="utf-8")
    driver = tmp_path / "driver.py"
    driver.write_text(textwrap.dedent(f"""
        import sys
        sys.path.insert(0, {str(ROOT)!r}); sys.path.insert(0, {str(tmp_path)!r})
        from scripts import gate_mutation as engine
        engine.GATES = {{"toy": ("toymod", set({list(functions)!r}))}}
        engine.CASES = {str(cases)!r}
        engine.REDUNDANT = set()
        total, alive = engine.survivors("toy")
        print(f"{{total}} regras, {{len(alive)}} sem proteção")
        print(*alive, sep="\\n")
        raise SystemExit(int(bool(alive)))
    """), encoding="utf-8")
    done = subprocess.run([sys.executable, str(driver)], cwd=tmp_path, capture_output=True, text=True, timeout=120, check=False)
    return done.returncode, done.stdout + done.stderr


TOY = textwrap.dedent("""
    def f(v):
        if v > 0:
            return "positivo"
        return "outro"
""")
PROTECTED = textwrap.dedent("""
    from toymod import f
    def test_toy_positivo(): assert f(1) == "positivo"
    def test_toy_outro(): assert f(-1) == "outro"
""")


def test_motor_controle_positivo_com_um_portao_de_brinquedo(tmp_path):
    code, out = run_engine(tmp_path, TOY, PROTECTED)
    assert code == 0 and "1 regras, 0 sem proteção" in out, out


def test_motor_recusa_caso_que_le_a_chave_da_mutacao(tmp_path):
    sentinel = PROTECTED + "\ndef test_toy_sentinela():\n    import builtins\n    assert getattr(builtins, 'MUTANT', None) is None\n"
    code, out = run_engine(tmp_path, TOY, sentinel)
    assert code != 0 and "lê a chave da mutação" in out and "0 sem proteção" not in out, out


@pytest.mark.parametrize("probe", ["MUTANT", "builtins.MUTANT", "getattr(builtins, 'MUTANT')"])
def test_motor_reconhece_a_chave_da_mutacao_em_qualquer_forma(tmp_path, probe):
    code, out = run_engine(tmp_path, TOY, PROTECTED + f"\nimport builtins\n_ = {probe}\n")
    assert code != 0 and "lê a chave da mutação" in out, out


def test_motor_recusa_funcao_do_portao_ausente_no_modulo(tmp_path):
    code, out = run_engine(tmp_path, TOY, PROTECTED, functions=("f", "nao_existe"))
    assert code != 0 and "funções do portão ausentes" in out and "nao_existe" in out, out


def test_motor_recusa_portao_sem_nenhuma_regra(tmp_path):
    code, out = run_engine(tmp_path, "def f(v):\n    return v\n", "from toymod import f\ndef test_toy_a(): assert f(1) == 1\n")
    assert code != 0 and "nenhuma regra" in out and "0 sem proteção" not in out, out


# --- intervenções: borda do identificador e horário da resposta (codex_b/A5, codex_b/A6) ---

def database(path, messages):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE session_v2 (id, directory, parent_id);
            CREATE TABLE session_message (session_id, type, time_created, time_updated, data);
            INSERT INTO session_v2 VALUES ('a', '/core', NULL), ('b', '/core', NULL);
        """)
        db.executemany("INSERT INTO session_message VALUES (?, ?, ?, ?, ?)", messages)
        db.commit()
    return path


@pytest.mark.parametrize("text,cited", [("XR1 terminou", False), ("ABR1 ", False), ("R1 terminou", True),
                                        ("SPEC-935-R1 ok", True), ('"R1"', True), ("R1.", True),
                                        ("R10 terminou", False), ("R1x", False), ("R1_b", False)])
def test_identificador_do_ciclo_e_delimitado_dos_dois_lados(tmp_path, text, cited):
    interventions = module("evolution.interventions")
    db = database(tmp_path / "s.db", [
        ("a", "user", 1000, 1000, "{}"), ("a", "assistant", 1500, 4000, json.dumps({"content": [{"text": text}]})),
        ("b", "assistant", 1500, 4000, '{"content": [{"text": "nada a ver"}]}')])
    count = interventions.measure(db, [{"round_id": "R1", "timestamp": 3.0}], "/core", {})[0][1]
    assert (count is not None) is cited


@pytest.mark.parametrize("completed,expected", [(2500, 2), (3000, 2), (3500, 1)])
def test_resposta_a_pergunta_conta_pelo_horario_em_que_foi_respondida(tmp_path, completed, expected):
    interventions = module("evolution.interventions")
    question = json.dumps({"content": [{"name": "question", "state": {"status": "completed"},
                                        "time": {"created": 1600, "completed": completed}}]})
    db = database(tmp_path / "s.db", [("a", "assistant", 1500, 4000, question), ("a", "user", 1000, 1000, "{}")])
    assert interventions.measure(db, [{"round_id": "R1", "timestamp": 3.0}], "/core", {})[0][1] == expected


def test_criterio_das_intervencoes_foi_trocado_e_o_registro_diz_o_efeito_nos_dados_reais():
    interventions = module("evolution.interventions")
    assert interventions.CRITERION == "r1441-v2"
    registry = re.sub(r"\s+", " ", (ROOT / "docs/ADOCOES_M1_R1439.md").read_text(encoding="utf-8"))
    assert "r1441-v2" in registry and "2 de 186 ciclos" in registry


# --- o que o registro afirma (codex_a/A2, claude/C9, codex_b/A3) ---

def test_registro_nao_manda_revelar_depois_do_julgamento_nem_fala_em_sal():
    registry = re.sub(r"\s+", " ", (ROOT / "docs/ADOCOES_M1_R1439.md").read_text(encoding="utf-8"))
    assert "depois do julgamento: .venv" not in registry and "a referência e o sal" not in registry
    assert "no mesmo ato" in registry and "nonce" in registry and "secret_sha256" in registry


def test_revelar_so_existe_no_primeiro_julgamento_como_o_registro_diz(tmp_path):
    guardian = module("scientific_lab.blind_guardian")
    root, custody = tmp_path / "repo", tmp_path / "custody"
    root.mkdir()
    guardian.seal("rev", {"a": 0.4746}, {"a": 1e-3}, PASSPHRASE, root=root, custody=custody)
    revealed = guardian.judge("rev", {"a": 0.4746}, PASSPHRASE, reveal=True, root=root, custody=custody)
    assert sorted(revealed["secret"]) == ["nonce", "references"]
    contract = json.loads((root / "reports/guardian/rev/contract.json").read_text(encoding="utf-8"))
    digest = module("hashlib").sha256(json.dumps(revealed["secret"], sort_keys=True).encode()).hexdigest()
    assert digest == contract["secret_sha256"]
    with pytest.raises(ValueError, match="já foi julgado"):
        guardian.judge("rev", {"a": 0.4746}, PASSPHRASE, reveal=True, root=root, custody=custody)


def test_registro_do_doi_nao_afirma_o_que_nao_foi_verificado():
    registry = re.sub(r"\s+", " ", (ROOT / "docs/ADOCOES_M1_R1439.md").read_text(encoding="utf-8")).lower()
    assert "ela não entra no pacote" not in registry
    assert "não foi verificado" in registry and "git archive" in registry

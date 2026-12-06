"""Casos das regras do gate das adoções (SPEC-935-R1441).

Para cada condição que o motor do R1439 instrumenta em ``marceloclaro/adoption_gates.py`` (``if``,
expressão condicional, ``and``/``or`` dentro de um teste, filtro de compreensão) há aqui um caso que
falha quando só ela é desligada; ``scripts/gate_mutation_adocoes.py`` confere isso. O motor NÃO
instrumenta predicados devolvidos ou atribuídos diretamente (``return a > b``, ``ok = not r``), ``or``
fora de teste nem chamadas como ``all()``: essas formas só estão protegidas pelos casos que as
exercitam, sem prova de mutação. Os casos são diretos nas funções e rápidos, porque o motor reexecuta
o arquivo inteiro a cada regra; o que abre processo (runner, fatos de ponta a ponta) é o mínimo.
"""
from __future__ import annotations

import atexit
import functools
import importlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DIGEST = "0" * 64
ENGINE = ROOT / "scripts/gate_mutation.py"
CHECKS = re.compile(r"\*\*(\d+) checks\*\*")


def gates():
    assert importlib.util.find_spec("marceloclaro.adoption_gates"), "falta marceloclaro.adoption_gates"
    return importlib.import_module("marceloclaro.adoption_gates")


def put(path: Path, data) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


@functools.cache
def reconciled_base() -> Path:
    """Cópia dos guias, do catálogo e das fontes, reconciliada: parte sempre de um estado coerente.

    Os arquivos vivos podem estar em obra por outra sessão (um MCP novo em ``opencode.json`` ainda sem
    refletir nos guias, por exemplo). Isso é divergência de verdade, que o gate reprova, mas não é o que
    estes casos medem. Só a cópia é reconciliada; o repositório não é tocado. Construída uma vez por
    processo (o motor de mutação reexecuta os casos centenas de vezes).
    """
    base = Path(tempfile.mkdtemp(prefix="r1441-docs-"))
    atexit.register(shutil.rmtree, base, ignore_errors=True)
    sync = importlib.import_module("scripts.reconcile_operational_docs")
    facts = json.loads((ROOT / "docs/fatos.json").read_text(encoding="utf-8"))
    for name in {*sync.DOCUMENTS, "opencode.json", "docs/fatos.json", *(f["fonte"] for f in facts.values())}:
        (base / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, base / name)
    sync.synchronize(base, int(CHECKS.search((base / "README.md").read_text(encoding="utf-8"))[1]), write=True)
    return base


@pytest.fixture
def docs_base():
    return reconciled_base()


@pytest.fixture
def docs(docs_base, tmp_path):
    shutil.copytree(docs_base, tmp_path / "docs")
    return tmp_path / "docs"


def sealed(root: Path, contract_id="meta", status="pass", *, contract=None, verdict=None) -> Path:
    """Contrato e veredito do guardião escritos à mão: sem scrypt, sem custódia."""
    contract = {"schema": "guardian-v1", "id": contract_id, "tolerances": {"x": 1}, "secret_sha256": DIGEST,
                **(contract or {})}
    verdict = {"schema": "guardian-v1", "id": contract_id, "status": status, "metrics": {"x": status},
               "observed": {"x": 1}, "contract_sha256": gates()._digest(contract), "external_validation": False,
               **(verdict or {})}
    folder = root / "reports/guardian" / contract_id
    put(folder / "contract.json", contract)
    put(folder / "verdict.json", verdict)
    return folder


def claim(contract_id="meta", reported="pass", **extra):
    return {"type": "blinded_replication", "contract_id": contract_id, "reported": reported, **extra}


def blinded(item, root, custody=None, reporting_agent=None):
    """R1443: só os motivos de ``_blinded_reasons``, que agora devolve ``(motivos, separacao, papeis)``.

    ``gates()`` devolve o módulo cacheado, então o helper enxerga qualquer ``monkeypatch`` do caso.
    """
    return gates()._blinded_reasons(item, root, custody, reporting_agent)[0]


def with_engine(root: Path) -> Path:
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy(ENGINE, root / "scripts/gate_mutation.py")
    return root


class Runner:
    """Dublê do motor: devolve as saídas na ordem e guarda os portões chamados."""

    def __init__(self, *outputs):
        self.outputs, self.calls = list(outputs), []

    def __call__(self, gate, root, timeout):
        self.calls.append(gate)
        output = self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]
        if isinstance(output, Exception):
            raise output
        return output


OK = (0, "7 regras, 0 sem proteção\n", "")


class Done:
    """Dublê de ``subprocess.CompletedProcess``."""

    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


def fake_run(monkeypatch, outcome, seen=None):
    """Troca ``subprocess.run`` do módulo: devolve ``outcome`` ou levanta, se for uma exceção."""
    def run(command, **kwargs):
        if seen is not None:
            seen.update(command=command, kwargs=kwargs)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(gates().subprocess, "run", run)


GOOD = '{"passed": true, "reasons": []}\n'


# --- _relative e declared ---

def test_adocoes_relative_aceita_relativo_e_absoluto_dentro_da_raiz(tmp_path):
    g = gates()
    assert g._relative("a/b.txt", tmp_path) == "a/b.txt"
    assert g._relative(str(tmp_path / "a/b.txt"), tmp_path) == "a/b.txt"
    assert g._relative("a/../c.txt", tmp_path) == "c.txt"


def test_adocoes_relative_recusa_o_que_escapa_da_raiz(tmp_path):
    g = gates()
    outside = tmp_path.parent / "fora.txt"
    (tmp_path / "elo").symlink_to(tmp_path.parent)
    assert [g._relative(p, tmp_path) for p in ("../x", str(outside), "a/../../x", "elo/x", "x\0y")] == [None] * 5


def test_adocoes_relative_laco_de_links_nao_derruba_o_gate(tmp_path):
    (tmp_path / "laco").symlink_to(tmp_path / "laco")  # resolve() levanta RuntimeError, não OSError
    assert gates()._relative("laco/x", tmp_path) is None


def test_adocoes_artifacts_separa_o_que_cabe_na_raiz_do_que_nao_cabe(tmp_path):
    g = gates()
    items = ["a.txt", "../fora.txt", {"path": "/etc/x"}, {"name": "b.txt"}, 5, None, {"x": 1}, "x\0y"]
    assert g._artifacts({"artifacts": items}, tmp_path) == ({"a.txt", "b.txt"}, ["../fora.txt", "/etc/x", "x\0y"])
    assert g._artifacts("texto", tmp_path) == (set(), []) and g._artifacts({"artifacts": "a.txt"}, tmp_path) == (set(), [])


@pytest.mark.parametrize("bad", ["texto", None, 3, ["artifacts"]])
def test_adocoes_declared_so_aceita_resultado_em_dict(tmp_path, bad):
    assert gates().declared(bad, tmp_path) == (set(), [])


def test_adocoes_declared_ignora_artifacts_e_claims_que_nao_sao_lista(tmp_path):
    assert gates().declared({"artifacts": "README.md", "claims": {"type": "x"}}, tmp_path) == (set(), [])


def test_adocoes_declared_le_string_path_e_name(tmp_path):
    items = ["a.txt", {"path": "b.txt"}, {"name": "c.txt"}, {"path": None, "name": "d.txt"}]
    assert gates().declared({"artifacts": items}, tmp_path)[0] == {"a.txt", "b.txt", "c.txt", "d.txt"}


def test_adocoes_declared_ignora_itens_de_formato_estranho(tmp_path):
    items = [5, None, {"x": 1}, {"path": 7}, ["a"], "../fora"]
    assert gates().declared({"artifacts": items}, tmp_path)[0] == set()


def test_adocoes_declared_so_aceita_alegacoes_que_sao_dicts(tmp_path):
    assert gates().declared({"claims": [1, "a", {"type": "t"}, None]}, tmp_path)[1] == [{"type": "t"}]


# --- o que aciona cada gate ---

def test_adocoes_fact_paths_traz_guias_fatos_e_fontes(docs):
    paths = gates()._fact_paths(docs)
    assert {"README.md", "docs/fatos.json", "reports/r1050/macro-network.json"} <= paths


def test_adocoes_fact_paths_sem_fatos_legiveis_ainda_traz_os_guias(docs):
    (docs / "docs/fatos.json").write_text("{quebrado", encoding="utf-8")
    paths = gates()._fact_paths(docs)
    assert "README.md" in paths and "reports/r1050/macro-network.json" not in paths


def test_adocoes_fact_paths_opencode_json_e_gatilho_porque_as_contagens_saem_dele(docs):
    assert "opencode.json" in gates()._fact_paths(docs)


def test_adocoes_fact_paths_normaliza_a_fonte_e_um_fato_malformado_nao_apaga_os_outros(docs):
    facts = json.loads((docs / "docs/fatos.json").read_text(encoding="utf-8"))
    facts["r1050.nos"]["fonte"] = "./reports/r1050/../r1050/macro-network.json"
    facts.update({"sem.fonte": {"valor": 1}, "texto": "x", "fora": {"fonte": "../fora.json"}, "numerica": {"fonte": 7}})
    put(docs / "docs/fatos.json", facts)
    paths = gates()._fact_paths(docs)
    assert {"reports/r1050/macro-network.json", "reports/r1054/final-regression.txt"} <= paths
    assert not [p for p in paths if p.startswith((".", "/")) or ".." in p]


def test_adocoes_fact_paths_catalogo_que_nao_e_objeto_ou_e_fundo_demais_deixa_so_os_guias(docs):
    for text in ("[1, 2]", "[" * 300_000):  # a segunda levanta RecursionError, não ValueError
        (docs / "docs/fatos.json").write_text(text, encoding="utf-8")
        paths = gates()._fact_paths(docs)
        assert "README.md" in paths and "reports/r1050/macro-network.json" not in paths


def test_adocoes_gate_modules_le_a_tabela_do_motor_sem_importa_la():
    modules = gates()._gate_modules(ENGINE)
    assert len(modules) == 7 and modules["registro"] == "evolution/cycles.py"
    assert modules["guardiao"] == "scientific_lab/blind_guardian.py"


def test_adocoes_gate_modules_pula_atribuicoes_de_outros_nomes(tmp_path):
    engine = put(tmp_path / "gate_mutation.py", "import os\nOUTRO = 1\nGATES = {'g': ('a.b', {'f'})}\nMAIS = 2\n")
    assert gates()._gate_modules(engine) == {"g": "a/b.py"}


def test_adocoes_gate_modules_sem_tabela_e_erro(tmp_path):
    with pytest.raises(ValueError, match="GATES"):
        gates()._gate_modules(put(tmp_path / "gate_mutation.py", "X = 1\n"))


def test_adocoes_mutation_targets_sem_motor_nao_aciona_nada(tmp_path):
    assert gates()._mutation_targets({"evolution/cycles.py"}, tmp_path) == []


def test_adocoes_mutation_targets_escolhe_so_o_portao_tocado(tmp_path):
    with_engine(tmp_path)
    g = gates()
    assert g._mutation_targets({"evolution/cycles.py", "README.md"}, tmp_path) == ["registro"]
    assert g._mutation_targets({"README.md"}, tmp_path) == []


def test_adocoes_mutation_targets_arquivo_de_casos_aciona_todos(tmp_path):
    with_engine(tmp_path)
    assert len(gates()._mutation_targets({"tests/test_r1439_gate_rules.py"}, tmp_path)) == 7


def test_adocoes_mutation_targets_o_proprio_gate_e_o_portao_adocoes(tmp_path):
    with_engine(tmp_path)
    g = gates()
    for path in ("marceloclaro/adoption_gates.py", "tests/test_r1441_gate_rules.py", "scripts/gate_mutation_adocoes.py"):
        assert g._mutation_targets({path}, tmp_path) == ["adocoes"]
    assert g._mutation_targets({"marceloclaro/adoption_gates.py", "evolution/cycles.py"}, tmp_path) == ["registro", "adocoes"]


def test_adocoes_mutation_targets_a_regua_aciona_todos_os_portoes_e_o_proprio_gate(tmp_path):
    with_engine(tmp_path)
    for path in ("scripts/gate_mutation.py", "tests/conftest.py", "pytest.ini"):
        targets = gates()._mutation_targets({path}, tmp_path)
        assert len(targets) == 8 and targets[-1] == "adocoes" and targets[0] == "publicacao"


@pytest.mark.parametrize("path", ["tests/test_r1439_gate_rules.py", "marceloclaro/adoption_gates.py",
                                  "scripts/gate_mutation.py"])
def test_adocoes_mutation_targets_sem_motor_e_com_alvo_declarado_e_erro(tmp_path, path):
    with pytest.raises(FileNotFoundError, match="gate_mutation.py"):
        gates()._mutation_targets({path}, tmp_path)


def test_adocoes_plan_mutation_devolve_o_motivo_quando_o_motor_nao_serve(tmp_path):
    g = gates()
    assert g._plan_mutation({"evolution/cycles.py"}, tmp_path) == ([], None)
    assert g._plan_mutation({"tests/test_r1439_gate_rules.py"}, tmp_path)[1].startswith("FileNotFoundError")
    put(tmp_path / "scripts/gate_mutation.py", "GATES = {'g': ('a.b', {'f'}\n")
    assert g._plan_mutation({"a/b.py"}, tmp_path)[1].startswith("SyntaxError")
    put(tmp_path / "scripts/gate_mutation.py", "X = 1\n")
    assert g._plan_mutation({"a/b.py"}, tmp_path) == ([], "ValueError: o motor não declara GATES")
    put(tmp_path / "scripts/gate_mutation.py", "GATES = {'g': 'nao-e-tupla'}\n")
    assert g._plan_mutation({"a/b.py"}, tmp_path)[0] == [] and g._plan_mutation({"a/b.py"}, tmp_path)[1] is not None


# --- infraestrutura ---

def test_adocoes_infrastructure_sem_revisao_reprova_e_diz_que_a_mutacao_nao_rodou():
    verdict = gates().check_infrastructure(["scripts/gate_mutation.py", "pytest.ini"], False)
    assert verdict["passed"] is False and verdict["revisao"] == "ausente"
    assert verdict["reasons"][0].startswith("infraestrutura_exige_revisao_humana: scripts/gate_mutation.py, pytest.ini")
    assert "a mutação não foi executada" in verdict["reasons"][0]


def test_adocoes_infrastructure_com_revisao_declarada_aprova_e_registra_de_quem_e_a_declaracao():
    assert gates().check_infrastructure(["pytest.ini"], True) == {
        "passed": True, "reasons": [], "tocados": ["pytest.ini"], "revisao": "declarada_pelo_operador"}


def test_adocoes_infrastructure_o_conjunto_cobre_o_gate_os_casos_e_a_regua():
    g = gates()
    assert {"marceloclaro/adoption_gates.py", "tests/test_r1441_gate_rules.py", "scripts/gate_mutation.py",
            "scripts/gate_mutation_adocoes.py", "scripts/reconcile_operational_docs.py", "tests/conftest.py",
            "pytest.ini"} == set(g.INFRA)
    assert "tests/test_r1439_gate_rules.py" not in g.INFRA and "marceloclaro/orchestrator.py" not in g.INFRA


# --- fatos ---

def test_adocoes_check_facts_aprova_guias_coerentes(docs):
    assert gates().check_facts_here(docs) == {"passed": True, "reasons": []}


def test_adocoes_check_facts_reprova_numero_diferente_da_fonte(docs):
    text = (docs / "README.md").read_text(encoding="utf-8")
    (docs / "README.md").write_text(re.sub(r"(<!-- fato:r1050.nos -->)\d+", r"\g<1>584", text, count=1), encoding="utf-8")
    verdict = gates().check_facts_here(docs)
    assert verdict["passed"] is False and verdict["reasons"][0].startswith("fatos_divergentes") and "README.md" in verdict["reasons"][0]


def test_adocoes_check_facts_readme_sem_marcador_de_checks_e_indisponivel(docs):
    text = (docs / "README.md").read_text(encoding="utf-8")
    (docs / "README.md").write_text(re.sub(r"\*\*\d+ checks\*\*", "checks", text), encoding="utf-8")
    verdict = gates().check_facts_here(docs)
    assert verdict["passed"] is False and "fatos_indisponiveis" in verdict["reasons"][0]
    assert "README sem o marcador de checks" in verdict["reasons"][0]


def test_adocoes_check_facts_numero_sem_fonte_e_invalido(docs):
    with (docs / "README.md").open("a", encoding="utf-8") as readme:
        readme.write("\n<!-- fato:inventado -->99<!-- /fato -->\n")
    verdict = gates().check_facts_here(docs)
    assert verdict["reasons"][0].startswith("fatos_invalidos") and "inventado" in verdict["reasons"][0]


def test_adocoes_check_facts_arquivo_ausente_e_json_quebrado_sao_indisponiveis(docs, tmp_path):
    assert gates().check_facts_here(tmp_path / "vazio")["reasons"][0].startswith("fatos_indisponiveis")
    (docs / "docs/fatos.json").write_text("{quebrado", encoding="utf-8")
    assert gates().check_facts_here(docs)["reasons"][0].startswith("fatos_indisponiveis")


def test_adocoes_check_facts_json_fundo_demais_e_indisponivel_e_nao_derruba(docs):
    (docs / "docs/fatos.json").write_text("[" * 300_000, encoding="utf-8")
    verdict = gates().check_facts_here(docs)
    assert verdict["passed"] is False and verdict["reasons"][0].startswith("fatos_indisponiveis: RecursionError")


def test_adocoes_check_facts_marcador_partido_estilo_hostil_e_fonte_fora_da_raiz_reprovam(docs):
    g = gates()
    text = (docs / "README.md").read_text(encoding="utf-8")
    put(docs / "README.md", text.replace("<!-- fato:r1050.nos -->576", "<!-- fato:r1050.nos -->\n576", 1))
    assert g.check_facts_here(docs)["reasons"][0].startswith("fatos_invalidos") and "sem fechamento" in g.check_facts_here(docs)["reasons"][0]
    put(docs / "README.md", text.replace("<!-- fato:r1050.nos -->", "<!-- fato:r1050.nos:>400000000 -->", 1))
    assert "Estilo de número inválido" in g.check_facts_here(docs)["reasons"][0]
    put(docs / "README.md", text)
    facts = json.loads((docs / "docs/fatos.json").read_text(encoding="utf-8"))
    facts["r1050.nos"]["fonte"] = str(docs.parent / "fora.json")
    put(docs / "docs/fatos.json", facts)
    assert "fora da raiz" in g.check_facts_here(docs)["reasons"][0]


@pytest.mark.parametrize("text,expected", [
    (GOOD, {"passed": True, "reasons": []}),
    ('ruído do import\n{"passed": false, "reasons": ["fatos_divergentes: README.md"]}\n',
     {"passed": False, "reasons": ["fatos_divergentes: README.md"]}),
    ("", None), ("   \n", None), ("lixo", None), ("[1]", None), ('"texto"', None),
    ('{"passed": 1, "reasons": []}', None), ('{"passed": "sim", "reasons": []}', None),
    ('{"passed": true, "reasons": "x"}', None), ('{"passed": true}', None), ('{"reasons": []}', None)])
def test_adocoes_last_json_so_aceita_o_veredito_bem_formado_na_ultima_linha(text, expected):
    assert gates()._last_json(text) == expected


def test_adocoes_check_facts_roda_em_modo_isolado_com_prazo_e_limite_de_memoria(monkeypatch, tmp_path):
    seen, g = {}, gates()
    fake_run(monkeypatch, Done(0, GOOD), seen)
    assert g.check_facts(tmp_path, timeout=3) == {"passed": True, "reasons": []}
    command, kwargs = seen["command"], seen["kwargs"]
    assert command[1] == "-I" and command[-3] == str(Path(g.__file__).resolve()) and command[-2:] == [str(tmp_path), str(g.FACTS_MEMORY)]
    assert kwargs["timeout"] == 3 and kwargs["stdin"] == subprocess.DEVNULL and kwargs["capture_output"] is True
    fake_run(monkeypatch, Done(0, GOOD), seen)
    g.check_facts(tmp_path)
    assert seen["kwargs"]["timeout"] == g.FACTS_TIMEOUT


def test_adocoes_check_facts_prazo_estourado_reprova(monkeypatch, tmp_path):
    fake_run(monkeypatch, subprocess.TimeoutExpired("x", 3))
    assert gates().check_facts(tmp_path, timeout=3) == {
        "passed": False, "reasons": ["fatos_indisponiveis: a conferência passou de 3 s"]}


def test_adocoes_check_facts_falha_ao_iniciar_reprova(monkeypatch, tmp_path):
    fake_run(monkeypatch, OSError("sem python"))
    assert gates().check_facts(tmp_path)["reasons"] == ["fatos_indisponiveis: OSError: sem python"]


@pytest.mark.parametrize("done", [
    Done(1, "", "Traceback (most recent call last):\nMemoryError"), Done(0, "", ""), Done(0, "lixo\n", ""),
    Done(0, '{"passed": "sim", "reasons": []}\n', ""), Done(2, GOOD, "")])
def test_adocoes_check_facts_codigo_de_saida_ruim_ou_saida_incompreensivel_reprova(monkeypatch, tmp_path, done):
    fake_run(monkeypatch, done)
    verdict = gates().check_facts(tmp_path)
    assert verdict["passed"] is False
    assert verdict["reasons"][0].startswith(f"fatos_indisponiveis: a conferência terminou com código {done.returncode} e sem veredito")
    assert ("MemoryError" in verdict["reasons"][0]) is ("MemoryError" in done.stderr)


def test_adocoes_check_facts_de_ponta_a_ponta_com_o_subprocesso_real(docs):
    g = gates()
    assert g.check_facts(docs) == {"passed": True, "reasons": []}
    text = (docs / "README.md").read_text(encoding="utf-8")
    put(docs / "README.md", re.sub(r"(<!-- fato:r1050.nos -->)\d+", r"\g<1>584", text, count=1))
    verdict = g.check_facts(docs)
    assert verdict["passed"] is False and verdict["reasons"][0].startswith("fatos_divergentes")


# --- cegamento ---

def test_adocoes_read_json_so_devolve_objeto(tmp_path):
    g = gates()
    assert g._read_json(put(tmp_path / "a.json", {"x": 1})) == {"x": 1}
    assert g._read_json(put(tmp_path / "b.json", [1])) is None
    assert g._read_json(put(tmp_path / "c.json", "{quebrado")) is None
    assert g._read_json(tmp_path / "ausente.json") is None


def test_adocoes_receipt_aceita_recibo_da_raiz_que_nao_declara_referencia_visivel(tmp_path):
    put(tmp_path / "recibo.json", {"blinding": "guardian"})
    assert gates()._receipt_reasons("recibo.json", tmp_path) == []


@pytest.mark.parametrize("receipt", [5, None, ["a"], "../fora.json", "/etc/passwd"])
def test_adocoes_receipt_recusa_o_que_nao_e_arquivo_da_raiz(tmp_path, receipt):
    assert gates()._receipt_reasons(receipt, tmp_path)[0].startswith("cegamento_recibo_fora_da_raiz")


def test_adocoes_receipt_recusa_ausente_diretorio_ilegivel_e_grande_demais(tmp_path, monkeypatch):
    g = gates()
    (tmp_path / "pasta.json").mkdir()
    put(tmp_path / "ruim.json", "{quebrado")
    put(tmp_path / "grande.json", {"blinding": "guardian", "x": "y" * 50})
    for name in ("ausente.json", "pasta.json", "ruim.json"):
        assert g._receipt_reasons(name, tmp_path)[0].startswith("cegamento_recibo_ilegivel")
    monkeypatch.setattr(g, "MAX_RECEIPT_BYTES", 10)
    assert g._receipt_reasons("grande.json", tmp_path)[0].startswith("cegamento_recibo_ilegivel")


def test_adocoes_receipt_recusa_referencia_visivel(tmp_path):
    put(tmp_path / "bcg.json", {"blinding": "reference_visible"})
    assert gates()._receipt_reasons("bcg.json", tmp_path)[0].startswith("cegamento_recibo_referencia_visivel")


@pytest.mark.parametrize("item", [
    {"type": "blinded_replication", "reported": "pass"},
    {"type": "blinded_replication", "contract_id": 7, "reported": "pass"},
    {"type": "blinded_replication", "contract_id": "Meta", "reported": "pass"},
    {"type": "blinded_replication", "contract_id": "a" * 65, "reported": "pass"},
    {"type": "blinded_replication", "contract_id": "meta"},
    {"type": "blinded_replication", "contract_id": "meta", "reported": "talvez"}])
def test_adocoes_blinded_recusa_alegacao_mal_formada(tmp_path, item):
    sealed(tmp_path, "meta")
    assert blinded(item, tmp_path)[0].startswith("cegamento_alegacao_invalida")


def test_adocoes_blinded_contrato_ausente_ou_ilegivel(tmp_path):
    assert blinded(claim(), tmp_path)[0].startswith("cegamento_sem_contrato")
    put(tmp_path / "reports/guardian/meta/contract.json", [1])
    assert blinded(claim(), tmp_path)[0].startswith("cegamento_sem_contrato")


def test_adocoes_blinded_veredito_ausente_ou_ilegivel(tmp_path):
    folder = sealed(tmp_path)
    (folder / "verdict.json").unlink()
    assert blinded(claim(), tmp_path)[0].startswith("cegamento_sem_veredito")
    put(folder / "verdict.json", [1])
    assert blinded(claim(), tmp_path)[0].startswith("cegamento_sem_veredito")


@pytest.mark.parametrize("contract,verdict", [
    ({"schema": "x"}, None), (None, {"schema": "x"}), ({"id": "outro"}, None), (None, {"id": "outro"}),
    (None, {"status": "talvez"}), (None, {"external_validation": True}), (None, {"external_validation": None})])
def test_adocoes_blinded_exige_esquema_id_status_e_veredito_nao_externo(tmp_path, contract, verdict):
    sealed(tmp_path, contract=contract, verdict=verdict)
    assert blinded(claim(), tmp_path)[0].startswith("cegamento_veredito_invalido")


def test_adocoes_blinded_veredito_sem_o_campo_externo_e_invalido(tmp_path):
    folder = sealed(tmp_path)
    data = json.loads((folder / "verdict.json").read_text(encoding="utf-8"))
    del data["external_validation"]
    put(folder / "verdict.json", data)
    assert blinded(claim(), tmp_path)[0].startswith("cegamento_veredito_invalido")


def test_adocoes_blinded_contrato_alterado_depois_do_veredito(tmp_path):
    folder = sealed(tmp_path)
    data = json.loads((folder / "contract.json").read_text(encoding="utf-8"))
    data["tolerances"]["x"] = 99
    put(folder / "contract.json", data)
    assert blinded(claim(), tmp_path)[0].startswith("cegamento_contrato_alterado")


@pytest.mark.parametrize("judged,reported,ok", [("pass", "pass", True), ("fail", "fail", True),
                                                ("fail", "pass", False), ("pass", "fail", False)])
def test_adocoes_blinded_compara_o_resultado_alegado_com_o_julgado(tmp_path, judged, reported, ok):
    sealed(tmp_path, status=judged)
    reasons = blinded(claim(reported=reported), tmp_path)
    assert (reasons == []) is ok and (ok or reasons[0].startswith("cegamento_resultado_diverge"))


def test_adocoes_blinded_so_olha_o_recibo_se_a_alegacao_trouxe_um(tmp_path):
    sealed(tmp_path)
    put(tmp_path / "bcg.json", {"blinding": "reference_visible"})
    assert blinded(claim(), tmp_path) == []
    assert blinded(claim(receipt="bcg.json"), tmp_path)[0].startswith("cegamento_recibo_referencia_visivel")


def test_adocoes_blinded_acumula_resultado_divergente_e_recibo_ruim(tmp_path):
    sealed(tmp_path, status="fail")
    put(tmp_path / "bcg.json", {"blinding": "reference_visible"})
    reasons = blinded(claim(receipt="bcg.json"), tmp_path)
    assert [r.split(":")[0] for r in reasons] == ["cegamento_resultado_diverge", "cegamento_recibo_referencia_visivel"]


def test_adocoes_check_blinding_so_julga_alegacoes_de_cegamento(tmp_path):
    assert gates().check_blinding([{"type": "outra"}, {"x": 1}], tmp_path) == {
        "passed": True, "reasons": [], "autenticidade": "nao_verificada", "separacao_de_papeis": "ausente"}


def test_adocoes_check_blinding_junta_os_motivos_de_todas_as_alegacoes(tmp_path):
    verdict = gates().check_blinding([claim("a"), claim("b"), {"type": "outra"}], tmp_path)
    assert verdict["passed"] is False and [r.split(":")[0] for r in verdict["reasons"]] == ["cegamento_sem_contrato"] * 2


# --- cegamento: custódia do guardião (autenticidade) ---

JUDGED_AT = "2026-12-05T00:00:00Z"


def with_receipt(tmp_path, **entry_override):
    """Contrato e veredito de mão, e o recibo correspondente na pasta de custódia (fora da raiz)."""
    root, custody = tmp_path / "repo", tmp_path / "custodia"
    root.mkdir()
    custody.mkdir()
    folder = sealed(root, verdict={"judged_at": JUDGED_AT})
    verdict = json.loads((folder / "verdict.json").read_text(encoding="utf-8"))
    entry = {name: verdict[name] for name in ("id", "judged_at", "status", "contract_sha256")} | entry_override
    (custody / "meta.judgments.jsonl").write_text(json.dumps(entry) + "\n", encoding="utf-8")
    return root, custody


def test_adocoes_custody_recibo_igual_ao_veredito_confere(tmp_path):
    root, custody = with_receipt(tmp_path)
    assert blinded(claim(), root, custody) == []


def test_adocoes_custody_sem_recibo_na_custodia_reprova(tmp_path):
    root, custody = with_receipt(tmp_path)
    (custody / "meta.judgments.jsonl").unlink()
    reasons = blinded(claim(), root, custody)
    assert reasons[0].startswith("cegamento_sem_recibo_na_custodia: meta") and len(reasons) == 1


@pytest.mark.parametrize("field,value", [("id", "outro"), ("judged_at", "2020-01-01T00:00:00Z"), ("status", "fail"),
                                         ("contract_sha256", "f" * 64)])
def test_adocoes_custody_recibo_que_difere_do_veredito_em_qualquer_campo_reprova(tmp_path, field, value):
    root, custody = with_receipt(tmp_path, **{field: value})
    assert blinded(claim(), root, custody)[0].startswith("cegamento_sem_recibo_na_custodia")


def test_adocoes_custody_veredito_escrito_a_mao_sem_data_de_julgamento_nao_tem_recibo_igual(tmp_path):
    root, custody = with_receipt(tmp_path)
    folder = root / "reports/guardian/meta"
    data = json.loads((folder / "verdict.json").read_text(encoding="utf-8"))
    del data["judged_at"]
    put(folder / "verdict.json", data)
    assert blinded(claim(), root, custody)[0].startswith("cegamento_sem_recibo_na_custodia")


def test_adocoes_custody_ignora_linhas_ruins_e_acha_o_recibo_certo(tmp_path):
    root, custody = with_receipt(tmp_path)
    ledger = custody / "meta.judgments.jsonl"
    ledger.write_text("lixo\n" + '{"id": "meta"}\n' + ledger.read_text(encoding="utf-8"), encoding="utf-8")
    assert blinded(claim(), root, custody) == []


def test_adocoes_custody_recibo_grande_demais_ou_ilegivel_nao_conta(tmp_path, monkeypatch):
    g = gates()
    root, custody = with_receipt(tmp_path)
    monkeypatch.setattr(g, "MAX_RECEIPT_BYTES", 10)
    assert blinded(claim(), root, custody)[0].startswith("cegamento_sem_recibo_na_custodia")
    monkeypatch.undo()
    (custody / "meta.judgments.jsonl").write_bytes(b"\xff\xfe\x00")  # UnicodeDecodeError é ValueError
    assert blinded(claim(), root, custody)[0].startswith("cegamento_sem_recibo_na_custodia")


def test_adocoes_custody_sem_ela_o_veredito_so_e_conferido_por_consistencia(tmp_path):
    root, custody = with_receipt(tmp_path)
    (custody / "meta.judgments.jsonl").unlink()
    assert blinded(claim(), root) == [] and blinded(claim(), root, None) == []


def test_adocoes_check_blinding_declara_se_a_autenticidade_foi_conferida(tmp_path):
    g = gates()
    root, custody = with_receipt(tmp_path)
    assert g.check_blinding([claim()], root) == {
        "passed": True, "reasons": [], "autenticidade": "nao_verificada", "separacao_de_papeis": "ausente"}
    assert g.check_blinding([claim()], root, custody) == {
        "passed": True, "reasons": [], "autenticidade": "custodia_confere", "separacao_de_papeis": "ausente"}
    (custody / "meta.judgments.jsonl").unlink()
    forged = g.check_blinding([claim()], root, custody)
    assert forged["passed"] is False and forged["autenticidade"] == "nao_confirmada"
    assert g.check_blinding([claim()], root)["passed"] is True  # sem custódia, a forja passa: é o limite declarado


# --- cegamento: separação de papéis no veredito (R1443) ---
#
# Casos diretos e de integração: ausência genuína nos dois arquivos, formato, colisão, marca,
# correspondência ao contrato, resolução do catálogo, relator, custódia e resumo de várias alegações.

ROLES3 = {"sealed_by": "scientist-falsification", "implementer": "scientist-feynman", "judged_by": "scanner:noological"}


def role_reasons(verdict, reporting_agent=None, *, contract=None, root=ROOT):
    if contract is None:
        contract = {"roles": {key: ROLES3[key] for key in ("sealed_by", "implementer")}} if "roles" in verdict else {}
    return gates()._role_reasons(contract, verdict, reporting_agent, root)


def sealed_roles(root, contract_id="meta", *, roles=None):
    roles = dict(ROLES3) if roles is None else roles
    for source in ("agents/catalog/scientist-falsification.md", "agents/catalog/scientist-feynman.md",
                   "scanners/noological_scanner.py"):
        target = root / source
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / source, target)
    return sealed(root, contract_id, contract={"roles": {key: roles[key] for key in ("sealed_by", "implementer")}},
                  verdict={"roles": roles, "internal_blind_review": True, "judged_at": JUDGED_AT})


def test_adocoes_papeis_ausentes_marca_separacao_ausente(tmp_path):
    # Sem papéis no veredito: separação honestamente "ausente", sem motivo (compatível com o R1441).
    assert role_reasons({"status": "pass"}) == ([], "ausente", None)


def test_adocoes_papeis_com_valor_que_nao_e_texto_reprova(tmp_path):
    verdict = {"roles": {"sealed_by": "sela", "implementer": "impl", "judged_by": 7},
               "internal_blind_review": True}
    reasons, sep, papeis = role_reasons(verdict)
    assert reasons[0].startswith("cegamento_papeis_invalidos") and sep == "nao_confere" and papeis is None


def test_adocoes_papeis_com_texto_vazio_reprova(tmp_path):
    verdict = {"roles": {"sealed_by": "", "implementer": "impl", "judged_by": "juiz"},
               "internal_blind_review": True}
    reasons, sep, _ = role_reasons(verdict)
    assert reasons[0].startswith("cegamento_papeis_invalidos") and sep == "nao_confere"


def test_adocoes_papeis_validos_distintos_marca_declarada(tmp_path):
    verdict = {"roles": dict(ROLES3), "internal_blind_review": True}
    assert role_reasons(verdict, None) == ([], "declarada", dict(ROLES3))


def test_adocoes_papeis_colididos_reprova(tmp_path):
    verdict = {"roles": {"sealed_by": "mesmo", "implementer": "mesmo", "judged_by": "juiz"},
               "internal_blind_review": True}
    reasons, sep, _ = role_reasons(verdict)
    assert reasons[0].startswith("cegamento_papeis_colididos") and sep == "nao_confere"


def test_adocoes_papeis_sem_marca_interna_reprova(tmp_path):
    verdict = {"roles": dict(ROLES3), "internal_blind_review": False}
    reasons, sep, _ = role_reasons(verdict)
    assert reasons[0].startswith("cegamento_sem_marca_interna") and sep == "nao_confere"


def test_adocoes_papeis_relator_implementador_aprova(tmp_path):
    verdict = {"roles": dict(ROLES3), "internal_blind_review": True}
    assert role_reasons(verdict, ROLES3["implementer"]) == ([], "declarada", dict(ROLES3))


def test_adocoes_papeis_relator_que_nao_e_o_implementador_reprova(tmp_path):
    verdict = {"roles": dict(ROLES3), "internal_blind_review": True}
    reasons, sep, papeis = role_reasons(verdict, ROLES3["judged_by"])
    assert reasons[0].startswith("cegamento_relator_nao_e_o_implementador")
    assert sep == "nao_confere" and papeis == dict(ROLES3)


def test_adocoes_check_blinding_expoe_os_papeis_quando_o_veredito_os_declara(tmp_path):
    sealed_roles(tmp_path)
    out = gates().check_blinding([claim()], tmp_path)
    assert out["separacao_de_papeis"] == "declarada" and out["papeis"] == dict(ROLES3)


def test_adocoes_papeis_no_contrato_nao_podem_sumir_do_veredito():
    contract = {"roles": {key: ROLES3[key] for key in ("sealed_by", "implementer")}}
    assert role_reasons({}, contract=contract)[1] == "nao_confere"


def test_adocoes_papeis_no_veredito_nao_podem_surgir_sem_contrato():
    verdict = {"roles": dict(ROLES3), "internal_blind_review": True}
    assert role_reasons(verdict, contract={})[0][0].startswith("cegamento_papeis_divergem_do_contrato")


@pytest.mark.parametrize("roles", [None, list(ROLES3), {"sealed_by": "a"}, {**ROLES3, "extra": "b"}])
def test_adocoes_papeis_exigem_dicionario_com_as_tres_chaves_exatas(roles):
    result = role_reasons({"roles": roles, "internal_blind_review": True})
    assert result[0][0].startswith("cegamento_papeis_invalidos") and result[1] == "nao_confere"


@pytest.mark.parametrize("field", ["sealed_by", "implementer"])
def test_adocoes_papeis_do_veredito_devem_corresponder_ao_contrato(field):
    verdict = {"roles": dict(ROLES3), "internal_blind_review": True}
    verdict["roles"][field] = "outro-agente"
    assert role_reasons(verdict)[0][0].startswith("cegamento_papeis_divergem_do_contrato")


def test_adocoes_papeis_exigem_resolucao_real_no_catalogo(tmp_path):
    verdict = {"roles": dict(ROLES3), "internal_blind_review": True}
    assert role_reasons(verdict, root=tmp_path)[0][0].startswith("cegamento_especialista_invalido")


def test_adocoes_custody_com_papeis_confere_hash_do_veredito_inteiro(tmp_path):
    root, custody = tmp_path / "repo", tmp_path / "custody"
    folder = sealed_roles(root)
    verdict = json.loads((folder / "verdict.json").read_text(encoding="utf-8"))
    entry = {key: verdict[key] for key in ("id", "judged_at", "status", "contract_sha256")}
    entry["verdict_sha256"] = gates()._digest(verdict)
    put(custody / "meta.judgments.jsonl", json.dumps(entry) + "\n")
    assert gates()._custody_reasons("meta", verdict, custody) == []
    verdict["roles"]["judged_by"] = "outro-juiz"
    assert gates()._custody_reasons("meta", verdict, custody)[0].startswith("cegamento_sem_recibo_na_custodia")


@pytest.mark.parametrize("other", ["ausente", "nao_confere", "igual", "diferente"])
def test_adocoes_check_blinding_agrega_todas_as_alegacoes_sem_depender_da_ordem(tmp_path, other):
    sealed_roles(tmp_path, "a")
    if other == "ausente":
        sealed(tmp_path, "b")
    elif other == "nao_confere":
        sealed(tmp_path, "b", verdict={"roles": None})
    elif other == "igual":
        sealed_roles(tmp_path, "b")
    else:
        roles = {"sealed_by": ROLES3["judged_by"], "implementer": ROLES3["implementer"],
                 "judged_by": ROLES3["sealed_by"]}
        sealed_roles(tmp_path, "b", roles=roles)
    items = [claim("a"), claim("b")]
    one, two = (gates().check_blinding(order, tmp_path) for order in (items, items[::-1]))
    assert one == two
    assert len(one["alegacoes"]) == 2
    expected = other if other in ("ausente", "nao_confere") else "declarada"
    assert one["separacao_de_papeis"] == expected
    assert ("papeis" in one) is (other == "igual")


# --- mutação ---

@pytest.mark.parametrize("code,out,expected", [
    (0, "7 regras, 0 sem proteção\n", (7, 0, [])),
    (1, "8 regras, 1 sem proteção\nr: c\n", (8, 1, ["r: c"])),
    (1, "8 regras, 1 sem proteção\n\n   \nr: c\n", (8, 1, ["r: c"])),
    (1, "8 regras, 2 sem proteção\nr: c\n", None),
    (0, "8 regras, 1 sem proteção\nr: c\n", None),
    (2, "8 regras, 1 sem proteção\nr: c\n", None),
    (1, "7 regras, 0 sem proteção\n", None),
    (2, "7 regras, 0 sem proteção\n", None),
    (0, "0 regras, 0 sem proteção\n", None),  # nenhuma regra avaliada não mede nada
    (1, "0 regras, 1 sem proteção\nr: c\n", None), (1, "1 regras, 2 sem proteção\na\nb\n", None),
    (0, "", None), (0, "lixo\n", None), (0, "7 regras, 0 sem proteção extra\n", None)])
def test_adocoes_engine_report_so_aceita_saida_coerente_com_o_codigo(code, out, expected):
    assert gates()._engine_report(code, out) == expected


def test_adocoes_check_mutation_aprova_quando_todos_os_portoes_estao_protegidos(tmp_path):
    runner = Runner(OK)
    verdict = gates().check_mutation(["a", "b"], tmp_path, runner, 5)
    assert verdict == {"passed": True, "gates": {"a": {"regras": 7, "sem_protecao": 0},
                                                 "b": {"regras": 7, "sem_protecao": 0}}, "reasons": []}
    assert runner.calls == ["a", "b"]


def test_adocoes_check_mutation_para_no_primeiro_portao_com_sobrevivente(tmp_path):
    runner = Runner((1, "8 regras, 1 sem proteção\nf: x > 1\n", ""), OK)
    verdict = gates().check_mutation(["a", "b"], tmp_path, runner, 5)
    assert runner.calls == ["a"] and verdict["passed"] is False
    assert verdict["reasons"] == ["mutacao_sem_protecao:a: f: x > 1"] and verdict["gates"]["a"]["sem_protecao"] == 1


@pytest.mark.parametrize("failure", [(2, "", "boom"), (0, "", ""), (1, "lixo", "erro"),
                                     subprocess.TimeoutExpired("motor", 1), OSError("sem python")])
def test_adocoes_check_mutation_inconclusivo_reprova_e_nao_segue(tmp_path, failure):
    runner = Runner(failure, OK)
    verdict = gates().check_mutation(["a", "b"], tmp_path, runner, 5)
    assert runner.calls == ["a"] and verdict["passed"] is False and verdict["reasons"][0].startswith("mutacao_inconclusiva:a")


def test_adocoes_check_mutation_sem_orcamento_nao_roda_nenhum_portao(tmp_path):
    runner = Runner(OK)
    verdict = gates().check_mutation(["a"], tmp_path, runner, 5, 0)
    assert runner.calls == [] and verdict["passed"] is False and verdict["gates"] == {}
    assert verdict["reasons"] == ["mutacao_inconclusiva:a: o orçamento total de 0 s acabou antes deste portão"]


def test_adocoes_check_mutation_o_orcamento_vale_para_todos_os_portoes_juntos(tmp_path, monkeypatch):
    g, now, seen = gates(), [0.0], []
    monkeypatch.setattr(g, "_clock", lambda: now[0])

    def runner(gate, root, timeout):
        seen.append((gate, timeout))
        now[0] += 65
        return OK

    verdict = g.check_mutation(["a", "b", "c"], tmp_path, runner, 100, 130)
    # a recebe o prazo do portão; b, só o que sobrou do orçamento; em 130 s exatos, c nem começa
    assert seen == [("a", 100), ("b", 65)] and verdict["passed"] is False
    assert verdict["gates"] == {"a": {"regras": 7, "sem_protecao": 0}, "b": {"regras": 7, "sem_protecao": 0}}
    assert verdict["reasons"][0].startswith("mutacao_inconclusiva:c: o orçamento total de 130 s")


def test_adocoes_check_mutation_orcamento_folgado_nao_reduz_o_prazo_do_portao(tmp_path):
    seen = []

    def runner(gate, root, timeout):
        seen.append(timeout)
        return OK

    assert gates().check_mutation(["a", "b"], tmp_path, runner, 7)["passed"] is True
    assert seen == [7, 7]


def test_adocoes_default_runner_roda_o_motor_do_portao_em_subprocesso(tmp_path):
    put(tmp_path / "scripts/gate_mutation.py", "import sys\nprint('3 regras, 0 sem proteção', file=sys.stdout)\nprint(sys.argv[1], file=sys.stderr)\nraise SystemExit(0)\n")
    assert gates().default_runner("registro", tmp_path, 30) == (0, "3 regras, 0 sem proteção\n", "registro\n")
    with pytest.raises(subprocess.TimeoutExpired):
        put(tmp_path / "scripts/gate_mutation.py", "import time\ntime.sleep(5)\n")
        gates().default_runner("registro", tmp_path, 0.2)


def test_adocoes_default_runner_o_portao_adocoes_usa_o_script_proprio_sem_argumento(tmp_path):
    put(tmp_path / "scripts/gate_mutation.py", "print('motor errado')\n")
    put(tmp_path / "scripts/gate_mutation_adocoes.py", "import sys\nprint('5 regras, 0 sem proteção')\nprint(len(sys.argv))\n")
    assert gates().default_runner("adocoes", tmp_path, 30) == (0, "5 regras, 0 sem proteção\n1\n", "")


def test_adocoes_default_runner_nao_herda_o_terminal(tmp_path):
    put(tmp_path / "scripts/gate_mutation.py", "import sys\nprint(repr(sys.stdin.read()))\n")
    assert gates().default_runner("registro", tmp_path, 30)[1] == "''\n"


# --- verify_delivery ---

def touched(*paths):
    return {"artifacts": list(paths)}


def test_adocoes_verify_sem_declaracao_devolve_none(docs):
    g = gates()
    assert [g.verify_delivery(r, root=docs) for r in ("t", {"x": 1}, touched("docs/outra.md"), {"claims": [{"type": "o"}]})] == [None] * 4


def test_adocoes_verify_nao_le_arquivos_quando_nao_ha_artefato(docs, monkeypatch):
    g = gates()

    def boom(*args, **kwargs):
        raise AssertionError("não devia ler nada")

    monkeypatch.setattr(g, "_fact_paths", boom)
    monkeypatch.setattr(g, "_mutation_targets", boom)
    sealed(docs)
    assert g.verify_delivery({"claims": [claim()]}, root=docs)["applicable"] == ["cegamento"]


def test_adocoes_verify_aciona_cada_gate_pelo_que_a_entrega_declara(docs):
    g = gates()
    with_engine(docs)
    sealed(docs)
    runner = Runner(OK)
    verdict = g.verify_delivery({"artifacts": ["README.md", "evolution/cycles.py"], "claims": [claim()]}, root=docs,
                                mutation_runner=runner)
    assert verdict["applicable"] == ["cegamento", "fatos", "mutacao"] and verdict["passed"] is True
    assert runner.calls == ["registro"] and set(verdict["checks"]) == {"fatos", "cegamento", "mutacao"}
    assert all(check["seconds"] >= 0 for check in verdict["checks"].values()) and verdict["reasons"] == []


def test_adocoes_verify_reprova_se_qualquer_gate_reprovar_e_junta_os_motivos(docs):
    g = gates()
    with_engine(docs)
    verdict = g.verify_delivery({"artifacts": ["README.md", "evolution/cycles.py"], "claims": [claim("sem-contrato")]},
                                root=docs, mutation_runner=Runner((1, "8 regras, 1 sem proteção\nr: c\n", "")))
    assert verdict["passed"] is False and len(verdict["reasons"]) == 2
    assert verdict["checks"]["fatos"]["passed"] is True and verdict["checks"]["mutacao"]["passed"] is False


def test_adocoes_verify_mutacao_desligada_nao_aciona_o_motor(docs):
    with_engine(docs)
    runner = Runner(OK)
    assert gates().verify_delivery(touched("evolution/cycles.py"), root=docs, mutation=False, mutation_runner=runner) is None
    assert runner.calls == []


def test_adocoes_verify_usa_o_runner_padrao_e_o_prazo_configurado(docs, monkeypatch):
    g = gates()
    with_engine(docs)
    seen = []
    monkeypatch.setattr(g, "default_runner", lambda gate, root, timeout: seen.append((gate, timeout)) or OK)
    g.verify_delivery(touched("evolution/cycles.py"), root=docs, mutation_timeout=7)
    g.verify_delivery(touched("evolution/cycles.py"), root=docs)
    assert seen == [("registro", 7), ("registro", g.MUTATION_TIMEOUT)]


def test_adocoes_verify_o_orcamento_chega_ao_gate_de_mutacao(docs):
    with_engine(docs)
    runner = Runner(OK)
    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=docs, mutation_runner=runner, mutation_budget=0)
    assert runner.calls == [] and verdict["passed"] is False and "orçamento total de 0 s" in verdict["reasons"][0]


# --- verify_delivery: o gate não aprova a própria alteração ---

@pytest.mark.parametrize("path", sorted(gates().INFRA))
def test_adocoes_verify_tocar_o_instrumento_sem_revisao_reprova_e_nao_roda_a_mutacao(docs, path):
    with_engine(docs)
    runner = Runner(OK)
    verdict = gates().verify_delivery(touched(path), root=docs, mutation_runner=runner)
    assert verdict["passed"] is False and verdict["applicable"] == ["infraestrutura"] and runner.calls == []
    assert verdict["reasons"][0].startswith("infraestrutura_exige_revisao_humana") and path in verdict["reasons"][0]


def test_adocoes_verify_com_revisao_declarada_o_instrumento_passa_pela_mutacao(docs):
    g = gates()
    with_engine(docs)
    runner = Runner(OK)
    verdict = g.verify_delivery(touched("marceloclaro/adoption_gates.py"), root=docs, mutation_runner=runner, infra_review=True)
    assert verdict["passed"] is True and verdict["applicable"] == ["infraestrutura", "mutacao"] and runner.calls == ["adocoes"]
    assert verdict["checks"]["infraestrutura"]["revisao"] == "declarada_pelo_operador"
    survivor = Runner((1, "9 regras, 1 sem proteção\nr: c\n", ""))
    verdict = g.verify_delivery(touched("scripts/gate_mutation.py"), root=docs, mutation_runner=survivor, infra_review=True)
    assert verdict["passed"] is False and survivor.calls[0] == "publicacao"  # a régua aciona os 7 portões e o próprio gate


def test_adocoes_verify_a_revisao_nao_vale_para_o_que_nao_e_instrumento(docs):
    with_engine(docs)
    runner = Runner((1, "8 regras, 1 sem proteção\nr: c\n", ""))
    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=docs, mutation_runner=runner, infra_review=True)
    assert verdict["passed"] is False and verdict["applicable"] == ["mutacao"]


def test_adocoes_verify_mutacao_desligada_nao_dispensa_a_revisao_do_instrumento(docs):
    verdict = gates().verify_delivery(touched("pytest.ini"), root=docs, mutation=False)
    assert verdict["passed"] is False and verdict["applicable"] == ["infraestrutura"]


def test_adocoes_verify_motor_ausente_com_os_casos_declarados_reprova_em_vez_de_passar(docs):
    verdict = gates().verify_delivery(touched("tests/test_r1439_gate_rules.py"), root=docs)
    assert verdict["passed"] is False and verdict["applicable"] == ["mutacao"]
    assert verdict["reasons"][0].startswith("mutacao_indisponivel: FileNotFoundError")


def test_adocoes_verify_motor_quebrado_reprova_em_vez_de_levantar(docs):
    put(docs / "scripts/gate_mutation.py", "X = 1\n")
    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=docs)
    assert verdict["passed"] is False and verdict["reasons"] == ["mutacao_indisponivel: ValueError: o motor não declara GATES"]


# --- verify_delivery: o que não foi verificado aparece ---

def test_adocoes_verify_artefato_fora_da_raiz_nao_passa_por_verificado(docs):
    verdict = gates().verify_delivery(touched("../outra-arvore/README.md", "/tmp/wt/evolution/cycles.py"), root=docs)
    assert verdict["passed"] is True and verdict["applicable"] == [] and verdict["checks"] == {} and verdict["reasons"] == []
    assert verdict["fora_da_raiz"] == ["../outra-arvore/README.md", "/tmp/wt/evolution/cycles.py"]
    assert verdict["external_validation"] is False and verdict["truth_claim"] is False


def test_adocoes_verify_so_lista_fora_da_raiz_quando_ha_e_com_limite(docs):
    g = gates()  # pytest.ini aciona só a infraestrutura: não abre processo filho a cada mutante
    assert "fora_da_raiz" not in g.verify_delivery(touched("pytest.ini"), root=docs)
    many = [f"/tmp/arvore/{'x' * 300}{n}.txt" for n in range(g.MAX_LISTED + 5)]
    listed = g.verify_delivery(touched("pytest.ini", *many), root=docs)["fora_da_raiz"]
    assert len(listed) == g.MAX_LISTED and all(len(path) == 200 for path in listed)


def test_adocoes_verify_fora_da_raiz_acompanha_o_veredito_dos_gates_que_se_aplicam(docs):
    verdict = gates().verify_delivery(touched("pytest.ini", "/tmp/wt/x.md"), root=docs)
    assert verdict["applicable"] == ["infraestrutura"] and verdict["fora_da_raiz"] == ["/tmp/wt/x.md"]


def test_adocoes_verify_a_custodia_chega_ao_gate_de_cegamento(tmp_path):
    g = gates()
    root, custody = with_receipt(tmp_path)
    assert g.verify_delivery({"claims": [claim()]}, root=root)["checks"]["cegamento"]["autenticidade"] == "nao_verificada"
    confirmed = g.verify_delivery({"claims": [claim()]}, root=root, custody=custody)
    assert confirmed["passed"] is True and confirmed["checks"]["cegamento"]["autenticidade"] == "custodia_confere"
    (custody / "meta.judgments.jsonl").unlink()
    forged = g.verify_delivery({"claims": [claim()]}, root=root, custody=custody)
    assert forged["passed"] is False and forged["reasons"][0].startswith("cegamento_sem_recibo_na_custodia")

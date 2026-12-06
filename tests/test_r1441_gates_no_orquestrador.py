"""Gates das adoções ligados ao orquestrador (SPEC-935-R1441)."""
from __future__ import annotations

import atexit
import functools
import importlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "specs/SPEC-935-R1441-gates-no-orquestrador.md"
ANTES = ROOT / "reports/r1441/antes.json"
PASSPHRASE = "senha-de-teste-do-modulo"
GATES = ("publicacao", "submissao", "alegacoes", "auditoria", "registro", "guardiao", "entrega")
MUTATION_TREE = ("scripts", "evolution", "mci", "sdd", "scientific_lab", "marceloclaro", "trust")


def gates():
    assert importlib.util.find_spec("marceloclaro.adoption_gates"), "falta marceloclaro.adoption_gates"
    return importlib.import_module("marceloclaro.adoption_gates")


def touched(*paths):
    return {"output": "arquivos atualizados", "artifacts": list(paths)}


def claim(contract, reported, receipt=None):
    item = {"type": "blinded_replication", "contract_id": contract, "reported": reported}
    if receipt is not None:
        item["receipt"] = receipt
    return {"output": "replicação cega concluída", "claims": [item]}


# --- raízes de teste: tudo sai da árvore de trabalho, sem depender de commit nenhum ---

@functools.cache
def reconciled_base() -> Path:
    """Cópia dos guias, do catálogo e das fontes, reconciliada: parte sempre de um estado coerente.

    Os arquivos vivos podem estar em obra por outra sessão (um MCP novo em ``opencode.json`` ainda sem
    refletir nos guias, por exemplo). Isso é divergência de verdade, que o gate reprova, mas não é o que
    estes testes medem. Só a cópia é reconciliada; o repositório não é tocado.
    """
    base = Path(tempfile.mkdtemp(prefix="r1441-docs-"))
    atexit.register(shutil.rmtree, base, ignore_errors=True)
    sync = importlib.import_module("scripts.reconcile_operational_docs")
    facts = json.loads((ROOT / "docs/fatos.json").read_text(encoding="utf-8"))
    for name in {*sync.DOCUMENTS, "opencode.json", "docs/fatos.json", *(f["fonte"] for f in facts.values())}:
        (base / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, base / name)
    checks = int(re.search(r"\*\*(\d+) checks\*\*", (base / "README.md").read_text(encoding="utf-8"))[1])
    sync.synchronize(base, checks, write=True)
    return base


@pytest.fixture
def docs_base():
    return reconciled_base()


@pytest.fixture
def docs(docs_base, tmp_path):
    shutil.copytree(docs_base, tmp_path / "docs")
    return tmp_path / "docs"


def mark(root, fact, value):
    path = root / "README.md"
    text, count = re.subn(rf"(<!-- fato:{re.escape(fact)}(?::\S+)? -->).*?(<!-- /fato -->)",
                          rf"\g<1>{value}\g<2>", path.read_text(encoding="utf-8"), count=1)
    assert count == 1
    path.write_text(text, encoding="utf-8")


def guarded(tmp_path, contract, judged="pass"):
    """Contrato real selado e, se pedido, julgado; devolve a raiz do repositório de teste."""
    guardian = importlib.import_module("scientific_lab.blind_guardian")
    root, custody = tmp_path / "repo", tmp_path / "custody"
    root.mkdir()
    references, tolerances = {"pooled_or": 0.4746, "tau2": 0.3378}, {"pooled_or": 1e-3, "tau2": 1e-3}
    guardian.seal(contract, references, tolerances, PASSPHRASE, root=root, custody=custody)
    if judged:
        observed = dict(references) if judged == "pass" else {"pooled_or": 0.9, "tau2": 0.3378}
        guardian.judge(contract, observed, PASSPHRASE, root=root, custody=custody)
    return root


def mutation_root(tmp_path, unprotected_rule=False):
    root = tmp_path / "mut"
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    for name in MUTATION_TREE:
        shutil.copytree(ROOT / name, root / name, ignore=ignore)
    (root / "tests").mkdir()
    for name in ("tests/test_r1439_gate_rules.py", "tests/conftest.py", "pytest.ini"):
        shutil.copy(ROOT / name, root / name)
    if unprotected_rule:
        path = root / "evolution/cycles.py"
        text = path.read_text(encoding="utf-8")
        start = text.index('        """Registra um ciclo que JÁ passou pelo EvolutionAuditGate (auditado).')
        end = text.index('"""', start + 10) + 3
        path.write_text(text[:end] + '\n        if len(objective) > 10_000:\n            raise ValueError("longo")\n'
                        + text[end:], encoding="utf-8")
    return root


def fake_runner(returncode=0, out="", err=""):
    calls = []

    def runner(gate, root, timeout):
        calls.append(gate)
        return returncode, out, err

    runner.calls = calls
    return runner


def reasons(verdict):
    return " | ".join(verdict["reasons"])


# --- escopo e neutralidade ---

@pytest.mark.parametrize("result", ["texto puro", {"output": "x"}, {"artifacts": []}, {"claims": []},
                                    touched("docs/ADOCOES_M1_R1439.md", "tests/test_x.py"),
                                    {"artifacts": "README.md", "claims": "nenhuma"}, None, 42])
def test_entrega_sem_declaracao_relevante_passa_sem_mudar_nada(result):
    assert gates().verify_delivery(result, root=ROOT) is None


@pytest.mark.parametrize("artifact", ["README.md", "./README.md", "docs/../README.md", {"path": "README.md"},
                                      {"name": "README.md"}, "ABSOLUTO"])
def test_caminhos_declarados_sao_normalizados_antes_de_decidir(docs, artifact):
    artifact = str(docs / "README.md") if artifact == "ABSOLUTO" else artifact
    verdict = gates().verify_delivery(touched(artifact), root=docs)
    assert verdict and verdict["applicable"] == ["fatos"] and verdict["passed"] is True


@pytest.mark.parametrize("artifact", ["../README.md", "/etc/README.md", "docs/../../README.md"])
def test_caminho_fora_da_raiz_nao_aciona_gate_mas_nao_passa_por_verificado(docs, artifact):
    verdict = gates().verify_delivery(touched(artifact), root=docs)
    assert verdict["applicable"] == [] and verdict["passed"] is True and verdict["fora_da_raiz"] == [artifact]
    assert verdict["external_validation"] is False


# --- fatos ---

def test_fatos_consistentes_aprovam(docs):
    verdict = gates().verify_delivery(touched("README.md", "docs/fatos.json"), root=docs)
    assert verdict["passed"] is True and verdict["applicable"] == ["fatos"] and verdict["reasons"] == []
    assert verdict["external_validation"] is False and verdict["truth_claim"] is False


@pytest.mark.parametrize("fact,old", [("r1050.nos", 584), ("r1050.arestas", 776), ("r1050.agentes", 337),
                                      ("r1050.skills", 54)])
def test_numero_do_readme_diferente_da_fonte_reprova(docs, fact, old):
    mark(docs, fact, old)  # o desvio que existiu de verdade antes do R1439
    verdict = gates().verify_delivery(touched("README.md"), root=docs)
    assert verdict["passed"] is False and "fatos_divergentes" in reasons(verdict) and "README.md" in reasons(verdict)


def test_fatos_json_adulterado_reprova(docs):
    facts = json.loads((docs / "docs/fatos.json").read_text(encoding="utf-8"))
    facts["r1050.nos"]["valor"] = 584
    (docs / "docs/fatos.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    verdict = gates().verify_delivery(touched("docs/fatos.json"), root=docs)
    assert verdict["passed"] is False and "docs/fatos.json" in reasons(verdict)


def test_numero_marcado_sem_fonte_reprova(docs):
    with (docs / "README.md").open("a", encoding="utf-8") as readme:
        readme.write("\n<!-- fato:inventado -->99<!-- /fato -->\n")
    verdict = gates().verify_delivery(touched("README.md"), root=docs)
    assert verdict["passed"] is False and "fatos_invalidos" in reasons(verdict) and "inventado" in reasons(verdict)


def test_fonte_de_fato_alterada_sem_o_texto_acompanhar_reprova(docs):
    source = docs / "reports/r1050/macro-network.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    data["nodes"].append({"id": "no-novo"})
    source.write_text(json.dumps(data), encoding="utf-8")
    verdict = gates().verify_delivery(touched("reports/r1050/macro-network.json"), root=docs)
    assert verdict["applicable"] == ["fatos"] and verdict["passed"] is False
    assert "fatos_divergentes" in reasons(verdict)


@pytest.mark.parametrize("breakage", ["sem_opencode_json", "readme_sem_checks", "fatos_ilegivel"])
def test_fatos_indisponiveis_reprovam_em_vez_de_passar(docs, breakage):
    if breakage == "sem_opencode_json":
        (docs / "opencode.json").unlink()
    elif breakage == "readme_sem_checks":
        text = (docs / "README.md").read_text(encoding="utf-8")
        (docs / "README.md").write_text(re.sub(r"\*\*\d+ checks\*\*", "checks", text), encoding="utf-8")
    else:
        (docs / "docs/fatos.json").write_text("{não é json", encoding="utf-8")
    verdict = gates().verify_delivery(touched("README.md"), root=docs)
    assert verdict["passed"] is False and "fatos_indisponiveis" in reasons(verdict)


def test_fatos_nao_escreve_nada_na_raiz(docs):
    before = {p: p.read_bytes() for p in docs.rglob("*") if p.is_file()}
    gates().verify_delivery(touched("README.md", "docs/fatos.json"), root=docs)
    assert {p: p.read_bytes() for p in docs.rglob("*") if p.is_file()} == before


def test_agente_novo_em_opencode_json_sem_atualizar_os_guias_reprova(docs):
    config = json.loads((docs / "opencode.json").read_text(encoding="utf-8"))
    config["agent"]["agente-novo-sem-guia"] = {"description": "x"}
    (docs / "opencode.json").write_text(json.dumps(config), encoding="utf-8")
    verdict = gates().verify_delivery(touched("opencode.json"), root=docs)
    assert verdict["applicable"] == ["fatos"] and verdict["passed"] is False and "fatos_divergentes" in reasons(verdict)


def test_divergencia_preexistente_reprova_a_entrega_que_toca_um_guia_sem_te_la_causado(docs):
    """Limite declarado: o gate confere o estado da árvore, não a mudança que a entrega fez nela.

    Aconteceu de verdade em 05/12/2026: outra sessão acrescentou um MCP a ``opencode.json`` antes de
    atualizar os guias, e a conferência real do repositório passou a apontar os sete.
    """
    config = json.loads((docs / "opencode.json").read_text(encoding="utf-8"))
    config["mcp"]["mcp-acrescentado-por-outra-sessao"] = {"type": "local", "command": ["x"]}
    (docs / "opencode.json").write_text(json.dumps(config), encoding="utf-8")
    verdict = gates().verify_delivery(touched("MANUAL.md"), root=docs)  # a entrega só mexeu no MANUAL
    assert verdict["passed"] is False and "fatos_divergentes" in reasons(verdict)


def test_fonte_gravada_com_caminho_nao_canonico_ainda_aciona_o_gate(docs):
    facts = json.loads((docs / "docs/fatos.json").read_text(encoding="utf-8"))
    facts["r1050.nos"]["fonte"] = "./reports/r1050/macro-network.json"
    facts["sem.fonte"] = {"valor": 1}  # um fato malformado não apaga as fontes dos outros
    (docs / "docs/fatos.json").write_text(json.dumps(facts), encoding="utf-8")
    data = json.loads((docs / "reports/r1050/macro-network.json").read_text(encoding="utf-8"))
    data["nodes"].append({"id": "no-novo"})
    (docs / "reports/r1050/macro-network.json").write_text(json.dumps(data), encoding="utf-8")
    verdict = gates().verify_delivery(touched("reports/r1050/macro-network.json"), root=docs)
    assert verdict["applicable"] == ["fatos"] and verdict["passed"] is False


def test_padrao_catastrofico_no_catalogo_de_fatos_e_limitado_pelo_prazo_e_nao_trava_o_gate(docs):
    """O padrão é de 7 caracteres e a fonte de 41 bytes: em processo, a busca não termina."""
    module = gates()
    assert module.check_facts(docs, timeout=10)["passed"] is True  # o mesmo prazo basta para o caso normal
    facts = json.loads((docs / "docs/fatos.json").read_text(encoding="utf-8"))
    name = next(name for name, fact in facts.items() if "padrao" in fact)
    facts[name]["padrao"] = r"^(a+)+$"
    (docs / "docs/fatos.json").write_text(json.dumps(facts), encoding="utf-8")
    (docs / facts[name]["fonte"]).write_text("a" * 40 + "!", encoding="utf-8")
    started = time.perf_counter()
    verdict = module.check_facts(docs, timeout=3)
    assert time.perf_counter() - started < 15
    assert verdict == {"passed": False, "reasons": ["fatos_indisponiveis: a conferência passou de 3 s"]}


# --- cegamento (guardião) ---

@pytest.mark.parametrize("judged,reported", [("pass", "pass"), ("fail", "fail")])
def test_cegamento_com_veredito_que_confere_aprova(tmp_path, judged, reported):
    root = guarded(tmp_path, "meta-ok", judged)
    verdict = gates().verify_delivery(claim("meta-ok", reported), root=root)
    assert verdict["passed"] is True and verdict["applicable"] == ["cegamento"]


def test_cegamento_sem_veredito_reprova(tmp_path):
    root = guarded(tmp_path, "meta-a", judged=None)
    verdict = gates().verify_delivery(claim("meta-a", "pass"), root=root)
    assert verdict["passed"] is False and "cegamento_sem_veredito" in reasons(verdict)


def test_cegamento_sem_contrato_reprova(tmp_path):
    verdict = gates().verify_delivery(claim("nao-existe", "pass"), root=tmp_path)
    assert verdict["passed"] is False and "cegamento_sem_contrato" in reasons(verdict)


def test_cegamento_contrato_alterado_depois_do_veredito_reprova(tmp_path):
    root = guarded(tmp_path, "meta-b", "pass")
    path = root / "reports/guardian/meta-b/contract.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["tolerances"]["pooled_or"] = 0.5
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    verdict = gates().verify_delivery(claim("meta-b", "pass"), root=root)
    assert verdict["passed"] is False and "cegamento_contrato_alterado" in reasons(verdict)


def test_cegamento_resultado_alegado_diferente_do_veredito_reprova(tmp_path):
    root = guarded(tmp_path, "meta-c", "fail")
    verdict = gates().verify_delivery(claim("meta-c", "pass"), root=root)
    assert verdict["passed"] is False and "cegamento_resultado_diverge" in reasons(verdict)


def test_cegamento_com_recibo_que_declara_referencia_visivel_reprova(tmp_path):
    root = guarded(tmp_path, "meta-d", "pass")
    receipt = root / "reports/r1054/real-meta-benchmark.json"
    receipt.parent.mkdir(parents=True)
    shutil.copy(ROOT / "reports/r1054/real-meta-benchmark.json", receipt)
    verdict = gates().verify_delivery(claim("meta-d", "pass", "reports/r1054/real-meta-benchmark.json"), root=root)
    assert verdict["passed"] is False and "cegamento_recibo_referencia_visivel" in reasons(verdict)


def test_cegamento_com_recibo_que_nao_declara_referencia_visivel_aprova(tmp_path):
    root = guarded(tmp_path, "meta-e", "pass")
    (root / "recibo.json").write_text(json.dumps({"blinding": "guardian"}), encoding="utf-8")
    assert gates().verify_delivery(claim("meta-e", "pass", "recibo.json"), root=root)["passed"] is True


@pytest.mark.parametrize("receipt", ["../fora.json", "/etc/passwd", "sub/../../fora.json"])
def test_cegamento_nao_le_recibo_fora_da_raiz(tmp_path, receipt):
    root = guarded(tmp_path, "meta-f", "pass")
    (tmp_path / "fora.json").write_text(json.dumps({"blinding": "guardian"}), encoding="utf-8")
    verdict = gates().verify_delivery(claim("meta-f", "pass", receipt), root=root)
    assert verdict["passed"] is False and "cegamento_recibo_fora_da_raiz" in reasons(verdict)


@pytest.mark.parametrize("item", [
    {"type": "blinded_replication", "contract_id": "../../etc", "reported": "pass"},
    {"type": "blinded_replication", "contract_id": "Meta_X", "reported": "pass"},
    {"type": "blinded_replication", "contract_id": 7, "reported": "pass"},
    {"type": "blinded_replication", "contract_id": "meta-g"},
    {"type": "blinded_replication", "contract_id": "meta-g", "reported": "talvez"},
    {"type": "blinded_replication", "reported": "pass"},
])
def test_cegamento_recusa_alegacao_mal_formada(tmp_path, item):
    root = guarded(tmp_path, "meta-g", "pass")
    verdict = gates().verify_delivery({"claims": [item]}, root=root)
    assert verdict["passed"] is False and "cegamento_alegacao_invalida" in reasons(verdict)


def test_cegamento_nao_aceita_veredito_que_se_declara_validacao_externa(tmp_path):
    root = guarded(tmp_path, "meta-h", "pass")
    path = root / "reports/guardian/meta-h/verdict.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["external_validation"] = True
    path.write_text(json.dumps(data), encoding="utf-8")
    verdict = gates().verify_delivery(claim("meta-h", "pass"), root=root)
    assert verdict["passed"] is False and "cegamento_veredito_invalido" in reasons(verdict)


def test_cegamento_ignora_alegacoes_de_outro_tipo(tmp_path):
    assert gates().verify_delivery({"claims": [{"type": "outra", "x": 1}, "texto"]}, root=tmp_path) is None


def test_cegamento_reprova_se_qualquer_alegacao_falhar(tmp_path):
    root = guarded(tmp_path, "meta-i", "pass")
    item = {"type": "blinded_replication", "contract_id": "meta-i", "reported": "pass"}
    bad = {"type": "blinded_replication", "contract_id": "meta-j", "reported": "pass"}
    verdict = gates().verify_delivery({"claims": [item, bad]}, root=root)
    assert verdict["passed"] is False and "cegamento_sem_contrato" in reasons(verdict)


# --- mutação ---

def test_mutacao_roda_so_o_portao_que_a_entrega_tocou():
    cases = {"evolution/cycles.py": ["registro"], "scientific_lab/blind_guardian.py": ["guardiao"],
             "mci/metacognitive_gate.py": ["alegacoes"], "sdd/spec_engine.py": ["entrega"]}
    for artifact, expected in cases.items():
        runner = fake_runner(0, "7 regras, 0 sem proteção\n")
        verdict = gates().verify_delivery(touched(artifact), root=ROOT, mutation_runner=runner)
        assert runner.calls == expected and verdict["applicable"] == ["mutacao"] and verdict["passed"] is True


def test_alterar_o_arquivo_de_casos_aciona_todos_os_portoes():
    runner = fake_runner(0, "7 regras, 0 sem proteção\n")
    verdict = gates().verify_delivery(touched("tests/test_r1439_gate_rules.py"), root=ROOT, mutation_runner=runner)
    assert runner.calls == list(GATES) and verdict["passed"] is True


def test_dois_modulos_de_portao_rodam_dois_portoes():
    runner = fake_runner(0, "7 regras, 0 sem proteção\n")
    gates().verify_delivery(touched("evolution/cycles.py", "sdd/spec_engine.py"), root=ROOT, mutation_runner=runner)
    assert sorted(runner.calls) == ["entrega", "registro"]


def test_mutacao_com_sobrevivente_reprova_e_lista_a_regra():
    runner = fake_runner(1, "8 regras, 1 sem proteção\nrecord_audited: len(objective) > 10000\n")
    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=ROOT, mutation_runner=runner)
    assert verdict["passed"] is False and "mutacao_sem_protecao" in reasons(verdict)
    assert "registro" in reasons(verdict) and "len(objective) > 10000" in reasons(verdict)


@pytest.mark.parametrize("returncode,out,err", [
    (2, "", "boom"), (1, "", "os casos do portão faltam"), (0, "", ""), (0, "texto qualquer\n", ""),
    (0, "8 regras, 1 sem proteção\nx\n", ""), (1, "7 regras, 0 sem proteção\n", ""), (-9, "", "")])
def test_saida_incoerente_do_motor_e_inconclusiva_e_reprova(returncode, out, err):
    runner = fake_runner(returncode, out, err)
    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=ROOT, mutation_runner=runner)
    assert verdict["passed"] is False and "mutacao_inconclusiva" in reasons(verdict)


@pytest.mark.parametrize("failure", [subprocess.TimeoutExpired("motor", 1), OSError("sem python")])
def test_timeout_ou_falha_ao_iniciar_o_motor_reprova(failure):
    def runner(gate, root, timeout):
        raise failure

    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=ROOT, mutation_runner=runner)
    assert verdict["passed"] is False and "mutacao_inconclusiva" in reasons(verdict)


def test_mutacao_desligada_nao_aciona_o_gate():
    runner = fake_runner(1, "x")
    assert gates().verify_delivery(touched("evolution/cycles.py"), root=ROOT, mutation=False,
                                   mutation_runner=runner) is None
    assert runner.calls == []


def test_mutacao_real_aprova_portao_intacto(tmp_path):
    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=mutation_root(tmp_path), mutation_timeout=120)
    assert verdict["passed"] is True and verdict["checks"]["mutacao"]["gates"] == {"registro": {"regras": 7, "sem_protecao": 0}}


def test_mutacao_real_reprova_regra_nova_sem_caso(tmp_path):
    root = mutation_root(tmp_path, unprotected_rule=True)
    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=root, mutation_timeout=120)
    assert verdict["passed"] is False and "mutacao_sem_protecao:registro" in reasons(verdict)
    assert "len(objective) > 10000" in reasons(verdict)


def test_toda_regra_do_gate_das_adocoes_tem_um_caso_que_a_protege():
    script = ROOT / "scripts/gate_mutation_adocoes.py"
    assert script.is_file(), "falta a mutação por regra do gate das adoções"
    result = subprocess.run([sys.executable, str(script)], cwd=ROOT, capture_output=True, text=True,
                            check=False, timeout=1800)
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(r"^\d+ regras, 0 sem proteção$", result.stdout, re.MULTILINE), result.stdout


# --- integração em report_completion: a consequência chega ao Trust Engine e à Token Economy ---

def orchestrator(monkeypatch, *, strict=False, spec=None, root=None, **attributes):
    module = importlib.import_module("marceloclaro.orchestrator")
    calls = []
    memory = SimpleNamespace(confidence_ledger={}, add_reflection=lambda **kw: calls.append(("reflection", kw)),
                             record_observation=lambda **kw: calls.append(("observation", kw)))
    monkeypatch.setattr(module, "metabus", SimpleNamespace(
        memory=memory, publish=lambda topic, payload, **kw: calls.append((topic, payload))))
    primary = module.MarceloClaroOrchestrator.__new__(module.MarceloClaroOrchestrator)
    primary.id, primary.strict_sdd, primary.results = "marceloclaro", strict, {}
    primary.task_specs = {"T1": spec} if spec else {}
    primary.task_stakes = {"T1": {"agent": "A1"}}
    primary.trust = SimpleNamespace(learn=lambda action_id, success: calls.append(("trust", success)))
    primary.economy = SimpleNamespace(resolve=lambda task_id, success: calls.append(("stake", success)))
    if root is not None:
        primary.adoption_gates_root = root
    for name, value in attributes.items():
        setattr(primary, name, value)
    return primary, calls


def event_of(calls):
    return next(payload for topic, payload in calls if topic == "task.complete")


def test_entrega_neutra_publica_o_mesmo_evento_de_antes(monkeypatch):
    primary, calls = orchestrator(monkeypatch)
    primary.report_completion("T1", "A1", {"output": "ok"}, True)
    event = event_of(calls)
    assert event == {"task_id": "T1", "agent_id": "A1", "status": "completed", "result": {"output": "ok"},
                     "sdd_verification": {"verified": False, "status": "legacy_unverified"}}
    assert ("trust", True) in calls and ("stake", True) in calls and not any(t == "reflection" for t, _ in calls)


def test_gate_que_reprova_marca_falha_ensina_o_trust_engine_e_aplica_slashing(monkeypatch, docs):
    mark(docs, "r1050.nos", 584)
    primary, calls = orchestrator(monkeypatch, root=docs)
    primary.report_completion("T1", "A1", touched("README.md"), True)
    event = event_of(calls)
    assert event["status"] == "failed"
    assert ("trust", False) in calls and ("stake", False) in calls and ("trust", True) not in calls
    assert event["adoption_gates"]["passed"] is False and "fatos_divergentes" in " ".join(event["adoption_gates"]["reasons"])
    reflections = [kw for topic, kw in calls if topic == "reflection"]
    assert len(reflections) == 1 and reflections[0]["score"] == 0.0 and reflections[0]["agent_id"] == "A1"


def test_gate_que_aprova_registra_o_veredito_e_recompensa(monkeypatch, docs):
    primary, calls = orchestrator(monkeypatch, root=docs)
    primary.report_completion("T1", "A1", touched("README.md"), True)
    event = event_of(calls)
    assert event["status"] == "completed" and ("trust", True) in calls and ("stake", True) in calls
    assert event["adoption_gates"]["passed"] is True and event["adoption_gates"]["applicable"] == ["fatos"]


def test_gate_nao_transforma_falha_em_sucesso(monkeypatch, docs):
    primary, calls = orchestrator(monkeypatch, strict=True, root=docs)  # sem spec: o gate SDD reprova
    primary.report_completion("T1", "A1", touched("README.md"), True)
    assert event_of(calls)["status"] == "failed" and ("stake", False) in calls
    primary, calls = orchestrator(monkeypatch, root=docs)
    primary.report_completion("T1", "A1", touched("README.md"), False)  # o agente já reportou falha
    assert event_of(calls)["status"] == "failed" and ("trust", False) in calls


def test_spec_inexistente_continua_reprovando_com_gates_ligados(monkeypatch, docs):
    primary, calls = orchestrator(monkeypatch, spec="SPEC-935-INEXISTENTE-R1441", root=docs)
    primary.report_completion("T1", "A1", touched("README.md"), True)
    event = event_of(calls)
    assert event["status"] == "failed" and event["sdd_verification"]["verified"] is False


def test_falha_do_proprio_gate_reprova_a_entrega_que_declarou_algo(monkeypatch, docs):
    module = gates()

    def explode(*args, **kwargs):
        raise RuntimeError("gate quebrado")

    monkeypatch.setattr(module, "verify_delivery", explode)
    primary, calls = orchestrator(monkeypatch, root=docs)
    primary.report_completion("T1", "A1", touched("README.md"), True)
    event = event_of(calls)
    assert event["status"] == "failed" and "gate_indisponivel" in " ".join(event["adoption_gates"]["reasons"])
    primary, calls = orchestrator(monkeypatch, root=docs)
    primary.report_completion("T1", "A1", {"output": "sem declaração"}, True)  # nada declarado: não é barrada
    assert event_of(calls)["status"] == "completed" and "adoption_gates" not in event_of(calls)


def test_gate_desligado_ignora_a_declaracao(monkeypatch, docs):
    mark(docs, "r1050.nos", 584)
    primary, calls = orchestrator(monkeypatch, root=docs, adoption_gates_enabled=False)
    primary.report_completion("T1", "A1", touched("README.md"), True)
    event = event_of(calls)
    assert event["status"] == "completed" and "adoption_gates" not in event


def test_mutacao_desligada_no_orquestrador_nao_roda_o_motor(monkeypatch):
    module = gates()
    runner = fake_runner(1, "x")
    monkeypatch.setattr(module, "default_runner", runner)
    primary, calls = orchestrator(monkeypatch, root=ROOT, adoption_gates_mutation=False)
    primary.report_completion("T1", "A1", touched("evolution/cycles.py"), True)
    assert runner.calls == [] and event_of(calls)["status"] == "completed"


def test_entrega_que_alega_cegamento_sem_guardiao_perde_o_stake(monkeypatch, tmp_path):
    primary, calls = orchestrator(monkeypatch, root=tmp_path)
    primary.report_completion("T1", "A1", claim("nao-selado", "pass"), True)
    assert event_of(calls)["status"] == "failed" and ("stake", False) in calls


# --- o gate não aprova a própria alteração; o que não foi verificado aparece; custódia e orçamento ---

@pytest.mark.parametrize("path", ["marceloclaro/adoption_gates.py", "scripts/gate_mutation.py", "tests/conftest.py"])
def test_entrega_que_altera_o_instrumento_do_gate_perde_o_stake_sem_revisao_humana(monkeypatch, docs, path):
    primary, calls = orchestrator(monkeypatch, root=docs)
    primary.report_completion("T1", "A1", touched(path), True)
    event = event_of(calls)
    assert event["status"] == "failed" and ("stake", False) in calls and ("trust", False) in calls
    assert event["adoption_gates"]["applicable"] == ["infraestrutura"]
    assert "infraestrutura_exige_revisao_humana" in " ".join(event["adoption_gates"]["reasons"])


def test_revisao_humana_declarada_pelo_operador_libera_a_alteracao_do_instrumento(monkeypatch, docs):
    primary, calls = orchestrator(monkeypatch, root=docs, adoption_gates_infra_review=True, adoption_gates_mutation=False)
    primary.report_completion("T1", "A1", touched("pytest.ini"), True)
    event = event_of(calls)
    assert event["status"] == "completed" and ("stake", True) in calls
    assert event["adoption_gates"]["checks"]["infraestrutura"]["revisao"] == "declarada_pelo_operador"


def test_artefato_fora_da_raiz_nao_reprova_mas_o_evento_diz_que_nao_foi_verificado(monkeypatch, docs):
    primary, calls = orchestrator(monkeypatch, root=docs)
    primary.report_completion("T1", "A1", touched("/tmp/outra-arvore/README.md"), True)
    event = event_of(calls)
    assert event["status"] == "completed" and ("stake", True) in calls
    assert event["adoption_gates"]["applicable"] == [] and event["adoption_gates"]["fora_da_raiz"] == ["/tmp/outra-arvore/README.md"]


def test_custodia_configurada_confirma_o_veredito_real_do_guardiao(monkeypatch, tmp_path):
    root = guarded(tmp_path, "c-real")
    primary, calls = orchestrator(monkeypatch, root=root, adoption_gates_custody=tmp_path / "custody")
    primary.report_completion("T1", "A1", claim("c-real", "pass"), True)
    event = event_of(calls)
    assert event["status"] == "completed" and event["adoption_gates"]["checks"]["cegamento"]["autenticidade"] == "custodia_confere"


def test_veredito_escrito_a_mao_passa_sem_custodia_e_reprova_com_ela(monkeypatch, tmp_path):
    """O limite declarado e a correção opcional: sem custódia configurada a forja passa."""
    root = guarded(tmp_path, "c-forjado", judged=None)  # selado, nunca julgado: não há recibo na custódia
    folder = root / "reports/guardian/c-forjado"
    contract = json.loads((folder / "contract.json").read_text(encoding="utf-8"))
    (folder / "verdict.json").write_text(json.dumps({
        "schema": "guardian-v1", "id": "c-forjado", "judged_at": "2026-12-05T00:00:00Z", "status": "pass",
        "metrics": {"pooled_or": "pass", "tau2": "pass"}, "observed": {"pooled_or": 0.4746, "tau2": 0.3378},
        "contract_sha256": gates()._digest(contract), "external_validation": False}), encoding="utf-8")
    primary, calls = orchestrator(monkeypatch, root=root)
    primary.report_completion("T1", "A1", claim("c-forjado", "pass"), True)
    event = event_of(calls)
    assert event["status"] == "completed" and event["adoption_gates"]["checks"]["cegamento"]["autenticidade"] == "nao_verificada"
    primary, calls = orchestrator(monkeypatch, root=root, adoption_gates_custody=tmp_path / "custody")
    primary.report_completion("T1", "A1", claim("c-forjado", "pass"), True)
    event = event_of(calls)
    assert event["status"] == "failed" and "cegamento_sem_recibo_na_custodia" in " ".join(event["adoption_gates"]["reasons"])


def test_orcamento_de_mutacao_configurado_no_orquestrador_chega_ao_gate(monkeypatch):
    runner = fake_runner(0, "7 regras, 0 sem proteção\n")
    monkeypatch.setattr(gates(), "default_runner", runner)
    primary, calls = orchestrator(monkeypatch, root=ROOT, adoption_gates_mutation_budget=0)
    primary.report_completion("T1", "A1", touched("evolution/cycles.py"), True)
    event = event_of(calls)
    assert runner.calls == [] and event["status"] == "failed" and "orçamento total de 0 s" in " ".join(event["adoption_gates"]["reasons"])


def test_sem_orcamento_configurado_vale_o_padrao_do_gate(monkeypatch):
    runner = fake_runner(0, "7 regras, 0 sem proteção\n")
    monkeypatch.setattr(gates(), "default_runner", runner)
    primary, calls = orchestrator(monkeypatch, root=ROOT)
    primary.report_completion("T1", "A1", touched("evolution/cycles.py"), True)
    assert runner.calls == ["registro"] and event_of(calls)["status"] == "completed"


# --- o que se afirma sobre a medição ---

def test_o_criterio_do_spec_e_o_do_harness():
    measure = importlib.import_module("benchmarks.r1441_gate_wiring.measure")
    section = SPEC.read_text(encoding="utf-8").split("## Critério de medição", 1)[1].split("\n## ", 1)[0]
    quoted = "\n".join(line for line in section.splitlines() if line.startswith(">"))

    def normal(text):
        return re.sub(r"\s+", " ", re.sub(r"^> ?", "", text, flags=re.MULTILINE)).strip()

    assert normal(quoted) == normal(measure.CRITERION)


def test_o_recibo_do_antes_segue_o_corpus_pre_registrado():
    antes = json.loads(ANTES.read_text(encoding="utf-8"))
    groups = [row["group"] for row in antes["cases"]]
    assert (groups.count("A"), groups.count("B"), groups.count("C")) == (11, 2, 8)
    assert sum(row["neutral"] for row in antes["cases"]) == 3
    assert antes["adoption_gates_module"] is False, "o 'antes' precisa vir de código sem a ligação"
    assert antes["summary"]["M1_deteccao_A"] == "0/11" and antes["summary"]["M3_controle_B"] == "2/2"
    assert antes["summary"]["M2_falsos_positivos_C"] == "0/8"
    assert all(row["outcome"] == "aceita" for row in antes["cases"] if row["group"] == "A"), (
        "no 'antes' as entregas defeituosas foram aceitas e recompensadas")

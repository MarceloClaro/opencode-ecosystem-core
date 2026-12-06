"""Verificação cega com separação de papéis por especialistas do Core (SPEC-935-R1443).

Três camadas honestas: o guardião sela e impõe os papéis (selador ≠ implementador ≠ juiz); o
protocolo atribui os papéis a especialistas reais e distintos do Core; o gate impõe a separação,
amarra o relator da entrega ao implementador e marca honestamente quando a separação falta. Nada
aqui é validação externa: mesma conta, mesma máquina.
"""
from __future__ import annotations

import importlib
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "specs/SPEC-935-R1443-verificacao-cega-papeis.md"
PASSPHRASE = "senha-de-teste-do-modulo"
REFS = {"pooled_or": 0.4746, "tau2": 0.3378}
TOLS = {"pooled_or": 1e-3, "tau2": 1e-3}
ROLES = {"sealed_by": "scientist-falsification", "implementer": "scientist-feynman"}
JUDGE = "scanner:noological"


def guardian():
    assert importlib.util.find_spec("scientific_lab.blind_guardian"), "falta scientific_lab.blind_guardian"
    return importlib.import_module("scientific_lab.blind_guardian")


def protocol():
    assert importlib.util.find_spec("scientific_lab.blind_protocol"), "falta scientific_lab.blind_protocol"
    return importlib.import_module("scientific_lab.blind_protocol")


def gates():
    assert importlib.util.find_spec("marceloclaro.adoption_gates"), "falta marceloclaro.adoption_gates"
    return importlib.import_module("marceloclaro.adoption_gates")


def reasons(verdict):
    return " | ".join(verdict["reasons"])


def guarded_roles(tmp_path, contract_id, *, roles=None, judged_by=None, judged="pass"):
    """Sela (com papéis, se pedido) e, se ``judged``, julga; devolve a raiz do repositório de teste."""
    g = guardian()
    root, custody = tmp_path / "repo", tmp_path / "custody"
    root.mkdir(exist_ok=True)
    for source in ("agents/catalog/scientist-falsification.md", "agents/catalog/scientist-feynman.md",
                   "scanners/noological_scanner.py"):
        target = root / source
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / source, target)
    g.seal(contract_id, REFS, TOLS, PASSPHRASE, roles=roles, root=root, custody=custody)
    if judged:
        observed = dict(REFS) if judged == "pass" else {"pooled_or": 0.9, "tau2": 0.3378}
        g.judge(contract_id, observed, PASSPHRASE, judged_by=judged_by, root=root, custody=custody)
    return root


def claim(contract, reported, receipt=None):
    item = {"type": "blinded_replication", "contract_id": contract, "reported": reported}
    if receipt is not None:
        item["receipt"] = receipt
    return {"output": "replicação cega concluída", "claims": [item]}


def hand_verdict(folder, contract_id, *, roles=None, internal=True):
    """Escreve à mão um veredito guardian-v1 (o limite declarado: sem custódia, a forja passa a etapa do R1441)."""
    contract = json.loads((folder / "contract.json").read_text(encoding="utf-8"))
    verdict = {"schema": "guardian-v1", "id": contract_id, "judged_at": "2026-12-06T00:00:00Z",
               "status": "pass", "metrics": {"pooled_or": "pass", "tau2": "pass"},
               "observed": {"pooled_or": 0.4746, "tau2": 0.3378},
               "contract_sha256": gates()._digest(contract), "external_validation": False}
    if roles is not None:
        verdict["roles"] = roles
    if internal:
        verdict["internal_blind_review"] = True
    (folder / "verdict.json").write_text(json.dumps(verdict), encoding="utf-8")


def card(root, agent_id, *, external_validation=False):
    folder = root / "agents/catalog"
    folder.mkdir(parents=True, exist_ok=True)
    flag = "true" if external_validation else "false"
    (folder / f"{agent_id}.md").write_text(
        f"---\nagent_id: {agent_id}\noutput_contract:\n  evidence_required: true\n"
        f"  external_validation: {flag}\n---\n# card\n", encoding="utf-8")


# =========================================================================================
# R1443-1 — papéis selados e separação imposta no guardião
# =========================================================================================

def test_selar_com_selador_igual_ao_implementador_reprova(tmp_path):
    with pytest.raises(ValueError):
        guardian().seal("meta-colisao", REFS, TOLS, PASSPHRASE,
                        roles={"sealed_by": "a-um", "implementer": "a-um"},
                        root=tmp_path / "repo", custody=tmp_path / "custody")


def test_contrato_congela_os_papeis_no_hash(tmp_path):
    g = guardian()
    root = guarded_roles(tmp_path, "meta-congela", roles=ROLES, judged_by=JUDGE)
    contract = json.loads((root / "reports/guardian/meta-congela/contract.json").read_text(encoding="utf-8"))
    verdict = json.loads((root / "reports/guardian/meta-congela/verdict.json").read_text(encoding="utf-8"))
    assert contract["roles"] == ROLES
    assert verdict["contract_sha256"] == g._digest(contract)
    adulterado = {**contract, "roles": {"sealed_by": "x-a", "implementer": "x-b"}}
    assert verdict["contract_sha256"] != g._digest(adulterado)


@pytest.mark.parametrize("judge_id", ["scientist-falsification", "scientist-feynman", None])
def test_julgar_exige_juiz_distinto_do_selador_e_do_implementador(tmp_path, judge_id):
    g = guardian()
    guarded_roles(tmp_path, "meta-juiz", roles=ROLES, judged=None)
    with pytest.raises(ValueError):
        g.judge("meta-juiz", dict(REFS), PASSPHRASE, judged_by=judge_id,
                root=tmp_path / "repo", custody=tmp_path / "custody")


def test_julgar_recusa_juiz_quando_o_contrato_nao_declarou_papeis(tmp_path):
    g = guardian()
    guarded_roles(tmp_path, "meta-sem-papeis", roles=None, judged=None)
    with pytest.raises(ValueError):
        g.judge("meta-sem-papeis", dict(REFS), PASSPHRASE, judged_by=JUDGE,
                root=tmp_path / "repo", custody=tmp_path / "custody")


def test_veredito_com_papeis_marca_revisao_interna_e_nao_validacao_externa(tmp_path):
    root = guarded_roles(tmp_path, "meta-marca", roles=ROLES, judged_by=JUDGE)
    verdict = json.loads((root / "reports/guardian/meta-marca/verdict.json").read_text(encoding="utf-8"))
    assert verdict["roles"] == {**ROLES, "judged_by": JUDGE}
    assert verdict["internal_blind_review"] is True
    assert verdict["external_validation"] is False


def test_veredito_sem_papeis_fica_identico_ao_de_antes(tmp_path):
    root = guarded_roles(tmp_path, "meta-antigo", roles=None, judged="pass")
    verdict = json.loads((root / "reports/guardian/meta-antigo/verdict.json").read_text(encoding="utf-8"))
    assert "roles" not in verdict and "internal_blind_review" not in verdict
    assert set(verdict) == {"schema", "id", "judged_at", "status", "metrics", "observed",
                            "contract_sha256", "external_validation"}


def test_nem_o_contrato_nem_o_veredito_guardam_a_referencia(tmp_path):
    root = guarded_roles(tmp_path, "meta-segredo", roles=ROLES, judged_by=JUDGE, judged="fail")
    contract = (root / "reports/guardian/meta-segredo/contract.json").read_text(encoding="utf-8")
    verdict = (root / "reports/guardian/meta-segredo/verdict.json").read_text(encoding="utf-8")
    assert "0.4746" not in contract  # a referência de pooled_or só existe cifrada, fora do repositório
    assert "0.4746" not in verdict   # no fail o observado é 0.9, então a referência não vaza


# =========================================================================================
# R1443-2 — atribuição a especialistas reais e distintos do Core
# =========================================================================================

def test_atribuir_papeis_reprova_colisao(tmp_path):
    with pytest.raises(ValueError):
        protocol().assign_roles("a-um", "a-um", "b-dois", root=tmp_path)


def test_atribuir_papeis_reprova_id_fora_do_catalogo_e_scanner(tmp_path):
    with pytest.raises(ValueError):
        protocol().assign_roles("nao-existe-a", "nao-existe-b", "scanner:inexistente", root=tmp_path)


def test_atribuir_papeis_reprova_papel_que_alega_validacao_externa(tmp_path):
    card(tmp_path, "honesto-a", external_validation=False)
    card(tmp_path, "honesto-b", external_validation=False)
    card(tmp_path, "mente-externo", external_validation=True)
    with pytest.raises(ValueError):
        protocol().assign_roles("honesto-a", "honesto-b", "mente-externo", root=tmp_path)


def test_atribuir_papeis_aceita_tres_especialistas_reais_distintos():
    atribuicao = protocol().assign_roles("scientist-falsification", "scientist-feynman",
                                         "scanner:noological", root=ROOT)
    assert atribuicao["roles"] == {"sealed_by": "scientist-falsification",
                                   "implementer": "scientist-feynman", "judged_by": "scanner:noological"}
    assert atribuicao["external_validation"] is False and atribuicao["internal_blind_review"] is True
    assert atribuicao["resolved"]["sealed_by"]["kind"] == "catalog"
    assert atribuicao["resolved"]["judged_by"]["kind"] == "scanner"
    assert isinstance(atribuicao["limit"], str) and atribuicao["limit"].strip()


def test_resolver_scanner_pelo_prefixo():
    info = protocol().resolve_role("scanner:noological", root=ROOT)
    assert info["kind"] == "scanner" and info["source"].endswith("noological_scanner.py")
    assert info["external_validation"] is False


# =========================================================================================
# R1443-3 — gate impõe a separação e marca honestamente quando falta
# =========================================================================================

def test_gate_aprova_cegamento_com_papeis_e_marca_separacao_declarada(tmp_path):
    root = guarded_roles(tmp_path, "meta-ok", roles=ROLES, judged_by=JUDGE)
    verdict = gates().verify_delivery(claim("meta-ok", "pass"), root=root,
                                      custody=tmp_path / "custody", reporting_agent=ROLES["implementer"])
    assert verdict["passed"] is True
    cega = verdict["checks"]["cegamento"]
    assert cega["separacao_de_papeis"] == "declarada"
    assert cega["papeis"] == {**ROLES, "judged_by": JUDGE}
    assert cega["autenticidade"] == "custodia_confere"


def test_gate_marca_separacao_ausente_quando_nao_ha_papeis(tmp_path):
    root = guarded_roles(tmp_path, "meta-ausente", roles=None, judged="pass")
    verdict = gates().verify_delivery(claim("meta-ausente", "pass"), root=root, custody=tmp_path / "custody")
    assert verdict["passed"] is True
    assert verdict["checks"]["cegamento"]["separacao_de_papeis"] == "ausente"
    assert "papeis" not in verdict["checks"]["cegamento"]


def test_gate_reprova_papeis_colididos_no_veredito(tmp_path):
    root = guarded_roles(tmp_path, "meta-col", roles=None, judged=None)
    hand_verdict(root / "reports/guardian/meta-col", "meta-col",
                 roles={"sealed_by": "a-um", "implementer": "a-um", "judged_by": "b-dois"})
    out = gates().verify_delivery(claim("meta-col", "pass"), root=root)
    assert out["passed"] is False and "cegamento_papeis_colididos" in reasons(out)


def test_gate_reprova_papeis_sem_marca_interna(tmp_path):
    root = guarded_roles(tmp_path, "meta-nomark", roles=None, judged=None)
    hand_verdict(root / "reports/guardian/meta-nomark", "meta-nomark",
                 roles={"sealed_by": "a-sela", "implementer": "a-impl", "judged_by": "a-juiz"}, internal=False)
    out = gates().verify_delivery(claim("meta-nomark", "pass"), root=root)
    assert out["passed"] is False and "cegamento_sem_marca_interna" in reasons(out)


def test_gate_reprova_contrato_com_papeis_alterado_depois_do_veredito(tmp_path):
    root = guarded_roles(tmp_path, "meta-tam", roles=ROLES, judged_by=JUDGE)
    path = root / "reports/guardian/meta-tam/contract.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["roles"]["implementer"] = "outro-impostor"
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    out = gates().verify_delivery(claim("meta-tam", "pass"), root=root)
    assert out["passed"] is False and "cegamento_contrato_alterado" in reasons(out)


# =========================================================================================
# R1443-4 — relator amarrado ao implementador
# =========================================================================================

def test_gate_reprova_quando_o_juiz_relata_a_entrega(tmp_path):
    root = guarded_roles(tmp_path, "meta-juiz-relata", roles=ROLES, judged_by=JUDGE)
    out = gates().verify_delivery(claim("meta-juiz-relata", "pass"), root=root,
                                  custody=tmp_path / "custody", reporting_agent=JUDGE)
    assert out["passed"] is False and "cegamento_relator_nao_e_o_implementador" in reasons(out)


def test_gate_aprova_quando_o_implementador_relata_a_entrega(tmp_path):
    root = guarded_roles(tmp_path, "meta-impl-relata", roles=ROLES, judged_by=JUDGE)
    out = gates().verify_delivery(claim("meta-impl-relata", "pass"), root=root,
                                  custody=tmp_path / "custody", reporting_agent=ROLES["implementer"])
    assert out["passed"] is True


def test_gate_sem_relator_conhecido_checa_so_a_estrutura(tmp_path):
    root = guarded_roles(tmp_path, "meta-sem-relator", roles=ROLES, judged_by=JUDGE)
    out = gates().verify_delivery(claim("meta-sem-relator", "pass"), root=root, custody=tmp_path / "custody")
    assert out["passed"] is True and out["checks"]["cegamento"]["separacao_de_papeis"] == "declarada"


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


def test_orquestrador_passa_o_relator_e_o_juiz_relatando_perde_o_stake(monkeypatch, tmp_path):
    root = guarded_roles(tmp_path, "meta-orq", roles=ROLES, judged_by=JUDGE)
    primary, calls = orchestrator(monkeypatch, root=root, adoption_gates_custody=tmp_path / "custody")
    primary.report_completion("T1", JUDGE, claim("meta-orq", "pass"), True)
    event = event_of(calls)
    assert event["status"] == "failed" and ("stake", False) in calls
    assert "cegamento_relator_nao_e_o_implementador" in " ".join(event["adoption_gates"]["reasons"])


# =========================================================================================
# R1443-5 — fronteira honesta e compatibilidade
# =========================================================================================

def test_veredito_do_gate_continua_sem_validacao_externa_com_papeis(tmp_path):
    root = guarded_roles(tmp_path, "meta-ext", roles=ROLES, judged_by=JUDGE)
    out = gates().verify_delivery(claim("meta-ext", "pass"), root=root,
                                  custody=tmp_path / "custody", reporting_agent=ROLES["implementer"])
    assert out["external_validation"] is False and out["truth_claim"] is False


def test_o_modulo_declara_o_limite_interno_e_nao_promete_externo():
    p = protocol()
    assert isinstance(p.LIMIT, str) and p.LIMIT.strip()
    low = p.LIMIT.lower()
    assert "interna" in low and "externa" in low  # declara revisão interna e menciona externa para negá-la
    atribuicao = p.assign_roles("scientist-falsification", "scientist-feynman", "scanner:noological", root=ROOT)
    assert atribuicao["external_validation"] is False and atribuicao["internal_blind_review"] is True


def test_entrega_cega_do_r1441_sem_papeis_continua_passando(tmp_path):
    root = guarded_roles(tmp_path, "meta-compat", roles=None, judged="pass")
    out = gates().verify_delivery(claim("meta-compat", "pass"), root=root, custody=tmp_path / "custody")
    assert out["passed"] is True
    assert out["checks"]["cegamento"]["autenticidade"] == "custodia_confere"
    assert out["checks"]["cegamento"]["separacao_de_papeis"] == "ausente"


# Contraprovas da auditoria interna: contrato e custódia ficam intactos.
@pytest.mark.parametrize("change", ["troca", "retira", "nulo", "juiz", "observado", "metrica"])
def test_gate_reprova_adulteracao_so_do_veredito_com_custodia_intacta(tmp_path, change):
    root = guarded_roles(tmp_path, "meta-audit", roles=ROLES, judged_by=JUDGE)
    folder = root / "reports/guardian/meta-audit"
    contract_before = (folder / "contract.json").read_bytes()
    ledger = tmp_path / "custody/meta-audit.judgments.jsonl"
    receipt_before = ledger.read_bytes()
    path = folder / "verdict.json"
    verdict = json.loads(path.read_text(encoding="utf-8"))
    reporter = ROLES["implementer"]
    if change == "troca":
        verdict["roles"]["implementer"], verdict["roles"]["judged_by"] = JUDGE, reporter
        reporter = JUDGE
    elif change == "retira":
        del verdict["roles"]
        del verdict["internal_blind_review"]
        reporter = JUDGE
    elif change == "nulo":
        verdict["roles"] = None
    elif change == "juiz":
        card(root, "outro-juiz")
        verdict["roles"]["judged_by"] = "outro-juiz"
    elif change == "observado":
        verdict["observed"]["pooled_or"] = 9
    else:
        verdict["metrics"]["pooled_or"] = "fail"
    path.write_text(json.dumps(verdict), encoding="utf-8")
    out = gates().verify_delivery(claim("meta-audit", "pass"), root=root,
                                  custody=tmp_path / "custody", reporting_agent=reporter)
    assert (folder / "contract.json").read_bytes() == contract_before
    assert ledger.read_bytes() == receipt_before
    assert out["passed"] is False, change
    assert out["checks"]["cegamento"]["autenticidade"] == "nao_confirmada"


def test_gate_reprova_papeis_introduzidos_em_contrato_legado(tmp_path):
    root = guarded_roles(tmp_path, "meta-introduz")
    path = root / "reports/guardian/meta-introduz/verdict.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(roles={**ROLES, "judged_by": JUDGE}, internal_blind_review=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    out = gates().verify_delivery(claim("meta-introduz", "pass"), root=root)
    assert out["passed"] is False


def test_recibo_com_papeis_cobre_o_veredito_inteiro_e_legado_fica_igual(tmp_path):
    root = guarded_roles(tmp_path, "meta-hash", roles=ROLES, judged_by=JUDGE)
    guarded_roles(tmp_path, "meta-velho")
    for name in ("meta-hash", "meta-velho"):
        verdict = json.loads((root / f"reports/guardian/{name}/verdict.json").read_text(encoding="utf-8"))
        receipt = json.loads((tmp_path / f"custody/{name}.judgments.jsonl").read_text(encoding="utf-8"))
        base = {key: verdict[key] for key in ("id", "judged_at", "status", "contract_sha256")}
        if name == "meta-hash":
            base["verdict_sha256"] = guardian()._digest(verdict)
        assert receipt == base


def test_gate_reprova_recibo_antigo_para_julgamento_com_papeis(tmp_path):
    root = guarded_roles(tmp_path, "meta-recibo", roles=ROLES, judged_by=JUDGE)
    path = tmp_path / "custody/meta-recibo.judgments.jsonl"
    receipt = json.loads(path.read_text(encoding="utf-8"))
    receipt.pop("verdict_sha256", None)
    path.write_text(json.dumps(receipt) + "\n", encoding="utf-8")
    out = gates().verify_delivery(claim("meta-recibo", "pass"), root=root, custody=tmp_path / "custody")
    assert out["passed"] is False


@pytest.mark.parametrize("invalid", ["inexistente", "externo"])
def test_gate_resolve_os_especialistas_no_fluxo_de_aceitacao(tmp_path, invalid):
    roles = {"sealed_by": "sem-selador", "implementer": "sem-implementador"}
    judge = "sem-juiz"
    root = guarded_roles(tmp_path, "meta-resolve", roles=roles, judged_by=judge)
    if invalid == "externo":
        for name in (*roles.values(), judge):
            card(root, name, external_validation=(name == judge))
    out = gates().verify_delivery(claim("meta-resolve", "pass"), root=root,
                                  custody=tmp_path / "custody", reporting_agent=roles["implementer"])
    assert out["passed"] is False


@pytest.mark.parametrize("first", ["ausente", "nao_confere"])
def test_resumo_de_papeis_independe_da_ordem_das_alegacoes(tmp_path, first):
    root = guarded_roles(tmp_path, "meta-declara", roles=ROLES, judged_by=JUDGE)
    guarded_roles(tmp_path, "meta-misto")
    if first == "nao_confere":
        hand_verdict(root / "reports/guardian/meta-misto", "meta-misto",
                     roles={"sealed_by": "mesmo", "implementer": "mesmo", "judged_by": "juiz"})
    claims = [claim(name, "pass")["claims"][0] for name in ("meta-declara", "meta-misto")]
    one = gates().check_blinding(claims, root)
    two = gates().check_blinding(claims[::-1], root)
    assert one["separacao_de_papeis"] == two["separacao_de_papeis"] == first
    assert "papeis" not in one and "papeis" not in two
    assert one["alegacoes"] == two["alegacoes"]
    assert {row["contract_id"] for row in one["alegacoes"]} == {"meta-declara", "meta-misto"}


def test_a_spec_carrega_e_os_criterios_apontam_para_estes_testes():
    sys.path.insert(0, str(ROOT))
    from sdd.spec_engine import SpecRegistry
    reg = SpecRegistry()
    reg.load_formal_specs()
    spec = reg.get("SPEC-935-R1443")
    assert spec is not None
    assert {c.criterion_id for c in spec.criteria} == {f"R1443-{i}" for i in range(1, 6)}
    import yaml
    frontmatter = yaml.safe_load(SPEC.read_text(encoding="utf-8").split("---", 2)[1])
    criteria = frontmatter["evidence_contract"]["criteria"]
    assert set(criteria) == {f"R1443-{i}" for i in range(1, 6)}
    prefix = "tests/test_r1443_blind_protocol.py::"
    assert all(nodeid.startswith(prefix) for lst in criteria.values() for nodeid in lst)

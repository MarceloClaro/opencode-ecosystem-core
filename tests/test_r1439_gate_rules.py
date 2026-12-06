"""Casos das regras dos portões (SPEC-935-R1439).

Cada linha das tabelas quebra uma regra. ``scripts/gate_mutation.py`` desliga as
regras uma a uma e exige que algum caso daqui falhe. O nome do portão no nome do
teste é o que liga os dois.
"""
from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
import secrets
import subprocess
from types import SimpleNamespace

import pytest

from evolution.audit_gate import EvolutionAuditGate
from evolution.cycles import EvolutionRegistry
from mci.metacognitive_gate import aggregate, evaluate_claim
from scientific_lab import external_validation, submission_portal
from scientific_lab.native.common import dump, load, sha256_file

SHA = "a" * 64
WRONG_SHA = "0" * 64


@pytest.fixture
def manuscript(tmp_path):
    path = tmp_path / "projeto/06_manuscript/manuscript.md"
    path.parent.mkdir(parents=True)
    path.write_text("# Manuscrito\n", encoding="utf-8")
    return path


# --- publicação: validação externa, aceite e autorização (L4 e L5) ---

KINDS = ("external_validation", "acceptance", "authorization")


def attach(manuscript, kind, **changes):
    folder = manuscript.parents[2]
    (folder / "carta.txt").write_text("Aceite fictício, só para teste.", encoding="utf-8")
    valid = {
        "external_validation": {
            "independent": True, "verifier": "Auditora", "verdict": "passed", "scope": "cálculo",
            "signed_at": "2026-12-04", "artifact_sha256": sha256_file(manuscript)},
        "acceptance": {
            "decision": "accepted", "journal": "Revista", "decision_date": "2026-12-04",
            "editor": "Editora", "letter_path": "carta.txt",
            "letter_sha256": sha256_file(folder / "carta.txt")},
        "authorization": {
            "human_confirmation": True, "author_name": "Autora", "authorized_at": "2026-12-04",
            "manuscript_sha256": sha256_file(manuscript)},
    }[kind]
    artifact = dump(folder / f"{kind}.json", {**valid, **changes})
    return getattr(external_validation, f"attach_{kind}")(manuscript.parents[1], artifact)


def test_publicacao_libera_com_os_tres_artefatos(manuscript):
    for kind in KINDS:
        attach(manuscript, kind)
    result = external_validation.publication_gate(manuscript.parents[1])
    assert result["status"] == "cleared_for_publication"
    assert result["external_validation"] is True


def test_publicacao_bloqueia_sem_artefatos(manuscript):
    result = external_validation.publication_gate(manuscript.parents[1])
    assert result["external_validation"] is False
    assert result["reasons"] == ["external_validation_missing", "editorial_acceptance_missing",
                                 "authorization_missing"]


@pytest.mark.parametrize("kind, field, value", [
    ("external_validation", "independent", False),
    ("external_validation", "verifier", 1),
    ("external_validation", "verifier", " "),
    ("external_validation", "verdict", "talvez"),
    ("external_validation", "scope", 1),
    ("external_validation", "scope", " "),
    ("external_validation", "signed_at", 20261204),
    ("external_validation", "signed_at", "2026"),
    ("external_validation", "artifact_sha256", WRONG_SHA),
    ("acceptance", "decision", "rejected"),
    ("acceptance", "editor", 1),
    ("acceptance", "editor", " "),
    ("acceptance", "letter_path", "ausente.txt"),
    ("acceptance", "letter_sha256", WRONG_SHA),
    ("authorization", "human_confirmation", False),
    ("authorization", "author_name", 1),
    ("authorization", "author_name", " "),
    ("authorization", "manuscript_sha256", WRONG_SHA),
])
def test_publicacao_recusa_artefato_invalido(manuscript, kind, field, value):
    with pytest.raises(ValueError):
        attach(manuscript, kind, **{field: value})


@pytest.mark.parametrize("record, field, value, reason", [
    ("external-validation", "verdict", "partial", "external_validation_not_passed"),
    ("external-validation", "artifact_sha256", WRONG_SHA, "external_validation_hash_mismatch"),
    ("editorial-acceptance", "decision", "rejected", "editorial_acceptance_not_accepted"),
    ("publication-authorization", "manuscript_sha256", WRONG_SHA, "authorization_hash_mismatch"),
])
def test_publicacao_bloqueia_registro_alterado(manuscript, record, field, value, reason):
    for kind in KINDS:
        attach(manuscript, kind)
    path = manuscript.parents[1] / f"09_provenance/{record}.json"
    dump(path, {**load(path), field: value})
    result = external_validation.publication_gate(manuscript.parents[1])
    assert (result["status"], result["reasons"]) == ("blocked", [reason])
    assert result["external_validation"] is (record != "external-validation")


def test_publicacao_exige_arquivos_legiveis(manuscript):
    out = manuscript.parents[1]
    with pytest.raises(ValueError, match="artefato ausente"):
        external_validation.attach_external_validation(out, out / "ausente.json")
    with pytest.raises(ValueError, match="deve ser objeto"):
        external_validation.attach_external_validation(out, dump(out / "lista.json", []))
    manuscript.unlink()
    with pytest.raises(ValueError, match="manuscrito ausente"):
        external_validation.publication_gate(out)


# --- submissão ao periódico ---

@pytest.fixture
def package(manuscript):
    folder = manuscript.parents[1] / "10_submission"
    folder.mkdir()
    for name in ("manuscript.md", "manuscript.pdf", "cover-letter.md"):
        (folder / name).write_text("texto", encoding="utf-8")
    dump(folder / "submission-manifest.json", {"status": "completed"})
    dump(folder / "journal-checklist.json", {"items": [{"id": "titulo", "status": "pass"}]})
    dump(folder / "declarations.json", {"fields": {"etica": {"status": "provided"}}})
    dump(folder / "journal-compliance.json", {"status": "pass"})
    return folder


def submit(package, **changes):
    authorization = {"human_confirmation": True,
                     "manuscript_sha256": sha256_file(package.parent / "06_manuscript/manuscript.md")}
    options = {"profile_id": "plos-one", "confirm": True, "authorization": authorization,
               "backend": lambda *_: {"status": "submitted"}}
    return submission_portal.submit(package.parent, **{**options, **changes})


def test_submissao_so_conta_quando_o_portal_confirma(package):
    assert submit(package)["status"] == "submitted"
    assert submit(package, backend=lambda *_: {"status": "fila"})["status"] == "blocked"


@pytest.mark.parametrize("changes, reason", [
    ({"confirm": False}, "explicit_confirmation_required"),
    ({"authorization": None}, "authorization_required"),
    ({"authorization": {"human_confirmation": False}}, "authorization_required"),
    ({"authorization": {"human_confirmation": True}}, "authorization_hash_mismatch"),
    ({"backend": None}, "no_submission_backend_configured"),
])
def test_submissao_bloqueia_sem_decisao_humana(package, changes, reason):
    assert submit(package, **changes)["reason"] == reason


@pytest.mark.parametrize("name, content, reason", [
    ("cover-letter.md", None, "missing_cover_letter"),
    ("manuscript.pdf", None, "missing_render"),
    ("declarations.json", {}, "declarations_missing"),
    ("declarations.json", {"fields": {"etica": {"status": "pending_human"}}}, "declarations_pending"),
    ("journal-checklist.json", {}, "checklist_missing"),
    ("journal-checklist.json", {"items": [{"status": "pending_human"}]}, "checklist_pending"),
    ("journal-compliance.json", None, "journal_compliance_missing"),
    ("journal-compliance.json", {"status": "blocked"}, "journal_compliance_blocked"),
])
def test_submissao_bloqueia_pacote_incompleto(package, name, content, reason):
    if content is None:
        (package / name).unlink()
    else:
        dump(package / name, content)
    result = submit(package)
    assert (result["reason"], result["reasons"]) == ("preflight_blocked", [reason])


# --- alegações: confiança não vira verdade ---

EXTERNAL = {"independent": True, "verifier": "Auditora", "artifact_sha256": SHA}
TWO_SOURCES = "high_confidence_requires_two_independent_sources"


def evidence(source="s1", **changes):
    return {"source_id": source, "quote": "trecho", "source_sha256": SHA,
            "literal_verified": True, **changes}


def claim(**changes):
    return {"id": "c1", "text": "texto", "confidence": 0.9, "inference_level": "inference",
            "evidence": [evidence("s1"), evidence("s2")], "contradictions": [],
            "falsifier": "outra amostra muda o resultado",
            "mechanism": "mecanismo descrito por extenso", **changes}


@pytest.mark.parametrize("changes", [
    {"confidence": True}, {"confidence": "0.9"}, {"confidence": 1.1},
    {"text": 1}, {"text": " "}, {"text": "x" * 4001},
    {"inference_level": "certeza"},
    {"contradictions": "nenhuma"}, {"contradictions": [1]},
    {"evidence": [evidence(literal_verified=False)]}, {"evidence": [list(evidence())]},
    {"evidence": [evidence(extra=1)]},
    {"evidence": [evidence(source_sha256=1)]}, {"evidence": [evidence(source_sha256="x")]},
])
def test_alegacoes_recusa_campo_invalido(changes):
    with pytest.raises(ValueError):
        evaluate_claim(claim(**changes))


@pytest.mark.parametrize("changes, options, status, reasons", [
    ({}, {}, "candidate", []),
    ({}, {"external_validation": EXTERNAL}, "externally_supported", []),
    ({}, {"external_validation": {**EXTERNAL, "independent": False}}, "candidate", []),
    ({}, {"external_validation": {**EXTERNAL, "verifier": 1}}, "candidate", []),
    ({}, {"external_validation": {**EXTERNAL, "verifier": " "}}, "candidate", []),
    ({}, {"external_validation": {**EXTERNAL, "artifact_sha256": 1}}, "candidate", []),
    ({}, {"external_validation": {**EXTERNAL, "artifact_sha256": "x"}}, "candidate", []),
    ({"falsifier": 1}, {}, "blocked", ["missing_falsifier"]),
    ({"falsifier": " "}, {}, "blocked", ["missing_falsifier"]),
    ({"mechanism": "curto"}, {}, "partial", ["inference_without_mechanism"]),
    ({"mechanism": "curto", "inference_level": "observation"}, {}, "candidate", []),
    ({"evidence": []}, {}, "blocked", ["no_literal_evidence", TWO_SOURCES]),
    ({"evidence": "texto"}, {}, "blocked", ["no_literal_evidence", TWO_SOURCES]),
    ({"evidence": [evidence()]}, {}, "partial", [TWO_SOURCES]),
    ({"evidence": [evidence()], "confidence": 0.7}, {}, "candidate", []),
    ({"contradictions": ["outro estudo discorda"]}, {}, "partial", ["unresolved_contradictions"]),
    ({}, {"calibration": {"brier": 0.3, "samples": 5}}, "partial", ["calibration_brier_above_0.25"]),
    ({}, {"calibration": {"brier": 0.3, "samples": 4}}, "candidate", []),
    ({}, {"calibration": {"brier": 0.2, "samples": 5}}, "candidate", []),
    ({}, {"calibration": {"samples": 5}}, "candidate", []),
])
def test_alegacoes_recebem_o_status_que_a_evidencia_sustenta(changes, options, status, reasons):
    result = evaluate_claim(claim(**changes), **options)
    assert (result["status"], result["reasons"]) == (status, reasons)


@pytest.mark.parametrize("options", [
    {"external_validation": "sim"}, {"calibration": "boa"}, {"calibration": {"brier": 2}},
    {"calibration": {"samples": 5.0}}, {"calibration": {"samples": -1}},
])
def test_alegacoes_recusa_calibracao_ou_validacao_malformada(options):
    with pytest.raises(ValueError):
        evaluate_claim(claim(), **options)


def test_alegacoes_exige_objeto_completo():
    with pytest.raises(ValueError, match="objeto"):
        evaluate_claim([])
    with pytest.raises(ValueError, match="incompleto"):
        evaluate_claim({"id": "c1"})


def test_alegacoes_em_conjunto_valem_pela_mais_fraca():
    assert aggregate([claim()])["status"] == "candidate"
    assert aggregate([claim()], external_validation=EXTERNAL)["status"] == "externally_supported"
    assert aggregate([claim(), claim(contradictions=["x"])])["status"] == "partial"
    assert aggregate([claim(), claim(evidence=[])])["status"] == "blocked"
    for invalid in ([], (claim(),)):
        with pytest.raises(ValueError):
            aggregate(invalid)


# --- auditoria e registro dos ciclos evolutivos ---

@pytest.mark.parametrize("changes, passed", [
    ({}, True), ({"verifier_identity": ""}, False), ({"verifier_identity": "gerador"}, False),
    ({"artifact_files": {}}, False), ({"evidence_trail": []}, False),
])
def test_auditoria_exige_verificador_artefato_e_trilha(changes, passed):
    cycle = {"objective": "objetivo", "changes": [], "artifact_files": {"a": b"1"},
             "verifier_identity": "auditora", "generator_identity": "gerador",
             "evidence_trail": ["teste"], **changes}
    assert EvolutionAuditGate().verify_cycle(**cycle).passed is passed


def test_auditoria_detecta_artefato_alterado_ou_nao_registrado(tmp_path):
    gate = EvolutionAuditGate()
    artifact = dump(tmp_path / "a.json", {})
    hashes = gate.resolve_artifacts({"a": artifact, "b": b"1"})
    assert hashes == {"a": sha256_file(artifact), "b": hashlib.sha256(b"1").hexdigest()}
    for registered, passed in ((hashes, True), ({"a": hashes["a"]}, False), ({**hashes, "b": SHA}, False)):
        result = gate.verify_tamper(artifact_files={"a": artifact, "b": b"1"}, registered_hashes=registered)
        assert result.passed is passed
    assert gate.merkle_root({}) == ""


def record(registry, **changes):
    return registry.record_audited(**{
        "objective": "objetivo", "changes": [], "artifact_hashes": {"a": SHA}, "round_id": "R1",
        "external_verdict": {"passed": True}, "verifier_identity": "auditora",
        "generator_identity": "gerador", **changes})


@pytest.mark.parametrize("changes", [
    {"external_verdict": None}, {"external_verdict": {"passed": False}},
    {"verifier_identity": ""}, {"verifier_identity": "gerador"},
])
def test_registro_recusa_ciclo_sem_veredito_de_outra_pessoa(tmp_path, changes):
    with pytest.raises(PermissionError):
        record(EvolutionRegistry(tmp_path / "cycles.json"), **changes)


def test_registro_ancora_o_estado_quando_pedido(tmp_path):
    registry = EvolutionRegistry(tmp_path / "cycles.json")
    record(registry)
    assert record(registry).state_merkle_root
    assert record(registry, anchor_state=False).state_merkle_root == ""


# --- guardião cego do nível L3 ---

PASSPHRASE = "senha da guardiã"
REFERENCE = {"or": 0.31415926}
TOLERANCE = {"or": 0.001}


def blind_guardian():
    assert importlib.util.find_spec("scientific_lab.blind_guardian"), "falta o guardião cego"
    return importlib.import_module("scientific_lab.blind_guardian")


def rewrite_seal(guardian, contract, secret):
    """Recifra um envelope forjado para exercitar checagens internas do juiz."""
    module = blind_guardian()
    salt = secrets.token_bytes(16)
    envelope = {"secret": secret, "contract_sha256": module._digest(contract)}
    (guardian.custody / "meta.sealed").write_bytes(
        salt + module._cipher(PASSPHRASE, salt).encrypt(json.dumps(envelope).encode()))
    dump(guardian.contract / "contract.json", contract)


@pytest.fixture
def guardian(tmp_path):
    root = tmp_path / "repositorio"
    root.mkdir()
    subprocess.run(["git", "init", "-q", root], check=True)
    paths = {"root": root, "custody": tmp_path / "custodia"}

    def seal(contract_id="meta", references=REFERENCE, tolerances=TOLERANCE, passphrase=PASSPHRASE,
             **changes):
        return blind_guardian().seal(contract_id, references, tolerances, passphrase,
                                     **{**paths, **changes})

    def judge(observed, passphrase=PASSPHRASE, **options):
        return blind_guardian().judge("meta", observed, passphrase, **paths, **options)

    return SimpleNamespace(seal=seal, judge=judge, contract=root / "reports/guardian/meta", **paths)


def test_guardiao_julga_uma_vez_sem_mostrar_a_referencia(guardian):
    guardian.seal()
    verdict = guardian.judge({"or": 0.3146})
    assert (verdict["status"], verdict["metrics"]) == ("pass", {"or": "pass"})
    assert verdict["external_validation"] is False
    stored = [path for folder in (guardian.root, guardian.custody) for path in folder.rglob("meta*/*.json")]
    stored += list(guardian.custody.iterdir())
    # contrato, veredito, recibo de julgamento e selo consumido
    assert len(stored) == 4 and not any(b"0.31415926" in path.read_bytes() for path in stored)
    with pytest.raises(ValueError, match="julgado"):
        guardian.judge({"or": 0.3146})


def test_guardiao_reprova_e_so_revela_se_a_pessoa_pedir(guardian):
    contract = guardian.seal()
    verdict = guardian.judge({"or": 0.5}, reveal=True)
    assert verdict["status"] == "fail"
    assert verdict["secret"]["references"] == REFERENCE
    secret = json.dumps(verdict["secret"], sort_keys=True).encode()
    assert hashlib.sha256(secret).hexdigest() == contract["secret_sha256"]
    # a revelação existe só na resposta ao terminal, nunca no veredito gravado
    assert b"0.31415926" not in (guardian.contract / "verdict.json").read_bytes()


def test_guardiao_guarda_selo_e_recibo_so_para_o_dono(guardian):
    guardian.seal()
    sealed = guardian.custody / "meta.sealed"
    assert sealed.stat().st_mode & 0o777 == 0o600
    guardian.judge({"or": 0.3146})
    assert (guardian.custody / "meta.judgments.jsonl").stat().st_mode & 0o777 == 0o600


def test_guardiao_recusa_rejulgar_com_selo_restaurado(guardian):
    guardian.seal()
    backup = (guardian.custody / "meta.sealed").read_bytes()
    assert guardian.judge({"or": 0.3146})["status"] == "pass"
    (guardian.custody / "meta.sealed").write_bytes(backup)
    with pytest.raises(ValueError, match="já foi julgado"):
        guardian.judge({"or": 0.3146})


def test_guardiao_recusa_tolerancia_negativa(guardian):
    with pytest.raises(ValueError, match="menor que 0"):
        guardian.seal(tolerances={"or": -0.001})


def test_guardiao_recusa_contrato_alterado_depois_de_selado(guardian):
    contract = guardian.seal()
    dump(guardian.contract / "contract.json", {**contract, "secret_sha256": "0" * 64})
    with pytest.raises(ValueError, match="mudou"):
        guardian.judge({"or": 0.3146})


def test_guardiao_recusa_compromisso_do_segredo_trocado(guardian):
    contract = guardian.seal()
    secret = {"references": REFERENCE, "nonce": "0" * 32}
    rewrite_seal(guardian, {**contract, "secret_sha256": "0" * 64}, secret)
    with pytest.raises(ValueError, match="mudou"):
        guardian.judge({"or": 0.3146})


def test_guardiao_recusa_tolerancia_sem_referencia(guardian):
    contract = guardian.seal()
    secret = {"references": REFERENCE, "nonce": "0" * 32}
    module = blind_guardian()
    forged = {**contract, "tolerances": {**contract["tolerances"], "extra": 1},
              "secret_sha256": module._digest(secret)}
    rewrite_seal(guardian, forged, secret)
    with pytest.raises(ValueError, match="exatamente"):
        guardian.judge({"or": 0.3146})


@pytest.mark.parametrize("field, value", [("schema", "outro"), ("id", "outro")])
def test_guardiao_exige_contrato_do_proprio_identificador(guardian, field, value):
    contract = guardian.seal()
    dump(guardian.contract / "contract.json", {**contract, field: value})
    with pytest.raises(ValueError, match="não corresponde"):
        guardian.judge({"or": 0.3146})


def test_guardiao_recusa_julgar_sem_o_selo(guardian):
    guardian.seal()
    (guardian.custody / "meta.sealed").unlink()
    with pytest.raises(ValueError, match="não está na custódia"):
        guardian.judge({"or": 0.3146})


def test_guardiao_recusa_selo_truncado(guardian):
    guardian.seal()
    (guardian.custody / "meta.sealed").write_bytes(b"")
    with pytest.raises(ValueError, match="incompleta"):
        guardian.judge({"or": 0.3146})


def test_guardiao_nao_sela_de_novo_com_recibo_existente(guardian):
    guardian.seal()
    guardian.judge({"or": 0.3146})
    for path in guardian.contract.iterdir():
        path.unlink()
    guardian.contract.rmdir()
    (guardian.custody / "meta.judged").unlink()
    with pytest.raises(ValueError, match="já existe"):
        guardian.seal()


@pytest.mark.parametrize("changes", [
    {"contract_id": "../fora"}, {"references": {}, "tolerances": {}}, {"references": {"or": True}},
    {"references": {"or": float("nan")}}, {"references": {"rr": 1.5}}, {"passphrase": "curta"},
])
def test_guardiao_recusa_contrato_invalido(guardian, changes):
    with pytest.raises(ValueError):
        guardian.seal(**changes)


def test_guardiao_exige_custodia_fora_do_repositorio(guardian):
    with pytest.raises(ValueError, match="fora"):
        guardian.seal(custody=guardian.root / "custodia")


def test_guardiao_nao_troca_um_contrato_existente(guardian):
    guardian.seal()
    sealed = guardian.custody / "meta.sealed"
    sealed.rename(guardian.custody / "guardado")
    with pytest.raises(ValueError, match="já existe"):
        guardian.seal()
    (guardian.custody / "outro.sealed").touch()
    with pytest.raises(ValueError, match="já existe"):
        guardian.seal("outro")


def test_guardiao_recusa_referencia_que_ja_esta_no_repositorio(guardian, tmp_path):
    (guardian.root / "artigo.md").write_text("OR 0,31415926; tau² 0,25", encoding="utf-8")
    with pytest.raises(ValueError, match="artigo.md"):
        guardian.seal()
    assert guardian.seal(references={"or": 0.25})
    (tmp_path / "sem-git").mkdir()
    with pytest.raises(ValueError, match="procurar"):
        guardian.seal("outro", root=tmp_path / "sem-git")


def test_guardiao_detecta_tolerancia_afrouxada_depois(guardian):
    contract = guardian.seal()
    dump(guardian.contract / "contract.json", {**contract, "tolerances": {"or": 9}})
    with pytest.raises(ValueError, match="mudou"):
        guardian.judge({"or": 0.3146})


@pytest.mark.parametrize("observed, passphrase", [
    ({"or": 0.3146}, "outra senha longa"), ({"or": 0.3146, "extra": 1}, PASSPHRASE),
    ({"or": float("nan")}, PASSPHRASE),
])
def test_guardiao_nao_gasta_o_julgamento_com_entrada_invalida(guardian, observed, passphrase):
    guardian.seal()
    with pytest.raises(ValueError):
        guardian.judge(observed, passphrase)
    assert guardian.judge({"or": 0.3146})["status"] == "pass"


# --- guardião: papéis selados e julgados (R1443) ---

ROLES = {"sealed_by": "scientist-falsification", "implementer": "code-reviewer"}


def test_guardiao_sela_os_papeis_dentro_do_contrato(guardian):
    # R1443: com papéis, eles entram no contrato (e no hash); sem eles o contrato fica como antes.
    contract = guardian.seal(roles=ROLES)
    assert contract["roles"] == ROLES and load(guardian.contract / "contract.json")["roles"] == ROLES


def test_guardiao_julga_contrato_com_papeis_registrando_o_juiz(guardian):
    guardian.seal(roles=ROLES)
    verdict = guardian.judge({"or": 0.3146}, judged_by="scientist-feynman")
    assert verdict["roles"] == {**ROLES, "judged_by": "scientist-feynman"}
    assert verdict["internal_blind_review"] is True and verdict["external_validation"] is False
    entry = json.loads((guardian.custody / "meta.judgments.jsonl").read_text(encoding="utf-8"))
    assert entry["verdict_sha256"] == blind_guardian()._digest(verdict)


def test_guardiao_recusa_juiz_em_contrato_sem_papeis(guardian):
    guardian.seal()  # sem papéis
    with pytest.raises(ValueError, match="não declarou papéis"):
        guardian.judge({"or": 0.3146}, judged_by="scientist-feynman")


@pytest.mark.parametrize("roles", [list(ROLES), {"sealed_by": "s"}, {**ROLES, "extra": "e"},
                                   {"sealed_by": 7, "implementer": "i"},
                                   {"sealed_by": "s", "implementer": "../i"},
                                   {"sealed_by": "mesmo", "implementer": "mesmo"}])
def test_guardiao_recusa_papeis_mal_formados_antes_de_selar(guardian, roles):
    with pytest.raises(ValueError):
        guardian.seal(roles=roles)
    assert not (guardian.custody / "meta.sealed").exists()


@pytest.mark.parametrize("judge_id", [None, 7, "../juiz", ROLES["sealed_by"], ROLES["implementer"]])
def test_guardiao_recusa_juiz_invalido_ou_colidido_sem_gastar_selo(guardian, judge_id):
    guardian.seal(roles=ROLES)
    with pytest.raises(ValueError):
        guardian.judge({"or": 0.3146}, judged_by=judge_id)
    assert (guardian.custody / "meta.sealed").is_file()


# --- entrega: evidência de teste do portão SDD/TDD ---

CASE = "tests/test_r1439_gate_rules.py"
TARGET = f"{CASE}::test_entrega_aceita_evidencia_integra"


@pytest.fixture
def delivery():
    engine = importlib.import_module("sdd.spec_engine")

    def contract(targets):
        return engine._canonical_evidence_contract_sha256(
            {"version": 1, "mode": "criterion-runtime-v1", "criteria": targets})

    sha, run = contract({"c1": [TARGET]}), object()
    spec = SimpleNamespace(
        spec_id="SPEC-TESTE", test_file=CASE, _evidence_contract_test_file=CASE,
        evidence_contract_mode="criterion-runtime-v1", evidence_contract_valid=True,
        evidence_contract_sha256=sha, criterion_test_targets={"c1": (TARGET,)},
        criteria=[SimpleNamespace(criterion_id="c1", requires_trusted_test_evidence=True)])
    common = {"spec_id": spec.spec_id, "test_file": CASE, "executed": True, "passed": True,
              "returncode": 0, "summary": "1 passed", "error": None, "contract_sha256": sha,
              "execution_id": "execucao", "_run_seal": run}
    record = engine._issue_criterion_runtime_record(
        criterion_id="c1", test_target=TARGET, passed_count=1, collected_count=1, failed_count=0,
        skipped_count=0, xfailed_count=0, xpassed_count=0, error_count=0, **common)
    proof = engine._issue_trusted_test_evidence(criterion_records=(record,), **common)
    return SimpleNamespace(
        engine=engine, contract=contract, spec=spec, record=record, proof=proof,
        complete=lambda: engine._validate_criterion_runtime_evidence(proof, spec)[0],
        simple=lambda: engine._matches_trusted_test_evidence(proof, spec),
        targets=lambda: engine._strict_contract_targets_for_spec(spec))


def change(item, **fields):
    for name, value in fields.items():
        object.__setattr__(item, name, value)


def imitation(item):
    return SimpleNamespace(**{name: getattr(item, name) for name in item.__slots__})


def test_entrega_aceita_evidencia_integra(delivery):
    assert delivery.complete() and delivery.simple() and delivery.targets()


@pytest.mark.parametrize("field, value", [
    ("_seal", None), ("spec_id", "SPEC-OUTRA"), ("test_file", "tests/outro.py"), ("scope", "externo"),
    ("external_validation", True), ("executed", False), ("passed", False),
    ("returncode", False), ("returncode", 1),
])
def test_entrega_recusa_evidencia_alterada(delivery, field, value):
    change(delivery.proof, **{field: value})
    assert not delivery.complete() and not delivery.simple()


@pytest.mark.parametrize("field, value", [
    ("contract_sha256", WRONG_SHA), ("error", "falha"), ("criterion_records", ()),
])
def test_entrega_recusa_evidencia_sem_vinculo_com_o_contrato(delivery, field, value):
    change(delivery.proof, **{field: value})
    assert not delivery.complete()


@pytest.mark.parametrize("execution_id", [1, ""])
def test_entrega_exige_identificador_da_execucao(delivery, execution_id):
    change(delivery.proof, execution_id=execution_id)
    change(delivery.record, execution_id=execution_id)
    assert not delivery.complete()


def test_entrega_recusa_imitacao_da_evidencia(delivery):
    engine, spec, proof = delivery.engine, delivery.spec, delivery.proof
    assert engine._validate_criterion_runtime_evidence(imitation(proof), spec) == (False, {"c1": False})
    assert not engine._matches_trusted_test_evidence(imitation(proof), spec)
    change(proof, criterion_records=[delivery.record])
    assert not delivery.complete()
    change(proof, criterion_records=(imitation(delivery.record),))
    assert not delivery.complete()


def test_entrega_recusa_registro_repetido_ou_fora_do_contrato(delivery):
    change(delivery.proof, criterion_records=(delivery.record, delivery.record))
    assert not delivery.complete()
    extra = delivery.engine._issue_criterion_runtime_record(
        **{name: getattr(delivery.record, name) for name in delivery.record.__slots__
           if name not in ("_seal", "_frozen", "criterion_id")}, criterion_id="c2")
    change(delivery.proof, criterion_records=(delivery.record, extra))
    assert not delivery.complete()


@pytest.mark.parametrize("field, value", [
    ("_seal", None), ("spec_id", "SPEC-OUTRA"), ("test_file", "tests/outro.py"),
    ("contract_sha256", WRONG_SHA), ("execution_id", "outra"), ("_run_seal", None),
    ("executed", False), ("passed", False), ("returncode", False), ("returncode", 1),
    ("error", "falha"), ("passed_count", True), ("passed_count", 0), ("collected_count", 0),
    ("failed_count", 1), ("skipped_count", 1), ("xfailed_count", 1), ("xpassed_count", 1),
    ("error_count", 1),
])
def test_entrega_recusa_registro_de_teste_sem_sucesso_pleno(delivery, field, value):
    change(delivery.record, **{field: value})
    assert not delivery.complete()


@pytest.mark.parametrize("field, value", [
    ("evidence_contract_mode", "legacy"), ("evidence_contract_valid", False),
    ("evidence_contract_sha256", 1), ("evidence_contract_sha256", WRONG_SHA),
    ("criterion_test_targets", {"c1"}), ("criterion_test_targets", {"c1": [TARGET]}),
    ("criterion_test_targets", {"c1": (TARGET,), "c2": (TARGET,)}),
    ("_evidence_contract_test_file", "tests/outro.py"),
])
def test_entrega_recusa_especificacao_alterada(delivery, field, value):
    change(delivery.spec, **{field: value})
    assert delivery.targets() is None and not delivery.complete()


@pytest.mark.parametrize("criteria, targets", [
    ([], {}), (None, {"c1": ()}), (None, {"c1": (TARGET, TARGET)}), (None, {"c1": ("--opcao",)}),
])
def test_entrega_recusa_contrato_vazio_repetido_ou_inseguro(delivery, criteria, targets):
    if criteria is not None:
        delivery.spec.criteria = criteria
    delivery.spec.criterion_test_targets = targets
    delivery.spec.evidence_contract_sha256 = delivery.contract(
        {name: list(values) for name, values in targets.items()})
    assert delivery.targets() is None


def test_entrega_sem_arquivo_de_teste_nao_tem_evidencia(delivery):
    delivery.spec.test_file = None
    change(delivery.proof, test_file=None)
    assert not delivery.simple()


def test_entrega_nao_reaproveita_a_mesma_execucao(delivery):
    proof = delivery.engine._issue_trusted_test_evidence(
        "SPEC-TESTE", CASE, executed=True, passed=True, returncode=0, summary="")
    assert delivery.engine._consume_strict_runtime_execution(proof)
    assert not delivery.engine._consume_strict_runtime_execution(proof)

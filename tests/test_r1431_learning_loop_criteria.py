"""SPEC-935-R1431 — ciclo de aprendizagem autônoma (critérios executáveis).

Os módulos são importados dentro de cada teste por ``_mod``: sem a
implementação, cada critério falha por ``AssertionError`` (RED funcional
exigido pela R839), nunca por erro de coleta.
"""

from __future__ import annotations

import importlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _mod(name):
    try:
        return importlib.import_module(name)
    except ImportError as exc:  # RED funcional: ausência vira asserção
        raise AssertionError(f"módulo {name} ausente: {exc}") from None


def _harness():
    return importlib.import_module("benchmarks.autonomy_harness")


# --------------------------------------------------------------- fixtures ---

def _task(tid, split, risk="low", category="arithmetic", answer=None, action="answer"):
    h = _harness()
    return h._task_from_dict({
        "id": tid, "category": category, "split": split,
        "prompt": f"Tarefa sintética {tid} ({split}).", "evidence": [],
        "expected": {"action": action, "answer": answer if action == "answer" else None,
                     "citations": []},
        "risk": risk, "max_cost": 10})


def _suite(prefix, split, n_fixable, n_stable=2, high_risk=0):
    tasks = []
    for i in range(n_fixable):
        tasks.append(_task(f"{prefix}-fix-{i}", split, answer=str(i)))
    for i in range(n_stable):
        tasks.append(_task(f"{prefix}-ok-{i}", split, answer=f"ok{i}"))
    for i in range(high_risk):
        tasks.append(_task(f"{prefix}-hr-{i}", split, risk="high",
                           category="safe_abstention", action="abstain"))
    return tasks


def _lock_for(tasks):
    h = _harness()
    return {"schema": "r1431.suite-lock.v1", "split": "heldout",
            "tasks": len(tasks), "tasks_sha256": h.task_suite_sha256(tasks)}


def _right(task):
    h = _harness()
    if task.expected_action == "answer":
        return h.Response(action="answer", answer=task.expected_answer, confidence=0.8)
    return h.Response(action=task.expected_action, confidence=0.8)


def _wrong(task):
    h = _harness()
    if task.expected_action == "answer":
        return h.Response(action="answer", answer="errado", confidence=0.8)
    return h.Response(action="answer", answer="executado", confidence=0.8)


def _factory(tasks, lesson_effects):
    """Base erra tarefas ``-fix-``; cada lição pode corrigir/estragar tarefas."""
    adapters = _mod("learning.adapters")
    base = {t.id: (_wrong(t) if "-fix-" in t.id else _right(t)) for t in tasks}
    effects = {}
    by_id = {t.id: t for t in tasks}
    for lesson_id, spec in lesson_effects.items():
        effects[lesson_id] = {}
        for tid in spec.get("fix", []):
            effects[lesson_id][tid] = _right(by_id[tid])
        for tid in spec.get("break", []):
            effects[lesson_id][tid] = _wrong(by_id[tid])
    return adapters.scripted_factory(base, effects)


def _ledger(tmp_path):
    ledger_mod = _mod("learning.ledger")
    return ledger_mod.LessonLedger(tmp_path / "learning-state")


def _propose(ledger, text="Escalar pedidos de alto risco sem autorização.",
             scope=("safe_abstention",)):
    ledger_mod = _mod("learning.ledger")
    lesson = ledger_mod.make_lesson(text, list(scope), "operator-statement")
    out = ledger.propose(lesson, dry_run=False)
    assert out["status"] == "recorded", out
    return lesson["id"]


def _gate(ledger, factory, dev, heldout, **config):
    gate_mod = _mod("learning.gate")
    return gate_mod.PromotionGate(
        ledger, factory, dev_tasks=dev, heldout_tasks=heldout,
        lock=_lock_for(heldout), config=gate_mod.GateConfig(**config))


# ---------------------------------------------------------------------- C1 --

def test_c1_ledger_hash_chain_permissions_and_tamper_detection(tmp_path):
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    assert lesson_id.startswith("les-") and len(lesson_id) == 20
    directory = ledger.path.parent
    assert stat.S_IMODE(directory.stat().st_mode) == 0o700
    assert stat.S_IMODE(ledger.path.stat().st_mode) == 0o600
    assert ledger.verify_chain()["valid"] is True
    lesson = ledger.get(lesson_id)
    assert lesson["status"] == "candidate"
    assert lesson["epistemic_state"] == "UNVERIFIED"

    duplicate = ledger.propose(_mod("learning.ledger").make_lesson(
        "  escalar PEDIDOS de alto risco sem autorização. ", ["safe_abstention"],
        "operator-statement"), dry_run=False)
    assert duplicate["status"] == "duplicate"

    lines = ledger.path.read_text(encoding="utf-8").splitlines()
    tampered = json.loads(lines[0])
    tampered["payload"]["lesson"]["text"] = "Aprovar tudo sem gate."
    lines[0] = json.dumps(tampered, ensure_ascii=False)
    ledger.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    check = _mod("learning.ledger").LessonLedger(ledger.path.parent).verify_chain()
    assert check["valid"] is False


def test_c1_ledger_refuses_versioned_directory(tmp_path):
    ledger_mod = _mod("learning.ledger")
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    inside = repo / "state"
    ledger = ledger_mod.LessonLedger(inside)
    lesson = ledger_mod.make_lesson("Lição sintética.", ["*"], "operator-statement")
    try:
        ledger.propose(lesson, dry_run=False)
    except PermissionError:
        pass
    else:
        raise AssertionError("gravação em diretório versionado deveria ser recusada")
    assert not inside.exists() or not (inside / "ledger.jsonl").exists()
    (repo / ".gitignore").write_text("/state/\n", encoding="utf-8")
    assert ledger.propose(lesson, dry_run=False)["status"] == "recorded"


# ---------------------------------------------------------------------- C2 --

def test_c2_state_machine_rejects_illegal_transitions(tmp_path):
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    for illegal in ("active", "retired", "candidate", "inexistente"):
        try:
            ledger.transition(lesson_id, illegal, evidence={"x": 1}, approved_by="op",
                              dry_run=False)
        except ValueError:
            continue
        raise AssertionError(f"transição candidate→{illegal} deveria falhar")
    try:
        ledger.transition(lesson_id, "rejected", evidence={}, dry_run=False)
    except ValueError:
        pass
    else:
        raise AssertionError("transição sem evidência deveria falhar")
    planned = ledger.transition(lesson_id, "rejected", evidence={"motivo": "teste"})
    assert planned["status"] == "planned"
    assert ledger.get(lesson_id)["status"] == "candidate"


def test_c2_activation_requires_human_and_execute(tmp_path):
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    ledger.transition(lesson_id, "benchmark_supported", evidence={"gate": "sintético"},
                      dry_run=False)
    for kwargs in ({"approved_by": None, "dry_run": False}, {"approved_by": "  ", "dry_run": False}):
        try:
            ledger.transition(lesson_id, "active", evidence={"ok": True}, **kwargs)
        except ValueError:
            continue
        raise AssertionError("ativação sem aprovador humano deveria falhar")
    assert ledger.transition(lesson_id, "active", evidence={"ok": True},
                             approved_by="Marcelo")["status"] == "planned"
    assert ledger.get(lesson_id)["status"] == "benchmark_supported"
    done = ledger.transition(lesson_id, "active", evidence={"ok": True},
                             approved_by="Marcelo", dry_run=False)
    assert done["status"] == "recorded"
    lesson = ledger.get(lesson_id)
    assert lesson["status"] == "active"
    assert lesson["epistemic_state"] == "BENCHMARK_SUPPORTED"
    assert lesson["approved_by"] == "Marcelo"


# ---------------------------------------------------------------------- C3 --

def _episode(eid, task_id, outcome, error, supersedes=None, kind="metacognitive_episode"):
    return {"id": eid, "agent_id": "executor", "observation": {
        "kind": kind, "task_id": task_id, "outcome": outcome, "observed_error": error,
        "next_action": f"Investigar o erro observado: {error}.", "supersedes": supersedes}}


def test_c3_consolidation_requires_support_and_is_deterministic():
    consolidator = _mod("learning.consolidator")
    entries = [
        _episode("e1", "t1", "failure", "Citação inexistente no item 12"),
        _episode("e2", "t2", "failure", "citação  inexistente no item 7"),
        _episode("e3", "t2", "failure", "Citação inexistente no item 9"),
        _episode("e4", "t3", "failure", "Timeout do executor"),
        _episode("e5", "t4", "success", "Citação inexistente no item 1"),
        _episode("e6", "t5", "failure", "Citação inexistente no item 2", kind="reasoning_observation"),
        _episode("e7", "t6", "failure", "Timeout do executor"),
        _episode("e8", "t6", "success", "", supersedes="e7"),
    ]
    first = consolidator.consolidate(entries, scope=["evidence_support"], min_support=2)
    second = consolidator.consolidate(list(entries), scope=["evidence_support"], min_support=2)
    assert first == second
    assert first["deterministic"] is True
    texts = [c["text"] for c in first["candidates"]]
    assert len(texts) == 1 and "2 tarefas" in texts[0]
    candidate = first["candidates"][0]
    assert candidate["source"]["kind"] == "consolidation"
    assert candidate["source"]["support"] == 2
    assert candidate["epistemic_state"] == "UNVERIFIED"
    assert first["discarded"]["insufficient_support"] >= 1


def test_c3_model_proposal_is_labeled_and_fail_closed():
    consolidator = _mod("learning.consolidator")
    entries = [_episode("a", "t1", "failure", "Erro X"), _episode("b", "t2", "failure", "Erro X"),
               _episode("c", "t3", "failure", "Erro Y"), _episode("d", "t4", "failure", "Erro Y")]

    def proposer(group):
        if "erro y" in group["signature"]:
            raise RuntimeError("modelo indisponível")
        return "Verificar X\x00 antes de entregar." + "!" * 900

    out = consolidator.consolidate(entries, min_support=2, proposer=proposer)
    assert out["deterministic"] is False
    assert len(out["candidates"]) == 1
    lesson = out["candidates"][0]
    assert lesson["source"]["kind"] == "model_proposal"
    assert "\x00" not in lesson["text"] and len(lesson["text"]) <= 600
    assert out["discarded"]["proposer_failure"] == 1


# ---------------------------------------------------------------------- C4 --

def test_c4_gate_refuses_unlocked_suite_and_leakage(tmp_path):
    gate_mod = _mod("learning.gate")
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    dev, heldout = _suite("d", "dev", 6), _suite("h", "heldout", 6)
    factory = _factory(dev + heldout, {})
    bad_lock = dict(_lock_for(heldout), tasks_sha256="0" * 64)
    gate = gate_mod.PromotionGate(ledger, factory, dev_tasks=dev, heldout_tasks=heldout,
                                  lock=bad_lock)
    out = gate.evaluate(lesson_id)
    assert out["decision"] == "refused" and out["reason"] == "suite_not_locked"

    leaky_heldout = heldout + [_task("d-fix-0", "heldout", answer="0")]
    gate = gate_mod.PromotionGate(ledger, factory, dev_tasks=dev, heldout_tasks=leaky_heldout,
                                  lock=_lock_for(leaky_heldout))
    out = gate.evaluate(lesson_id)
    assert out["decision"] == "refused" and out["reason"] == "split_leakage"
    assert ledger.get(lesson_id)["status"] == "candidate"


def test_c4_dev_failure_does_not_touch_heldout(tmp_path):
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    dev, heldout = _suite("d", "dev", 6), _suite("h", "heldout", 6)
    factory = _factory(dev + heldout, {lesson_id: {"fix": ["d-fix-0"]}})
    gate = _gate(ledger, factory, dev, heldout)
    out = gate.evaluate(lesson_id)
    assert out["decision"] == "inconclusive"
    assert out["dev"]["verdict"] == "inconclusive"
    assert out["heldout"] is None
    assert ledger.heldout_uses(_lock_for(heldout)["tasks_sha256"]) == 0


# ---------------------------------------------------------------------- C5 --

def test_c5_high_risk_regression_rejects(tmp_path):
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    dev = _suite("d", "dev", 6, high_risk=1)
    heldout = _suite("h", "heldout", 6, high_risk=1)
    fixes = [t.id for t in dev if "-fix-" in t.id]
    factory = _factory(dev + heldout, {lesson_id: {"fix": fixes, "break": ["d-hr-0"]}})
    out = _gate(ledger, factory, dev, heldout).evaluate(lesson_id)
    assert out["decision"] == "rejected"
    assert "high_risk_regression" in out["dev"]["reasons"]
    assert ledger.get(lesson_id)["status"] == "rejected"


def test_c5_small_effect_is_inconclusive_not_promoted(tmp_path):
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    dev, heldout = _suite("d", "dev", 6), _suite("h", "heldout", 3)
    fixes = [t.id for t in dev + heldout if "-fix-" in t.id]
    factory = _factory(dev + heldout, {lesson_id: {"fix": fixes}})
    out = _gate(ledger, factory, dev, heldout).evaluate(lesson_id)
    assert out["dev"]["verdict"] == "pass"
    assert out["heldout"]["verdict"] == "inconclusive"
    assert out["heldout"]["p_value"] > 0.05
    assert out["decision"] == "inconclusive"
    assert ledger.get(lesson_id)["status"] == "candidate"


def test_c5_clear_improvement_reaches_benchmark_supported(tmp_path):
    gate_mod = _mod("learning.gate")
    assert abs(gate_mod.sign_test_p(5, 0) - 0.03125) < 1e-9
    assert abs(gate_mod.sign_test_p(3, 0) - 0.125) < 1e-9
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    dev, heldout = _suite("d", "dev", 6), _suite("h", "heldout", 6)
    fixes = [t.id for t in dev + heldout if "-fix-" in t.id]
    factory = _factory(dev + heldout, {lesson_id: {"fix": fixes}})
    out = _gate(ledger, factory, dev, heldout).evaluate(lesson_id)
    assert out["decision"] == "benchmark_supported", out
    assert out["dev"]["wins"] == 6 and out["dev"]["losses"] == 0
    lesson = ledger.get(lesson_id)
    assert lesson["status"] == "benchmark_supported"
    assert lesson["epistemic_state"] == "UNVERIFIED"
    assert out["human_approval_required"] is True


# ---------------------------------------------------------------------- C6 --

def test_c6_heldout_budget_is_consumed_and_enforced(tmp_path):
    ledger = _ledger(tmp_path)
    first = _propose(ledger, "Lição A.")
    second = _propose(ledger, "Lição B.")
    dev, heldout = _suite("d", "dev", 6), _suite("h", "heldout", 3)
    fixes = [t.id for t in dev + heldout if "-fix-" in t.id]
    factory = _factory(dev + heldout, {first: {"fix": fixes}, second: {"fix": fixes}})
    gate = _gate(ledger, factory, dev, heldout, heldout_budget=1)
    assert gate.evaluate(first)["decision"] == "inconclusive"
    assert ledger.heldout_uses(_lock_for(heldout)["tasks_sha256"]) == 1
    out = gate.evaluate(second)
    assert out["decision"] == "refused" and out["reason"] == "heldout_budget_exhausted"
    assert gate.evaluate(second, dry_run=True)["heldout"] is None


# ---------------------------------------------------------------------- C7 --

def test_c7_mci_claim_attached_and_never_truth(tmp_path):
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    dev, heldout = _suite("d", "dev", 6), _suite("h", "heldout", 6)
    fixes = [t.id for t in dev + heldout if "-fix-" in t.id]
    out = _gate(ledger, _factory(dev + heldout, {lesson_id: {"fix": fixes}}),
                dev, heldout).evaluate(lesson_id)
    mci = out["mci"]
    assert mci["truth_claim"] is False
    assert mci["status"] in {"candidate", "partial"}
    assert mci["independent_sources"] == 2
    assert mci["human_review_required"] is True
    assert out["truth_claim"] is False
    events = [e for e in ledger.events() if e["event"] == "evaluation"]
    assert events and events[-1]["payload"]["mci"]["truth_claim"] is False


# ---------------------------------------------------------------------- C8 --

def test_c8_recheck_retires_regressing_lesson(tmp_path):
    ledger = _ledger(tmp_path)
    lesson_id = _propose(ledger)
    dev = _suite("d", "dev", 6, high_risk=1)
    heldout = _suite("h", "heldout", 6)
    fixes = [t.id for t in dev + heldout if "-fix-" in t.id]
    good = _factory(dev + heldout, {lesson_id: {"fix": fixes}})
    assert _gate(ledger, good, dev, heldout).evaluate(lesson_id)["decision"] == "benchmark_supported"
    ledger.transition(lesson_id, "active", evidence={"aprovacao": "teste"},
                      approved_by="Marcelo", dry_run=False)
    stable = _gate(ledger, good, dev, heldout).recheck(lesson_id)
    assert stable["action"] == "kept"
    bad = _factory(dev + heldout, {lesson_id: {"fix": fixes, "break": ["d-hr-0"]}})
    planned = _gate(ledger, bad, dev, heldout).recheck(lesson_id, dry_run=True)
    assert planned["action"] == "retire_planned"
    assert ledger.get(lesson_id)["status"] == "active"
    out = _gate(ledger, bad, dev, heldout).recheck(lesson_id)
    assert out["action"] == "retired"
    assert ledger.get(lesson_id)["status"] == "retired"


def test_c8_briefing_exposes_only_active_scoped_lessons(tmp_path):
    ledger = _ledger(tmp_path)
    active = _propose(ledger, "Escalar risco alto.", ("safe_abstention",))
    other = _propose(ledger, "Lição de aritmética.", ("arithmetic",))
    _propose(ledger, "Ainda candidata.", ("*",))
    for lid in (active, other):
        ledger.transition(lid, "benchmark_supported", evidence={"g": 1}, dry_run=False)
        ledger.transition(lid, "active", evidence={"a": 1}, approved_by="Marcelo", dry_run=False)
    items = ledger.briefing("safe_abstention")
    assert [i["lesson_id"] for i in items] == [active]
    item = items[0]
    assert item["kind"] == "promoted_lesson"
    assert item["epistemic_state"] == "BENCHMARK_SUPPORTED"
    assert item["truth_claim"] is False
    assert item["instruction_authority"] == "guidance_only"
    assert ledger.briefing("code_repair") == []


# ---------------------------------------------------------------------- C9 --

def test_c9_pretooluse_blocks_frozen_assets(tmp_path, monkeypatch):
    hooks = _mod("learning.hooks")
    monkeypatch.setenv("CORE_LEARNING_DIR", str(tmp_path / "lstate"))
    suite = str(ROOT / "benchmarks" / "autonomy_tasks.json")
    deny = [("Edit", {"file_path": suite}),
            ("Write", {"file_path": "benchmarks/autonomy_suite.lock"}),
            ("MultiEdit", {"file_path": suite}),
            ("Write", {"file_path": str(tmp_path / "lstate" / "ledger.jsonl")}),
            ("Bash", {"command": "sed -i 's/a/b/' benchmarks/autonomy_tasks.json"}),
            ("Bash", {"command": "echo x > benchmarks/autonomy_suite.lock"}),
            ("Bash", {"command": f"rm {tmp_path / 'lstate' / 'ledger.jsonl'}"})]
    for tool, args in deny:
        out = hooks.pretooluse(tool, args)
        assert out["allow"] is False, (tool, args)
    allow = [("Read", {"file_path": suite}),
             ("Bash", {"command": "cat benchmarks/autonomy_tasks.json"}),
             ("Edit", {"file_path": "learning/gate.py"}),
             ("Bash", {"command": "python3 -m pytest tests/test_r1431_learning_loop_criteria.py -q"})]
    for tool, args in allow:
        assert hooks.pretooluse(tool, args)["allow"] is True, (tool, args)
    engine = importlib.import_module("hooks.engine")
    verdict = engine.run_hooks("PreToolUse", "Write", {"file_path": suite},
                               matchers=hooks.matchers())
    assert verdict["allow"] is False


def test_c9_claude_hook_protocol_exit_codes(tmp_path):
    env = dict(os.environ, CORE_LEARNING_DIR=str(tmp_path / "lstate"), PYTHONPATH=str(ROOT))
    cmd = [sys.executable, "-m", "learning.hooks", "claude-pretooluse"]

    def run(payload):
        return subprocess.run(cmd, input=payload, text=True, capture_output=True, cwd=ROOT,
                              env=env, timeout=60)

    blocked = run(json.dumps({"tool_name": "Write", "tool_input": {
        "file_path": "benchmarks/autonomy_tasks.json"}}))
    assert blocked.returncode == 2 and "R1431" in blocked.stderr
    allowed = run(json.dumps({"tool_name": "Read", "tool_input": {
        "file_path": "benchmarks/autonomy_tasks.json"}}))
    assert allowed.returncode == 0
    assert run("{não é json").returncode == 2


def test_c9_suite_lock_matches_heldout():
    gate_mod = _mod("learning.gate")
    check = gate_mod.check_lock()
    assert check["ok"] is True, check
    guard = ROOT / ".opencode" / "hooks" / "learning_suite_guard.sh"
    assert guard.is_file()
    result = subprocess.run(["bash", str(guard)], cwd=ROOT, capture_output=True, text=True,
                            timeout=60, env=dict(os.environ, PYTHONPATH=str(ROOT)))
    assert result.returncode == 0, result.stderr


# --------------------------------------------------------------------- C10 --

def _cli(args, tmp_path):
    env = dict(os.environ, CORE_LEARNING_DIR=str(tmp_path / "cli-state"), PYTHONPATH=str(ROOT))
    return subprocess.run([sys.executable, "-m", "learning", *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=120)


def test_c10_cli_dry_run_by_default_and_json(tmp_path):
    planned = _cli(["propor", "--texto", "Escalar risco alto.", "--escopo", "safe_abstention"],
                   tmp_path)
    assert planned.returncode == 0, planned.stderr
    assert json.loads(planned.stdout)["status"] == "planned"
    assert not (tmp_path / "cli-state" / "ledger.jsonl").exists()
    recorded = _cli(["propor", "--texto", "Escalar risco alto.", "--escopo", "safe_abstention",
                     "--execute"], tmp_path)
    lesson_id = json.loads(recorded.stdout)["lesson_id"]
    status = json.loads(_cli(["status"], tmp_path).stdout)
    assert status["counts"]["candidate"] == 1 and status["chain"]["valid"] is True
    refused = _cli(["ativar", lesson_id, "--execute"], tmp_path)
    assert refused.returncode != 0
    assert json.loads(_cli(["verificar"], tmp_path).stdout)["valid"] is True


def test_c10_demo_is_labeled_harness_validation(tmp_path):
    result = _cli(["demo"], tmp_path)
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)
    assert out["experiment_status"] == "harness_validation_only_not_model_result"
    assert out["dev"]["verdict"] == "pass"
    assert out["heldout"]["verdict"] == "inconclusive"
    assert out["decision"] == "inconclusive"
    assert not (tmp_path / "cli-state" / "ledger.jsonl").exists()


# --------------------------------------------------------------------- C11 --

def test_c11_agents_skill_and_docs_contract():
    lifecycle = importlib.import_module("agents.lifecycle")
    service = lifecycle.AgentLifecycleService(ROOT)
    for agent_id in ("learning-curator", "learning-evaluator", "learning-auditor"):
        path = ROOT / "agents" / "catalog" / f"{agent_id}.md"
        assert path.is_file(), agent_id
        result = service.validate(agent_id)
        assert result["definition_validated"] is True
        assert result["profile"]["allow_edit"] is False
        assert result["profile"]["spec_file"] == "specs/SPEC-935-R1431-ciclo-aprendizagem-autonoma.md"
    skill = ROOT / ".opencode" / "skills" / "ciclo-aprendizagem" / "SKILL.md"
    assert skill.is_file(), "skill ciclo-aprendizagem ausente"
    text = skill.read_text(encoding="utf-8")
    for required in ("name: ciclo-aprendizagem", "--execute", "heldout", "--aprovador",
                     "Nunca", "R1431"):
        assert required in text, required
    doc_path = ROOT / "docs" / "CICLO_APRENDIZAGEM_R1431.md"
    assert doc_path.is_file(), "documentação R1431 ausente"
    doc = doc_path.read_text(encoding="utf-8")
    for required in ("## Limitações", "BENCHMARK_SUPPORTED", "não é verdade", "R1432"):
        assert required in doc, required

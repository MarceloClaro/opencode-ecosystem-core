"""Testes da auditoria metacognitiva de roteamento SPEC-935-R1276."""

from __future__ import annotations

import importlib
from types import SimpleNamespace
from typing import Any

import pytest

from mci.blackboard import AgentCard, Blackboard, BlackboardTask, blackboard
from mci.metabus import MetaBus, metabus
from transformer.attention import AttentionRouter


@pytest.fixture(autouse=True)
def _isolate_core_state(monkeypatch: pytest.MonkeyPatch, tmp_path):
    metabus_module = importlib.import_module("mci.metabus")
    snapshot = {
        "subscribers": metabus.subscribers,
        "episodic": metabus.memory.episodic,
        "semantic": metabus.memory.semantic,
        "confidence_ledger": metabus.memory.confidence_ledger,
        "registry": blackboard.registry,
        "tasks": blackboard.tasks,
        "metabus_instance": MetaBus._instance,
        "blackboard_instance": Blackboard._instance,
    }
    metabus.subscribers = {}
    metabus.memory.episodic = []
    metabus.memory.semantic = {}
    metabus.memory.confidence_ledger = {}
    blackboard.registry = {}
    blackboard.tasks = {}
    MetaBus._instance = metabus
    Blackboard._instance = blackboard
    monkeypatch.setattr(metabus_module, "EVENTS_FILE", str(tmp_path / "events.jsonl"))
    try:
        yield
    finally:
        metabus.subscribers = snapshot["subscribers"]
        metabus.memory.episodic = snapshot["episodic"]
        metabus.memory.semantic = snapshot["semantic"]
        metabus.memory.confidence_ledger = snapshot["confidence_ledger"]
        blackboard.registry = snapshot["registry"]
        blackboard.tasks = snapshot["tasks"]
        MetaBus._instance = snapshot["metabus_instance"]
        Blackboard._instance = snapshot["blackboard_instance"]


def _card(agent_id: str, *, description: str = "agente geral de teste") -> dict[str, Any]:
    return {
        "agent_id": agent_id,
        "name": "agente igual",
        "description": description,
        "capabilities": ["python"],
        "confidence_score": 0.5,
        "status": "available",
    }


def _register(agent_id: str) -> None:
    metabus.memory.confidence_ledger[agent_id] = 0.5
    card = AgentCard(
        agent_id=agent_id,
        name="agente igual",
        description="agente geral de teste",
        capabilities=["python"],
        schema={},
    )
    card.status = "available"
    blackboard.registry[agent_id] = card


class _AllowedTrust:
    def execute(self, action_id: str):
        return SimpleNamespace(allowed=True, reason="permitido no teste")


class _NoopEconomy:
    def __init__(self):
        self.commits: list[tuple[Any, ...]] = []

    def post_task(self, *args, **kwargs):
        return None

    def commit(self, *args, **kwargs):
        self.commits.append((args, kwargs))


class _LowConfidenceReduction:
    def route(self, _description: str) -> dict[str, Any]:
        return {"agent": "", "confidence": 0.0, "method": "test_fallback"}


def _bare_orchestrator(router=None):
    from marceloclaro.orchestrator import MarceloClaroOrchestrator

    orchestrator = object.__new__(MarceloClaroOrchestrator)
    orchestrator.id = "marceloclaro"
    orchestrator.pending_cfps = {}
    orchestrator.trust = _AllowedTrust()
    orchestrator.attention_router = router or AttentionRouter()
    orchestrator.economy = _NoopEconomy()
    orchestrator.task_stakes = {}
    orchestrator._task_counter = 0
    orchestrator.reduction_layer = _LowConfidenceReduction()
    orchestrator.reduction_threshold = 0.85
    orchestrator._llm_calls_saved = 0
    return orchestrator


def _install_task(task_id: str, agent_ids: list[str]) -> BlackboardTask:
    task = BlackboardTask(task_id, "implementar solução em python", ["python"], {})
    task.eligible_agents = list(agent_ids)
    blackboard.tasks[task_id] = task
    for agent_id in agent_ids:
        _register(agent_id)
    return task


def _capture_publications(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []

    def publish(topic: str, payload: dict[str, Any], source_agent: str = "system"):
        events.append({"topic": topic, "payload": payload, "source": source_agent})
        return len(events)

    monkeypatch.setattr(metabus, "publish", publish)
    return events


def test_explain_reports_counterfactual_instability_without_claiming_calibration():
    router = AttentionRouter()
    router._semantic_matcher = False
    cards = [_card("agent-a"), _card("agent-b")]

    before = router.route("implementar solução em python", ["python"], cards)
    explanation = router.explain("implementar solução em python", ["python"], cards)
    assert "metacognitive_audit" in explanation
    audit = explanation["metacognitive_audit"]

    assert explanation["ranking"] == before
    assert audit["status"] == "review_recommended"
    assert audit["human_review_recommended"] is True
    assert audit["utility_margin"] == pytest.approx(0.0)
    assert set(audit["leave_one_head_out"]) == {"semantic", "capability", "confidence", "load"}
    assert audit["confidence_calibrated"] is False
    assert audit["confidence_promoted"] is False


def test_single_candidate_is_not_held_for_routing_ambiguity():
    router = AttentionRouter()
    router._semantic_matcher = False

    explanation = router.explain(
        "implementar solução em python", ["python"], [_card("only-agent")]
    )

    assert "metacognitive_audit" in explanation
    audit = explanation["metacognitive_audit"]
    assert audit["status"] == "single_candidate"
    assert audit["human_review_recommended"] is False
    assert audit["utility_margin"] is None


def test_ambiguous_attention_route_abstains_before_volunteer_or_stake(monkeypatch):
    task = _install_task("r1276-ambiguous", ["agent-a", "agent-b"])
    events = _capture_publications(monkeypatch)
    orchestrator = _bare_orchestrator()

    orchestrator._on_cfp({"payload": {
        "task_id": task.task_id,
        "description": task.description,
        "eligible_agents": list(task.eligible_agents),
    }})

    supervision = [event for event in events if event["topic"] == "task.supervision_required"]
    assert task.status == "awaiting_supervision"
    assert task.supervision_required is True
    assert len(supervision) == 1
    assert supervision[0]["source"] == "marceloclaro"
    assert supervision[0]["payload"]["automatic_assignment"] is False
    assert supervision[0]["payload"]["reason"] == "attention_routing_ambiguous_or_fragile"
    assert not [event for event in events if event["topic"] == "task.volunteer"]
    assert orchestrator.economy.commits == []


def test_legacy_router_without_audit_contract_keeps_existing_route(monkeypatch):
    class LegacyRouter:
        def route(self, _description, _required, _cards, positional_index=0):
            return [("agent-a", 0.9), ("agent-b", 0.1)]

    task = _install_task("r1276-legacy", ["agent-a", "agent-b"])
    events = _capture_publications(monkeypatch)
    orchestrator = _bare_orchestrator(LegacyRouter())

    orchestrator._on_cfp({"payload": {
        "task_id": task.task_id,
        "description": task.description,
        "eligible_agents": list(task.eligible_agents),
    }})

    assert task.status == "open"
    assert {event["payload"]["agent_id"] for event in events if event["topic"] == "task.volunteer"} == {"agent-a"}
    assert not [event for event in events if event["topic"] == "task.supervision_required"]


def test_single_candidate_passes_through_supervision_gate(monkeypatch):
    task = _install_task("r1276-single", ["only-agent"])
    events = _capture_publications(monkeypatch)
    orchestrator = _bare_orchestrator()

    orchestrator._on_cfp({"payload": {
        "task_id": task.task_id,
        "description": task.description,
        "eligible_agents": list(task.eligible_agents),
    }})

    assert task.status == "open"
    assert {event["payload"]["agent_id"] for event in events if event["topic"] == "task.volunteer"} == {"only-agent"}
    assert not [event for event in events if event["topic"] == "task.supervision_required"]


def test_broken_audit_adapter_falls_back_to_legacy_route(monkeypatch):
    class BrokenAuditRouter:
        def explain(self, *_args, **_kwargs):
            raise RuntimeError("auditoria indisponível")

        def route(self, _description, _required, _cards, positional_index=0):
            return [("agent-a", 0.9), ("agent-b", 0.1)]

    task = _install_task("r1276-broken-audit", ["agent-a", "agent-b"])
    events = _capture_publications(monkeypatch)
    orchestrator = _bare_orchestrator(BrokenAuditRouter())

    orchestrator._on_cfp({"payload": {
        "task_id": task.task_id,
        "description": task.description,
        "eligible_agents": list(task.eligible_agents),
    }})

    assert {event["payload"]["agent_id"] for event in events if event["topic"] == "task.volunteer"} == {"agent-a"}
    assert not [event for event in events if event["topic"] == "task.supervision_required"]


def test_inconsistent_audit_adapter_falls_back_to_legacy_route(monkeypatch):
    class InconsistentAuditRouter:
        def __init__(self):
            self.route_calls = 0

        def explain(self, _description, _required, _cards):
            return {
                "ranking": [("agent-a", 0.5), ("agent-b", 0.5)],
                "metacognitive_audit": {
                    "schema_version": "r1276.v1",
                    "status": "stable_candidate",
                    "primary_agent_id": "agent-b",  # diverge do topo do ranking
                    "runner_up_agent_id": "agent-a",
                    "utility_margin": 0.05,
                    "margin_threshold": 0.025,
                    "leave_one_head_out": {},
                    "winner_changed_under_ablation": False,
                    "reasons": [],
                    "human_review_recommended": False,
                    "confidence_calibrated": False,
                    "confidence_promoted": False,
                    "verification": "local_attention_heuristic",
                },
            }

        def route(self, _description, _required, _cards, positional_index=0):
            self.route_calls += 1
            return [("agent-a", 0.9), ("agent-b", 0.1)]

    router = InconsistentAuditRouter()
    task = _install_task("r1276-inconsistent-audit", ["agent-a", "agent-b"])
    events = _capture_publications(monkeypatch)
    orchestrator = _bare_orchestrator(router)

    orchestrator._on_cfp({"payload": {
        "task_id": task.task_id,
        "description": task.description,
        "eligible_agents": list(task.eligible_agents),
    }})

    assert router.route_calls == 1
    assert {event["payload"]["agent_id"] for event in events if event["topic"] == "task.volunteer"} == {"agent-a"}
    assert not [event for event in events if event["topic"] == "task.supervision_required"]

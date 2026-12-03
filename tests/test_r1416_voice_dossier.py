"""RED R1416: dossiê estruturado do Core, propagação e fechamento falado."""
import importlib
import json

import pytest

from integrations import voice_session_link as link
from integrations.opencode_core_narrator import CoreVoiceNarrator


class Clock:
    def __call__(self):
        return 0.0


def test_dossier_payload_is_structured_and_bounded():
    payload = link.build_dossier_payload(
        "t-1", "coder-agent", True,
        {"verified": True, "passed_count": 6, "total_count": 6, "status": "verified"},
        "sess-1",
    )
    assert payload == {
        "task_id": "t-1", "agent_id": "coder-agent", "status": "completed",
        "sdd": {"verified": True, "passed_count": 6, "total_count": 6},
        "origin_session": "sess-1",
    }
    assert "result" not in payload and "description" not in payload
    # Contagens inconsistentes são omitidas; verified booleano permanece.
    partial = link.build_dossier_payload("t-2", "coder", False, {"verified": False, "passed_count": 9, "total_count": 3})
    assert partial["sdd"] == {"verified": False}
    assert "origin_session" not in partial
    # task_id inválido não vira evento.
    assert link.build_dossier_payload("bad task!", "coder", True, None) is None


@pytest.fixture
def primary(tmp_path, monkeypatch):
    memory_module = importlib.import_module("mci.metabus")
    module = importlib.import_module("marceloclaro.orchestrator")
    from mci.blackboard import blackboard
    from mci.reflexion import reflexion_engine

    monkeypatch.setattr(memory_module, "MEMORY_FILE", str(tmp_path / "memory.json"))
    monkeypatch.setattr(memory_module, "EVENTS_FILE", str(tmp_path / "events.jsonl"))
    monkeypatch.setattr(memory_module, "DATABASE_FILE", str(tmp_path / "metabus.sqlite3"))
    memory = memory_module.MetacognitiveMemory()
    bus = memory_module.metabus
    monkeypatch.setattr(bus, "memory", memory)
    monkeypatch.setattr(bus, "subscribers", {})
    monkeypatch.setattr(blackboard, "registry", {})
    monkeypatch.setattr(blackboard, "tasks", {})
    bus.subscribe("agent.register", blackboard._handle_registration)
    bus.subscribe("task.post", blackboard._handle_task_post)
    bus.subscribe("task.volunteer", blackboard._handle_volunteer)
    bus.subscribe("task.complete", blackboard._handle_completion)
    bus.subscribe("metacognition.reflect_request", reflexion_engine._handle_reflection)
    result = module.MarceloClaroOrchestrator(auto_load_agents=False, strict_sdd=False)
    bus.publish("agent.register", {"agent_id": "r1416-reviewer", "name": "Revisor",
                                   "description": "Revisar dossiê", "capabilities": ["r1416_review"], "schema": {}})
    return result, bus, blackboard


def test_report_completion_publishes_dossier(primary, monkeypatch):
    orchestrator, bus, board = primary
    published = []
    original = bus.publish

    def capture(topic, payload, source_agent=None):
        published.append((topic, payload, source_agent))
        return original(topic, payload, source_agent=source_agent)

    monkeypatch.setattr(bus, "publish", capture)
    monkeypatch.setattr(orchestrator, "_active_voice_session", lambda: "sess-1")
    task = orchestrator.delegate("Revisar dossiê R1416", ["r1416_review"])
    assigned = board.tasks[task].assigned_to
    orchestrator.report_completion(task, assigned, {"output": "SECRET-ABC"}, True)
    dossiers = [(p, s) for t, p, s in published if t == "task.dossier"]
    assert len(dossiers) == 1
    payload, source = dossiers[0]
    assert payload["task_id"] == task and payload["agent_id"] == assigned
    assert payload["status"] == "completed"
    assert payload["origin_session"] == "sess-1"
    assert payload["sdd"] == {"verified": False}
    assert "SECRET-ABC" not in json.dumps(payload)
    assert source == assigned


def test_narrator_guide_for_dossier(tmp_path):
    core = CoreVoiceNarrator(str(tmp_path / "v.jsonl"), didactic=True, min_interval_s=0, clock=Clock())
    core.handle_event({"topic": "task.dossier", "payload": {
        "task_id": "t-1", "agent_id": "coder", "status": "completed",
        "sdd": {"verified": True, "passed_count": 6, "total_count": 6},
        "origin_session": "sess-1"}})
    core.handle_event({"topic": "task.dossier", "payload": {
        "task_id": "t-2", "agent_id": "coder", "status": "failed",
        "sdd": {"verified": False, "passed_count": 9, "total_count": 3}}})
    records = [json.loads(line) for line in (tmp_path / "v.jsonl").read_text().splitlines()]
    guides = [r["guide"] for r in records if r.get("guide_only")]
    assert guides[0]["stage"] == "dossier"
    assert guides[0]["sdd_verified"] is True
    assert guides[0]["sdd_passed"] == 6 and guides[0]["sdd_total"] == 6
    assert guides[1]["sdd_verified"] is False
    assert "sdd_passed" not in guides[1] and "sdd_total" not in guides[1]

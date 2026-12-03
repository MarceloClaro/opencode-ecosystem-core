"""RED R1420: dossiê ampliado com spec e artefatos."""
import importlib
import json

import pytest

from integrations import voice_session_link as link
from integrations.opencode_core_narrator import CoreVoiceNarrator


class Clock:
    def __call__(self):
        return 0.0


def test_payload_spec_and_safe_artifacts():
    payload = link.build_dossier_payload(
        "t-1", "coder-agent", True,
        {"verified": True, "passed_count": 6, "total_count": 6},
        "sess-1",
        spec_id="SPEC-935-R1420",
        artifacts=[
            {"name": "dossie.wav"},
            {"path": "/tmp/x/relatorio.md"},
            {"name": "bad name!"},
            {"name": "c.md"},
            {"name": "d.txt"},
        ],
    )
    assert payload["spec_id"] == "SPEC-935-R1420"
    assert payload["artifacts"] == {"count": 5, "names": ["dossie.wav", "relatorio.md", "c.md"]}
    assert "dossier" not in json.dumps(payload)  # nenhum texto de resultado
    # Spec insegura é omitida; lista vazia não vira contagem.
    bare = link.build_dossier_payload("t-2", "coder", True, None, spec_id="bad spec!", artifacts=[])
    assert "spec_id" not in bare and "artifacts" not in bare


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
    bus.publish("agent.register", {"agent_id": "r1420-reviewer", "name": "Revisor",
                                   "description": "Revisar dossiê", "capabilities": ["r1420_review"], "schema": {}})
    return result, bus, blackboard, module


def test_report_completion_includes_spec_and_artifacts(primary, monkeypatch):
    orchestrator, bus, board, module = primary
    published = []
    original = bus.publish

    def capture(topic, payload, source_agent=None):
        published.append((topic, payload))
        return original(topic, payload, source_agent=source_agent)

    monkeypatch.setattr(bus, "publish", capture)
    monkeypatch.setattr(orchestrator, "_active_voice_session", lambda: "sess-2")
    monkeypatch.setattr(module.spec_verifier, "verify", lambda *a, **k: {
        "verified": True, "passed_count": 6, "total_count": 6, "status": "verified",
    })
    task = orchestrator.delegate("Revisar dossiê R1420", ["r1420_review"])
    orchestrator.task_specs[task] = "SPEC-935-R1420"
    assigned = board.tasks[task].assigned_to
    orchestrator.report_completion(task, assigned, {
        "output": "SECRET-ABC",
        "artifacts": [{"name": "dossie.wav"}, {"path": "/tmp/x/relatorio.md"}],
    }, True)
    payload = next(p for t, p in published if t == "task.dossier")
    assert payload["spec_id"] == "SPEC-935-R1420"
    assert payload["artifacts"] == {"count": 2, "names": ["dossie.wav", "relatorio.md"]}
    assert "SECRET-ABC" not in json.dumps(payload)


def test_narrator_propagates_spec_and_artifacts(tmp_path):
    core = CoreVoiceNarrator(str(tmp_path / "v.jsonl"), didactic=True, min_interval_s=0, clock=Clock())
    core.handle_event({"topic": "task.dossier", "payload": {
        "task_id": "t-1", "agent_id": "coder", "status": "completed",
        "sdd": {"verified": True, "passed_count": 6, "total_count": 6},
        "spec_id": "SPEC-935-R1420",
        "artifacts": {"count": 2, "names": ["a.wav", "b.md"]},
    }})
    core.handle_event({"topic": "task.dossier", "payload": {
        "task_id": "t-2", "agent_id": "coder", "status": "failed",
        "artifacts": {"count": 3, "names": ["bad name!", "c.md"]},
        "spec_id": "bad spec!",
    }})
    guides = [json.loads(line)["guide"] for line in (tmp_path / "v.jsonl").read_text().splitlines()
              if json.loads(line).get("guide_only")]
    assert guides[0]["spec_id"] == "SPEC-935-R1420"
    assert guides[0]["artifacts_count"] == 2
    assert guides[0]["artifact_names"] == ["a.wav", "b.md"]
    assert "spec_id" not in guides[1]
    assert guides[1]["artifacts_count"] == 3
    assert guides[1]["artifact_names"] == ["c.md"]

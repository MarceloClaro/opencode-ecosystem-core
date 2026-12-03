"""Contrato RED: fatos seguros do Core e recibo real de memória (R1410)."""
import json
import subprocess
import uuid
from pathlib import Path

from integrations.opencode_core_narrator import CoreVoiceNarrator
from mci.metacognitive_loop import MetacognitiveLoop


class Clock:
    def __call__(self):
        return 0.0


def event(topic, payload):
    return {"topic": topic, "payload": payload, "source": "reflexion_engine" if topic == "metacognition.reflected" else "core"}


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_guide_opt_in_and_isolated_payload(tmp_path):
    path = tmp_path / "voice.jsonl"
    core = CoreVoiceNarrator(str(path), min_interval_s=8, clock=Clock(), didactic=True)
    secret = "SECRET_ABC_100"
    for topic, payload in (
        ("task.post", {"task_id": "t-1", "description": secret}),
        ("task.cfp", {"task_id": "t-1", "description": secret}),
        ("task.assigned", {"task_id": "t-1", "agent_id": "coder-agent", "description": secret}),
        ("task.complete", {"task_id": "t-1", "agent_id": "coder-agent", "status": "completed", "result": secret}),
        ("task.complete", {"task_id": "t-2", "status": "failed", "result": secret}),
        ("task.complete", {"task_id": "../unsafe", "status": "failed", "result": secret}),
    ):
        core.handle_event(event(topic, payload))
    entries = lines(path)
    guide = [item for item in entries if item.get("guide_only")]
    assert [item["guide"]["stage"] for item in guide] == [
        "posted", "selecting", "assigned", "completed", "failed"
    ]
    assert guide[2]["guide"]["agent_id"] == "coder-agent"
    assert all("guide" not in entry or entry["guide"]["task_id"] != "../unsafe" for entry in entries)
    assert secret not in path.read_text()


def test_default_narrator_does_not_emit_guide(tmp_path):
    path = tmp_path / "default.jsonl"
    core = CoreVoiceNarrator(str(path), min_interval_s=0, clock=Clock())
    core.handle_event(event("task.assigned", {"task_id": "t-1", "agent_id": "coder-agent"}))
    assert len(lines(path)) == 1
    assert "guide" not in lines(path)[0]


def test_failed_task_never_uses_success_pool(tmp_path):
    path = tmp_path / "failed.jsonl"
    core = CoreVoiceNarrator(str(path), style="jarvis", min_interval_s=0, clock=Clock())
    core.handle_event(event("task.complete", {"task_id": "t-1", "status": "failed", "agent_id": "coder"}))
    assert "falha" in lines(path)[0]["text"]
    assert "sucesso" not in lines(path)[0]["text"]


class Memory:
    def __init__(self, fails=False):
        self.episodic = []
        self.confidence_ledger = {}
        self.fails = fails

    def record_observation(self, agent, context, observation):
        if self.fails:
            raise OSError("disk failure")
        identity = str(uuid.UUID("f65a0361-33fb-4b46-b75a-5d09417b5bd5"))
        self.episodic.append({"id": identity, "agent_id": agent, "observation": observation})
        return identity


class Bus:
    def __init__(self, fails=False):
        self.memory = Memory(fails)


def test_learning_code_from_persisted_next_action_only():
    cases = [
        (True, None, "revisar_criterios"),
        (False, {"status": "blocked_no_spec", "verified": False}, "corrigir_bloqueio_sdd"),
        (False, {"status": "not_provided", "verified": False}, "corrigir_bloqueio_sdd"),
        (False, None, "investigar_falha"),
    ]
    for success, verification, expected in cases:
        bus = Bus()
        loop = MetacognitiveLoop(bus)
        result = loop.complete(
            task_id="t1", agent_id="coder", context="exemplo", result={"error": "SECRET_ABC_100"},
            success=success, sdd_verification=verification,
        )
        assert result["status"] == "recorded"
        assert result["learning_code"] == expected
        assert bus.memory.episodic[0]["observation"]["learning_code"] == expected
        assert bus.memory.episodic[0]["id"] == result["reflection_id"]
        assert loop.complete(
            task_id="t1", agent_id="coder", context="exemplo", result={"error": "SECRET_ABC_100"},
            success=success, sdd_verification=verification,
        )["reused"] is True


def test_no_learning_when_persistence_fails_or_replay(tmp_path):
    bus = Bus(fails=True)
    try:
        MetacognitiveLoop(bus).complete(
            task_id="t1", agent_id="coder", context="exemplo", result="x", success=True,
        )
    except OSError:
        pass
    else:
        raise AssertionError("A falha do banco não pode virar um recibo de memória.")

    path = tmp_path / "voice.jsonl"
    core = CoreVoiceNarrator(str(path), didactic=True, min_interval_s=0, clock=Clock())
    core.handle_event(event("metacognition.failed", {"task_id": "t1", "status": "degraded"}))
    receipt_id = str(uuid.UUID("f65a0361-33fb-4b46-b75a-5d09417b5bd5"))
    core.handle_event(event("metacognition.reflected", {"task_id": "t1", "status": "recorded", "reflection_id": receipt_id, "learning_code": "revisar_criterios", "reused": True}))
    core.handle_event(event("metacognition.reflected", {"task_id": "t1", "status": "unverified", "reflection_id": receipt_id, "learning_code": "revisar_criterios"}))
    assert not path.exists() or not [r for r in lines(path) if r.get("guide_only") and r["guide"]["stage"] == "memory"]
    core.handle_event(event("metacognition.reflected", {
        "task_id": "t1", "status": "recorded", "reflection_id": receipt_id, "learning_code": "investigar_falha", "reused": False,
        "reflection": "SECRET_ABC_100",
    }))
    guide = [r for r in lines(path) if r.get("guide_only")]
    assert guide[-1]["guide"]["stage"] == "memory"
    assert guide[-1]["guide"]["learning_code"] == "investigar_falha"
    assert guide[-1]["guide"]["receipt_id"] == receipt_id
    assert "SECRET_ABC_100" not in path.read_text()


def test_python_narrator_to_node_watcher_real_jsonl(tmp_path):
    """Fronteira física Python→JSONL→Node; sem falante/player real."""
    path = tmp_path / "voice.jsonl"
    core = CoreVoiceNarrator(str(path), didactic=True, min_interval_s=1000, clock=Clock())
    core.handle_event(event("task.assigned", {"task_id": "t-1", "agent_id": "coder-agent", "description": "SECRET_ABC_100"}))
    core.handle_event(event("task.complete", {"task_id": "t-1", "agent_id": "coder-agent", "status": "failed", "result": "SECRET_ABC_100"}))
    core.handle_event(event("metacognition.reflected", {"task_id": "t-1", "status": "recorded", "reused": False,
                        "reflection_id": str(uuid.UUID("f65a0361-33fb-4b46-b75a-5d09417b5bd5")), "learning_code": "investigar_falha"}))
    root = Path(__file__).resolve().parents[1]
    script = r'''
        import { createCoreProgressWatcher } from "./integrations/opencode_voice_tui/core-progress.js"
        const listener = createCoreProgressWatcher({
          path: process.argv[1], didactic: { enabled: true, taskId: "t-1" },
          exists: () => true, now: () => 0, setTimer: () => ({ unref() {} }),
          enqueue: () => {},
        })
        listener.start(); listener.refresh({ silent: true })
        console.log(JSON.stringify(listener.didacticSummary()))
        listener.stop()
    '''
    result = subprocess.run(["node", "--input-type=module", "-e", script, str(path)],
                            cwd=root, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "stage": "failed", "agent_id": "coder-agent", "learning_code": "investigar_falha", "blocked": False,
        "sdd_verified": None, "sdd_passed": None, "sdd_total": None,
        "spec_id": None, "artifacts_count": None, "artifact_names": [],
    }
    assert "SECRET_ABC_100" not in path.read_text()

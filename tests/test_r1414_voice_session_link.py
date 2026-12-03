"""RED R1414: heartbeat de sessão, carimbo na delegação e propagação segura."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from integrations import voice_session_link as link


def _heartbeat(session_id="sess-1", age_s=0.0, pid=123):
    stamp = datetime.now(timezone.utc) - timedelta(seconds=age_s)
    return {"session_id": session_id, "pid": pid, "updated_at": stamp.isoformat()}


def test_default_path_uses_xdg_state():
    path = link.default_path({"XDG_STATE_HOME": "/tmp/state", "HOME": "/home/x"})
    assert path == Path("/tmp/state") / "opencode-ecosystem-core" / "voice-active-session.json"
    fallback = link.default_path({"HOME": "/home/x"})
    assert fallback == Path("/home/x/.local/state/opencode-ecosystem-core/voice-active-session.json")


def test_write_and_read_fresh_heartbeat(tmp_path):
    path = tmp_path / "voice-active-session.json"
    assert link.write_active_session("sess-1", path=path, pid=7, now=datetime.now(timezone.utc)) is True
    data = json.loads(path.read_text())
    assert data["session_id"] == "sess-1" and data["pid"] == 7
    assert link.read_active_session(path=path, max_age_s=600) == "sess-1"


def test_read_rejects_old_corrupt_or_invalid(tmp_path):
    path = tmp_path / "voice-active-session.json"
    now = datetime.now(timezone.utc)
    path.write_text(json.dumps(_heartbeat(age_s=601)), encoding="utf-8")
    assert link.read_active_session(path=path, max_age_s=600, now=now) is None
    path.write_text(json.dumps(_heartbeat(age_s=1)), encoding="utf-8")
    assert link.read_active_session(path=path, max_age_s=600, now=now) == "sess-1"
    path.write_text("not json", encoding="utf-8")
    assert link.read_active_session(path=path, now=now) is None
    path.write_text(json.dumps({"session_id": "bad session!", "updated_at": now.isoformat()}), encoding="utf-8")
    assert link.read_active_session(path=path, now=now) is None
    assert link.read_active_session(path=tmp_path / "missing.json", now=now) is None


def test_write_rejects_invalid_session_and_fails_silently(tmp_path):
    path = tmp_path / "voice-active-session.json"
    assert link.write_active_session("bad session!", path=path) is False
    assert not path.exists()
    # Caminho impossível: melhor esforço retorna False sem levantar.
    blocker = tmp_path / "file"
    blocker.write_text("x")
    assert link.write_active_session("sess-1", path=blocker / "sub" / "voice.json") is False


def test_orchestrator_stamps_origin_session(monkeypatch):
    from marceloclaro import orchestrator as module

    published = []
    monkeypatch.setattr(module.metabus, "publish", lambda topic, payload, source_agent=None: published.append((topic, payload)) or 1)

    class Loop:
        def __init__(self, bus):
            pass

        def prepare(self, *args, **kwargs):
            return {"records": []}

    monkeypatch.setattr(module, "MetacognitiveLoop", Loop)
    primary = module.MarceloClaroOrchestrator(auto_load_agents=False, strict_sdd=False)
    monkeypatch.setattr(primary, "_active_voice_session", lambda: "sess-1")
    task_id = primary.delegate("Tarefa com sessão", ["r1414_review"])
    task_payload = next(p for t, p in published if t == "task.post")
    assert task_payload["task_id"] == task_id
    assert task_payload["origin_session"] == "sess-1"

    published.clear()
    monkeypatch.setattr(primary, "_active_voice_session", lambda: None)
    primary.delegate("Tarefa sem sessão", ["r1414_review"])
    assert "origin_session" not in next(p for t, p in published if t == "task.post")


def test_narrator_propagates_only_valid_session(tmp_path):
    from integrations.opencode_core_narrator import CoreVoiceNarrator

    class Clock:
        def __call__(self):
            return 0.0

    core = CoreVoiceNarrator(str(tmp_path / "v.jsonl"), didactic=True, min_interval_s=0, clock=Clock())
    core.handle_event({"topic": "task.assigned", "payload": {
        "task_id": "t-1", "agent_id": "coder", "origin_session": "sess-1"}})
    core.handle_event({"topic": "task.assigned", "payload": {
        "task_id": "t-2", "agent_id": "coder", "origin_session": "bad session!"}})
    core.handle_event({"topic": "task.assigned", "payload": {
        "task_id": "t-3", "agent_id": "coder"}})
    records = [json.loads(line) for line in (tmp_path / "v.jsonl").read_text().splitlines()]
    guides = [record["guide"] for record in records if record.get("guide_only")]
    assert len(guides) == 3
    assert guides[0]["session_id"] == "sess-1"
    assert "session_id" not in guides[1]
    assert "session_id" not in guides[2]

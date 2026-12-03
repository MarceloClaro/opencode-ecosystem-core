# -*- coding: utf-8 -*-
"""Testes do narrador vocal do Core (SPEC-935-R1395)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from integrations import opencode_core_narrator as narrator


class FakeClock:
    def __init__(self):
        self.value = 0.0

    def __call__(self):
        return self.value


def _event(topic, payload=None):
    return {
        "event_id": "e-1",
        "timestamp": "2026-11-30T20:00:00+00:00",
        "topic": topic,
        "source": "orchestrator",
        "payload": payload or {},
    }


def _lines(path: Path):
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_topic_mapping_is_deterministic_and_short(tmp_path):
    clock = FakeClock()
    out = tmp_path / "voice-core-progress.jsonl"
    core = narrator.CoreVoiceNarrator(
        str(out), min_interval_s=0.0, clock=clock, style="discreta"
    )
    events = [
        _event("task.post"),
        _event("task.cfp"),
        _event("memory.query"),
        _event("sdd.spec.loaded", {"spec_id": "SPEC-935-R1395"}),
        _event("scientific_pipeline.gate.blocked"),
        _event("metacognition.reflect_request"),
        _event("autonomous.executor_failed", {"task_id": "t-1"}),
        _event("task.complete", {"agent_id": "code-reviewer"}),
    ]
    for event in events:
        core.handle_event(event)

    written = _lines(out)
    assert len(written) == len(events)
    assert [line["seq"] for line in written] == list(range(1, len(events) + 1))
    assert [line["topic"] for line in written] == [event["topic"] for event in events]
    for line in written:
        assert isinstance(line["text"], str) and line["text"].strip()
        assert len(line["text"]) <= 200
        assert line["text"] != ""
        assert "SPEC-935-R1395" not in line["text"]
        assert "t-1" not in line["text"]
    # Determinismo: repetir os mesmos eventos produz os mesmos textos.
    core2 = narrator.CoreVoiceNarrator(
        str(out), min_interval_s=0.0, clock=clock, style="discreta"
    )
    captured = []
    core2._write_line = lambda topic, text: captured.append((topic, text))
    for event in events:
        core2.handle_event(event)
    assert captured == [(line["topic"], line["text"]) for line in written]


def test_cooldown_and_dedupe_bound_writes(tmp_path):
    clock = FakeClock()
    out = tmp_path / "voice-core-progress.jsonl"
    core = narrator.CoreVoiceNarrator(
        str(out), min_interval_s=8.0, clock=clock, style="discreta"
    )

    core.handle_event(_event("memory.query"))
    clock.value = 4.0
    core.handle_event(_event("task.post"))  # dentro do cooldown -> silêncio
    assert len(_lines(out)) == 1

    clock.value = 10.0
    core.handle_event(_event("task.post"))
    assert len(_lines(out)) == 2

    clock.value = 20.0
    core.handle_event(_event("task.post"))  # mesmo texto consecutivo -> dedupe
    assert len(_lines(out)) == 2

    clock.value = 30.0
    core.handle_event(_event("memory.retrieved"))  # texto diferente -> passa
    assert len(_lines(out)) == 3


def test_payload_sanitization_and_unknown_topics_ignored(tmp_path):
    clock = FakeClock()
    out = tmp_path / "voice-core-progress.jsonl"
    core = narrator.CoreVoiceNarrator(
        str(out), min_interval_s=0.0, clock=clock, style="discreta"
    )

    core.handle_event(_event("task.complete", {"agent_id": "code-reviewer"}))
    core.handle_event(_event("task.volunteer", {"agent_id": "agente com espaço!"}))
    core.handle_event(_event("task.assigned", {"agent_id": "x" * 80}))
    core.handle_event(_event("task.complete", {"agent_id": 123}))
    core.handle_event(_event("legal.consulta", {"texto": "segredo"}))
    core.handle_event(_event("unknown.topic"))

    written = _lines(out)
    assert len(written) == 4
    assert "code-reviewer" in written[0]["text"]
    for line in written[1:]:
        assert "agente com espaço" not in line["text"]
        assert "x" * 80 not in line["text"]
    assert all(line["topic"] != "legal.consulta" for line in written)
    assert all(line["topic"] != "unknown.topic" for line in written)


def test_default_on_opt_out_and_test_isolation(tmp_path):
    assert narrator.narration_enabled({}) is True
    assert narrator.narration_enabled({"OPENCODE_VOICE_CORE_NARRATOR": "0"}) is False
    assert narrator.narration_enabled({"PYTEST_CURRENT_TEST": "x"}) is False
    assert narrator.narration_enabled({"PYTEST_CURRENT_TEST": "x", "OPENCODE_VOICE_CORE_NARRATOR": "0"}) is False

    override = tmp_path / "custom.jsonl"
    path = narrator.default_progress_path({"OPENCODE_VOICE_CORE_PROGRESS": str(override)})
    assert path == str(override)

    calls = []
    subscriptions = {}

    class FakeMetaBus:
        def subscribe(self, topic, callback, logical_identity=None):
            subscriptions[topic] = (callback, logical_identity)
            calls.append((topic, logical_identity))
            return lambda: calls.append(("unsub", logical_identity))

    handle = narrator.install_default_narrator(
        FakeMetaBus(), env={"OPENCODE_VOICE_CORE_PROGRESS": str(override)}
    )
    assert handle is not None
    assert subscriptions["*"][1] == "opencode_core_narrator"
    assert handle["narrator"].output_path == str(override)
    handle["unsubscribe"]()
    assert ("unsub", "opencode_core_narrator") in calls

    assert narrator.install_default_narrator(
        FakeMetaBus(), env={"OPENCODE_VOICE_CORE_NARRATOR": "0"}
    ) is None


def test_write_failure_disables_narrator_without_raising(tmp_path):
    clock = FakeClock()
    out = tmp_path / "voice-core-progress.jsonl"
    core = narrator.CoreVoiceNarrator(
        str(out), min_interval_s=0.0, clock=clock, style="discreta"
    )
    core._write_line = lambda topic, text: (_ for _ in ()).throw(OSError("disco cheio"))

    assert core.disabled is False
    core.handle_event(_event("task.post"))  # não deve levantar
    assert core.disabled is True
    core.handle_event(_event("memory.query"))  # silencioso após desativação

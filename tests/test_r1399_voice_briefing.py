# -*- coding: utf-8 -*-
"""Testes do briefing de processo na voz do Core (SPEC-935-R1399)."""
from __future__ import annotations

import json
from pathlib import Path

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


def test_narrator_spec_created_safe_counts(tmp_path):
    clock = FakeClock()
    out = tmp_path / "voice-core-progress.jsonl"

    # JARVIS: rotação determinística com contagem validada.
    jarvis = narrator.CoreVoiceNarrator(str(out), min_interval_s=0.0, clock=clock)
    events = [
        _event("sdd.spec.created", {"spec_id": "SPEC-X", "title": "Título Secreto", "criteria_count": 6}),
        _event("sdd.spec.created", {"criteria_count": 8}),
        _event("sdd.spec.created", {"criteria_count": "seis"}),  # inválido -> neutra
    ]
    for event in events:
        jarvis.handle_event(event)

    written = _lines(out)
    assert len(written) == 3
    assert "6" in written[0]["text"]
    assert "8" in written[1]["text"]
    assert written[0]["text"] != written[1]["text"]  # rotação
    assert written[2]["text"] == "Uma nova especificação formal foi criada."
    for line in written:
        assert line["style"] == "jarvis"
        assert "SPEC-X" not in line["text"]
        assert "Título Secreto" not in line["text"]
        assert len(line["text"]) <= 200

    # Determinismo: narrador novo com a mesma sequência reproduz tudo.
    jarvis2 = narrator.CoreVoiceNarrator(str(out), min_interval_s=0.0, clock=clock)
    captured = []
    jarvis2._write_line = lambda topic, text: captured.append((topic, text))
    for event in events:
        jarvis2.handle_event(event)
    assert captured == [(line["topic"], line["text"]) for line in written]

    # Discreta: texto canônico com contagem validada; inválido cai na neutra.
    out2 = tmp_path / "voice-core-progress-discreta.jsonl"
    discreet = narrator.CoreVoiceNarrator(
        str(out2), min_interval_s=0.0, clock=clock, style="discreta"
    )
    discreet.handle_event(_event("sdd.spec.created", {"criteria_count": 6}))
    discreet.handle_event(_event("sdd.spec.created", {"criteria_count": None}))
    discreet_lines = _lines(out2)
    assert discreet_lines[0]["text"] == "Uma nova especificação formal foi criada com 6 critérios."
    assert discreet_lines[1]["text"] == "Uma nova especificação formal foi criada."
    assert all(line["style"] == "discreta" for line in discreet_lines)


def test_narrator_spec_verified_counts_and_ok_flag(tmp_path):
    clock = FakeClock()
    out = tmp_path / "voice-core-progress.jsonl"

    jarvis = narrator.CoreVoiceNarrator(str(out), min_interval_s=0.0, clock=clock)
    jarvis.handle_event(_event("sdd.spec.verified", {
        "spec_id": "SPEC-X", "verified": True, "passed_count": 8, "total_count": 8,
    }))
    jarvis.handle_event(_event("sdd.spec.verified", {
        "verified": False, "passed_count": 3, "total_count": 8,
    }))
    jarvis.handle_event(_event("sdd.spec.verified", {
        "verified": True, "passed_count": "oito", "total_count": 8,
    }))

    written = _lines(out)
    assert len(written) == 3
    assert written[0]["ok"] is True
    assert written[1]["ok"] is False
    assert "8" in written[0]["text"] and "aprovou" in written[0]["text"]
    assert "3" in written[1]["text"] and "8" in written[1]["text"]
    assert any(
        marker in written[1]["text"] for marker in ("reprovou", "não passou", "falhou")
    )
    assert written[2]["text"] == "A verificação da especificação foi concluída."
    assert "ok" not in written[2]
    assert all("SPEC-X" not in line["text"] for line in written)
    assert all(len(line["text"]) <= 200 for line in written)

    # Discreta: textos canônicos com contagens.
    out2 = tmp_path / "voice-core-progress-discreta.jsonl"
    discreet = narrator.CoreVoiceNarrator(
        str(out2), min_interval_s=0.0, clock=clock, style="discreta"
    )
    discreet.handle_event(_event("sdd.spec.verified", {
        "verified": True, "passed_count": 8, "total_count": 8,
    }))
    discreet.handle_event(_event("sdd.spec.verified", {
        "verified": False, "passed_count": 3, "total_count": 8,
    }))
    discreet.handle_event(_event("sdd.spec.verified", {
        "passed_count": 8, "total_count": 8,  # verified ausente -> neutra
    }))
    discreet_lines = _lines(out2)
    assert discreet_lines[0]["text"] == "O SpecVerifier aprovou 8 de 8 critérios."
    assert discreet_lines[1]["text"] == "O SpecVerifier reprovou a entrega: 3 de 8 critérios."
    assert discreet_lines[2]["text"] == "A verificação da especificação foi concluída."


def test_narrator_critical_flag_on_lines(tmp_path):
    clock = FakeClock()
    out = tmp_path / "voice-core-progress.jsonl"
    core = narrator.CoreVoiceNarrator(
        str(out), min_interval_s=0.0, critical_min_interval_s=0.0, clock=clock
    )

    core.handle_event(_event("task.post"))
    clock.value = 0.1
    core.handle_event(_event("autonomous.executor_failed"))
    clock.value = 0.2
    core.handle_event(_event("scientific_pipeline.gate.blocked"))

    written = _lines(out)
    assert "critical" not in written[0]
    assert written[1]["critical"] is True
    assert written[2]["critical"] is True

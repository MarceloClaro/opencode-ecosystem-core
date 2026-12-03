# -*- coding: utf-8 -*-
"""Testes do estilo JARVIS na voz do Core (SPEC-935-R1397)."""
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


def test_narrator_jarvis_variation_and_discreta_compat(tmp_path):
    clock = FakeClock()
    out = tmp_path / "voice-core-progress.jsonl"

    # JARVIS (padrão): rotação determinística de frases por tópico.
    jarvis = narrator.CoreVoiceNarrator(str(out), min_interval_s=0.0, clock=clock)
    events = [
        _event("task.post"),
        _event("task.post"),
        _event("task.post"),
        _event("task.complete", {"agent_id": "code-reviewer"}),
        _event("memory.query"),
    ]
    for event in events:
        jarvis.handle_event(event)

    written = _lines(out)
    assert len(written) == len(events)
    assert [line["topic"] for line in written] == [event["topic"] for event in events]
    # Variação: as três ocorrências de task.post produzem frases diferentes,
    # todas com o estilo declarado na linha.
    post_texts = [line["text"] for line in written if line["topic"] == "task.post"]
    assert len(post_texts) == 3
    assert len(set(post_texts)) == 3
    for line in written:
        assert line["style"] == "jarvis"
        assert len(line["text"]) <= 200
    # Nome seguro continua anexado no JARVIS.
    assert "code-reviewer" in written[3]["text"]

    # Determinismo: um narrador novo com a mesma sequência reproduz tudo.
    jarvis2 = narrator.CoreVoiceNarrator(str(out), min_interval_s=0.0, clock=clock)
    captured = []
    jarvis2._write_line = lambda topic, text: captured.append((topic, text))
    for event in events:
        jarvis2.handle_event(event)
    assert captured == [(line["topic"], line["text"]) for line in written]

    # Discreta: textos fixos exatamente iguais aos canônicos anteriores,
    # e as linhas declaram o estilo discreta.
    out2 = tmp_path / "voice-core-progress-discreta.jsonl"
    discreta = narrator.CoreVoiceNarrator(
        str(out2), min_interval_s=0.0, clock=clock, style="discreta"
    )
    discreta.handle_event(_event("task.post"))
    discreta.handle_event(_event("task.complete", {"agent_id": "code-reviewer"}))
    discreta_lines = _lines(out2)
    assert discreta_lines[0]["text"] == "O orquestrador publicou uma tarefa no Blackboard."
    assert discreta_lines[1]["text"] == "Uma tarefa foi concluída. Responsável: code-reviewer."
    assert all(line["style"] == "discreta" for line in discreta_lines)

    # Valor de estilo inválido cai no padrão JARVIS sem erro.
    assert narrator.CoreVoiceNarrator(str(out), style="jarbas").style == "jarvis"

    # install_default_narrator respeita OPENCODE_VOICE_CORE_STYLE.
    calls = []

    class FakeMetaBus:
        def subscribe(self, topic, callback, logical_identity=None):
            calls.append((topic, logical_identity))
            return lambda: None

    handle = narrator.install_default_narrator(
        FakeMetaBus(),
        env={"OPENCODE_VOICE_CORE_PROGRESS": str(out), "OPENCODE_VOICE_CORE_STYLE": "discreta"},
    )
    assert handle is not None
    assert handle["narrator"].style == "discreta"

    handle_default = narrator.install_default_narrator(
        FakeMetaBus(), env={"OPENCODE_VOICE_CORE_PROGRESS": str(out)}
    )
    assert handle_default["narrator"].style == "jarvis"


def test_narrator_critical_priority_floor(tmp_path):
    clock = FakeClock()
    out = tmp_path / "voice-core-progress.jsonl"

    # JARVIS: críticos falam com piso de 3 s enquanto rotineiros ainda estão
    # no cooldown de 8 s.
    core = narrator.CoreVoiceNarrator(
        str(out), min_interval_s=8.0, critical_min_interval_s=3.0, clock=clock
    )
    core.handle_event(_event("memory.query"))  # t=0: rotina fala
    clock.value = 4.0
    core.handle_event(_event("autonomous.executor_failed"))  # t=4: crítico fala (3 s)
    clock.value = 6.0
    core.handle_event(_event("task.post"))  # t=6: rotina bloqueada (8 s)
    clock.value = 7.2
    core.handle_event(_event("scientific_pipeline.gate.blocked"))  # t=7.2: crítico fala (3 s)
    clock.value = 8.5
    core.handle_event(_event("task.post"))  # t=8.5: rotina liberada

    written = _lines(out)
    assert [line["topic"] for line in written] == [
        "memory.query",
        "autonomous.executor_failed",
        "scientific_pipeline.gate.blocked",
        "task.post",
    ]
    for line in written:
        assert line["style"] == "jarvis"

    # Discreta: prioridade crítica não se aplica; cooldown uniforme de 8 s.
    out2 = tmp_path / "voice-core-progress-discreta.jsonl"
    clock2 = FakeClock()
    discreet = narrator.CoreVoiceNarrator(
        str(out2), min_interval_s=8.0, clock=clock2, style="discreta"
    )
    discreet.handle_event(_event("memory.query"))  # t=0: fala
    clock2.value = 4.0
    discreet.handle_event(_event("autonomous.executor_failed"))  # t=4: bloqueada
    assert len(_lines(out2)) == 1
    clock2.value = 9.0
    discreet.handle_event(_event("autonomous.executor_failed"))  # t=9: fala
    assert len(_lines(out2)) == 2

# -*- coding: utf-8 -*-
"""Testes de endurecimento da voz — M10 spd-say (SPEC-935-R1402)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

from integrations import opencode_voice_bridge as bridge


def _importer_missing(name: str):
    raise ImportError(name)


def test_spd_say_speak_direct_without_shell():
    resolve = {"spd-say": "/usr/bin/spd-say"}.get
    seen = {}

    def run(argv, **kwargs):
        seen["argv"] = argv
        seen["kwargs"] = kwargs
        return subprocess.CompletedProcess(argv, 0, stdout=b"", stderr=b"")

    engine = bridge.select_engine("spd-say")
    result = engine.speak_direct("Olá, mundo.", resolve=resolve, run=run)

    assert seen["argv"] == ["/usr/bin/spd-say", "-w", "-l", "pt", "-e", "Olá, mundo."]
    assert seen["kwargs"].get("shell") is not True
    assert result["player"] == "spd-say"
    assert result["executed"] is True
    assert result["returncode"] == 0
    assert result["binary"] == "/usr/bin/spd-say"


def test_spd_say_unavailable_paths():
    engine = bridge.select_engine("spd-say")

    with pytest.raises(bridge.EngineUnavailable):
        engine.speak_direct("Oi.", resolve=lambda name: None, run=lambda *a, **k: None)

    def run_bad(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 1, stdout=b"", stderr=b"boom")

    with pytest.raises(bridge.EngineUnavailable):
        engine.speak_direct(
            "Oi.", resolve=lambda name: "/bin/spd-say", run=run_bad
        )


def test_build_plan_spd_say_direct_play(tmp_path):
    resolve = {"spd-say": "/usr/bin/spd-say"}.get

    def run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 0, stdout=b"", stderr=b"")

    plan = bridge.build_plan(
        "Olá.",
        engine="spd-say",
        out=tmp_path / "x.wav",
        play=True,
        resolve=resolve,
        run=run,
    )
    assert plan["engine"] == "spd-say"
    assert plan["wav_path"] is None
    assert plan["played"]["executed"] is True
    assert plan["played"]["player"] == "spd-say"
    assert not (tmp_path / "x.wav").exists()


def test_build_plan_spd_say_not_requested(tmp_path):
    plan = bridge.build_plan(
        "Olá.",
        engine="spd-say",
        out=tmp_path / "x.wav",
        play=False,
        resolve=lambda name: "/usr/bin/spd-say",
        run=lambda *a, **k: None,
    )
    assert plan["engine"] == "spd-say"
    assert plan["played"]["executed"] is False
    assert plan["played"]["reason"] == "not_requested"


def test_auto_chain_piper_espeak_spd_say(tmp_path):
    # piper indisponível, espeak indisponível, spd-say presente.
    resolve = {"espeak-ng": None, "espeak": None, "spd-say": "/usr/bin/spd-say"}.get

    def run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 0, stdout=b"", stderr=b"")

    plan = bridge.build_plan(
        "Olá.",
        engine="auto",
        out=tmp_path / "x.wav",
        play=True,
        importer=_importer_missing,
        resolve=resolve,
        run=run,
    )
    assert plan["engine"] == "spd-say"
    assert plan["played"]["executed"] is True


def test_auto_chain_exhausted_to_none(tmp_path):
    plan = bridge.build_plan(
        "Olá.",
        engine="auto",
        out=tmp_path / "x.wav",
        play=True,
        importer=_importer_missing,
        resolve=lambda name: None,
        run=lambda *a, **k: None,
    )
    assert plan["engine"] == "none"
    assert plan["played"]["executed"] is False


def test_cli_accepts_spd_say_and_rejects_unknown(tmp_path):
    message = tmp_path / "msg.txt"
    message.write_text("Olá.", encoding="utf-8")

    with pytest.raises(SystemExit) as excinfo:
        bridge.main(["--message-file", str(message), "--engine", "bogus"])
    assert excinfo.value.code == 2

    with mock.patch.object(bridge, "build_plan", return_value={"engine": "spd-say"}) as spy:
        code = bridge.main(
            ["--message-file", str(message), "--engine", "spd-say", "--no-play"]
        )
        assert code == 0
        assert spy.call_args.kwargs["engine"] == "spd-say"

    # spd-say ausente em motor explícito: EngineUnavailable (exit 3).
    with mock.patch.object(
        bridge, "build_plan", side_effect=bridge.EngineUnavailable("sem spd-say")
    ):
        code = bridge.main(
            ["--message-file", str(message), "--engine", "spd-say", "--no-play"]
        )
        assert code == 3

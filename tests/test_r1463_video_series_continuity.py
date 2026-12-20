from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from federation.video_license_ledger_r1463 import build_license_ledger, write_license_ledger
from integrations.video_series_continuity import (
    build_episode_arc,
    handoff_from_plan,
    validate_series_bible,
    validate_shot_continuity,
)

ROOT = Path(__file__).resolve().parent.parent


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _plan() -> dict:
    return {
        "schema_version": "1.0",
        "project": {"id": "serie", "title": "Série", "fps": 30, "width": 1920,
                    "height": 1080, "sample_rate": 48000},
        "sources": [{"id": "cam", "path": "input/cam.mp4", "sha256": "a" * 64,
                     "duration_frames": 600, "width": 1920, "height": 1080,
                     "rights": "authorized"}],
        "video": [{"id": "v1", "source": "cam", "in_frame": 0, "out_frame": 300,
                   "timeline_start": 0}],
        "audio": [], "captions": [],
        "output": {"path": "out/final.mp4", "container": "mp4",
                   "video_codec": "h264", "audio_codec": "aac", "loudness_lufs": -16},
    }


def _bible() -> dict:
    return {
        "title": "O Turno Invertido",
        "format": "serial_episode",
        "episodes_planned": 3,
        "premise": {
            "public_identity": "técnica comum",
            "hidden_truth": "reverte cinco segundos",
            "season_question": "quem controla o turno?",
        },
        "characters": [
            {"id": "ana", "name": "Ana", "visual_anchor": "casaco azul",
             "voice_anchor": "voz baixa"},
            {"id": "bia", "name": "Bia", "visual_anchor": "cachecol vermelho",
             "voice_anchor": "voz aguda"},
        ],
        "locations": [{"id": "garagem", "name": "Garagem", "visual_anchor": "luas frias"}],
        "props": [{"id": "chave", "name": "Chave", "visual_anchor": "chave enferrujada"}],
        "debts": [{"id": "d1", "due_episode": 2}],
    }


def _arc(number: int = 1) -> dict:
    return {
        "number": number,
        "hook": "Ana vê o relógio voltar",
        "beats": ["conflito", "decisão"],
        "turn": "Ana reverte o turno",
        "payoff": "d1",
        "cliffhanger": {"type": "evidência", "signal": "a chave aparece"},
        "state_delta": {"conhecimento": "Bia descobre o padrão"},
        "cast_ids": ["ana", "bia"],
        "debt_ids": ["d1"],
    }


def _shots() -> list[dict]:
    return [
        {"id": "s1", "episode": 1, "order": 1, "character_ids": ["ana"],
         "location_id": "garagem", "prop_ids": ["chave"],
         "change": {"poder": "Ana ganha cinco segundos"},
         "evidence": ["SPEC-935-R1463"]},
        {"id": "s2", "episode": 1, "order": 2, "character_ids": ["bia"],
         "location_id": "garagem", "prop_ids": [],
         "change": {"conhecimento": "Bia nota a anomalia"},
         "evidence": ["SPEC-935-R1463"]},
    ]


def test_license_ledger_reflects_operator_authorization() -> None:
    ledger = build_license_ledger()
    assert ledger["authorized_by_operator"] == [
        "AGPL-3.0", "MIT", "CC-BY-NC-SA-4.0", "Elastic-2.0", "NO_LICENSE_DETECTED",
        "Apache-2.0", "ISC",
    ]
    by_repo = {r["repo"]: r for r in ledger["repositories"]}
    assert len(by_repo) == 14
    assert by_repo["firecrawl/firecrawl-claude-plugin"]["disposition"] == "authorized"
    assert by_repo["firecrawl/cli"]["disposition"] == "authorized"
    assert by_repo["firecrawl/cli"]["spdx"] == "ISC"
    assert by_repo["firecrawl/cli"]["authorization_date"] == "2026-12-20"
    assert by_repo["HBAI-Ltd/Toonflow-app"]["spdx"] == "MIT"
    assert by_repo["HKUDS/ViMax"]["disposition"] == "authorized"
    assert by_repo["Hao0321/ai-short-drama"]["disposition"] == "authorized"
    for name in ("Lightricks/LTX-Video", "Wan-Video/Wan2.2", "62656456/ai-film-skills"):
        assert by_repo[name]["disposition"] == "authorized"
        assert by_repo[name]["spdx"] == "Apache-2.0"
    for name in ("chatfire-AI/huobao-drama", "waooAI/waoowaoo",
                 "dramaclaw/dramaclaw", "showlab/MovieAgent",
                 "Anil-matcha/Open-AI-Micro-Drama-Generator",
                 "PAMPAS-Lab/awesome-ai-short-drama"):
        assert by_repo[name]["disposition"] == "authorized"
        assert by_repo[name]["authorization_date"] == "2026-12-20"
    assert by_repo["chatfire-AI/huobao-drama"]["restriction"] == "noncommercial_sharealike"
    assert by_repo["waooAI/waoowaoo"]["restriction"] == "no_hosted_service"
    assert ledger["installed_artifacts"] == []


def test_writing_ledger_is_side_effect_free_on_core_config() -> None:
    before = (_sha(ROOT / "opencode.json"), _sha(ROOT / "federation/activated.json"))
    path = write_license_ledger()
    after = (_sha(ROOT / "opencode.json"), _sha(ROOT / "federation/activated.json"))
    assert before == after
    assert path.exists() and path.stat().st_size > 0


def test_series_bible_is_deterministic_and_locally_scoped() -> None:
    result = validate_series_bible(_bible())
    assert result["status"] == "valid"
    assert len(result["digest_sha256"]) == 64
    assert result["entity_count"] == 5
    assert result["verification"] == {
        "scope": "local_observation",
        "externally_validated": False,
        "confidence_promoted": False,
    }
    assert validate_series_bible(_bible())["digest_sha256"] == result["digest_sha256"]


def test_series_bible_rejects_duplicate_ids_and_missing_anchors() -> None:
    bad = _bible()
    bad["characters"][1]["id"] = "ana"
    with pytest.raises(ValueError, match="ID duplicado"):
        validate_series_bible(bad)
    bad = _bible()
    bad["characters"][0]["visual_anchor"] = ""
    with pytest.raises(ValueError, match="visual_anchor"):
        validate_series_bible(bad)


def test_episode_arc_validates_references_and_cliffhanger() -> None:
    bible = validate_series_bible(_bible())
    arc = build_episode_arc(bible, _arc())
    assert arc["status"] == "valid"
    assert arc["bible_digest"] == bible["digest_sha256"]
    assert arc["cliffhanger"]["type"] == "evidência"
    bad = _arc()
    bad["cast_ids"] = ["desconhecido"]
    with pytest.raises(ValueError, match="elenco"):
        build_episode_arc(bible, bad)
    bad = _arc()
    bad["cliffhanger"]["type"] = "corte arbitrário"
    with pytest.raises(ValueError, match="cliffhanger"):
        build_episode_arc(bible, bad)


def test_shot_continuity_flags_static_and_unregistered_shots() -> None:
    bible = validate_series_bible(_bible())
    arc = build_episode_arc(bible, _arc())
    result = validate_shot_continuity(bible, [arc], _shots())
    assert result["status"] == "valid"
    assert result["issues"] == []
    shots = _shots()
    shots[1]["character_ids"] = ["fantasma"]
    shots[1]["change"] = {}
    result = validate_shot_continuity(bible, [arc], shots)
    assert result["status"] == "invalid"
    codes = {i["code"] for i in result["issues"]}
    assert {"unregistered_entity", "no_state_change"} <= codes


def test_handoff_uses_existing_plan_validator_without_mutating_plan() -> None:
    import copy

    plan = _plan()
    original = copy.deepcopy(plan)
    bible = validate_series_bible(_bible())
    arc = build_episode_arc(bible, _arc())
    report = handoff_from_plan(plan, bible, [arc], _shots(), {"v1": "s1"})
    assert plan == original
    assert report["plan_valid"] is True
    assert len(report["plan_digest_sha256"]) == 64
    assert report["continuity"]["status"] == "invalid"  # s2 não mapeado
    assert report["verification"]["externally_validated"] is False
    with pytest.raises(ValueError, match="plano inválido"):
        handoff_from_plan({"schema_version": "9.9"}, bible, [arc], _shots(), {})

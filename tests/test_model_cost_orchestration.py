# -*- coding: utf-8 -*-
"""
Testes TDD — Orquestração de Custos de Tokens, Profundidade e Fallbacks (Free & Pago)
=====================================================================================
Valida:
  1. Os 5 modos de orçamento (`free_only`, `free_first`, `balanced`, `quality_first`, `paid_only`)
  2. Guarda fail-closed contra escalada silenciosa free -> pago (anomalyco/opencode#63958)
  3. Classificação de profundidade (`shallow`, `medium`, `deep`, `frontier`) e cálculo de economia
  4. Cooldown exponencial por modelo e bloqueio em nível de provedor (`usage_limit`)
  5. Diversidade cross-provider nas cadeias de fallback
  6. Execução resiliente com failover automático (`route_and_complete_with_fallback`)
  7. Subcomandos CLI `cost-route` e `fallback-status`
"""

from __future__ import annotations

import json

from integrations.model_router import (
    ModelHealthTracker,
    ModelRouter,
    classify_demand,
    estimate_call_cost_usd,
)
from marceloclaro import cli as mc_cli


def test_free_only_never_escalates_to_paid_models():
    router = ModelRouter(prefer_authenticated=False)
    res = router.route("academic", depth="frontier", budget_mode="free_only")
    assert res.is_free is True
    assert res.estimated_cost_usd == 0.0
    assert res.paid_fallbacks == []
    assert all(
        router._get_economics(p, m).get("free", False)
        for p, m in [(res.provider_id, res.model_id)] + res.alternatives
    )


def test_free_first_respects_allow_paid_fallback_flag():
    router = ModelRouter(prefer_authenticated=False)

    strict = router.route("coding", budget_mode="free_first", allow_paid_fallback=False)
    assert strict.is_free is True
    assert strict.paid_fallbacks == []

    hybrid = router.route("coding", budget_mode="free_first", allow_paid_fallback=True)
    assert hybrid.is_free is True
    assert len(hybrid.paid_fallbacks) >= 1


def test_balanced_mode_matches_depth_and_saves_tokens_on_shallow_tasks():
    router = ModelRouter(prefer_authenticated=False)

    shallow = router.route_for_demand("resumo rapido e formatar json simples", budget_mode="balanced")
    frontier = router.route_for_demand(
        "prova formal de hamiltoniano molecular VQE e revisao por pares Qualis A1",
        budget_mode="balanced",
    )

    assert shallow["classification"]["depth"] == "shallow"
    assert frontier["classification"]["depth"] == "frontier"
    assert shallow["estimated_cost_usd"] <= frontier["estimated_cost_usd"]
    assert shallow["estimated_savings_pct"] >= 90.0


def test_quality_first_picks_frontier_with_paid_and_free_safety_nets():
    router = ModelRouter(prefer_authenticated=False)
    res = router.route("science_maswos", depth="frontier", budget_mode="quality_first")
    assert res.tier == "frontier"
    assert len(res.paid_fallbacks) >= 1
    assert len(res.free_fallbacks) >= 1


def test_paid_only_excludes_free_models():
    router = ModelRouter(prefer_authenticated=False)
    res = router.route("coding", budget_mode="paid_only")
    assert res.is_free is False
    assert res.free_fallbacks == []


def test_provider_usage_limit_triggers_cross_provider_failover():
    tracker = ModelHealthTracker(base_cooldown_s=120.0)
    router = ModelRouter(prefer_authenticated=False, health_tracker=tracker)

    # Simula bloqueio total do provedor opencode-zen por esgotamento de cota
    tracker.record_failure("opencode-zen", "claude-opus-4", error_kind="usage_limit")
    assert tracker.is_available("opencode-zen", "gemini-2.5-pro") is False
    assert tracker.is_available("opencode-go", "deepseek-v4-pro") is True

    res = router.route("coding", depth="deep", budget_mode="balanced")
    assert res.provider_id != "opencode-zen"


def test_route_and_complete_with_fallback_recovers_from_429_and_quota():
    tracker = ModelHealthTracker(base_cooldown_s=60.0)
    router = ModelRouter(prefer_authenticated=False, health_tracker=tracker)
    calls = []

    def flaky_executor(pid, mid, prompt, system, thinking, spec_id):
        calls.append((pid, mid))
        if len(calls) == 1:
            raise RuntimeError("HTTP 429 usage limit reached")
        return {"ok": True, "provider": pid, "model": mid}

    out = router.route_and_complete_with_fallback(
        prompt="Refatorar modulo X",
        task_type="coding",
        budget_mode="balanced",
        executor=flaky_executor,
    )
    assert out["ok"] is True
    assert len(calls) == 2
    assert calls[0] != calls[1]
    assert tracker.snapshot()["tracked_models"] >= 2


def test_cli_cost_route_and_fallback_status(capsys):
    rc = mc_cli.dispatch_cli([
        "cost-route", "--mode", "free_first", "--depth", "deep",
        "otimizar pipeline de geoprocessamento com duckdb"
    ])
    assert rc == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["is_free"] is True
    assert plan["budget_mode"] == "free_first"
    assert len(plan["paid_fallbacks"]) >= 1

    rc_status = mc_cli.dispatch_cli(["fallback-status"])
    assert rc_status == 0
    status = json.loads(capsys.readouterr().out)
    assert "free_only" in status["budget_modes"]
    assert "health" in status

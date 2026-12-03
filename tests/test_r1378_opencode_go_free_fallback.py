"""R1378 — fallback OpenCode gratuito sem alterar a região Go global."""

from __future__ import annotations

import json
from pathlib import Path

from integrations import cost_governance
from integrations.opencode_cli import build_config


ROOT = Path(__file__).resolve().parents[1]
BIG_PICKLE = "opencode/big-pickle"


def _agent_models_and_fallbacks(config: dict) -> list[str]:
    refs: list[str] = []
    for agent in config["agent"].values():
        if not isinstance(agent, dict):
            continue
        model = agent.get("model")
        if isinstance(model, str):
            refs.append(model)
        fallbacks = agent.get("options", {}).get("model_fallbacks", [])
        refs.extend(ref for ref in fallbacks if isinstance(ref, str))
    return refs


def test_active_agent_models_and_fallbacks_do_not_select_opencode_go() -> None:
    config = build_config()
    refs = _agent_models_and_fallbacks(config)

    assert refs
    assert all(not ref.startswith("opencode-go/") for ref in refs)
    assert BIG_PICKLE in refs
    for level in cost_governance.COMPLEXITIES:
        chain = cost_governance.agent_chain(level)
        assert len(chain) == len(set(chain)), f"{level}: fallback duplicado"
        assert BIG_PICKLE in chain or not any(
            ref.startswith("opencode-go/")
            for ref in cost_governance.CHAIN_TEMPLATES[level]
        )


def test_big_pickle_is_registered_as_zero_cost_fallback() -> None:
    config = build_config()
    model = config["provider"]["opencode"]["models"]["big-pickle"]
    tariff = cost_governance.get_tariff("opencode-zen", "big-pickle")

    assert model["name"] == "Big Pickle"
    assert model["cost"]["input"] == 0
    assert model["cost"]["output"] == 0
    assert tariff is not None
    assert tariff["published"] == "free"
    assert cost_governance.is_free_model("opencode-zen", "big-pickle")


def test_console_route_uses_documented_inference_endpoint() -> None:
    config = build_config()
    assert (
        config["provider"]["opencode"]["options"]["baseURL"]
        == "https://opencode.ai/inference/openai/v1"
    )


def test_global_default_and_go_provider_configuration_are_preserved() -> None:
    config = build_config()
    assert config["model"] == "ollama-local/llama3.2"
    assert config["agent"]["marceloclaro"]["model"] == (
        "ollama-cloud/deepseek-v4.1-flash"
    )
    assert config["provider"]["opencode-go"]["options"] == {
        "apiKey": "{env:OPENCODE_API_KEY}",
        "baseURL": "https://opencode.ai/zen/go/v1",
    }


def test_generated_config_matches_checked_in_config() -> None:
    config = build_config()
    current = json.loads((ROOT / "opencode.json").read_text(encoding="utf-8"))
    assert current == config


def test_primary_fallback_replaces_go_with_big_pickle() -> None:
    primary = build_config()["agent"]["marceloclaro"]
    assert primary["options"]["model_fallbacks"] == [
        "openai/gpt-6.1-sol",
        BIG_PICKLE,
    ]


def test_critical_chain_retains_a_non_free_fallback_after_big_pickle() -> None:
    plan = cost_governance.resolve_plan("critica")
    assert plan
    assert plan[0].provider == "opencode"
    assert plan[0].model_id == "big-pickle"
    assert any(
        not cost_governance.is_free_model(step.surface_id, step.model_id)
        for step in plan[1:]
    )

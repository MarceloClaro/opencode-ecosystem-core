# -*- coding: utf-8 -*-
"""Testes TDD para correções em MetaBus, Blackboard, MCP Server e Orquestração."""

import asyncio
import json

from mci.metabus import metabus
from mci.blackboard import blackboard
from mci.mcp_server import mci_server


def test_metabus_accent_insensitive_search_and_stats():
    metabus.memory.upsert_semantic_topic(
        "quantum",
        lesson="Congelar especificação de Hamiltoniano quântico antes de rodar no Colab.",
    )
    hits = metabus.memory.search_memory("hamiltoniano quantico")
    assert any(h.get("kind") == "semantic" and h.get("topic") == "quantum" for h in hits)
    stats = metabus.get_stats()
    assert "quantum" in stats["semantic_topics"]
    assert stats["episodic_count"] >= 0


def test_blackboard_preserves_recommended_mcps_and_releases_agent():
    metabus.publish(
        "agent.register",
        {
            "agent_id": "test_gis_specialist",
            "name": "GIS Specialist",
            "description": "Especialista em geoprocessamento",
            "capabilities": ["gis", "geoprocessing"],
            "metadata": {"recommended_mcps": ["gis-analysis", "ibge-br"]},
        },
        source_agent="test",
    )
    card = blackboard.registry["test_gis_specialist"]
    assert card.recommended_mcps == ["gis-analysis", "ibge-br"]
    assert card.to_dict()["recommended_mcps"] == ["gis-analysis", "ibge-br"]

    card.status = "busy"
    assert blackboard.release_agent("test_gis_specialist") is True
    assert card.status == "available"


def test_mcp_server_initialize_notification_ping_and_route_domain():
    init_resp = asyncio.run(
        mci_server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    )
    assert init_resp["serverInfo"]["name"] == "metacognitive-interconnect"
    assert "tools" in init_resp["capabilities"]

    notif_resp = asyncio.run(
        mci_server.handle_request({"jsonrpc": "2.0", "method": "notifications/initialized"})
    )
    assert notif_resp is None

    ping_resp = asyncio.run(
        mci_server.handle_request({"jsonrpc": "2.0", "id": 2, "method": "ping"})
    )
    assert ping_resp == {}

    tools_resp = asyncio.run(
        mci_server.handle_request({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
    )
    names = {t["name"] for t in tools_resp["tools"]}
    assert {"mci_route_domain", "mci_record_reflection", "mci_get_memory", "mci_get_blackboard_state"}.issubset(names)

    call_resp = asyncio.run(
        mci_server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "mci_route_domain",
                    "arguments": {"task": "Edição de vídeo com dublagem e mapa GIS"},
                },
            }
        )
    )
    payload = json.loads(call_resp["content"][0]["text"])
    assert "video" in payload["detected_domains"]
    assert "geoprocessing" in payload["detected_domains"]

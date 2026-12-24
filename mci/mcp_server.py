# -*- coding: utf-8 -*-
"""
Metacognitive Interconnect MCP Server
=====================================
Expõe a camada MCI (MetaBus, Blackboard, Reflexion, Memory e MCP Domain Router)
como um servidor MCP compatível com JSON-RPC 2.0 / MCP 2024-11-05 via stdio.

SAÍDA OBRIGATÓRIA: PORTUGUÊS BRASILEIRO FORMAL
"""

import os
import sys
import json
import asyncio
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("mci-mcp-server")
logger.setLevel(logging.WARNING)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mci.metabus import metabus
from mci.blackboard import blackboard

PROTOCOL_VERSION = "2024-11-05"


class SimpleMCPServer:
    """Servidor MCP via stdio compatível com initialize, notifications, ping e tools."""

    def __init__(self, name: str, version: str = "2.1.0"):
        self.name = name
        self.version = version
        self.tools: Dict[str, Dict[str, Any]] = {}

    def register_tool(self, name: str, description: str, schema: Dict[str, Any], handler: callable):
        self.tools[name] = {
            "description": description,
            "schema": schema,
            "handler": handler,
        }

    async def handle_request(self, req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        method = req.get("method", "")
        params = req.get("params") or {}

        # Notificações JSON-RPC 2.0 (sem id) nunca recebem resposta
        if req.get("id") is None or method.startswith("notifications/"):
            return None

        if method == "initialize":
            return {
                "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": self.name, "version": self.version},
            }

        if method == "ping":
            return {}

        if method == "tools/list":
            return {
                "tools": [
                    {
                        "name": name,
                        "description": info["description"],
                        "inputSchema": info["schema"],
                    }
                    for name, info in self.tools.items()
                ]
            }

        if method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments") or {}
            if tool_name in self.tools:
                try:
                    result = self.tools[tool_name]["handler"](tool_args)
                    return {
                        "content": [
                            {"type": "text", "text": json.dumps(result, ensure_ascii=False, indent=2)}
                        ]
                    }
                except Exception as e:
                    return {
                        "isError": True,
                        "content": [{"type": "text", "text": f"Erro na execução da tool: {e}"}],
                    }
            return {"isError": True, "content": [{"type": "text", "text": f"Tool não encontrada: {tool_name}"}]}

        return {"isError": True, "content": [{"type": "text", "text": f"Método não suportado: {method}"}]}

    async def run_stdio(self):
        loop = asyncio.get_running_loop()
        while True:
            line = await loop.run_in_executor(None, sys.stdin.readline)
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
                resp = await self.handle_request(req)
                if resp is None:
                    continue
                response_obj = {
                    "jsonrpc": "2.0",
                    "id": req.get("id"),
                    "result": resp,
                }
                sys.stdout.write(json.dumps(response_obj, ensure_ascii=False) + "\n")
                sys.stdout.flush()
            except json.JSONDecodeError as e:
                print(f"[MCP-SERVER] JSON inválido: {e}", file=sys.stderr)
            except Exception as e:
                print(f"[MCP-SERVER] Erro no loop: {e}", file=sys.stderr)


mci_server = SimpleMCPServer("metacognitive-interconnect")


def mci_register_agent(args: Dict[str, Any]) -> Dict[str, Any]:
    metabus.publish("agent.register", args, source_agent="mcp_client")
    return {"status": "success", "message": f"Agente {args.get('name') or args.get('agent_id')} registrado."}


def mci_post_task(args: Dict[str, Any]) -> Dict[str, Any]:
    metabus.publish("task.post", args, source_agent="mcp_client")
    return {"status": "success", "message": "Tarefa postada no Blackboard."}


def mci_get_memory(args: Dict[str, Any]) -> Dict[str, Any]:
    limit = int(args.get("limit", 5))
    topic = args.get("topic")
    query = args.get("query")
    res: Dict[str, Any] = {
        "episodic": metabus.memory.get_recent_context(limit),
        "stats": metabus.get_stats(),
    }
    if topic:
        res["semantic_lessons"] = metabus.memory.extract_lessons(topic)
    if query:
        res["search_hits"] = metabus.memory.search_memory(query, limit=limit)
    return res


def mci_record_reflection(args: Dict[str, Any]) -> Dict[str, Any]:
    agent_id = args.get("agent_id", "marceloclaro")
    topic = args.get("topic", "general_execution")
    reflection = args.get("reflection", "")
    score = float(args.get("score", 0.8))
    ref_id = metabus.memory.add_reflection(agent_id, topic, reflection, score)
    if args.get("lesson"):
        metabus.memory.upsert_semantic_topic(topic, lesson=args["lesson"])
    return {"status": "recorded", "reflection_id": ref_id, "topic": topic}


def mci_get_blackboard_state(args: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "agents": [card.to_dict() for card in blackboard.registry.values()],
        "tasks": {tid: {"status": t.status, "assigned_to": t.assigned_to} for tid, t in blackboard.tasks.items()},
    }


def mci_route_domain(args: Dict[str, Any]) -> Dict[str, Any]:
    from marceloclaro.mcp_domain_router import build_routing_plan
    return build_routing_plan(args.get("task", ""))


mci_server.register_tool(
    name="mci_register_agent",
    description="Registra um agente no Blackboard declarando capacidades e afinidade de MCPs (Agent Card A2A).",
    schema={
        "type": "object",
        "properties": {
            "agent_id": {"type": "string"},
            "name": {"type": "string"},
            "description": {"type": "string"},
            "capabilities": {"type": "array", "items": {"type": "string"}},
            "metadata": {"type": "object"},
        },
        "required": ["agent_id", "name", "capabilities"],
    },
    handler=mci_register_agent,
)

mci_server.register_tool(
    name="mci_post_task",
    description="Posta uma tarefa no Blackboard para que agentes se voluntariem.",
    schema={
        "type": "object",
        "properties": {
            "task_id": {"type": "string"},
            "description": {"type": "string"},
            "required_capabilities": {"type": "array", "items": {"type": "string"}},
            "context": {"type": "object"},
        },
        "required": ["description"],
    },
    handler=mci_post_task,
)

mci_server.register_tool(
    name="mci_get_memory",
    description="Recupera memória metacognitiva compartilhada (episódica, semântica, busca normalizada e telemetria).",
    schema={
        "type": "object",
        "properties": {
            "limit": {"type": "integer"},
            "topic": {"type": "string"},
            "query": {"type": "string"},
        },
    },
    handler=mci_get_memory,
)

mci_server.register_tool(
    name="mci_record_reflection",
    description="Registra uma reflexão pós-tarefa e opcionalmente consolida lição semântica no MetaBus.",
    schema={
        "type": "object",
        "properties": {
            "agent_id": {"type": "string"},
            "topic": {"type": "string"},
            "reflection": {"type": "string"},
            "score": {"type": "number"},
            "lesson": {"type": "string"},
        },
        "required": ["reflection"],
    },
    handler=mci_record_reflection,
)

mci_server.register_tool(
    name="mci_get_blackboard_state",
    description="Obtém o estado atual dos agentes e tarefas no Blackboard.",
    schema={"type": "object", "properties": {}},
    handler=mci_get_blackboard_state,
)

mci_server.register_tool(
    name="mci_route_domain",
    description="Detecta domínios (quantum, video, geoprocessing, notebooklm_colab, science_maswos, education_br, engineering_rea), agentes especialistas e MCPs recomendados.",
    schema={
        "type": "object",
        "properties": {"task": {"type": "string"}},
        "required": ["task"],
    },
    handler=mci_route_domain,
)

if __name__ == "__main__":
    asyncio.run(mci_server.run_stdio())

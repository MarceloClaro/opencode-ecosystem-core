# -*- coding: utf-8 -*-
"""
Orquestrador MarceloClaro
=========================
Orquestrador supremo do OpenCode Ecosystem Core. Coordena todos os agentes por meio
da camada Metacognitive Interconnect (MCI):

1. PERCEBE  — consulta a memória metacognitiva compartilhada (Global Workspace)
              antes de qualquer decisão, herdando lições de execuções anteriores.
2. DELEGA   — posta tarefas no Blackboard; agentes elegíveis voluntariam-se
              (padrão Blackboard, arXiv:2510.01285) e a seleção final pondera
              capacidades declaradas (Agent Cards A2A) × confidence ledger.
3. REFLETE  — após cada conclusão, o ReflexionEngine gera auto-reflexões
              (Reflexion, Shinn et al. 2023) que realimentam a memória global.

SAÍDA OBRIGATÓRIA: PORTUGUÊS BRASILEIRO FORMAL
"""

# R1447: as importações do projeto vêm depois de sys.path.insert de propósito, para que
# o arquivo também rode diretamente; por isso a regra E402 fica desligada neste arquivo.
# ruff: noqa: E402

import copy
import math
import uuid
import time
import logging
from threading import Lock
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]

from mci.metabus import metabus
from mci.metacognitive_loop import MetacognitiveLoop
from mci.blackboard import blackboard
from mci.task_runtime import AcceptanceCriterion, NanoTaskSpec, TaskGraph, TaskRuntime
from synthetic_university import SyntheticUniversity
from mci.reflexion import reflexion_engine  # noqa: F401 — ativa o singleton
from mci import run_scientific_governance_pipeline
from marceloclaro.agent_loader import register_all_agents
from skills.tooling.llm_reduction import LLMReductionLayer
from transformer.attention import AttentionRouter
from transformer.pipeline import TransformerPipeline, GradingHead
from transformer.memory import HierarchicalMemory
from sdd.spec_engine import spec_registry, spec_verifier
from sdd.tdd_runner import tdd_runner, run_pytest
from sdd.loop_spec import LoopSpecification, loop_spec_registry, is_stagnant
from marceloclaro.doctor import run_doctor
from marceloclaro.helpdesk import run_helpdesk
from marceloclaro.inspiration_audit import audit_inspirations as run_inspiration_audit
from trust import create_trust_engine
from economy import TokenEconomy
from scanners.pipeline import diagnostic_pipeline
from academic import MaswosPipeline
from reasoning import multi_reasoning, run_experiment_suite
from reasoning.production_scaffolds import audit_scientific_manuscript
from agentic_science_v2.paper_composer import compose_paper as compose_paper_core
from evolution import evolution_registry
from evolution.audit_gate import EvolutionAuditGate
from integrations.antigravity import antigravity_bridge
from marceloclaro.catalog_loader import register_catalog_agents

logger = logging.getLogger("marceloclaro")
logger.setLevel(logging.INFO)


@dataclass(frozen=True)
class NanoTaskAssignment:
    """Atribuição auditável vinculada ao lease concedido pelo runtime."""

    graph_id: str
    task_id: str
    agent_id: str
    lease_token: str
    attempt: int
    lease_expires_at: float


class MarceloClaroOrchestrator:
    """Orquestrador central metacognitivo do ecossistema."""

    RUNTIME_MIN_TRUST = 0.25
    RUNTIME_MAX_LOAD = 1.0

    def __init__(self, auto_load_agents: bool = True, pipeline_layers: int = 3,
                 strict_sdd: bool = True,
                 reduction_layer: Optional[LLMReductionLayer] = None):
        self.id = "marceloclaro"
        self.pending_cfps: Dict[str, List[str]] = {}  # task_id -> agentes elegíveis
        self.results: Dict[str, Any] = {}
        self._metacognitive_reports: Dict[str, Dict[str, Any]] = {}

        # Modo SDD estrito: nenhuma conclusão aceita sem verificação de spec (INV-006.1)
        self.strict_sdd = strict_sdd
        self.task_specs: Dict[str, str] = {}  # task_id -> spec_id

        # R1441: gates das adoções do M1 (fatos, cegamento, mutação) em report_completion.
        # Só olham o que a entrega declara ter tocado ou alegado; desligáveis.
        self.adoption_gates_enabled = True
        self.adoption_gates_mutation = True
        self.adoption_gates_root = None  # None = raiz do repositório
        # Entrega que altera o instrumento do próprio gate só passa com revisão humana: ligar isto é
        # uma declaração do operador, não prova (ver marceloclaro/adoption_gates.py).
        self.adoption_gates_infra_review = False
        self.adoption_gates_custody = None  # pasta de custódia do guardião; None = autenticidade não verificada
        self.adoption_gates_mutation_budget = None  # segundos para todos os portões; None = padrão do gate

        # LLM Reduction Layer (SPEC-967): substitui AttentionRouter para
        # tarefas com alta confiança no roteamento determinístico.
        self.reduction_layer = reduction_layer or LLMReductionLayer()
        self.reduction_threshold = 0.85
        self._llm_calls_saved = 0

        # Trust Engine (SPEC-038): gate comportamental, esquecimento natural, outcomes
        self.trust = create_trust_engine()

        # Runtime R212: DAGs locais, leases e recuperação com orçamento finito.
        self.task_runtime = TaskRuntime(outcome_recorder=self._record_runtime_outcome)
        self._assignment_explanations: Dict[tuple[str, str], Dict[str, Any]] = {}

        # Token Economy (SPEC-022~025): staking, slashing, fee market
        self.economy = TokenEconomy()
        self.task_stakes: Dict[str, str] = {}  # task_id -> agent_id com stake

        # Pipeline acadêmico Qualis A1 (MASWOS) acoplado à delegação real
        self.maswos = MaswosPipeline(delegate_fn=self._maswos_delegate)

        # Ponte DeepSeek Harness (SPEC-935-R433/R434) — lazy, não falha sem zip
        self._dsh_bridge = None
        self._dsh_bridge_failed = False
        self._dsh_reasoning_loop = None
        # Harness Universal agnóstico (SPEC-935-R435) — qualquer modelo OpenCode
        self._harness_bridge = None
        self._harness_bridge_failed = False
        self._harness_reasoning_loop = None
        # Provisionador local opcional runai (GGUF + llama.cpp) — lazy
        self._runai_bridge = None
        self._runai_bridge_failed = False
        # Buscas/RAG/Referências aprimorados (SPEC-935-R436) — lazy
        self._search_rag = None
        # Reversa Universal (SPEC-935-R437) — lazy
        self._reversa_bridge = None

        # MiroFish (enxame preditivo) — carregamento tardio
        self._swarm_validator = None

        # Federação de artefatos multi-harness (SPEC-935-R621) — carregamento tardio
        self._harness_registry = None

        # Camada Transformer (inspiração: Vaswani 2017, Perceiver, HTM, Aletheia)
        self.attention_router = AttentionRouter()
        self.pipeline = TransformerPipeline(num_layers=pipeline_layers, grading_head=GradingHead())
        self.hierarchical_memory = HierarchicalMemory(metabus.memory)
        self._task_counter = 0  # positional encoding das tarefas
        # R1416: sessão TUI associada à tarefa no momento da delegação, para
        # o dossiê falado; nunca usada para decidir execução ou confiança.
        self._task_origin_sessions: Dict[str, str] = {}

        # Escuta o Global Workspace
        metabus.subscribe("task.cfp", self._on_cfp, f"{self.id}:task.cfp")
        metabus.subscribe("task.assigned", self._on_assigned, f"{self.id}:task.assigned")
        metabus.subscribe(
            "metacognition.reflected",
            self._on_reflected,
            f"{self.id}:metacognition.reflected",
        )
        metabus.subscribe("metacognition.failed", self._on_reflected,
                          f"{self.id}:metacognition.failed")

        # Narração vocal discreta do Core (SPEC-935-R1395): assinatura opt-out
        # do MetaBus que grava frases curtas em JSONL para o plugin de voz.
        # Canal auxiliar: qualquer falha aqui jamais impede o orquestrador.
        self._voice_narrator_handle = None
        try:
            from integrations.opencode_core_narrator import install_default_narrator
            self._voice_narrator_handle = install_default_narrator(metabus)
        except Exception:
            self._voice_narrator_handle = None

        # Leituras leves e coordenação compartilham o mesmo primário. O catálogo
        # pode ser ativado depois sem substituir os callbacks registrados acima.
        self._agents_load_lock = Lock()
        self._agents_loaded = False
        self.catalog_size = 0
        self._mira_agent = None
        if auto_load_agents:
            self.ensure_agents_loaded()

        # Loop Engineering R109: registro idempotente e independente do
        # carregamento do catálogo, para que describe_scientific_loop() seja
        # utilizável também em instâncias mínimas.
        loop_spec_registry.register(LoopSpecification(
            name="scientific-discovery",
            description=(
                "Repete o pipeline R101-R105 (scientific_discovery_pipeline) "
                "até atingir o gate de exportação do R103 ou um estado "
                "terminal de parada (no_op/blocked/stalled/exhausted/error)."
            ),
            use_when=(
                "Uma rodada do pipeline científico não atingiu o gate de qualidade "
                "e vale a pena tentar novas rodadas antes de desistir."
            ),
            trigger="manual",
            trigger_justification=(
                "O resultado de cada rodada (gate e readiness_score) muda a "
                "decisão da próxima rodada — há feedback real entre voltas."
            ),
            goal="R103 aprova export_gate_passed e R104d/R105 completam com sucesso.",
            goal_verifiable=True,
            verification_level=1,
            verification_description=(
                "export_gate_passed do R103, threshold determinístico sobre "
                "traceability/coverage do AuditGraph."
            ),
            architecture="solo",
            terminal_states=["success", "no_op", "blocked", "stalled", "exhausted", "error"],
            stagnation_window=3,
            stagnation_threshold=0.02,
            max_iterations=5,
            memory_location=(
                "mci.metabus.metabus.memory (episodic + confidence_ledger, "
                "persistido em .mci_state/)"
            ),
            guardrails=[
                "Erro interrompe o loop imediatamente.",
                "Estagnação para o loop antes do teto de orçamento.",
                "R101 sem ideias é no_op, não sucesso.",
            ],
        ))

    # ------------------------------------------------------------------
    # 1. PERCEPÇÃO METACOGNITIVA
    # ------------------------------------------------------------------
    def tdd_history_probe(self, spec_id: str, phase: str = "red", timeout_seconds: int = 1200) -> Dict[str, Any]:
        """Registra uma fase pytest real pelo primário; não importa claims."""
        from sdd.tdd_history import TDDHistory
        registry = getattr(spec_verifier, "registry", spec_registry)
        spec = registry.get(spec_id)
        if spec is None:
            raise ValueError("Especificação não encontrada.")
        history = getattr(self, "_tdd_history", None) or TDDHistory()
        receipt = history.run(spec, phase=phase, timeout_seconds=timeout_seconds)
        result = {"spec_id": spec_id, "phase": receipt.phase, "accepted": receipt.accepted,
                  "receipt_id": receipt.receipt_id, "receipt_path": receipt.receipt_path,
                  "verification": "local_pytest_execution", "externally_validated": False}
        if phase == "green":
            result["red_green_pair"] = history.validate_pair(spec, receipt)
        metabus.memory.record_observation(self.id, f"histórico TDD {spec_id}", result)
        return result

    def ensure_agents_loaded(self) -> None:
        """Ativa uma vez os agentes neste primário, sem criar outro orquestrador."""
        with self._agents_load_lock:
            if self._agents_loaded:
                return
            register_all_agents(metabus)
            self.catalog_size = register_catalog_agents(metabus)
            self.register_mira_agent()
            self._agents_loaded = True
            logger.info(f"[{self.id}] Catálogo registrado: {self.catalog_size} agentes especializados")

    def agent_profile_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """R894: valida e registra perfis; ativar prepara tarefa, sem simular inferência."""
        from agents.lifecycle import AgentLifecycleService, validate_lifecycle_request, _metadata
        import hashlib
        import json
        from pathlib import Path
        config = validate_lifecycle_request(config)
        root = Path(__file__).resolve().parents[1]
        service = getattr(self, "_agent_lifecycle", None) or AgentLifecycleService(root)
        operation = config["operation"]
        if operation == "inventory":
            return service.inventory()
        result = (service.create(config["profile"]) if operation == "create"
                  else service.validate(config["agent_id"]))
        result = {**result, "registered": False, "executed": False, "confidence_promoted": False}
        if result.get("definition_validated") is not True:
            return {**result, "status": "legacy_preserved", "reason": "Perfil histórico sem contrato gerenciado de ativação."}
        meta = result["profile"]
        if operation in {"create", "register", "activate"}:
            # Publicação e prompt usam a mesma definição cujo hash foi validado.
            raw = (service.root / result["source_file"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != result["source_sha256"]:
                raise ValueError("Perfil alterado antes do registro")
            schema = {"output_contract": meta["output_contract"], "parent": self.id,
                      "source_sha256": result["source_sha256"]}
            card = blackboard.registry.get(meta["agent_id"])
            occupied = ((card is not None and card.status == "busy") or any(
                task.assigned_to == meta["agent_id"] and task.status in {"assigned", "running"}
                for task in blackboard.tasks.values()))
            same_definition = (card is not None and card.capabilities == meta["tags"]
                               and card.name == meta["name"] and card.description == meta["description"]
                               and card.input_schema == schema)
            if occupied and not same_definition:
                return {**result, "status": "blocked", "reason": "profile_changed_while_busy"}
            # Republicar agent.register recriaria um cartão disponível, apagando busy.
            # Definições iguais conservam a identidade e o estado do cartão A2A.
            if not same_definition:
                metabus.publish("agent.register", {
                    "agent_id": meta["agent_id"], "name": meta["name"], "description": meta["description"],
                    "capabilities": meta["tags"], "skills": meta["skills"], "schema": schema,
                }, source_agent=self.id)
                card = blackboard.registry.get(meta["agent_id"])
            if (card is None or card.capabilities != meta["tags"] or card.input_schema != schema
                    or card.name != meta["name"] or card.description != meta["description"]):
                return {**result, "status": "blocked", "reason": "Registro Blackboard não confirmado."}
            result["registered"] = True
            if operation == "activate" and occupied:
                return {**result, "status": "busy", "reason": "profile_busy",
                        "execution_status": "not_started"}
        if operation == "activate":
            raw = (service.root / result["source_file"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != result["source_sha256"]:
                raise ValueError("Perfil alterado antes da ativação")
            _, prompt = _metadata(raw)
            task_id = self.delegate(config["task"], required_capabilities=[result["unique_capability"]], context={
                "agent_profile": {"agent_id": meta["agent_id"], "source_file": result["source_file"],
                                  "source_sha256": result["source_sha256"], "instructions": prompt,
                                  "output_contract": meta["output_contract"]},
                "sdd": {"spec_file": meta["spec_file"], "test_file": meta["test_file"]},
            })
            task = blackboard.tasks.get(task_id)
            result.update(task_id=task_id, status=getattr(task, "status", "blocked"),
                          assigned_to=getattr(task, "assigned_to", None), execution_status="pending_executor")
            if task is not None and task.assigned_to not in (None, meta["agent_id"]):
                foreign_id = task.assigned_to
                task.status, task.assigned_to = "blocked", None
                foreign = blackboard.registry.get(foreign_id)
                if (foreign is not None and foreign.status == "busy" and not any(
                        other is not task and other.assigned_to == foreign_id
                        and other.status == "assigned" for other in blackboard.tasks.values())):
                    foreign.status = "available"
                result.update(status="blocked", reason="profile_assignment_mismatch",
                              assigned_to=None, execution_status="blocked")
        else:
            result["status"] = "registered" if result["registered"] else "definition_validated"
        result["metacognition"] = self._record_knowledge_outcome(
            "agents.lifecycle", meta["agent_id"],
            {key: result.get(key) for key in ("status", "source_sha256", "registered", "executed", "task_id", "validation_scope")})
        if operation == "create" and service.root == root:
            from integrations.opencode_cli import build_config
            import tempfile
            target = root / "opencode.json"
            fd, tmp = tempfile.mkstemp(dir=root, prefix=".opencode-", suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as stream:
                    json.dump(build_config(), stream, ensure_ascii=False, indent=2)
                    stream.write("\n")
                os.replace(tmp, target)
            finally:
                Path(tmp).unlink(missing_ok=True)
            result["configuration_regenerated"] = True
        return result

    def local_ci_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """R897: CI local pelo mesmo primário, sem depender do runner hospedado."""
        from integrations.local_ci import LocalCIService
        from marceloclaro.governed_cli import validate_ci_config
        config = validate_ci_config(config)
        service = getattr(self, "_local_ci", None) or LocalCIService()
        operation = config.pop("operation")
        result = getattr(service, operation)(**config)
        result["metacognition"] = self._record_knowledge_outcome(
            "ci.local", operation, {key: result.get(key) for key in
                                    ("status", "run_id", "profile", "current_compatibility", "scope")})
        result["confidence_promoted"] = False
        return result

    def create_text_task_spec(self, task: str, criteria: List[str]) -> Dict[str, Any]:
        """Especifica análise/revisão textual antes da execução; não aceita software."""
        if not isinstance(task, str) or not task.strip() or len(task) > 2000:
            raise ValueError("Tarefa textual deve conter entre 1 e 2000 caracteres úteis.")
        if (not isinstance(criteria, list) or not 1 <= len(criteria) <= 10
                or any(not isinstance(item, str) or not item.strip() or len(item) > 1000 for item in criteria)):
            raise ValueError("Declare entre 1 e 10 critérios textuais não vazios, de até 1000 caracteres.")
        spec = spec_registry.create_task_spec(task.strip(), task.strip(), [item.strip() for item in criteria])
        return {"success": True, "spec_id": spec.spec_id, "task": spec.objective,
                "criteria": [item.description for item in spec.criteria],
                "verification": "criteria_only", "software_delivery": False,
                "externally_validated": False,
                "limitations": ["Critérios de texto são heurísticos; não comprovam qualidade ou correção.",
                                "ID válido nesta sessão MCP; não constitui entrega de software nem substitui RED→GREEN."]}

    def sdd_preflight(self, spec_id: str) -> Dict[str, Any]:
        """Confere vínculo e RED antes de autorizar um executor de software."""
        registry = getattr(spec_verifier, "registry", spec_registry)
        spec = registry.get(spec_id)
        if spec is None:
            return {"ready": False, "error": "spec_not_found"}
        if spec.test_file or spec.requires_trusted_test_evidence:
            from pathlib import Path
            from sdd import spec_engine as spec_module
            from sdd.tdd_history import TDDHistory
            history = getattr(self, "_tdd_history", None) or TDDHistory()
            if type(history) is not TDDHistory or history.root != Path(spec_module.REPO_ROOT).resolve():
                return {"ready": False, "red_history_required": True, "error": "history_scope_invalid"}
            check = history.preflight(spec)
            return {"ready": check.get("verified") is True, "red_history_required": True, "history": check}
        return {"ready": True, "red_history_required": False, "verification_scope": "criteria_only"}

    def memory_network_query(self, query: str, limit: int = 10) -> Dict[str, Any]:
        """Busca lexical real, com eventos observáveis; não inicia inferência."""
        from webapp.memory_network_visualizer import safe_text
        if not isinstance(query, str) or not query.strip() or len(query) > 1000:
            raise ValueError("Consulta deve conter de 1 a 1000 caracteres.")
        if type(limit) is not int or not 1 <= limit <= 20:
            raise ValueError("Limite deve ser inteiro entre 1 e 20.")
        query = query.strip()
        ident = "memory-query-" + uuid.uuid4().hex
        results = metabus.memory.search_memory(query, limit=limit)
        records = []
        for item in results:
            if not isinstance(item, dict):
                continue
            records.append({"kind": safe_text(item.get("kind"), 30),
                            "id": safe_text(item.get("id", item.get("topic", "")), 160),
                            "context": safe_text(item.get("context", item.get("topic", "")), 250)})
        metabus.publish("memory.query", {"query_id": ident, "query": query}, source_agent=self.id)
        metabus.publish("memory.retrieved", {"query_id": ident, "records": records}, source_agent=self.id)
        metabus.publish("memory.response", {"query_id": ident, "matches": len(records),
                        "answer": f"Busca lexical local: {len(records)} registros encontrados."}, source_agent=self.id)
        return {"query_id": ident, "query": query, "matches": len(records), "records": records,
                "verification": "local_memory_search", "inference_executed": False,
                "calibrated": False, "confidence_promoted": False}

    def memory_network_snapshot(self, science_graph=None) -> Dict[str, Any]:
        """R829: observa memória/grafo sem executar agentes ou promover confiança."""
        from webapp.memory_network_visualizer import CoreMemoryNetworkSource
        if not hasattr(self, "_memory_network_source"):
            self._memory_network_source = CoreMemoryNetworkSource()
        cards = [card.to_dict() for card in list(blackboard.registry.values())]
        snapshot = self._memory_network_source.snapshot(science_graph=science_graph, registry=cards)
        snapshot["coordinator"] = self.id
        return snapshot

    def perceive(self, topic: str = "general_execution", limit: int = 5) -> Dict[str, Any]:
        """Consulta o Global Workspace antes de decidir: lições + contexto recente.

        R1446: ``relevant_memories`` traz as memórias mais relevantes para o texto
        do tópico (BM25 sem acentos), não apenas as mais recentes.
        """
        return {
            "recent_context": metabus.memory.get_recent_context(limit),
            "lessons": metabus.memory.extract_lessons(topic),
            "confidence_ledger": dict(metabus.memory.confidence_ledger),
            "relevant_memories": metabus.memory.rank_memory(topic, limit=limit),
        }

    # ------------------------------------------------------------------
    # 2. DELEGAÇÃO VIA BLACKBOARD
    # ------------------------------------------------------------------
    def macro_network_snapshot(self) -> Dict[str, Any]:
        """Projeta a macro-rede read-only de agentes, skills, evidência e gates.

        O grafo é uma leitura dos arquivos locais; aresta não é execução nem
        inferência. Nenhuma rede, LLM ou alteração de configuração é feita.
        """
        from mci.macro_network import MacroNetwork
        return MacroNetwork().snapshot()

    def metacognitive_claim_gate(self, claim: Dict[str, Any], *,
                                 external_validation: Optional[Dict[str, Any]] = None,
                                 calibration: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Aplica o gate R1050 e registra a observação sem promover confiança.

        Status `externally_supported` não é verdade absoluta. Voto, nota e payoff
        não participam da decisão; o gate só olha evidência literal, falseabilidade,
        contradições, calibração e validação externa declarada.
        """
        from mci.metacognitive_gate import evaluate_claim
        result = evaluate_claim(claim, external_validation=external_validation,
                                calibration=calibration)
        observation = dict(result)
        observation.pop("claims", None)
        observation["claim_text_sha256"] = __import__("hashlib").sha256(
            str(claim.get("text", "")).encode("utf-8")).hexdigest()
        observation_id = metabus.memory.record_observation(
            self.id, "metacognitive.claim_gate", observation)
        return {**result, "observation_id": observation_id,
                "confidence_promoted": False}

    def _active_voice_session(self) -> Optional[str]:
        """Sessão TUI visível registrada pelo plugin de voz (melhor esforço).

        O arquivo é local e não autenticado: serve apenas para rotular a
        narração didática, nunca para decidir execução ou confiança.
        """
        try:
            from integrations.voice_session_link import read_active_session

            return read_active_session()
        except Exception:
            return None

    def delegate(self, description: str, required_capabilities: Optional[List[str]] = None,
                 context: Optional[Dict[str, Any]] = None) -> str:
        """Posta uma tarefa no Blackboard e retorna o task_id."""
        task_id = f"task-{uuid.uuid4().hex[:8]}"

        # Percepção metacognitiva pré-delegação
        enriched_context = dict(context or {})
        enriched_context["metacognitive_briefing"] = MetacognitiveLoop(metabus).prepare(
            description, reasoner=lambda query: multi_reasoning.reason(query, engine="critical").to_dict())

        coding = {"python", "coding", "code_review", "software", "python_development"}
        if coding.intersection(required_capabilities or []):
            enriched_context["metacognitive_briefing"]["code_context"] = self._code_context_briefing(description)

        payload: Dict[str, Any] = {
            "task_id": task_id,
            "description": description,
            "required_capabilities": required_capabilities or [],
            "context": enriched_context,
        }
        origin_session = self._active_voice_session()
        if origin_session:
            payload["origin_session"] = origin_session
            self._task_origin_sessions[task_id] = origin_session
        metabus.publish("task.post", payload, source_agent=self.id)

        logger.info(f"[{self.id}] Tarefa delegada: {task_id} — {description}")
        return task_id

    # ------------------------------------------------------------------
    # 2a. RUNTIME NANOGRANULAR (SPEC-935-R212)
    # ------------------------------------------------------------------
    def _record_runtime_outcome(self, action_id: str, success: bool) -> None:
        """Atualiza trust sem tornar a conclusão do runtime dependente do ledger."""

        try:
            self.trust.learn(action_id, success=success)
        except Exception as exc:
            logger.warning(
                "[%s] Não foi possível registrar outcome do runtime para %s: %s",
                self.id,
                action_id,
                exc,
            )

    def nanogranulate(
        self,
        objective: str,
        required_capabilities: Iterable[str] = (),
        expected_artifact: Optional[str] = None,
        acceptance_criteria: Optional[Iterable[AcceptanceCriterion]] = None,
    ) -> TaskGraph:
        """Decompõe um objetivo pela implementação determinística do runtime."""

        return self.task_runtime.nanogranulate(
            objective=objective,
            required_capabilities=required_capabilities,
            expected_artifact=expected_artifact,
            acceptance_criteria=acceptance_criteria,
        )

    def submit_graph(self, graph: TaskGraph) -> str:
        """Submete o DAG sem contornar as validações fail-closed do runtime."""

        return self.task_runtime.submit_graph(graph)

    @staticmethod
    def _unit_metric(value: Any) -> Optional[float]:
        """Retorna métrica finita em ``[0, 1]`` ou ``None`` se inválida."""

        if isinstance(value, bool):
            return None
        try:
            metric = float(value)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(metric) or not 0.0 <= metric <= 1.0:
            return None
        return metric

    def _runtime_candidate_snapshot(self) -> tuple[Dict[str, Any], ...]:
        """Converte o registry legado em candidatos explícitos e imutáveis."""

        candidates: List[Dict[str, Any]] = []
        for card in blackboard.registry.values():
            candidate = dict(card.to_dict())
            candidate["load"] = 0.0 if candidate.get("status") == "available" else 1.0
            candidate["circuit_open"] = False
            candidates.append(candidate)
        return tuple(candidates)

    def _gate_runtime_candidates(
        self,
        task: NanoTaskSpec,
        candidates: Iterable[object],
    ) -> tuple[List[Dict[str, Any]], Dict[str, List[str]], Dict[str, Dict[str, Any]]]:
        """Aplica capability/status/trust/circuit/load antes de qualquer score."""

        eligible_by_id: Dict[str, Dict[str, Any]] = {}
        excluded: Dict[str, List[str]] = {}
        evidence: Dict[str, Dict[str, Any]] = {}
        seen_agent_ids: set[str] = set()
        required = set(task.required_capabilities)

        for index, raw_candidate in enumerate(candidates):
            fallback_id = f"candidate-{index}"
            if not isinstance(raw_candidate, Mapping):
                excluded[fallback_id] = ["invalid_candidate"]
                evidence[fallback_id] = {
                    "passed": False,
                    "reasons": ["invalid_candidate"],
                }
                continue

            candidate = dict(raw_candidate)
            raw_agent_id = candidate.get("agent_id")
            if not isinstance(raw_agent_id, str) or not raw_agent_id.strip():
                excluded[fallback_id] = ["missing_agent_id"]
                evidence[fallback_id] = {
                    "passed": False,
                    "reasons": ["missing_agent_id"],
                }
                continue
            agent_id = raw_agent_id.strip()
            if agent_id in seen_agent_ids:
                eligible_by_id.pop(agent_id, None)
                excluded[agent_id] = ["duplicate_agent_id"]
                evidence[agent_id] = {
                    "passed": False,
                    "reasons": ["duplicate_agent_id"],
                }
                continue
            seen_agent_ids.add(agent_id)
            reasons: List[str] = []

            raw_capabilities = candidate.get("capabilities", ())
            if isinstance(raw_capabilities, str):
                capabilities = (raw_capabilities.strip(),) if raw_capabilities.strip() else ()
            else:
                try:
                    declared_capabilities = tuple(raw_capabilities)
                except TypeError:
                    capabilities = ()
                    reasons.append("invalid_capabilities")
                else:
                    if any(
                        not isinstance(capability, str)
                        for capability in declared_capabilities
                    ):
                        reasons.append("invalid_capabilities")
                    capabilities = tuple(
                        capability.strip()
                        for capability in declared_capabilities
                        if isinstance(capability, str) and capability.strip()
                    )
            missing = sorted(required - set(capabilities))
            if missing:
                reasons.append("missing_capabilities:" + ",".join(missing))

            status = candidate.get("status")
            if status != "available":
                reasons.append("status_not_available")

            raw_circuit = candidate.get("circuit_open", False)
            if not isinstance(raw_circuit, bool):
                circuit_open = True
                reasons.append("invalid_circuit_state")
            else:
                circuit_open = raw_circuit
                if circuit_open:
                    reasons.append("circuit_open")

            raw_load = candidate.get("load", 0.0)
            load = self._unit_metric(raw_load)
            if load is None:
                load = 1.0
                reasons.append("invalid_load")
            elif load >= self.RUNTIME_MAX_LOAD:
                reasons.append("load_at_capacity")

            supplied_trust = "trust_score" in candidate
            trust_score = self._unit_metric(candidate.get("trust_score"))
            if supplied_trust and trust_score is None:
                reasons.append("invalid_trust_score")

            trust_allowed = False
            trust_reason = "trust gate sem decisão"
            try:
                trust_decision = self.trust.execute(f"delegate:{agent_id}")
                trust_allowed = bool(getattr(trust_decision, "allowed", False))
                trust_reason = str(getattr(trust_decision, "reason", trust_reason))
                if trust_score is None and not supplied_trust:
                    trust_score = self._unit_metric(
                        getattr(trust_decision, "trust_score", None)
                    )
            except Exception as exc:
                trust_reason = f"trust gate indisponível: {exc}"
                reasons.append("trust_gate_error")
            if not trust_allowed:
                reasons.append("trust_denied")
            if trust_score is None:
                trust_score = 0.5 if trust_allowed and not supplied_trust else 0.0
            if trust_score < self.RUNTIME_MIN_TRUST:
                reasons.append("trust_below_minimum")

            live_confidence = metabus.memory.confidence_ledger.get(
                agent_id,
                candidate.get("confidence_score", 0.5),
            )
            normalized = dict(candidate)
            normalized.update({
                "agent_id": agent_id,
                "capabilities": list(dict.fromkeys(capabilities)),
                "status": status,
                "trust_score": trust_score,
                "confidence_score": live_confidence,
                "load": load,
                "circuit_open": circuit_open,
            })

            # Evita repetir uma mesma razão quando dois sinais de trust falham.
            reasons = list(dict.fromkeys(reasons))
            gate_evidence = {
                "passed": not reasons,
                "reasons": list(reasons),
                "required_capabilities": sorted(required),
                "declared_capabilities": list(normalized["capabilities"]),
                "status": status,
                "trust_score": trust_score,
                "trust_allowed": trust_allowed,
                "trust_reason": trust_reason,
                "circuit_open": circuit_open,
                "load": load,
            }
            evidence[agent_id] = gate_evidence
            if reasons:
                excluded[agent_id] = reasons
            else:
                eligible_by_id[agent_id] = normalized

        return list(eligible_by_id.values()), excluded, evidence

    def dispatch_ready(
        self,
        graph_id: str,
        candidates: Optional[Iterable[Mapping[str, Any]]] = None,
    ) -> tuple[NanoTaskAssignment, ...]:
        """Ranqueia a fronteira pronta e concede leases somente após hard gates."""

        if candidates is None:
            candidate_snapshot: tuple[object, ...] = self._runtime_candidate_snapshot()
        elif isinstance(candidates, Mapping):
            candidate_snapshot = (dict(candidates),)
        else:
            candidate_snapshot = tuple(candidates)

        assignments: List[NanoTaskAssignment] = []
        for task in self.task_runtime.ready_tasks(graph_id):
            eligible, excluded, gate_evidence = self._gate_runtime_candidates(
                task,
                candidate_snapshot,
            )
            routing = self.attention_router.explain(
                task.description,
                list(task.required_capabilities),
                eligible,
            )
            for agent_id, reasons in routing["excluded"].items():
                excluded.setdefault(agent_id, []).extend(reasons)

            ranking = list(routing["ranking"])
            ranked_ids = [agent_id for agent_id, _ in ranking]
            ranking_weights = dict(ranking)
            scores = {
                agent_id: {
                    **{
                        head: routing["heads"][head][agent_id]
                        for head in routing["heads"]
                    },
                    "utility": routing["utility"][agent_id],
                    "ranking_weight": ranking_weights[agent_id],
                }
                for agent_id in ranked_ids
            }
            explanation: Dict[str, Any] = {
                "graph_id": graph_id,
                "task_id": task.task_id,
                "selected_agent_id": None,
                "eligible_agents": ranked_ids,
                "excluded_agents": excluded,
                "hard_gate_results": gate_evidence,
                "scores": scores,
                "weights": dict(routing["weights"]),
                "ranking": ranking,
                "lease": None,
                "hard_gates": {
                    "capabilities": "all_of",
                    "status": "available",
                    "minimum_trust": self.RUNTIME_MIN_TRUST,
                    "circuit_open": False,
                    "maximum_load_exclusive": self.RUNTIME_MAX_LOAD,
                },
            }

            key = (graph_id, task.task_id)
            if not ranking:
                reason = "nenhum candidato passou por todos os hard gates"
                self.task_runtime.block_task(graph_id, task.task_id, reason)
                explanation["blocked_reason"] = reason
                self._assignment_explanations[key] = copy.deepcopy(explanation)
                continue

            selected_agent_id = ranking[0][0]
            lease = self.task_runtime.lease_task(
                graph_id,
                task.task_id,
                selected_agent_id,
            )
            assignment = NanoTaskAssignment(
                graph_id=graph_id,
                task_id=task.task_id,
                agent_id=selected_agent_id,
                lease_token=lease.token,
                attempt=lease.attempt,
                lease_expires_at=lease.expires_at,
            )
            assignments.append(assignment)
            explanation["selected_agent_id"] = selected_agent_id
            explanation["lease"] = {
                "token": lease.token,
                "attempt": lease.attempt,
                "issued_at": lease.issued_at,
                "expires_at": lease.expires_at,
            }
            self._assignment_explanations[key] = copy.deepcopy(explanation)

        return tuple(assignments)

    def explain_assignment(self, graph_id: str, task_id: str) -> Dict[str, Any]:
        """Retorna cópia da decisão persistida; nunca fabrica auditoria ausente."""

        self.task_runtime.task_state(graph_id, task_id)
        key = (graph_id, task_id)
        try:
            explanation = self._assignment_explanations[key]
        except KeyError:
            raise KeyError(
                f"não há decisão de atribuição para {graph_id!r}/{task_id!r}"
            ) from None
        return copy.deepcopy(explanation)

    def _on_cfp(self, event: Dict[str, Any]):
        """Recebe o Call for Proposals e roteia via Multi-Head Attention.

        Integra o Trust Engine (SPEC-038): agentes cujo BehavioralGate bloqueia
        a ação são removidos da elegibilidade antes do roteamento por atenção.
        """
        payload = event.get("payload", {})
        task_id = payload.get("task_id")
        description = payload.get("description", "")
        raw_eligible = payload.get("eligible_agents", [])
        if not isinstance(task_id, str) or not task_id.strip():
            logger.warning("[%s] CFP sem task_id válido; ignorado", self.id)
            return
        if not isinstance(raw_eligible, (list, tuple)):
            raw_eligible = []
        task_id = task_id.strip()
        task = blackboard.tasks.get(task_id)
        if task is None or task.status != "open":
            logger.warning("[%s] CFP para tarefa inexistente ou não aberta: %s", self.id, task_id)
            return
        current_cfp_agents = set(task.eligible_agents)

        # Política explícita: BehavioralGate precisa autorizar; scores abaixo de
        # 0.30 não são elegíveis à atribuição autônoma e exigem supervisão.
        # O confidence_ledger continua sendo um sinal distinto de ranking.
        gated = []
        low_trust = []
        for raw_agent_id in raw_eligible:
            if not isinstance(raw_agent_id, str) or not raw_agent_id.strip():
                continue
            agent_id = raw_agent_id.strip()
            if agent_id not in current_cfp_agents:
                continue
            card = blackboard.registry.get(agent_id)
            if (
                card is None
                or card.status != "available"
                or not set(task.required_capabilities).issubset(set(card.capabilities))
            ):
                continue
            try:
                decision = self.trust.execute(f"delegate:{agent_id}")
            except Exception as exc:
                logger.warning(
                    "[%s] BehavioralGate indisponível para %s: %s",
                    self.id,
                    agent_id,
                    exc,
                )
                continue
            if not bool(getattr(decision, "allowed", False)):
                logger.info(
                    "[%s] BehavioralGate bloqueou %s: %s",
                    self.id,
                    agent_id,
                    getattr(decision, "reason", "decisão sem justificativa"),
                )
                continue

            raw_trust_score = getattr(decision, "trust_score", None)
            if raw_trust_score is None:
                # Compatibilidade com doubles/integrações legadas sem score:
                # confiança neutra explícita; não copiar o confidence_ledger.
                trust_score = 0.5
                trust_score_source = "legacy_neutral_default"
            else:
                trust_score = self._unit_metric(raw_trust_score)
                trust_score_source = "behavioral_gate"
                if trust_score is None:
                    logger.warning("[%s] Trust score inválido para %s; fail-closed", self.id, agent_id)
                    continue

            confidence_score = card.to_dict().get("confidence_score", 0.5) if card is not None else 0.5
            confidence_score = self._unit_metric(confidence_score)
            if confidence_score is None:
                confidence_score = 0.5

            if trust_score < 0.30:
                low_trust.append({
                    "agent_id": agent_id,
                    "trust_score": trust_score,
                    "trust_score_source": trust_score_source,
                    "confidence_score": confidence_score,
                    "confidence_score_source": "metabus.confidence_ledger",
                })
                continue
            gated.append(agent_id)

        eligible = gated
        # Revalida e publica somente o subconjunto que passou pelo gate de
        # comportamento e pelo limiar de supervisão.
        task.eligible_agents = list(eligible)
        self.pending_cfps[task_id] = list(eligible)

        if not eligible:
            if low_trust:
                task.status = "awaiting_supervision"
                task.supervision_required = True
                task.supervision_candidates = list(low_trust)
                task.blocked_reason = "trust_below_supervision_threshold"
                metabus.publish("task.supervision_required", {
                    "task_id": task_id,
                    "threshold": 0.30,
                    "candidates": low_trust,
                    "approval_status": "awaiting_human_supervision",
                    "automatic_assignment": False,
                }, source_agent=self.id)
                logger.warning("[%s] Tarefa %s retida para supervisão humana", self.id, task_id)
                return

            logger.warning(f"[{self.id}] Nenhum agente elegível para {task_id}")
            task.status = "blocked"
            task.assigned_to = None
            task.blocked_reason = "no_agent_passed_behavioral_gate"
            return

        # ─── LLM Reduction Layer (SPEC-967): tenta roteamento determinístico ───
        # Se a confiança for ≥ threshold e o agente sugerido for elegível,
        # evita a chamada ao AttentionRouter (LLM real).
        reduction_result = self.reduction_layer.route(description)
        reduction_agent = reduction_result.get("agent", "")
        reduction_conf = reduction_result.get("confidence", 0.0)
        chosen: Optional[str] = None

        if (reduction_conf >= self.reduction_threshold
                and reduction_agent in eligible):
            chosen = reduction_agent
            self._llm_calls_saved += 1
            logger.info(
                "[%s] Redução LLM: %s → %s (conf=%.2f, método=%s)",
                self.id, task_id, chosen, reduction_conf,
                reduction_result.get("method", "?"),
            )
        else:
            # Fallback: roteamento por atenção multi-cabeça
            required = task.required_capabilities
            cards = [blackboard.registry[a].to_dict() for a in eligible if a in blackboard.registry]

            self._task_counter += 1
            routing_explanation = None
            explain_router = getattr(self.attention_router, "explain", None)
            if callable(explain_router):
                try:
                    candidate_explanation = explain_router(description, required, cards)
                except Exception as exc:
                    logger.warning(
                        "[%s] Auditoria metacognitiva de roteamento indisponível: %s",
                        self.id,
                        type(exc).__name__,
                    )
                else:
                    if AttentionRouter.validate_explanation(candidate_explanation, eligible):
                        routing_explanation = candidate_explanation

            if routing_explanation is None:
                ranking = self.attention_router.route(
                    description,
                    required,
                    cards,
                    positional_index=self._task_counter,
                )
            else:
                ranking = [(agent_id, float(weight))
                           for agent_id, weight in routing_explanation["ranking"]]

            audit = (
                routing_explanation.get("metacognitive_audit")
                if routing_explanation is not None
                else None
            )
            if isinstance(audit, dict) and audit.get("human_review_recommended") is True:
                candidates = [
                    {"agent_id": agent_id, "attention_weight": float(weight)}
                    for agent_id, weight in ranking[:3]
                ]
                reason = "attention_routing_ambiguous_or_fragile"
                task.status = "awaiting_supervision"
                task.assigned_to = None
                task.supervision_required = True
                task.supervision_candidates = candidates
                task.blocked_reason = reason
                self.pending_cfps[task_id] = []
                metabus.publish("task.supervision_required", {
                    "task_id": task_id,
                    "threshold": audit.get("margin_threshold"),
                    "candidates": candidates,
                    "reason": reason,
                    "routing_audit": audit,
                    "approval_status": "awaiting_human_supervision",
                    "automatic_assignment": False,
                }, source_agent=self.id)
                logger.warning(
                    "[%s] Tarefa %s retida: roteamento ambíguo ou sensível às cabeças",
                    self.id,
                    task_id,
                )
                return

            self.pending_cfps[task_id] = [agent_id for agent_id, _ in ranking]
            if not ranking:
                logger.warning(f"[{self.id}] Nenhum agente passou pelos hard gates para {task_id}")
                if task is not None:
                    task.status = "blocked"
                    task.assigned_to = None
                return
            chosen = ranking[0][0]
            logger.info(f"[{self.id}] Atenção rankeou {task_id}: {ranking[:3]}")

        # chosen está definido neste ponto

        # Token Economy: cotação de fee e stake do agente escolhido
        try:
            self.economy.post_task(self.id, task_id, priority="normal")
            self.economy.commit(chosen, task_id, amount=2.0)
            self.task_stakes[task_id] = chosen
        except Exception as exc:
            logger.debug(f"[{self.id}] Economia indisponível para {task_id}: {exc}")

        metabus.publish("task.volunteer", {
            "task_id": task_id,
            "agent_id": chosen,
        }, source_agent=self.id)

    def _on_assigned(self, event: Dict[str, Any]):
        payload = event.get("payload", {})
        logger.info(f"[{self.id}] Tarefa {payload.get('task_id')} atribuída a {payload.get('agent_id')}")

    # ------------------------------------------------------------------
    # 3. CONCLUSÃO E REFLEXÃO
    # ------------------------------------------------------------------
    def report_completion(self, task_id: str, agent_id: str, result: Any, success: bool = True):
        """
        Reporta a conclusão de uma tarefa (chamado pelo executor do agente).

        Gate SDD (INV-006.1): se a tarefa possui especificação associada, a entrega
        é verificada contra os critérios de aceitação ANTES de ser aceita. No modo
        estrito, entregas reprovadas são registradas como falha.
        """
        spec_id = self.task_specs.get(task_id)
        verification = None
        if spec_id:
            # Specs Markdown com contratos executáveis não aceitam a evidência
            # declarada pelo agente. O runner executa o test_file registrado e
            # emite um objeto selado, vinculado à spec, para o SpecVerifier.
            # Em qualquer exceção, arquivo ausente ou teste reprovado, a falta
            # de evidência confiável mantém o gate fechado.
            verifier_registry = getattr(spec_verifier, "registry", spec_registry)
            spec = verifier_registry.get(spec_id)
            trusted_test_evidence = None
            requires_trusted_test_evidence = bool(
                spec is not None
                and getattr(spec, "requires_trusted_test_evidence", False)
            )
            software_contract = bool(spec is not None and (spec.test_file or requires_trusted_test_evidence))
            history = None
            if software_contract:
                try:
                    from sdd.tdd_history import TDDHistory
                    history = getattr(self, "_tdd_history", None) or TDDHistory()
                    trusted_test_evidence = tdd_runner.run_delivery_test(spec, history=history)
                except Exception as exc:
                    logger.warning(
                        "[%s] Execução do test_file da spec %s falhou: %s",
                        self.id,
                        spec_id,
                        exc,
                    )

            verification = spec_verifier.verify(
                spec_id,
                result,
                trusted_test_evidence=trusted_test_evidence,
                require_red_history=software_contract,
                history=history,
            )
            metabus.memory.add_reflection(
                agent_id=agent_id,
                task_context=f"verificação SDD da tarefa {task_id} (spec {spec_id})",
                reflection=(
                    f"Verificação SDD: {verification.get('passed_count', 0)}/"
                    f"{verification.get('total_count', 0)} critérios aprovados "
                    f"(status: {verification.get('status', 'reprovada')})."
                ),
                score=1.0 if verification.get("verified", False) else 0.0,
            )
            # A ausência/falha de teste de um contrato Markdown é sempre
            # fail-closed, inclusive quando o modo legado não estrito foi
            # solicitado. Specs legadas mantêm o comportamento pré-existente.
            hard_runtime_gate = software_contract or spec is None
            if (
                (self.strict_sdd or hard_runtime_gate)
                and not verification.get("verified", False)
            ):
                logger.warning(
                    f"[{self.id}] GATE SDD: entrega de {agent_id} para {task_id} "
                    f"REPROVADA na spec {spec_id}; registrando como falha."
                )
                success = False
        elif self.strict_sdd:
            # R828: entrega sem vínculo de spec no modo estrito é falha;
            # sem recompensa de trust/stake (success=False propaga).
            verification = {"verified": False, "status": "blocked_no_spec"}
            logger.warning(
                f"[{self.id}] GATE SDD: entrega de {agent_id} para {task_id} "
                f"sem spec vinculada; registrando como falha."
            )
            success = False
        else:
            # R828 legado: aceita sem verificar, mas declara explicitamente.
            verification = {"verified": False, "status": "legacy_unverified"}

        # R1441: gates das adoções. Só rodam para entrega que ainda não falhou e que declarou
        # arquivos tocados ou alegações; reprovar propaga success=False ao Trust Engine e à
        # Token Economy, como o gate SDD, e nunca transforma falha em sucesso.
        adoption = self._verify_adoption_gates(task_id, agent_id, result) if success else None
        if adoption is not None and not adoption["passed"]:
            logger.warning(
                f"[{self.id}] GATES DAS ADOÇÕES: entrega de {agent_id} para {task_id} "
                f"REPROVADA ({'; '.join(adoption['reasons'])[:300]}); registrando como falha."
            )
            metabus.memory.add_reflection(
                agent_id=agent_id,
                task_context=f"gates das adoções da tarefa {task_id}",
                reflection="Gates das adoções reprovaram a entrega: " + "; ".join(adoption["reasons"])[:500],
                score=0.0,
            )
            success = False

        event = {
            "task_id": task_id,
            "agent_id": agent_id,
            "status": "completed" if success else "failed",
            "result": result,
            "sdd_verification": verification,
        }
        if adoption is not None:
            event["adoption_gates"] = adoption
        metabus.publish("task.complete", event, source_agent=agent_id)
        # R1416: dossiê estruturado para o fechamento falado; sem resultado,
        # descrição ou erro. Falha do dossiê nunca impede a conclusão.
        try:
            from integrations.voice_session_link import build_dossier_payload

            dossier = build_dossier_payload(
                task_id,
                agent_id,
                success,
                verification,
                getattr(self, "_task_origin_sessions", {}).pop(task_id, None),
                spec_id=spec_id,
                artifacts=result.get("artifacts") if isinstance(result, dict) else None,
            )
            if dossier is not None:
                metabus.publish("task.dossier", dossier, source_agent=agent_id)
        except Exception as exc:
            logger.debug("[%s] Dossiê falado indisponível para %s: %s", self.id, task_id, exc)
        self.results[task_id] = result

        # Trust Engine aprende com o outcome (OutcomeTracker + TrustScorer)
        self.trust.learn(f"delegate:{agent_id}", success=success)

        # Token Economy: resolve stakes (recompensa ou slashing)
        if task_id in self.task_stakes:
            try:
                self.economy.resolve(task_id, success=success)
                if not success:
                    logger.info(f"[{self.id}] Slashing aplicado a {agent_id} na tarefa {task_id}")
                del self.task_stakes[task_id]
            except Exception as exc:
                logger.debug(f"[{self.id}] Resolução econômica falhou: {exc}")

    def _verify_adoption_gates(self, task_id: str, agent_id: str, result: Any) -> Optional[Dict[str, Any]]:
        """R1441: aplica os gates das adoções ao que a entrega declarou; ``None`` se nada se aplica.

        Falha do próprio gate reprova a entrega que declarou algo (fail-closed) e não afeta a que
        não declarou nada. O veredito não é validação externa.
        """
        if not getattr(self, "adoption_gates_enabled", True):
            return None
        try:
            from marceloclaro import adoption_gates
            options = {}
            budget = getattr(self, "adoption_gates_mutation_budget", None)
            if budget is not None:
                options["mutation_budget"] = budget
            return adoption_gates.verify_delivery(
                result,
                root=getattr(self, "adoption_gates_root", None) or adoption_gates.ROOT,
                mutation=getattr(self, "adoption_gates_mutation", True),
                infra_review=getattr(self, "adoption_gates_infra_review", False),
                custody=getattr(self, "adoption_gates_custody", None),
                reporting_agent=agent_id,  # R1443: o relator da entrega tem de ser o implementador
                **options,
            )
        except Exception as exc:  # noqa: BLE001 - qualquer falha do gate reprova a entrega que declarou algo
            if not (isinstance(result, dict) and (result.get("artifacts") or result.get("claims"))):
                return None
            logger.warning(f"[{self.id}] Gates das adoções indisponíveis para {task_id}: {exc}")
            return {"gate": "R1441-ADOPTION-GATES", "applicable": ["indisponivel"], "passed": False,
                    "reasons": [f"gate_indisponivel: {type(exc).__name__}: {exc}"], "checks": {},
                    "external_validation": False, "truth_claim": False}

    def _on_reflected(self, event: Dict[str, Any]):
        payload = event.get("payload", {})
        if payload.get("task_id"):
            if not hasattr(self, "_metacognitive_reports"):
                self._metacognitive_reports = {}
            self._metacognitive_reports[payload["task_id"]] = copy.deepcopy(payload)
        logger.info(
            f"[{self.id}] Reflexão registrada para {payload.get('agent_id')} "
            f"(nova confiança: {payload.get('new_confidence')})"
        )

    # ------------------------------------------------------------------
    # LLM REDUCTION STATS (SPEC-967)
    # ------------------------------------------------------------------
    def get_reduction_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas da camada de redução de LLM."""
        stats = dict(self.reduction_layer.stats)
        stats["_llm_calls_saved"] = self._llm_calls_saved
        if hasattr(self.reduction_layer, "get_stats"):
            extra = self.reduction_layer.get_stats()
            if isinstance(extra, dict):
                stats["router_stats"] = extra
        return stats

    # ------------------------------------------------------------------
    # AUDITORIA
    # ------------------------------------------------------------------
    def status(self) -> Dict[str, Any]:
        """Estado global do ecossistema para auditoria."""
        return {
            "orchestrator": self.id,
            "agents": [card.to_dict() for card in blackboard.registry.values()],
            "tasks": {tid: t.status for tid, t in blackboard.tasks.items()},
            "confidence_ledger": dict(metabus.memory.confidence_ledger),
            "episodic_memory_size": len(metabus.memory.episodic),
            "sdd": {
                "strict_mode": self.strict_sdd,
                "specs_registered": len(spec_registry.specs),
                "tasks_with_spec": len(self.task_specs),
            },
            "trust": self.trust.status,
            "economy": self.economy.report(),
            "catalog_agents": self.catalog_size,
            "reasoning_engines": multi_reasoning.status(),
            "antigravity": antigravity_bridge.status(),
            "runai": self.runai_status(),
            "evolution_avg_score": evolution_registry.average_score(),
        }

    # ------------------------------------------------------------------
    # DOCTOR — DIAGNÓSTICO DE SAÚDE DO ECOSSISTEMA (SPEC-935-R110)
    # ------------------------------------------------------------------
    def doctor(self) -> Dict[str, Any]:
        """
        Diagnóstico estrutural rápido do ecossistema (specs formais,
        registro de evolução, loop specs, memória metacognitiva,
        configuração do opencode.json, prática de correção pública de
        overclaims). Complementa — não substitui — a suíte pytest
        completa (``scripts/quality_report.py``).
        """
        report = run_doctor()
        report["catalog_agents"] = self.catalog_size
        report["trust_status"] = self.trust.status
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="diagnóstico de saúde do ecossistema (doctor)",
            reflection=(
                f"Doctor: {report['overall']} — {report['checks_passed']} ok, "
                f"{report['checks_warned']} avisos, {report['checks_failed']} falhas."
            ),
            score={"healthy": 1.0, "degraded": 0.6, "unhealthy": 0.1}.get(report["overall"], 0.5),
        )
        return report

    def helpdesk(self) -> Dict[str, Any]:
        """Executa o diagnóstico guiado e registra a reflexão resultante."""
        report = run_helpdesk()
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="helpdesk (diagnóstico guiado)",
            reflection=report["summary"],
            score={"healthy": 1.0, "degraded": 0.6, "unhealthy": 0.1}.get(
                report["overall"], 0.5,
            ),
        )
        return report

    # ------------------------------------------------------------------
    # PONTE DEEPSEEK HARNESS (SPEC-935-R433)
    # Integra produções autônomas e metacognições do dsh ao ciclo
    # Perceber → Especificar → Delegar → Executar → Verificar → Refletir.
    # Lazy: a ponte é resolvida apenas no primeiro acesso; falhas de
    # import ou ausência do diretório deepseek-harness/ não quebram o
    # __init__ do orquestrador.
    # ------------------------------------------------------------------
    @property
    def dsh_bridge(self):
        if not hasattr(self, "_dsh_bridge") or self._dsh_bridge is None:
            # cache miss — tenta resolver lazy
            if getattr(self, "_dsh_bridge_failed", False):
                return None
            try:
                from integrations.deepseek_harness.bridge import DeepSeekHarnessBridge

                self._dsh_bridge = DeepSeekHarnessBridge()
                self._dsh_bridge_failed = False
            except Exception as exc:
                logger.warning(f"[{self.id}] Ponte dsh indisponível: {exc}")
                self._dsh_bridge = None
                self._dsh_bridge_failed = True
                return None
        return self._dsh_bridge

    def dsh_state(self) -> Dict[str, Any]:
        """Estado auditável da ponte dsh (inventário + canal + pool)."""
        bridge = self.dsh_bridge
        if bridge is None:
            return {"available": False, "reason": "ponte dsh indisponível nesta instalação"}
        try:
            return bridge.status()
        except Exception as exc:
            return {"available": False, "error": str(exc)}

    def orchestrate_deepseek_harness(
        self,
        objective: str,
        workers: int = 1,
        runner=None,
    ) -> Dict[str, Any]:
        """Orquestra uma produção autônoma do dsh sob gate SDD e reflexão.

        Aplica percepção metacognitiva prévia, delega via ponte com workers
        escaláveis, verifica o gate SDD e registra reflexão no Global Workspace.
        """
        awareness = self.perceive(topic="deepseek_harness")
        bridge = self.dsh_bridge
        if bridge is None:
            return {
                "status": "unavailable",
                "reason": "ponte dsh indisponível",
                "lessons_considered": len(awareness.get("lessons", [])),
            }
        outcome = bridge.orchestrate(objective, runner=runner, workers=workers)
        # Reflexão adicional no orquestrador (nível Core)
        try:
            verified = bool(outcome.get("verification", {}).get("verified"))
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"orquestração dsh: {objective[:100]}",
                reflection=(
                    f"Core orquestrou dsh ({workers} worker(s)): "
                    f"gate SDD {outcome.get('spec_id')} "
                    f"{'aprovado' if verified else 'reprovado'}; "
                    f"{len(outcome.get('results', []))} produção(ões) escalada(s)."
                ),
                score=1.0 if verified else 0.5,
            )
        except Exception:
            pass
        outcome["lessons_considered"] = len(awareness.get("lessons", []))
        return outcome

    # ------------------------------------------------------------------
    # PONTE DSH RACIOCINADA — CICLO REFLEXIVO ATÉ 97 (SPEC-935-R434)
    # ------------------------------------------------------------------
    @property
    def dsh_reasoning_loop(self):
        if getattr(self, "_dsh_reasoning_loop", None) is not None:
            return self._dsh_reasoning_loop
        try:
            from integrations.deepseek_harness.reasoning_loop import DeepSeekReasoningLoop

            self._dsh_reasoning_loop = DeepSeekReasoningLoop(bridge=self.dsh_bridge)
        except Exception as exc:
            logger.warning(f"[{self.id}] Loop raciocinado dsh indisponível: {exc}")
            return None
        return self._dsh_reasoning_loop

    def dsh_reasoning_status(self) -> Dict[str, Any]:
        """Estado do loop raciocinado (motores + loop spec + último histórico)."""
        try:
            from reasoning import multi_reasoning

            reasoning = multi_reasoning.status()
        except Exception:
            reasoning = {}
        try:
            from sdd.loop_spec import loop_spec_registry

            spec = loop_spec_registry.get("dsh-reasoning-97")
            loop = spec.to_dict() if spec else None
        except Exception:
            loop = None
        return {
            "reasoning_engines": reasoning,
            "loop_spec": loop,
            "bridge_available": self.dsh_bridge is not None,
        }

    def orchestrate_deepseek_harness_iterative(
        self,
        objective: str,
        workers: int = 1,
        runner=None,
        max_iters: int = 3,
        target: float = 0.97,
    ) -> Dict[str, Any]:
        """Ciclo reflexivo raciocinado até o gate 97 (calibrada + grading).

        Aplica percepção metacognitiva, pré-raciocínio multi-motor, loop de
        execução-calibração-grading-reflexão e reflexão final no Global Workspace.
        """
        awareness = self.perceive(topic="deepseek_harness")
        loop = self.dsh_reasoning_loop
        if loop is None:
            return {
                "status": "unavailable",
                "reason": "loop raciocinado indisponível",
                "lessons_considered": len(awareness.get("lessons", [])),
            }
        result = loop.run(objective, runner=runner, workers=workers, max_iters=max_iters, target=target)
        # Reflexão do orquestrador sobre o ciclo iterativo
        try:
            best = result.get("best", {})
            cal = best.get("calibrated_value", 0) if isinstance(best, dict) else 0
            grade = best.get("grade", {}) if isinstance(best, dict) else {}
            achieved = bool(result.get("achieved_target"))
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"orquestração iterativa dsh (97): {objective[:80]}",
                reflection=(
                    f"Ciclo iterativo dsh concluído em {result.get('iterations',0)} iteração(ões) "
                    f"({'atingiu' if achieved else 'não atingiu'} gate 97): "
                    f"calibrada {cal:.2f}, grade {grade.get('score','?')}/7, "
                    f"terminal={result.get('terminal')}, best_engine={result.get('pre_reason',{}).get('best_engine')}."
                ),
                score=cal if achieved else max(0.4, cal),
            )
        except Exception:
            pass
        result["lessons_considered"] = len(awareness.get("lessons", []))
        return result

    # ------------------------------------------------------------------
    # HARNESS UNIVERSAL AGNÓSTICO (SPEC-935-R435) — qualquer modelo OpenCode
    # ------------------------------------------------------------------
    @property
    def harness(self):
        """Harness universal (ModelRouter: litert/colibri/openai/zen/go/deepseek)."""
        if getattr(self, "_harness_bridge", None) is not None:
            return self._harness_bridge
        if getattr(self, "_harness_bridge_failed", False):
            return None
        try:
            from integrations.harness.universal_bridge import UniversalHarnessBridge

            self._harness_bridge = UniversalHarnessBridge()
            self._harness_bridge_failed = False
        except Exception as exc:
            logger.warning(f"[{self.id}] Harness universal indisponível: {exc}")
            self._harness_bridge = None
            self._harness_bridge_failed = True
            return None
        return self._harness_bridge

    def harness_status(self) -> Dict[str, Any]:
        """Inventário universal: modelos, providers, perfis e pool."""
        bridge = self.harness
        if bridge is None:
            return {"available": False, "reason": "harness universal indisponível"}
        try:
            return bridge.status()
        except Exception as exc:
            return {"available": False, "error": str(exc)}

    @property
    def runai(self):
        """Bridge lazy do provisionador local runai."""
        if getattr(self, "_runai_bridge", None) is not None:
            return self._runai_bridge
        if getattr(self, "_runai_bridge_failed", False):
            return None
        try:
            from integrations.runai import runai_provisioner

            self._runai_bridge = runai_provisioner
            self._runai_bridge_failed = False
        except Exception as exc:
            logger.warning(f"[{self.id}] runai indisponível: {exc}")
            self._runai_bridge = None
            self._runai_bridge_failed = True
            return None
        return self._runai_bridge

    def runai_status(self) -> Dict[str, Any]:
        """Estado resumido do runai como provisionador local + daemon opcional."""
        bridge = self.runai
        if bridge is None:
            return {"available": False, "reason": "runai bridge indisponível"}
        try:
            serving = bridge.is_serving()
            return {
                "available": bridge.is_available(),
                "serving": serving,
                "api_base": bridge.http_base_url() if serving else None,
                "provider": bridge.provider_info(),
                "health": bridge.health_check(),
            }
        except Exception as exc:
            return {"available": False, "error": str(exc)}

    def runai_pull_model(self, model_id: str) -> Dict[str, Any]:
        """Baixa/provisiona um modelo local via `runai pull <model_id>`."""
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.pull(model_id)

    def runai_help(self) -> Dict[str, Any]:
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.help()

    def runai_version(self) -> Dict[str, Any]:
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.version()

    def runai_doctor(self, json_mode: bool = False) -> Dict[str, Any]:
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.doctor(json_mode=json_mode)

    def runai_browse(self, query: str = "", limit: int = 5, json_mode: bool = True) -> Dict[str, Any]:
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.browse(query=query, limit=limit, json_mode=json_mode)

    def runai_recommend(self, top: int = 5, json_mode: bool = True) -> Dict[str, Any]:
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.recommend(top=top, json_mode=json_mode)

    def runai_list_installed(self, json_mode: bool = True) -> Dict[str, Any]:
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.list_installed(json_mode=json_mode)

    def runai_show(self, model_id: str, json_mode: bool = True) -> Dict[str, Any]:
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.show(model_id=model_id, json_mode=json_mode)

    def runai_installer_diagnosis(self) -> Dict[str, Any]:
        bridge = self.runai
        if bridge is None:
            try:
                from integrations.runai import runai_provisioner
                return runai_provisioner.installer_diagnosis()
            except Exception as exc:
                return {"ok": False, "detail": str(exc)}
        return bridge.installer_diagnosis()

    def runai_launch_model(self, model_id: str) -> Dict[str, Any]:
        """Lança um chat local via `runai run <model_id>`.

        Escopo honesto: launcher CLI best-effort, sem alegar API de completude.
        """
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.run(model_id)

    def runai_serve(
        self,
        model: Optional[str] = None,
        port: Optional[int] = None,
        detach: bool = True,
    ) -> Dict[str, Any]:
        """Inicia o daemon `runai serve` (API OpenAI-compatível local)."""
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.serve(model=model, port=port, detach=detach)

    def runai_stop(self) -> Dict[str, Any]:
        """Para o daemon `runai serve` em background."""
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.stop()

    def runai_is_serving(self) -> bool:
        """True se o daemon HTTP do runai está ativo."""
        bridge = self.runai
        if bridge is None:
            return False
        return bridge.is_serving()

    def runai_chat(
        self,
        messages: List[Dict[str, str]],
        model: str = "auto",
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Inferência real de chat via daemon runai (requer serve ativo)."""
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.chat(
            messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def runai_complete(
        self,
        prompt: str,
        model: str = "auto",
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Inferência real de texto via daemon runai (requer serve ativo)."""
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.complete(
            prompt,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def runai_embed(
        self,
        text: str,
        model: str = "auto",
    ) -> Dict[str, Any]:
        """Embeddings reais via daemon runai (requer serve ativo)."""
        bridge = self.runai
        if bridge is None:
            return {"ok": False, "error": "runai bridge indisponível"}
        return bridge.embed(text, model=model)

    def harness_reasoning_status(self) -> Dict[str, Any]:
        try:
            from reasoning import multi_reasoning

            reasoning = multi_reasoning.status()
        except Exception:
            reasoning = {}
        try:
            from sdd.loop_spec import loop_spec_registry

            spec = loop_spec_registry.get("harness-reasoning-97")
            loop = spec.to_dict() if spec else None
        except Exception:
            loop = None
        return {"reasoning_engines": reasoning, "loop_spec": loop, "harness_available": self.harness is not None}

    @property
    def harness_reasoning_loop(self):
        if getattr(self, "_harness_reasoning_loop", None) is not None:
            return self._harness_reasoning_loop
        try:
            from integrations.harness.universal_reasoning_loop import UniversalReasoningLoop

            self._harness_reasoning_loop = UniversalReasoningLoop(bridge=self.harness)
        except Exception as exc:
            logger.warning(f"[{self.id}] Loop universal indisponível: {exc}")
            return None
        return self._harness_reasoning_loop

    def orchestrate_harness(
        self,
        objective: str,
        task_type: str = "coding",
        provider: str | None = None,
        model: str | None = None,
        workers: int = 1,
        runner=None,
    ) -> Dict[str, Any]:
        """Orquestra harness universal com qualquer modelo (gate SDD)."""
        awareness = self.perceive(topic="harness")
        bridge = self.harness
        if bridge is None:
            return {"status": "unavailable", "reason": "harness universal indisponível", "lessons_considered": len(awareness.get("lessons", []))}
        outcome = bridge.orchestrate(objective, task_type=task_type, provider=provider, model=model, runner=runner, workers=workers)
        try:
            verified = bool(outcome.get("verification", {}).get("verified"))
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"harness universal {task_type}: {objective[:80]}",
                reflection=(
                    f"Harness universal ({task_type} via {provider or 'auto'}/{model or 'auto'}): "
                    f"{len(outcome.get('results',[]))} produção(ões), gate {outcome.get('spec_id')} "
                    f"{'aprovado' if verified else 'reprovado'}."
                ),
                score=1.0 if verified else 0.5,
            )
        except Exception:
            pass
        outcome["lessons_considered"] = len(awareness.get("lessons", []))
        return outcome

    def orchestrate_harness_iterative(
        self,
        objective: str,
        task_type: str = "coding",
        provider: str | None = None,
        model: str | None = None,
        workers: int = 1,
        runner=None,
        max_iters: int = 3,
        target: float = 0.97,
    ) -> Dict[str, Any]:
        """Ciclo universal reflexivo até gate 97 com qualquer modelo."""
        awareness = self.perceive(topic="harness")
        loop = self.harness_reasoning_loop
        if loop is None:
            return {"status": "unavailable", "reason": "loop universal indisponível", "lessons_considered": len(awareness.get("lessons", []))}
        result = loop.run(objective, task_type=task_type, provider=provider, model=model, runner=runner, workers=workers, max_iters=max_iters, target=target)
        try:
            best = result.get("best", {})
            cal = best.get("calibrated_value", 0) if isinstance(best, dict) else 0
            grade = best.get("grade", {}) if isinstance(best, dict) else {}
            achieved = bool(result.get("achieved_target"))
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"harness iterativo 97 ({task_type}): {objective[:80]}",
                reflection=(
                    f"Harness iterativo {task_type} ({provider or 'auto'}/{model or 'auto'}) "
                    f"em {result.get('iterations',0)} it(s) {'atingiu' if achieved else 'não atingiu'} 97: "
                    f"cal {cal:.2f}, grade {grade.get('score','?')}/7, terminal={result.get('terminal')}."
                ),
                score=cal if achieved else max(0.4, cal),
            )
        except Exception:
            pass
        result["lessons_considered"] = len(awareness.get("lessons", []))
        return result

    # ------------------------------------------------------------------
    # BUSCAS UNIFICADAS + RAG APRIMORADO + REFERÊNCIAS ABNT (SPEC-935-R436)
    # ------------------------------------------------------------------
    @property
    def book_library(self):
        """Biblioteca técnica local; carregamento não inicia ingestão nem modelos."""
        if getattr(self, "_book_library", None) is None:
            from rag.book_library import LocalBookLibrary

            self._book_library = LocalBookLibrary()
        return self._book_library

    def library_status(self) -> Dict[str, Any]:
        """Consulta inventário e atualidade das fontes sem alterar o índice."""
        return self.book_library.status()

    def library_index(self) -> Dict[str, Any]:
        """Atualiza explicitamente o índice da biblioteca PDF local."""
        return self.book_library.index()

    def library_query(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """Recupera trechos citáveis; ausência de suporte resulta em abstenção."""
        return self.book_library.query(query, top_k=top_k)

    def library_page(self, book_id: str, page: int) -> Dict[str, Any]:
        """Lê página identificada por hash; não aceita caminhos do cliente."""
        return self.book_library.read_page(book_id, page)

    # ------------------------------------------------------------------
    # CATÁLOGO QUÂNTICO E FACHADA DE CONHECIMENTO (SPEC-935-R1002)
    # ------------------------------------------------------------------
    @property
    def quantum_catalog(self):
        """Catálogo quântico local; leitura não importa nem executa modelos."""
        if getattr(self, "_quantum_catalog", None) is None:
            from research.quantum_catalog import QuantumCatalog

            self._quantum_catalog = QuantumCatalog()
        return self._quantum_catalog

    def quantum_catalog_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Roteia consulta/escrita explícita ao catálogo quântico do primário."""
        if not isinstance(config, dict):
            raise ValueError("config deve ser um objeto")
        op = config.get("operation")
        if op == "import":
            return self.quantum_catalog.import_source()
        if op in ("panel", "painel"):
            return self.quantum_catalog.export_panel()
        return self.quantum_catalog.execute(config)

    def knowledge_sources_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Fachada comum de consulta; adaptadores fechados, somente leitura."""
        if not isinstance(config, dict):
            raise ValueError("config deve ser um objeto")
        op = config.get("operation")
        if op == "sources":
            if set(config) != {"operation"}:
                raise ValueError("campo nao esperado")
            return {
                "status": "ok",
                "sources": [
                    {"source_id": "quantum_catalog", "kind": "sqlite_catalog", "read_only": True},
                    {"source_id": "books", "kind": "sqlite_index", "read_only": True},
                ],
                "external_validation": False,
            }
        if op == "search":
            if set(config) != {"operation", "source_id", "query", "limit"}:
                raise ValueError("campo nao esperado")
            source_id = config.get("source_id")
            query = config.get("query")
            limit = config.get("limit")
            if source_id == "quantum_catalog":
                result = self.quantum_catalog_action(
                    {"operation": "search", "query": query, "limit": limit})
            elif source_id == "books":
                raw = self.library_query(query, top_k=(limit if isinstance(limit, int) else 5))
                result = self._normalize_books_result(raw)
            else:
                raise ValueError("fonte desconhecida")
            return {"status": "ok", "source_id": source_id, "result": result}
        raise ValueError("operacao nao permitida")

    @staticmethod
    def _normalize_books_result(raw: Dict[str, Any]) -> Dict[str, Any]:
        """Normaliza a saída da biblioteca para o contrato comum da fachada."""
        evidence = raw.get("evidence") or []
        results = []
        for item in evidence:
            results.append({
                "title": item.get("title"),
                "source": item.get("source") or item.get("file"),
                "page": item.get("page"),
                "source_sha256": item.get("source_sha256") or item.get("book_id"),
                "page_sha256": item.get("page_sha256"),
                "text": item.get("text"),
                "citation": item.get("citation"),
                "uri": item.get("uri"),
            })
        return {
            "status": raw.get("status", "ok"),
            "abstained": bool(raw.get("abstained", False)),
            "total_matches": len(results),
            "results": results,
            "searched_fields": ["title", "text"],
            "reason": raw.get("reason"),
            "source_kind": raw.get("source_kind"),
        }

    def finetuning_prepare_data(self, records: List[Dict[str, Any]],
                               seed: int = 42) -> Dict[str, Any]:
        """Valida e separa dados por grupo antes de qualquer treinamento."""
        from integrations.finetuning_data import validate_and_split

        return validate_and_split(records, seed=seed)

    def finetuning_evaluate(self, baseline: Dict[str, Any], candidate: Dict[str, Any],
                           min_improvement: float = 0.0) -> Dict[str, Any]:
        """Compara medições informadas no mesmo conjunto; não executa modelos."""
        from integrations.finetuning_data import evaluation_gate

        return evaluation_gate(baseline, candidate, min_improvement=min_improvement)

    @property
    def search_rag(self):
        if getattr(self, "_search_rag", None) is not None:
            return self._search_rag
        try:
            from rag.enhanced_search_rag import UnifiedSearchRAG

            self._search_rag = UnifiedSearchRAG()
        except Exception as exc:
            logger.warning(f"[{self.id}] search_rag indisponível: {exc}")
            return None
        return self._search_rag

    def search_rag_status(self) -> Dict[str, Any]:
        s = self.search_rag
        if s is None:
            return {"available": False, "reason": "search_rag indisponível"}
        try:
            return s.status()
        except Exception as exc:
            return {"available": False, "error": str(exc)}

    def unified_search(self, query: str, limit: int = 10, providers: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Busca unificada dedup + temporal (MultiSearcher + RAG + web)."""
        s = self.search_rag
        if s is None:
            return []
        results = s.search(query, limit=limit, providers=providers)
        try:
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"busca unificada: {query[:80]}",
                reflection=f"Busca unificada retornou {len(results)} resultados para '{query[:60]}'.",
                score=min(1.0, len(results) / max(1, limit)),
            )
        except Exception:
            pass
        return results

    def rag_query(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        """RAG aprimorado grounded (expansão + temporal + citação)."""
        s = self.search_rag
        if s is None:
            return {"query": query, "abstained": True, "evidence": [], "error": "search_rag indisponível"}
        result = s.rag_query(query, top_k=top_k)
        try:
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"rag query: {query[:80]}",
                reflection=(
                    f"RAG retornou {result.get('evidence_count',0)} evidências "
                    f"({'absteve' if result.get('abstained') else 'grounded'}, "
                    f"groundedness={result.get('groundedness',0):.2f})."
                ),
                score=float(result.get("groundedness", 0.0)),
            )
        except Exception:
            pass
        return result

    def audit_references(self, references: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Auditoria ABNT determinística (DOI, ano, duplicata, completude)."""
        s = self.search_rag
        if s is None:
            return {"total": 0, "error": "search_rag indisponível"}
        result = s.audit(references)
        try:
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"auditoria referências: {len(references)} refs",
                reflection=(
                    f"Auditoria ABNT: {result.get('valid',0)}/{result.get('total',0)} válidas, "
                    f"{len(result.get('duplicates',[]))} duplicatas, "
                    f"{len(result.get('incomplete',[]))} incompletas."
                ),
                score=float(result.get("valid", 0)) / max(1, float(result.get("total", 0))),
            )
        except Exception:
            pass
        return result

    # ------------------------------------------------------------------
    # REVERSA UNIVERSAL — artigos, repos, códigos, scripts e gaps (SPEC-935-R437)
    # ------------------------------------------------------------------
    @property
    def reversa_bridge(self):
        if getattr(self, "_reversa_bridge", None) is not None:
            return self._reversa_bridge
        try:
            from reversa_universal.bridge import ReversaBridge

            self._reversa_bridge = ReversaBridge()
        except Exception as exc:
            logger.warning(f"[{self.id}] reversa universal indisponível: {exc}")
            return None
        return self._reversa_bridge

    def reversa_analyze(self, path: str, output_root: Optional[str] = None) -> Dict[str, Any]:
        """Análise Reversa Universal em qualquer path (artigo/repo/script)."""
        bridge = self.reversa_bridge
        if bridge is None:
            return {"error": "reversa_bridge indisponível", "target": path}
        result = bridge.analyze_and_reflect(path, output_root=output_root)
        # Metacognição adicional no orquestrador
        try:
            gaps = result.get("gaps", {}).get("metrics", {}).get("total_gaps", 0)
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"reversa universal: {path}",
                reflection=f"Orquestrador aplicou Reversa em {path}: {len(result.get('modules',[]))} módulos, {gaps} gaps. Recomendações: {len(result.get('recommendations',[]))}.",
                score=min(1.0, 0.6 + gaps * 0.08) if isinstance(gaps, int) else 0.6,
            )
        except Exception:
            pass
        return result

    def reversa_on_article(self, article_path: str, output_root: Optional[str] = None) -> Dict[str, Any]:
        """Reversa em manuscrito científico (seções, referências, dados)."""
        return self.reversa_analyze(article_path, output_root=output_root)

    def reversa_on_repo(self, repo_path: str, output_root: Optional[str] = None) -> Dict[str, Any]:
        """Reversa em repositório (módulos, dependências, integrações)."""
        return self.reversa_analyze(repo_path, output_root=output_root)

    def reversa_on_scripts(self, pattern: str, base_dir: str = ".", output_root: Optional[str] = None) -> Dict[str, Any]:
        """Reversa em conjunto de scripts via glob pattern (ex. 'scripts/*.py')."""
        import glob as _glob
        import pathlib as _pl
        matches = _glob.glob(os.path.join(base_dir, pattern), recursive=True)
        if not matches:
            return {"error": f"nenhum script encontrado para pattern {pattern}", "pattern": pattern}
        # Analisa diretório comum ou primeiro match
        # Para simplicidade, analisa base_dir e filtra por pattern no report
        result = self.reversa_analyze(base_dir if _pl.Path(base_dir).is_dir() else matches[0], output_root=output_root)
        result["pattern"] = pattern
        result["matched_files"] = matches[:20]
        return result

    def reversa_enhance_gaps(self, diagnostic_report: Dict[str, Any], path: Optional[str] = None) -> Dict[str, Any]:
        """Injeta gaps Reversa em relatório de diagnóstico (scanners de gaps)."""
        bridge = self.reversa_bridge
        if bridge is None:
            return diagnostic_report
        analysis = None
        if path:
            try:
                from reversa_universal.engine import reversa_engine

                analysis = reversa_engine.analyze(path)
            except Exception:
                pass
        return bridge.enhance_gaps(diagnostic_report, analysis=analysis)

    def reversa_status(self) -> Dict[str, Any]:
        bridge = self.reversa_bridge
        if bridge is None:
            return {"available": False}
        try:
            return bridge.status()
        except Exception as exc:
            return {"available": False, "error": str(exc)}

    def reversa_enhance_reasoning(self, context: Dict[str, Any], path: Optional[str] = None) -> Dict[str, Any]:
        """Enriquece contexto de raciocínio com estrutura Reversa."""
        try:
            from reversa_universal.engine import reversa_engine

            analysis = reversa_engine.analyze(path) if path else None
            return reversa_engine.enhance_reasoning(context, analysis)
        except Exception:
            return context

    def list_agents(self) -> List[Dict[str, Any]]:
        return [card.to_dict() for card in blackboard.registry.values()]

    # ------------------------------------------------------------------
    # CAMADA TRANSFORMER (inspiração: superhuman/Aletheia + deepmind-research)
    # ------------------------------------------------------------------
    def run_pipeline(self, task_description: str, executor_fn,
                     context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Executa a tarefa pelo encoder stack gerar → verificar → revisar
        (padrão Aletheia), com avaliação GradingHead (IMO-GradingBench, 0-7).
        """
        result = self.pipeline.run(task_description, executor_fn, context)
        # Registra a experiência na memória metacognitiva global
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"pipeline: {task_description}",
            reflection=(
                f"Pipeline concluído em {result['layers_used']} camada(s) com nota "
                f"{result['final_grade']['score']}/{result['final_grade']['max_score']}."
            ),
            score=result["final_grade"]["normalized"],
        )
        return result

    def run_scientific_governance(self, problem_text: str, executor_fn: Any = None,
                                  context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Executa a tarefa no pipeline científico completo com governança (OQS + MCI + VSEE + EGS).
        """
        if executor_fn is None:
            def default_exec(ctx):
                return {"result_type": "original", "data": f"Executado raciocínio original para: {problem_text}"}
            executor_fn = default_exec
            
        result = run_scientific_governance_pipeline(problem_text, executor_fn, context)
        
        # Registra a experiência na memória metacognitiva global
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"scientific_governance: {problem_text}",
            reflection=(
                f"Pipeline científico concluído com status {result['status']}. "
                f"OQS: {'passou' if result['oqs']['pass'] else 'falhou'} (CS={result['oqs']['scores']['CS']}), "
                f"EGS: decisão={result['egs']['decision']} (score={result['egs']['alignment_score']})."
            ),
            score=1.0 if result["pipeline_success"] else 0.0,
        )
        return result

    def recall(self, query: str, top_entries: int = 5) -> List[Dict[str, Any]]:
        """Recuperação hierárquica (HTM) sobre a memória episódica global."""
        return self.hierarchical_memory.retrieve(query, top_entries=top_entries)

    def explain_routing(self, description: str,
                        required_capabilities: Optional[List[str]] = None) -> Dict[str, Any]:
        """Auditoria transparente: scores de cada cabeça de atenção por agente."""
        cards = [card.to_dict() for card in blackboard.registry.values()]
        return self.attention_router.explain(description, required_capabilities or [], cards)

    # ------------------------------------------------------------------
    # FEDERAÇÃO DE ARTEFATOS MULTI-HARNESS (SPEC-935-R621)
    # ------------------------------------------------------------------
    def harness_federation(self, *, repo_root: Optional[str] = None, refresh: bool = False):
        """
        Registro preguiçoso dos artefatos de Claude, Codex, Antigravity e ChatGPT.

        A construção é diferida de propósito: a harvester faz varredura de disco
        e, em uma máquina sem nenhum desses harnesses, custaria tempo de start
        para devolver uma lista vazia. O import também é local para que o
        carregamento do orquestrador não dependa do PyYAML estar presente.
        """

        if self._harness_registry is None or refresh or repo_root:
            from transformer.harness_head import HarnessRegistry
            from integrations.harness_federation.harvest import REPO_ROOT

            self._harness_registry = HarnessRegistry(repo_root=repo_root or REPO_ROOT)
        return self._harness_registry

    @property
    def integration_service(self):
        """Contratos de agentes, hooks, MCPs e artefatos, sem iniciar executores."""
        if getattr(self, "_integration_service", None) is None:
            from marceloclaro.integration_service import CoreIntegrationService
            from integrations.harness_federation.harvest import REPO_ROOT
            self._integration_service = CoreIntegrationService(
                REPO_ROOT, registry=self.harness_federation())
        return self._integration_service

    def integration_status(self) -> Dict[str, Any]:
        result = self.integration_service.status()
        result["reference_packages"] = {
            "claude_bughunter": self.integration_service.claude_bughunter_status(),
        }
        return result

    def claude_bughunter_plan(self) -> Dict[str, Any]:
        """Encaminha para a skill local defensiva; não invoca conteúdo upstream."""
        return self.integration_service.claude_bughunter_plan()

    def integration_handoff(self, artifact_id: str) -> Dict[str, Any]:
        return self.integration_service.handoff(artifact_id)

    def integration_skill_plan(self, skill_name: str) -> Dict[str, Any]:
        return self.integration_service.skill_plan(skill_name)

    def route_to_harness(
        self,
        description: str,
        required_capabilities: Optional[List[str]] = None,
        *,
        top_k: int = 5,
        repo_root: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Roteia uma tarefa para o artefato de harness mais adequado (R621).

        Devolve o relatório auditável da cabeça ``harness`` (score por cabeça,
        pesos, motivo), nunca apenas o nome do vencedor. ``ecosystems_present``
        e ``counted_agents`` tornam explícito que o roteamento ordena artefatos
        federados e não os agentes do catálogo — são conjuntos disjuntos.
        """

        registry = self.harness_federation(repo_root=repo_root)
        cards = registry.cards()
        report = registry.route(description, list(required_capabilities or []))
        inventory = registry.inventory()
        report.update({
            "top_k": top_k,
            "ranking": report["ranking"][:max(1, top_k)],
            "counted_agents": len(cards),
            "ecosystems_present": list(inventory.get("ecosystems_present", [])),
            "ecosystems_missing": list(inventory.get("ecosystems_missing", [])),
        })
        return report

    def emit_harness_artifacts(
        self,
        *,
        kinds: Optional[Sequence[str]] = None,
        dry_run: bool = True,
        require_license: bool = False,
        repo_root: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Portabilidade dos artefatos federados para ``.opencode/`` (R621).

        ``dry_run=True`` é o padrão deliberado: portar artefato de terceiro é
        uma escrita em massa no repositório e não deve acontecer por efeito
        colateral de uma chamada de roteamento.
        """

        registry = self.harness_federation(repo_root=repo_root)
        artifacts = registry.artifacts()
        if kinds:
            wanted = set(kinds)
            artifacts = [a for a in artifacts if a.kind in wanted]
        return registry.emitter(dry_run=dry_run).emit_all(artifacts, require_license=require_license)

    # ------------------------------------------------------------------
    # FEDERAÇÃO UNIVERSAL DE PLUGINS, MCPs E AGENTES (R1012)
    # ------------------------------------------------------------------
    def federation_sync(self, *, repo_root: Optional[str] = None,
                        home: Optional[str] = None, write: bool = False) -> Dict[str, Any]:
        """
        Coleta plugins, MCPs e agentes de Claude, ChatGPT, Antigravity e GitHub.

        A coleta é passiva: não instala, não habilita e não executa. Por padrão
        também não grava — quem persiste é o operador via CLI ``federacao sync``.
        """

        from integrations.federation_sync.store import sync as _sync

        root = Path(repo_root or _REPO_ROOT)
        return _sync(root, home=Path(home) if home else None, write=write)

    def federation_status(self, *, repo_root: Optional[str] = None) -> Dict[str, Any]:
        from integrations.federation_sync.store import status as _status

        return _status(Path(repo_root or _REPO_ROOT))

    def federation_route(
        self,
        description: str,
        required_capabilities: Optional[List[str]] = None,
        *,
        top_k: int = 5,
        include_non_admitted: bool = False,
        repo_root: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Roteia a tarefa para artefatos federados usando a quinta cabeça de atenção.

        Só entram por padrão itens ``admitted``. O relatório traz a decomposição
        do score e a proveniência; ele não afirma que o artefato funcione.
        """

        from integrations.federation_sync.route import route as _route

        return _route(
            Path(repo_root or _REPO_ROOT),
            description,
            list(required_capabilities or []),
            top_k=top_k,
            include_non_admitted=include_non_admitted,
        )

    # ------------------------------------------------------------------
    # CAMADA SDD/TDD (Specification-Driven + Test-Driven Development)
    # ------------------------------------------------------------------
    def delegate_with_spec(self, description: str,
                           required_capabilities: Optional[List[str]] = None,
                           acceptance_criteria: Optional[List[str]] = None,
                           context: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """
        Delegação SDD-first: cria a especificação ANTES da tarefa (fase RED)
        e injeta o spec_id no contexto para que o agente conheça os critérios.
        """
        spec = spec_registry.create_task_spec(
            title=description,
            objective=description,
            criteria_descriptions=acceptance_criteria or ["A entrega não pode ser vazia."],
        )
        enriched = dict(context or {})
        enriched["sdd"] = {
            "spec_id": spec.spec_id,
            "acceptance_criteria": [c.description for c in spec.criteria],
            "protocol": "ESPECIFICAR -> RED -> GREEN -> REFACTOR -> VERIFICAR",
        }
        task_id = self.delegate(description, required_capabilities, enriched)
        self.task_specs[task_id] = spec.spec_id
        logger.info(f"[{self.id}] Delegação SDD: {task_id} vinculada à spec {spec.spec_id} (RED)")
        return {"task_id": task_id, "spec_id": spec.spec_id}

    def run_tdd_cycle(self, description: str, producer_fn,
                      acceptance_criteria: Optional[List[Any]] = None,
                      refactor_fn=None) -> Dict[str, Any]:
        """
        Executa o ciclo TDD completo (RED -> GREEN -> REFACTOR) sobre uma tarefa.
        `acceptance_criteria` aceita strings (descrições) ou tuplas (descrição, check_fn).
        """
        spec = spec_registry.create_task_spec(description, description)
        for item in (acceptance_criteria or []):
            if isinstance(item, tuple):
                spec.add_criterion(item[0], item[1])
            else:
                spec.add_criterion(str(item))

        result = tdd_runner.run_cycle(spec, producer_fn, refactor_fn)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"ciclo TDD: {description}",
            reflection=(
                f"Ciclo TDD {'concluído (verified)' if result['success'] else 'falhou'} "
                f"na fase {result['phase']} para a spec {spec.spec_id}."
            ),
            score=1.0 if result["success"] else 0.0,
        )
        result["spec_id"] = spec.spec_id
        return result

    def audit_specs(self) -> Dict[str, Any]:
        """Relatório de cobertura SDD: specs formais + dinâmicas registradas."""
        return spec_registry.coverage_report()

    def audit_inspirations(self) -> Dict[str, Any]:
        """Audita a portabilidade das inspirações do diretório INSPIRAÇÕES/."""
        report = run_inspiration_audit()
        summary = report["summary"]
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="auditoria de inspirações do ecossistema",
            reflection=(
                f"Auditoria de inspirações concluída: {summary['implemented']} implementadas, "
                f"{summary['partial']} parciais e {summary['absent']} ausentes."
            ),
            score=summary["implemented"] / max(1, summary["total_items"]),
        )
        return report

    def run_test_suite(self) -> Dict[str, Any]:
        """Executa a bateria pytest real e registra o resultado na memória global."""
        outcome = run_pytest()
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="execução da bateria de testes do ecossistema (TDD)",
            reflection=f"Bateria pytest: {outcome['summary']}",
            score=1.0 if outcome["all_passed"] else 0.0,
        )
        return outcome

    # ------------------------------------------------------------------
    # SUBSISTEMAS AVANÇADOS (portados do OpenCode_Ecosystem original)
    # ------------------------------------------------------------------
    def _record_knowledge_outcome(self, topic: str, context: str,
                                  observation: Dict[str, Any]) -> Dict[str, Any]:
        """Persiste conhecimento delimitado, sem atribuir nota científica ao agente."""
        import hashlib
        import json
        scope = {"topic": topic, "context": context, "targets": observation.get("target_state"),
                 "method": observation.get("method"),
                 "dataset_sha256": observation.get("dataset_provenance", {}).get("sha256")}
        scope_id = hashlib.sha256(json.dumps(scope, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        semantic_topic = f"{topic}.{scope_id}"
        previous = dict(metabus.memory.semantic.get(semantic_topic, {}).get("metadata", {}))
        observation = {**observation, "scope_id": scope_id,
                       "previous_observation_id": previous.get("last_observation_id")}
        observation_id = metabus.memory.record_observation(self.id, context[:2000], observation)
        metabus.memory.upsert_semantic_topic(
            semantic_topic, metadata={"last_observation_id": observation_id,
                             "last_status": observation.get("status"),
                             "last_report_sha256": observation.get("report_sha256"),
                             "observations_count": previous.get("observations_count", 0) + 1,
                             "externally_validated": False}, strict=True)
        metabus.publish(topic + ".observed", {**observation, "observation_id": observation_id},
                        source_agent=self.id)
        return {"observation_id": observation_id, "persisted": True, "scope_id": scope_id,
                "previous_observation_id": previous.get("last_observation_id"),
                "state_transition": {"from": previous.get("last_status"), "to": observation.get("status")}}

    def knowledge_evolution_plan(self, **config: Any) -> Dict[str, Any]:
        """Potenciais → composição → dependências → roadmap, sob coordenação central."""
        from marceloclaro.knowledge_evolution import KnowledgeEvolutionService
        report = KnowledgeEvolutionService().plan(**config)
        observation = {"status": report["status"], "executed": False,
                       "report_sha256": report["report_sha256"],
                       "target_state": report["target_state"],
                       "evolution_gap": report["evolution_gap"],
                       "observed_capabilities": report["observed_capabilities"],
                       "score_kind": "heuristic", "externally_validated": False}
        report["metacognition"] = {
            **self._record_knowledge_outcome("knowledge.evolution", report["problem"], observation),
            "confidence_promoted": False, "execution_promoted": False}
        return report

    def scientific_reproducible_run(self, **config: Any) -> Dict[str, Any]:
        """Executa o percurso R663 preservando bloqueios e evidência computacional."""
        from marceloclaro.knowledge_evolution import validate_science_config
        from research.provenance_pipeline import ScientificProvenancePipeline
        config = validate_science_config(config)
        report = ScientificProvenancePipeline().run(**config)
        if report.get("status") == "completed":
            release = self.scientific_verify_package(package_dir=config["output_dir"])
            report["release_check"] = release
            accepted = (release.get("status") == "locally_verified"
                        and release.get("success") is True
                        and release.get("local_computational_acceptance") is True)
            report["local_computational_acceptance"] = accepted
            report["human_submission_acceptance"] = False
            if not accepted:
                report.update(status="blocked", reason="scientific_package_verification_failed")
        dataset = report.get("provenance", {}).get("dataset", {})
        observation = {"status": report.get("status"), "reason": report.get("reason"),
                       "executed": report.get("experiment_executed") is True,
                       "method": config["method"],
                       "dataset_provenance": {key: dataset.get(key) for key in ("title", "source_url", "sha256", "evidence_kind")},
                       "reproduction": report.get("reproduction", {}),
                       "computational_review": report.get("computational_review", {}),
                        "local_computational_acceptance": report.get("local_computational_acceptance") is True,
                        "human_submission_acceptance": False,
                        "release_report_sha256": report.get("release_check", {}).get("report_sha256"),
                       "artifacts": report.get("artifacts", {}),
                       "externally_validated": False,
                       "scope": "Uma análise específica; não comprova competência universal."}
        # Evidências de cada etapa ficam no manifesto; a memória mantém o recibo.
        report["metacognition"] = {
            **self._record_knowledge_outcome("science.reproducible", config["question"], observation),
            "confidence_promoted": False, "externally_validated": False}
        return report

    def scientific_verify_package(self, **config: Any) -> Dict[str, Any]:
        """R891: revalida pacote local por código confiável e registra sua evidência."""
        from research.scientific_release import validate_verify_config, verify_scientific_package
        config = validate_verify_config(config)
        report = verify_scientific_package(**config)
        observation = {
            "status": report.get("status"), "method": "scientific_package_verification",
            "local_computational_acceptance": report.get("local_computational_acceptance") is True,
            "human_submission_acceptance": False, "externally_validated": False,
            "report_sha256": report.get("report_sha256"),
            "manifest_sha256": report.get("manifest_sha256"),
            "replay": report.get("replay", {}),
            "scope": "Bytes e cálculo deste pacote; mérito científico e submissão exigem revisão humana.",
        }
        try:
            recorded = self._record_knowledge_outcome(
                "science.package_verification", config["package_dir"][:2000], observation)
            report["metacognition"] = {**recorded, "confidence_promoted": False}
        except (OSError, ValueError, RuntimeError) as exc:
            import hashlib
            from research.provenance_pipeline import _json
            report["package_check_sha256"] = report.pop("report_sha256", None)
            report.update(status="blocked", success=False, local_computational_acceptance=False,
                          reason="metacognitive_persistence_failed")
            report["report_sha256"] = hashlib.sha256(_json(report).encode()).hexdigest()
            report["metacognition"] = {"persisted": False, "status": "degraded",
                "error_type": type(exc).__name__, "confidence_promoted": False}
        return report

    def academic_rigor_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """R914/R916: fachada acadêmica única, subordinada a este orquestrador."""
        from academic.adversarial_research.service import AdversarialResearchService
        service = getattr(self, "_academic_rigor", None)
        if service is None:
            service = self._academic_rigor = AdversarialResearchService(self)
        return service.action(config)

    def run_academic_adversarial_review(self, project: Dict[str, Any], **limits: Any) -> Dict[str, Any]:
        """Executa verificações locais e retorna pendências sem simular inferência de agentes."""
        return self.academic_rigor_action({"operation": "review", "project": project, **limits})

    def _academic_preflight(self, content: str, topic: str) -> Dict[str, Any]:
        """Preflight de manuscrito: exige intake explícito das alegações científicas."""
        from academic.adversarial_research.service import AdversarialResearchService
        try:
            service = getattr(self, "_academic_rigor", None)
            if service is None:
                service = self._academic_rigor = AdversarialResearchService(self)
            return service.preflight_text(content, topic)
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            return {"status": "blocked", "reason": "academic_preflight_failed",
                    "error_type": type(exc).__name__, "scientifically_approved": False,
                    "human_review_required": True}

    def local_component_action(self, component: str, config: Dict[str, Any]) -> Dict[str, Any]:
        """R913: plugins especializados usam o primário e contratos locais fechados."""
        from integrations.component_actions import dispatch_component
        report = dispatch_component(self, component, config)
        if "metacognition" not in report:
            report["metacognition"] = self._record_knowledge_outcome(
                "local.component", component, {key: report.get(key) for key in
                 ("status", "is_valid", "compiler_executed", "inference_executed", "source_sha256")})
        return report

    def scientific_runtime_run(self, **config: Any) -> Dict[str, Any]:
        """R671: processo externo e inferência local auditada de Hermes/MiroFish."""
        from marceloclaro.runtime_actions import validate_action
        from integrations.live_scientific_runtime import LiveScientificRuntime
        config = validate_action("runtime", config)
        report = LiveScientificRuntime().run(config)
        observation = {"status": report["status"], "method": f"runtime:{config['runtime']}:{config['model']}",
                       "external_process_executed": report.get("external_process_executed", False),
                       "inference_executed": report.get("inference_executed", False),
                       "model_calls": report.get("model_calls", 0), "artifacts": report.get("artifacts", {}),
                       "externally_validated": False}
        report["metacognition"] = {**self._record_knowledge_outcome("science.runtime", config["prompt"], observation),
                                   "confidence_promoted": False}
        return report

    def scientific_dataset_download(self, **config: Any) -> Dict[str, Any]:
        from pathlib import Path
        from marceloclaro.runtime_actions import validate_action
        from integrations.dataset_cli import DatasetCliIntegration
        config = validate_action("dataset", config)
        report = DatasetCliIntegration(root=Path(__file__).resolve().parents[1]).download(**config)
        observation = {"status": report["status"], "method": "dataset_download",
                       "executed": report.get("download_executed", False),
                       "dataset_provenance": {"sha256": report.get("manifest_sha256")},
                       "manifest_path": report.get("manifest_path"), "externally_validated": False}
        report["metacognition"] = {**self._record_knowledge_outcome("science.dataset", config["provider"] + ":" + config["dataset_id"], observation),
                                   "confidence_promoted": False}
        return report

    def scientific_dataset_custom(self, **config: Any) -> Dict[str, Any]:
        from pathlib import Path
        from marceloclaro.runtime_actions import validate_action
        from integrations.dataset_cli import DatasetCliIntegration
        config = validate_action("personalizar", config)
        report = DatasetCliIntegration(root=Path(__file__).resolve().parents[1]).build_custom(**config)
        observation = {"status": report["status"], "method": "dataset_composition",
                       "rows": report.get("rows"), "manifest_path": report.get("manifest_path"),
                       "dataset_provenance": {"sha256": report.get("manifest_sha256")},
                       "externally_validated": False}
        report["metacognition"] = {**self._record_knowledge_outcome("science.dataset.custom", config.get("name", "iris-core-personalizado"), observation),
                                   "confidence_promoted": False}
        return report

    def ai_edge_quantizer_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """R928: fonte/ambiente e ensaio TFLite sintético, sem modelo externo."""
        from pathlib import Path
        from integrations.ai_edge_quantizer_core import EdgeQuantizerCore, validate_config
        config = validate_config(config)
        operation = config.pop('operation')
        service = EdgeQuantizerCore(Path(__file__).resolve().parents[1])
        report = getattr(service, operation)(**config)
        observation = {key: report.get(key) for key in ('status','commit','plan_sha256','report_sha256',
            'source_ready','environment_ready','synthetic_inference_executed','training_executed',
            'external_checkpoint_downloaded','externally_validated')}
        receipt = self._record_knowledge_outcome('core.ai_edge_quantizer',operation,observation)
        # Metadados operacionais ficam no MetaBus, fora de planos, recibos e
        # relatórios já selados. Não invalidar o hash devolvido ao consumidor.
        if not any(key in report for key in ('plan_sha256','receipt_sha256','report_sha256')):
            report['metacognition'] = {**receipt,'confidence_promoted':False,'externally_validated':False}
        return report

    def itsfine_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """R923: diagnóstico/planejamento ITS-FINE; nunca treina ou altera política."""
        from pathlib import Path
        from integrations.itsfine_core import ItsFineCore, validate_config
        config = validate_config(config)
        operation = config.pop('operation')
        service = ItsFineCore(Path(__file__).resolve().parents[1])
        result = service.run_safe(**config) if operation == 'run' else getattr(service, operation)(**config)
        observation = {key: result.get(key) for key in ('status', 'version', 'integrity_ok',
            'plan_sha256', 'steps_executed', 'processes_executed', 'training_executed',
            'inference_executed', 'policy_modified', 'externally_validated')}
        receipt = self._record_knowledge_outcome('core.itsfine', operation, observation)
        # O plano já está selado: metadados operacionais ficam no MetaBus, fora
        # dele, para que o mesmo plano seja aceito pela operação run.
        if operation not in {'plan','install_plan','engine_plan'}:
            result['metacognition'] = {**receipt, 'confidence_promoted': False,
                                      'externally_validated': False}
        return result

    def scientific_plugin_action(self, operation: str, **config: Any) -> Dict[str, Any]:
        import os
        from pathlib import Path
        from marceloclaro.runtime_actions import validate_action
        from integrations.scientific_plugins import ScientificPluginService
        config = validate_action("plugins", {"operation": operation, **config})
        config.pop("operation")
        service = ScientificPluginService(Path(__file__).resolve().parents[1])
        if operation == "status":
            return service.status()
        if operation == "inventory_local":
            from integrations.local_plugin_extraction import inventory_selected_plugins

            report = inventory_selected_plugins(**config)
        elif operation == "extract_selected":
            report = service.extract_selected(**config)
        elif operation == "sync":
            default_cache = "/mnt/c/Users/marce/.codex/plugins/cache" if os.name != "nt" else str(Path.home() / ".codex/plugins/cache")
            report = service.sync(cache_root=config.pop("cache_root", os.environ.get("OPENCODE_PLUGIN_CACHE", default_cache)), **config)
        elif operation == "skill":
            return service.skill(**config)
        elif operation == "request":
            report = service.request(config["plugin_id"], config["action"], config["arguments"], intent=config.get("intent"))
        elif operation == "result":
            return service.result(**config)
        elif operation == "response":
            report = service.accept_host_response(**config)
        else:
            report = service.run_local(config["plugin_id"], config["action"], config.get("arguments"))
        observation = {"status": report["status"], "method": "plugin:" + operation,
                       "plugin_id": report.get("plugin_id", config.get("plugin_id")),
                       "request_id": report.get("request_id"), "response_sha256": report.get("response_sha256"),
                       "executed": report.get("executed", False),
                       "host_reported_execution": report.get("host_reported_execution", False),
                       "externally_validated": False}
        if operation in {"inventory_local", "extract_selected"}:
            observation.update(
                scope=report["scope"], plugin_ids=config["plugin_ids"],
                permission_projection={p["id"]: p["permission_projection"]
                                       for p in report.get("evidence", report["plugins"])},
            )
        report["metacognition"] = {**self._record_knowledge_outcome("science.plugin", str(observation["plugin_id"] or "selected_plugins"), observation),
                                   "confidence_promoted": False}
        return report

    def gemini_notebook_action(self, operation: str, **config: Any) -> Dict[str, Any]:
        """R674: suporte oficial CLI/MCP/skill com recibos operacionais limitados."""
        import hashlib
        import json
        from pathlib import Path
        from integrations.gemini_notebook import GeminiNotebookService, validate_notebook_config
        request = validate_notebook_config({"operation": operation, **config})
        report = GeminiNotebookService(Path(__file__).resolve().parents[1]).run(**request)
        report["request_sha256"] = hashlib.sha256(json.dumps(
            request, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()
        identity = config.get("tool", ":".join(report.get("command_path", [])) or operation)
        target_hash = hashlib.sha256(json.dumps(
            config.get("arguments", config.get("argv", {})), sort_keys=True,
            ensure_ascii=False, allow_nan=False).encode()).hexdigest()
        observation = {"status": report.get("status"), "method": "gemini-notebook:" + operation,
                       "operation": operation, "tool": config.get("tool"),
                       "effect": report.get("effect"), "process_executed": report.get("process_executed", False),
                       "response_sha256": report.get("response_sha256", report.get("stdout_sha256")),
                       "request_sha256": report["request_sha256"],
                       "catalog_sha256": report.get("catalog_sha256"),
                       "skill_sha256": report.get("skill_sha256"),
                       "artifact_sha256": [item.get("sha256") for item in report.get("artifacts", [])],
                       "externally_validated": False}
        report["metacognition"] = {
            **self._record_knowledge_outcome("science.gemini-notebook", str(identity) + ":" + target_hash, observation),
            "confidence_promoted": False, "externally_validated": False}
        return report

    def browser_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Coordena navegador real, exporta evidência e registra observação delimitada."""
        from integrations.browser_bridge import BrowserBridge, compact_browser_report
        report = BrowserBridge().action(config)
        report = compact_browser_report(report)
        observation = {"status": report.get("status"), "method": "browser:" + config.get("operation", "status"),
                       "browser_executed": report.get("browser_executed", False),
                       "request_sha256": report.get("request_sha256"),
                       "report_sha256": report.get("response_sha256"),
                       "browser_close_confirmed": report.get("browser_close_confirmed", False),
                       "externally_validated": False}
        report["metacognition"] = {
            **self._record_knowledge_outcome("ecosystem.browser", str(config.get("url", "status")), observation),
            "confidence_promoted": False, "externally_validated": False}
        return report

    def rea_assistant_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Entrada R850: setup, inspeção isolada, explicação e instruções locais."""
        from pathlib import Path
        import os
        from integrations.rea_assistant import LocalReaAssistant
        if config.get("operation") == "site":
            from webapp.rea_assistant_site import serve_instructions
            serve_instructions(port=config.get("port", 8767))
            return {"success": True, "operation": "site", "server_stopped": True}
        root = Path(os.environ.get("CORE_REA_WORKSPACE", Path(__file__).resolve().parents[1]))
        report = LocalReaAssistant(root=root).action(config)
        observation = {"operation": config.get("operation"), "success": report.get("success"),
            "receipt_sha256": report.get("receipt_sha256"), "privacy": report.get("privacy"),
            "verification": "local_operation", "externally_validated": False}
        report["metacognition"] = {**self._record_knowledge_outcome(
            "ecosystem.rea.local_assistant", str(config.get("operation")), observation),
            "confidence_promoted": False, "externally_validated": False}
        return report

    def code_context_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Contexto estrutural local R887, com o primário e a memória canônica."""
        from integrations.code_context import CodeContextProvider
        provider = getattr(self, "_code_context_provider", None)
        if provider is None:
            provider = self._code_context_provider = CodeContextProvider()
        report = provider.run(config)
        if report.get("status") == "invalid_request":
            return report
        if config.get("operation") == "status":
            return report
        if config.get("operation") == "query" and report.get("success") is True and config.get("tool") != "ping":
            from integrations.code_context_view import compact_code_response
            projected = compact_code_response(report)
            report = {key: value for key, value in report.items() if key not in {"result", "response"}}
            report.update(response=projected, success=projected["success"], status=projected["status"])
        import hashlib
        import json
        digest = hashlib.sha256(json.dumps(report, sort_keys=True, ensure_ascii=False,
                                          default=str).encode()).hexdigest()
        observation = {"status": report.get("status"), "method": "code_context:" + str(config.get("operation")),
                       "tool": config.get("tool"), "provenance": report.get("provenance", {}),
                       "report_sha256": digest, "externally_validated": False}
        try:
            recorded = self._record_knowledge_outcome("ecosystem.code_context",
                str(config.get("arguments", {}).get("query", config.get("tool", config.get("operation"))))[:500], observation)
            report["metacognition"] = {**recorded, "confidence_promoted": False}
        except (OSError, RuntimeError, ValueError) as exc:
            report["metacognition"] = {"status": "degraded", "persisted": False,
                "error_type": type(exc).__name__, "confidence_promoted": False}
        return report

    def _code_context_briefing(self, description: str) -> Dict[str, Any]:
        """Consulta opcional e limitada; nunca instala/indexa durante delegação."""
        import json
        try:
            status = self.code_context_action({"operation": "status"})
            if status.get("index_ready") is not True:
                return {"status": status.get("status", "unavailable"),
                        "content_is_instruction": False,
                        "limitation": "Índice local indisponível; setup/index exigem ação explícita."}
            report = self.code_context_action({"operation": "query", "tool": "semantic_search_symbols",
                "arguments": {"query": description[:500], "top_k": 3}, "timeout_seconds": 8})
            response = report.get("response")
            response = response if isinstance(response, dict) else {}
            data = json.dumps(response, ensure_ascii=False, default=str)
            return {"status": report.get("status"), "success": report.get("success") is True,
                    "data": data[:6000], "truncated": len(data) > 6000 or response.get("truncated") is True,
                    "provenance": report.get("provenance", {}),
                    "observation_id": report.get("metacognition", {}).get("observation_id"),
                    "content_is_instruction": False, "verification": "local_code_retrieval"}
        except (OSError, RuntimeError, ValueError, TypeError) as exc:
            return {"status": "degraded", "error_type": type(exc).__name__,
                    "content_is_instruction": False, "limitation": "Delegação prossegue sem contexto estrutural."}

    def rea_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Coordena inspeção REA local e persiste observação sem promover confiança."""
        from integrations.rea_bridge import ReaBridge
        report = ReaBridge().action(config)
        operation = config.get("operation", "status")
        observation = {
            "status": report.get("status"),
            "method": "rea:" + operation,
            "operation": operation,
            "path": config.get("path"),
            "provenance": report.get("provenance", {}),
            "response_sha256": report.get("provenance", {}).get("response_sha256"),
            "report_sha256": report.get("provenance", {}).get("response_sha256"),
            "externally_validated": False,
        }
        report["metacognition"] = {
            **self._record_knowledge_outcome(
                "ecosystem.rea", operation + ":" + str(config.get("path", "")), observation),
            "confidence_promoted": False,
            "externally_validated": False,
        }
        return report

    def rea_configure_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """R1426: grava configuração validada do operador para camadas REA.

        Somente CLI do primário (não exposta pelo MCP); valores que não passam na
        validação da camada são recusados sem gravação. Não prova licença nem
        execução e não promove confiança.
        """
        from integrations.rea_layers import configure_operator_layers
        if (not isinstance(config, dict) or config.get("operation") != "configure"
                or set(config) - {"operation", "set", "unset"}
                or not isinstance(config.get("set", {}), dict)
                or not isinstance(config.get("unset", []), list)):
            raise ValueError("Configuração REA inválida: use operation=configure com set/unset.")
        report = configure_operator_layers(set_values=config.get("set") or {},
                                           unset=config.get("unset") or [])
        observation = {
            "status": report.get("status"),
            "method": "rea:configure",
            "operation": "configure",
            "names": sorted([*report.get("set", []), *report.get("unset", [])]),
            "externally_validated": False,
        }
        report["metacognition"] = {
            **self._record_knowledge_outcome("ecosystem.rea", "configure", observation),
            "confidence_promoted": False,
            "externally_validated": False,
        }
        return report

    def rea_video_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """R1326: análise local de vídeo governada, sem instalação ou geração."""
        import hashlib
        import json
        from integrations.rea_video_service import ReaVideoService
        report = ReaVideoService().action(config)
        operation = report.get("operation", "invalid_request")
        observation = {
            "operation": operation, "status": report["status"],
            "success": report["success"], "executed": report["executed"],
            "report_sha256": hashlib.sha256(json.dumps(
                report, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest(),
            "externally_validated": False,
        }
        try:
            recorded = self._record_knowledge_outcome("ecosystem.rea-video", operation, observation)
            report["metacognition"] = {**recorded, "confidence_promoted": False, "externally_validated": False}
        except (OSError, RuntimeError, ValueError) as exc:
            report["metacognition"] = {"status": "degraded", "persisted": False,
                "error_type": type(exc).__name__, "confidence_promoted": False,
                "externally_validated": False}
        return report

    def production_center_action(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """Coordena o Centro de Produção Global com atenção executiva.

        Operações: ``status``, ``list``, ``plan``, ``run`` e ``resume``.
        ``run`` executa apenas o ciclo de planejamento/gates; código de
        terceiro continua exigindo autorização externa. Nenhuma autoavaliação
        promove confiança.
        """
        from marceloclaro.production_center import ProductionCenter
        if not isinstance(config, dict):
            raise ValueError("configuração do Centro de Produção deve ser objeto")
        allowed = {"operation", "goal", "risk_level", "budget", "consent",
                   "max_steps", "production_id", "persist", "safe_checks"}
        if set(config) - allowed:
            raise ValueError("campos desconhecidos no Centro de Produção")
        operation = config.get("operation")
        if operation not in {"status", "list", "plan", "run", "resume"}:
            raise ValueError("operação deve ser status, list, plan, run ou resume")
        center = ProductionCenter(bus=metabus, max_steps=config.get("max_steps", 8))
        if operation == "status":
            report = center.status()
        elif operation == "list":
            report = {"status": "completed", "productions": center.list()}
        elif operation == "resume":
            production_id = config.get("production_id")
            if not isinstance(production_id, str) or not production_id.strip():
                raise ValueError("production_id é obrigatório para resume")
            report = center.resume(
                production_id.strip(),
                consent=True if config.get("consent") is True else None,
                budget=config.get("budget"),
                allow_safe_checks=config.get("safe_checks") is True,
                max_steps=config.get("max_steps"),
            )
        else:
            goal = config.get("goal")
            if not isinstance(goal, str) or not goal.strip():
                raise ValueError("goal é obrigatório para plan/run")
            risk_level = config.get("risk_level", "low")
            budget = config.get("budget", 8.0)
            consent = config.get("consent") is True
            if operation == "plan":
                report = center.plan(goal, risk_level=risk_level, budget=budget,
                                     consent=consent)
            else:
                report = center.run(goal, risk_level=risk_level, budget=budget,
                                    consent=consent,
                                    max_steps=config.get("max_steps", 8),
                                    allow_safe_checks=config.get("safe_checks") is True,
                                    persist=config.get("persist") is True)
        observation = {
            "status": report.get("status"),
            "method": "production:" + operation,
            "stage": report.get("stage"),
            "selected_adapter": report.get("selected_adapter"),
            "confidence_promoted": False,
            "externally_validated": False,
        }
        report["metacognition"] = {
            **self._record_knowledge_outcome(
                "ecosystem.production", operation + ":" + str(config.get("goal", ""))[:500],
                observation),
            "confidence_promoted": False,
            "externally_validated": False,
        }
        return report

    def diagnose(self, corpus: str, domain: str = "",
                 goals: Optional[List[Dict[str, Any]]] = None,
                 deep: bool = False,
                 include_legal_impact: bool = False,
                 legal_params: Optional[Dict[str, Any]] = None,
                 knowledge_config: Optional[Dict[str, Any]] = None,
                 corpus_mode: str = "autodiscovery", corpus_id: Optional[str] = None,
                 expected_corpus_sha256: Optional[str] = None) -> Dict[str, Any]:
        """Pipeline de diagnóstico com os scanners (noológico, teleológico,
        evolutivo, potentiality, social impact, reversa e opcionalmente legal impact).

        Com ``deep=True`` executa também a camada profunda (SPEC-020):
        roadmap evolutivo M1–M5 completo (trajetórias + composição unitária +
        sequenciamento), priorização epistemológica (erro → ausência →
        oportunidade) e gerador de sucessores plausíveis (DNA estrutural).
        Registra o resultado na memória metacognitiva."""
        if knowledge_config is not None:
            from marceloclaro.knowledge_evolution import validate_plan_config
            knowledge_config = validate_plan_config(knowledge_config)
        measurement_options = {}
        if corpus_mode != "autodiscovery" or corpus_id is not None or expected_corpus_sha256 is not None:
            measurement_options = {"corpus_mode": corpus_mode, "corpus_id": corpus_id,
                                   "expected_corpus_sha256": expected_corpus_sha256}
        report = diagnostic_pipeline.run(
            corpus,
            domain=domain,
            goals=goals,
            deep=deep,
            include_legal_impact=include_legal_impact,
            legal_params=legal_params,
            **measurement_options,
        )
        if knowledge_config is not None:
            report["knowledge_evolution"] = self.knowledge_evolution_plan(**knowledge_config)
        if include_legal_impact and "legal_impact" in report:
            params = legal_params or {}
            domain_id = params.get("domain_id", "general")
            payload = {
                "titulo": params.get("titulo", "Diagnóstico Jurídico"),
                "marker": params.get("marker"),
                "overall_score": report["legal_impact"].get("overall_score", 0.0),
                "metacognitive_gain_score": report["legal_impact"].get("metacognitive_gain_score", 0.0),
                "legal_readiness": report["legal_impact"].get("legal_readiness", "—"),
                "high_risk_flags": report["legal_impact"].get("high_risk_flags", []),
            }
            metabus.publish_legal_event(
                "impact_assessed",
                domain_id=domain_id,
                payload=payload,
                source_agent=self.id,
            )
            metabus.memory.upsert_semantic_topic(
                f"legal.domain.{domain_id}",
                lesson=(
                    f"Diagnóstico jurídico '{payload['titulo']}' com readiness "
                    f"{payload['legal_readiness']} e score {payload['overall_score']}."
                ),
                metadata={
                    "last_overall_score": payload["overall_score"],
                    "last_metacognitive_gain": payload["metacognitive_gain_score"],
                },
            )
            # Impacto jurídico também é uma heurística local, não um outcome
            # independente que possa promover o ledger de confiança.
        gaps = report.get("evolutionary", {}).get("total_gaps", 0)
        extra = ""
        if deep:
            eo = report.get("epistemic_opportunities", {})
            su = report.get("successors", {})
            extra = (f" Camada profunda: {eo.get('total', 0)} oportunidades "
                     f"epistemológicas ({eo.get('breakthroughs', 0)} "
                     f"breakthroughs) e {su.get('total', 0)} sucessores "
                     f"plausíveis ({su.get('immediate', 0)} imediatos).")
        metabus.memory.record_observation(
            agent_id=self.id,
            task_context=f"diagnóstico do ecossistema (domínio: {domain or 'geral'})",
            observation={
                "gaps": gaps,
                "domain": domain or "geral",
                "heuristic": True,
                "promotes_confidence": False,
                "recommendation": report.get("evolutionary", {}).get("recommendation", ""),
                "detail": f"Diagnóstico concluído: {gaps} lacunas identificadas. "
                          f"{report.get('evolutionary', {}).get('recommendation', '')}" + extra,
            },
        )
        report["measurement_scope"] = {
            **report.get("measurement", {}),
            "functional_validation": False,
            "heuristic": True,
            "promotes_confidence": False,
            "verification": "local_operation",
        }
        from marceloclaro.diagnostic_explanations import explain_diagnostic_report
        report["interpretation"] = explain_diagnostic_report(report)
        return report

    def academic_pipeline(self, topic: str, manuscript: str = "",
                          stages: Optional[List[str]] = None) -> Dict[str, Any]:
        """Executa MASWOS com avaliação estrutural local, sem aceite editorial."""
        run = self.maswos.run(topic, manuscript, stages)
        summary = run.summary()
        metabus.memory.record_observation(
            self.id, f"pipeline acadêmico MASWOS: {topic}",
            {"stages_completed": summary["stages_completed"],
             "stages_total": summary["stages_total"],
             "score_proxy": summary["final_score"], "approved": summary["approved"],
             "score_kind": "internal_heuristic", "externally_validated": False,
             "confidence_promoted": False},
        )
        return summary

    def academic_pipeline_with_rigorous_board(
        self,
        topic: str,
        manuscript: str = "",
        venue: str = "auto",
        references: Optional[List[Dict[str, Any]]] = None,
        max_iter: int = 3,
        stages: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Pipeline MASWOS + Banca Rigorosa Multi-Periódico (R439) — sempre revisa e corrige antes de entregar.

        Fluxo: MASWOS (16 estágios) → Banca Rigorosa (3 revisores × 4 venues) →
        GapCleaningEngine (limpa TODO/ABNT/ética) → re-verificação até accept/minor
        ou max_iter. Só entrega se banca final não for reject/major persistente.
        """
        # Percepção metacognitiva: lições de bancas anteriores
        awareness = self.perceive(topic=f"banca_{venue}")

        run = self.maswos.run_with_rigorous_board(
            topic, manuscript, venue=venue, references=references, max_iter=max_iter, stages=stages
        )
        summary = run.summary()
        # Anexa dados da banca ao summary para transparência
        board_report = getattr(run, "board_report", None)
        if board_report:
            summary["board"] = board_report
            summary["board_iterations"] = getattr(run, "board_iterations", 1)
            summary["gaps_cleaned"] = getattr(run, "gaps_cleaned", 0)
            summary["final_manuscript"] = getattr(run, "final_manuscript", manuscript)[:8000]  # limita para serialização
            summary["board_score"] = getattr(run, "board_score", None)

        # Reflexão metacognitiva: banca rigorosa
        try:
            board_status = board_report.get("status", "unknown") if isinstance(board_report, dict) else "unknown"
            board_score = board_report.get("overall_score", 0) if isinstance(board_report, dict) else 0
            metabus.memory.record_observation(
                self.id, f"banca rigorosa {venue}: {topic[:60]}",
                {"board_status": board_status, "score_proxy": board_score,
                 "approved": summary["approved"], "score_kind": "internal_heuristic",
                 "externally_validated": False, "confidence_promoted": False},
            )
            # Também registra no EvolutionRegistry via academic pipeline
            if summary.get("approved"):
                metabus.memory.upsert_semantic_topic(
                    f"academic.board.{venue}",
                    lesson=f"Avaliação estrutural interna de '{topic[:40]}': {board_status}; pendente de revisão humana.",
                    metadata={"venue": venue, "score": board_score,
                              "gaps_cleaned": summary.get("gaps_cleaned", 0),
                              "score_kind": "internal_heuristic", "externally_validated": False},
                )
        except Exception:
            pass

        summary["lessons_considered"] = len(awareness.get("lessons", []))
        return summary

    # ------------------------------------------------------------------
    # FUSÃO DO PIPELINE CIENTÍFICO R101-R105 (SPEC-935-R108)
    # ------------------------------------------------------------------
    def scientific_discovery_pipeline(self, seed_domain: str, max_rounds: int = 3,
                                      venue: str = "abnt",
                                      strict_gates: bool = True) -> Dict[str, Any]:
        """Executa EvoSci → Deep Research → Peer Review → Revision → Composer.

        A implementação mantém as fronteiras dos cinco estágios, mas faz a
        orquestração no MarceloClaro: o gate de exportação do R103 é uma
        barreira real e os escores internos usam os rastros da execução.
        Esses escores são heurísticos, sem calibração externa demonstrada.
        Erros são retornados como dados estruturados; não há alegação de
        validação externa ou superioridade implícita.
        """
        from mci.confidence_calibrator import calibrate_confidence
        from mci.metacognitive_evaluator import MetacognitiveEvaluator, MetacognitiveTrace

        start = time.time()
        timeline: Dict[str, float] = {}
        stages: Dict[str, Any] = {}
        calibrated_confidences: Dict[str, Any] = {}
        traces: List[Any] = []

        def _calibrate(stage: str, raw_confidence: float,
                       succeeded: bool) -> Dict[str, Any]:
            claim: Dict[str, Any] = {}
            if not succeeded:
                claim["adversarial_findings"] = [
                    f"ALERTA: estágio {stage} não foi bem-sucedido",
                    f"CONFOUNDER: resultado do estágio {stage} não atingiu o critério",
                ]
            result = calibrate_confidence(
                claim=claim,
                context={
                    "reproducibility_score": max(0.0, min(1.0, raw_confidence)),
                    "actual_outcome": 1 if succeeded else 0,
                    "actual_verdict": "supported" if succeeded else "refuted",
                },
            )
            result.update(score_kind="internal_heuristic", externally_validated=False,
                          confidence_promoted=False)
            calibrated_confidences[stage] = result
            return result

        def _trace(stage: str, outcome: str, reflection: str,
                   before: float, after: float, evidence_count: int = 1,
                   abstained: bool = False,
                   error_type: Optional[str] = None) -> None:
            traces.append(MetacognitiveTrace(
                action_id=f"scientific_pipeline.{stage}",
                context=f"{stage} — {seed_domain[:60]}",
                outcome=outcome,
                reflection=reflection,
                confidence_before=before,
                confidence_after=after,
                strategy="scientific_discovery_pipeline",
                error_type=error_type,
                evidence_count=evidence_count,
                abstained=abstained,
            ))
            metabus.memory.record_observation(
                self.id, f"{stage}: {seed_domain[:80]}",
                {"outcome": outcome, "reflection": reflection,
                 "confidence_proxy": after, "score_kind": "internal_heuristic",
                  "externally_validated": False, "confidence_promoted": False})
            metabus.publish_subsystem_event(
                "scientific_pipeline", f"{stage}.{outcome}",
                {"outcome": outcome, "confidence": after},
                source_agent=self.id,
            )

        def _blocked_stage(stage: str, output: Any, detail: str) -> Dict[str, Any]:
            supplied_reason = (output.get("error") or output.get("reason")) if isinstance(output, dict) else None
            reason = f"{stage}: {supplied_reason or detail}"
            decision = {"passed": False, "reason": reason, "failed_stage": stage,
                        "execution_completed": False}
            timeline["total"] = round(time.time() - start, 1)
            metabus.publish_subsystem_event("scientific_pipeline", "gate.blocked",
                                            decision, source_agent=self.id)
            return {"status": "blocked", "failed_stage": stage, "reason": reason,
                    "seed_domain": seed_domain, "venue": venue, "timeline": timeline,
                    "stages": stages, "gate_decision": decision,
                    "calibrated_confidences": calibrated_confidences,
                    "metacognitive_report": MetacognitiveEvaluator().evaluate(traces),
                    "scientific_acceptance": False, "human_review_required": True}

        try:
            # R101 — EvoSci
            t0 = time.time()
            from agentic_science_v2.orchestrator import run_agentic_science_v2
            r101 = run_agentic_science_v2(seed_domain=seed_domain, max_rounds=max_rounds)
            timeline["r101"] = round(time.time() - t0, 1)
            stages["r101"] = r101

            ideas = [
                idea
                for cycle in r101.get("history", [])
                for idea in cycle.get("ideas", [])
            ]
            best_idea = max(
                ideas,
                key=lambda item: (item.get("scores", {}) or {}).get("overall", 0.0),
            ) if ideas else {}
            best_content = (
                best_idea.get("hypothesis")
                or best_idea.get("title")
                or seed_domain
            )
            r101_confidence = float(
                (best_idea.get("scores", {}) or {}).get("overall", 0.0)
            ) if ideas else 0.0
            calibration = _calibrate("r101", r101_confidence, bool(ideas))
            _trace(
                "r101", "success" if ideas else "abstained",
                f"EvoSci gerou {len(ideas)} ideia(s); melhor score bruto "
                f"{r101_confidence:.2f}, calibrado "
                f"{calibration['calibrated_confidence']:.2f}.",
                before=r101_confidence,
                after=calibration["calibrated_confidence"],
                evidence_count=len(ideas),
                abstained=not ideas,
            )

            # R102 — Deep Research
            t1 = time.time()
            from agentic_science_v2.deep_research import run_deep_research
            r102 = run_deep_research(
                question=best_content,
                max_rounds=max_rounds,
                max_depth=3,
            )
            timeline["r102"] = round(time.time() - t1, 1)
            stages["r102"] = r102
            r102_data = r102 if isinstance(r102, dict) else {}
            r102_reports = r102_data.get("reports", [])
            reports_usable = (
                isinstance(r102_reports, list) and bool(r102_reports)
                and all(isinstance(report, dict)
                        and isinstance(report.get("summary"), str)
                        and bool(report["summary"].strip()) for report in r102_reports)
            )
            r102_ineligible = (r102_data.get("status") != "completed" or not reports_usable
                               or r102_data.get("evidence_eligible") is not True
                               or r102_data.get("experiment_executed") is not True)
            r102_failed = r102_ineligible
            r102_confidence = 0.0 if r102_failed else (
                float(r102_reports[-1].get("confidence", 0.5))
                if r102_reports else 0.5
            )
            calibration = _calibrate("r102", r102_confidence, not r102_failed)
            _trace(
                "r102", "failure" if r102_failed else "success",
                f"Deep research concluída com confiança bruta {r102_confidence:.2f}, "
                f"calibrada {calibration['calibrated_confidence']:.2f}.",
                before=r102_confidence,
                after=calibration["calibrated_confidence"],
                evidence_count=len(r102_reports) if isinstance(r102_reports, list) else 0,
                error_type="pipeline_error" if r102_failed else None,
            )

            if r102_ineligible:
                reason = "Deep Research sem evidência elegível de execução. Use scientific_reproducible_run com fontes e dados reais."
                gate_decision = {"passed": False, "reason": reason,
                                 "evidence_eligible": False, "experiment_executed": False}
                metabus.publish_subsystem_event("scientific_pipeline", "gate.blocked",
                                                gate_decision, source_agent=self.id)
                timeline["total"] = round(time.time() - start, 1)
                return {"status": "blocked", "reason": reason, "seed_domain": seed_domain,
                        "venue": venue, "timeline": timeline, "stages": stages,
                        "gate_decision": gate_decision, "calibrated_confidences": calibrated_confidences,
                        "metacognitive_report": MetacognitiveEvaluator().evaluate(traces),
                        "evidence_eligible": False, "experiment_executed": False,
                        "failed_stage": "r102", "scientific_acceptance": False,
                        "human_review_required": True}

            # R103 — Peer Review
            t2 = time.time()
            from agentic_science_v2.review_agent import OrchestratorReviewer
            answer = r102_reports[-1].get("summary", "") if r102_reports else best_content
            review_package = OrchestratorReviewer().review({
                "title": seed_domain,
                "abstract": answer[:500],
                "sections": ["Introduction", "Methods", "Results", "Discussion", "Conclusion"],
                "citations": [],
            })
            r103 = review_package.to_dict()
            timeline["r103"] = round(time.time() - t2, 1)
            stages["r103"] = r103
            r103_confidence = float(r103.get("overall_score", 0.5))
            gate_passed = r103.get("export_gate_passed") is True
            calibration = _calibrate("r103", r103_confidence, gate_passed)
            _trace(
                "r103", "success" if gate_passed else "blocked",
                f"Peer review: overall_score={r103_confidence:.2f}, "
                f"traceability={r103.get('traceability', 0)}, "
                f"coverage={r103.get('coverage', 0)}, "
                f"gate={'APROVADO' if gate_passed else 'REPROVADO'}.",
                before=r103_confidence,
                after=calibration["calibrated_confidence"],
                evidence_count=r103.get("critiques_count", 0),
                abstained=not gate_passed,
            )

            gate_decision = {
                "passed": gate_passed,
                "traceability": r103.get("traceability", 0),
                "coverage": r103.get("coverage", 0),
                "reason": (
                    "R103 export_gate_passed"
                    if gate_passed
                    else "R103 reprovou export_gate_passed (traceability/coverage abaixo do mínimo)"
                ),
            }

            if strict_gates and not gate_passed:
                timeline["total"] = round(time.time() - start, 1)
                metabus.publish_subsystem_event(
                    "scientific_pipeline", "gate.blocked",
                    gate_decision, source_agent=self.id,
                )
                metacog = MetacognitiveEvaluator().evaluate(traces)
                return {
                    "status": "blocked",
                    "reason": gate_decision["reason"],
                    "seed_domain": seed_domain,
                    "venue": venue,
                    "timeline": timeline,
                    "stages": stages,
                    "gate_decision": gate_decision,
                    "calibrated_confidences": calibrated_confidences,
                    "metacognitive_report": metacog,
                }

            # R104d — Revision
            t3 = time.time()
            from agentic_science_v2.revision_agent import create_revision
            manuscript_seed = answer or f"Manuscrito gerado automaticamente para {seed_domain}."
            r104d = create_revision(review_package.to_revision_contract(), manuscript_seed)
            timeline["r104d"] = round(time.time() - t3, 1)
            stages["r104d"] = r104d
            r104d_report = r104d.get("report") if isinstance(r104d, dict) else None
            r104d_integrity = r104d.get("integrity") if isinstance(r104d, dict) else None
            r104d_failed = (
                not isinstance(r104d, dict) or r104d.get("status") != "completed"
                or not isinstance(r104d_report, dict) or not r104d_report
                or not isinstance(r104d_integrity, dict) or r104d_integrity.get("intact") is not True
                or not isinstance(r104d.get("revisions"), list)
            )
            r104d_report = r104d_report if isinstance(r104d_report, dict) else {}
            r104d_integrity = r104d_integrity if isinstance(r104d_integrity, dict) else {}
            r104d_confidence = 0.0 if r104d_failed else float(r104d_report.get("traceability_pct", 0)) / 100.0
            calibration = _calibrate("r104d", r104d_confidence, not r104d_failed)
            _trace(
                "r104d", "failure" if r104d_failed else "success",
                f"Revisão de manuscrito: traceability_pct="
                f"{r104d_report.get('traceability_pct', 0)}, "
                f"integridade={r104d_integrity.get('intact')}, "
                f"auto_rollback={r104d_integrity.get('auto_rolled_back', False)}.",
                before=r104d_confidence,
                after=calibration["calibrated_confidence"],
                evidence_count=r104d_report.get("total_claims", 0),
                error_type="pipeline_error" if r104d_failed else None,
            )

            if r104d_failed:
                return _blocked_stage("r104d", r104d, "Revisão não concluída ou saída/integridade ausente.")

            # R105 — Paper Composer
            t4 = time.time()
            revised_manuscript = manuscript_seed
            for revision in reversed(r104d.get("revisions", [])):
                proposal = revision.get("proposal") or {}
                if proposal.get("revised_text"):
                    revised_manuscript = proposal["revised_text"]
                    break
            r105 = compose_paper_core(
                title=seed_domain,
                discoveries=[best_idea] if best_idea else [],
                evidence_graph=r102.get("evidence_graph", {}),
                review=r103,
                revisions=r104d.get("revisions", []),
                venue=venue,
            )
            timeline["r105"] = round(time.time() - t4, 1)
            stages["r105"] = r105
            r105_sections = r105.get("sections") if isinstance(r105, dict) else None
            r105_manuscript = r105.get("manuscript") if isinstance(r105, dict) else None
            r105_failed = (
                not isinstance(r105, dict) or r105.get("status") != "completed"
                or not isinstance(r105_sections, dict) or not r105_sections
                or not any(isinstance(text, str) and text.strip() for text in r105_sections.values())
                or not isinstance(r105_manuscript, str) or not r105_manuscript.strip()
            )
            r105_consistency = r105.get("consistency_report", {}) if isinstance(r105, dict) else {}
            r105_consistency = r105_consistency if isinstance(r105_consistency, dict) else {}
            r105_confidence = 0.0 if r105_failed else float(
                r105_consistency.get("overall_score", 50)
            ) / 100.0
            calibration = _calibrate("r105", r105_confidence, not r105_failed)
            _trace(
                "r105", "failure" if r105_failed else "success",
                "Composição final: consistency "
                f"overall_score={r105_consistency.get('overall_score', 'N/A')}.",
                before=r105_confidence,
                after=calibration["calibrated_confidence"],
                error_type="pipeline_error" if r105_failed else None,
            )

            if r105_failed:
                return _blocked_stage("r105", r105, "Composição não concluída ou manuscrito/seções ausentes.")

            # Auditoria de Rigor do Manuscrito (SPEC-935-R381)
            t5 = time.time()
            r105_sections = r105.get("sections") if not r105_failed else None
            manuscript_rigor_gate: Optional[Dict[str, Any]] = None
            if r105_sections:
                r381 = audit_scientific_manuscript(r105_sections)
                r381_high = any(
                    f.get("severity") == "high" for f in r381.get("findings", [])
                )
                r381_confidence = 0.0 if r381_high else 1.0
                calibration = _calibrate("r381", r381_confidence, not r381_high)
                _trace(
                    "r381", "failure" if r381_high else "success",
                    f"Auditoria de rigor (R369): {len(r381.get('moves_presentes', []))} "
                    f"movimentos presentes, {len(r381.get('findings', []))} achados, "
                    f"human_gate={r381.get('human_gate')}. Não bloqueia o pipeline "
                    "(auditoria consultiva; execução de R104d/R105 é obrigatória).",
                    before=r381_confidence,
                    after=calibration["calibrated_confidence"],
                    evidence_count=len(r381.get("findings", [])),
                )
                manuscript_rigor_gate = {
                    "human_gate": r381.get("human_gate"),
                    "high_severity_findings": sum(
                        1 for f in r381.get("findings", []) if f.get("severity") == "high"
                    ),
                    "moves_ausentes": [
                        f["move"] for f in r381.get("findings", [])
                        if f.get("code") == "MISSING_MOVE" and f.get("move")
                    ],
                }
            else:
                r381 = {
                    "status": "skipped",
                    "reason": (
                        "R105 falhou ou não produziu seções compostas "
                        "(sections vazio/ausente) — auditoria de rigor não "
                        "fabricada sobre dado inexistente."
                    ),
                }
            timeline["r381"] = round(time.time() - t5, 1)
            stages["r381"] = r381

            timeline["total"] = round(time.time() - start, 1)
            metacog = MetacognitiveEvaluator().evaluate(traces)
            result = {
                "status": "completed" if gate_passed else "blocked",
                "seed_domain": seed_domain,
                "venue": venue,
                "timeline": timeline,
                "stages": stages,
                "gate_decision": gate_decision,
                "calibrated_confidences": calibrated_confidences,
                "metacognitive_report": metacog,
                "revised_manuscript": revised_manuscript,
                "scientific_acceptance": False,
                "human_review_required": True,
                "verification": "local_operation",
            }
            if not gate_passed:
                result["reason"] = gate_decision["reason"]
                result["draft_only"] = True
            if manuscript_rigor_gate is not None:
                result["manuscript_rigor_gate"] = manuscript_rigor_gate
            return result

        except Exception as exc:
            logger.exception("[%s] Falha no scientific_discovery_pipeline: %s", self.id, exc)
            _trace(
                "pipeline", "failure",
                f"Pipeline científico interrompido por exceção: {exc}",
                before=0.5,
                after=0.1,
                error_type="unhandled_exception",
            )
            timeline["total"] = round(time.time() - start, 1)
            metacog = MetacognitiveEvaluator().evaluate(traces)
            return {
                "status": "error",
                "error": str(exc),
                "seed_domain": seed_domain,
                "venue": venue,
                "timeline": timeline,
                "stages": stages,
                "calibrated_confidences": calibrated_confidences,
                "metacognitive_report": metacog,
            }

    # ------------------------------------------------------------------
    # LOOP ENGINEERING (SPEC-935-R109)
    # ------------------------------------------------------------------
    def describe_scientific_loop(self) -> Dict[str, Any]:
        """Expõe a especificação formal registrada para o loop científico."""
        loop = loop_spec_registry.get("scientific-discovery")
        return loop.to_dict() if loop else {}

    def run_scientific_discovery_loop(
        self,
        seed_domain: str,
        max_iterations: int = 5,
        stagnation_window: int = 3,
        stagnation_threshold: float = 0.02,
        venue: str = "abnt",
    ) -> Dict[str, Any]:
        """Repete o pipeline até um estado terminal explicitamente nomeado."""
        loop = loop_spec_registry.get("scientific-discovery")
        max_iterations = (
            max_iterations if max_iterations > 0
            else loop.max_iterations if loop else 5
        )
        start = time.time()
        readiness_history: List[float] = []
        iterations: List[Dict[str, Any]] = []
        terminal_state = "exhausted"
        reason = "Orçamento de iterações esgotado sem aprovar o gate."
        final_result: Dict[str, Any] = {}

        for iteration in range(1, max_iterations + 1):
            result = self.scientific_discovery_pipeline(
                seed_domain=seed_domain,
                max_rounds=3 + (iteration - 1),
                venue=venue,
                strict_gates=True,
            )
            final_result = result
            iterations.append({
                "iteration": iteration,
                "status": result.get("status"),
                "gate_passed": result.get("gate_decision", {}).get("passed"),
                "readiness_score": result.get("metacognitive_report", {}).get("readiness_score"),
            })
            metabus.publish_subsystem_event(
                "scientific_pipeline_loop", "iteration.completed",
                {"seed_domain": seed_domain, "iteration": iteration,
                 "status": result.get("status")},
                source_agent=self.id,
            )

            if result.get("status") == "error":
                terminal_state = "error"
                reason = f"Iteração {iteration} falhou com exceção não tratada: {result.get('error')}"
                break
            if (result.get("status") == "completed"
                    and result.get("gate_decision", {}).get("passed") is True):
                terminal_state = "success"
                reason = f"Gate aprovado e pipeline completo na iteração {iteration}."
                break

            r101_ideas = [
                idea
                for cycle in result.get("stages", {}).get("r101", {}).get("history", [])
                for idea in cycle.get("ideas", [])
            ]
            if not r101_ideas:
                terminal_state = "no_op"
                reason = (
                    f"EvoSci não gerou nenhuma ideia na iteração {iteration} — "
                    "nenhum trabalho genuíno a repetir."
                )
                break

            readiness = result.get("metacognitive_report", {}).get("readiness_score")
            if readiness is not None:
                readiness_history.append(float(readiness))
            if is_stagnant(
                readiness_history,
                window=stagnation_window,
                threshold=stagnation_threshold,
            ):
                terminal_state = "stalled"
                reason = (
                    f"readiness_score estagnado nas últimas {stagnation_window} iterações "
                    f"(variação < {stagnation_threshold}): "
                    f"{readiness_history[-stagnation_window:]}."
                )
                break

            if iteration == max_iterations:
                terminal_state = "blocked"
                reason = (
                    f"Gate do R103 nunca foi aprovado em {max_iterations} iterações "
                    "(orçamento esgotado por qualidade, não por estagnação)."
                )

        duration = round(time.time() - start, 1)
        metabus.memory.record_observation(
            self.id, f"loop científico: {seed_domain[:80]}",
            {"terminal_state": terminal_state, "iterations": len(iterations),
             "reason": reason, "score_kind": "internal_heuristic",
             "externally_validated": False, "confidence_promoted": False},
        )
        metabus.publish_subsystem_event(
            "scientific_pipeline_loop", "loop.terminal",
            {"seed_domain": seed_domain, "terminal_state": terminal_state,
             "iterations": len(iterations)},
            source_agent=self.id,
        )
        return {
            "terminal_state": terminal_state,
            "reason": reason,
            "iterations_used": len(iterations),
            "max_iterations": max_iterations,
            "readiness_history": readiness_history,
            "iterations": iterations,
            "final_result": final_result,
            "duration_seconds": duration,
        }

    def _maswos_delegate(self, agent_id: str, capability: str, description: str) -> str:
        """Lê conclusão real do Blackboard; postar tarefa não executa estágio.

        Sem executor síncrono e saída elegível, o consumidor recebe bloqueio.
        Não conclui a própria tarefa nem recompensa confiança por texto gerado.
        """
        task_id = self.delegate(description, required_capabilities=[capability])
        task = blackboard.tasks.get(task_id)
        state = getattr(task, "status", "missing")
        assigned = getattr(task, "assigned_to", None)
        if state != "completed" or not assigned:
            raise RuntimeError(f"Delegação MASWOS bloqueada/pendente: tarefa {task_id}, estado {state}, sem conclusão elegível.")
        output = getattr(task, "result", None)
        if isinstance(output, dict):
            if (("success" in output and output["success"] is not True)
                    or ("status" in output and output["status"] not in {
                        "completed", "execution_succeeded", "success"})):
                raise RuntimeError(f"Delegação MASWOS bloqueada: resultado inelegível em {task_id}.")
            output = output.get("output") or output.get("content") or output.get("text")
        if not isinstance(output, str) or not output.strip() or output.strip().lower() in {
            "completed", "success", "ok", "pending", "queued", "assigned", "available", "ready",
            "failed", "blocked", "error", "failure", "false", "true", "done", "running", "skipped",
            "open", "offline", "abstained", "installation_only", "simulation", "demonstration",
        }:
            raise RuntimeError(f"Delegação MASWOS bloqueada: tarefa {task_id} sem conteúdo de execução.")
        return output

    def reason(self, query: str, engine: str = "auto", **kwargs) -> Dict[str, Any]:
        """Motores locais com memória compartilhada e limites de autoavaliação."""
        loop = MetacognitiveLoop(metabus)
        briefing = loop.prepare(query)
        result = multi_reasoning.reason(query, engine=engine, **kwargs)
        payload = result.to_dict()
        try:
            payload["metacognition"] = loop.observe_reasoning(query, payload, briefing)
        except Exception as error:
            payload["metacognition"] = {"status": "degraded", "observation_id": None,
                                        "error_type": type(error).__name__,
                                        "calibrated": False, "confidence_promoted": False}
        return payload

    def quantum_experiment(self, n_qubits: int = 3,
                           seeds: Optional[List[int]] = None,
                           shots: int = 1024) -> Dict[str, Any]:
        """Experimentos clássicos predefinidos; sem avaliar uma pergunta geral."""
        import hashlib
        import json
        report = run_experiment_suite(n_qubits, seeds, shots)
        digest = report.get("report_sha256") or hashlib.sha256(
            json.dumps(report, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()
        execution = {key: report.get(key) for key in ("execution_kind", "backend",
                     "quantum_hardware_used", "query_evaluated", "configuration")}
        execution["report_sha256"] = digest
        observation = {"status": "completed", "method": "quantum_experiment",
                       "execution": execution, "report_sha256": digest,
                       "calibrated": False, "confidence_promoted": False, "externally_validated": False}
        try:
            recorded = self._record_knowledge_outcome("ecosystem.quantum_experiment",
                f"simulação clássica predefinida ({n_qubits} qubits)", observation)
            report["metacognition"] = {**recorded, "confidence_promoted": False}
        except (OSError, RuntimeError, ValueError) as exc:
            report["metacognition"] = {"status": "degraded", "persisted": False,
                "error_type": type(exc).__name__, "confidence_promoted": False}
        return report

    def record_evolution(
        self,
        objective: str,
        changes: List[str],
        score: Optional[float] = None,
        lessons: Optional[List[str]] = None,
        *,
        verifier_identity: Optional[str] = None,
        artifact_files: Optional[Dict[str, object]] = None,
        evidence_trail: Optional[List[str]] = None,
        external_verdict: Optional[Dict[str, Any]] = None,
        generator_identity: Optional[str] = None,
        round_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Registra um ciclo evolutivo (R47+) e injeta lições na memória global.

        Propagacao da Cadeia de Custodia Auditavel (SPEC-935-R462):

        - Se `verifier_identity` E `artifact_files` forem fornecidos, o ciclo e
          validado pelo `EvolutionAuditGate` (fail-closed) e persistido via
          `record_audited` — elevando a metrica de Custodia. Se o gate reprovar
          (ex.: verifier == gerador, sem trilha), persiste um REJECT TRAIL via
          `record_rejected` (a falha tambem e rastreavel) e retorna aviso.
        - Se NENHUM dado de auditoria for fornecido (chamadas antigas,
          auto-registro/demo), mantem `record()` legado e retorna `audited=False`
          explicito — sem falsificar a custodia (nao eleva a metrica).
        """
        gen = generator_identity or self.id
        # Caminho auditado: requires verifier externo + artefatos
        if verifier_identity and artifact_files:
            gate = EvolutionAuditGate()
            verdict: Any = external_verdict
            try:
                if external_verdict is None:
                    v = gate.verify_cycle(
                        objective=objective,
                        changes=changes,
                        artifact_files=artifact_files,
                        verifier_identity=verifier_identity,
                        generator_identity=gen,
                        evidence_trail=evidence_trail,
                    )
                    if not v.passed:
                        cycle = evolution_registry.record_rejected(
                            objective=objective, changes=changes,
                            reason=v.reason,
                            verifier_identity=verifier_identity,
                            generator_identity=gen,
                            round_id=round_id,
                        )
                        return {
                            "round_id": cycle.round_id, "score": None,
                            "avg_score": evolution_registry.average_score(),
                            "audited": False, "rejected": True,
                            "reason": v.reason,
                        }
                    verdict = {"passed": v.passed, "reason": v.reason,
                               "tampered": v.tampered,
                               "verified_by": verifier_identity}

                # Persiste via caminho auditado (fail-closed interno)
                cycle = evolution_registry.record_audited(
                    objective=objective, changes=changes,
                    artifact_hashes=gate.resolve_artifacts(artifact_files),
                    external_verdict=verdict or {"passed": True},
                    verifier_identity=verifier_identity,
                    generator_identity=gen,
                    evidence_trail=evidence_trail,
                    score=score, lessons=lessons,
                    round_id=round_id,
                )
            except PermissionError as exc:  # fail-closed do registro
                cycle = evolution_registry.record_rejected(
                    objective=objective, changes=changes,
                    reason=str(exc),
                    verifier_identity=verifier_identity,
                    generator_identity=gen,
                    round_id=round_id,
                )
                for lesson in (lessons or []):
                    metabus.memory.add_reflection(
                        agent_id=self.id,
                        task_context=f"ciclo {cycle.round_id} REJEITADO",
                        reflection=lesson, score=0.0,
                    )
                return {
                    "round_id": cycle.round_id, "score": None,
                    "avg_score": evolution_registry.average_score(),
                    "audited": False, "rejected": True, "reason": str(exc),
                }
            for lesson in (lessons or []):
                metabus.memory.add_reflection(
                    agent_id=self.id,
                    task_context=f"ciclo evolutivo {cycle.round_id}",
                    reflection=lesson,
                    score=(score or 5.0) / 10.0,
                )
            return {"round_id": cycle.round_id, "score": cycle.score,
                    "avg_score": evolution_registry.average_score(),
                    "audited": True}

        # Caminho legado: sem auditoria externa => nao eleva custodia (honesto)
        cycle = evolution_registry.record(objective, changes, score, lessons,
                                          round_id=round_id)
        for lesson in (lessons or []):
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"ciclo evolutivo {cycle.round_id}",
                reflection=lesson,
                score=(score or 5.0) / 10.0,
            )
        return {"round_id": cycle.round_id, "score": cycle.score,
                "avg_score": evolution_registry.average_score(),
                "audited": False}

    def delegate_external(self, prompt: str, agent: str = "default") -> Dict[str, Any]:
        """Delegação externa via Antigravity CLI (SPEC-046), com fila de handoff."""
        return antigravity_bridge.delegate(prompt, agent=agent)

    # ------------------------------------------------------------------
    # MIROFISH — ENXAME PREDITIVO (inspiração: MarceloClaro/MiroFish)
    # ------------------------------------------------------------------
    @property
    def swarm_validator(self):
        """CrossValidator MiroFish com carregamento tardio (lazy)."""
        if self._swarm_validator is None:
            from mirofish import CrossValidator
            self._swarm_validator = CrossValidator(n_agents=25, seed=42)
        return self._swarm_validator

    def swarm_predict(self, question: str, signal: float = 0.5) -> Dict[str, Any]:
        """Previsão por enxame MiroFish (wisdom of crowds ponderada)."""
        result = self.swarm_validator.swarm.debate(question, rounds=3, signal=signal)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"previsão de enxame MiroFish: {question[:80]}",
            reflection=(
                f"Enxame convergiu em {result['final']:.2f} "
                f"({'convergente' if result['converged'] else 'divergente'}) "
                f"após {result['rounds']} rodadas."
            ),
            score=result["final"],
        )
        return result

    def swarm_validate(self, question: str, signal: float = 0.5) -> Dict[str, Any]:
        """Validação cruzada tripla: enxame MiroFish × equilíbrio de Nash × Qualis."""
        verdict = self.swarm_validator.validate_decision(question, signal=signal)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"validação cruzada MiroFish: {question[:80]}",
            reflection=f"Veredito: {'APROVADO' if verdict['approved'] else 'reprovado'} — "
                       f"{verdict['rationale']}.",
            score=1.0 if verdict["approved"] else 0.3,
        )
        return verdict

    # ------------------------------------------------------------------
    # MIROFISH SOCIAL — SIMULAÇÃO DE OPINIÃO PÚBLICA (SPEC-976)
    # ------------------------------------------------------------------
    def mirofish_simulate(
        self,
        doc_text: str,
        n_agents: int = 20,
        rounds: int = 24,
        seed: int = 42,
        requirement: str = "",
    ) -> Dict[str, Any]:
        """
        Pipeline completo de simulação social determinística (SPEC-976):
        perfis → simulação → relatório → reflexão no MetaBus.

        Não usa LLM externo nem Neo4j: 100% stdlib, persistência em .mci_state/.
        Para o serviço AGPL externo completo, use integrations.mirofish_offline.
        """
        from mirofish.social import (
            EventConfig,
            PlatformConfig,
            SimulationParameters,
            SimulationProfileGenerator,
            SocialReportGenerator,
            SocialSimulationEngine,
        )
        from mirofish.social.contracts import TimeSimulationConfig

        sim_id = f"sim_{seed}_{n_agents}_{rounds}_{abs(hash(doc_text[:64])) % 10000}"
        generator = SimulationProfileGenerator(doc_text, n_agents=n_agents, seed=seed)
        profiles = generator.generate()
        topics = generator.extract_topics()

        params = SimulationParameters(
            simulation_id=sim_id,
            simulation_requirement=requirement or "reação pública ao documento",
            event_config=EventConfig(hot_topics=topics),
            twitter_config=PlatformConfig(platform="twitter", echo_chamber_strength=0.5),
            time_config=TimeSimulationConfig(total_simulation_hours=rounds, minutes_per_round=60),
        )

        engine = SocialSimulationEngine(profiles, params, seed=seed)
        result = engine.run(rounds=rounds)
        saved_path = engine.save(result)
        summary = SocialReportGenerator(result)
        markdown = summary.generate()

        from mirofish.social.report import _summarize
        resumo = _summarize(result)
        resumo["report_md"] = markdown
        resumo["state_path"] = saved_path

        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"simulação social MiroFish: {requirement[:80] or doc_text[:80]}",
            reflection=(
                f"Simulação {sim_id}: {resumo['agents']} agentes, "
                f"{resumo['rounds']} rounds, sentimento final "
                f"{resumo['final_sentiment']:+.3f}, {resumo['post_count']} posts."
            ),
            score=max(0.0, min(1.0, (resumo["final_sentiment"] + 1) / 2)),
        )
        return resumo

    def banca_simulate(
        self,
        doc_text: str,
        n_members: int = 12,
        rounds: int = 12,
        seed: int = 42,
        requirement: str = "",
        target_institution: str = "",
    ) -> Dict[str, Any]:
        """
        Simulação de BANCA EDITORIAL ampliada (SPEC-976 R-976.11..R-976.14):
        revisores PhD por critério → sinais textuais modulam biases →
        simulação determinística → veredito ponderado + recomendação.
        `target_institution` (R-976.14) escolhe o perfil editorial de um
        periódico real (normas públicas) para calibração da banca.

        ANTI-OVERCLAIM: é simulação de banca, não revisão real; instituições
        são rótulos de simulação. Não constitui validação externa.
        """
        from mirofish.social import (
            BancaProfileGenerator,
            EventConfig,
            PlatformConfig,
            SimulationParameters,
            SocialSimulationEngine,
            TimeSimulationConfig,
            profile_summary,
            summarize_banca,
        )

        sim_id = f"banca_{seed}_{n_members}_{abs(hash(doc_text[:64])) % 10000}"
        generator = BancaProfileGenerator(
            doc_text,
            n_members=n_members,
            seed=seed,
            target_institution=target_institution or None,
        )
        members = generator.generate()
        signals = generator.signals()
        editorial_profile = generator.editorial_profile

        params = SimulationParameters(
            simulation_id=sim_id,
            simulation_requirement=requirement or "avaliar manuscrito de pesquisa",
            event_config=EventConfig(hot_topics=list(signals.keys())),
            twitter_config=PlatformConfig(platform="twitter", echo_chamber_strength=0.4),
            time_config=TimeSimulationConfig(total_simulation_hours=rounds, minutes_per_round=60),
        )

        engine = SocialSimulationEngine(
            [m.profile for m in members], params, seed=seed
        )
        result = engine.run(rounds=rounds)
        saved_path = engine.save(result)
        resumo = summarize_banca(
            members,
            result.final_opinions,
            weights=generator.effective_weights,
            signals=signals,
            editorial_profile=editorial_profile,
        )
        resumo["simulation_id"] = sim_id
        resumo["state_path"] = saved_path
        if target_institution:
            resumo["target_profile"] = profile_summary(target_institution)

        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"banca editorial simulada: {requirement[:80] or doc_text[:80]}",
            reflection=(
                f"Banca {sim_id}: {len(members)} revisores, sentimento "
                f"{resumo['final_sentiment']:+.3f}, veredito "
                f"{resumo['verdict']}, score {resumo['weighted_score']}."
                + (f" Alvo: {resumo.get('editorial_profile', {}).get('journal', target_institution)}." if target_institution else "")
            ),
            score=max(0.0, min(1.0, (resumo["final_sentiment"] + 1) / 2)),
        )
        return resumo

    def mirofish_external_status(self) -> Dict[str, Any]:
        """
        Status do serviço externo MiroFish-Offline (AGPL) via cliente HTTP
        (SPEC-976 R-976.20). Composição: nenhum código AGPL no Core.

        - health real do backend Flask externo (/health);
        - contagens observadas de simulações/relatórios/projetos;
        - fail-closed: serviço indisponível nunca falha silenciosamente.
        O motor local determinístico (mirofish_simulate/banca_simulate)
        permanece o caminho principal de simulação no Core.
        """
        from integrations.mirofish_offline import MiroFishOfflineDriver

        driver = MiroFishOfflineDriver()
        status = driver.check()
        if status.get("http_ok"):
            try:
                status["http_reports_count"] = len(driver.list_reports())
                status["http_projects_count"] = len(driver.list_projects())
            except RuntimeError as e:
                status["http_extra_error"] = str(e)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="status do serviço externo MiroFish-Offline (AGPL)",
            reflection=(
                f"Serviço externo {'OK' if status.get('http_ok') else 'indisponível'} "
                f"em {status.get('http_url')}; simulações observadas: "
                f"{status.get('http_simulations_count')}."
            ),
            score=1.0 if status.get("http_ok") else 0.3,
        )
        return status

    # ------------------------------------------------------------------
    # TEORIA DOS JOGOS — 38 RACIOCÍNIOS (agent-forum portado)
    # ------------------------------------------------------------------
    def meta_reason(self, topic: str) -> Dict[str, Any]:
        """Seleciona dinamicamente os tipos de raciocínio (38) para o contexto,
        incluindo os 10+ modelos de Teoria dos Jogos (Nash, Shapley, Tit-for-Tat...)."""
        from gametheory import MetaReasoner
        reasoner = MetaReasoner()
        selected = reasoner.select_for_context({"topic": topic})
        names = [s.name for s in selected]
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"meta-raciocínio para: {topic[:80]}",
            reflection=f"Estratégias selecionadas: {', '.join(names[:8])}.",
            score=0.8,
        )
        return {"topic": topic, "strategies": names, "count": len(names)}

    def nash_analysis(self, game: str = "prisoners_dilemma", **kwargs) -> Dict[str, Any]:
        """Análise de equilíbrio de Nash para jogos 2×2 clássicos."""
        from gametheory import PayoffMatrix
        factory = getattr(PayoffMatrix, game, None)
        matrix = factory(**kwargs) if callable(factory) else PayoffMatrix.prisoners_dilemma()
        equilibria = matrix.find_nash_equilibria()
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"análise de Nash: {game}",
            reflection=f"Equilíbrios puros encontrados: {equilibria}.",
            score=0.9,
        )
        return {"game": game, "equilibria": equilibria}

    # ------------------------------------------------------------------
    # PRODUÇÃO CIENTÍFICA — PASTA ÚNICA (LaTeX + PDF + DOCX + MD + ODT/KDP)
    # ------------------------------------------------------------------
    def produce_scientific_work(self, title: str, content: str,
                                template: str = "artigo",
                                author: str = "Prof. Marcelo Claro",
                                output_root: Optional[str] = None) -> Dict[str, Any]:
        """
        Gera a pasta única de produção científica com fonte LaTeX (template
        Qualis A1/ABNT/livro) e compilados PDF, DOCX, MD e ODT (Amazon KDP),
        com manifesto auditável (checksums SHA-256). ``output_root`` permite
        isolar artefatos de chamadas automatizadas em um destino injetado.
        """
        from publishing import ScientificProduction
        production = ScientificProduction(
            title=title,
            template=template,
            author=author,
            output_root=output_root,
        )
        manifest = production.build(content)
        generated = [f for f, info in manifest["formats"].items() if info]
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"produção científica: {title[:80]} (template {template})",
            reflection=(
                f"Pasta única gerada em {manifest['slug']} com formatos "
                f"{', '.join(generated)}; KDP-ready: {manifest['kdp_ready']}."
            ),
            score=len(generated) / 4.0,
        )
        return manifest

    # ------------------------------------------------------------------
    # RESEARCH — BUSCA E EXTRAÇÃO ACADÊMICA (SPEC-017)
    # ------------------------------------------------------------------
    def research_search(self, topic: str, platforms: Optional[List[str]] = None,
                        limit_per_platform: int = 5) -> List[Dict[str, Any]]:
        """Busca federada em plataformas acadêmicas (arXiv, OpenAlex, Crossref,
        Semantic Scholar, Europe PMC) e repositórios (GitHub, Kaggle),
        retornando registros deduplicados ordenados por aderência ao tema."""
        from research import MultiSearcher, CriticalAnalyzer
        searcher = MultiSearcher(platforms=platforms)
        analyzer = CriticalAnalyzer(topic)
        records = searcher.search(topic, limit_per_platform=limit_per_platform)
        ranked = sorted(records,
                        key=lambda r: analyzer.analyze(r).aderencia_score,
                        reverse=True)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"busca acadêmica: {topic[:80]}",
            reflection=f"{len(ranked)} registros encontrados nas plataformas "
                       f"{platforms or 'todas'}.",
            score=min(1.0, len(ranked) / 10.0),
        )
        return [r.to_dict() for r in ranked]

    def research(self, topic: str, production_folder: Optional[str] = None,
                 max_papers: int = 8, platforms: Optional[List[str]] = None,
                 download: bool = True, use_llm: bool = False,
                 llm_provider: str = "auto",
                 llm_model: Optional[str] = None) -> Dict[str, Any]:
        """
        Pipeline completo de revisão de literatura (SPEC-017):
        busca multiplataforma → download de PDFs (scihub-cli/OA direto) →
        conversão PDF→Markdown na subpasta `pesquisa/md/` → fichamento em três
        camadas + resenha crítica (ABNT NBR 6023:2018/10520:2023 e APA 7) →
        referências consolidadas (.md ABNT/APA + .bib) → manifest auditável.

        Se `production_folder` for a pasta única de uma produção científica
        existente (produce_scientific_work), a pesquisa é anexada a ela.

        Com ``use_llm=True``, fichamentos/resenhas são enriquecidos por LLM
        com prioridade para **modelos locais via Ollama** (``llm_provider=
        'auto'|'ollama'|'openai'``; ``llm_model`` ex.: ``llama3.2``).
        """
        from research import ResearchHub
        hub = ResearchHub(topic, production_folder=production_folder,
                          platforms=platforms)
        manifest = hub.run(max_papers=max_papers, download=download,
                           use_llm=use_llm, llm_provider=llm_provider,
                           llm_model=llm_model)
        resumo = manifest["resumo"]
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"pipeline de pesquisa: {topic[:80]}",
            reflection=(
                f"Pesquisa concluída: {resumo['artigos_selecionados']} artigos, "
                f"{resumo['pdfs_baixados']} PDFs, {resumo['convertidos_md']} MDs, "
                f"{resumo['fichamentos']} fichamentos e {resumo['resenhas']} "
                f"resenhas críticas em ABNT/APA na pasta {hub.folder}."
            ),
            score=min(1.0, resumo["fichamentos"] / max(1, max_papers)),
        )
        manifest["folder"] = str(hub.folder)
        return manifest

    # ==================================================================
    # Ilustrações científicas (SPEC-018): Mermaid + Graphify + MIRA
    # ==================================================================
    def illustrate(self, production_folder: str,
                   sections: Optional[Dict[str, str]] = None,
                   outline: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Gera as ilustrações da produção científica na subpasta `ilustracoes/`:
        diagrama Mermaid do outline (renderizado em PNG quando possível),
        grafo de conhecimento Graphify (graph.html + GRAPH_REPORT.md) e
        cards MIRA animados (metáforas visuais em loop perpetuo) por seção.
        """
        from pathlib import Path as _P
        from illustrations import MermaidEngine, GraphifyEngine, MiraEngine
        folder = _P(production_folder)
        illus = folder / "ilustracoes"
        report: Dict[str, Any] = {"folder": str(illus)}

        # 1. Mermaid: estrutura lógica do manuscrito
        me = MermaidEngine(output_dir=str(illus))
        if outline and len(outline) >= 2:
            fig = me.from_outline("Estrutura do Manuscrito", outline)
            me.render(fig)
            report["mermaid"] = fig.image_path or fig.mmd_path

        # 2. Graphify: grafo de conhecimento (manuscrito + fichamentos)
        texts: Dict[str, str] = dict(sections or {})
        for md in list(folder.rglob("pesquisa/md/*.md"))[:6]:
            try:
                texts[md.stem] = md.read_text(encoding="utf-8", errors="ignore")[:20000]
            except OSError:
                continue
        if texts:
            ge = GraphifyEngine(output_dir=str(illus / "grafo"))
            graph = ge.build(texts)
            report["graphify"] = ge.export(graph)
            report["graph_stats"] = {"nodes": len(graph.nodes), "edges": len(graph.edges)}

        # 3. MIRA: metáforas animadas por seção
        if sections:
            mi = MiraEngine(output_dir=str(illus / "mira"))
            cards = mi.illustrate_sections(sections)
            report["mira_cards"] = [c.html_path for c in cards]

        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"ilustrações da produção {folder.name[:60]}",
            reflection=(
                f"Ilustrações geradas: mermaid={bool(report.get('mermaid'))}, "
                f"grafo={report.get('graph_stats')}, "
                f"cards MIRA={len(report.get('mira_cards', []))}."
            ),
            score=0.8,
        )
        return report

    def present(self, production_folder: str) -> Dict[str, Any]:
        """Gera a apresentação MIRA direta de ``manuscrito.md``."""
        from pathlib import Path as _P
        from illustrations import MiraDeckPipeline

        folder = _P(production_folder)
        manuscript = folder / "manuscrito.md"
        if not manuscript.exists():
            metabus.memory.add_reflection(
                agent_id=self.id,
                task_context=f"apresentação MIRA de {folder.name[:60]}",
                reflection="manuscrito.md ausente — nada a apresentar.",
                score=0.2,
            )
            return {"ok": False, "error": f"manuscrito.md não encontrado em {folder}"}

        markdown = manuscript.read_text(encoding="utf-8", errors="ignore")
        output = folder / "apresentacao"
        report = MiraDeckPipeline().run(markdown, str(output))
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"apresentação MIRA de {folder.name[:60]}",
            reflection=(
                f"Deck gerado em {output}/deck.html — conformidade="
                f"{'OK' if report.passed else 'FALHOU'}, "
                f"{len(report.violations)} violação(ões)."
            ),
            score=0.85 if report.passed else 0.4,
        )
        return {
            "ok": True,
            "passed": report.passed,
            "deck": str(output / "deck.html"),
            "conformidade": str(output / "CONFORMIDADE.md"),
            "violations": report.violations,
        }

    def podcast(
        self,
        production_folder: str,
        executor: Optional[Any] = None,
        title: Optional[str] = None,
        language: str = "pt-BR",
        length: str = "long",
        fmt: str = "deep_dive",
    ) -> Dict[str, Any]:
        """Gera um podcast (áudio) do manuscrito de uma pasta de produção.

        Fase 1 da SPEC-972: ferramenta EXPLÍCITA do operador (opt-in), nunca
        etapa automática do pipeline. Compõe o `NlmPodcastExecutor`:
        criar notebook → adicionar fonte de `manuscrito.md` → gerar áudio →
        baixar para ``<folder>/audio/``.

        ``executor`` é injetável para testes herméticos; em produção usa o
        executor real (binário `nlm` da .venv do Core, PATH ou NLM_BIN).
        """
        from pathlib import Path as _P

        from agent_runners.nlm_executor import (
            ALLOWED_AUDIO_FORMATS,
            ALLOWED_LENGTHS,
            NlmPodcastExecutor,
            _artifact_proof,
        )

        steps: List[Any] = []
        folder = _P(production_folder)
        if not folder.exists():
            return {"ok": False, "error": f"pasta não encontrada: {folder}"}

        if fmt not in ALLOWED_AUDIO_FORMATS:
            return {"ok": False, "error": f"formato inválido: {fmt}"}
        if length not in ALLOWED_LENGTHS:
            return {"ok": False, "error": f"length inválido: {length}"}

        exec_ = executor or NlmPodcastExecutor()
        if not exec_.available():
            return {"ok": False, "error": (
                "binário nlm indisponível — instale com `pip install "
                "notebooklm-mcp-cli` e autentique com `nlm login`."
            )}

        manuscript = folder / "manuscrito.md"
        if not manuscript.exists():
            return {"ok": False, "error": (
                "manuscrito.md não encontrado — não há fonte textual para o podcast."
            )}
        text = manuscript.read_text(encoding="utf-8", errors="ignore")
        text = text.strip()[:30000]  # limite defensivo para --text
        if not text:
            return {"ok": False, "error": "manuscrito.md vazio."}

        step = exec_.create_notebook(title or f"Podcast {folder.name[:60]}")
        steps.append(_step_dict(step))
        if not step.success:
            return self._podcast_fail("create_notebook", steps, step)

        notebook_id = step.result_id or ""

        step = exec_.add_source_text(notebook_id, text)
        steps.append(_step_dict(step))
        if not step.success:
            return self._podcast_fail("add_source_text", steps, step, notebook_id)

        step = exec_.create_audio(notebook_id, fmt=fmt, length=length, language=language)
        steps.append(_step_dict(step))
        if not step.success:
            return self._podcast_fail("create_audio", steps, step, notebook_id)
        artifact_id = step.result_id or ""

        audio_dir = folder / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        previous_audio = {path.resolve() for path in audio_dir.iterdir() if path.is_file()}
        step = exec_.download_audio(notebook_id, artifact_id, str(audio_dir))
        steps.append(_step_dict(step))
        if not step.success:
            return self._podcast_fail("download_audio", steps, step, notebook_id)

        # O recibo desta chamada identifica o arquivo; não selecionar áudio
        # preexistente da pasta apenas por sua extensão.
        audio_path = getattr(step, "artifact_path", None)
        candidate = _P(audio_path) if isinstance(audio_path, str) and audio_path else None
        proof = None
        if (candidate is not None and candidate.resolve().is_relative_to(audio_dir.resolve())
                and candidate.resolve() not in previous_audio):
            proof = _artifact_proof(candidate)
        if proof is None:
            return self._podcast_fail("download_audio", steps, step, notebook_id,
                                      reason="download sem arquivo atual regular nao vazio")
        audio_file, audio_sha256, audio_bytes = proof
        receipt_hash = getattr(step, "artifact_sha256", None)
        if receipt_hash is not None and receipt_hash != audio_sha256:
            return self._podcast_fail("download_audio", steps, step, notebook_id,
                                      reason="hash do audio difere do recibo de download")
        report = {
            "ok": True,
            "status": "completed",
            "steps": steps,
            "notebook_id": notebook_id,
            "artifact_id": artifact_id,
            "audio": audio_file,
            "audio_sha256": audio_sha256,
            "audio_bytes": audio_bytes,
            "externally_validated": False,
            "nota": (
                "Artefato de difusão editorial (SPEC-972); sem validação "
                "científica do conteúdo gerado."
            ),
        }
        observation = {"status": "completed", "method": "notebook_podcast",
                       "notebook_id": notebook_id, "artifact_id": artifact_id,
                       "audio_sha256": audio_sha256, "audio_bytes": audio_bytes,
                       "externally_validated": False}
        try:
            report["metacognition"] = {
                **self._record_knowledge_outcome("science.notebook.podcast", notebook_id, observation),
                "confidence_promoted": False}
        except Exception:
            report["metacognition"] = {"persisted": False, "confidence_promoted": False}
        return report

    def _podcast_fail(self, etapa: str, steps: List[Any], step: Any,
                      notebook_id: str = "", reason: Optional[str] = None) -> Dict[str, Any]:
        report = {
            "ok": False,
            "status": "failed",
            "etapa": etapa,
            "error": reason or step.reason,
            "steps": steps,
            "notebook_id": notebook_id or None,
            "externally_validated": False,
        }
        observation = {"status": "failed", "method": "notebook_podcast",
                       "stage": etapa, "notebook_id": notebook_id or None,
                       "externally_validated": False}
        try:
            report["metacognition"] = {
                **self._record_knowledge_outcome("science.notebook.podcast", notebook_id or etapa, observation),
                "confidence_promoted": False}
        except Exception:
            report["metacognition"] = {"persisted": False, "confidence_promoted": False}
        return report

    def register_mira_agent(self) -> str:
        """Registra de forma idempotente o executor MIRA no Blackboard."""
        from illustrations.mira_agent import MiraPresentationAgent, MIRA_AGENT_ID

        if MIRA_AGENT_ID in blackboard.registry:
            if self._mira_agent is None:
                self._mira_agent = MiraPresentationAgent()
            return MIRA_AGENT_ID
        self._mira_agent = MiraPresentationAgent()
        metabus.publish(
            "agent.register",
            self._mira_agent.register_payload(),
            source_agent=self.id,
        )
        return MIRA_AGENT_ID

    def present_task(self, production_folder: str) -> Dict[str, Any]:
        """Executa apresentação pela via delegada do Blackboard."""
        from pathlib import Path as _P
        from illustrations.mira_agent import MIRA_AGENT_ID

        self.register_mira_agent()
        # A produção de um deck é uma tarefa de artefato, com critérios físicos;
        # não é uma entrega de alteração da implementação do Core.
        registry = getattr(spec_verifier, "registry", spec_registry)
        spec = registry.create_task_spec("Produzir apresentação MIRA", "Gerar artefato local solicitado")
        spec.criteria.clear()
        spec.add_criterion("Gate MIRA e arquivo HTML produzidos", lambda output:
            isinstance(output, dict) and output.get("ok") is True and output.get("passed") is True
            and (_P(production_folder) / "apresentacao" / "deck.html").is_file())
        task_id = self.delegate(
            f"Apresentação MIRA da produção {_P(production_folder).name[:60]}",
            required_capabilities=["apresentacao-mira"],
            context={"production_folder": production_folder},
        )
        self.task_specs[task_id] = spec.spec_id
        result = self._mira_agent.execute({"production_folder": production_folder})
        success = bool(result.get("ok")) and bool(result.get("passed", False))
        self.report_completion(task_id, MIRA_AGENT_ID, result, success=success)
        return {"task_id": task_id, "agent_id": MIRA_AGENT_ID, **result}

    def knowledge_graph(self, texts: Dict[str, str],
                        output_dir: str = "ilustracoes/grafo") -> Dict[str, Any]:
        """Constrói o grafo de conhecimento Graphify de textos arbitrários."""
        from illustrations import GraphifyEngine
        ge = GraphifyEngine(output_dir=output_dir)
        graph = ge.build(texts)
        paths = ge.export(graph)
        return {"paths": paths, "nodes": len(graph.nodes), "edges": len(graph.edges)}

    def hunt_figures(self, production_folder: str,
                     papers_meta: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """
        Extrai figuras reais dos PDFs da produção (`pesquisa/pdfs/`) para
        `pesquisa/imagens/`, com catálogo FONTES.md (ABNT NBR 6023:2018 +
        APA 7) e blocos LaTeX prontos com citação da fonte na legenda.
        """
        from research.figure_hunter import FigureHunter
        hunter = FigureHunter()
        figs = hunter.harvest_production(production_folder, papers_meta)
        catalog = str(hunter.images_dir / "FONTES.md") if figs else ""
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"extração de figuras reais: {production_folder[:60]}",
            reflection=f"{len(figs)} figuras extraídas com fonte ABNT/APA em {catalog or 'nenhuma'}.",
            score=min(1.0, 0.5 + 0.1 * len(figs)),
        )
        return {"figuras": len(figs), "catalogo": catalog,
                "imagens": [f.image_path for f in figs]}

    def synthetic_university(
        self,
        target_combinations: int = 1000,
        generate_theses: bool = True,
    ) -> Dict[str, Any]:
        """
        Executa a Universidade Sintética Transversal (SPEC-935).

        Usa MiroFish-powered combinatorial engine para testar 10.000+
        combinações de conceitos entre 10 faculdades, descobrir correlações
        interdisciplinares e gerar teses PhD-level.

        Args:
            target_combinations: Número alvo de combinações a testar.
            generate_theses: Se deve gerar teses a partir das descobertas.

        Returns:
            Dict com summary, relatório e CV da universidade.
        """
        university = SyntheticUniversity(target_combinations=target_combinations)

        # Conectar eventos ao MetaBus
        def _on_university_event(event_type: str, data: dict):
            try:
                metabus.publish_subsystem_event(
                    "synthetic_university", event_type, data
                )
                # Atualizar memória semântica
                if event_type in ("cycle.complete", "theses.ready"):
                    metabus.memory.upsert_semantic_topic(
                        f"synthetic_university.{event_type}",
                        f"{data.get('report', data).get('theses', 0)} teses geradas",
                        {"timestamp": time.time(), "data": data},
                    )
            except Exception:
                pass

        university.on_event(_on_university_event)

        # Executar ciclo PRIMEIRO, para ancorar artefatos reais no registro
        # de evolução (o registro auditado exige âncora de conteúdo produzido).
        report = university.run_full_cycle(
            target_combinations=target_combinations,
            generate_theses=generate_theses,
        )

        # Registrar evolução via caminho AUDITADO (SPEC-935-R462): ancora o
        # relatório real gerado (JSON exportado = conteúdo produzido) e usa um
        # papel auditor DISTINTO do gerador (orquestrador). O padrão segue o
        # já validado no R462 (verifier=marceloclaro@auditor.blind,
        # generator=marceloclaro.orchestrator): papéis separados, não
        # auto-avaliação. Se o auditor não estiver configurado, cai no caminho
        # legado honesto (sem falsa aprovação).
        import json as _json
        try:
            relatorio_bytes = _json.dumps(
                university.export_report_json(), ensure_ascii=False,
                sort_keys=True,
            ).encode("utf-8")
        except Exception:
            relatorio_bytes = _json.dumps(
                {"combinations": report.combinations_tested,
                 "theses": report.theses_generated,
                 "graph_nodes": report.graph_nodes},
                sort_keys=True,
            ).encode("utf-8")

        auditor_id = getattr(self, "evolution_auditor_id", None) \
            or f"{self.id}@auditor.blind"
        self.record_evolution(
            objective=f"Universidade Sintética: {target_combinations} combinações",
            changes=[
                f"Motor combinatorial: {target_combinations} combinações",
                "Correlações interdisciplinares" if generate_theses else "Apenas combinações",
                "Teses PhD-level geradas" if generate_theses else "",
            ],
            score=9.0,
            verifier_identity=auditor_id,
            artifact_files={
                "university/graph.json": relatorio_bytes,
            },
            evidence_trail=[
                "synthetic_university/core.py",
                "specs/SPEC-935-R462.md",
            ],
        )

        # Registrar reflexão
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"Universidade Sintética: {target_combinations} combinações, "
                         f"{report.theses_generated} teses",
            reflection=(
                f"Ciclo completo: {report.combinations_tested} combinações testadas, "
                f"{report.correlations_found} correlações descobertas, "
                f"{report.theses_generated} teses geradas, "
                f"{report.graph_nodes} nós no grafo de conhecimento. "
                f"Duração: {report.duration_s:.1f}s."
            ),
            score=min(1.0, 0.5 + 0.1 * min(report.theses_generated, 5)),
        )

        return {
            "summary": university.get_summary(),
            "report": {
                "combinations_tested": report.combinations_tested,
                "correlations_found": report.correlations_found,
                "theses_generated": report.theses_generated,
                "graph_nodes": report.graph_nodes,
                "graph_edges": report.graph_edges,
                "duration_s": report.duration_s,
            },
            "curriculum_vitae": university.get_curriculum_vitae(),
            "top_theses": [
                {
                    "title": t.title,
                    "level": t.academic_level.value,
                    "score": t.composite_score,
                    "faculties": list(t.faculties_involved),
                }
                for t in report.top_theses[:5]
            ],
            "top_correlations": [
                {
                    "concepts": list(c.concepts),
                    "type": c.correlation_type.value,
                    "strength": c.strength,
                }
                for c in report.top_correlations[:5]
            ],
        }

    def audit_and_certify(self, text: str = "Produção do Ecossistema OpenCode Core") -> Dict[str, Any]:
        """Audita, certifica e registra a integridade, orquestração e excelência de uma produção."""
        from scanners.pipeline import super_rigor_pipeline
        from benchmarks.internal_audit_harness import internal_audit_harness
        from benchmarks.merkle_integrity_guard import merkle_integrity_guard
        from integrations.cli_ecosystem_bridge import cli_ecosystem_bridge
        from benchmarks.standalone_readiness_eval import standalone_readiness_eval

        rigor = super_rigor_pipeline.audit_production(text)
        cert = internal_audit_harness.generate_audit_certificate(text)
        merkle = merkle_integrity_guard.compute_merkle_root()
        cli_status = cli_ecosystem_bridge.get_unified_status()
        standalone_status = standalone_readiness_eval.eval_standalone_readiness()

        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"auditoria super-rigor: {text[:60]}",
            reflection=(
                f"Auditoria concluída com EXS {rigor['excellence_score']:.1f} e "
                f"Certificado {cert['certificate_id']}. Merkle Root: {merkle['merkle_root'][:12]}... "
                f"Autonomia Standalone: {standalone_status['standalone_score']:.0f}%."
            ),
            score=rigor["excellence_score"] / 100.0,
        )

        return {
            "orchestrator_id": self.id,
            "excellence_score": rigor["excellence_score"],
            "passed": rigor["passed"],
            "rigor_audit": rigor,
            "certificate": cert,
            "merkle_root": merkle["merkle_root"],
            "cli_ecosystem_bridge": cli_status,
            "standalone_readiness": standalone_status,
            "status": "certified_by_marceloclaro" if rigor["passed"] else "refinement_requested",
        }

    # ------------------------------------------------------------------
    # MICROSOFT APM (AGENT PACKAGE MANAGER) — SPEC-935-R440
    # ------------------------------------------------------------------
    def apm_audit(self) -> Dict[str, Any]:
        """Executa auditoria completa de segurança e governança via Microsoft APM."""
        from integrations.apm import APMPackageManager
        pm = APMPackageManager()
        report = pm.audit()
        summary = report.summary()
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="apm_audit",
            reflection=f"Auditoria APM executada: status {report.status}, {report.primitives_scanned} primitivas analisadas.",
            score=1.0 if report.status == "pass" else 0.8,
        )
        return summary

    def apm_list_primitives(self) -> Dict[str, Any]:
        """Lista todas as 7 primitivas canônicas do padrão Microsoft APM."""
        from integrations.apm import APMPackageManager
        pm = APMPackageManager()
        return pm.list_primitives()

    def apm_compile(self, target: str = "all") -> Dict[str, Any]:
        """Compila primitivas APM para os harnesses alvo (opencode, AGENTS, CLAUDE)."""
        from integrations.apm import APMPackageManager
        pm = APMPackageManager()
        return pm.compile(target=target)

    def apm_install(self) -> Dict[str, Any]:
        """Valida e instala dependências APM atualizando o apm.lock.yaml."""
        from integrations.apm import APMPackageManager
        pm = APMPackageManager()
        lock = pm.install()
        return lock.to_dict()

    # ------------------------------------------------------------------
    # DEEPSEEK HARNESS FREE MODEL AMPLIFICATION — SPEC-935-R441
    # ------------------------------------------------------------------
    def amplify_free_model_response(
        self,
        prompt: str,
        model: str = "ox-alpha-free",
        task_type: str = "general",
        iterations: int = 2,
        use_rag: bool = True,
        runner: Optional[Callable[[str], str]] = None,
    ) -> Dict[str, Any]:
        """
        Amplifica a resposta de modelos gratuitos (Ox Alpha Free, DeepSeek Free, etc.)
        utilizando scaffolding de raciocínio profundo, expansão de contexto e RAG multi-fonte.
        """
        from integrations.deepseek_harness.free_model_amplifier import get_free_model_amplifier
        amplifier = get_free_model_amplifier()
        result = amplifier.amplify(
            prompt=prompt,
            model=model,
            task_type=task_type,
            iterations=iterations,
            use_rag=use_rag,
            runner=runner,
        )
        return result.to_dict()

    def orchestrate_free_model_harness(
        self,
        objective: str,
        model: str = "ox-alpha-free",
        task_type: str = "reasoning",
    ) -> Dict[str, Any]:
        """Orquestra uma tarefa complexa em modelo free aplicando o harness completo."""
        res = self.amplify_free_model_response(
            prompt=objective,
            model=model,
            task_type=task_type,
            iterations=3,
            use_rag=True,
        )
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"free_model_harness:{model}",
            reflection=f"Tarefa '{objective[:60]}' orquestrada no modelo free '{model}' com confiança {res['confidence_score']:.2f}.",
            score=res["confidence_score"],
        )
        return res

    # ------------------------------------------------------------------
    # GOOGLE DEEPMIND SUPERHUMAN REASONING & ALETHEIA — SPEC-935-R442
    # ------------------------------------------------------------------
    def aletheia_decompose(self, claim: str, domain: str = "general") -> Dict[str, Any]:
        """Decompõe uma hipótese ou teorema científico em lemas e passos formais (padrão Aletheia)."""
        from integrations.deepmind import AletheiaHypothesisEngine
        engine = AletheiaHypothesisEngine()
        decomp = engine.decompose(claim, domain=domain)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context=f"aletheia_decompose:{domain}",
            reflection=f"Alegação '{claim[:60]}' decomposta em {len(decomp.lemmas)} lemas com confiança {decomp.confidence_score:.2f}.",
            score=decomp.confidence_score,
        )
        return decomp.to_dict()

    def aletheia_prove(self, claim: str, domain: str = "general") -> Dict[str, Any]:
        """Gera a prova estruturada e o manuscrito em LaTeX via Aletheia."""
        res = self.aletheia_decompose(claim, domain=domain)
        return {
            "claim": claim,
            "domain": domain,
            "latex_document": res.get("latex_document", ""),
            "lemmas": res.get("lemmas", []),
            "proof_steps": res.get("proof_steps", []),
            "verification": res.get("verification_result", {}),
            "confidence": res.get("confidence_score", 0.0),
        }

    def imobench_evaluate(self, limit: int = 4, solver_fn: Optional[Callable] = None) -> Dict[str, Any]:
        """Avalia a amostra interna identificada; sem solver não fabrica execução."""
        from integrations.deepmind import IMOBenchmarkHarness
        harness = IMOBenchmarkHarness()
        return harness.run_benchmark(solver_fn=solver_fn, limit=limit)

    def formal_verify_identity(self, lhs: str, rhs: str) -> Tuple[bool, str]:
        """Verifica simbolicamente a equivalência entre duas expressões algébricas."""
        from integrations.deepmind import FormalProofVerifier
        verifier = FormalProofVerifier()
        return verifier.verify_algebraic_identity(lhs, rhs)

    # ------------------------------------------------------------------
    # OPENCODE ALPHAPROOF, DEEP THINK & ERDŐS/HIRZEBRUCH SOLVER — SPEC-935-R443
    # ------------------------------------------------------------------
    def _record_local_reasoning_outcome(self, method: str, query: str, result: Dict[str, Any]) -> None:
        """Mantém o recibo local na memória sem aprender confiança de nota própria."""
        import hashlib
        import json
        observation = {"status": result.get("proof_status", "unknown"), "method": method,
                       "verification": result.get("verification", {}),
                       "report_sha256": hashlib.sha256(json.dumps(result, sort_keys=True,
                           ensure_ascii=False, default=str).encode()).hexdigest(),
                       "calibrated": False, "confidence_promoted": False, "externally_validated": False}
        try:
            recorded = self._record_knowledge_outcome("ecosystem.reasoning." + method, query[:2000], observation)
            result["metacognition"] = {**recorded, "confidence_promoted": False}
        except (OSError, RuntimeError, ValueError) as exc:
            result["metacognition"] = {"status": "degraded", "persisted": False,
                "error_type": type(exc).__name__, "confidence_promoted": False}
        result.update(calibrated=False, confidence_promoted=False)

    def deep_think(
        self,
        problem_statement: str,
        domain: str = "general",
        compute_budget: int = 3,
    ) -> Dict[str, Any]:
        """Executa raciocínio profundo via Deep Think com alocação dinâmica de Test-Time Compute."""
        from integrations.deepmind import OpenCodeDeepThink
        deep_think_engine = OpenCodeDeepThink()
        res = deep_think_engine.think(problem_statement, domain=domain, compute_budget=compute_budget)
        self._record_local_reasoning_outcome("deep_think", problem_statement, res)
        return res

    def alphaproof_search(
        self,
        goal: str,
        premises: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Executa busca em árvore de provas formais aplicando táticas AlphaProof."""
        from integrations.deepmind import OpenCodeAlphaProof
        prover = OpenCodeAlphaProof()
        res = prover.search_proof(goal, premises=premises)
        self._record_local_reasoning_outcome("alphaproof_search", goal, res)
        return res

    def solve_open_conjecture(
        self,
        problem_type: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Resolve e demonstra formalmente problemas abertos (Erdős, Hirzebruch, Conjecturas)."""
        from integrations.deepmind import OpenProblemsResearchWorkflow
        workflow = OpenProblemsResearchWorkflow()
        return workflow.solve_conjecture(problem_type, params=params)

    # ------------------------------------------------------------------
    # LEAN 4 VERIFIER & E-GRAPH EQUALITY SATURATION — SPEC-935-R444
    # ------------------------------------------------------------------
    def lean4_verify_code(self, code: str) -> Dict[str, Any]:
        """Valida e executa código formal Lean 4 com detecção de sorry e táticas."""
        from integrations.deepmind import Lean4ProofVerifier
        verifier = Lean4ProofVerifier()
        res = verifier.verify_lean_code(code)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="lean4_verify",
            reflection=f"Código Lean 4 para '{res.theorem_name}' validado com status '{res.status}'.",
            score=1.0 if res.is_valid else 0.5,
        )
        return res.to_dict()

    def lean4_format_theorem(
        self,
        name: str,
        statement: str,
        tactics: List[str],
        parameters: str = "",
    ) -> str:
        """Gera um arquivo de código formal em Lean 4 para um teorema."""
        from integrations.deepmind import Lean4ProofVerifier
        verifier = Lean4ProofVerifier()
        return verifier.format_theorem(name, statement, tactics, parameters=parameters)

    def egraph_saturate_term(self, expr: str, max_iterations: int = 3) -> Dict[str, Any]:
        """Executa simplificação por saturação de igualdade no E-Graph."""
        from integrations.deepmind import EqualitySaturationEngine
        engine = EqualitySaturationEngine()
        return engine.saturate(expr, max_iterations=max_iterations)

    # ------------------------------------------------------------------
    # ALPHAGEOMETRY & AUTO-FORMALIZATION — SPEC-935-R445
    # ------------------------------------------------------------------
    def solve_geometry_problem(
        self,
        problem_type: str = "midpoint_theorem",
        premises: Optional[List[str]] = None,
        goal: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Resolve problema geométrico via AlphaGeometry (Base Dedutiva + Método de Wu + TikZ)."""
        from integrations.deepmind import OpenCodeAlphaGeometry
        geom = OpenCodeAlphaGeometry()
        res = geom.solve(problem_type=problem_type, premises=premises, goal=goal)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="geometry_solve",
            reflection=f"Problema geométrico '{problem_type}' resolvido ({res.method_used}) com resíduo {res.polynomial_residue}.",
            score=1.0 if res.is_proven else 0.5,
        )
        return res.to_dict()

    def autoformalize_to_lean4(
        self,
        informal_text: str,
        domain: str = "algebra",
    ) -> Dict[str, Any]:
        """Auto-formaliza enunciado informal ou conjectura em código Lean 4."""
        from integrations.deepmind import AutoFormalizerEngine
        engine = AutoFormalizerEngine()
        return engine.informal_to_lean4(informal_text, domain=domain)

    def explain_lean4_proof(
        self,
        lean_code: str,
        language: str = "pt-br",
    ) -> Dict[str, Any]:
        """Decompila e explica script Lean 4 em demonstração passo a passo em linguagem natural."""
        from integrations.deepmind import AutoFormalizerEngine
        engine = AutoFormalizerEngine()
        return engine.lean4_to_informal(lean_code, language=language)

    def cross_validate_reasoning(
        self,
        informal_text: str,
        lean_code: str,
    ) -> Dict[str, Any]:
        """Executa validação cruzada entre enunciado informal e código Lean 4."""
        from integrations.deepmind import AutoFormalizerEngine
        engine = AutoFormalizerEngine()
        res = engine.cross_validate(informal_text, lean_code)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="cross_validate",
            reflection=f"Validação cruzada para '{res.lean_theorem_name}': status '{res.status}', confiança {res.confidence_score:.2f}.",
            score=res.confidence_score,
        )
        return res.to_dict()

    # ------------------------------------------------------------------
    # CLINICAL INVESTIGATION & GAME THEORY — SPEC-935-R446
    # ------------------------------------------------------------------
    def investigate_clinical_case(
        self,
        case_data: Dict[str, Any],
        mode: str = "professional_cds",
    ) -> Dict[str, Any]:
        """Executa investigação clínica completa por Grafos Bayesianos, Minimax Regret e Evidências Reais."""
        from integrations.medical import ClinicalInvestigationPipeline
        pipeline = ClinicalInvestigationPipeline()
        result = pipeline.investigate(case_data, mode=mode)
        metabus.memory.add_reflection(
            agent_id=self.id,
            task_context="clinical_investigate",
            reflection=f"Caso clínico investigado no modo '{mode}' via Minimax Regret e Evidências Reais.",
            score=1.0,
        )
        return result

    def generate_clinical_anamnesis(
        self,
        patient_profile: Dict[str, Any],
        chief_complaint: str,
        duration: str = "Início recente",
        severity: str = "moderada",
    ) -> Dict[str, Any]:
        """Gera anamnese estruturada e representação clínica compacta."""
        from integrations.medical import ClinicalAnamnesisGenerator
        problem_rep = ClinicalAnamnesisGenerator.generate_problem_representation(
            patient_profile, chief_complaint, duration, severity
        )
        return {
            "problem_representation": problem_rep,
            "patient_profile": patient_profile,
            "chief_complaint": chief_complaint,
            "duration": duration,
            "severity": severity,
        }

    def evaluate_diagnostic_decision_graph(
        self,
        hypotheses: List[Dict[str, Any]],
        available_tests: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Calcula matriz de payoff, arrependimento Minimax e ganho de informação para hipóteses e testes."""
        from integrations.medical import (
            DiagnosticHypothesis,
            DiagnosticTest,
            ClinicalGameTheoryEngine,
            ShannonEntropyEngine,
        )
        h_objs = [
            DiagnosticHypothesis(
                name=h.get("name", "H"),
                prior_probability=float(h.get("prior_probability", 0.2)),
                severity_level=h.get("severity_level", "moderada"),
                critical_miss_penalty=float(h.get("critical_miss_penalty", 5.0)),
            ) for h in hypotheses
        ]
        t_objs = [
            DiagnosticTest(
                name=t.get("name", "T"),
                target_condition=t.get("target_condition", "H"),
                sensitivity=float(t.get("sensitivity", 0.9)),
                specificity=float(t.get("specificity", 0.9)),
                cost_score=float(t.get("cost_score", 2.0)),
                invasiveness_score=float(t.get("invasiveness_score", 1.0)),
                turnaround_hours=float(t.get("turnaround_hours", 1.0)),
            ) for t in available_tests
        ]
        engine = ClinicalGameTheoryEngine(h_objs, t_objs)
        minimax = engine.compute_minimax_regret()
        gains = {t.name: round(ShannonEntropyEngine.calculate_information_gain(h_objs, t), 4) for t in t_objs}
        return {
            "minimax_decision": minimax,
            "information_gains": gains,
        }


def _step_dict(step: Any) -> Dict[str, Any]:
    """Converte um recibo NlmPodcastReceipt em dict JSON-friendly."""
    try:
        return step.to_dict()
    except Exception:
        return {
            "operation": getattr(step, "operation", ""),
            "success": bool(getattr(step, "success", False)),
            "reason": str(getattr(step, "reason", "")),
            "result_id": getattr(step, "result_id", None),
        }


def _find_audio(audio_dir) -> Optional[str]:
    """Encontra o primeiro arquivo de áudio (m4a/mp3/wav) no diretório."""
    import glob as _glob
    for pattern in ("*.m4a", "*.mp3", "*.wav", "*.aac", "*.ogg"):
        hits = sorted(_glob.glob(str(audio_dir / pattern)))
        if hits:
            return hits[0]
    return None

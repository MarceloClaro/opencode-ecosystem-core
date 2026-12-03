# -*- coding: utf-8 -*-
"""
Narrador vocal do Core (SPEC-935-R1395/R1397).

Converte eventos do MetaBus em frases curtas, sanitizadas e em português,
gravadas como JSONL num caminho local. O plugin de voz OpenCode observa esse
arquivo e vocaliza linhas novas dentro de cooldown e teto por turno.

Estilos: "jarvis" (padrão) varia o fraseado por rotação determinística e dá
prioridade a tópicos críticos (cooldown de 3 s); "discreta" mantém os textos
fixos canônicos. O estilo é declarado em cada linha gravada.

Regras invioláveis: nunca copiar payload bruto; tópico desconhecido é
silêncio; falha de escrita desativa o narrador sem levantar exceção.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

logger = logging.getLogger("integrations.opencode_core_narrator")

NARRATOR_LOGICAL_IDENTITY = "opencode_core_narrator"
DEFAULT_MIN_INTERVAL_S = 8.0
CRITICAL_MIN_INTERVAL_S = 3.0
MAX_TEXT_CHARS = 200
SAFE_AGENT_RE = re.compile(r"^[A-Za-z0-9._-]{1,48}$")
SAFE_TASK_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
SAFE_SESSION_RE = re.compile(r"^[A-Za-z0-9._-]{1,96}$")
SAFE_SPEC_RE = re.compile(r"^[A-Za-z0-9._-]{1,80}$")
SAFE_ARTIFACT_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
LEARNING_CODES = frozenset({"revisar_criterios", "corrigir_bloqueio_sdd", "investigar_falha"})

# Tópicos que, no estilo JARVIS, falam com cooldown reduzido (prioridade).
CRITICAL_TOPICS = {
    "task.supervision_required",
    "scientific_pipeline.gate.blocked",
    "autonomous.executor_failed",
}

# tópico -> (frase fixa, campo opcional do payload para nome seguro)
TOPIC_NARRATIONS: Dict[str, Tuple[str, Optional[str]]] = {
    "task.post": ("O orquestrador publicou uma tarefa no Blackboard.", None),
    "task.cfp": ("O orquestrador abriu uma chamada de voluntários.", None),
    "task.volunteer": ("Um agente se voluntariou para a tarefa.", "agent_id"),
    "task.assigned": ("Uma tarefa foi atribuída a um agente.", "agent_id"),
    "task.complete": ("Uma tarefa foi concluída.", "agent_id"),
    "task.supervision_required": ("Uma tarefa exige supervisão humana.", None),
    "agent.register": ("Um agente foi registrado no catálogo.", "agent_id"),
    "memory.query": ("O orquestrador consultou a memória metacognitiva.", None),
    "memory.retrieved": ("A memória metacognitiva retornou registros.", None),
    "sdd.spec.loaded": ("Uma especificação formal foi carregada no registro.", None),
    "scientific_pipeline.gate.blocked": (
        "Um gate científico bloqueou o avanço até os critérios serem atendidos.",
        None,
    ),
    "metacognition.reflect_request": (
        "O orquestrador iniciou uma reflexão metacognitiva.",
        None,
    ),
    "autonomous.executor_failed": (
        "Um executor externo falhou; o orquestrador segue com os recursos disponíveis.",
        None,
    ),
}

# Fraseado JARVIS: pool fechado por tópico, rotação determinística por
# contador interno. Nenhuma frase é gerada; nada de payload bruto.
JARVIS_POOLS: Dict[str, Tuple[str, ...]] = {
    "task.post": (
        "Nova tarefa publicada no Blackboard.",
        "O orquestrador registrou uma tarefa.",
        "Tarefa em andamento no Blackboard.",
    ),
    "task.cfp": (
        "Chamada de voluntários aberta.",
        "O orquestrador abriu seleção de agentes.",
        "Convite de tarefa enviado aos agentes.",
    ),
    "task.volunteer": (
        "Um agente se apresentou para a tarefa.",
        "Voluntário confirmado para a missão.",
        "Agente disponível assumiu a convocação.",
    ),
    "task.assigned": (
        "Tarefa atribuída a um agente.",
        "Responsável designado para a tarefa.",
        "Agente encarregado definido.",
    ),
    "task.complete": (
        "Tarefa concluída.",
        "Etapa finalizada com sucesso.",
        "Missão encerrada; resultado registrado.",
    ),
    "task.supervision_required": (
        "Atenção: esta tarefa exige supervisão humana.",
        "Professor, uma decisão sua é necessária.",
        "Ponto de supervisão alcançado; aguardando você.",
    ),
    "agent.register": (
        "Novo agente registrado no catálogo.",
        "Catálogo atualizado com um agente.",
        "Um agente entrou no sistema.",
    ),
    "memory.query": (
        "Consultando a memória metacognitiva.",
        "Buscando experiências anteriores.",
        "Verificando lições registradas.",
    ),
    "memory.retrieved": (
        "Memórias relevantes localizadas.",
        "Registros anteriores recuperados.",
        "Histórico metacognitivo disponível.",
    ),
    "sdd.spec.loaded": (
        "Especificação formal carregada.",
        "Contrato de entrega registrado.",
        "Critérios de aceitação em vigor.",
    ),
    "scientific_pipeline.gate.blocked": (
        "Atenção: gate científico bloqueou o avanço.",
        "Alerta: critérios científicos ainda não atendidos.",
        "Aviso importante: validação científica pendente.",
    ),
    "metacognition.reflect_request": (
        "Iniciando reflexão sobre o trabalho.",
        "Avaliando o próprio desempenho.",
        "Análise metacognitiva em curso.",
    ),
    "autonomous.executor_failed": (
        "Atenção: um executor externo falhou.",
        "Alerta: falha em executor; seguindo com alternativas.",
        "Aviso importante: executor indisponível no momento.",
    ),
}

JARVIS_ATTRIBUTIONS: Tuple[str, ...] = (
    "Responsável: {}.",
    "Conduzido por {}.",
    "À frente: {}.",
)

# Tópicos com contagens seguras (SPEC-935-R1399): templates fixos recebem
# apenas números validados; nada do payload textual (títulos, ids) é copiado.
KNOWN_COUNT_TOPICS = {"sdd.spec.created", "sdd.spec.verified"}

SPEC_CREATED_JARVIS: Tuple[str, ...] = (
    "Nova especificação criada com {count} critérios.",
    "Especificação registrada: {count} critérios de aceitação.",
    "Contrato novo em vigor com {count} critérios.",
)
SPEC_CREATED_FALLBACK = "Uma nova especificação formal foi criada."

SPEC_VERIFIED_JARVIS_PASS: Tuple[str, ...] = (
    "SpecVerifier aprovou {passed} de {total} critérios.",
    "Verificação concluída: {passed} de {total} critérios aprovados.",
    "Gate de especificação superado com {passed} de {total} critérios.",
)
SPEC_VERIFIED_JARVIS_FAIL: Tuple[str, ...] = (
    "SpecVerifier reprovou a entrega: {passed} de {total} critérios.",
    "A entrega não passou na verificação: {passed} de {total} critérios.",
    "Atenção: verificação falhou com {passed} de {total} critérios.",
)
SPEC_VERIFIED_FALLBACK = "A verificação da especificação foi concluída."


def resolve_style(style: Any) -> str:
    """Somente os estilos conhecidos; qualquer outro valor cai no JARVIS."""
    return "discreta" if style == "discreta" else "jarvis"


def narration_enabled(env: Optional[Dict[str, str]] = None) -> bool:
    """Ligado por padrão; opt-out por variável de ambiente ou teste ativo."""
    environment = os.environ if env is None else env
    if environment.get("OPENCODE_VOICE_CORE_NARRATOR") == "0":
        return False
    if "PYTEST_CURRENT_TEST" in environment:
        return False
    return True


def default_progress_path(env: Optional[Dict[str, str]] = None) -> str:
    """Resolve o caminho padrão do arquivo JSONL de progresso."""
    environment = os.environ if env is None else env
    override = environment.get("OPENCODE_VOICE_CORE_PROGRESS")
    if override:
        return str(override)
    state_root = environment.get("XDG_STATE_HOME") or str(
        Path.home() / ".local" / "state"
    )
    return str(
        Path(state_root) / "opencode-ecosystem-core" / "voice-core-progress.jsonl"
    )


class CoreVoiceNarrator:
    """Converte eventos MetaBus em linhas curtas de narração em JSONL."""

    def __init__(
        self,
        output_path: str,
        min_interval_s: float = DEFAULT_MIN_INTERVAL_S,
        critical_min_interval_s: float = CRITICAL_MIN_INTERVAL_S,
        style: Any = "jarvis",
        clock: Callable[[], float] = time.monotonic,
        didactic: bool = False,
    ):
        self.output_path = str(output_path)
        self.min_interval_s = float(min_interval_s)
        self.critical_min_interval_s = float(critical_min_interval_s)
        self.style = resolve_style(style)
        self.didactic = didactic is True
        self._clock = clock
        self._seq = 0
        self._pool_counters: Dict[str, int] = {}
        self._last_written_at = float("-inf")
        self._last_critical_at = float("-inf")
        self._last_text = ""
        self._pending_line_extra: Dict[str, Any] = {}
        self.disabled = False
        self._warning_emitted = False

    def _render(self, event: Dict[str, Any]) -> Optional[Tuple[str, str]]:
        if not isinstance(event, dict):
            return None
        topic = event.get("topic")
        if not isinstance(topic, str):
            return None
        if topic in KNOWN_COUNT_TOPICS:
            return self._render_counted(event, topic)
        if topic not in TOPIC_NARRATIONS:
            return None
        if topic == "task.complete" and (event.get("payload") or {}).get("status") == "failed":
            # Um status de falha não pode soar como "etapa finalizada com
            # sucesso" (pool histórico). Apenas a falha reportada é conhecida.
            name = self._safe_name((event.get("payload") or {}).get("agent_id"))
            text = "Uma tarefa foi reportada como falha."
            if name:
                text += f" Responsável designado: {name}."
            return topic, text
        field = TOPIC_NARRATIONS[topic][1]
        name = None
        if field:
            name = self._safe_name((event.get("payload") or {}).get(field))
        if self.style == "discreta":
            text = TOPIC_NARRATIONS[topic][0]
            if name:
                text = f"{text} Responsável: {name}."
            return topic, text
        pool = JARVIS_POOLS.get(topic)
        if not pool:
            return None
        index = self._next_pool_index(topic)
        text = pool[index % len(pool)]
        if name:
            attribution = JARVIS_ATTRIBUTIONS[index % len(JARVIS_ATTRIBUTIONS)]
            text = f"{text} {attribution.format(name)}"
        return topic, text

    @staticmethod
    def _safe_count(value: Any, maximum: int = 9999) -> Optional[int]:
        if isinstance(value, bool):
            return None
        if isinstance(value, int) and 0 <= value <= maximum:
            return value
        return None

    def _next_pool_index(self, topic: str) -> int:
        index = self._pool_counters.get(topic, 0)
        self._pool_counters[topic] = index + 1
        return index

    def _render_counted(self, event: Dict[str, Any], topic: str) -> Tuple[str, str]:
        payload = event.get("payload") or {}
        if topic == "sdd.spec.created":
            count = self._safe_count(payload.get("criteria_count"))
            if self.style == "discreta":
                if count is None:
                    return topic, SPEC_CREATED_FALLBACK
                return topic, (
                    f"Uma nova especificação formal foi criada com {count} critérios."
                )
            if count is None:
                return topic, SPEC_CREATED_FALLBACK
            index = self._next_pool_index(topic)
            return topic, SPEC_CREATED_JARVIS[index % len(SPEC_CREATED_JARVIS)].format(
                count=count
            )
        passed = self._safe_count(payload.get("passed_count"))
        total = self._safe_count(payload.get("total_count"))
        verified = payload.get("verified")
        if self.style == "discreta":
            if passed is None or total is None or not isinstance(verified, bool):
                return topic, SPEC_VERIFIED_FALLBACK
            template = (
                "O SpecVerifier aprovou {passed} de {total} critérios."
                if verified is True
                else "O SpecVerifier reprovou a entrega: {passed} de {total} critérios."
            )
            return topic, template.format(passed=passed, total=total)
        if passed is None or total is None or not isinstance(verified, bool):
            return topic, SPEC_VERIFIED_FALLBACK
        pool = (
            SPEC_VERIFIED_JARVIS_PASS if verified is True else SPEC_VERIFIED_JARVIS_FAIL
        )
        index = self._next_pool_index(topic)
        return topic, pool[index % len(pool)].format(passed=passed, total=total)

    @staticmethod
    def _safe_name(value: Any) -> Optional[str]:
        if not isinstance(value, str) or not SAFE_AGENT_RE.match(value):
            return None
        return value

    def _guide_record(self, event: Dict[str, Any]) -> Optional[Dict[str, str]]:
        """Somente metadados controlados; jamais textos livres do evento."""
        if not self.didactic or not isinstance(event, dict):
            return None
        payload = event.get("payload")
        if not isinstance(payload, dict):
            return None
        task_id = payload.get("task_id")
        if not isinstance(task_id, str) or not SAFE_TASK_RE.fullmatch(task_id):
            return None
        topic = event.get("topic")
        stages = {"task.post": "posted", "task.cfp": "selecting",
                  "task.assigned": "assigned", "task.supervision_required": "supervision",
                  "scientific_pipeline.gate.blocked": "blocked",
                  "autonomous.executor_failed": "executor_failed"}
        if topic in stages:
            stage = stages[topic]
        elif topic == "task.complete":
            status = payload.get("status")
            if status not in ("completed", "failed"):
                return None
            stage = status
        elif topic == "task.dossier":
            stage = "dossier"
        elif topic == "metacognition.failed":
            if payload.get("status") != "degraded":
                return None
            stage = "memory_failed"
        elif topic == "metacognition.reflected":
            # Emitido somente pelo motor após record_observation concluir o
            # commit; nunca inferir aprendizagem de reflect_request.
            if (event.get("source") != "reflexion_engine" or
                    payload.get("status") != "recorded" or
                    payload.get("reused") is not False or
                    payload.get("learning_code") not in LEARNING_CODES):
                return None
            try:
                receipt = uuid.UUID(payload.get("reflection_id", ""))
            except (ValueError, TypeError, AttributeError):
                return None
            if str(receipt) != payload["reflection_id"]:
                return None
            stage = "memory"
        else:
            return None
        record: Dict[str, Any] = {"task_id": task_id, "stage": stage}
        origin_session = payload.get("origin_session")
        if isinstance(origin_session, str) and SAFE_SESSION_RE.fullmatch(origin_session):
            # R1414: a sessão vem do heartbeat local do plugin, validada;
            # ausência/invalidade apenas omite o campo.
            record["session_id"] = origin_session
        if stage == "dossier" and isinstance(payload.get("sdd"), dict):
            # R1416: contagens e flag validadas; nada de texto livre.
            sdd = payload["sdd"]
            verified = sdd.get("verified")
            if isinstance(verified, bool):
                record["sdd_verified"] = verified
            passed = self._safe_count(sdd.get("passed_count"))
            total = self._safe_count(sdd.get("total_count"))
            if passed is not None and total is not None and passed <= total:
                record["sdd_passed"] = passed
                record["sdd_total"] = total
        if stage == "dossier":
            # R1420: spec e artefatos declarados, apenas ids/nomes seguros.
            spec = payload.get("spec_id")
            if isinstance(spec, str) and SAFE_SPEC_RE.fullmatch(spec):
                record["spec_id"] = spec
            artifacts = payload.get("artifacts")
            if isinstance(artifacts, dict):
                count = self._safe_count(artifacts.get("count"), 99)
                names: list[str] = []
                declared = artifacts.get("names")
                if isinstance(declared, list):
                    for item in declared[:3]:
                        if isinstance(item, str) and SAFE_ARTIFACT_RE.fullmatch(item):
                            names.append(item)
                if count is not None:
                    record["artifacts_count"] = count
                    record["artifact_names"] = names
        actor = self._safe_name(payload.get("agent_id"))
        if actor and stage in {"assigned", "completed", "failed"}:
            record["agent_id"] = actor
        if stage == "assigned" and not actor:
            return None
        if stage == "memory":
            record["learning_code"] = payload["learning_code"]
            record["receipt_id"] = payload["reflection_id"]
        return record

    def handle_event(self, event: Dict[str, Any]) -> None:
        if self.disabled:
            return
        guide = self._guide_record(event)
        if guide is not None:
            # Linha separada e delimitada: as observações didáticas não se
            # perdem no cooldown do narrador, mas o leitor impõe o teto de fala.
            # O texto é canônico; o plugin nunca o vocaliza diretamente.
            try:
                self._pending_line_extra = {"guide_only": True, "guide": guide}
                self._write_line(event["topic"], "Etapa da tarefa registrada.")
            except OSError:
                self.disabled = True
                if not self._warning_emitted:
                    self._warning_emitted = True
                    logger.warning("Narrador vocal do Core desativado: falha ao gravar %s", self.output_path)
                return
        rendered = self._render(event)
        if rendered is None:
            return
        topic, text = rendered
        # No JARVIS, tópicos críticos usam cooldown reduzido e um marcador de
        # tempo próprio, para falarem antes dos eventos rotineiros.
        critical = self.style == "jarvis" and topic in CRITICAL_TOPICS
        threshold = self.critical_min_interval_s if critical else self.min_interval_s
        last_spoken = self._last_critical_at if critical else self._last_written_at
        now = self._clock()
        if now - last_spoken < threshold:
            return
        if text == self._last_text:
            return
        extra: Dict[str, Any] = {}
        if critical:
            extra["critical"] = True
        if topic == "sdd.spec.verified":
            payload = event.get("payload") or {}
            verified = payload.get("verified")
            passed = self._safe_count(payload.get("passed_count"))
            total = self._safe_count(payload.get("total_count"))
            if isinstance(verified, bool) and passed is not None and total is not None:
                extra["ok"] = verified
        try:
            self._pending_line_extra = extra
            self._write_line(topic, text)
        except OSError:
            self.disabled = True
            if not self._warning_emitted:
                self._warning_emitted = True
                logger.warning(
                    "Narrador vocal do Core desativado: falha ao gravar %s",
                    self.output_path,
                )
        else:
            if critical:
                self._last_critical_at = now
            else:
                self._last_written_at = now
            self._last_text = text

    def _write_line(self, topic: str, text: str) -> None:
        extra = getattr(self, "_pending_line_extra", None) or {}
        self._pending_line_extra = {}
        line = {
            "seq": self._seq + 1,
            "ts": datetime.now(timezone.utc).isoformat(),
            "topic": topic,
            "style": self.style,
            "text": text[:MAX_TEXT_CHARS],
        }
        line.update(extra)
        Path(self.output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(self.output_path, "a", encoding="utf-8") as stream:
            stream.write(json.dumps(line, ensure_ascii=False) + "\n")
            stream.flush()
        self._seq += 1


def install_default_narrator(
    metabus, env: Optional[Dict[str, str]] = None
) -> Optional[Dict[str, Any]]:
    """Instala a assinatura opt-out no MetaBus; devolve handle ou None."""
    if not narration_enabled(env):
        return None
    path = default_progress_path(env)
    environment = os.environ if env is None else env
    style = resolve_style(environment.get("OPENCODE_VOICE_CORE_STYLE", "jarvis"))
    core = CoreVoiceNarrator(
        path, style=style,
        didactic=environment.get("OPENCODE_VOICE_CORE_DIDACTIC") == "1",
    )
    try:
        unsubscribe = metabus.subscribe(
            "*", core.handle_event, NARRATOR_LOGICAL_IDENTITY
        ) or (lambda: None)
    except Exception as exc:  # pragma: no cover - caminho defensivo
        logger.debug("Narração vocal do Core indisponível: %s", exc)
        return None
    return {"narrator": core, "unsubscribe": unsubscribe}

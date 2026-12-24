# -*- coding: utf-8 -*-
"""
Model Router — Orquestração Inteligente de Modelos, Custos e Fallbacks (Free & Pago)
====================================================================================
Orquestra modelos entre provedores gratuitos e pagos (OpenCode Zen, OpenCode Go,
Google/Gemini, OpenAI, OpenRouter Free e modelos locais) otimizando:

  1. Custo de tokens por processo e nível de aprofundamento (`shallow`, `medium`, `deep`, `frontier`)
  2. Qualidade mínima exigida por tipo de saída e domínio (quântica, vídeo, SIG, MASWOS, código, jurídico)
  3. Cadeias explícitas de fallback **cross-provider** (pago → pago alternativo → free)
  4. Política estrita de orçamento (`free_only`, `free_first`, `balanced`, `quality_first`, `paid_only`)
     com proteção fail-closed contra escalada silenciosa free → pago (GitHub anomalyco/opencode#63958)
  5. Rastreamento de saúde e cooldown exponencial por modelo e por provedor em caso de
     HTTP 429 / `usage limit reached` / 503 / 529 (padrão azumag/opencode-rate-limit-fallback
     e oh-my-openagent PR #1777)

Integração completa com SDD/TDD e MetaBus:
  - Toda decisão de roteamento e fallback publica evento no MetaBus
  - Compatível retroativamente com `model_router.route(task_type)` e `route_and_complete()`

SAÍDA OBRIGATÓRIA: PORTUGUÊS BRASILEIRO FORMAL
"""

from __future__ import annotations

import logging
import time
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

logger = logging.getLogger("model-router")


def _norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


# ── Imports opcionais de providers ────────────────────────────────────────────

def _get_opencode_go():
    try:
        from integrations.opencode_go import opencode_go, MODELS as GO_MODELS
        return opencode_go, GO_MODELS
    except ImportError:
        return None, {}


def _get_opencode_zen():
    try:
        from integrations.opencode_zen import opencode_zen, MODELS as ZEN_MODELS
        return opencode_zen, ZEN_MODELS
    except ImportError:
        return None, {}


# ── Catálogo unificado de custo, qualidade e capacidade por modelo ───────────
# Preços de referência em USD por 1 milhão de tokens (input / output).
# Modelos gratuitos/locais têm custo 0.0 e `free: True`.

TIER_RANK: Dict[str, int] = {
    "free": 0,
    "fast": 1,
    "standard": 2,
    "premium": 3,
    "frontier": 4,
}

DEPTH_TO_TARGET_TIERS: Dict[str, List[str]] = {
    "shallow": ["free", "fast", "standard"],
    "medium": ["fast", "standard", "free", "premium"],
    "deep": ["premium", "frontier", "standard", "free"],
    "frontier": ["frontier", "premium", "free"],
}

BUDGET_MODES = ("free_only", "free_first", "balanced", "quality_first", "paid_only")

MODEL_ECONOMICS: Dict[Tuple[str, str], Dict[str, Any]] = {
    # ── Gratuitos / Free Tier (custo $0.00) ──────────────────────────────────
    ("opencode-zen", "deepseek-r2"): {
        "cost_in": 0.0, "cost_out": 0.0, "free": True, "tier": "free",
        "quality": 0.90, "thinking": True, "context": 128_000, "family": "deepseek",
    },
    ("opencode-zen", "deepseek-v3"): {
        "cost_in": 0.0, "cost_out": 0.0, "free": True, "tier": "free",
        "quality": 0.82, "thinking": False, "context": 64_000, "family": "deepseek",
    },
    ("openrouter", "openrouter/free"): {
        "cost_in": 0.0, "cost_out": 0.0, "free": True, "tier": "free",
        "quality": 0.78, "thinking": False, "context": 128_000, "family": "openrouter",
    },
    ("google", "gemini-2.5-flash-free"): {
        "cost_in": 0.0, "cost_out": 0.0, "free": True, "tier": "free",
        "quality": 0.84, "thinking": True, "context": 1_000_000, "family": "google",
    },
    ("local", "litert-lm"): {
        "cost_in": 0.0, "cost_out": 0.0, "free": True, "tier": "free",
        "quality": 0.70, "thinking": False, "context": 32_000, "family": "local",
    },
    # ── Fast / Econômicos Pagos ──────────────────────────────────────────────
    ("opencode-go", "deepseek-v4-flash"): {
        "cost_in": 0.15, "cost_out": 0.60, "free": False, "tier": "fast",
        "quality": 0.81, "thinking": False, "context": 64_000, "family": "deepseek",
    },
    ("opencode-zen", "gemini-2.5-flash"): {
        "cost_in": 0.15, "cost_out": 0.60, "free": False, "tier": "fast",
        "quality": 0.85, "thinking": True, "context": 1_000_000, "family": "google",
    },
    ("opencode-zen", "claude-haiku-4"): {
        "cost_in": 0.80, "cost_out": 4.00, "free": False, "tier": "fast",
        "quality": 0.83, "thinking": False, "context": 200_000, "family": "anthropic",
    },
    ("opencode-go", "kimi-k2.5"): {
        "cost_in": 0.30, "cost_out": 1.20, "free": False, "tier": "standard",
        "quality": 0.82, "thinking": False, "context": 64_000, "family": "moonshot",
    },
    ("opencode-go", "kimi-k2.6"): {
        "cost_in": 0.45, "cost_out": 1.80, "free": False, "tier": "standard",
        "quality": 0.86, "thinking": True, "context": 128_000, "family": "moonshot",
    },
    ("opencode-go", "qwen3.7-plus"): {
        "cost_in": 0.40, "cost_out": 1.60, "free": False, "tier": "standard",
        "quality": 0.85, "thinking": True, "context": 64_000, "family": "alibaba",
    },
    ("opencode-zen", "gpt-4.5"): {
        "cost_in": 1.50, "cost_out": 6.00, "free": False, "tier": "standard",
        "quality": 0.86, "thinking": False, "context": 128_000, "family": "openai",
    },
    # ── Premium (alto custo-benefício para engenharia e ciência) ─────────────
    ("opencode-go", "kimi-k2.7-code"): {
        "cost_in": 0.60, "cost_out": 2.40, "free": False, "tier": "premium",
        "quality": 0.91, "thinking": True, "context": 200_000, "family": "moonshot",
    },
    ("opencode-go", "deepseek-v4-pro"): {
        "cost_in": 0.55, "cost_out": 2.20, "free": False, "tier": "premium",
        "quality": 0.92, "thinking": True, "context": 128_000, "family": "deepseek",
    },
    ("opencode-go", "glm-5.2"): {
        "cost_in": 0.50, "cost_out": 2.00, "free": False, "tier": "premium",
        "quality": 0.88, "thinking": True, "context": 128_000, "family": "zhipu",
    },
    ("opencode-go", "qwen3.7-max"): {
        "cost_in": 0.80, "cost_out": 3.20, "free": False, "tier": "premium",
        "quality": 0.90, "thinking": True, "context": 128_000, "family": "alibaba",
    },
    ("opencode-go", "mimo-v2.5-pro"): {
        "cost_in": 0.70, "cost_out": 2.80, "free": False, "tier": "premium",
        "quality": 0.89, "thinking": True, "context": 128_000, "family": "minimax",
    },
    ("opencode-go", "minimax-m3"): {
        "cost_in": 0.60, "cost_out": 2.40, "free": False, "tier": "premium",
        "quality": 0.87, "thinking": False, "context": 128_000, "family": "minimax",
    },
    ("opencode-zen", "claude-sonnet-4.6"): {
        "cost_in": 3.00, "cost_out": 15.00, "free": False, "tier": "premium",
        "quality": 0.94, "thinking": True, "context": 200_000, "family": "anthropic",
    },
    ("opencode-zen", "gpt-5"): {
        "cost_in": 2.50, "cost_out": 10.00, "free": False, "tier": "premium",
        "quality": 0.93, "thinking": True, "context": 128_000, "family": "openai",
    },
    ("opencode-zen", "minimax-m3-ultra"): {
        "cost_in": 1.20, "cost_out": 4.80, "free": False, "tier": "premium",
        "quality": 0.90, "thinking": True, "context": 256_000, "family": "minimax",
    },
    ("opencode-zen", "mistral-large-3"): {
        "cost_in": 2.00, "cost_out": 6.00, "free": False, "tier": "premium",
        "quality": 0.89, "thinking": False, "context": 128_000, "family": "mistral",
    },
    # ── Frontier (máxima profundidade científica, formal e multi-etapa) ──────
    ("opencode-zen", "gemini-2.5-pro"): {
        "cost_in": 1.25, "cost_out": 10.00, "free": False, "tier": "frontier",
        "quality": 0.96, "thinking": True, "context": 2_000_000, "family": "google",
    },
    ("opencode-zen", "claude-opus-4"): {
        "cost_in": 15.00, "cost_out": 75.00, "free": False, "tier": "frontier",
        "quality": 0.98, "thinking": True, "context": 200_000, "family": "anthropic",
    },
    ("opencode-zen", "gpt-5.5"): {
        "cost_in": 10.00, "cost_out": 40.00, "free": False, "tier": "frontier",
        "quality": 0.97, "thinking": True, "context": 256_000, "family": "openai",
    },
    ("opencode-zen", "grok-4"): {
        "cost_in": 5.00, "cost_out": 20.00, "free": False, "tier": "frontier",
        "quality": 0.93, "thinking": True, "context": 128_000, "family": "xai",
    },
}

# Cadeia global de segurança gratuita (cross-provider)
DEFAULT_FREE_CHAIN: List[Tuple[str, str]] = [
    ("opencode-zen", "deepseek-r2"),
    ("google", "gemini-2.5-flash-free"),
    ("opencode-zen", "deepseek-v3"),
    ("openrouter", "openrouter/free"),
    ("local", "litert-lm"),
]


def estimate_call_cost_usd(
    provider_id: str,
    model_id: str,
    input_tokens: int = 8_000,
    output_tokens: int = 2_000,
) -> float:
    """Estima custo em USD para uma chamada com base na tabela MODEL_ECONOMICS."""
    econ = MODEL_ECONOMICS.get((provider_id, model_id))
    if not econ:
        return 0.0
    cost = (input_tokens / 1_000_000.0) * econ["cost_in"] + (
        output_tokens / 1_000_000.0
    ) * econ["cost_out"]
    return round(cost, 6)


# ── Perfis de modelo por tipo de tarefa ──────────────────────────────────────

@dataclass
class ModelProfile:
    """Perfil de roteamento para um tipo de tarefa."""
    task_type: str
    description: str
    # Lista ordenada de (provider_id, model_id) em ordem de preferência
    preferred: List[Tuple[str, str]] = field(default_factory=list)
    # Modelo fallback se todos os preferidos falharem
    fallback: Tuple[str, str] = ("opencode-go", "kimi-k2.7-code")
    # Cadeia gratuita dedicada para este domínio
    free_fallbacks: List[Tuple[str, str]] = field(default_factory=lambda: list(DEFAULT_FREE_CHAIN))


# Perfis padrão do ecossistema
DEFAULT_PROFILES: Dict[str, ModelProfile] = {
    "coding": ModelProfile(
        task_type="coding",
        description="Geração, revisão e depuração de código",
        preferred=[
            ("opencode-go", "kimi-k2.7-code"),
            ("opencode-go", "deepseek-v4-pro"),
            ("opencode-zen", "claude-sonnet-4.6"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-go", "glm-5.2"),
            ("opencode-go", "qwen3.7-max"),
            ("opencode-zen", "deepseek-r2"),
            ("opencode-zen", "deepseek-v3"),
        ],
        fallback=("opencode-go", "kimi-k2.7-code"),
        free_fallbacks=[
            ("opencode-zen", "deepseek-r2"),
            ("opencode-zen", "deepseek-v3"),
            ("google", "gemini-2.5-flash-free"),
            ("openrouter", "openrouter/free"),
        ],
    ),
    "reasoning": ModelProfile(
        task_type="reasoning",
        description="Raciocínio complexo, chain-of-thought, matemática",
        preferred=[
            ("opencode-zen", "claude-opus-4"),
            ("opencode-zen", "gpt-5.5"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "deepseek-r2"),
            ("opencode-go", "deepseek-v4-pro"),
        ],
        fallback=("opencode-zen", "claude-sonnet-4.6"),
    ),
    "academic": ModelProfile(
        task_type="academic",
        description="Escrita acadêmica, revisão por pares, MASWOS",
        preferred=[
            ("opencode-zen", "claude-opus-4"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "gpt-5.5"),
            ("opencode-go", "qwen3.7-max"),
            ("opencode-zen", "deepseek-r2"),
        ],
        fallback=("opencode-zen", "claude-opus-4"),
    ),
    "writing": ModelProfile(
        task_type="writing",
        description="Escrita criativa, edição e revisão textual",
        preferred=[
            ("opencode-zen", "claude-opus-4"),
            ("opencode-zen", "claude-sonnet-4.6"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "gpt-5"),
            ("opencode-zen", "deepseek-v3"),
        ],
        fallback=("opencode-zen", "claude-sonnet-4.6"),
    ),
    "fast": ModelProfile(
        task_type="fast",
        description="Respostas rápidas, triagem, resumos, títulos e alta frequência",
        preferred=[
            ("opencode-go", "deepseek-v4-flash"),
            ("opencode-zen", "gemini-2.5-flash"),
            ("opencode-zen", "deepseek-v3"),
            ("opencode-zen", "claude-haiku-4"),
            ("opencode-go", "kimi-k2.5"),
            ("google", "gemini-2.5-flash-free"),
        ],
        fallback=("opencode-go", "deepseek-v4-flash"),
    ),
    "math": ModelProfile(
        task_type="math",
        description="Computação matemática, estatística, modelagem formal",
        preferred=[
            ("opencode-zen", "deepseek-r2"),
            ("opencode-go", "deepseek-v4-pro"),
            ("opencode-zen", "gpt-5.5"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-go", "qwen3.7-max"),
        ],
        fallback=("opencode-go", "deepseek-v4-pro"),
    ),
    "multimodal": ModelProfile(
        task_type="multimodal",
        description="Análise de imagens, gráficos e conteúdo visual",
        preferred=[
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "gemini-2.5-flash"),
            ("opencode-zen", "gpt-5.5"),
            ("opencode-go", "minimax-m3"),
            ("google", "gemini-2.5-flash-free"),
        ],
        fallback=("opencode-zen", "gemini-2.5-pro"),
    ),
    "legal": ModelProfile(
        task_type="legal",
        description="Raciocínio jurídico, subsunção, SPEC-921/928",
        preferred=[
            ("opencode-zen", "claude-opus-4"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "gpt-5"),
            ("opencode-zen", "deepseek-r2"),
        ],
        fallback=("opencode-zen", "claude-opus-4"),
    ),
    "agentic": ModelProfile(
        task_type="agentic",
        description="Orquestração multi-agente, planejamento longo",
        preferred=[
            ("opencode-zen", "claude-opus-4"),
            ("opencode-go", "mimo-v2.5-pro"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "gpt-5.5"),
            ("opencode-zen", "deepseek-r2"),
        ],
        fallback=("opencode-zen", "claude-opus-4"),
    ),
    "quantum": ModelProfile(
        task_type="quantum",
        description="Pesquisa quântica, circuitos, VQE/QAOA e modelagem molecular",
        preferred=[
            ("opencode-zen", "deepseek-r2"),
            ("opencode-zen", "claude-opus-4"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-go", "deepseek-v4-pro"),
            ("opencode-zen", "gpt-5.5"),
        ],
        fallback=("opencode-go", "deepseek-v4-pro"),
    ),
    "video": ModelProfile(
        task_type="video",
        description="Edição de vídeos, direção audiovisual, Remotion, HDR e dublagem",
        preferred=[
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "gemini-2.5-flash"),
            ("opencode-zen", "claude-sonnet-4.6"),
            ("opencode-go", "kimi-k2.7-code"),
            ("google", "gemini-2.5-flash-free"),
        ],
        fallback=("opencode-zen", "gemini-2.5-pro"),
    ),
    "geoprocessing": ModelProfile(
        task_type="geoprocessing",
        description="Geoprocessamento, SIG, sensoriamento remoto, IBGE e DuckDB espacial",
        preferred=[
            ("opencode-go", "kimi-k2.7-code"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-go", "deepseek-v4-pro"),
            ("opencode-zen", "claude-sonnet-4.6"),
            ("opencode-zen", "deepseek-r2"),
        ],
        fallback=("opencode-go", "kimi-k2.7-code"),
    ),
    "notebooklm_colab": ModelProfile(
        task_type="notebooklm_colab",
        description="NotebookLM, Google Colab, síntese documental e notebooks executáveis",
        preferred=[
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "gemini-2.5-flash"),
            ("opencode-zen", "claude-sonnet-4.6"),
            ("opencode-go", "kimi-k2.7-code"),
            ("google", "gemini-2.5-flash-free"),
        ],
        fallback=("opencode-zen", "gemini-2.5-pro"),
    ),
    "science_maswos": ModelProfile(
        task_type="science_maswos",
        description="Pesquisa científica, PRISMA, meta-análise, LaTeX e pipeline MASWOS",
        preferred=[
            ("opencode-zen", "claude-opus-4"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "gpt-5.5"),
            ("opencode-go", "qwen3.7-max"),
            ("opencode-zen", "deepseek-r2"),
        ],
        fallback=("opencode-zen", "gemini-2.5-pro"),
    ),
    "education_br": ModelProfile(
        task_type="education_br",
        description="Educação brasileira, BNCC, SPAECE, CAEd e legislação educacional",
        preferred=[
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "gemini-2.5-flash"),
            ("opencode-zen", "claude-sonnet-4.6"),
            ("opencode-go", "qwen3.7-max"),
            ("google", "gemini-2.5-flash-free"),
        ],
        fallback=("opencode-zen", "gemini-2.5-pro"),
    ),
    "engineering_rea": ModelProfile(
        task_type="engineering_rea",
        description="Engenharia de software, REA, scanners diagnósticos e deploy",
        preferred=[
            ("opencode-go", "kimi-k2.7-code"),
            ("opencode-go", "deepseek-v4-pro"),
            ("opencode-zen", "claude-sonnet-4.6"),
            ("opencode-zen", "gemini-2.5-pro"),
            ("opencode-zen", "deepseek-r2"),
        ],
        fallback=("opencode-go", "kimi-k2.7-code"),
    ),
}


# ── Rastreador de Saúde e Cooldown Exponencial (Rate-Limit / Quota Failover) ─

@dataclass
class HealthRecord:
    failures: int = 0
    successes: int = 0
    cooldown_until: float = 0.0
    last_error: str = ""
    avg_latency_ms: float = 0.0


class ModelHealthTracker:
    """
    Controla cooldown exponencial por modelo e por provedor (quando ocorre
    bloqueio de cota no nível do provedor, ex.: 'ChatGPT usage limit reached').
    """

    def __init__(self, base_cooldown_s: float = 60.0, max_cooldown_s: float = 900.0):
        self.base_cooldown_s = base_cooldown_s
        self.max_cooldown_s = max_cooldown_s
        self._model_health: Dict[Tuple[str, str], HealthRecord] = {}
        self._provider_cooldown: Dict[str, float] = {}

    def record_failure(
        self,
        provider_id: str,
        model_id: str,
        error_kind: str = "rate_limit",
        now: Optional[float] = None,
    ) -> float:
        ts = time.time() if now is None else now
        rec = self._model_health.setdefault((provider_id, model_id), HealthRecord())
        rec.failures += 1
        rec.last_error = error_kind
        delay = min(self.max_cooldown_s, self.base_cooldown_s * (2 ** (rec.failures - 1)))
        rec.cooldown_until = ts + delay

        # Bloqueio em nível de provedor quando há esgotamento de cota/assinatura
        if error_kind in ("usage_limit", "quota_exhausted", "auth_error"):
            self._provider_cooldown[provider_id] = max(
                self._provider_cooldown.get(provider_id, 0.0), ts + delay
            )
        return delay

    def record_success(
        self,
        provider_id: str,
        model_id: str,
        latency_ms: float = 0.0,
    ) -> None:
        rec = self._model_health.setdefault((provider_id, model_id), HealthRecord())
        rec.successes += 1
        rec.failures = 0
        rec.cooldown_until = 0.0
        rec.last_error = ""
        if latency_ms > 0:
            rec.avg_latency_ms = (
                latency_ms if rec.avg_latency_ms == 0 else (0.7 * rec.avg_latency_ms + 0.3 * latency_ms)
            )
        self._provider_cooldown.pop(provider_id, None)

    def is_available(
        self,
        provider_id: str,
        model_id: str,
        now: Optional[float] = None,
    ) -> bool:
        ts = time.time() if now is None else now
        if self._provider_cooldown.get(provider_id, 0.0) > ts:
            return False
        rec = self._model_health.get((provider_id, model_id))
        if rec and rec.cooldown_until > ts:
            return False
        return True

    def snapshot(self, now: Optional[float] = None) -> Dict[str, Any]:
        ts = time.time() if now is None else now
        active_provider_cooldowns = {
            p: round(until - ts, 1)
            for p, until in self._provider_cooldown.items()
            if until > ts
        }
        active_model_cooldowns = {
            f"{p}/{m}": {
                "remaining_s": round(rec.cooldown_until - ts, 1),
                "failures": rec.failures,
                "last_error": rec.last_error,
            }
            for (p, m), rec in self._model_health.items()
            if rec.cooldown_until > ts
        }
        return {
            "provider_cooldowns_s": active_provider_cooldowns,
            "model_cooldowns": active_model_cooldowns,
            "tracked_models": len(self._model_health),
        }


# ── Classificador de demanda / profundidade ──────────────────────────────────

_FRONTIER_CUES = (
    "prova formal", "demonstracao", "teorema", "prisma", "meta-analise",
    "meta-analysis", "qualis a1", "revisao por pares", "peer review",
    "hamiltoniano", "hamiltonian", "vqe", "qaoa", "arquitetura critica",
    "auditoria juridica", "parecer juridico", "dissertacao", "tese",
    "aprofundamento maximo", "frontier",
)
_DEEP_CUES = (
    "arquitetura", "refatoracao", "refatorar", "otimizar", "debugar",
    "diagnostico", "implementar", "integracao", "pipeline", "simulacao",
    "geoprocessamento", "video", "remotion", "colab", "notebooklm",
    "artigo cientifico", "sdd", "tdd", "seguranca", "engenharia reversa",
)
_SHALLOW_CUES = (
    "resumo rapido", "titulo", "renomear", "formatar", "traduzir frase",
    "corrigir ortografia", "listar", "checar status", "triagem", "ping",
    "classificar", "extrair json", "simples", "rapido",
)


def classify_demand(
    task_text: str,
    explicit_depth: Optional[str] = None,
    explicit_task_type: Optional[str] = None,
) -> Dict[str, Any]:
    """Classifica domínio (`task_type`) e profundidade (`shallow|medium|deep|frontier`)."""
    norm = _norm(task_text)

    # 1. Profundidade
    if explicit_depth in DEPTH_TO_TARGET_TIERS:
        depth = explicit_depth
    elif any(k in norm for k in _FRONTIER_CUES):
        depth = "frontier"
    elif any(k in norm for k in _SHALLOW_CUES) and len(norm) < 160:
        depth = "shallow"
    elif any(k in norm for k in _DEEP_CUES) or len(norm) >= 240:
        depth = "deep"
    else:
        depth = "medium"

    # 2. Tipo de tarefa / domínio
    if explicit_task_type and explicit_task_type in DEFAULT_PROFILES:
        task_type = explicit_task_type
    else:
        task_type = "fast" if depth == "shallow" else "coding"
        try:
            from marceloclaro.mcp_domain_router import detect_domains
            domains = detect_domains(task_text)
            for d in domains:
                if d in DEFAULT_PROFILES:
                    task_type = d
                    break
        except Exception:
            pass
        if task_type == "coding":
            if any(w in norm for w in ("juridico", "contrato", "lei", "stf", "cnj")):
                task_type = "legal"
            elif any(w in norm for w in ("artigo", "revisao sistematica", "prisma", "abnt")):
                task_type = "academic"
            elif any(w in norm for w in ("matematica", "equacao", "estatistica", "prova")):
                task_type = "math"
            elif any(w in norm for w in ("imagem", "screenshot", "grafico", "visual")):
                task_type = "multimodal"
            elif depth == "shallow":
                task_type = "fast"

    return {
        "task_type": task_type,
        "depth": depth,
        "require_thinking": depth in ("deep", "frontier"),
        "min_quality": {"shallow": 0.72, "medium": 0.80, "deep": 0.87, "frontier": 0.92}[depth],
    }


# ── Resultado de roteamento ───────────────────────────────────────────────────

@dataclass
class RouteResult:
    """Resultado de uma decisão de roteamento consciente de custo e fallback."""
    task_type: str
    provider_id: str
    model_id: str
    profile: ModelProfile
    reason: str
    alternatives: List[Tuple[str, str]] = field(default_factory=list)
    authenticated: bool = False
    mock_mode: bool = False
    # Novos metadados de otimização de custo e resiliência
    depth: str = "medium"
    budget_mode: str = "balanced"
    tier: str = "standard"
    is_free: bool = False
    estimated_cost_usd: float = 0.0
    frontier_baseline_cost_usd: float = 0.0
    estimated_savings_pct: float = 0.0
    paid_fallbacks: List[Tuple[str, str]] = field(default_factory=list)
    free_fallbacks: List[Tuple[str, str]] = field(default_factory=list)


# ── Router ────────────────────────────────────────────────────────────────────

class ModelRouter:
    """
    Roteador central de modelos do OpenCode Ecosystem com orquestração de custos,
    profundidade de raciocínio e fallbacks cross-provider (free e pagos).
    """

    def __init__(
        self,
        profiles: Optional[Dict[str, ModelProfile]] = None,
        prefer_authenticated: bool = True,
        health_tracker: Optional[ModelHealthTracker] = None,
    ):
        self.profiles = profiles or DEFAULT_PROFILES.copy()
        self.prefer_authenticated = prefer_authenticated
        self.health = health_tracker or ModelHealthTracker()
        self._go_provider, self._go_models = _get_opencode_go()
        self._zen_provider, self._zen_models = _get_opencode_zen()
        logger.info(
            "ModelRouter inicializado — %d perfis, Go=%s, Zen=%s",
            len(self.profiles),
            "OK" if self._go_provider else "indisponível",
            "OK" if self._zen_provider else "indisponível",
        )

    def route(
        self,
        task_type: str,
        force_provider: Optional[str] = None,
        force_model: Optional[str] = None,
        require_thinking: bool = False,
        prefer_free: bool = False,
        depth: Optional[str] = None,
        budget_mode: str = "balanced",
        min_quality: Optional[float] = None,
        allow_paid_fallback: bool = True,
        estimated_input_tokens: int = 8_000,
        estimated_output_tokens: int = 2_000,
    ) -> RouteResult:
        """
        Seleciona o melhor provider + modelo equilibrando custo, profundidade e qualidade,
        construindo cadeias de fallback cross-provider (pagas e gratuitas).
        """
        if prefer_free and budget_mode == "balanced":
            budget_mode = "free_first"
        if budget_mode not in BUDGET_MODES:
            budget_mode = "balanced"

        effective_depth = depth or (
            "shallow" if task_type == "fast" else
            "frontier" if task_type in ("reasoning", "academic", "legal", "quantum", "science_maswos") else
            "medium"
        )

        profile = self.profiles.get(task_type)
        if profile is None:
            logger.warning(
                "Task type '%s' sem perfil configurado — usando 'coding' como fallback",
                task_type,
            )
            profile = self.profiles.get("coding", ModelProfile(
                task_type="coding",
                description="Fallback",
                preferred=[("opencode-go", "kimi-k2.7-code")],
            ))

        baseline_cost = estimate_call_cost_usd(
            "opencode-zen", "claude-opus-4", estimated_input_tokens, estimated_output_tokens
        )

        # Override forçado
        if force_provider and force_model:
            econ = self._get_economics(force_provider, force_model)
            est_cost = estimate_call_cost_usd(
                force_provider, force_model, estimated_input_tokens, estimated_output_tokens
            )
            return RouteResult(
                task_type=task_type,
                provider_id=force_provider,
                model_id=force_model,
                profile=profile,
                reason=f"Override forçado: {force_provider}/{force_model}",
                alternatives=[],
                authenticated=self._is_authenticated(force_provider),
                mock_mode=not self._is_authenticated(force_provider),
                depth=effective_depth,
                budget_mode=budget_mode,
                tier=econ.get("tier", "standard"),
                is_free=bool(econ.get("free", False)),
                estimated_cost_usd=est_cost,
                frontier_baseline_cost_usd=baseline_cost,
                estimated_savings_pct=self._calc_savings_pct(est_cost, baseline_cost),
            )

        # Combina candidatos do perfil + cadeia gratuita dedicada (sem duplicatas)
        pool: List[Tuple[str, str]] = []
        for pair in list(profile.preferred) + list(profile.free_fallbacks) + list(DEFAULT_FREE_CHAIN):
            if pair not in pool:
                pool.append(pair)

        candidates = self._rank_candidates(
            pool=pool,
            force_provider=force_provider,
            require_thinking=require_thinking,
            depth=effective_depth,
            budget_mode=budget_mode,
            min_quality=min_quality,
            allow_paid_fallback=allow_paid_fallback,
        )

        # Diversidade cross-provider: evita 2 modelos consecutivos do mesmo provedor no topo
        candidates = self._diversify_chain(candidates)

        if candidates:
            provider_id, model_id = candidates[0]
            rest = candidates[1:]
        else:
            # Fail-closed para free_only: nunca escalar silenciosamente para pago (#63958)
            if budget_mode == "free_only" or (budget_mode == "free_first" and not allow_paid_fallback):
                provider_id, model_id = profile.free_fallbacks[0] if profile.free_fallbacks else DEFAULT_FREE_CHAIN[0]
            else:
                provider_id, model_id = profile.fallback
            rest = []

        paid_fallbacks = [
            pair for pair in rest if not self._get_economics(pair[0], pair[1]).get("free", False)
        ]
        free_fallbacks = [
            pair for pair in rest if self._get_economics(pair[0], pair[1]).get("free", False)
        ]

        # Garante proteção fail-closed: free_only nunca lista paid_fallbacks
        if budget_mode == "free_only" or (budget_mode == "free_first" and not allow_paid_fallback):
            paid_fallbacks = []
            rest = list(free_fallbacks)
        elif budget_mode == "paid_only":
            free_fallbacks = []
            rest = list(paid_fallbacks)

        econ = self._get_economics(provider_id, model_id)
        est_cost = estimate_call_cost_usd(
            provider_id, model_id, estimated_input_tokens, estimated_output_tokens
        )
        authenticated = self._is_authenticated(provider_id)

        result = RouteResult(
            task_type=task_type,
            provider_id=provider_id,
            model_id=model_id,
            profile=profile,
            reason=self._build_reason(
                task_type,
                provider_id,
                model_id,
                require_thinking,
                authenticated,
                effective_depth,
                budget_mode,
                bool(econ.get("free", False)),
            ),
            alternatives=rest[:5],
            authenticated=authenticated,
            mock_mode=not authenticated,
            depth=effective_depth,
            budget_mode=budget_mode,
            tier=econ.get("tier", "standard"),
            is_free=bool(econ.get("free", False)),
            estimated_cost_usd=est_cost,
            frontier_baseline_cost_usd=baseline_cost,
            estimated_savings_pct=self._calc_savings_pct(est_cost, baseline_cost),
            paid_fallbacks=paid_fallbacks[:4],
            free_fallbacks=free_fallbacks[:4],
        )

        self._publish_route_event(result)
        return result

    def route_for_demand(
        self,
        task_text: str,
        budget_mode: str = "balanced",
        depth: Optional[str] = None,
        allow_paid_fallback: bool = True,
        estimated_input_tokens: int = 8_000,
        estimated_output_tokens: int = 2_000,
    ) -> Dict[str, Any]:
        """Classifica a tarefa em linguagem natural e devolve plano completo de modelo + custo + fallbacks."""
        demand = classify_demand(task_text, explicit_depth=depth)
        res = self.route(
            task_type=demand["task_type"],
            require_thinking=demand["require_thinking"],
            depth=demand["depth"],
            budget_mode=budget_mode,
            min_quality=demand["min_quality"] if budget_mode != "free_only" else None,
            allow_paid_fallback=allow_paid_fallback,
            estimated_input_tokens=estimated_input_tokens,
            estimated_output_tokens=estimated_output_tokens,
        )
        return {
            "task": task_text,
            "classification": demand,
            "selected": f"{res.provider_id}/{res.model_id}",
            "provider": res.provider_id,
            "model": res.model_id,
            "tier": res.tier,
            "is_free": res.is_free,
            "budget_mode": res.budget_mode,
            "estimated_cost_usd": res.estimated_cost_usd,
            "frontier_baseline_cost_usd": res.frontier_baseline_cost_usd,
            "estimated_savings_pct": res.estimated_savings_pct,
            "reason": res.reason,
            "paid_fallbacks": [f"{p}/{m}" for p, m in res.paid_fallbacks],
            "free_fallbacks": [f"{p}/{m}" for p, m in res.free_fallbacks],
            "health": self.health.snapshot(),
        }

    def route_and_complete(
        self,
        prompt: str,
        task_type: str = "coding",
        system: str = "",
        thinking: bool = False,
        spec_id: Optional[str] = None,
        **route_kwargs,
    ) -> Any:
        """Roteia e executa a completion com failover automático em cascata."""
        return self.route_and_complete_with_fallback(
            prompt=prompt,
            task_type=task_type,
            system=system,
            thinking=thinking,
            spec_id=spec_id,
            **route_kwargs,
        )

    def route_and_complete_with_fallback(
        self,
        prompt: str,
        task_type: str = "coding",
        system: str = "",
        thinking: bool = False,
        spec_id: Optional[str] = None,
        executor: Optional[Callable[[str, str, str, str, bool, Optional[str]], Any]] = None,
        **route_kwargs,
    ) -> Any:
        """
        Executa a completion percorrendo a cadeia selecionada (primário + fallbacks).
        Ao detectar erro de cota/rate-limit/5xx, registra cooldown no HealthTracker,
        publica evento no MetaBus e tenta automaticamente o próximo modelo saudável.
        """
        route = self.route(task_type, require_thinking=thinking, **route_kwargs)
        chain: List[Tuple[str, str]] = [(route.provider_id, route.model_id)] + list(route.alternatives)
        errors: List[str] = []

        for idx, (pid, mid) in enumerate(chain):
            if not self.health.is_available(pid, mid):
                continue
            t0 = time.time()
            try:
                if executor is not None:
                    resp = executor(pid, mid, prompt, system, thinking, spec_id)
                else:
                    provider = self._get_provider(pid)
                    if provider is None:
                        raise RuntimeError(f"Provider '{pid}' indisponível localmente")
                    resp = provider.complete(
                        prompt=prompt,
                        model=mid,
                        system=system,
                        thinking=thinking,
                        spec_id=spec_id,
                    )
                self.health.record_success(pid, mid, latency_ms=(time.time() - t0) * 1000.0)
                if idx > 0:
                    self._publish_fallback_event(
                        task_type, chain[0], (pid, mid), "recovered_via_fallback"
                    )
                return resp
            except Exception as exc:
                err_txt = str(exc).lower()
                if "usage limit" in err_txt or "quota" in err_txt:
                    kind = "usage_limit"
                elif "429" in err_txt or "rate limit" in err_txt:
                    kind = "rate_limit"
                elif "503" in err_txt or "529" in err_txt or "timeout" in err_txt:
                    kind = "server_5xx"
                else:
                    kind = "runtime_error"
                self.health.record_failure(pid, mid, error_kind=kind)
                errors.append(f"{pid}/{mid}: {exc}")
                self._publish_fallback_event(task_type, (pid, mid), None, kind)

        raise RuntimeError(
            f"Todos os modelos da cadeia falharam para '{task_type}': " + " | ".join(errors)
        )

    def list_all_models(self) -> List[Dict[str, Any]]:
        """Lista todos os modelos de todos os providers com metadados de custo."""
        models = []
        if self._go_provider:
            models.extend(self._go_provider.list_models())
        if self._zen_provider:
            models.extend(self._zen_provider.list_models())
        for m in models:
            econ = self._get_economics(m.get("provider", ""), m.get("id", m.get("model", "")))
            if econ:
                m.setdefault("cost_in_per_1m", econ["cost_in"])
                m.setdefault("cost_out_per_1m", econ["cost_out"])
                m.setdefault("free", econ["free"])
        return models

    def list_profiles(self) -> List[Dict[str, Any]]:
        """Lista os perfis de roteamento configurados."""
        return [
            {
                "task_type": p.task_type,
                "description": p.description,
                "preferred_count": len(p.preferred),
                "top_model": f"{p.preferred[0][0]}/{p.preferred[0][1]}" if p.preferred else None,
                "free_fallback": f"{p.free_fallbacks[0][0]}/{p.free_fallbacks[0][1]}" if p.free_fallbacks else None,
            }
            for p in self.profiles.values()
        ]

    def status(self) -> Dict[str, Any]:
        """Retorna o status completo do router, providers e saúde/cooldowns."""
        return {
            "profiles": len(self.profiles),
            "budget_modes": list(BUDGET_MODES),
            "providers": {
                "opencode-go": {
                    "available": self._go_provider is not None,
                    "authenticated": self._is_authenticated("opencode-go"),
                    "models": len(self._go_models),
                },
                "opencode-zen": {
                    "available": self._zen_provider is not None,
                    "authenticated": self._is_authenticated("opencode-zen"),
                    "models": len(self._zen_models),
                },
            },
            "total_models": len(self._go_models) + len(self._zen_models),
            "health": self.health.snapshot(),
        }

    # ── Privados ─────────────────────────────────────────────────────────────

    def _rank_candidates(
        self,
        pool: List[Tuple[str, str]],
        force_provider: Optional[str],
        require_thinking: bool,
        depth: str,
        budget_mode: str,
        min_quality: Optional[float],
        allow_paid_fallback: bool,
    ) -> List[Tuple[str, str]]:
        target_tiers = DEPTH_TO_TARGET_TIERS.get(depth, DEPTH_TO_TARGET_TIERS["medium"])
        scored: List[Tuple[Tuple[Any, ...], int, str, str]] = []

        for idx, (pid, mid) in enumerate(pool):
            if force_provider and pid != force_provider:
                continue
            if not self.health.is_available(pid, mid):
                continue

            meta = self._get_model_meta(pid, mid)
            econ = self._get_economics(pid, mid)
            is_free = bool(econ.get("free", meta.get("free", False)))
            tier = econ.get("tier", meta.get("tier", "free" if is_free else "standard"))
            quality = float(econ.get("quality", 0.80))
            thinking = bool(meta.get("thinking", econ.get("thinking", False)))
            cost_blended = float(econ.get("cost_in", 1.0)) + 0.25 * float(econ.get("cost_out", 4.0))

            # Guardrails de orçamento (fail-closed contra escalada silenciosa free -> pago)
            if budget_mode == "free_only" and not is_free:
                continue
            if budget_mode == "free_first" and not allow_paid_fallback and not is_free:
                continue
            if budget_mode == "paid_only" and is_free:
                continue

            if require_thinking and not thinking and budget_mode not in ("free_only",):
                continue
            if min_quality is not None and quality < min_quality and budget_mode not in ("free_only", "free_first"):
                continue

            authenticated = self._is_authenticated(pid)
            auth_score = int(self.prefer_authenticated and authenticated)

            if budget_mode in ("free_only", "free_first"):
                key = (
                    int(is_free),
                    auth_score,
                    round(quality, 3),
                    -cost_blended,
                    -idx,
                )
            elif budget_mode == "quality_first":
                key = (
                    auth_score,
                    round(quality, 3),
                    TIER_RANK.get(tier, 2),
                    -cost_blended,
                    -idx,
                )
            else:
                # balanced / paid_only: casa o tier ideal da profundidade minimizando custo
                tier_match = (
                    len(target_tiers) - target_tiers.index(tier)
                    if tier in target_tiers
                    else 0
                )
                key = (
                    auth_score,
                    tier_match,
                    -round(cost_blended, 3),
                    round(quality, 3),
                    -idx,
                )

            scored.append((key, idx, pid, mid))

        scored.sort(key=lambda item: item[0], reverse=True)
        return [(pid, mid) for _, _, pid, mid in scored]

    def _diversify_chain(self, candidates: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
        """Mantém o 1º candidato intacto e promove diversidade cross-provider nos fallbacks."""
        if len(candidates) <= 2:
            return candidates
        result = [candidates[0]]
        remaining = list(candidates[1:])
        while remaining:
            last_provider = result[-1][0]
            picked_idx = 0
            for i, (pid, _) in enumerate(remaining):
                if pid != last_provider:
                    picked_idx = i
                    break
            result.append(remaining.pop(picked_idx))
        return result

    def _get_economics(self, provider_id: str, model_id: str) -> Dict[str, Any]:
        econ = MODEL_ECONOMICS.get((provider_id, model_id))
        if econ:
            return econ
        meta = self._get_model_meta(provider_id, model_id)
        is_free = bool(meta.get("free", False))
        return {
            "cost_in": 0.0 if is_free else 1.0,
            "cost_out": 0.0 if is_free else 4.0,
            "free": is_free,
            "tier": "free" if is_free else meta.get("tier", "standard"),
            "quality": 0.85,
            "thinking": bool(meta.get("thinking", False)),
            "context": int(meta.get("context_window", 128_000)),
            "family": meta.get("family", provider_id),
        }

    def _get_model_meta(self, provider_id: str, model_id: str) -> Dict[str, Any]:
        if provider_id == "opencode-go":
            return self._go_models.get(model_id, {})
        if provider_id == "opencode-zen":
            return self._zen_models.get(model_id, {})
        return {}

    def _is_authenticated(self, provider_id: str) -> bool:
        if provider_id == "opencode-go" and self._go_provider:
            return bool(self._go_provider._api_key)
        if provider_id == "opencode-zen" and self._zen_provider:
            return bool(self._zen_provider._api_key)
        return False

    def _get_provider(self, provider_id: str):
        if provider_id == "opencode-go":
            return self._go_provider
        if provider_id == "opencode-zen":
            return self._zen_provider
        return None

    @staticmethod
    def _calc_savings_pct(est_cost: float, baseline_cost: float) -> float:
        if baseline_cost <= 0:
            return 0.0
        return round(max(0.0, (1.0 - (est_cost / baseline_cost)) * 100.0), 1)

    def _build_reason(
        self,
        task_type: str,
        provider_id: str,
        model_id: str,
        require_thinking: bool,
        authenticated: bool,
        depth: str,
        budget_mode: str,
        is_free: bool,
    ) -> str:
        parts = [
            f"task_type='{task_type}'",
            f"depth='{depth}'",
            f"budget='{budget_mode}'",
            f"modelo={'FREE:' if is_free else ''}{provider_id}/{model_id}",
        ]
        if require_thinking:
            parts.append("thinking=on")
        if not authenticated:
            parts.append("modo mock (sem chave de API)")
        return " | ".join(parts)

    def _publish_route_event(self, result: RouteResult) -> None:
        try:
            from mci.metabus import metabus
            metabus.publish_subsystem_event(
                "model-router",
                "route.selected",
                {
                    "task_type": result.task_type,
                    "depth": result.depth,
                    "budget_mode": result.budget_mode,
                    "provider": result.provider_id,
                    "model": result.model_id,
                    "is_free": result.is_free,
                    "estimated_cost_usd": result.estimated_cost_usd,
                    "savings_pct": result.estimated_savings_pct,
                    "authenticated": result.authenticated,
                    "reason": result.reason,
                },
                source_agent="model_router",
            )
        except Exception:
            pass

    def _publish_fallback_event(
        self,
        task_type: str,
        failed_pair: Tuple[str, str],
        recovered_pair: Optional[Tuple[str, str]],
        kind: str,
    ) -> None:
        try:
            from mci.metabus import metabus
            metabus.publish_subsystem_event(
                "model-router",
                "route.fallback",
                {
                    "task_type": task_type,
                    "failed": f"{failed_pair[0]}/{failed_pair[1]}",
                    "recovered": f"{recovered_pair[0]}/{recovered_pair[1]}" if recovered_pair else None,
                    "kind": kind,
                },
                source_agent="model_router",
            )
        except Exception:
            pass


# ── Singleton global ──────────────────────────────────────────────────────────

model_router = ModelRouter()

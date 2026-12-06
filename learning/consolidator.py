"""R1431 — consolida episódios de falha recorrentes em lições candidatas.

Determinístico por padrão: sem ``proposer``, o texto é um padrão com contagem,
erro e próxima ação. Com ``proposer`` (por exemplo, um LLM), o texto recebe o
rótulo ``model_proposal``; falha ou saída inválida descarta o grupo.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, Iterable, List, Optional

from learning.ledger import clean_text, make_lesson, normalize

_DIGITS = re.compile(r"\d+")


def signature(error: str) -> str:
    """Assinatura do erro: sem acento e dígitos, minúsculas, espaços colapsados."""
    return " ".join(_DIGITS.sub("#", normalize(error)).split())


def _episodes(entries: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows = [entry for entry in entries if isinstance(entry, dict)
            and isinstance(entry.get("observation"), dict)
            and entry["observation"].get("kind") == "metacognitive_episode"]
    superseded = {row["observation"].get("supersedes") for row in rows}
    superseded.discard(None)
    return [row for row in rows if row.get("id") not in superseded
            and row["observation"].get("outcome") == "failure"
            and isinstance(row["observation"].get("observed_error"), str)
            and row["observation"]["observed_error"].strip()]


def consolidate(entries: Iterable[Dict[str, Any]], *, scope: Iterable[str] = ("*",),
                min_support: int = 2,
                proposer: Optional[Callable[[Dict[str, Any]], str]] = None) -> Dict[str, Any]:
    """Agrupa falhas por assinatura e devolve lições candidatas (não grava)."""
    if type(min_support) is not int or min_support < 1:
        raise ValueError("min_support deve ser inteiro >= 1")
    groups: Dict[str, Dict[str, Any]] = {}
    for entry in _episodes(entries):
        observation = entry["observation"]
        key = signature(observation["observed_error"])
        group = groups.setdefault(key, {"signature": key, "tasks": set(), "refs": [],
                                        "example_error": clean_text(observation["observed_error"], 300),
                                        "next_action": None})
        group["tasks"].add(str(observation.get("task_id", "")))
        group["refs"].append(str(entry.get("id", "")))
        if group["next_action"] is None and isinstance(observation.get("next_action"), str) \
                and observation["next_action"].strip():
            group["next_action"] = clean_text(observation["next_action"], 240)

    candidates: List[Dict[str, Any]] = []
    discarded = {"insufficient_support": 0, "proposer_failure": 0}
    for key in sorted(groups):
        group = groups[key]
        support = len(group["tasks"])
        if support < min_support:
            discarded["insufficient_support"] += 1
            continue
        view = {"signature": key, "support": support, "example_error": group["example_error"],
                "next_action": group["next_action"], "refs": sorted(group["refs"])}
        if proposer is None:
            text = (f"Falha recorrente em {support} tarefas distintas: {group['example_error']}. "
                    f"Antes de entregar, aplicar: {group['next_action'] or 'investigar a causa e testar a correção'}.")
            kind = "consolidation"
        else:
            try:
                proposed = proposer(dict(view))
                text = clean_text(proposed)
            except Exception:  # noqa: BLE001 - proposta inválida descarta o grupo
                discarded["proposer_failure"] += 1
                continue
            kind = "model_proposal"
        candidates.append(make_lesson(text, list(scope), kind, refs=view["refs"], support=support))
    return {"candidates": candidates, "groups": len(groups), "discarded": discarded,
            "deterministic": proposer is None, "recorded": False,
            "limitation": "Assinatura lexical agrupa erros parecidos; causa raiz não é inferida."}

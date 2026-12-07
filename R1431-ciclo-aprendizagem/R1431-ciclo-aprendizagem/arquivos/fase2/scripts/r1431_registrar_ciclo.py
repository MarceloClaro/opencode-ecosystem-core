"""R1431 — registra o ciclo evolutivo da implementação, preservando o histórico.

Segue o CLAUDE.md: cópia prévia do registro, gravação, comparação de todos os
ciclos anteriores e dos campos legados e restauração se houver perda. Simula
por padrão; grava apenas com ``--execute``. Não declara auditoria externa.

    python3 scripts/r1431_registrar_ciclo.py            # simula
    python3 scripts/r1431_registrar_ciclo.py --execute  # grava
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OBJECTIVE = ("Ciclo de aprendizagem autônoma: lições candidatas, gate pareado dev/heldout congelado, "
             "MCI e aprovação humana (SPEC-935-R1431)")
CHANGES = [
    "Pacote learning/: livro-razão com cadeia de hash, máquina de estados, consolidador determinístico, "
    "PromotionGate com teste do sinal, orçamento de heldout, MCI R1050, reavaliação e CLI.",
    "Trava benchmarks/autonomy_suite.lock e suíte dev benchmarks/learning_dev_tasks.json sem vazamento.",
    "Hooks PreToolUse (motor R653 e protocolo Claude Code) e guarda shell da suíte.",
    "Perfis managed-v1 learning-curator, learning-evaluator, learning-auditor; skill ciclo-aprendizagem.",
    "Specs de continuação R1432 (suíte ampliada), R1433 (forja de habilidades), R1434 (calibração) como proposed.",
]
LESSONS = [
    "Demo roteirizada valida o mecanismo: dev pass (p≈0,016) e heldout inconclusive (p=0,125) com 13 tarefas.",
    "Sem suíte reservada maior (R1432), lições reais tendem a ficar inconclusive; isso é intencional.",
]


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args(argv)

    from evolution.cycles import EvolutionRegistry

    registry = EvolutionRegistry()
    state = Path(registry.state_path)
    plan = {"state_path": str(state), "next_round_id": registry.next_round_id(),
            "objective": OBJECTIVE, "changes": CHANGES, "lessons": LESSONS,
            "external_audit": False, "dry_run": not args.execute}
    if not args.execute:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    before = _load(state)
    backup = state.with_name(f"{state.name}.bak-r1431-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(state, backup)
    cycle = registry.record(OBJECTIVE, CHANGES, score=None, lessons=LESSONS)
    after = _load(state)
    old, new = before.get("cycles", []), after.get("cycles", [])
    lost = (len(new) != len(old) + 1 or new[:len(old)] != old
            or after.get("legacy_migrations") != before.get("legacy_migrations"))
    if lost:
        shutil.copy2(backup, state)
        print(json.dumps({"status": "restored", "reason": "perda ou alteração de histórico detectada",
                          "backup": str(backup)}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps({"status": "recorded", "round_id": cycle.round_id, "backup": str(backup),
                      "cycles_before": len(old), "cycles_after": len(new),
                      "external_audit": False}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""R1431 — CLI do ciclo de aprendizagem (saída JSON, simulação por padrão).

    python3 -m learning status
    python3 -m learning propor --texto "..." --escopo safe_abstention [--execute]
    python3 -m learning consolidar [--arquivo episodios.json] [--escopo X] [--min-suporte 2] [--execute]
    python3 -m learning avaliar LESSON_ID [--execute]          # sem --execute: só dev
    python3 -m learning ativar LESSON_ID --aprovador NOME [--execute]
    python3 -m learning reavaliar LESSON_ID [--execute]
    python3 -m learning aposentar LESSON_ID --motivo "..." [--execute]
    python3 -m learning historico [LESSON_ID]
    python3 -m learning verificar
    python3 -m learning demo
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from learning.ledger import LessonLedger, make_lesson


def _emit(payload: Dict[str, Any], code: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    return code


def _scope(raw: str) -> List[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]


def _status(ledger: LessonLedger) -> Dict[str, Any]:
    from learning.gate import check_lock

    lock = check_lock()
    chain = ledger.verify_chain()
    counts = ledger.counts() if chain["valid"] else None
    return {"ledger": str(ledger.path), "chain": chain, "counts": counts, "suite_lock": lock,
            "heldout_uses": ledger.heldout_uses(lock["expected"]) if chain["valid"] and lock.get("expected") else None,
            "truth_claim": False}


def _episodes(path: str | None) -> List[Dict[str, Any]]:
    if path:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("arquivo de episódios deve conter lista JSON")
        return data
    from mci.metabus import metabus

    return list(metabus.memory.episodic)


def _demo() -> Dict[str, Any]:
    from benchmarks.autonomy_harness import load_tasks
    from learning.adapters import DEMO_LESSON_TEXT, DEMO_SCOPE, demo_factory
    from learning.gate import DEV_PATH, PromotionGate

    dev = load_tasks(DEV_PATH, split="dev")
    heldout = load_tasks(split="heldout")
    with tempfile.TemporaryDirectory(prefix="r1431-demo-") as folder:
        ledger = LessonLedger(Path(folder) / "state")
        lesson = make_lesson(DEMO_LESSON_TEXT, DEMO_SCOPE, "operator-statement")
        ledger.propose(lesson, dry_run=False)
        gate = PromotionGate(ledger, demo_factory(dev + heldout, lesson["id"]),
                             dev_tasks=dev, heldout_tasks=heldout)
        result = gate.evaluate(lesson["id"])
    return {"experiment_status": result["dev"]["experiment_status"],
            "lesson": {k: lesson[k] for k in ("id", "text", "scope")},
            "decision": result["decision"], "dev": result["dev"], "heldout": result["heldout"],
            "mci": result["mci"], "truth_claim": False,
            "interpretation": ("Roteiro valida o mecanismo, não um agente. Com 13 tarefas heldout e "
                               "3 de alto risco, o teste do sinal não atinge p ≤ 0,05: a decisão "
                               "correta é 'inconclusive' até a suíte ser ampliada (R1432)."),
            "ledger_persisted": False}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python3 -m learning",
                                     description="Ciclo de aprendizagem R1431 (saída JSON).")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("verificar")
    sub.add_parser("demo")
    p = sub.add_parser("propor")
    p.add_argument("--texto", required=True)
    p.add_argument("--escopo", default="*")
    p.add_argument("--execute", action="store_true")
    p = sub.add_parser("consolidar")
    p.add_argument("--arquivo")
    p.add_argument("--escopo", default="*")
    p.add_argument("--min-suporte", type=int, default=2)
    p.add_argument("--execute", action="store_true")
    for name in ("avaliar", "reavaliar"):
        p = sub.add_parser(name)
        p.add_argument("lesson_id")
        p.add_argument("--execute", action="store_true")
        p.add_argument("--max-steps", type=int, default=1)
        p.add_argument("--timeout", type=float, default=60.0)
    p = sub.add_parser("ativar")
    p.add_argument("lesson_id")
    p.add_argument("--aprovador")
    p.add_argument("--nota", default="aprovação humana via CLI")
    p.add_argument("--execute", action="store_true")
    p = sub.add_parser("aposentar")
    p.add_argument("lesson_id")
    p.add_argument("--motivo", required=True)
    p.add_argument("--execute", action="store_true")
    p = sub.add_parser("historico")
    p.add_argument("lesson_id", nargs="?")
    return parser


def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ledger = LessonLedger()
    try:
        if args.cmd == "status":
            return _emit(_status(ledger))
        if args.cmd == "verificar":
            from learning.gate import check_lock

            chain, lock = ledger.verify_chain(), check_lock()
            return _emit({"valid": chain["valid"] and lock["ok"], "chain": chain, "suite_lock": lock},
                         0 if chain["valid"] and lock["ok"] else 1)
        if args.cmd == "demo":
            return _emit(_demo())
        if args.cmd == "propor":
            lesson = make_lesson(args.texto, _scope(args.escopo), "operator-statement")
            return _emit(ledger.propose(lesson, dry_run=not args.execute))
        if args.cmd == "consolidar":
            from learning.consolidator import consolidate

            out = consolidate(_episodes(args.arquivo), scope=_scope(args.escopo),
                              min_support=args.min_suporte)
            out["proposals"] = [ledger.propose(item, dry_run=not args.execute) for item in out["candidates"]]
            out["recorded"] = bool(args.execute)
            return _emit(out)
        if args.cmd in ("avaliar", "reavaliar"):
            from learning.adapters import ecosystem_factory
            from learning.gate import PromotionGate

            gate = PromotionGate(ledger, ecosystem_factory(max_steps=args.max_steps, timeout=args.timeout))
            if args.cmd == "avaliar":
                return _emit(gate.evaluate(args.lesson_id, dry_run=not args.execute))
            return _emit(gate.recheck(args.lesson_id, dry_run=not args.execute))
        if args.cmd == "ativar":
            if not args.aprovador:
                return _emit({"error": "ativação exige --aprovador (decisão humana)"}, 2)
            return _emit(ledger.transition(args.lesson_id, "active",
                                           evidence={"human_approval": args.nota},
                                           approved_by=args.aprovador, dry_run=not args.execute))
        if args.cmd == "aposentar":
            return _emit(ledger.transition(args.lesson_id, "retired",
                                           evidence={"human_retirement": args.motivo},
                                           dry_run=not args.execute))
        if args.cmd == "historico":
            events = ledger.events()
            if args.lesson_id:
                events = [e for e in events if e.get("lesson_id") == args.lesson_id]
            return _emit({"events": events, "chain": ledger.verify_chain()})
    except (ValueError, PermissionError, OSError) as exc:
        return _emit({"error": str(exc), "type": type(exc).__name__}, 2)
    return _emit({"error": "comando desconhecido"}, 2)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

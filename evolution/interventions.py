"""R1439 — intervenções humanas por ciclo evolutivo.

Intervenção é uma mensagem da pessoa, ou uma resposta dela à ferramenta de
pergunta, em uma sessão principal do OpenCode, desde o ciclo anterior registrado
na mesma sessão. O banco de sessões é lido sem escrita e nenhum texto sai dele:
a consulta usa horários, tipos, nomes de ferramenta e se o ciclo foi citado.

    python -m evolution.interventions [--por-ciclo]

Sessões de outros programas (Claude Code, Codex) não estão nesse banco. Só
compare medições com o mesmo critério.

Critério r1441-v2 (muda o r1439-v1 depois da auditoria cruzada do R1441): o identificador do
ciclo é delimitado dos dois lados ("XR1" não cita "R1") e a resposta à ferramenta de pergunta
conta pelo horário em que foi respondida, não pelo da criação da mensagem do assistente. Com os
dados desta máquina o efeito foi pequeno: 2 de 186 ciclos mudaram em uma intervenção, e a mediana e
a média ficaram iguais.
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
CRITERION = "r1441-v2"
DATABASE = Path.home() / ".local/share/opencode/opencode.db"

# Sessões principais cujo assistente trabalhava no instante do registro do ciclo.
# O GLOB delimita o identificador dos dois lados: "R1" não casa com "R10" nem com "XR1".
WORKING = """
    SELECT DISTINCT m.session_id, m.data GLOB :pattern
    FROM session_message m JOIN session_v2 s ON s.id = m.session_id
    WHERE s.directory = :directory AND s.parent_id IS NULL AND m.type = 'assistant'
      AND :moment BETWEEN m.time_created AND m.time_updated
"""
INTERVENTIONS = """
    SELECT (SELECT count(*) FROM session_message
            WHERE session_id = :session AND type = 'user'
              AND time_created > :since AND time_created <= :moment)
         + (SELECT count(*) FROM session_message m, json_each(m.data, '$.content') part
            WHERE m.session_id = :session AND m.type = 'assistant'
              AND json_extract(part.value, '$.time.completed') > :since
              AND json_extract(part.value, '$.time.completed') <= :moment
              AND json_extract(part.value, '$.name') = 'question'
              AND json_extract(part.value, '$.state.status') = 'completed')
"""


def measure(database: Path, cycles: list[dict], directory: str,
            stats: dict | None = None) -> list[tuple[dict, int | None]]:
    """Pares (ciclo, intervenções); ``None`` quando não há uma única sessão de origem.

    ``stats`` recebe a cobertura: ciclos informados, anteriores ao banco e com
    identificador inválido. Sem isso a taxa pareceria cobrir todo o histórico.
    """
    rows = []
    previous: dict[str, int] = {}
    if stats is not None:
        stats.update({"ciclos_informados": len(cycles), "anteriores_ao_banco": 0,
                      "identificador_invalido": 0})
    with closing(sqlite3.connect(f"file:{database}?mode=ro", uri=True)) as db:
        start, = db.execute("SELECT min(time_created) FROM session_message").fetchone()
        for cycle in sorted(cycles, key=lambda cycle: cycle["timestamp"]):
            round_id = cycle.get("round_id")
            if not isinstance(round_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", round_id):
                if stats is not None:
                    stats["identificador_invalido"] += 1
                continue
            moment = int(cycle["timestamp"] * 1000)
            if start is None or moment < start:
                if stats is not None:
                    stats["anteriores_ao_banco"] += 1
                continue
            working = db.execute(WORKING, {"pattern": f"*[^A-Za-z0-9_]{round_id}[^A-Za-z0-9_]*",
                                           "directory": directory, "moment": moment}).fetchall()
            sessions = {session for session, _ in working}
            if len(sessions) > 1:
                sessions = {session for session, cited in working if cited}
            count = None
            if len(sessions) == 1:
                session, = sessions
                count, = db.execute(INTERVENTIONS, {
                    "session": session, "since": previous.get(session, 0), "moment": moment}).fetchone()
                previous[session] = moment
            rows.append((cycle, count))
    return rows


def report(rows: list[tuple[dict, int | None]]) -> dict:
    weeks = defaultdict(list)
    for cycle, count in rows:
        if count is not None:
            moment = datetime.fromtimestamp(cycle["timestamp"], tz=timezone.utc).astimezone()
            weeks[moment.strftime("%G-S%V")].append(count)
    known = [count for week in weeks.values() for count in week]
    return {
        "criterio": CRITERION,
        "ciclos": len(rows),
        "atribuidos": len(known),
        "mediana": median(known) if known else None,
        "media": round(mean(known), 2) if known else None,
        "por_semana": {week: {"ciclos": len(values), "mediana": median(values)}
                       for week, values in weeks.items()},
    }


def main() -> int:
    if not DATABASE.exists():
        print(f"Banco de sessões do OpenCode não encontrado: {DATABASE}", file=sys.stderr)
        return 2
    cycles = json.loads((ROOT / "evolution/cycles.json").read_text(encoding="utf-8"))["cycles"]
    dated = [cycle for cycle in cycles if isinstance(cycle.get("timestamp"), (int, float))]
    stats = {"ciclos_no_arquivo": len(cycles), "ciclos_sem_data": len(cycles) - len(dated)}
    rows = measure(DATABASE, dated, str(ROOT), stats)
    result = {**report(rows), **stats}
    if "--por-ciclo" in sys.argv:
        result["por_ciclo"] = [[cycle["round_id"], count] for cycle, count in rows]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

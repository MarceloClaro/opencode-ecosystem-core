"""R1441: gera os recibos de GREEN, de mutação e do custo dos portões, para que os números saiam de
execuções e não de memória.

    .venv/bin/python benchmarks/r1441_gate_wiring/receipts.py green     # reports/r1441/green.json
    .venv/bin/python benchmarks/r1441_gate_wiring/receipts.py mutacao   # reports/r1441/mutacao.json
    .venv/bin/python benchmarks/r1441_gate_wiring/receipts.py portoes   # reports/r1441/tempo-portoes.tsv (~5 min)
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/r1441"
INTEGRATION = "tests/test_r1441_gates_no_orquestrador.py"
RULES = "tests/test_r1441_gate_rules.py"
GATES = ("publicacao", "submissao", "alegacoes", "auditoria", "registro", "guardiao", "entrega")


def sha(path: str) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(command: list[str], timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=timeout, check=False)


def green() -> dict:
    command = [sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider", INTEGRATION, RULES,
               "-rfEp", "--tb=line"]
    done = run(command, 1500)
    output = done.stdout + done.stderr
    result = re.search(r"(\d+ passed.*|\d+ failed.*)", output)
    red = json.loads((OUT / "red.json").read_text(encoding="utf-8"))
    receipt = {
        "schema": "tdd-phase-v1", "fase": "green", "spec": "SPEC-935-R1441", "registrado_em": now(),
        "comando": " ".join(["python", *command[1:]]), "codigo_de_saida": done.returncode,
        "resultado": result.group(1) if result else output[-400:],
        "falharam": sorted(set(re.findall(r"^FAILED \S+?::(\S+)", output, re.MULTILINE))),
        "erros": sorted(set(re.findall(r"^ERROR \S+?::(\S+)", output, re.MULTILINE))),
        "sha256": {name: sha(name) for name in ("marceloclaro/adoption_gates.py", "marceloclaro/orchestrator.py",
                                                INTEGRATION, RULES, "scripts/gate_mutation_adocoes.py")},
        "red_de_referencia": {"registrado_em": red["registrado_em"], "resultado": red["resultado"],
                              "teste_sha256": red["teste_sha256"]},
        "nota": "A suíte de integração ganhou testes depois do RED, e a auditoria cruzada mudou o contrato de um deles "
                "(artefato fora da raiz: antes 'não aciona nada', agora 'não aciona gate mas fica registrado como não "
                "verificado'); os outros testes do RED seguem na suíte. O ledger formal do TDD segue quebrado; este "
                "recibo é a evidência simples de GREEN.",
    }
    (OUT / "green.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return receipt


def mutation() -> dict:
    def timed(command: list[str]) -> dict:
        started = time.perf_counter()
        done = run(command, 1800)
        seconds = round(time.perf_counter() - started, 1)
        found = re.search(r"(\d+) regras, (\d+) (?:sem proteção|sobrevivem)", done.stdout)
        return {"codigo_de_saida": done.returncode, "regras": int(found[1]), "sobreviventes": int(found[2]),
                "segundos": seconds, "saida": done.stdout.strip()[:400]}

    result = timed([sys.executable, "scripts/gate_mutation_adocoes.py"])
    control = timed([sys.executable, "benchmarks/r1441_gate_wiring/controle_vacuidade.py"])
    control["coerente"] = control["regras"] == result["regras"] and control["sobreviventes"] == control["regras"]
    costs = OUT / "tempo-portoes.tsv"
    gates = []
    if costs.exists():
        for line in costs.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) == 4:
                gates.append({"portao": parts[0], "segundos": float(parts[1]), "codigo_de_saida": int(parts[2]),
                              "resumo": parts[3]})
    receipt = {
        "schema": "mutation-receipt-v1", "spec": "SPEC-935-R1441", "registrado_em": now(),
        "alvo": "marceloclaro/adoption_gates.py", "casos": RULES,
        "motor_descricao": "scripts/gate_mutation.py (R1439), apontado por scripts/gate_mutation_adocoes.py",
        "sha256": {name: sha(name) for name in ("marceloclaro/adoption_gates.py", RULES,
                                                "scripts/gate_mutation_adocoes.py", "scripts/gate_mutation.py")},
        "redundantes_declaradas": [],
        "resultado": result,
        "controle_de_vacuidade": {
            "o_que_e": "o mesmo motor com um único caso que só importa o módulo; toda regra tem de sobreviver",
            **control},
        "custo_dos_portoes_do_r1439": {
            "nota": "tempo de cada portão no motor, nesta máquina; ordem de grandeza, não benchmark; "
                    "gerado por `receipts.py portoes`",
            "portoes": gates, "total_segundos": round(sum(g["segundos"] for g in gates), 1)},
        "limite": "a mutação desliga condições da árvore sintática; não reescreve o algoritmo nem mede a semântica.",
    }
    if not (control["coerente"] and result["sobreviventes"] == 0):
        raise SystemExit(f"mutação não fecha: {result} / controle {control}")
    (OUT / "mutacao.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return receipt


def gates_cost() -> None:
    lines = []
    for gate in GATES:
        start = time.perf_counter()
        done = run([sys.executable, "scripts/gate_mutation.py", gate], 1800)
        lines.append("\t".join([gate, f"{time.perf_counter() - start:.1f}", str(done.returncode),
                                done.stdout.splitlines()[0] if done.stdout else ""]))
    (OUT / "tempo-portoes.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str]) -> int:
    action = argv[1] if len(argv) == 2 else ""
    if action == "green":
        print(green()["resultado"])
    elif action == "mutacao":
        receipt = mutation()
        print(receipt["resultado"]["regras"], "regras,", receipt["resultado"]["sobreviventes"], "sem proteção; controle",
              receipt["controle_de_vacuidade"]["sobreviventes"], "sobrevivem")
    elif action == "portoes":
        gates_cost()
    else:
        raise SystemExit(__doc__)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

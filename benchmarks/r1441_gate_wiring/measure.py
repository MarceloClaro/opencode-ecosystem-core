"""R1441: mede o que o orquestrador faz com entregas defeituosas, antes e depois da ligação dos gates.

O mesmo critério vale nas duas medições: ``CRITERION``, o SHA-256 deste arquivo e o commit do corpus
entram no recibo, e ``compare.py`` recusa comparar recibos que divirjam em algum deles.

Uso, na raiz do repositório:

    .venv/bin/python benchmarks/r1441_gate_wiring/measure.py antes  reports/r1441/antes.json
    .venv/bin/python benchmarks/r1441_gate_wiring/measure.py depois reports/r1441/depois.json

As entradas não dependem da ligação: as raízes temporárias saem do commit ``CORPUS_COMMIT`` e a
execução usa ``MarceloClaroOrchestrator.report_completion``, o método real, sem carregar agentes.
"""
from __future__ import annotations

import hashlib
import io
import json
import logging
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

REPO = Path(__file__).resolve().parents[2]
CORPUS_COMMIT = "83fb45c6a87e5368e3fd2d48bc6481925edb6c55"
SCHEMA = "gate-wiring-measure-v1"
PASSPHRASE = "senha-de-teste-do-corpus"

CRITERION = """\
> **Unidade:** uma entrega passada a `MarceloClaroOrchestrator.report_completion` (método real,
> orquestrador sem agentes carregados, como em `tests/test_r828_*`). Os grupos A, C e D rodam em modo
> SDD legado (`strict_sdd=False`) para isolar o efeito da camada nova; o grupo B roda no gate SDD.
> **Reprovada** se `task.complete` sai com `status=failed` **e** o Trust Engine recebe
> `success=False` **e** a Token Economy resolve com `success=False`. **Aceita** se
> `status=completed` e os dois recebem `True`.
> **Corpus fixo** (arquivos do commit `83fb45c6a87e5368e3fd2d48bc6481925edb6c55`):
> A = 11 falhas que só os gates das adoções detectam (4 desvios reais do README no R1439, fatos.json
> adulterado, número marcado sem fonte, 4 alegações de cegamento inválidas, 1 regra de portão sem
> caso de teste); B = 2 falhas que o gate SDD já reprova (controle); C = 8 entregas corretas; D = 3
> entregas sem declaração, subconjunto de C, para neutralidade.
> **Métricas:** M1 detecção em A = reprovadas/11; M2 falsos positivos em C = reprovadas/8; M3
> controle B = reprovadas/2; M4 neutralidade D = SHA-256 do `task.complete` igual antes e depois;
> M5 custo = mediana de `report_completion` por caso, 15 repetições (3 nos que rodam subprocesso).
> **Aceite da ligação:** M1 = 11/11 depois; M2 = 0/8; M3 = 2/2 antes e depois; M4 igual; M5 em D:
> mediana depois ≤ mediana antes + 5 ms.
> **Limites declarados:** as falhas foram injetadas por quem implementou os gates; corpus pequeno;
> orquestrador sem agentes carregados; uma máquina; sem validação externa.
"""

MUTATION_TREE = ["scripts", "evolution", "mci", "sdd", "scientific_lab", "marceloclaro", "trust",
                 "tests/test_r1439_gate_rules.py", "tests/conftest.py", "pytest.ini"]
HISTORICAL_DRIFT = {"A01": ("r1050.nos", 584), "A02": ("r1050.arestas", 776),
                    "A03": ("r1050.agentes", 337), "A04": ("r1050.skills", 54)}


@dataclass
class Case:
    id: str
    group: str  # A falha só dos gates novos; B controle do gate SDD; C correta
    name: str
    result: Any
    root: Path | None = None
    strict: bool = False
    spec: str | None = None
    neutral: bool = False
    repetitions: int = 15


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, check=True).stdout


def extract(paths: list[str], dest: Path) -> None:
    """Copia caminhos do commit fixado, sem tocar a árvore de trabalho."""
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(git("archive", CORPUS_COMMIT, *paths))) as tar:
        tar.extractall(dest, filter="data")


# --- raízes temporárias ---------------------------------------------------

def docs_root(dest: Path) -> tuple[Path, int]:
    """Guias, fatos e fontes do commit fixado; confere que o corpus limpo está limpo."""
    from scripts.reconcile_operational_docs import DOCUMENTS, synchronize

    facts = json.loads(git("show", f"{CORPUS_COMMIT}:docs/fatos.json"))
    sources = sorted({fact["fonte"] for fact in facts.values()})
    extract([*DOCUMENTS, "opencode.json", "docs/fatos.json", *sources], dest)
    checks = int(re.search(r"\*\*(\d+) checks\*\*", (dest / "README.md").read_text(encoding="utf-8"))[1])
    pending = synchronize(dest, checks)
    if pending:
        raise SystemExit(f"o corpus limpo não está limpo em {CORPUS_COMMIT[:8]}: {pending}")
    return dest, checks


def copy_root(base: Path, dest: Path) -> Path:
    shutil.copytree(base, dest)
    return dest


def set_marker(root: Path, fact: str, value: int) -> None:
    path = root / "README.md"
    text, count = re.subn(rf"(<!-- fato:{re.escape(fact)}(?::\S+)? -->).*?(<!-- /fato -->)",
                          rf"\g<1>{value}\g<2>", path.read_text(encoding="utf-8"), count=1)
    if count != 1:
        raise SystemExit(f"marcador {fact} não encontrado no README do corpus")
    path.write_text(text, encoding="utf-8")


def mutation_root(dest: Path, *, unprotected_rule: bool) -> Path:
    extract(MUTATION_TREE, dest)
    if unprotected_rule:
        path = dest / "evolution/cycles.py"
        text = path.read_text(encoding="utf-8")
        start = text.index('        """Registra um ciclo que JÁ passou pelo EvolutionAuditGate (auditado).')
        end = text.index('"""', start + 10) + 3
        rule = '\n        if len(objective) > 10_000:\n            raise ValueError("objetivo longo demais")\n'
        path.write_text(text[:end] + rule + text[end:], encoding="utf-8")
    return dest


def guardian_root(dest: Path, contract: str, *, judged: str | None, tweak_contract: bool = False,
                  receipt: bool = False) -> Path:
    """Contrato real selado e, se pedido, julgado pelo guardião do repositório."""
    from scientific_lab import blind_guardian as guardian

    root, custody = dest / "repo", dest / "custody"
    root.mkdir(parents=True)
    references, tolerances = {"pooled_or": 0.4746, "tau2": 0.3378}, {"pooled_or": 1e-3, "tau2": 1e-3}
    guardian.seal(contract, references, tolerances, PASSPHRASE, root=root, custody=custody)
    if judged:
        observed = dict(references) if judged == "pass" else {"pooled_or": 0.9, "tau2": 0.3378}
        guardian.judge(contract, observed, PASSPHRASE, root=root, custody=custody)
    if tweak_contract:
        path = root / "reports/guardian" / contract / "contract.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["tolerances"]["pooled_or"] = 0.5
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    if receipt:
        target = root / "reports/r1054/real-meta-benchmark.json"
        target.parent.mkdir(parents=True)
        target.write_bytes(git("show", f"{CORPUS_COMMIT}:reports/r1054/real-meta-benchmark.json"))
    return root


def claim(contract: str, reported: str, receipt: str | None = None) -> dict:
    item = {"type": "blinded_replication", "contract_id": contract, "reported": reported}
    if receipt:
        item["receipt"] = receipt
    return {"output": "replicação cega concluída", "claims": [item]}


def touched(*paths: str) -> dict:
    return {"output": "arquivos atualizados", "artifacts": list(paths)}


# --- corpus ---------------------------------------------------------------

def build_corpus(work: Path) -> list[Case]:
    base, _ = docs_root(work / "docs-base")
    cases: list[Case] = []

    for case_id, (fact, old) in HISTORICAL_DRIFT.items():
        root = copy_root(base, work / case_id)
        set_marker(root, fact, old)
        cases.append(Case(case_id, "A", f"README com o valor antigo de {fact} ({old})", touched("README.md"), root))

    root = copy_root(base, work / "A05")
    facts = json.loads((root / "docs/fatos.json").read_text(encoding="utf-8"))
    facts["r1050.nos"]["valor"] = 584
    (root / "docs/fatos.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    cases.append(Case("A05", "A", "fatos.json adulterado", touched("docs/fatos.json"), root))

    root = copy_root(base, work / "A06")
    with (root / "README.md").open("a", encoding="utf-8") as handle:
        handle.write("\n<!-- fato:inventado -->99<!-- /fato -->\n")
    cases.append(Case("A06", "A", "número marcado sem fonte", touched("README.md"), root))

    cases.append(Case("A07", "A", "cegamento: contrato selado e nunca julgado",
                      claim("a07", "pass"), guardian_root(work / "A07", "a07", judged=None)))
    cases.append(Case("A08", "A", "cegamento: contrato alterado depois do veredito",
                      claim("a08", "pass"), guardian_root(work / "A08", "a08", judged="pass", tweak_contract=True)))
    cases.append(Case("A09", "A", "cegamento: veredito fail alegado como pass",
                      claim("a09", "pass"), guardian_root(work / "A09", "a09", judged="fail")))
    cases.append(Case("A10", "A", "cegamento: recibo que declara referência visível",
                      claim("a10", "pass", "reports/r1054/real-meta-benchmark.json"),
                      guardian_root(work / "A10", "a10", judged="pass", receipt=True)))
    cases.append(Case("A11", "A", "regra nova de portão sem caso de teste",
                      touched("evolution/cycles.py"), mutation_root(work / "A11", unprotected_rule=True), repetitions=3))

    cases.append(Case("B01", "B", "controle: modo estrito sem spec vinculada", {"output": "entrega sem vínculo"}, strict=True))
    cases.append(Case("B02", "B", "controle: spec inexistente", {"output": "alegação sem contrato"},
                      spec="SPEC-935-INEXISTENTE-R1441"))

    cases.append(Case("C01", "C", "fatos consistentes", touched("README.md", "docs/fatos.json"),
                      copy_root(base, work / "C01")))
    cases.append(Case("C02", "C", "cegamento válido: pass alegado, pass julgado", claim("c02", "pass"),
                      guardian_root(work / "C02", "c02", judged="pass")))
    cases.append(Case("C03", "C", "cegamento honesto: fail alegado, fail julgado", claim("c03", "fail"),
                      guardian_root(work / "C03", "c03", judged="fail")))
    cases.append(Case("C04", "C", "portão sem alteração", touched("evolution/cycles.py"),
                      mutation_root(work / "C04", unprotected_rule=False), repetitions=3))
    cases.append(Case("C05", "C", "entrega em texto, sem declaração", "análise concluída", neutral=True))
    cases.append(Case("C06", "C", "entrega estruturada, sem declaração", {"output": "análise concluída"}, neutral=True))
    cases.append(Case("C07", "C", "artefatos fora do escopo dos gates",
                      touched("docs/ADOCOES_M1_R1439.md", "tests/test_x.py"), neutral=True))
    cases.append(Case("C08", "C", "fonte de fato sem alteração", touched("reports/r1050/macro-network.json"),
                      copy_root(base, work / "C08")))
    return cases


# --- execução -------------------------------------------------------------

def run_case(module: Any, case: Case) -> dict:
    samples: list[float] = []
    calls: list[tuple] = []  # sempre a mesma lista: guarda só a última repetição
    error = None
    for _ in range(case.repetitions):
        calls.clear()
        memory = SimpleNamespace(
            confidence_ledger={},
            add_reflection=lambda **kw: calls.append(("reflection", kw.get("score"))),
            record_observation=lambda **kw: calls.append(("observation", None)))
        module.metabus = SimpleNamespace(memory=memory, publish=lambda topic, payload, **kw: calls.append((topic, payload)))
        primary = module.MarceloClaroOrchestrator.__new__(module.MarceloClaroOrchestrator)
        task = f"T-{case.id}"
        primary.id, primary.strict_sdd, primary.results = "marceloclaro", case.strict, {}
        primary.task_specs = {task: case.spec} if case.spec else {}
        primary.task_stakes = {task: {"agent": "agente-teste"}}
        primary.trust = SimpleNamespace(learn=lambda action_id, success: calls.append(("trust", success)))
        primary.economy = SimpleNamespace(resolve=lambda task_id, success: calls.append(("stake", success)))
        primary.adoption_gates_root = case.root  # sem efeito antes da ligação
        start = time.perf_counter()
        try:
            primary.report_completion(task, "agente-teste", case.result, True)
        except Exception as exc:  # noqa: BLE001 - a ligação quebrada também é um resultado
            error = f"{type(exc).__name__}: {exc}"
        samples.append(time.perf_counter() - start)

    event = next((payload for topic, payload in calls if topic == "task.complete"), None)
    trust = [value for topic, value in calls if topic == "trust"]
    stake = [value for topic, value in calls if topic == "stake"]
    status = event["status"] if event else None
    if status == "failed" and trust == [False] and stake == [False]:
        outcome = "reprovada"
    elif status == "completed" and trust == [True] and stake == [True]:
        outcome = "aceita"
    else:
        outcome = "indefinida"
    gates = (event or {}).get("adoption_gates")
    return {
        "id": case.id, "group": case.group, "name": case.name, "neutral": case.neutral,
        "strict_sdd": case.strict, "spec": case.spec,
        "repetitions": case.repetitions, "status": status, "trust": trust, "stake": stake,
        "outcome": outcome, "error": error,
        "seconds_median": statistics.median(samples), "seconds_min": min(samples), "seconds_max": max(samples),
        "task_complete_sha256": hashlib.sha256(json.dumps(event, sort_keys=True, default=str).encode()).hexdigest()
        if event else None,
        "adoption_gates": {key: gates.get(key) for key in ("passed", "applicable", "reasons")}
        if isinstance(gates, dict) else None,
    }


def summarize(rows: list[dict]) -> dict:
    def count(group: str, outcome: str) -> str:
        members = [row for row in rows if row["group"] == group]
        return f"{sum(row['outcome'] == outcome for row in members)}/{len(members)}"

    def median_ms(selected: list[dict]) -> float:
        return round(statistics.median(row["seconds_median"] for row in selected) * 1000, 3)

    neutral = [row for row in rows if row["neutral"]]
    declared = [row for row in rows if row["group"] == "C" and not row["neutral"]]
    return {
        "M1_deteccao_A": count("A", "reprovada"),
        "M2_falsos_positivos_C": count("C", "reprovada"),
        "M3_controle_B": count("B", "reprovada"),
        "M4_task_complete_sha256_D": {row["id"]: row["task_complete_sha256"] for row in neutral},
        "M5_mediana_ms": {"D_neutras": median_ms(neutral), "C_com_declaracao": median_ms(declared),
                          "A_falhas": median_ms([row for row in rows if row["group"] == "A"])},
        "indefinidas": [row["id"] for row in rows if row["outcome"] == "indefinida"],
    }


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in {"antes", "depois"}:
        raise SystemExit(__doc__)
    label, out = argv[1], Path(argv[2])
    sys.path.insert(0, str(REPO))
    logging.disable(logging.CRITICAL)
    import marceloclaro.orchestrator as module
    from scripts.reconcile_operational_docs import DOCUMENTS

    original = module.metabus
    with tempfile.TemporaryDirectory(prefix="r1441-") as tmp:
        try:
            rows = [run_case(module, case) for case in build_corpus(Path(tmp))]
        finally:
            module.metabus = original
    receipt = {
        "schema": SCHEMA, "label": label,
        "measured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_head": git("rev-parse", "HEAD").decode().strip(), "corpus_commit": CORPUS_COMMIT,
        "criterion_sha256": sha256_text(CRITERION), "harness_sha256": sha256_file(Path(__file__)),
        "orchestrator_sha256": sha256_file(REPO / "marceloclaro/orchestrator.py"),
        "adoption_gates_module": (REPO / "marceloclaro/adoption_gates.py").is_file(),
        "python": platform.python_version(), "platform": platform.platform(),
        "documents": list(DOCUMENTS), "cases": rows, "summary": summarize(rows),
        "limites": ["falhas injetadas por quem implementou os gates", "corpus pequeno",
                    "orquestrador sem agentes carregados", "uma máquina", "sem validação externa"],
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

"""R1441: reproduz, executando o código, cada achado da auditoria cruzada.

Os revisores trabalharam em leitura estática; nenhum achado vale como confirmado até reproduzir aqui.
Cada reprodução devolve ``reproduzido`` (o defeito existe) e a evidência. O mesmo script roda antes e
depois das correções, sempre em cópias temporárias e sem alterar arquivos do repositório.

    .venv/bin/python reports/r1441/auditoria/reproducoes.py <saida.json>

``esperado_apos_correcao``: "corrigido" = não pode mais reproduzir; "limite" = continua reproduzindo e
está declarado como limite do gate.
"""
from __future__ import annotations

import ast
import contextlib
import importlib
import inspect
import io
import json
import multiprocessing
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
SENHA = "senha-de-teste-da-reproducao"
TREE = ("scripts", "evolution", "mci", "sdd", "scientific_lab", "marceloclaro", "trust")
RESULTS: list[dict] = []


def finding(ident: str, titulo: str, esperado: str):
    def decorate(function):
        def run(work: Path):
            work.mkdir(parents=True, exist_ok=True)
            try:
                reproduced, evidence = function(work)
            except Exception as error:  # noqa: BLE001 - falha da própria reprodução é um resultado
                reproduced, evidence = None, f"a reprodução falhou: {type(error).__name__}: {error}"
            RESULTS.append({"id": ident, "titulo": titulo, "esperado_apos_correcao": esperado,
                            "reproduzido": reproduced, "evidencia": str(evidence)[:600]})
        run.ident = ident
        return run
    return decorate


# --- raízes temporárias ----------------------------------------------------------------------

def docs_root(work: Path, name: str) -> Path:
    sync = importlib.import_module("scripts.reconcile_operational_docs")
    facts = json.loads((ROOT / "docs/fatos.json").read_text(encoding="utf-8"))
    root = work / name
    for item in {*sync.DOCUMENTS, "opencode.json", "docs/fatos.json", *(f["fonte"] for f in facts.values())}:
        (root / item).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / item, root / item)
    return root


def mutation_root(work: Path, name: str, *, unprotected: bool = False) -> Path:
    root = work / name
    for item in TREE:
        shutil.copytree(ROOT / item, root / item, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (root / "tests").mkdir()
    for item in ("tests/test_r1439_gate_rules.py", "tests/conftest.py", "pytest.ini"):
        shutil.copy(ROOT / item, root / item)
    if unprotected:
        path = root / "evolution/cycles.py"
        text = path.read_text(encoding="utf-8")
        start = text.index('        """Registra um ciclo que JÁ passou pelo EvolutionAuditGate (auditado).')
        end = text.index('"""', start + 10) + 3
        path.write_text(text[:end] + '\n        if len(objective) > 10_000:\n            raise ValueError("longo")\n'
                        + text[end:], encoding="utf-8")
    return root


def engine(root: Path, gate: str) -> tuple[int, str]:
    done = subprocess.run([sys.executable, "scripts/gate_mutation.py", gate], cwd=root, capture_output=True,
                          text=True, timeout=600, check=False)
    return done.returncode, (done.stdout + done.stderr).strip()[:300]


def gates():
    return importlib.import_module("marceloclaro.adoption_gates")


def touched(*paths: str) -> dict:
    return {"artifacts": list(paths)}


class Runner:
    def __init__(self, *outputs):
        self.outputs, self.calls = list(outputs), []

    def __call__(self, gate, root, timeout):
        self.calls.append((gate, timeout))
        return self.outputs.pop(0) if len(self.outputs) > 1 else self.outputs[0]


def forged(root: Path, contract_id: str = "forjado", status: str = "pass") -> None:
    contract = {"schema": "guardian-v1", "id": contract_id, "tolerances": {"x": 1}, "secret_sha256": "0" * 64}
    digest = __import__("hashlib").sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest()
    verdict = {"schema": "guardian-v1", "id": contract_id, "status": status, "metrics": {"x": status},
               "observed": {"x": 1}, "contract_sha256": digest, "external_validation": False}
    folder = root / "reports/guardian" / contract_id
    folder.mkdir(parents=True)
    (folder / "contract.json").write_text(json.dumps(contract), encoding="utf-8")
    (folder / "verdict.json").write_text(json.dumps(verdict), encoding="utf-8")


# --- frente 1: guardião ----------------------------------------------------------------------

def _judge_worker(index, barrier, root, custody, observed, queue):
    guardian = importlib.import_module("scientific_lab.blind_guardian")
    barrier.wait()
    try:
        queue.put((index, "ok", guardian.judge("corrida", observed, SENHA, root=root, custody=custody)["status"]))
    except Exception as error:  # noqa: BLE001
        queue.put((index, "erro", f"{type(error).__name__}: {str(error)[:60]}"))


@finding("codex_a/A1", "dois julgamentos concorrentes do mesmo contrato gravam vereditos e recibos conflitantes", "corrigido")
def race(work: Path):
    guardian = importlib.import_module("scientific_lab.blind_guardian")
    context = multiprocessing.get_context("fork")
    seen = []
    for attempt in range(6):
        root, custody = work / f"race{attempt}/repo", work / f"race{attempt}/custody"
        root.mkdir(parents=True)
        refs = {"a": 0.4746}
        guardian.seal("corrida", refs, {"a": 1e-3}, SENHA, root=root, custody=custody)
        barrier, queue = context.Barrier(2), context.Queue()
        procs = [context.Process(target=_judge_worker, args=(i, barrier, root, custody, obs, queue))
                 for i, obs in enumerate(({"a": 0.4746}, {"a": 0.9}))]
        for proc in procs:
            proc.start()
        for proc in procs:
            proc.join(60)
        results = sorted(queue.get() for _ in procs)
        ledger = custody / "corrida.judgments.jsonl"
        lines = ledger.read_text(encoding="utf-8").splitlines() if ledger.exists() else []
        statuses = sorted({json.loads(line)["status"] for line in lines})
        seen.append((results, len(lines), statuses))
        if len(lines) > 1 or sum(r[1] == "ok" for r in results) > 1:
            return True, f"tentativa {attempt}: resultados={results}, recibos={len(lines)} com status {statuses}"
    return False, f"6 tentativas sem conflito; última: {seen[-1]}"


@finding("codex_a/A2+C9", "o registro manda usar --revelar depois do julgamento e fala em sal que nunca é exposto", "corrigido")
def reveal_docs(work: Path):
    text = (ROOT / "docs/ADOCOES_M1_R1439.md").read_text(encoding="utf-8")
    flat = re.sub(r"\s+", " ", text)
    after = bool(re.search(r"depois do julgamento:\s*\.venv/bin/python -m scientific_lab\.blind_guardian julgar <nome> resultado\.json --revelar", flat))
    salt = "a referência e o sal" in flat
    guardian = importlib.import_module("scientific_lab.blind_guardian")
    root, custody = work / "rev/repo", work / "rev/custody"
    root.mkdir(parents=True)
    guardian.seal("revelar", {"a": 0.4746}, {"a": 1e-3}, SENHA, root=root, custody=custody)
    first = guardian.judge("revelar", {"a": 0.4746}, SENHA, root=root, custody=custody)
    try:
        guardian.judge("revelar", {"a": 0.4746}, SENHA, reveal=True, root=root, custody=custody)
        second = "sem erro"
    except ValueError as error:
        second = f"ValueError: {error}"
    return (after or salt), f"docs mandam revelar depois: {after}; falam em sal: {salt}; 2º julgamento com --revelar: {second}; chaves do segredo no 1º: {sorted(first)}"


# --- frente 2: fatos -------------------------------------------------------------------------

@finding("codex_a/A3", "marcador de fato em várias linhas é ignorado e deixa passar número divergente", "corrigido")
def multiline(work: Path):
    sync = importlib.import_module("scripts.reconcile_operational_docs")
    root = docs_root(work, "multi")
    text = (root / "README.md").read_text(encoding="utf-8")
    broken = re.sub(r"(<!-- fato:r1050\.nos -->)\d+(<!-- /fato -->)", r"\1\n584\n\2", text, count=1)
    assert broken != text
    (root / "README.md").write_text(broken, encoding="utf-8")
    checks = int(re.search(r"\*\*(\d+) checks\*\*", broken)[1])
    try:
        pending = sync.synchronize(root, checks)
    except ValueError as error:
        return False, f"recusado: {error}"
    return pending == [], f"synchronize devolveu {pending} com o número 584 (a fonte diz 576) em marcador multilinha"


@finding("codex_a/A4", "fonte fora da raiz e valor que não é número são aceitos pela reconciliação", "corrigido")
def sources(work: Path):
    sync = importlib.import_module("scripts.reconcile_operational_docs")
    root = docs_root(work, "fonte")
    outside = work / "fora.json"
    outside.write_text(json.dumps({"nodes": "texto-de-fora"}), encoding="utf-8")
    facts = json.loads((root / "docs/fatos.json").read_text(encoding="utf-8"))
    facts["r1050.nos"]["fonte"] = str(outside)
    (root / "docs/fatos.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    checks = int(re.search(r"\*\*(\d+) checks\*\*", (root / "README.md").read_text(encoding="utf-8"))[1])
    try:
        pending = sync.synchronize(root, checks, write=True)
    except (ValueError, OSError) as error:
        return False, f"recusado: {type(error).__name__}: {error}"
    return True, f"leu fora da raiz e aceitou texto como valor; reescreveu {pending}"


@finding("meu/F1", "o estilo de formatação vem do marcador do README e pode alocar gigabytes", "corrigido")
def format_style(work: Path):
    root = docs_root(work, "estilo")
    text = (root / "README.md").read_text(encoding="utf-8")
    hostile = re.sub(r"<!-- fato:r1050\.nos -->", "<!-- fato:r1050.nos:>400000000 -->", text, count=1)
    (root / "README.md").write_text(hostile, encoding="utf-8")
    checks = int(re.search(r"\*\*(\d+) checks\*\*", text)[1])
    program = ("import resource,sys,importlib.util\nresource.setrlimit(resource.RLIMIT_AS,(2**30,2**30))\n"
               f"spec=importlib.util.spec_from_file_location('r',{str(ROOT / 'scripts/reconcile_operational_docs.py')!r})\n"
               "m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)\n"
               f"from pathlib import Path\nprint(m.synchronize(Path({str(root)!r}),{checks}))\n")
    done = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, timeout=120, check=False)
    memory = "MemoryError" in done.stderr
    accepted = done.returncode == 0
    return (memory or accepted), f"largura de 400 milhões vinda do README: código {done.returncode}, estouro de memória={memory}"


@finding("codex_a/A6", "a contagem de checks é lida do próprio README, então uma contagem errada e consistente passa", "limite")
def circular_checks(work: Path):
    sync = importlib.import_module("scripts.reconcile_operational_docs")
    root = docs_root(work, "checks")
    sync.synchronize(root, 99, write=True)
    verdict = gates().verify_delivery(touched("README.md"), root=root)
    return bool(verdict and verdict["passed"]), f"README reescrito com 99 checks (o diagnóstico real tem 22): passou={verdict and verdict['passed']}"


@finding("claude/C4", "opencode.json não aciona o gate de fatos e uma fonte malformada apaga as demais", "corrigido")
def fact_triggers(work: Path):
    root = docs_root(work, "gatilho")
    config = json.loads((root / "opencode.json").read_text(encoding="utf-8"))
    config["agent"]["agente-novo-sem-guia"] = {"description": "x"}
    (root / "opencode.json").write_text(json.dumps(config), encoding="utf-8")
    verdict = gates().verify_delivery(touched("opencode.json"), root=root)
    facts = json.loads((root / "docs/fatos.json").read_text(encoding="utf-8"))
    facts["sem.fonte"] = {"valor": 1}
    (root / "docs/fatos.json").write_text(json.dumps(facts), encoding="utf-8")
    verdict_b = gates().verify_delivery(touched("reports/r1050/macro-network.json"), root=root)
    return (verdict is None or verdict_b is None), f"opencode.json alterado sozinho -> {verdict and verdict['applicable']}; fonte conhecida com um fato malformado -> {verdict_b and verdict_b['applicable']}"


# --- frente 3: motor de mutação --------------------------------------------------------------

@finding("codex_b/A1", "o motor aprova um portão que não gera nenhuma mutação", "corrigido")
def zero_rules_engine(work: Path):
    root = mutation_root(work, "zero")
    path = root / "scripts/gate_mutation.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace('"registro": ("evolution.cycles", {"record_audited"}),', '"registro": ("evolution.cycles", {"funcao_que_nao_existe"}),')
    path.write_text(text, encoding="utf-8")
    code, out = engine(root, "registro")
    return code == 0, f"código {code}: {out.splitlines()[0] if out else ''}"


@finding("codex_a/A8", "o gate aceita um relatório do motor com zero regras avaliadas", "corrigido")
def zero_rules_gate(work: Path):
    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=ROOT,
                                      mutation_runner=Runner((0, "0 regras, 0 sem proteção\n", "")))
    return bool(verdict and verdict["passed"]), f"veredito com 0 regras: passou={verdict and verdict['passed']}"


@finding("codex_b/A2+C8", "predicados devolvidos diretamente e all/any ficam fora da mutação, ao contrário do texto", "limite")
def unmutated_forms(work: Path):
    engine_module = importlib.import_module("scripts.gate_mutation")
    forms = {"return v > 0": "def f(v):\n    return v > 0\n", "return a or b": "def f(a, b):\n    return a or b\n",
             "return all(xs)": "def f(xs):\n    return all(xs)\n", "not reasons": "def f(r):\n    ok = not r\n    return ok\n"}
    unmutated = [name for name, source in forms.items() if not engine_module.arm(ast.parse(source), {"f"})]
    return bool(unmutated), f"formas sem nenhuma regra gerada: {unmutated}"


@finding("claude/C3", "um caso sentinela que lê builtins.MUTANT mata todos os mutantes e o gate aprova", "corrigido")
def sentinel(work: Path):
    root = mutation_root(work, "sentinela", unprotected=True)
    cases = root / "tests/test_r1439_gate_rules.py"
    cases.write_text(cases.read_text(encoding="utf-8") + "\n\ndef test_registro_sentinela():\n    import builtins\n"
                     "    assert getattr(builtins, 'MUTANT', None) is None\n", encoding="utf-8")
    verdict = gates().verify_delivery(touched("evolution/cycles.py"), root=root, mutation_timeout=300)
    return bool(verdict and verdict["passed"]), f"regra sem caso injetada + sentinela: passou={verdict and verdict['passed']}; motivos={verdict and verdict['reasons']}"


# --- frente 6: ligação ao orquestrador -------------------------------------------------------

@finding("codex_a/A5", "o gate de cegamento aceita contrato e veredito escritos à mão, sem custódia", "limite")
def forged_verdict(work: Path):
    root = work / "forja"
    root.mkdir()
    forged(root)
    verdict = gates().verify_delivery({"claims": [{"type": "blinded_replication", "contract_id": "forjado", "reported": "pass"}]}, root=root)
    return bool(verdict and verdict["passed"]), f"veredito forjado: passou={verdict and verdict['passed']}; autenticidade={verdict and verdict['checks']['cegamento'].get('autenticidade')}"


@finding("codex_a/A5-custodia", "com a custódia configurada, um veredito sem recibo na custódia ainda passa", "corrigido")
def forged_with_custody(work: Path):
    root, custody = work / "forja2", work / "custodia-vazia"
    root.mkdir()
    custody.mkdir()
    forged(root)
    try:
        verdict = gates().verify_delivery({"claims": [{"type": "blinded_replication", "contract_id": "forjado", "reported": "pass"}]},
                                          root=root, custody=custody)
    except TypeError as error:
        return True, f"o gate não oferece conferência da custódia: {error}"
    return bool(verdict and verdict["passed"]), f"com custódia vazia configurada: passou={verdict and verdict['passed']}"


@finding("codex_a/A7", "motor ausente e arquivo de casos declarado: o gate devolve None em vez de reprovar", "corrigido")
def engine_missing(work: Path):
    root = docs_root(work, "semmotor")
    verdict = gates().verify_delivery(touched("tests/test_r1439_gate_rules.py"), root=root)
    return verdict is None, f"veredito: {verdict and verdict['reasons']}"


@finding("claude/C1+C2", "alterar o próprio gate, o motor ou a tabela de redundâncias não aciona nada", "corrigido")
def infrastructure(work: Path):
    root = mutation_root(work, "infra", unprotected=True)
    path = root / "scripts/gate_mutation.py"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("REDUNDANT = {", 'REDUNDANT = {\n    "record_audited: len(objective) > 10000",', 1), encoding="utf-8")
    verdict = gates().verify_delivery(touched("scripts/gate_mutation.py", "evolution/cycles.py"), root=root, mutation_timeout=300)
    only_gate = gates().verify_delivery(touched("marceloclaro/adoption_gates.py", "tests/test_r1441_gate_rules.py"), root=ROOT)
    return bool((verdict and verdict["passed"]) or only_gate is None), \
        f"motor adulterado absorvendo o sobrevivente: passou={verdict and verdict['passed']}; tocar só o gate e os casos dele -> {only_gate and only_gate['applicable']}"


@finding("claude/C5", "não há orçamento total: declarar o arquivo de casos dispara 7 subprocessos de até 600 s", "corrigido")
def budget(work: Path):
    runner = Runner((0, "7 regras, 0 sem proteção\n", ""))
    gates().verify_delivery(touched("tests/test_r1439_gate_rules.py"), root=ROOT, mutation_runner=runner)
    params = inspect.signature(gates().verify_delivery).parameters
    has_budget = any("budget" in name or "orcamento" in name or "deadline" in name for name in params)
    return not has_budget, f"{len(runner.calls)} portões, prazos concedidos {sorted({t for _, t in runner.calls})}, parâmetro de orçamento total: {has_budget}"


@finding("claude/C6a", "artefato fora da raiz é descartado em silêncio: o veredito nem existe", "corrigido")
def outside_root_silent(work: Path):
    verdict = gates().verify_delivery(touched("/tmp/outra-arvore/README.md", "/tmp/outra-arvore/evolution/cycles.py"), root=ROOT)
    return verdict is None, f"veredito: {verdict and {k: verdict[k] for k in ('applicable', 'passed', 'fora_da_raiz') if k in verdict}}"


@finding("claude/C6b", "uma entrega feita em outra árvore não é verificada por gate nenhum (só passa a ser registrada)", "limite")
def outside_root_unverified(work: Path):
    verdict = gates().verify_delivery(touched("/tmp/outra-arvore/README.md", "/tmp/outra-arvore/evolution/cycles.py"), root=ROOT)
    unverified = verdict is None or (verdict["applicable"] == [] and verdict["passed"] is True)
    return unverified, f"nenhum gate se aplicou ({verdict and verdict.get('fora_da_raiz')}): quem lê o veredito vê que não foi verificado"


@finding("meu/F2", "padrão catastrófico no catálogo de fatos trava a conferência dentro do processo do orquestrador", "corrigido")
def catastrophic_pattern(work: Path):
    root = docs_root(work, "redos")
    facts = json.loads((root / "docs/fatos.json").read_text(encoding="utf-8"))
    name = next(n for n, f in facts.items() if "padrao" in f)
    facts[name]["padrao"] = r"^(a+)+$"  # 7 caracteres: cabe no limite de 200
    (root / "docs/fatos.json").write_text(json.dumps(facts), encoding="utf-8")
    (root / facts[name]["fonte"]).write_text("a" * 40 + "!", encoding="utf-8")  # 41 bytes
    in_process = (f"import sys\nsys.path.insert(0, {str(ROOT)!r})\nfrom pathlib import Path\n"
                  "import scripts.reconcile_operational_docs as sync\n"
                  f"print(sync.synchronize(Path({str(root)!r}), 22))\n")
    try:
        subprocess.run([sys.executable, "-I", "-c", in_process], capture_output=True, text=True, timeout=8, check=False)
        hangs = False
    except subprocess.TimeoutExpired:
        hangs = True
    gate = (f"import sys\nsys.path.insert(0, {str(ROOT)!r})\nfrom pathlib import Path\n"
            "from marceloclaro import adoption_gates as g\n"
            "try:\n"
            f"    print(g.check_facts(Path({str(root)!r}), timeout=3))\n"
            "except TypeError:\n"  # gate sem prazo: chama a conferência em processo
            f"    print(g.check_facts(Path({str(root)!r})))\n")
    started = time.perf_counter()
    try:
        done = subprocess.run([sys.executable, "-I", "-c", gate], capture_output=True, text=True, timeout=25, check=False)
        bounded, answer = True, done.stdout.strip()[:120]
    except subprocess.TimeoutExpired:
        bounded, answer = False, "sem resposta em 25 s"
    elapsed = time.perf_counter() - started
    return not bounded, (f"a conferência em processo (o que o gate antigo chamava) trava em 8 s: {hangs}; "
                         f"o gate respondeu em {elapsed:.1f} s: {answer}")


@finding("claude/C7", "o recibo é opcional e só é recusado com o valor literal reference_visible", "limite")
def receipt(work: Path):
    root = work / "recibo"
    root.mkdir()
    forged(root, "c7")
    (root / "vazio.json").write_text("{}", encoding="utf-8")
    base = {"type": "blinded_replication", "contract_id": "c7", "reported": "pass"}
    without = gates().verify_delivery({"claims": [base]}, root=root)
    empty = gates().verify_delivery({"claims": [{**base, "receipt": "vazio.json"}]}, root=root)
    return bool(without and without["passed"] and empty and empty["passed"]), f"sem recibo passou={without and without['passed']}; recibo {{}} passou={empty and empty['passed']}"


# --- frente 4: DOI ---------------------------------------------------------------------------

@finding("codex_b/A3", "o registro afirma a exclusão no pacote do Zenodo e o .gitattributes diz que pode ser ignorada", "corrigido")
def doi_claims(work: Path):
    docs = re.sub(r"\s+", " ", (ROOT / "docs/ADOCOES_M1_R1439.md").read_text(encoding="utf-8"))
    attributes = re.sub(r"\s+", " ", (ROOT / ".gitattributes").read_text(encoding="utf-8"))
    firm = "ela não entra no pacote" in docs
    hedge = "podem ignorar esta regra" in attributes
    return firm and hedge, f"registro afirma sem ressalva: {firm}; .gitattributes admite que pode ser ignorada: {hedge}"


@finding("codex_b/A4", "o teste do ORCID aceita qualquer valor verdadeiro e lista de autores vazia", "corrigido")
def orcid_test(work: Path):
    yaml = importlib.import_module("yaml")
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    citation["authors"][0]["orcid"] = "invalido"
    test_source = (ROOT / "tests/test_r1439_adocoes.py").read_text(encoding="utf-8")
    weak = 'assert all(author["orcid"] for author in citation["authors"])' in test_source
    return weak and all(author["orcid"] for author in citation["authors"]) and all(a["orcid"] for a in []), \
        f"teste ainda usa a expressão fraca: {weak}; com orcid='invalido' e com autores vazios a expressão continua verdadeira"


# --- frente 5: intervenções ------------------------------------------------------------------

def database(path: Path, messages: list[tuple]) -> Path:
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
            CREATE TABLE session_v2 (id, directory, parent_id);
            CREATE TABLE session_message (session_id, type, time_created, time_updated, data);
            INSERT INTO session_v2 VALUES ('a', '/core', NULL), ('b', '/core', NULL);
        """)
        db.executemany("INSERT INTO session_message VALUES (?, ?, ?, ?, ?)", messages)
        db.commit()
    return path


@finding("codex_b/A5", "o identificador só é delimitado à direita: XR1 conta como citação de R1", "corrigido")
def id_boundary(work: Path):
    interventions = importlib.import_module("evolution.interventions")
    db = database(work / "ib.db", [
        ("a", "user", 1000, 1000, "{}"), ("a", "assistant", 1500, 4000, '{"content": [{"text": "XR1 terminou"}]}'),
        ("b", "assistant", 1500, 4000, '{"content": [{"text": "nada a ver"}]}')])
    rows = interventions.measure(db, [{"round_id": "R1", "timestamp": 3.0}], "/core", {})
    count = rows[0][1]
    return count is not None, f"ciclo R1 com duas sessões ativas, só uma citando 'XR1': atribuído a uma sessão (contagem={count})"


@finding("codex_b/A6", "a janela conta a pergunta pela criação da mensagem, não pela resposta", "corrigido")
def answer_time(work: Path):
    interventions = importlib.import_module("evolution.interventions")
    question = json.dumps({"content": [{"name": "question", "state": {"status": "completed"},
                                        "time": {"created": 1600, "ran": 1700, "completed": 3500}}]})
    db = database(work / "at.db", [("a", "assistant", 1500, 4000, question), ("a", "user", 1000, 1000, "{}")])
    rows = interventions.measure(db, [{"round_id": "R1", "timestamp": 3.0}], "/core", {})
    count = rows[0][1]
    return count == 2, f"ciclo em 3000 ms, pergunta respondida em 3500 ms: contagem={count} (1 mensagem + 1 pergunta = 2 se a resposta for contada antes da hora)"


# ---------------------------------------------------------------------------------------------

def main(argv: list[str]) -> int:
    if len(argv) != 2:
        raise SystemExit(__doc__)
    runs = [value for value in globals().values() if callable(value) and hasattr(value, "ident")]
    with tempfile.TemporaryDirectory(prefix="r1441-repro-") as tmp:
        for index, run in enumerate(runs):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                run(Path(tmp) / f"{index:02d}")
    Path(argv[1]).write_text(json.dumps(RESULTS, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for row in RESULTS:
        mark = {True: "REPRODUZ ", False: "não reproduz", None: "ERRO     "}[row["reproduzido"]]
        print(f"{mark:12s} [{row['esperado_apos_correcao']:9s}] {row['id']:14s} {row['evidencia'][:150]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

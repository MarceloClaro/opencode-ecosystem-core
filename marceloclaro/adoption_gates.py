"""R1441 — gates das adoções do M1 ligados à verificação do orquestrador.

``MarceloClaroOrchestrator.report_completion`` chama ``verify_delivery`` com o que o agente
entregou. O gate só olha o que a entrega declara: ``artifacts`` (arquivos tocados) e ``claims``
(alegações estruturadas). Entrega sem nada disso passa sem mudança. Falha do próprio gate, tempo
esgotado ou saída que não se entende reprovam a entrega que declarou algo; não a deixam passar.
O veredito não é validação externa.

Quatro gates, cada um disparado pelo que a entrega declara:

- ``infraestrutura``: toca o instrumento do próprio gate (este módulo, o motor de mutação, os casos
  do gate, a conciliação dos fatos, ``conftest.py``, ``pytest.ini``). O gate não aprova a própria
  alteração: sem revisão humana declarada pelo operador (``infra_review``), reprova e não executa
  a mutação sobre uma árvore cuja régua foi alterada.
- ``fatos``: toca um guia reconciliado, ``opencode.json``, ``docs/fatos.json`` ou uma fonte que ele
  cita. A conferência roda em subprocesso, com prazo e limite de memória.
- ``cegamento``: alega ``blinded_replication``; exige contrato e veredito do guardião e, se a pasta
  de custódia for informada, o recibo do julgamento nela.
- ``mutacao``: toca um módulo de portão, os casos ou o motor; roda o motor em subprocesso, sob um
  prazo por portão e um orçamento total.

Limites que este módulo declara e não resolve:

- Só vê o que a entrega declara. Alteração não declarada não é descoberta, e artefato declarado
  fora da raiz verificada não é verificado: aparece no veredito como ``fora_da_raiz``.
- ``infra_review`` é uma declaração do operador, não prova de revisão; quem tem acesso ao processo
  também pode ligá-la, ou desligar os gates. A alteração do orquestrador em si não é gatilho.
- A custódia é da mesma conta do repositório: quem escreve nela forja o recibo. Sem ela, o veredito
  do guardião só é conferido por consistência entre arquivos públicos (``autenticidade``).
- A contagem de checks dos guias vem do próprio README: README e blocos concordam entre si, mas
  não são comparados com o diagnóstico. O recibo da alegação de cegamento é opcional.
- A conferência de fatos compara o estado da árvore, não a mudança da entrega: se a árvore já
  diverge (outra mão deixou ``opencode.json`` à frente dos guias), toda entrega que toca um guia ou
  uma fonte é reprovada, mesmo sem ter causado a divergência.
- A mutação desliga condições, não mede a semântica; roda código da raiz verificada, sem
  *sandbox*; é síncrona e sem cache, limitada só pelo orçamento.
"""
from __future__ import annotations

import ast
import functools
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GATE_ID = "R1441-ADOPTION-GATES"
CLAIM_BLINDED = "blinded_replication"
ENGINE = "scripts/gate_mutation.py"
CASES_FILE = "tests/test_r1439_gate_rules.py"
SELF_GATE = "adocoes"  # o próprio gate, pelo mesmo motor (scripts/gate_mutation_adocoes.py)
# Mudam como TODOS os casos rodam: o motor, o conftest e a configuração do pytest.
RUNNER_FILES = frozenset({ENGINE, "tests/conftest.py", "pytest.ini"})
# O gate e os casos que o medem.
SELF_FILES = frozenset({"marceloclaro/adoption_gates.py", "scripts/gate_mutation_adocoes.py",
                        "tests/test_r1441_gate_rules.py"})
# Instrumento do próprio gate: a entrega que o altera mediria com a régua que alterou.
INFRA = RUNNER_FILES | SELF_FILES | {"scripts/reconcile_operational_docs.py"}
MUTATION_TIMEOUT = 600
MUTATION_BUDGET = 900
FACTS_TIMEOUT = 30
FACTS_MEMORY = 2**30
MAX_RECEIPT_BYTES = 1_000_000
MAX_LISTED = 20
CONTRACT_ID = re.compile(r"[a-z0-9-]{1,64}")
CHECKS = re.compile(r"\*\*(\d+) checks\*\*")
ENGINE_SUMMARY = re.compile(r"(\d+) regras, (\d+) sem proteção")

Runner = Callable[[str, Path, float], tuple[int, str, str]]
_clock = time.monotonic

# Roda ``check_facts_here`` em outro processo: o padrão e as fontes vêm da árvore verificada, e um
# padrão catastrófico ou uma fonte hostil não pode travar o orquestrador. O limite de memória vale
# onde o sistema oferece RLIMIT_AS.
_FACTS_WORKER = (
    "import importlib.util, json, pathlib, sys\n"
    "try:\n"
    "    import resource\n"
    "    resource.setrlimit(resource.RLIMIT_AS, (int(sys.argv[3]),) * 2)\n"
    "except (ImportError, AttributeError, ValueError, OSError):\n"
    "    pass\n"
    "spec = importlib.util.spec_from_file_location('_r1441_facts', sys.argv[1])\n"
    "module = importlib.util.module_from_spec(spec)\n"
    "spec.loader.exec_module(module)\n"
    "print(json.dumps(module.check_facts_here(pathlib.Path(sys.argv[2]))))\n"
)


# --- o que a entrega declarou ---------------------------------------------------------------

def _relative(path: str, root: Path) -> str | None:
    """Caminho em forma canônica dentro da raiz; ``None`` se escapar dela (inclusive por link)."""
    try:  # ``root / absoluto`` já devolve o absoluto; byte nulo cai em ValueError, laço de links em RuntimeError
        return (root / path).resolve().relative_to(root.resolve()).as_posix()
    except (ValueError, OSError, RuntimeError):
        return None


def _artifacts(result: Any, root: Path) -> tuple[set[str], list[str]]:
    """Arquivos declarados: os que cabem na raiz (canônicos) e os que não cabem."""
    inside: set[str] = set()
    outside: list[str] = []
    artifacts = result.get("artifacts") if isinstance(result, dict) else None
    for item in artifacts if isinstance(artifacts, list) else []:
        raw = (item.get("path") or item.get("name")) if isinstance(item, dict) else item
        if not isinstance(raw, str):
            continue
        relative = _relative(raw, root)
        if relative is None:
            outside.append(raw)
        else:
            inside.add(relative)
    return inside, outside


def _claims(result: Any) -> list[dict]:
    claims = result.get("claims") if isinstance(result, dict) else None
    return [claim for claim in claims if isinstance(claim, dict)] if isinstance(claims, list) else []


def declared(result: Any, root: Path) -> tuple[set[str], list[dict]]:
    """Arquivos tocados (dentro da raiz) e alegações estruturadas; qualquer outra forma é ignorada."""
    return _artifacts(result, root)[0], _claims(result)


@functools.cache
def _load(path: Path):
    spec = importlib.util.spec_from_file_location(f"_r1441_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _reconcile():
    return _load(ROOT / "scripts/reconcile_operational_docs.py")


def _fact_paths(root: Path) -> set[str]:
    """Guias reconciliados, ``opencode.json``, ``fatos.json`` e as fontes que ele cita.

    Um fato malformado ou ilegível não apaga as fontes dos outros; ``fatos.json`` quebrado deixa só
    os guias, e é a conferência que o reprova quando ele é tocado.
    """
    reconcile = _reconcile()
    paths = {*reconcile.DOCUMENTS, reconcile.FACTS, "opencode.json"}
    try:
        facts = json.loads((root / reconcile.FACTS).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return paths
    for fact in facts.values() if isinstance(facts, dict) else []:
        source = fact.get("fonte") if isinstance(fact, dict) else None
        relative = _relative(source, root) if isinstance(source, str) else None
        if relative is not None:
            paths.add(relative)
    return paths


def _gate_modules(engine: Path) -> dict[str, str]:
    """Portão -> arquivo do módulo, lido da tabela ``GATES`` do motor sem importá-lo."""
    for node in ast.parse(engine.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "GATES" for t in node.targets):
            return {gate: Path(*module.split(".")).with_suffix(".py").as_posix()
                    for gate, (module, _) in ast.literal_eval(node.value).items()}
    raise ValueError("o motor não declara GATES")


def _mutation_targets(paths: set[str], root: Path) -> list[str]:
    """Portões que a entrega aciona; ``FileNotFoundError`` se o motor que eles exigem não existe."""
    engine = root / ENGINE
    wide = bool(paths & (RUNNER_FILES | {CASES_FILE}))  # mexer nos casos ou na régua pode enfraquecer qualquer portão
    own = bool(paths & (RUNNER_FILES | SELF_FILES))
    if not engine.is_file():
        if wide or own:
            raise FileNotFoundError(f"{ENGINE} não existe")
        return []
    modules = _gate_modules(engine)
    targets = list(modules) if wide else [gate for gate, module in modules.items() if module in paths]
    return [*targets, SELF_GATE] if own else targets


def _plan_mutation(paths: set[str], root: Path) -> tuple[list[str], str | None]:
    """(portões, motivo de indisponibilidade); sem portões e sem motivo, a mutação não se aplica."""
    try:
        return _mutation_targets(paths, root), None
    except (OSError, ValueError, SyntaxError, TypeError, AttributeError) as error:
        return [], f"{type(error).__name__}: {error}"


# --- infraestrutura -----------------------------------------------------------------------

def check_infrastructure(touched: list[str], reviewed: bool) -> dict:
    """O gate não aprova a alteração do próprio instrumento: só a revisão humana declarada."""
    if reviewed:
        return {"passed": True, "reasons": [], "tocados": touched, "revisao": "declarada_pelo_operador"}
    reason = (f"infraestrutura_exige_revisao_humana: {', '.join(touched)} é o instrumento do próprio gate e o gate "
              "não aprova a própria alteração; a mutação não foi executada")
    return {"passed": False, "tocados": touched, "revisao": "ausente", "reasons": [reason]}


# --- fatos --------------------------------------------------------------------------------

def check_facts_here(root: Path) -> dict:
    """Confere os números marcados dos guias contra as fontes, neste processo.

    A contagem de checks é lida do próprio README: README e blocos concordam entre si, mas nada
    os compara com o diagnóstico.
    """
    try:
        match = CHECKS.search((root / "README.md").read_text(encoding="utf-8"))
        if match is None:
            raise LookupError("README sem o marcador de checks")
        pending = _reconcile().synchronize(root, int(match[1]))
    except (OSError, LookupError, TypeError, AttributeError, json.JSONDecodeError, RecursionError) as error:
        return {"passed": False, "reasons": [f"fatos_indisponiveis: {type(error).__name__}: {error}"]}
    except ValueError as error:  # número marcado sem fonte, fonte fora da raiz, valor que não é número
        return {"passed": False, "reasons": [f"fatos_invalidos: {error}"]}
    if pending:
        return {"passed": False, "reasons": [f"fatos_divergentes: {', '.join(pending)}"]}
    return {"passed": True, "reasons": []}


def _last_json(text: str) -> dict | None:
    lines = text.strip().splitlines()
    try:
        data = json.loads(lines[-1]) if lines else None
    except ValueError:
        return None
    sound = isinstance(data, dict) and isinstance(data.get("passed"), bool) and isinstance(data.get("reasons"), list)
    return data if sound else None


def check_facts(root: Path, *, timeout: float = FACTS_TIMEOUT) -> dict:
    """``check_facts_here`` em outro processo; falha, prazo ou saída incompreensível reprovam."""
    command = [sys.executable, "-I", "-c", _FACTS_WORKER, str(Path(__file__).resolve()), str(root), str(FACTS_MEMORY)]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False,
                              stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {"passed": False, "reasons": [f"fatos_indisponiveis: a conferência passou de {timeout} s"]}
    except OSError as error:
        return {"passed": False, "reasons": [f"fatos_indisponiveis: {type(error).__name__}: {error}"]}
    verdict = _last_json(done.stdout) if done.returncode == 0 else None
    if verdict is None:
        detail = (done.stderr.strip().splitlines() or [""])[-1][:200]
        return {"passed": False, "reasons": [
            f"fatos_indisponiveis: a conferência terminou com código {done.returncode} e sem veredito: {detail}"]}
    return verdict


# --- cegamento ----------------------------------------------------------------------------

def _digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _read_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _receipt_reasons(receipt: Any, root: Path) -> list[str]:
    relative = _relative(receipt, root) if isinstance(receipt, str) else None
    if relative is None:
        return ["cegamento_recibo_fora_da_raiz: o recibo precisa ser um arquivo da raiz"]
    path = root / relative
    data = _read_json(path) if path.is_file() and path.stat().st_size <= MAX_RECEIPT_BYTES else None
    if data is None:
        return [f"cegamento_recibo_ilegivel: {relative}"]
    if data.get("blinding") == "reference_visible":
        return [f"cegamento_recibo_referencia_visivel: {relative} declara a referência visível"]
    return []


def _custody_reasons(contract_id: str, verdict: dict, custody: Path) -> list[str]:
    """O recibo do julgamento está na custódia do guardião (fora do repositório) e é igual ao veredito."""
    ledger = Path(custody) / f"{contract_id}.judgments.jsonl"
    try:
        text = ledger.read_text(encoding="utf-8") if ledger.stat().st_size <= MAX_RECEIPT_BYTES else ""
    except (OSError, ValueError):
        text = ""
    wanted = {name: verdict.get(name) for name in ("id", "judged_at", "status", "contract_sha256")}
    if "roles" in verdict:
        wanted["verdict_sha256"] = _digest(verdict)
    for line in text.splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry == wanted:
            return []
    return [f"cegamento_sem_recibo_na_custodia: {contract_id} não tem na custódia um recibo igual ao veredito"]


def _role_reasons(contract: dict, verdict: dict, reporting_agent: object,
                  root: Path = ROOT) -> tuple[list[str], str, dict | None]:
    """R1443: separação de papéis gravada no veredito — selador ≠ implementador ≠ juiz.

    O hash do contrato não cobre os papéis copiados para o veredito: exige correspondência explícita.
    O juiz é vinculado pelo recibo da custódia, quando configurada. Resolver o catálogo não comprova
    execução nem identidade do processo. Rigor interno, não validação externa (limite A5).
    """
    roles = verdict.get("roles")
    if "roles" not in contract and "roles" not in verdict:
        return [], "ausente", None
    names = ("sealed_by", "implementer", "judged_by")
    if not isinstance(roles, dict) or set(roles) != set(names):
        return ["cegamento_papeis_invalidos: o veredito precisa dos três papéis"], "nao_confere", None
    values = [roles[name] for name in names]
    if not all(isinstance(value, str) and value for value in values):
        return ["cegamento_papeis_invalidos: o veredito precisa dos três papéis como texto"], "nao_confere", None
    if len(set(values)) != 3:
        return ["cegamento_papeis_colididos: selador, implementador e juiz precisam ser distintos"], "nao_confere", None
    if verdict.get("internal_blind_review") is not True:
        return (["cegamento_sem_marca_interna: veredito com papéis precisa marcar internal_blind_review"],
                "nao_confere", None)
    sealed_by, implementer, judged_by = values
    papeis = {"sealed_by": sealed_by, "implementer": implementer, "judged_by": judged_by}
    if contract.get("roles") != {"sealed_by": sealed_by, "implementer": implementer}:
        return (["cegamento_papeis_divergem_do_contrato: os papéis não correspondem aos selados"],
                "nao_confere", None)
    from scientific_lab.blind_protocol import assign_roles
    try:
        assign_roles(sealed_by, implementer, judged_by, root=root)
    except (OSError, ValueError) as error:
        return [f"cegamento_especialista_invalido: {error}"], "nao_confere", None
    if isinstance(reporting_agent, str) and reporting_agent not in ("", implementer):
        return (["cegamento_relator_nao_e_o_implementador: quem reporta a entrega tem de ser o implementador"],
                "nao_confere", papeis)
    return [], "declarada", papeis


def _blinded_reasons(item: dict, root: Path, custody: Path | None = None,
                     reporting_agent: object = None) -> tuple[list[str], str, dict | None]:
    contract_id, reported = item.get("contract_id"), item.get("reported")
    if not (isinstance(contract_id, str) and CONTRACT_ID.fullmatch(contract_id) and reported in ("pass", "fail")):
        return ["cegamento_alegacao_invalida: contract_id e reported (pass ou fail) são obrigatórios"], "ausente", None
    folder = root / "reports/guardian" / contract_id
    contract = _read_json(folder / "contract.json")
    if contract is None:
        return [f"cegamento_sem_contrato: {contract_id} ausente ou ilegível"], "ausente", None
    verdict = _read_json(folder / "verdict.json")
    if verdict is None:
        return [f"cegamento_sem_veredito: {contract_id} nunca foi julgado ou o veredito está ilegível"], "ausente", None
    sound = (contract.get("schema") == verdict.get("schema") == "guardian-v1"
             and contract.get("id") == verdict.get("id") == contract_id
             and verdict.get("status") in ("pass", "fail") and verdict.get("external_validation") is False)
    if not sound:
        return [f"cegamento_veredito_invalido: {contract_id} não segue o esquema guardian-v1"], "ausente", None
    if verdict.get("contract_sha256") != _digest(contract):
        return [f"cegamento_contrato_alterado: {contract_id} mudou depois do veredito"], "ausente", None
    reasons = []
    if custody is not None:
        reasons += _custody_reasons(contract_id, verdict, custody)
    if verdict["status"] != reported:
        reasons.append(f"cegamento_resultado_diverge: alegado {reported}, julgado {verdict['status']}")
    if "receipt" in item:
        reasons += _receipt_reasons(item["receipt"], root)
    role_reasons, separacao, papeis = _role_reasons(contract, verdict, reporting_agent, root)
    reasons += role_reasons
    return reasons, separacao, papeis


def check_blinding(claims: list[dict], root: Path, custody: Path | None = None,
                   reporting_agent: object = None) -> dict:
    """Sem ``custody``, o veredito só é conferido por consistência entre arquivos públicos.

    R1443: ``separacao_de_papeis`` registra ``declarada``/``ausente``/``nao_confere`` e ``papeis`` traz
    os três papéis quando o veredito os declarou. Alegação cega sem papéis ainda passa, honestamente
    marcada como ``ausente``. ``reporting_agent`` amarra o relator ao implementador. Não é validação externa.
    """
    reasons: list[str] = []
    details = []
    for claim in claims:
        if claim.get("type") != CLAIM_BLINDED:
            continue
        claim_reasons, separacao, papeis = _blinded_reasons(claim, root, custody, reporting_agent)
        reasons += claim_reasons
        detail = {"contract_id": claim.get("contract_id"), "separacao_de_papeis": separacao}
        if papeis is not None:
            detail["papeis"] = papeis
        details.append(detail)
    priority = {"declarada": 0, "ausente": 1, "nao_confere": 2}
    separacao = max((row["separacao_de_papeis"] for row in details), key=priority.__getitem__, default="ausente")
    if custody is None:
        authenticity = "nao_verificada"
    else:
        authenticity = "nao_confirmada" if reasons else "custodia_confere"
    result = {"passed": not reasons, "reasons": reasons, "autenticidade": authenticity,
              "separacao_de_papeis": separacao}
    if separacao == "declarada" and all(row.get("papeis") == details[0].get("papeis") for row in details):
        result["papeis"] = details[0]["papeis"]
    if len(details) > 1:
        result["alegacoes"] = sorted(details, key=lambda row: json.dumps(row, sort_keys=True))
    return result


# --- mutação ------------------------------------------------------------------------------

def default_runner(gate: str, root: Path, timeout: float) -> tuple[int, str, str]:
    """O motor troca ``sys.meta_path`` e roda ``pytest.main``: só em subprocesso."""
    script = "scripts/gate_mutation_adocoes.py" if gate == SELF_GATE else ENGINE
    command = [sys.executable, str(root / script)] + ([] if gate == SELF_GATE else [gate])
    done = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=timeout, check=False,
                          stdin=subprocess.DEVNULL)
    return done.returncode, done.stdout, done.stderr


def _engine_report(returncode: int, stdout: str) -> tuple[int, int, list[str]] | None:
    """(regras, sem proteção, regras sem proteção) se a saída for coerente com o código de saída.

    Relatório sem nenhuma regra avaliada não mede nada: é inconclusivo, não aprovação.
    """
    lines = stdout.splitlines()
    match = ENGINE_SUMMARY.fullmatch(lines[0]) if lines else None
    if match is None:
        return None
    total, alive = int(match[1]), int(match[2])
    listed = [line for line in lines[1:] if line.strip()]
    coherent = (returncode, alive) == (0, 0) or (returncode == 1 and alive > 0 and len(listed) == alive)
    return (total, alive, listed) if total > 0 and alive <= total and coherent else None


def check_mutation(gates: list[str], root: Path, runner: Runner, timeout: float,
                   budget: float = MUTATION_BUDGET) -> dict:
    """Cada portão tem ``timeout``; todos juntos, ``budget``. Prazo esgotado reprova, não passa."""
    report: dict[str, dict] = {}
    deadline = _clock() + budget
    for gate in gates:
        left = deadline - _clock()
        if left <= 0:
            return {"passed": False, "gates": report, "reasons": [
                f"mutacao_inconclusiva:{gate}: o orçamento total de {budget} s acabou antes deste portão"]}
        try:
            returncode, stdout, stderr = runner(gate, root, min(timeout, left))
        except (subprocess.TimeoutExpired, OSError) as error:
            return {"passed": False, "gates": report,
                    "reasons": [f"mutacao_inconclusiva:{gate}: {type(error).__name__}: {error}"]}
        parsed = _engine_report(returncode, stdout)
        if parsed is None:
            detail = (stderr or stdout).strip()[:200]
            return {"passed": False, "gates": report,
                    "reasons": [f"mutacao_inconclusiva:{gate}: código {returncode}, saída inesperada: {detail}"]}
        total, alive, listed = parsed
        report[gate] = {"regras": total, "sem_protecao": alive}
        if alive:
            return {"passed": False, "gates": report,
                    "reasons": [f"mutacao_sem_protecao:{gate}: " + "; ".join(listed)]}
    return {"passed": True, "gates": report, "reasons": []}


# --- ponto de entrada ---------------------------------------------------------------------

def verify_delivery(result: Any, *, root: Path = ROOT, mutation: bool = True,
                    mutation_timeout: float = MUTATION_TIMEOUT, mutation_budget: float = MUTATION_BUDGET,
                    mutation_runner: Runner | None = None, infra_review: bool = False,
                    custody: Path | None = None, reporting_agent: object = None) -> dict | None:
    """Veredito dos gates que a entrega aciona, ou ``None`` se ela não declara nada que algum verifique.

    Com artefatos declarados fora da raiz, o veredito os lista em ``fora_da_raiz`` mesmo que nenhum
    gate se aplique: o que não foi verificado não passa por verificado.
    """
    root = Path(root)
    (paths, outside), claims = _artifacts(result, root), _claims(result)
    infra = sorted(paths & INFRA)
    jobs: dict[str, Callable[[], dict]] = {}
    if infra:
        jobs["infraestrutura"] = lambda: check_infrastructure(infra, infra_review)
    if paths and paths & _fact_paths(root):
        jobs["fatos"] = lambda: check_facts(root)
    if any(claim.get("type") == CLAIM_BLINDED for claim in claims):
        jobs["cegamento"] = lambda: check_blinding(claims, root, custody, reporting_agent)
    if mutation and paths and not (infra and not infra_review):
        targets, unavailable = _plan_mutation(paths, root)
        if unavailable:
            jobs["mutacao"] = lambda: {"passed": False, "gates": {}, "reasons": [f"mutacao_indisponivel: {unavailable}"]}
        elif targets:
            jobs["mutacao"] = lambda: check_mutation(targets, root, mutation_runner or default_runner,
                                                     mutation_timeout, mutation_budget)
    if not jobs and not outside:
        return None
    checks = {}
    for name, job in jobs.items():
        started = time.perf_counter()
        checks[name] = {**job(), "seconds": round(time.perf_counter() - started, 4)}
    verdict = {
        "gate": GATE_ID, "applicable": sorted(checks), "passed": all(check["passed"] for check in checks.values()),
        "reasons": [reason for check in checks.values() for reason in check["reasons"]],
        "checks": checks, "external_validation": False, "truth_claim": False,
    }
    if outside:
        verdict["fora_da_raiz"] = [path[:200] for path in outside[:MAX_LISTED]]
    return verdict

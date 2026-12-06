"""R1439 — guardião cego do nível L3.

O valor de referência não fica no repositório. Ele é cifrado com uma senha que
só a pessoa guardiã conhece e guardado fora da árvore do projeto. Aqui ficam as
métricas, as tolerâncias e um compromisso SHA-256, fixados antes da análise. O
programa compara uma única vez; sem ``--revelar``, não devolve a referência, e
nunca devolve a diferença.

Em um terminal da pessoa guardiã:

    python -m scientific_lab.blind_guardian selar meta-2 pooled_or=1e-5 tau2=1e-5
    python -m scientific_lab.blind_guardian julgar meta-2 observado.json

Limites: impede ajustar o código ao gabarito, não impede que um modelo já
conheça o valor pelo treinamento; uma senha fraca cai por tentativa e erro; e a
custódia pertence à mesma conta do repositório, então um processo com acesso a
ela pode alterar selo, veredito e recibo. O recibo append-only e o veredito
bloqueiam o rejulgamento acidental, não um adversário com a conta.
"""
from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import json
import math
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from scientific_lab.native.common import dump, load, now

ROOT = Path(__file__).resolve().parents[1]
CUSTODY = Path.home() / ".local/state/opencode-ecosystem-core/guardian"
# R1443: identificador de papel (agente do catálogo ou scanner, com prefixo opcional ``scanner:``).
ROLE_ID = re.compile(r"(?:[a-z]+:)?[a-z0-9][a-z0-9_-]{0,63}")


def _digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def _cipher(passphrase: str, salt: bytes) -> Fernet:
    key = hashlib.scrypt(passphrase.encode(), salt=salt, n=2**15, r=8, p=1,
                         maxmem=2**26, dklen=32)
    return Fernet(base64.urlsafe_b64encode(key))


def _paths(contract_id: str, root: Path, custody: Path) -> tuple[Path, Path]:
    if not re.fullmatch(r"[a-z0-9-]{1,64}", contract_id):
        raise ValueError("o identificador usa só letras minúsculas, números e hífens")
    if Path(custody).resolve().is_relative_to(Path(root).resolve()):
        raise ValueError("a custódia precisa ficar fora do repositório")
    return Path(root) / "reports/guardian" / contract_id, Path(custody) / f"{contract_id}.sealed"


def _check_numbers(values: dict, *, minimum: float | None = None) -> None:
    if not values:
        raise ValueError("informe ao menos uma métrica")
    for name, value in values.items():
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"a métrica {name} precisa de um número finito")
        if minimum is not None and value < minimum:
            raise ValueError(f"a métrica {name} não pode ser menor que {minimum:g}")


# --- separação de papéis (R1443) ----------------------------------------------------------
# Rigor interno, não validação externa: os papéis são registrados e congelados no selo, mas a
# custódia é da mesma conta e a máquina não prova que um processo é de fato o agente declarado.

def _valid_role_id(value: object) -> bool:
    return isinstance(value, str) and ROLE_ID.fullmatch(value) is not None


def _seal_roles(roles: object) -> dict:
    """Papéis congelados no contrato: quem sela a referência não pode ser quem produz o resultado cego."""
    if not isinstance(roles, dict) or set(roles) != {"sealed_by", "implementer"}:
        raise ValueError("roles precisa de exatamente sealed_by e implementer")
    sealed_by, implementer = roles["sealed_by"], roles["implementer"]
    if not (_valid_role_id(sealed_by) and _valid_role_id(implementer)):
        raise ValueError("cada papel usa um identificador de agente válido")
    if sealed_by == implementer:
        raise ValueError("quem sela a referência não pode ser quem produz o resultado cego")
    return {"sealed_by": sealed_by, "implementer": implementer}


def _judge_roles(contract_roles: dict, judged_by: object) -> dict:
    """Quem julga não pode ser quem selou nem quem produziu o resultado cego."""
    if not _valid_role_id(judged_by):
        raise ValueError("o julgamento de um contrato com papéis exige judged_by, um identificador de agente válido")
    sealed_by, implementer = contract_roles["sealed_by"], contract_roles["implementer"]
    if judged_by in (sealed_by, implementer):
        raise ValueError("quem julga não pode ser quem selou nem quem produziu o resultado cego")
    return {"sealed_by": sealed_by, "implementer": implementer, "judged_by": judged_by}


def _files_showing(value: float, root: Path) -> list[str]:
    """Arquivos do repositório que já mostram o valor; curto demais é ambíguo.

    Busca as formas com sinal, sem sinal e com vírgula decimal. Valores com
    menos de oito dígitos significativos são ignorados: apareceriam em qualquer
    texto e recusariam contratos legítimos.
    """
    text = repr(abs(value))
    if len(text.replace(".", "").lstrip("0")) < 8:
        return []
    patterns = sorted({form for number in (repr(value), text)
                       for form in (number, number.replace(".", ","))})
    command = ["git", "grep", "-lF", "--untracked"]
    for pattern in patterns:
        command += ["-e", pattern]
    search = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
    if search.returncode > 1:
        raise ValueError(f"não foi possível procurar a referência no repositório: {search.stderr.strip()}")
    return search.stdout.splitlines()


def _write_private(path: Path, payload: bytes) -> None:
    """Cria o arquivo já com permissão de dono (sem janela com modo amplo)."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    path.chmod(0o600)


def _ledger(contract_id: str, custody: Path) -> Path:
    return Path(custody) / f"{contract_id}.judgments.jsonl"


def _already_judged(folder: Path, sealed: Path, ledger: Path) -> bool:
    """Um veredito, um julgamento em andamento ou um recibo vencem o selo restaurado ou a custódia copiada."""
    return (sealed.with_suffix(".judged").exists() or sealed.with_suffix(".judging").exists()
            or (folder / "verdict.json").exists() or (ledger.exists() and ledger.stat().st_size > 0))


def _append_judgment(ledger: Path, verdict: dict) -> None:
    entry = {name: verdict[name] for name in ("id", "judged_at", "status", "contract_sha256")}
    # Legado: quatro campos idênticos; R1443: vincula também juiz, marca, métricas e observado.
    if "roles" in verdict:
        entry["verdict_sha256"] = _digest(verdict)
    payload = json.dumps(entry, sort_keys=True).encode() + b"\n"
    descriptor = os.open(ledger, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    with os.fdopen(descriptor, "ab") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())


def seal(contract_id: str, references: dict, tolerances: dict, passphrase: str, *,
         roles: dict | None = None, root: Path = ROOT, custody: Path = CUSTODY) -> dict:
    """Guarda a referência cifrada e publica o contrato que a análise terá de cumprir.

    Com ``roles={"sealed_by", "implementer"}`` (R1443), os papéis entram no contrato e passam a ser
    cobertos pelo hash; o selador não pode ser o implementador. É rigor interno, não validação externa.
    """
    folder, sealed = _paths(contract_id, root, custody)
    if folder.exists() or sealed.exists() or _ledger(contract_id, custody).exists():
        raise ValueError("já existe um contrato com esse identificador")
    _check_numbers(references)
    _check_numbers(tolerances, minimum=0)
    if set(references) != set(tolerances):
        raise ValueError("cada métrica precisa de referência e de tolerância")
    if len(passphrase) < 12:
        raise ValueError("a senha precisa de 12 caracteres ou mais")
    sealed_roles = _seal_roles(roles) if roles is not None else None
    for name, value in references.items():
        if files := _files_showing(value, root):
            raise ValueError(f"a referência de {name} já está em {files[0]}: o teste não seria cego")
    secret = {"references": references, "nonce": secrets.token_hex(16)}
    contract = {
        "schema": "guardian-v1",
        "id": contract_id,
        "sealed_at": now(),
        "tolerances": tolerances,
        "secret_sha256": _digest(secret),
    }
    if sealed_roles is not None:
        contract["roles"] = sealed_roles
    salt = secrets.token_bytes(16)
    envelope = {"secret": secret, "contract_sha256": _digest(contract)}
    _write_private(sealed, salt + _cipher(passphrase, salt).encrypt(json.dumps(envelope).encode()))
    dump(folder / "contract.json", contract)
    return contract


def judge(contract_id: str, observed: dict, passphrase: str, *, judged_by: str | None = None,
          reveal: bool = False, root: Path = ROOT, custody: Path = CUSTODY) -> dict:
    """Compara uma única vez. Com ``reveal``, imprime a referência para conferência.

    A referência nunca é gravada em ``verdict.json``: ela só existe na resposta
    devolvida ao terminal da pessoa guardiã. O selo é consumido por renomeação e
    um recibo append-only na custódia impede rejulgar com um selo restaurado.

    Se o contrato declarou papéis (R1443), ``judged_by`` é obrigatório e precisa ser distinto do
    selador e do implementador; o veredito registra os três papéis e marca ``internal_blind_review``.
    Sem papéis no contrato, ``judged_by`` é recusado e o veredito fica idêntico ao de antes.
    """
    folder, sealed = _paths(contract_id, root, custody)
    if not sealed.exists():
        raise ValueError("a referência não está na custódia ou o contrato já foi julgado")
    ledger = _ledger(contract_id, custody)
    if _already_judged(folder, sealed, ledger):
        raise ValueError("este contrato já foi julgado")
    contract = load(folder / "contract.json")
    if contract.get("schema") != "guardian-v1" or contract.get("id") != contract_id:
        raise ValueError("o contrato não corresponde a este identificador")
    blob = sealed.read_bytes()
    if len(blob) < 17:
        raise ValueError("a referência selada está incompleta")
    try:
        envelope = json.loads(_cipher(passphrase, blob[:16]).decrypt(blob[16:]))
        secret = envelope["secret"]
        references = secret["references"]
        sealed_contract_hash = envelope["contract_sha256"]
    except InvalidToken:
        raise ValueError("senha incorreta ou referência adulterada") from None
    except (KeyError, TypeError, ValueError):
        raise ValueError("a referência selada está incompleta") from None
    if sealed_contract_hash != _digest(contract) or _digest(secret) != contract.get("secret_sha256"):
        raise ValueError("o contrato mudou depois de selado")
    _check_numbers(references)
    _check_numbers(contract["tolerances"], minimum=0)
    _check_numbers(observed)
    if set(observed) != set(references) or set(contract["tolerances"]) != set(references):
        raise ValueError("o resultado precisa trazer exatamente as métricas do contrato")
    metrics = {
        name: "pass" if abs(observed[name] - value) <= contract["tolerances"][name] else "fail"
        for name, value in references.items()
    }
    verdict = {
        "schema": "guardian-v1",
        "id": contract_id,
        "judged_at": now(),
        "status": "fail" if "fail" in metrics.values() else "pass",
        "metrics": metrics,
        "observed": observed,
        "contract_sha256": sealed_contract_hash,
        "external_validation": False,
    }
    # R1443: papéis congelados no contrato são copiados para o veredito, com o juiz distinto do
    # selador e do implementador. Validado ANTES do selo ser consumido, para não gastar o selo numa
    # chamada mal formada. Sem papéis no contrato, ``judged_by`` não faz sentido e é recusado.
    contract_roles = contract.get("roles")
    if contract_roles is not None:
        verdict["roles"] = _judge_roles(contract_roles, judged_by)
        verdict["internal_blind_review"] = True
    elif judged_by is not None:
        raise ValueError("este contrato não declarou papéis; não há como registrar um juiz")
    # Reivindica o selo por renomeação atômica ANTES de gravar qualquer coisa: de dois julgamentos
    # concorrentes só um passa daqui; o outro sai sem deixar veredito nem recibo. Depois grava o
    # veredito (sem segredo) e o recibo. Uma interrupção deixa o selo como ``.judging``, nunca
    # reutilizável: recuperar é decisão da pessoa guardiã.
    claim = sealed.with_suffix(".judging")
    try:
        sealed.rename(claim)
    except FileNotFoundError:
        raise ValueError("este contrato já foi julgado") from None
    dump(folder / "verdict.json", verdict)
    _append_judgment(ledger, verdict)
    claim.rename(sealed.with_suffix(".judged"))
    if reveal:
        return {**verdict, "secret": secret}
    return verdict


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Guardião cego do nível L3.")
    parser.add_argument("--custodia", type=Path, default=CUSTODY,
                        help="pasta da referência selada, fora do repositório")
    actions = parser.add_subparsers(dest="action", required=True)
    sealing = actions.add_parser("selar", help="fixa o contrato e guarda a referência")
    sealing.add_argument("id")
    sealing.add_argument("metricas", nargs="+", metavar="METRICA=TOLERANCIA")
    judging = actions.add_parser("julgar", help="compara o resultado, uma única vez")
    judging.add_argument("id")
    judging.add_argument("resultado", type=Path, help='JSON no formato {"metrica": numero}')
    judging.add_argument("--revelar", action="store_true",
                         help="imprime a referência no terminal, sem gravá-la no repositório")
    args = parser.parse_args(argv)
    if not sys.stdin.isatty():
        parser.error("a senha é digitada pela pessoa guardiã, em um terminal")
    try:
        if args.action == "selar":
            tolerances = {name: float(value) for name, _, value in
                          (item.partition("=") for item in args.metricas)}
            references = {name: float(getpass.getpass(f"Referência de {name}: ").replace(",", "."))
                          for name in tolerances}
            passphrase = getpass.getpass("Senha do guardião: ")
            if getpass.getpass("Repita a senha: ") != passphrase:
                raise ValueError("as senhas não coincidem")
            result = seal(args.id, references, tolerances, passphrase, custody=args.custodia)
        else:
            result = judge(args.id, load(args.resultado), getpass.getpass("Senha do guardião: "),
                           reveal=args.revelar, custody=args.custodia)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result.get("status") == "fail")


if __name__ == "__main__":
    raise SystemExit(main())

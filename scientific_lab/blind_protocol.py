"""R1443 — verificação cega com separação de papéis por especialistas do Core.

Atribui os três papéis de uma verificação cega — selador, implementador e juiz — a especialistas
reais e distintos do Core: cards de ``agents/catalog/<id>.md`` e scanners de ``scanners/cli.py``
(``scanner:<chave>``). Recusa colisão de papéis, identificador inexistente e papel cujo card declara
validação externa (contradiz a revisão cega interna).

Limite (A5, inviolável): é rigor **interno**, não validação externa. Mesma conta, mesma máquina e
mesmo ecossistema; um processo com acesso à conta pode forjar selo, veredito e recibo, e a máquina
valida que um identificador corresponde a um especialista real do Core — não que um processo **é**
aquele especialista. O orquestrador é a raiz de confiança. Um modelo pode já conhecer a referência
pelo treinamento. Nada aqui promove nível de evidência nem conta como validação externa.
"""
from __future__ import annotations

import importlib
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
# Identificador de papel: card do catálogo (``scientist-falsification``) ou scanner (``scanner:noological``).
ROLE_ID = re.compile(r"(?:[a-z]+:)?[a-z0-9][a-z0-9_-]{0,63}")
SCANNER_PREFIX = "scanner:"
LIMIT = (
    "Revisão cega interna com separação de papéis, não validação externa: mesma conta, mesma "
    "máquina e mesmo ecossistema. Um processo com acesso à conta pode forjar selo, veredito e "
    "recibo; a máquina valida que um identificador corresponde a um especialista real do Core, não "
    "que um processo é aquele especialista — o orquestrador é a raiz de confiança. Um modelo pode "
    "já conhecer a referência pelo treinamento."
)


def _frontmatter(text: str) -> dict:
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}
    data = yaml.safe_load(parts[1])
    return data if isinstance(data, dict) else {}


def _scanner_registry() -> dict:
    """Mapa chave→informação dos scanners do Core, lido de ``scanners.cli`` (fonte única)."""
    cli = importlib.import_module("scanners.cli")
    registry: dict = {}
    for mapping_name in ("SCANNER_INFO", "SCANNERS_ADICIONAIS"):
        mapping = getattr(cli, mapping_name, None)
        if isinstance(mapping, dict):
            registry.update(mapping)
    return registry


def resolve_role(agent_id: object, *, root: Path = ROOT) -> dict:
    """Resolve um papel para um especialista real do Core; levanta ``ValueError`` se não for.

    Um id simples é um card de ``agents/catalog/<id>.md``; ``scanner:<chave>`` é um scanner de
    ``scanners/cli.py``. Card que declara ``output_contract.external_validation: true`` é recusado.
    """
    if not (isinstance(agent_id, str) and ROLE_ID.fullmatch(agent_id)):
        raise ValueError(f"identificador de papel inválido: {agent_id!r}")
    if agent_id.startswith(SCANNER_PREFIX):
        key = agent_id[len(SCANNER_PREFIX):]
        info = _scanner_registry().get(key)
        if not isinstance(info, dict) or "arquivo" not in info:
            raise ValueError(f"scanner fora do registro do Core: {agent_id}")
        source = info["arquivo"]
        if not (Path(root) / source).is_file():
            raise ValueError(f"o arquivo do scanner não existe na árvore: {source}")
        return {"agent_id": agent_id, "kind": "scanner", "source": source, "external_validation": False}
    card = Path(root) / "agents/catalog" / f"{agent_id}.md"
    if not card.is_file():
        raise ValueError(f"agente fora do catálogo do Core: {agent_id}")
    front = _frontmatter(card.read_text(encoding="utf-8"))
    raw_contract = front.get("output_contract")
    contract = raw_contract if isinstance(raw_contract, dict) else {}
    if contract.get("external_validation") is True:
        raise ValueError(f"{agent_id} declara validação externa; não pode ser papel de revisão cega interna")
    return {"agent_id": agent_id, "kind": "catalog", "source": f"agents/catalog/{agent_id}.md",
            "external_validation": False}


def assign_roles(sealed_by: str, implementer: str, judged_by: str, *, root: Path = ROOT) -> dict:
    """Atribui os três papéis a especialistas reais e distintos do Core.

    Reprova colisão (checada antes de tocar o disco); cada id tem de resolver por ``resolve_role``.
    Devolve a atribuição com o limite textual, ``external_validation: false`` e
    ``internal_blind_review: true``. Não é validação externa.
    """
    ids = {"sealed_by": sealed_by, "implementer": implementer, "judged_by": judged_by}
    if len({sealed_by, implementer, judged_by}) != 3:
        raise ValueError("selador, implementador e juiz precisam ser três especialistas distintos")
    resolved = {role: resolve_role(agent_id, root=root) for role, agent_id in ids.items()}
    return {
        "schema": "blind-roles-v1",
        "roles": ids,
        "resolved": resolved,
        "external_validation": False,
        "internal_blind_review": True,
        "limit": LIMIT,
    }

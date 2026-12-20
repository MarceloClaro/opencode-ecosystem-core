"""Suporte determinístico ao guia de redação fornecido pelo operador (R1467).

Não é uma skill registrada nem um agente: é uma camada de referência e um
workflow exigível usado pelo orquestrador quando o operador pedir redação de
artigo. O prompt legado em ``habilidades/artigos-cientificos/SKILL.md`` e a
skill registrada ``artigo-cientifico-alto-impacto`` permanecem intactos.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
PASTA = ROOT / "habilidades/artigos-cientificos"
GUIA = PASTA / "GUIA-REDACAO-ALTO-IMPACTO.md"
REFERENCIAS = PASTA / "REFERENCIAS-GUIA.json"
PROVENIENCIA = PASTA / "PROVENIENCIA-R1467.json"

CONFIG_HASHES = {
    "opencode.json": "1c055dea8d2c1906799775145c04a142f8763acb1362822075ed142cb5d583d8",
    "federation/activated.json": "f88eff64f56910b35ec0bf461b6c846d1bb3062cc60dd14fda42dcf820a6cbd4",
}

SECOES: list[dict[str, Any]] = [
    {"id": "1", "titulo": "Título: A Primeira Impressão Estratégica",
     "subsecoes": ["1.1", "1.2", "1.3", "1.4"]},
    {"id": "2", "titulo": "Resumo (Abstract): O Cartão de Visita da Pesquisa",
     "subsecoes": ["2.1", "2.2", "2.3", "2.4", "2.5"]},
    {"id": "3", "titulo": "Palavras-chave (Keywords): As Ferramentas de Descoberta",
     "subsecoes": ["3.1", "3.2", "3.3"]},
    {"id": "4", "titulo": "Introdução: Contextualizando e Justificando a Pesquisa",
     "subsecoes": ["4.1", "4.2", "4.3"]},
    {"id": "5", "titulo": "Objetivos da Investigação: Direcionando o Estudo",
     "subsecoes": ["5.1", "5.2", "5.3", "5.4", "5.5"]},
    {"id": "6", "titulo": "Revisão de Literatura: Construindo sobre o Conhecimento Existente",
     "subsecoes": ["6.1", "6.2", "6.3", "6.4", "6.5"]},
    {"id": "7", "titulo": "Materiais e Métodos: Garantindo Rigor e Replicabilidade",
     "subsecoes": ["7.1", "7.2", "7.3", "7.4"]},
    {"id": "8", "titulo": "Resultados: Apresentação Objetiva dos Achados",
     "subsecoes": ["8.1", "8.2", "8.3", "8.4", "8.5"]},
    {"id": "9", "titulo": "Discussão: Interpretando e Contextualizando os Achados",
     "subsecoes": ["9.1", "9.2", "9.3", "9.4", "9.5"]},
    {"id": "10", "titulo": "Conclusão: Síntese Final e Perspectivas Futuras",
     "subsecoes": ["10.1", "10.2", "10.3"]},
    {"id": "11", "titulo": "Referências: Fundamentando a Pesquisa",
     "subsecoes": ["11.1", "11.2", "11.3"]},
    {"id": "12", "titulo": "Agradecimentos (Opcional): Reconhecendo Contribuições",
     "subsecoes": ["12.1", "12.2", "12.3"]},
]

REGRA_WORKFLOW = "Nunca avançar sem aprovação explícita"

PROMESSAS_PROIBIDAS = (
    "aceite garantido",
    "aprovação garantida",
    "nota 10 garantida",
    "Qualis A1 garantido",
    "publicação garantida",
)


class AprovacaoObrigatoria(RuntimeError):
    """Sinaliza tentativa de avanço sem aprovação explícita da seção atual."""


@dataclass
class WorkflowGuia:
    """Estado machine do workflow de uma seção por vez."""

    aprovacoes: list[str] = field(default_factory=list)
    estado: str = "AGUARDANDO_APROVACAO"
    tentativas_bloqueadas: int = 0
    _indice: int = 0

    @property
    def secao_atual(self) -> dict[str, Any]:
        return SECOES[min(self._indice, len(SECOES) - 1)]

    @property
    def indice(self) -> int:
        return self._indice

    def aprovar(self, secao_id: str) -> bool:
        """Registra a aprovação explícita apenas da seção agora em pauta."""
        if self.estado != "AGUARDANDO_APROVACAO":
            return False
        if secao_id != self.secao_atual["id"]:
            return False
        self.aprovacoes.append(secao_id)
        self.estado = "APROVADO"
        return True

    def avancar(self) -> dict[str, Any] | None:
        """Avança uma seção. Sem aprovação, bloqueia e contabiliza a tentativa."""
        if self.estado != "APROVADO":
            self.tentativas_bloqueadas += 1
            raise AprovacaoObrigatoria(
                f"Seção {self.secao_atual['id']} aguardando aprovação explícita"
            )
        self._indice += 1
        self.estado = (
            "CONCLUIDO" if self._indice >= len(SECOES) else "AGUARDANDO_APROVACAO"
        )
        return None if self.estado == "CONCLUIDO" else self.secao_atual


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _contar_chines(texto: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", texto))


def validar_suporte() -> dict[str, Any]:
    """Confere conteúdo, proveniência e isolamento do suporte R1467."""
    guia = GUIA.read_text(encoding="utf-8")
    referencias = json.loads(REFERENCIAS.read_text(encoding="utf-8"))
    proveniencia = json.loads(PROVENIENCIA.read_text(encoding="utf-8"))
    entradas = referencias["referencias"]

    titulos = re.findall(r"^## (\d+)\. ", guia, flags=re.MULTILINE)
    subtitulos = re.findall(r"^### (\d+\.\d+) ", guia, flags=re.MULTILINE)
    subsecoes_esperadas = [
        sub for secao in SECOES for sub in secao["subsecoes"]
    ]
    promessas = [p for p in PROMESSAS_PROIBIDAS if p in guia.lower()]
    caracteres_chineses = _contar_chines(guia)
    hashes_config = {
        nome: _sha(ROOT / nome) == esperado
        for nome, esperado in CONFIG_HASHES.items()
    }

    checagens = {
        "secoes": len(titulos) == 12 and titulos == [s["id"] for s in SECOES],
        "subsecoes": subtitulos == subsecoes_esperadas,
        "referencias": referencias["total"] == 229 and len(entradas) == 229,
        "referencias_auditadas": sum(1 for e in entradas if e["auditado"]) == 0,
        "proveniencia": (
            proveniencia["secoes"] == 12
            and proveniencia["referencias"] == 229
            and proveniencia["sha256"]["guia"] == _sha(GUIA)
            and proveniencia["sha256"]["referencias"] == _sha(REFERENCIAS)
        ),
        "workflow_regra": REGRA_WORKFLOW in guia,
        "promessas_proibidas": promessas == [],
        "caracteres_chineses": caracteres_chineses == 0,
        "config_inalterada": all(hashes_config.values()),
        "sem_skill_registrada": not (
            ROOT / ".opencode/skills/guia-redacao-alto-impacto"
        ).exists(),
    }

    return {
        "spec": "SPEC-935-R1467",
        "secoes": len(titulos),
        "subsecoes": len(subtitulos),
        "referencias": len(entradas),
        "referencias_auditadas": sum(1 for e in entradas if e["auditado"]),
        "promessas_proibidas": promessas,
        "caracteres_chineses": caracteres_chineses,
        "workflow_regra_presente": REGRA_WORKFLOW in guia,
        "hashes_config": hashes_config,
        "checagens": checagens,
        "valido": all(checagens.values()),
    }

# -*- coding: utf-8 -*-
"""
R105 — Agentic Paper Composer
===============================
Sistema agentivo de composicao de manuscritos academicos que integra
outputs de R101 (descoberta), R102 (evidencias), R103 (revisao),
R104 (revisao de manuscrito) para gerar artigo academico completo.

Pipeline: Plan → Write → Format → Verify → Export
"""

import json
import logging
import re
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# ── Templates de Venue ─────────────────────────────────────────────

VENUE_TEMPLATES = {
    "abnt": {
        "name": "ABNT NBR 6023",
        "sections": [
            {"name": "Título", "type": "title", "required": True},
            {"name": "Resumo", "type": "abstract", "required": True},
            {"name": "Introdução", "type": "introduction", "required": True},
            {"name": "Metodologia", "type": "methods", "required": True},
            {"name": "Resultados", "type": "results", "required": True},
            {"name": "Discussão", "type": "discussion", "required": True},
            {"name": "Conclusão", "type": "conclusion", "required": True},
            {"name": "Referências", "type": "references", "required": True},
        ],
        "citation_style": "abnt",
        "language": "pt-BR"
    },
    "apa": {
        "name": "APA 7th Edition",
        "sections": [
            {"name": "Title", "type": "title", "required": True},
            {"name": "Abstract", "type": "abstract", "required": True},
            {"name": "Introduction", "type": "introduction", "required": True},
            {"name": "Method", "type": "methods", "required": True},
            {"name": "Results", "type": "results", "required": True},
            {"name": "Discussion", "type": "discussion", "required": True},
            {"name": "Conclusion", "type": "conclusion", "required": False},
            {"name": "References", "type": "references", "required": True},
        ],
        "citation_style": "apa",
        "language": "en"
    },
    "ieee": {
        "name": "IEEE Transactions",
        "sections": [
            {"name": "Title", "type": "title", "required": True},
            {"name": "Abstract", "type": "abstract", "required": True},
            {"name": "Introduction", "type": "introduction", "required": True},
            {"name": "Proposed Method", "type": "methods", "required": True},
            {"name": "Experimental Results", "type": "results", "required": True},
            {"name": "Discussion", "type": "discussion", "required": False},
            {"name": "Conclusion", "type": "conclusion", "required": True},
            {"name": "References", "type": "references", "required": True},
        ],
        "citation_style": "ieee",
        "language": "en"
    }
}


# ── StructurePlanner ───────────────────────────────────────────────

class StructurePlanner:
    """Planeja a estrutura do manuscrito baseado no venue template."""

    def __init__(self):
        self.templates = VENUE_TEMPLATES

    def plan(self, title: str, venue: str = "apa") -> Dict[str, Any]:
        """Gera outline completo baseado no venue."""
        venue = venue.lower() if venue else "apa"
        if venue not in self.templates:
            venue = "apa"

        template = self.templates[venue]
        sections = []
        for sec_template in template["sections"]:
            sections.append({
                "name": sec_template["name"],
                "type": sec_template["type"],
                "required": sec_template["required"],
                "word_count_goal": self._estimate_word_count(sec_template["type"]),
                "status": "pending"
            })

        return {
            "title": title,
            "venue": venue,
            "venue_name": template["name"],
            "language": template["language"],
            "sections": sections,
            "citation_style": template["citation_style"],
            "total_sections": len(sections)
        }

    def _estimate_word_count(self, section_type: str) -> int:
        """Estima contagem de palavras por tipo de secao."""
        estimates = {
            "title": 15,
            "abstract": 200,
            "introduction": 800,
            "methods": 1200,
            "results": 1000,
            "discussion": 800,
            "conclusion": 400,
            "references": 300,
        }
        return estimates.get(section_type, 500)


DRAFT_NOTICE = (
    "> **DRAFT TEMPLATE, NOT A RESEARCH RESULT.** This text was assembled from the "
    "inputs supplied to the composer. The composer runs no experiment and checks no "
    "source. Every item marked [TO COMPLETE: ...] needs real work and human review."
)

_PENDING_RE = re.compile(r"\[TO COMPLETE: [^\]]+\]")


def _todo(text: str) -> str:
    """Marca uma lacuna que so o autor pode preencher com trabalho real."""
    return f"[TO COMPLETE: {text}]"


def _entity_list(evidence_graph: Optional[Dict]) -> List[Dict]:
    """Entidades do grafo como lista (aceita lista ou dict por id)."""
    entities = (evidence_graph or {}).get("entities") or []
    return list(entities.values()) if isinstance(entities, dict) else list(entities)


# ── SectionWriter ──────────────────────────────────────────────────

class SectionWriter:
    """Monta um rascunho por secao (SPEC-935-R1517).

    So afirma o que esta nos inputs. O que depende de experimento, analise ou
    fonte vira uma pendencia explicita, nunca uma alegacao pronta.
    """

    def write_abstract(self, title: str, discoveries: List[Dict],
                       evidence_graph: Dict) -> str:
        """Escreve o abstract."""
        if discoveries:
            best = max(discoveries, key=lambda d: d.get("fitness", 0))
            parts = [f"This draft examines the hypothesis: {best.get('hypothesis', title)}."]
        else:
            parts = [f"This draft outlines a study on {title}."]

        entities = _entity_list(evidence_graph)
        if entities:
            parts.append(f"The evidence graph supplied has {len(entities)} entries, "
                         "not verified by the composer.")
        parts.append(_todo("main results, with effect sizes and uncertainty"))
        return " ".join(parts)

    def write_introduction(self, title: str, discoveries: List[Dict],
                           evidence_graph: Dict) -> str:
        """Escreve a introducao."""
        lines = [
            "## Introduction\n",
            f"Topic: {title}.",
            _todo("problem statement and research gap, with citations"),
            "",
            "### Related Work",
        ]
        papers = [e for e in _entity_list(evidence_graph) if e.get("type") == "paper"]
        lines.extend(f"- {p.get('title', 'Untitled source')}" for p in papers[:3])
        lines.append(_todo("critical review of prior work"))

        if discoveries:
            lines.append("\n### Hypotheses Under Study\n")
            lines.extend(f"- {d.get('hypothesis', 'Unnamed hypothesis')}"
                         for d in discoveries[:3])
        return "\n".join(lines)

    def write_methods(self, discoveries: List[Dict]) -> str:
        """Escreve a secao de metodos."""
        lines = ["## Methods\n", "### Hypotheses to Test"]
        lines.extend(f"- {d.get('hypothesis', 'Unnamed hypothesis')}"
                     for d in discoveries[:2])
        lines.extend([
            "",
            "### Experimental Setup",
            _todo("data, sample, instruments and procedure actually used"),
            "",
            "### Evaluation Protocol",
            _todo("validation scheme and statistical tests actually applied"),
        ])
        return "\n".join(lines)

    def write_results(self, discoveries: List[Dict],
                      evidence_graph: Dict) -> str:
        """Escreve a secao de resultados."""
        lines = [
            "## Results\n",
            "### Main Results",
            _todo("measured results, with source data"),
        ]
        if discoveries:
            lines.extend(["", "### Internal Hypothesis Ranking",
                          "The scores below are internal search heuristics, "
                          "not experimental measurements."])
            lines.extend(f"- {d.get('hypothesis', 'Unnamed hypothesis')}: "
                         f"heuristic score {d.get('fitness', 0):.2f}"
                         for d in discoveries)
        lines.extend(["", "### Comparative Analysis",
                      _todo("comparison with baselines, if it was performed")])
        return "\n".join(lines)

    def write_discussion(self, discoveries: List[Dict],
                         review: Dict, revisions: List[Dict]) -> str:
        """Escreve a discussao."""
        lines = [
            "## Discussion\n",
            "### Interpretation of Results",
            _todo("interpretation grounded in the measured results"),
        ]
        if review:
            score = review.get("overall_score", 0)
            lines.append(f"\nAn automated internal review scored this draft {score}/100. "
                         "It does not replace external peer review.")
        if revisions:
            applied = sum(1 for r in revisions if r.get("status") == "applied")
            lines.append(f"\nAutomated revision items: {len(revisions)} "
                         f"({applied} marked as applied).")
        lines.extend([
            "",
            "### Limitations",
            _todo("limitations specific to this study"),
            "",
            "### Future Work",
            _todo("next steps that follow from the findings"),
        ])
        return "\n".join(lines)

    def write_conclusion(self, discoveries: List[Dict]) -> str:
        """Escreve a conclusao."""
        lines = ["## Conclusion\n"]
        if discoveries:
            lines.append("Hypotheses considered in this draft:")
            lines.extend(f"{i}. {d.get('hypothesis', 'Unnamed hypothesis')}"
                         for i, d in enumerate(discoveries[:3], 1))
            lines.append("")
        lines.extend([
            _todo("conclusions supported by the results"),
            _todo("data and code availability statement"),
        ])
        return "\n".join(lines)

    def write_all(self, title: str, discoveries: List[Dict],
                  evidence_graph: Dict, review: Dict,
                  revisions: List[Dict]) -> Dict[str, str]:
        """Gera todas as secoes."""
        return {
            "abstract": self.write_abstract(title, discoveries, evidence_graph),
            "introduction": self.write_introduction(title, discoveries, evidence_graph),
            "methods": self.write_methods(discoveries),
            "results": self.write_results(discoveries, evidence_graph),
            "discussion": self.write_discussion(discoveries, review, revisions),
            "conclusion": self.write_conclusion(discoveries),
        }


# ── CitationFormatter ──────────────────────────────────────────────

class CitationFormatter:
    """Formata referencias em ABNT, APA, IEEE."""

    def format(self, ref: Dict[str, Any], style: str = "apa") -> str:
        """Formata uma unica referencia no estilo especificado."""
        style = style.lower() if style else "apa"
        authors = ref.get("authors", ["Author, A."])
        year = ref.get("year", 2026)
        title = ref.get("title", "Untitled")
        journal = ref.get("journal", "")
        volume = ref.get("volume", "")
        pages = ref.get("pages", "")
        publisher = ref.get("publisher", "")
        doi = ref.get("doi", "")

        if style == "abnt":
            return self._format_abnt(authors, year, title, journal,
                                     volume, pages, publisher, doi)
        elif style == "ieee":
            return self._format_ieee(authors, year, title, journal,
                                     volume, pages, publisher, doi)
        else:  # apa default
            return self._format_apa(authors, year, title, journal,
                                    volume, pages, publisher, doi)

    def _format_apa(self, authors: List[str], year: int, title: str,
                    journal: str, volume: str, pages: str,
                    publisher: str, doi: str) -> str:
        """Formata no estilo APA 7th."""
        author_str = ", ".join(authors)
        ref = f"{author_str} ({year}). {title}. "
        if journal:
            ref += f"*{journal}*"
            if volume:
                ref += f", *{volume}*"
            if pages:
                ref += f", {pages}"
            ref += "."
        elif publisher:
            ref += f"{publisher}."
        if doi:
            ref += f" https://doi.org/{doi}"
        return ref

    def _format_abnt(self, authors: List[str], year: int, title: str,
                     journal: str, volume: str, pages: str,
                     publisher: str, doi: str) -> str:
        """Formata no estilo ABNT NBR 6023."""
        author_str = "; ".join(a.upper() for a in authors)
        ref = f"{author_str}. **{title}**. "
        if journal:
            ref += f"{journal}"
            if volume:
                ref += f", v. {volume}"
            if pages:
                ref += f", p. {pages}"
            ref += f", {year}."
        elif publisher:
            ref += f"{publisher}, {year}."
        if doi:
            ref += f" Disponivel em: https://doi.org/{doi}"
        return ref

    def _format_ieee(self, authors: List[str], year: int, title: str,
                     journal: str, volume: str, pages: str,
                     publisher: str, doi: str) -> str:
        """Formata no estilo IEEE."""
        # IEEE: [1] A. Author, "Title," Journal, vol. x, no. y, pp. z, year.
        author_short = [a.split(",")[0] if "," in a else a for a in authors]
        initials = []
        for a in authors:
            parts = a.split(",")
            if len(parts) >= 2:
                last = parts[0].strip()
                first_parts = parts[1].strip().split()
                initials_str = " ".join(p[0] + "." for p in first_parts if p)
                initials.append(f"{initials_str} {last}")
            else:
                initials.append(a)

        author_str = ", ".join(initials)
        ref = f"{author_str}, \"{title},\" "
        if journal:
            ref += f"*{journal}*"
            if volume:
                ref += f", vol. {volume}"
            if pages:
                ref += f", pp. {pages}"
        ref += f", {year}."
        if doi:
            ref += f" doi: {doi}"
        return ref


# ── CrossConsistencyVerifier ───────────────────────────────────────

class CrossConsistencyVerifier:
    """Verifica consistencia interna do manuscrito."""

    def verify(self, sections: Dict[str, str]) -> Dict[str, Any]:
        """Verifica coerencia entre secoes."""
        report = {
            "abstract_intro_coherence": self._check_abstract_intro(
                sections.get("abstract", ""),
                sections.get("introduction", "")
            ),
            "methods_results_alignment": self.verify_methods_results_alignment(
                sections.get("methods", ""),
                sections.get("results", "")
            ),
            "section_flow": self._check_section_flow(sections),
        }
        report["overall"] = all(
            v.get("consistent", False) if isinstance(v, dict) else False
            for v in report.values()
        )
        return report

    def verify_claims_evidence(self, discoveries: List[Dict],
                                evidence_graph: Dict) -> Dict[str, Any]:
        """Separa hipoteses ligadas a apoio no grafo das demais.

        "Verified" significa so que o grafo liga a mesma afirmacao a uma fonte por
        uma relacao de apoio. O fitness nao conta: e uma heuristica de busca.
        """
        def norm(text: Any) -> str:
            return " ".join(str(text or "").lower().split())

        relations = (evidence_graph or {}).get("relations") or []
        if isinstance(relations, dict):
            relations = list(relations.values())
        supported_ids = {
            r.get("source") for r in relations
            if norm(r.get("type")).replace("_", "-") == "supported-by"
        }
        supported = {
            norm(e.get("text")) for e in _entity_list(evidence_graph)
            if e.get("type") == "claim" and e.get("id") in supported_ids
        } - {""}

        verified = []
        unverified = []
        for d in discoveries:
            hypothesis = d.get("hypothesis", "")
            (verified if norm(hypothesis) in supported else unverified).append(hypothesis)

        return {
            "verified_claims": verified,
            "unverified_claims": unverified,
            "verification_rate": round(
                len(verified) / max(len(verified) + len(unverified), 1) * 100, 1
            )
        }

    def verify_methods_results_alignment(self, methods_text: str,
                                          results_text: str) -> Dict[str, Any]:
        """Verifica alinhamento Methods-Results."""
        methods_lower = methods_text.lower()
        results_lower = results_text.lower()

        # Extrai metricas/datasets mencionados
        metrics_in_methods = set(re.findall(r'\d+\s*(?:dataset|experiment|fold)', methods_lower))
        metrics_in_results = set(re.findall(r'\d+\s*(?:dataset|experiment|fold)', results_lower))

        overlap = metrics_in_methods & metrics_in_results
        return {
            "aligned": len(overlap) > 0 or len(metrics_in_methods) == 0,
            "metrics_in_methods": list(metrics_in_methods),
            "metrics_in_results": list(metrics_in_results),
            "overlap": list(overlap)
        }

    def full_report(self, sections: Dict[str, str],
                    discoveries: List[Dict],
                    evidence_graph: Dict) -> Dict[str, Any]:
        """Relatorio completo de consistencia."""
        consistency = self.verify(sections)
        claims = self.verify_claims_evidence(discoveries, evidence_graph)

        verified_count = len(consistency.get("abstract_intro_coherence", {}))
        total_checks = 3  # abstract_intro, methods_results, section_flow

        overall_score = round(
            (claims.get("verification_rate", 0) +
             (100 if consistency.get("overall") else 50)) / 2,
            1
        )

        return {
            "overall_score": overall_score,
            "consistency": consistency,
            "claims_evidence": claims,
            "total_checks": total_checks,
            "passed_checks": sum(
                1 for v in consistency.values()
                if isinstance(v, dict) and v.get("consistent", False)
            )
        }

    def _check_abstract_intro(self, abstract: str, introduction: str) -> Dict[str, Any]:
        """Verifica coerencia Abstract-Introduction."""
        abstract_words = set(abstract.lower().split())
        intro_words = set(introduction.lower().split())
        common = abstract_words & intro_words
        overlap_pct = round(len(common) / max(len(abstract_words), 1) * 100, 1)
        return {
            "consistent": overlap_pct > 10,
            "overlap_pct": overlap_pct,
            "common_terms": list(common)[:10]
        }

    def _check_section_flow(self, sections: Dict[str, str]) -> Dict[str, Any]:
        """Verifica fluxo logico entre secoes."""
        expected_order = ["abstract", "introduction", "methods",
                          "results", "discussion", "conclusion"]
        present = [s for s in expected_order if s in sections]
        return {
            "consistent": len(present) >= 4,
            "sections_found": present,
            "sections_missing": [s for s in expected_order if s not in sections]
        }


# ── OrchestratorComposer ───────────────────────────────────────────

class OrchestratorComposer:
    """Orquestrador completo de composicao de manuscritos."""

    def __init__(self):
        self.planner = StructurePlanner()
        self.writer = SectionWriter()
        self.formatter = CitationFormatter()
        self.verifier = CrossConsistencyVerifier()

    def run(self, title: str = "Untitled",
            discoveries: Optional[List[Dict]] = None,
            evidence_graph: Optional[Dict] = None,
            review: Optional[Dict] = None,
            revisions: Optional[List[Dict]] = None,
            venue: str = "apa",
            keywords: Optional[List[str]] = None,
            references: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """Pipeline completo com retorno estruturado em caso de falha."""
        try:
            return self._run(title, discoveries, evidence_graph, review,
                             revisions, venue, keywords, references)
        except Exception as exc:
            logger.exception("Falha na composição do paper: %s", exc)
            return {
                "status": "error",
                "stage": "paper_composer.run",
                "error": str(exc),
                "manuscript": "",
                "sections": {},
            }

    def _run(self, title: str = "Untitled",
             discoveries: Optional[List[Dict]] = None,
             evidence_graph: Optional[Dict] = None,
             review: Optional[Dict] = None,
             revisions: Optional[List[Dict]] = None,
             venue: str = "apa",
             keywords: Optional[List[str]] = None,
             references: Optional[List[Dict]] = None) -> Dict[str, Any]:
        discoveries = discoveries or []
        evidence_graph = evidence_graph or {}
        review = review or {}
        revisions = revisions or []
        keywords = keywords or []
        references = references or []

        # 1. Plan
        outline = self.planner.plan(title, venue)

        # 2. Write
        sections = self.writer.write_all(
            title, discoveries, evidence_graph, review, revisions
        )

        # Add title to sections
        sections["title"] = title
        if keywords:
            sections["keywords"] = ", ".join(keywords)

        # 3. Format
        formatted_refs = []
        for ref in references:
            formatted = self.formatter.format(
                ref, style=outline["citation_style"]
            )
            formatted_refs.append(formatted)

        sections["references"] = "\n".join(formatted_refs) if formatted_refs else (
            _todo("references actually consulted")
        )
        pending_items = [
            {"section": name, "text": item}
            for name, text in sections.items()
            for item in _PENDING_RE.findall(text)
        ]

        # 4. Verify
        consistency_report = self.verifier.full_report(
            sections, discoveries, evidence_graph
        )

        # 5. Export
        manuscript_parts = [
            f"# {title}",
            "",
            DRAFT_NOTICE,
            "",
            "## Abstract",
            sections.get("abstract", ""),
            "",
            sections.get("introduction", ""),
            "",
            sections.get("methods", ""),
            "",
            sections.get("results", ""),
            "",
            sections.get("discussion", ""),
            "",
            sections.get("conclusion", ""),
            "",
            "## References",
            sections.get("references", ""),
        ]
        manuscript = "\n".join(manuscript_parts)

        # Statistics
        word_count = len(manuscript.split())
        section_counts = {name: len(text.split())
                          for name, text in sections.items()
                          if isinstance(text, str)}

        return {
            "status": "completed",
            "evidence_kind": "template_draft",
            "evidence_eligible": False,
            "human_completion_required": True,
            "pending_items": pending_items,
            "manuscript": manuscript,
            "sections": sections,
            "outline": outline,
            "consistency_report": consistency_report,
            "statistics": {
                "word_count": word_count,
                "section_counts": section_counts,
                "reference_count": len(formatted_refs),
                "venue": venue
            }
        }


# ── API ─────────────────────────────────────────────────────────────

def compose_paper(title: str = "Untitled",
                  discoveries: Optional[List[Dict]] = None,
                  evidence_graph: Optional[Dict] = None,
                  review: Optional[Dict] = None,
                  revisions: Optional[List[Dict]] = None,
                  venue: str = "apa",
                  keywords: Optional[List[str]] = None,
                  references: Optional[List[Dict]] = None) -> Dict[str, Any]:
    """Funcao de conveniencia para compor um paper completo."""
    composer = OrchestratorComposer()
    return composer.run(
        title=title, discoveries=discoveries,
        evidence_graph=evidence_graph, review=review,
        revisions=revisions, venue=venue,
        keywords=keywords, references=references
    )

---
spec_id: SPEC-935-R1346
title: Legendas ABNT e citações com DOI ativo e auditável no artigo de Crateús-CE
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article
status: specified
test_file: tests/test_r1346_legendas_abnt_doi.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1346-CAPTION:
      - tests/test_r1346_legendas_abnt_doi.py::test_caption_delimiter_is_abnt_in_compiled_pdf
    R1346-SOURCE:
      - tests/test_r1346_legendas_abnt_doi.py::test_figure_sources_are_below_caption
      - tests/test_r1346_legendas_abnt_doi.py::test_table_sources_are_below_caption
    R1346-IBGE:
      - tests/test_r1346_legendas_abnt_doi.py::test_no_certified_ibge_norm_claim
    R1346-DOI:
      - tests/test_r1346_legendas_abnt_doi.py::test_all_academic_dois_revalidated_active
    R1346-RELEVANCE:
      - tests/test_r1346_legendas_abnt_doi.py::test_academic_citations_used_in_body
    R1346-PDF:
      - tests/test_r1346_legendas_abnt_doi.py::test_pdf_and_manifest_remain_consistent
---

# SPEC-935-R1346 — Legendas ABNT e citações com DOI ativo e auditável

## Objetivo

Auditar e corrigir o artigo gerado em R1345 quanto a dois pontos solicitados
pelo usuário: (i) legendas de figuras e tabelas no formato da ABNT e (ii)
citações acadêmicas relevantes, com DOI ativo e auditável. Nenhuma conformidade
normativa do IBGE é afirmada sem fonte normativa verificável: o manuscrito
continua declarando que os limiares de classe são decisões deste estudo.

## Critérios de aceitação

1. **R1346-CAPTION**: no PDF compilado, figuras e tabelas aparecem como
   ``Figura N -- ...`` e ``Tabela N -- ...`` (travessão), não com dois-pontos.
2. **R1346-SOURCE**: a fonte de cada uma das seis figuras e das duas tabelas
   aparece em linha própria abaixo da legenda, iniciada por ``Fonte:``. A
   fonte não pode estar colada dentro do argumento de ``\caption``.
3. **R1346-IBGE**: o manuscrito mantém a ressalva de que os limiares não são
   norma certificada do IBGE/INPE e não afirma conformidade normativa atestada.
4. **R1346-DOI**: os cinco DOIs acadêmicos são reconsultados na Crossref REST
   API e cada um registra ``http_status: 200`` e ``revalidated_at`` no recibo
   ``reference_audit.json``. A reconsulta confirma metadados, não endossa o
   manuscrito.
5. **R1346-RELEVANCE**: cada chave acadêmica do ``references.bib`` é citada no
   corpo do manuscrito, fora do módulo de referências.
6. **R1346-PDF**: o PDF é recompilado após as edições e o manifesto conserva
   ``pdf_pages`` e ``pdf_sha256`` coerentes com o arquivo final.
7. ``externally_validated`` permanece ``false`` em todos os manifestos. Nenhuma
   nota, Qualis, aceite, endosso, causalidade ou precisão cartográfica
   certificada é afirmada.

## Fora de escopo

- Novo download de dados, credenciais, produtos Landsat/Sentinel ou fontes
  externas além da Crossref REST API já utilizada em R1345.
- Declaração de conformidade com norma IBGE específica sem recibo verificável.
- Criação de novo perfil de agente (evita deriva de ``opencode.json`` entre
  RED e GREEN).

## Proveniência

- Cinco DOIs: ``10.1038/sdata.2015.66``, ``10.1016/0034-4257(79)90013-0``,
  ``10.1016/S0034-4257(02)00096-2``, ``10.1007/s40808-020-00896-6``,
  ``10.26848/rbgf.v17.6.p4396-4408``.
- Endpoint: ``https://api.crossref.org/works/{doi}``; data de revalidação
  2026-11-28. Respostas 429 por limite de taxa foram repetidas com HTTP 200.

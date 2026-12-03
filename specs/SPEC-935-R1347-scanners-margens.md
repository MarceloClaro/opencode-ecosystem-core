---
spec_id: SPEC-935-R1347
title: Scanners científicos e enquadramento de figuras nas margens no artigo de Crateús-CE
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article
status: specified
test_file: tests/test_r1347_scanners_margens.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1347-SPEC:
      - tests/test_r1347_scanners_margens.py::test_spec_is_loadable_and_declares_anti_overclaim
    R1347-SCANNERS:
      - tests/test_r1347_scanners_margens.py::test_scanner_receipts_are_complete_and_non_certifying
    R1347-CORPUS:
      - tests/test_r1347_scanners_margens.py::test_corpus_hash_matches_retained_manuscript
    R1347-MARGINS:
      - tests/test_r1347_scanners_margens.py::test_margin_audit_reports_all_images_inside_text_area
    R1347-LOG:
      - tests/test_r1347_scanners_margens.py::test_no_overfull_or_underfull_in_build_log
    R1347-IMPROVEMENT:
      - tests/test_r1347_scanners_margens.py::test_hypothesis_and_refutation_criteria_are_explicit
    R1347-PDF:
      - tests/test_r1347_scanners_margens.py::test_pdf_and_manifest_remain_consistent_after_r1347
---

# SPEC-935-R1347 — Scanners científicos e margens do artigo de Crateús-CE

## Objetivo

Atender aos dois acréscimos do usuário sem reabrir o pareamento RED–GREEN do
R1346: (i) executar os scanners disponíveis sobre o manuscrito e registrar
recibos auditáveis, aplicando apenas melhorias ancoradas em achados reais;
(ii) auditar deterministicamente se imagens e elementos gráficos ficam dentro
da área textual delimitada pelas margens ABNT.

## Critérios de aceitação

1. **R1347-SPEC**: a spec carrega no registro e declara anti-overclaim.
2. **R1347-SCANNERS**: `article/scanner_receipts.json` registra as saídas de
   `scientific_reasoning_scan`, `super_rigor_audit` e `DiagnosticPipeline`,
   todas com natureza heurística/local. `scientific_quality_assessed`,
   `scientific_certification`, `publication_allowed`,
   `confidence_promotion_allowed`, `external_validation` e
   `externally_validated` permanecem `false`. `human_review_required` é
   `true`. Nenhuma nota, Qualis, aceite ou endosso é afirmado.
3. **R1347-CORPUS**: o recibo usa `corpus_mode="retained"`, `corpus_id` explícito
   e SHA-256 igual ao corpus real (main.tex mais dez módulos). O hash é
   recalculado após eventual melhoria editorial, para que o recibo descreva o
   texto final.
4. **R1347-MARGINS**: `article/margin_audit.json` registra a área textual
   derivada das margens ABNT declaradas (3 cm esquerda/superior e 2 cm
   direita/inferior), a caixa de cada uma das seis imagens do PDF e
   `all_inside_margins: true`, com tolerância de 1 pt. O PDF permanece com
   objetos não comprimidos para permitir a auditoria.
5. **R1347-LOG**: `build/main.log` não contém `Overfull` nem `Underfull`, e o
   audit registra `overfull_boxes: 0` e `underfull_boxes: 0`.
6. **R1347-IMPROVEMENT**: em resposta à recomendação real dos scanners
   ("explicite hipótese, previsão mensurável e critérios de refutação"), o
   método passa a declarar explicitamente proposição descritiva, previsão
   mensurável e critério de refutação, sem introduzir causalidade, novos números
   ou conclusões sobre mecanismos.
7. **R1347-PDF**: o PDF é recompilado e `article_manifest.json` conserva
   `pdf_pages` e `pdf_sha256` coerentes, além de registrar os hashes dos dois
   recibos. `externally_validated` permanece `false` em todos os manifestos.

## Fora de escopo

- Tratar scores heurísticos dos scanners como qualidade científica, validação
  externa, nota, Qualis, aceite ou endosso.
- Nenhum novo download. Não alterar números reais de R1342/R1344, incluir
  novas fontes, credenciais, Landsat/Sentinel.
- Criar novo perfil de agente ou modificar `opencode.json` no ciclo.

## Proveniência

- Corpus: `main.tex` + módulos `00` a `09` do artigo, concatenados com `\n`.
- Scanners MCP: `scanners-mcp.scientific_reasoning_scan` e
  `scanners-mcp.super_rigor_audit`, entrada limitada ao corpus retido.
- Scanner local: `scanners.pipeline.DiagnosticPipeline.run` com
  `corpus_mode="retained"`, `corpus_id="R1347-article-crateus"`, parâmetros
  sociais neutros (sem orçamento ou contagem de pesquisadores inventados).
- Margens: geometria declarada pela classe `abntex2`/ABNT (3 cm à esquerda e
  acima; 2 cm à direita e abaixo) em papel A4 (595,276 × 841,89 pt).

---
spec_id: SPEC-935-R1351
title: Rigor ampliado, verificação Lean 4 e artigo de exatamente 24 páginas em Crateús-CE
component: projects.agentic_geospatial_adaptation.ndvi_crateus.article
status: specified
test_file: tests/test_r1351_rigor_lean_24paginas.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1351-SPEC:
      - tests/test_r1351_rigor_lean_24paginas.py::test_spec_is_loadable_and_declares_scope
    R1351-LEAN-SOURCE:
      - tests/test_r1351_rigor_lean_24paginas.py::test_lean_sources_exist_and_are_self_contained
    R1351-LEAN-CHECK:
      - tests/test_r1351_rigor_lean_24paginas.py::test_lean_receipt_is_machine_checked
    R1351-LEAN-CLAIMS:
      - tests/test_r1351_rigor_lean_24paginas.py::test_lean_claims_match_numeric_audit
    R1351-NUMERIC:
      - tests/test_r1351_rigor_lean_24paginas.py::test_numeric_audit_recomputes_from_real_rasters
    R1351-PIXELS:
      - tests/test_r1351_rigor_lean_24paginas.py::test_pixel_transition_matrix_is_recomputed
    R1351-SENSITIVITY:
      - tests/test_r1351_rigor_lean_24paginas.py::test_sensitivity_analysis_is_local_and_non_causal
    R1351-METHOD:
      - tests/test_r1351_rigor_lean_24paginas.py::test_method_rigor_sections_are_explicit
    R1351-RESULTS:
      - tests/test_r1351_rigor_lean_24paginas.py::test_results_rigor_tables_are_present
    R1351-DISCLAIMER:
      - tests/test_r1351_rigor_lean_24paginas.py::test_single_disclaimer_and_attribution_are_preserved
    R1351-PAGES:
      - tests/test_r1351_rigor_lean_24paginas.py::test_pdf_has_exactly_24_pages_and_clean_log
    R1351-REANCHOR:
      - tests/test_r1351_rigor_lean_24paginas.py::test_manifest_and_receipts_are_reanchored
    R1351-SCOPE:
      - tests/test_r1351_rigor_lean_24paginas.py::test_no_new_downloads_and_no_overclaim
---

# SPEC-935-R1351 — Rigor ampliado, provas Lean 4 e 24 páginas

## Objetivo

Atender três exigências posteriores ao fechamento de R1351 sem reabrir os
pareamentos RED–GREEN de R1342, R1344, R1345, R1346, R1347 e R1350:

1. aumentar o rigor da investigação, da metodologia e dos resultados com
   auditoria numérica independente, matriz de transição por pixel e análise de
   sensibilidade, sempre ancorada nos rasters locais reais;
2. comprovar em Lean 4, com `machine_checked`, os cálculos auditáveis do
   artigo: área da célula, limites entre centróides, somas por ano, deltas de
   área e pontos percentuais;
3. entregar o manuscrito com **exatamente 24 páginas**, por acréscimo de
   conteúdo substantivo, sem quebra artificial de página e sem repetição vazia.

## Decisões do usuário

- "TEM QUE TER 24 PÁGINAS": o PDF final deve conter exatamente 24 objetos de
  página, verificados no PDF com objetos não comprimidos.
- "USE LEARD 4 PARA COMPROVAR CALCULOS": interpretado como **Lean 4 + Mathlib**,
  com compilação efetiva e recibo `machine_checked: true`. Nenhuma prova é
  declarada verificada sem compilação observada.
- "AUMENTE O RIGOR PARA TODOS AS INVESTIGAÇÃO E RESULTADOS E METODOLOGIA":
  acréscimos devem ser verificáveis e derivados dos mesmos insumos reais.
- A ressalva sobre a classe de menor vigor continua suavizada: uma única
  ocorrência no método, preservando a frase exigida por R1350.

## Critérios de aceitação

1. **R1351-SPEC**: a spec carrega no registro; `externally_validated` permanece `false`.
   Não há novos downloads e nenhuma alegação de
   Qualis, nota, aceite, endosso, causalidade ou validação externa é feita.
2. **R1351-LEAN-SOURCE**: `article/lean/crateus_r1351.lean` existe, usa apenas
   `Mathlib`, declara ao menos oito exemplos/teoremas nomeados com prefixo
   `crateus_`, não contém `sorry`, `admit`, `axiom` ou `by_contra!` sem prova, e
   endereça explicitamente área de célula, limites, somas, deltas e p.p.
3. **R1351-LEAN-CHECK**: `article/lean_proof_receipt_r1351.json` registra
   compilação efetiva: `machine_checked: true`, `exit_code: 0`, versão do Lean,
   comando executado, hashes SHA-256 do fonte e do log, contagem de provas e
   ausência de mensagens de erro no log. `externally_validated` é `false`: a
   verificação é do compilador local, não de terceiros.
4. **R1351-LEAN-CLAIMS**: `article/numeric_audit_r1351.json` registra os valores
   exatos e os limites de arredondamento que as provas Lean verificam, com
   hashes ancorados ao recibo R1350. Nenhum número é inventado.
5. **R1351-NUMERIC**: áreas e transições são recalculadas de modo independente
   a partir dos `modis/*.json.gz` reais e concordam com o recibo numérico.
6. **R1351-PIXELS**: a matriz de transição de rótulos por pixel é recalculada
   dos mesmos rasters para os três pares e concorda com o recibo; a soma da
   matriz por par equivale à área válida, em tolerência de 1 km².
7. **R1351-SENSITIVITY**: `article/sensitivity_r1351.json` documenta sensibilidade
   da regra de classificação a percentis alternativos, com anos selecionados e
   contagens; registra que se trata de análise descritiva local, sem causalidade
   e sem validação externa.
8. **R1351-METHOD**: `modules/03_metodo.tex` explicitam auditoria numérica
   independente, análise de sensibilidade, verificação formal e critério de
   refutação, sem introduzir mecanismo causal.
9. **R1351-RESULTS**: os resultados incluem tabela completa de deltas por classe
   em km² e p.p., matriz de transição por pixel e estatística descritiva da
   série, com fontes e limitações declaradas.
10. **R1351-DISCLAIMER**: a expressão "não é mapeamento pedológico" ocorre
    exatamente uma vez no corpus e permanece em `03_metodo.tex`. A atribuição
    exata "Ujaval Gandhi, Spatial Thoughts, CC BY 4.0, Obra derivada, sem
    endosso." é preservada.
11. **R1351-PAGES**: o PDF `build/artigo_crateus.pdf` contém exatamente 24 páginas,
    log sem `Citation`, `undefined`, `Overfull` ou `Underfull`, e nenhuma quebra
    artificial (`\newpage`, `\clearpage`) acrescentada neste ciclo.
12. **R1351-REANCHOR**: `r1347_corpus.txt`, `scanner_mcp_results.json`,
    `scanner_receipts.json`, `margin_audit.json` e `article_manifest.json` são
    regenerados sobre o estado final; hashes e `pdf_pages` coincidem com os
    arquivos reais.
13. **R1351-SCOPE**: Nenhum download geoespacial novo, nenhum raster sintético,
    nenhuma credencial, nenhum Landsat/Sentinel e nenhuma alteração de spec ou
    teste de ciclos anteriores.

## Fora de escopo

- Alegação de Qualis, nota, aceite, endosso, causalidade, cura ou validação
  externa.
- Modificação das specs e testes de R1342, R1344, R1345, R1346, R1347 e R1350.
- Quebras de página artificiais, texto duplicado ou preenchimento sem conteúdo
  auditável.
- Comando `git commit` sem solicitação explícita do usuário.

## Proveniência

- Rasters MODIS MOD13Q1 e CHIRPS v3.0 já presentes em
  `projects/agentic-geospatial-adaptation/ndvi-crateus/`.
- Recibo ML R1350: `article/ml_areas_r1350.json`.
- Série anual: `analysis_summary.json` e `ndvi_annual.csv` (R1342).
- Mapas: `maps/maps_manifest.json` (R1344).
- Compilador: Lean 4.36.0 e Mathlib obtido pelo cache oficial; verificação
  registrada como local e auditável, não externa.

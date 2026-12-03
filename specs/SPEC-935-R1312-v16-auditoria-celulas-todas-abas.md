---
spec_id: SPEC-935-R1312
title: Auditoria estrutural integral de células v16 e correção de rankings incompatíveis
component: producao_cientifica/auditoria/Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx
status: specified
round_id: R1312
test_file: tests/test_r1312_v16_auditoria_celulas.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1312-STRUCTURE:
      - tests/test_r1312_v16_auditoria_celulas.py::WorkbookAllCellsAuditTests::test_all_explicit_cells_in_all_worksheets_pass_structural_audit
    R1312-RANK-FORMULA:
      - tests/test_r1312_v16_auditoria_celulas.py::FormulaCompatibilityTests::test_rank_formula_builder_uses_countif_without_rank_eq
    R1312-RANK-OOXML:
      - tests/test_r1312_v16_auditoria_celulas.py::WorkbookAllCellsAuditTests::test_rankings_remain_formula_cells_and_have_no_error_caches
    R1312-COHORT:
      - tests/test_r1312_v16_auditoria_celulas.py::WorkbookAllCellsAuditTests::test_paired_cohort_and_unpaired_vgg_are_preserved
---

# SPEC-935-R1312 — Auditoria de todas as células da v16

## Problema

A cópia canônica atual, salva pelo Excel, contém 32 abas e 10.750.853 células
explícitas. A inspeção integral local encontrou 6.388 caches `#NAME?` nas
colunas L/M da aba `V16 Relevancia`: o Excel gravou as fórmulas com
`_xludf.RANK.EQ`. As outras verificações estruturais observadas não apontaram
referências malformadas/duplicadas, células fora de ordem, linhas divergentes,
estilos/tipos inválidos ou fórmulas com parênteses desbalanceados. Os testes
R1308 também assumiam partes XML fixas, ausência de caches e strings inline;
essa suposição deixou de valer depois de a pasta ser salva pelo Excel.

## Escopo

- Auditar todas as células explícitas das 32 abas, não apenas a nova aba de
  relevância: referências, ordem/duplicidade de células e linhas, estilo, tipo,
  referências a shared strings, fórmulas e caches de erro.
- Corrigir a fórmula de ranking no gerador para a forma compatível baseada em
  `COUNTIF`, mantendo desempate determinístico pela ordem das dimensões.
- Corrigir as 6.388 fórmulas L/M e remover somente os caches de erro associados;
  preservar caches válidos, valores e fórmulas das demais células.
- Solicitar cálculo automático completo ao abrir (`calcMode=auto`,
  `fullCalcOnLoad=1`, `forceFullCalc=1`).
- Preservar o workbook canônico salvo pelo Excel; atualizar a cópia Downloads
  apenas se seu hash ainda for o SHA-256 esperado.

## Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | As 32 abas e 10.750.853 células explícitas passam a auditoria de referências, ordenação, unicidade, linhas, estilos, tipos e shared strings | teste R1312 integral |
| AC-2 | Há 86.611 fórmulas totais e 42.420 fórmulas na aba de relevância; a fórmula L/M usa `COUNTIF`, sem `RANK.EQ`/`_xludf` | teste do builder e OOXML |
| AC-3 | Nenhuma célula contém cache de erro; os 6.388 caches inválidos L/M foram removidos sem apagar caches válidos de outras células | teste OOXML integral |
| AC-4 | A pasta solicita recálculo automático completo; nenhuma estatística de relevância é calculada em Python | teste OOXML e inspeção do gerador |
| AC-5 | A coorte comparativa continua com 1.960 pares; 566 registros VGG19 sem par são preservados e excluídos do ranking compartilhado | regressão de alinhamento |
| AC-6 | A cópia canônica e Downloads ficam idênticas após atualização condicional; ZIP/XML íntegros | SHA-256 e teste ZIP/XML |

## Critérios de aceitação executáveis

- `R1312-STRUCTURE` — as células explícitas de todas as abas passam pelas
  verificações OOXML definidas acima, sem erro em cache, e totais de abas,
  células e fórmulas correspondem ao workbook auditado.
- `R1312-RANK-FORMULA` — o gerador emite postos decrescentes por `COUNTIF`,
  desempatados pela ordem da dimensão; não contém `RANK.EQ` ou `_xludf` e não
  grava resultados de relevância fora da planilha.
- `R1312-RANK-OOXML` — as 8.448 células de postos L/M permanecem fórmulas e
  nenhuma mantém cache de erro.
- `R1312-COHORT` — o alinhamento preserva 1.960 pares e 566 VGG19 sem par;
  a fórmula de relevância VGG19 segue limitada pela máscara `SIM`.

## Limites

Não executar Excel/LibreOffice. A auditoria demonstra integridade estrutural
local, não confirma recálculo nativo, ausência de recovery no Excel, importância
condicional da MLP, validade clínica ou generalização.

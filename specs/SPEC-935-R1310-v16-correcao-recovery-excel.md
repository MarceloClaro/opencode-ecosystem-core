---
spec_id: SPEC-935-R1310
title: Corrigir a ordem de células e panes da v16 após recovery do Excel
component: producao_cientifica/auditoria/Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx
status: specified
round_id: R1310
test_file: tests/test_r1310_v16_ooxml_recovery.py
---

# SPEC-935-R1310 — Correção estrutural OOXML da pasta v16 após recovery

## 1. Problema observado

O Excel reportou remoção de informação de células em `sheet22.xml` e reparo de
exibição em `sheet23.xml`, `sheet24.xml`, `sheet26.xml`, `sheet28.xml`,
`sheet29.xml` e `sheet30.xml`. A hipótese local, a confirmar por inspeção OOXML,
é a ordem de células na linha 58 da central (`B58` após `C58`) e configurações de
congelamento inconsistentes com o pane ativo.

## 2. Escopo e limites

- Preservar dados, fórmulas, caches existentes, rótulos, rankings e alinhamento.
- Corrigir somente ordem de células OOXML em linhas afetadas e metadados de
  exibição/freeze panes identificados no log.
- Não executar Excel, LibreOffice, Solver ou VBA neste host. Os gates locais
  demonstram conformidade estrutural, não confirmam que o Excel do usuário
  deixará de emitir recovery.

## 3. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | Células da linha 58 da aba central aparecem em ordem crescente de coluna, sem referências duplicadas | teste OOXML |
| AC-2 | OpenFace/VGG19 têm `xSplit=2`, `ySplit=1`, pane `bottomRight`; predições/ROC usam `ySplit=1`, pane `bottomLeft`. `topLeftCell` e seleções podem refletir rolagem do usuário, desde que permaneçam na região rolável e haja seleção correspondente ao pane ativo | teste OOXML |
| AC-3 | 32 abas, 42.420 fórmulas de relevância sem caches, 8.856 fórmulas legadas preservadas | gate estrutural |
| AC-4 | Workbook canônico e cópia em Downloads têm SHA-256 idêntico após escrita | verificação SHA-256 |
| AC-5 | Nenhum cálculo de relevância é feito fora da planilha; Excel/LibreOffice não é executado | auditoria |

## 4. Risco residual

A validação por XML não substitui a confirmação do usuário ao reabrir no Excel.
Não declarar o recovery resolvido até que o Excel abra a cópia sem gerar novo
log de reparo.

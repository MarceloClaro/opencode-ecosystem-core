---
spec_id: SPEC-935-R1313
title: Forense e correção conservadora do aviso de corrupção do Excel na v16
component: producao_cientifica/auditoria/Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx
status: specified
round_id: R1313
test_file: tests/test_r1313_v16_excel_corruption.py
evidence_contract:
  version: 1
  mode: criterion-runtime-v1
  criteria:
    R1313-PACKAGE:
      - tests/test_r1313_v16_excel_corruption.py::WorkbookPackageTests::test_zip_relationships_and_all_xml_parts_are_well_formed
    R1313-MARKUP-COMPATIBILITY:
      - tests/test_r1313_v16_excel_corruption.py::WorkbookPackageTests::test_markup_compatibility_prefixes_are_declared
    R1313-REPAIR-SCOPE:
      - tests/test_r1313_v16_excel_corruption.py::WorkbookPackageTests::test_repair_preserves_package_inventory_and_rank_formulas
    R1313-COHORT:
      - tests/test_r1313_v16_excel_corruption.py::WorkbookPackageTests::test_comparison_cohort_and_relevance_formulas_remain_unchanged
---

# SPEC-935-R1313 — Forense e correção do alerta de corrupção do Excel

## Problema observado

Após a entrega R1312, o usuário informou que o Excel recusa a abertura do
workbook e o identifica como corrompido. Isso contradiz a inspeção OOXML local
anterior: ZIP e células passaram pelos testes, mas não foi executado Excel nem
LibreOffice. A causa precisa ser localizada no pacote, sem presumir que o aviso
seja falso nem descartar a cópia salva pelo Excel que serviu de base.

## Escopo

- Fazer diagnóstico somente de leitura do pacote atual e dos backups disponíveis;
  identificar a parte OOXML e o mecanismo concreto que pode explicar a recusa.
- Corrigir a causa com a menor alteração possível, preservando todos os dados,
  fórmulas, relações, extensões de namespaces, metadados e entradas não afetadas.
- Evitar reserialização genérica de partes OOXML com construções de
  compatibilidade/extensão que possam ser reescritas ou perder declarações de
  namespace. Preferir patch byte-preserving ou ferramenta que mantenha o markup.
- Manter `COUNTIF` nas fórmulas de ranking, os 1.960 pares e os 566 registros
  VGG19 sem par fora da comparação, e as flags de recálculo automático.
- Preservar uma cópia imutável do artefato recebido antes do reparo; atualizar o
  Downloads somente com precondição de hash e confirmar hash final idêntico.
- Não iniciar Excel ou LibreOffice. A abertura sem aviso de corrupção deverá ser
  confirmada pelo usuário.

## Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | ZIP íntegro, sem membros duplicados, relações internas resolvidas e todas as partes XML/RELS bem-formadas | teste OOXML integral |
| AC-2 | Prefixos usados em atributos de compatibilidade (incluindo `mc:Ignorable`, quando presente) estão declarados no escopo correto; markup de extensão/compatibilidade é preservado | regressão direcionada à causa encontrada |
| AC-3 | O reparo preserva inventário de membros e conteúdo de partes não afetadas; ranking segue com 8.448 fórmulas `COUNTIF`, sem caches de erro | hashes/contagens e teste OOXML |
| AC-4 | Coorte permanece em 1.960 pares e 566 VGG19 sem par; nenhum cálculo de relevância é feito em Python | teste de alinhamento e inspeção de fórmulas |
| AC-5 | Canônico e Downloads têm hash idêntico; o arquivo de entrada não é sobrescrito sem hash esperado | recibo de hashes |
| AC-6 | Testes passam e SpecVerifier valida a entrega sob RED/GREEN pareados | histórico TDD e SpecVerifier |

## Critérios de aceitação executáveis

- `R1313-PACKAGE` — o ZIP não tem duplicatas nem erro CRC; relações de planilha
  são internas e resolvidas; todas as partes XML/RELS são bem-formadas.
- `R1313-MARKUP-COMPATIBILITY` — todo prefixo citado em `mc:Ignorable` e
  `mc:Choice/@Requires` está declarado no escopo do elemento e mapeado ao URI
  correto para os prefixos Microsoft conhecidos.
- `R1313-REPAIR-SCOPE` — permanecem 32 planilhas, 8.448 fórmulas de ranking
  `COUNTIF`, 42.420 fórmulas de relevância, nenhuma célula com cache de erro e
  flags de recálculo automático completo.
- `R1313-COHORT` — continuam 1.960 pares e 566 registros VGG19 sem par; a
  fórmula de relevância VGG19 continua mascarada por `SIM` e nenhuma relevância
  é pré-calculada em Python.

## Limites

Integridade ZIP/XML e conformidade estrutural local não provam que Excel abrirá
sem recuperação. Não executar Excel/LibreOffice; solicitar ao usuário que teste
a cópia final. Não recalcular relevância em Python nem alegar importância
condicional da MLP, validade clínica ou generalização.

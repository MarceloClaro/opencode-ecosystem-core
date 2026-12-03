---
spec_id: SPEC-935-R1299
title: Notas didáticas de cálculo e fórmulas de todas as abas do workbook RNA/TEA (v4)
component: producao_cientifica/auditoria/Redes_Neurais_TEA_Dataset_VBA_REFEITO_v4.xlsm
status: delivered
round_id: R1299
test_file: tests/test_r1299_notas_didaticas.py
---

# SPEC-935-R1299 — notas didáticas por aba e correção das fórmulas de Wilson

## 1. Problema

O usuário pediu, literalmente: “refaça as notas de explicações de como foi calculadas
e as fórmulas contida em cada aba (…) atualize cada passo de cada aba e seja
didático e faça de forma mais adequada”, com o exemplo da fórmula
`=PROCV($G20;$C$11:$F$13;2;FALSO)` explicada argumento por argumento.

Duas lacunas reais foram encontradas no inventário da v3:

1. as 24 abas documentais não têm nenhuma explicação de cálculo porque não contêm
   fórmulas — o guia existente (`GUIA RAPIDO | UX`) não explica fórmula alguma;
2. as 5 abas de RNA têm 19 padrões de fórmula cada uma (63 fórmulas por aba),
   sem nota passo a passo; além disso, `T155`/`T156` ainda contêm a forma
   incorreta do intervalo de Wilson:
   `SQRT(($T$146*(1-$T$146)+1.96^2/(4*$T$145^2))/$T$145)`, isto é, `z²/(4n³)`.
   Os valores em cache están corretos, mas `fullCalcOnLoad="1"` fará o Excel
   recalcular os limites errados na abertura.

## 2. Objetivo

Gerar a v4 com (a) uma aba nova de guia didático cobrindo **todas** as abas e
**todos** os padrões de fórmula reais, e (b) a correção das 10 fórmulas de
Wilson, preservando os valores em cache originais.

## 3. Escopo

### Incluído
- Nova cópia `..._v4.xlsm` a partir da v3 (`4cf8fb17…`), sem sobrescrever v3/v2/REFEITO.
- Nova aba `GUIA DIDATICO | FORMULAS` com sete colunas: PASSO, ABA/SEÇÃO,
  CÉLULA, FÓRMULA REAL, COMO FOI CALCULADO, VALOR OBSERVADO, CUIDADO/LIMITE.
- Cobertura das 30 abas: índice das 24 documentais, mapa de dados comum das
  5 abas de RNA e 19 passos de fórmula replicados para cada uma das 5 arquiteturas.
- Explicação argumento a argumento no estilo pedido pelo usuário, com valores
  concretos extraídos da própria pasta e a função em inglês (XML) e PT-BR.
- Correção de `T155`/`T156` em `sheet16.xml`–`sheet20.xml` para a forma correta
  `SQRT($T$146*(1-$T$146)/$T$145+1.96^2/(4*$T$145^2))`.
- Atualização de `workbook.xml`, rels, `[Content_Types].xml` e `docProps/app.xml`
  para registrar a 30ª aba.
- Inventário determinístico com ElementTree: a versão anterior, baseada em regex,
  capturava apenas o corpo da célula e perdia `t="s"` da tag de abertura, trocando
  `TEA` por `67`; além disso, absorvia a célula seguinte a `<c r="X15" s="215"/>`
  e atribuía a ela o MSE que pertence a `R16`. O inventário também guarda fórmula
  e valor por célula, permitindo sub-passos quando textos exatos divergem dentro
  do mesmo padrão normalizado (caso das quatro métricas `IFERROR`).
- Relatório, gate SDD/TDD e registro de ciclo evolutivo.

### Fora de escopo
- Reexecutar Solver/VBA, integrar imagens, gerar nova estatística inferencial,
  alterar os dados de cache, commit/publicação.
- Alegação de acurácia validada, desempenho pós-correção, validade diagnóstica,
  Qualis, nota, aceite ou revisão externa.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | v3, v2, REFEITO e original preservados com hashes conhecidos | gate |
| AC-2 | v4 é nova, ZIP íntegro, 292 entradas | gate |
| AC-3 | 30 abas; `GUIA DIDATICO | FORMULAS` é a última | openpyxl |
| AC-4 | 19 passos de fórmula por aba de RNA (95 blocos), com nomes das 5 abas | varredura de texto |
| AC-5 | 24 abas documentais nomeadas e classificadas no guia | varredura de texto |
| AC-6 | Fórmulas `VLOOKUP`, `MAX`, `SUMPRODUCT`, `EXP`, `SUMXMY2`, `INDEX`, `MATCH`, `COUNTA`, `COUNTIFS`, `IFERROR`, `SQRT`, `SUM` explicadas | varredura |
| AC-7 | Guia sem células de fórmula (`<f>`), somente texto | XML |
| AC-8 | `T155/T156` das 5 abas com a forma correta de Wilson e mesmos valores em cache | comparação |
| AC-9 | Correção confere numericamente com recálculo independente em Python | tolerância 1e-12 |
| AC-10 | VBA, tabelas, hyperlinks, nomes definidos e abas antigas byte a byte idênticos à v3 | comparação por membro |
| AC-11 | Relações, `r:id`, content types e `app.xml` coerentes com 30 abas | auditoria |
| AC-12 | Gerador determinístico | repetição de hash |
| AC-13 | Relatório registra limites e dependência de reabertura no Excel | relatório |
| AC-14 | Contexto do guia resolve shared strings: `G20='TEA'`, nunca o índice bruto `67`; MSE atribuído a `R16`, não à célula vazia `X15` | varredura de texto |
| AC-15 | Coluna D de `T155/T156` exibe a forma corrigida de Wilson e sinaliza a substituição | varredura de texto |
| AC-16 | `T151`/`T152`/`T153`/`T154` recebem notas distintas: Sensibilidade, Especificidade, VPP e VPN | varredura de texto |
| AC-17 | Inventário usa ElementTree (não regex) e preserva fórmula/valor por célula | código + JSON |

## 5. Limites

O guia é **descritivo**: explica o que as fórmulas fazem e quais valores foram
observados no cache original. Não converte o cache em evidência de desempenho.
A correção de Wilson é uma correção de expressão algébrica, não uma reestimativa.
A ausência do diálogo de reparo na v4 só pode ser afirmada após abertura pelo
operador. Nenhuma promoção de confiança por autoavaliação.

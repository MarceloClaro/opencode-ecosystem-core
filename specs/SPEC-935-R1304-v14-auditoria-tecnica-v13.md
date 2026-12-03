---
spec_id: SPEC-935-R1304
title: v14 — auditoria técnica da v13 do neurônio e da rede neural
component: producao_cientifica/auditoria/Laboratorio_RNA_TEA_v14_Auditoria_Tecnica.xlsx
status: planned
round_id: R1304
test_file: tests/test_r1304_v14_auditoria_tecnica.py
---

# SPEC-935-R1304 — v14 com auditoria técnica da v13

## 1. Problema

O usuário pediu para “ver e melhorar” a v13 do laboratório do neurônio e da rede
neural e escolheu explicitamente o eixo **Técnico+auditoria** e a entrega **v14
separada**. A inspeção estática da v13 mostrou um artefato funcional e rico: ZIP
íntegro, 22 abas, 10 redes, PCA, 2 gráficos, validações, comentários e 674
fórmulas vivas. Também mostrou que quatro células críticas não têm valor em cache
e dependem do recálculo no Excel 365, e que existe arquivo de bloqueio `~$` ao
lado da v13. Não há defeito confirmado que autorize reescrever fórmulas.

## 2. Objetivo

Entregar uma **v14 isolada** que preserve integralmente a v13 e acrescente uma
aba de auditoria técnica com proveniência, contagens verificáveis, mapa de
recálculo, validações da central e limites epistêmicos do neurônio e da rede
neural. Nenhum Excel, Solver, VBA, LibreOffice ou runtime Microsoft será
executado neste host.

## 3. Escopo

### Incluído

- Cópia de proveniência da v13 em `producao_cientifica/auditoria/`, sem alterar
  o original em `/mnt/c/Users/marce/Downloads/`.
- Novo artefato `.xlsx`: `Laboratorio_RNA_TEA_v14_Auditoria_Tecnica.xlsx`.
- Cirurgia determinística no ZIP da v13: preservar **todas** as 102 partes
  originais byte a byte, exceto três partes de metadados que precisam ser
  estendidas: `xl/workbook.xml`, `xl/_rels/workbook.xml.rels` e
  `[Content_Types].xml`.
- Nova parte `xl/worksheets/sheet23.xml`, aba `11 Auditoria tecnica RNA`, com
  texto auditável sobre neurônio, rede neural, hash da v13, contagens,
  `calcPr`, células sem cache, validações e limites.
- Cópia final da v14 em `/mnt/c/Users/marce/Downloads/`, sem sobrescrever a v13.
- Gerador `gerar_v14_r1304.py`, gate `test_r1304_v14_auditoria_tecnica.py`,
  relatório `RELATORIO_R1304.md` e ciclo R1304 em `evolution/cycles.json`.

### Fora de escopo

- Executar Solver, VBA, macro, Excel, LibreOffice ou runtime Microsoft.
- Recalcular, corrigir ou reescrever qualquer fórmula, peso, EQM, época, gráfico,
  nota ou validação existente do neurônio e da rede neural.
- Sobrescrever a v13, a v8 ou qualquer versão anterior.
- Alegação de acurácia, convergência, desempenho, Qualis, nota, aceite ou revisão
  externa.
- Commit, push ou publicação.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | v13 original e cópia de proveniência preservadas com SHA-256 `00931b5e...b80`; v4–v7 intactos | gate |
| AC-2 | v14 é ZIP íntegro, `.xlsx`, com 103 partes e sem `vbaProject.bin` | gate |
| AC-3 | Toda parte original da v13 permanece byte-idêntica, exceto as 3 metadados declaradas | gate |
| AC-4 | Nova aba registrada em `workbook.xml`, `.rels` e `[Content_Types].xml`; XML bem-formado | lxml |
| AC-5 | `openpyxl` abre a v14 com 23 abas; 22 originais na mesma ordem e auditoria no fim | openpyxl |
| AC-6 | `calcPr` preservado com `calcId=0`, `calcMode=auto`, `fullCalcOnLoad=1`, `forceFullCalc=1` | gate |
| AC-7 | Aba de auditoria cita neurônio, rede neural, hash da v13 e contagens 674/2/269/10 | gate |
| AC-8 | Fórmulas, validações, gráficos e notas da v13 preservados na v14 | openpyxl |
| AC-9 | Células críticas sem cache permanecem como evidência de recálculo pendente no Excel | gate |
| AC-10 | Gerador reproduz o mesmo SHA-256 em duas execuções isoladas | gate |
| AC-11 | Cópia da v14 em Downloads existe e é idêntica à canônica; v13 não foi sobrescrita | gate |
| AC-12 | Relatório e ciclo registram R1304, neurônio, rede neural e que Excel/Solver **não foram executados** | artefatos |

## 5. Regra de linguagem

Toda saída desta rodada deve aludir ao **neurônio** e/ou à **rede neural**,
inclusive a aba de auditoria, o relatório, os comentários e as mensagens ao
operador.

## 6. Limites e honestidade epistêmica

A v14 é um contêiner de auditoria, não uma validação científica. A ausência de
valores em cache e a presença de fórmulas `_xlfn`/`_xlpm` serão documentadas como
dependência de recálculo em Excel compatível. Nada nesta rodada prova acurácia,
convergência ou desempenho do neurônio e da rede neural. A abertura sem reparo e
a renderização dos gráficos só podem ser confirmadas pelo operador.

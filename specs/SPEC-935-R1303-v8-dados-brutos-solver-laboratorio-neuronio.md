---
spec_id: SPEC-935-R1303
title: v8 — dados brutos de embeddings, Solver original e laboratório do neurônio
component: producao_cientifica/auditoria/Laboratorio_RNA_Dados_Brutos_e_Solver_v8.xlsm
status: delivered
round_id: R1303
test_file: tests/test_r1303_v8_dados_solver_neuronio.py
---

# SPEC-935-R1303 — v8 com dados brutos, Solver e laboratório do neurônio

## 1. Problema

O usuário observou, com razão, que a v7 (R1302) não continha os dados brutos dos
embeddings das imagens nem o Solver do Excel presentes nas versões anteriores, e
escolheu explicitamente: **“v8 com dados + Solver (Recommended)”**.

A v5 contém 30 abas, incluindo `Dados Brutos | Openface `,
`Dados  brutos| VGG19`, `Escolhidos Ganhos|Openfa `,
`Escolhidos Interação|Openface`, `Interação | Openface`, `DADOS | CACHE 150`,
além de 22 arquivos em `xl/media/` e o `xl/vbaProject.bin` com `SOLVER1` e
`EXECUTAR_TUDO`. A v7 contém o laboratório didático do neurônio e da rede neural,
mas não tem dados brutos, mídia, VBA ou Solver — por decisão explícita da R1302.

## 2. Objetivo

Entregar uma **v8 isolada** que preserve a v5 integralmente e acrescente as 10
abas do laboratório do neurônio e da rede neural da v7, mantendo o `SOLVER1`
original byte a byte. Nenhum Solver, VBA, Excel ou runtime Microsoft será
executado neste host.

## 3. Escopo

### Incluído

- Novo artefato `.xlsm`: `Laboratorio_RNA_Dados_Brutos_e_Solver_v8.xlsm`.
- Cirurgia determinística no ZIP da v5: preservar **todas** as partes originais
  byte a byte, exceto cinco partes de metadados que precisam ser estendidas:
  `xl/workbook.xml`, `xl/_rels/workbook.xml.rels`, `[Content_Types].xml`,
  `xl/styles.xml` e `docProps/app.xml`.
- Preservar `xl/vbaProject.bin` idêntico ao da v5 (`SOLVER1`, `EXECUTAR_TUDO`,
  módulos de planilha) e os 22 arquivos de mídia idênticos.
- Acrescentar as 10 abas do laboratório da v7, com seus gráficos, comentários,
  hiperlinks internos, formatação condicional e estilos remapeados para o
  `styles.xml` da v5.
- Gerador `gerar_v8_r1303.py`, gate `test_r1303_v8_dados_solver_neuronio.py`,
  relatório `RELATORIO_R1303.md` e ciclo R1303 em `evolution/cycles.json`.

### Fora de escopo

- Executar Solver, VBA, Excel, LibreOffice ou qualquer runtime Microsoft.
- Alterar, corrigir ou reescrever as 4 falhas pendentes do gate R1301 na v5.
- Modificar v4, v5, v6 ou v7.
- Commit, push ou publicação.
- Alegação de acurácia, convergência, desempenho, Qualis, nota, aceite ou revisão
  externa.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | v4/v5/v6/v7 preservadas com hashes conhecidos | gate |
| AC-2 | v8 é ZIP íntegro, `.xlsm`, com `vbaProject.bin` byte-idêntico ao da v5 | gate |
| AC-3 | Toda parte original da v5 permanece byte-idêntica, exceto as 5 partes de metadados declaradas | gate |
| AC-4 | Abas de dados brutos (`Dados Brutos \| Openface `, `Dados  brutos\| VGG19`, `Escolhidos Ganhos\|Openfa `, `Escolhidos Interação\|Openface`, `Interação \| Openface`, `DADOS \| CACHE 150`) presentes e byte-idênticas | gate |
| AC-5 | 22 arquivos de mídia preservados, sem mídia nova | ZIP |
| AC-6 | Módulos VBA `SOLVER1` e `EXECUTAR_TUDO` recuperáveis e com o mesmo código da v5; `SetCell:="$R$16"`, `RandomSeed:=1`, `SolverSolve(UserFinish:=True)` | oletools |
| AC-7 | 10 abas do laboratório do neurônio acrescentadas na ordem da v7, nomes ≤31 caracteres e com alusão ao neurônio/rede neural | openpyxl |
| AC-8 | Fórmulas vivas, gráficos, notas, hiperlinks e formatação condicional do laboratório presentes na v8 | ZIP/openpyxl |
| AC-9 | `styles.xml` da v8 = estilos da v5 + fontes/fills/borders/cellXfs da v7, com índices remapeados | gate |
| AC-10 | Partes de metadados alteradas são XML bem-formado | lxml |
| AC-11 | Gerador reproduz o mesmo SHA-256 em duas execuções isoladas | gate |
| AC-12 | Relatório e ciclo registram R1303, neurônio, rede neural e que o Solver **não foi executado** | artefatos |
| AC-13 | v8 carregável por `openpyxl` com `keep_vba=True`; 40 abas; amostra de valor bruto da v5 preservada | openpyxl |

## 5. Regra de linguagem

Toda saída desta rodada deve aludir ao **neurônio** e/ou à **rede neural**,
inclusive o relatório, os comentários e as mensagens ao operador.

## 6. Limites e honestidade epistêmica

A v8 é um contêiner auditável: dados brutos e Solver originais preservados, mais
o laboratório do neurônio. A presença do VBA **não** significa que o Solver foi
executado neste host ou que convergiu. A abertura sem reparo, a vinculação do
botão e a execução real dos 5 Solver só podem ser confirmadas pelo operador no
Excel com o complemento Solver. Nenhuma autoavaliação promove confiança.

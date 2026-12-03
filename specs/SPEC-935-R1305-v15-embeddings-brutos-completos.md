---
spec_id: SPEC-935-R1305
title: v15 — embeddings brutos completos adicionados ao laboratório do neurônio e da rede neural
component: producao_cientifica/auditoria/Laboratorio_RNA_TEA_v15_Embeddings_Completos.xlsx
status: planned
round_id: R1305
test_file: tests/test_r1305_v15_embeddings_completos.py
---

# SPEC-935-R1305 — v15 com embeddings brutos completos

## 1. Problema

O usuário pediu para adicionar na v14 os embeddings brutos completos do
neurônio e da rede neural. A v14 não contém os datasets brutos da v5/v8; a v8
contém as seis abas de embeddings, incluindo `Dados  brutos| VGG19` com cerca de
442 MB de XML descomprimido. Não é seguro alterar a v14 entregue: ela é a base
auditada da R1304.

## 2. Objetivo

Entregar uma **v15 isolada**, `.xlsx` sem VBA, que preserve a v14 e acrescente
os seis conjuntos de embeddings brutos da v8/v5 com todas as dependências
necessárias: tabelas, drawings, mídia, sharedStrings, printerSettings e estilos
fundidos. Nenhum Excel, Solver, VBA, LibreOffice ou runtime Microsoft será
executado neste host.

## 3. Escopo

### Incluído

- Artefato `Laboratorio_RNA_TEA_v15_Embeddings_Completos.xlsx`.
- Seis abas brutas preservadas quanto aos valores: `Dados Brutos | Openface `,
  `Dados  brutos| VGG19`, `Escolhidos Ganhos|Openfa `,
  `Escolhidos Interação|Openface`, `Interação | Openface` e `DADOS | CACHE 150`.
- 19 tabelas, 5 drawings, 22 arquivos de mídia, `sharedStrings.xml` e 1
  `printerSettings.bin` importados da v8.
- Fusão determinística de `styles.xml`: v14 + numFmts/fontes/preenchimentos/
  bordas/cellXfs/dxfs da v8, com índices remapeados nas abas importadas.
- Nova aba `12 Auditoria embeddings RNA` com proveniência e limites.
- Cópia da v15 em Downloads; v14 e v13 permanecem intactas.

### Fora de escopo

- Incluir `vbaProject.bin`, Solver ou comportamento macro na v15.
- Executar Solver, VBA, Excel, LibreOffice ou runtime Microsoft.
- Recalcular pesos, EQM, épocas ou previsões da rede neural.
- Sobrescrever v13, v14 ou versões anteriores.
- Alegação de acurácia, convergência, desempenho, Qualis, nota, aceite ou
  revisão externa.
- Commit, push ou publicação.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | v13, v14, v5 e v8 preservadas com hashes conhecidos | gate |
| AC-2 | v15 é ZIP íntegro, `.xlsx`, sem VBA, com 168 partes | gate |
| AC-3 | Partes da v14 preservadas byte a byte, exceto 4 metadados declarados | gate |
| AC-4 | 30 abas: 23 da v14, 6 brutas na ordem da v8 e auditoria final | openpyxl |
| AC-5 | Abas brutas equivalentes à v8 após remoção de índices `s`; sharedStrings, tabelas, mídias, drawings e printerSettings idênticos | gate |
| AC-6 | `styles.xml` da v15 = v14 + v8 com contagens 8/66/47/58/316/625 | gate |
| AC-7 | Relacionamentos e content types registram sharedStrings, tabelas, drawings e extensões svg/wdp/emf/bin | lxml |
| AC-8 | Drawingrels importados apontam para mídia renomeada, sem colisão com a v14 | gate |
| AC-9 | Aba de auditoria cita neurônio, rede neural, hashes e contagens | gate |
| AC-10 | Gerador reproduz o mesmo SHA-256 em duas execuções isoladas | gate |
| AC-11 | Cópia em Downloads idêntica à canônica; v14 não sobrescrita | gate |
| AC-12 | Relatório/ciclo registram R1305 e que Excel/Solver não foram executados | artefatos |

## 5. Regra de linguagem

Toda saída desta rodada deve aludir ao **neurônio** e/ou à **rede neural**,
inclusive a aba de auditoria, o relatório e as mensagens ao operador.

## 6. Limites e honestidade epistêmica

A v15 é um contêiner de dados, não uma validação científica. Hiperlinks
herdados dos drawings da v8 podem apontar para abas antigas ausentes na v14;
isso será documentado, não silenciado. Nada nesta rodada prova acurácia,
convergência ou desempenho do neurônio e da rede neural. A abertura sem reparo
de um arquivo com a aba VGG19 extensa só pode ser confirmada pelo operador.

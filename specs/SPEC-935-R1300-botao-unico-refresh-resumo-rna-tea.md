---
spec_id: SPEC-935-R1300
title: Macro EXECUTAR_TUDO Incorporada e Atualização Automática de EXPERIMENTOS | RESUMO (v5)
component: producao_cientifica/auditoria/Redes_Neurais_TEA_Dataset_VBA_REFEITO_v5.xlsm
status: delivered
round_id: R1300
test_file: tests/test_r1300_botao_refresh.py
---

# SPEC-935-R1300 — botão único funcional e resumo automático

## 1. Problema

O usuário relatou, após a entrega da v4: “não execulta todos os solver e tabela
não se atualiza automática”, esclarecendo que a tabela pertence à aba
`EXPERIMENTOS | RESUMO`.

A auditoria da v4 confirmou três fatos:

1. `xl/drawings/drawing15.xml` contém um shape com `macro="EXECUTAR_TUDO"`,
   mas o `xl/vbaProject.bin` não contém nenhum `Sub EXECUTAR_TUDO()`. Os módulos
   `Módulo1` e `Módulo2` estão vazios; `Módulo3` contém apenas `SOLVER1`;
   `Módulo4` contém `telaCheia`/`telaNormal`.
2. As células `D7:I11` de `EXPERIMENTOS | RESUMO` são valores gravados, sem
   `<f>`; qualquer reexecução do Solver altera as abas de RNA, mas nunca a tabela.
3. Os textos `A15`, `A20` e `A29` da aba estão desatualizados em relação à v4:
   `A15` diz que a causa da divergência de Wilson “NAO resolvida”; `A20` manda
   importar um `.bas` que nunca foi importado; `A29` diz que a Onda 3 “NAO
   autorizada e NAO executada”, embora R1299 tenha corrigido a expressão textual.

## 2. Objetivo

Gerar a v5, preservando a v4 como evidência, com:

- a macro `EXECUTAR_TUDO` **incorporada ao workbook** (sem importação manual),
  executando `SOLVER1` nas 5 abas em ordem fixa, sem redefinir `SOLVER1`;
- a tabela de `EXPERIMENTOS | RESUMO` recalculada por fórmulas entre abas, com
  valores em cache preservados para manter a aparência anterior;
- textos de proveniência atualizados para refletir R1299/R1300 sem alegação de
  execução, validação ou acurácia pós-correção.

## 3. Escopo

### Incluído
- Nova cópia `..._v5.xlsm` a partir da v4 (`cd3fea12…`), sem sobrescrever v4/v3/v2/REFEITO/original.
- Substituição determinística do stream `VBA/Módulo1` por código contendo
  `Public Sub EXECUTAR_TUDO()`, com `TextOffset` ajustado no `VBA/dir` e
  preenchimento técnico para preservar o tamanho exato do stream MS-OVBA.
- `EXECUTAR_TUDO` valida a existência das 5 abas, executa `SOLVER1` em ordem
  fixa, força recálculo completo, registra horário/resultado na própria aba de
  resumo e retorna a `EXPERIMENTOS | RESUMO`.
- `D7:G11`: `COUNTIFS` sobre `G145:G174` (rótulo) e `R145:R174` (predição) de
  cada aba de RNA.
- `H7:H11`: `(TP+TN)/n` referenciando as próprias colunas D/E/C.
- `I7:I11`: intervalo de Wilson em texto, com `TEXT`/`SUBSTITUTE`, derivado de
  D/E/C; valores em cache idênticos aos da v4.
- Atualização dos textos A15/A20/A21/A29 e acréscimo de bloco `EXECUCAO R1300`
  em A37:A42, sem remover o histórico R1293.
- Relatório, gate SDD/TDD e registro de ciclo evolutivo.

### Fora de escopo
- Reexecutar Solver/VBA neste host (sem Excel/Solver disponível).
- Integrar imagens, gerar nova estatística inferencial, alterar os dados brutos
  `G145:G174`/`R145:R174`.
- Alegação de acurácia validada, desempenho pós-correção, validade diagnóstica,
  Qualis, nota, aceite ou revisão externa.
- Commit, push ou publicação sem autorização explícita.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | v4, v3, v2 e originais preservados com hashes conhecidos | gate |
| AC-2 | v5 é nova, ZIP íntegro, 292 entradas | gate |
| AC-3 | `vbaProject.bin` contém `Sub EXECUTAR_TUDO()` e mantém `Sub SOLVER1()` inalterado | oletools + comparação de stream |
| AC-4 | `SOLVER1` é chamado exatamente 5 vezes, na ordem fixa das abas de RNA | varredura do código VBA |
| AC-5 | Código não redefine `SOLVER1` e não contém `SolverOk`/`SolverSolve` fora dele | varredura |
| AC-6 | `VBA/Módulo1` e `VBA/dir` têm tamanhos idênticos aos da v4; demais streams VBA byte a byte idênticos | comparação OLE |
| AC-7 | `decompress_stream` recupera integralmente o código-fonte do Módulo1 | roundtrip MS-OVBA |
| AC-8 | `D7:G11` contêm `COUNTIFS` com as 5 abas e intervalos `G145:G174`/`R145:R174` | XML |
| AC-9 | `H7:H11` contêm `(D+E)/C` por linha | XML |
| AC-10 | `I7:I11` contêm fórmula de Wilson com `SQRT` e `TEXT`/`SUBSTITUTE` | XML |
| AC-11 | Valores em cache de `D7:I11` permanecem idênticos aos da v4 | openpyxl data_only |
| AC-12 | A20 não pede mais importação de `.bas`; A15/A29 refletem R1299 sem afirmar recálculo | varredura de texto |
| AC-13 | Bloco `EXECUCAO R1300` registra que a execução depende do Excel do usuário | varredura |
| AC-14 | `fullCalcOnLoad="1"` preservado | XML |
| AC-15 | Gerador determinístico, reproduzindo o mesmo SHA-256 | repetição |
| AC-16 | Todos os demais membros do ZIP, exceto `sheet15.xml` e `vbaProject.bin`, são byte a byte idênticos à v4 | comparação por membro |
| AC-17 | Gate R1299, R1298, R1296 e R1293 permanecem verdes | pytest |
| AC-18 | Relatório registra limites e dependência de reabertura no Excel | relatório |

## 5. Limites

A incorporação da macro é uma correção estrutural: o botão passa a ter um
procedimento vinculado. A execução real dos 5 Solver, a ausência do diálogo de
reparo e a atualização visual da tabela só podem ser confirmadas pelo operador
ao abrir a v5 no Excel com o complemento Solver instalado. As fórmulas inseridas
usam os valores em cache original como resultado imediato; elas não convertem
esse cache em evidência de desempenho. Nenhuma promoção de confiança por
autoavaliação.

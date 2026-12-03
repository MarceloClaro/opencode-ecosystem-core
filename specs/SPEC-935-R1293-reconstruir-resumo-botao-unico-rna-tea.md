# SPEC-935-R1293 — Reconstrução de `EXPERIMENTOS | RESUMO` e botão único de Solver (TEA)

**ID:** SPEC-935-R1293
**Data:** 2026-11-22
**Orquestrador:** marceloclaro
**Status:** delivered — AC-1..AC-10 verificados por `tests/test_r1293_reconstrucao_resumo_botao.py` (13/13), incluindo a correção das tabelas órfãs que causaram o reparo. Hash da cópia entregue: `0842155107e11c7205709bba9eb68778299537ab6c1c60786bccc45002fadb86`. Relatórios: `producao_cientifica/auditoria/RELATORIO_R1293.md` e `producao_cientifica/auditoria/RELATORIO_AUDITORIA_REA_REVERSA_R1293.md`.
**Autorização do usuário:** "EXPERIMENTOS | RESUMO deve ser refeita"; "crie um botão de único para executar na sequência cada solver e aba EXPERIMENTOS | RESUMO"; escolhas: reconstruir do zero em cópia nova e botão na própria aba.
**Relacionada:** SPEC-935-R1282, R1291, R1292

## 1. Problema observado

O usuário executou o Solver diretamente no corrigido auditado (`5dbc6e85…`). O Excel reescreveu o pacote para `c416edaf…`, com 145 partes alteradas, `calcChain` recriado, aba `AUDITORIA_M7` removida e VBA recompilado. O estado `5dbc6e85…` não é recuperável byte a byte. O arquivo pós-Solver foi preservado em `backup/...pos_solver_c416edaf.xlsm`.

## 2. Objetivo

Produzir uma **cópia nova**, derivada do backup pré-r1291 intacto (`3320701b…`), com:
1. Ondas 1 e 2 reaplicadas deterministicamente (equivalentes a `aplicar_correcoes.py`);
2. Aba `AUDITORIA_M7` reinserida;
3. Aba `EXPERIMENTOS | RESUMO` refeita como resumo documental, sem afirmações de desempenho validado;
4. Um botão único nessa aba que dispara macro sequencial dos 5 Solvers e retorno à aba.

## 3. Escopo

### Incluído
- Script `reconstruir_resumo_botao.py` com edição mínima de OOXML, sem openpyxl.save.
- Substituição do conteúdo de `xl/worksheets/sheet15.xml` por aba recriada com células inline e estilo existente.
- Botão de formulário via `xl/drawings/drawing15.xml` + `xl/ctrlProps/ctrlProp1.xml` + VML (`xl/drawings/vmlDrawing1.vml`), com `macro="EXECUTAR_TUDO"`.
- Módulo VBA `MODULO_BOTAO_UNICO.bas` com `EXECUTAR_TUDO`: executa `SOLVER1` nas 5 abas em ordem fixa, registra status em cada `AM16`, retorna a `EXPERIMENTOS | RESUMO`.
- Gate SDD/TDD `tests/test_r1293_reconstrucao_resumo_botao.py`.

### Fora de escopo
- Alegação de desempenho, validade diagnóstica, Qualis, nota ou aceite.
- Integração das 30 imagens, edição da fórmula textual do IC (Onda 3).
- Restauração byte a byte de `5dbc6e85…` (impossível após reescrita do Excel).

## 4. Critérios de aceitação

| ID | Critério | Verificação |
|---|---|---|
| AC-1 | Original `1c4c94ab…` e backup pré-r1291 preservados | gate R-01 |
| AC-2 | Estado pós-Solver `c416edaf…` preservado como evidência | R-02 |
| AC-3 | Cópia nova gerada sem modificar arquivos de entrada | R-03 |
| AC-4 | 25 planilhas originais + `AUDITORIA_M7` presentes | R-04 |
| AC-5 | Ondas 1/2 reaplicadas: K20, AG35/AH35, sharedStrings, ribbon, calcChain | R-05 |
| AC-6 | `EXPERIMENTOS | RESUMO` refeita, sem `60 imagens` e sem `1960 imagens` | R-06 |
| AC-7 | Botão único presente em `drawing15.xml` com macro `EXECUTAR_TUDO` | R-07 |
| AC-8 | `MODULO_BOTAO_UNICO.bas` chama `SOLVER1` nas 5 abas em ordem fixa | R-08 |
| AC-9 | ZIP íntegro; gráficos, mídia, tabelas e VBA preservados; 84 tabelas referenciadas e zero órfãs | R-09 |
| AC-10 | Gate R1292 (12/12) e demais verificadores não regredem na cópia nova | R-10 |

## 5. Riscos

- A ABI do Excel para controles de formulário é sensível; se o botão não aparecer, a macro `EXECUTAR_TUDO` continua acessível por `Alt+F8`.
- Reaplicar Ondas 1/2 a partir do backup pode produzir hash diferente de `5dbc6e85…`; o hash será registrado como novo estado.
- O botão executa otimização in-sample; aviso será exibido antes da execução.

## 6. Entrega

Cópia nova em `producao_cientifica/auditoria/Redes_Neurais_TEA_Dataset_VBA_REFEITO.xlsm`, com hash registrado no relatório. Nenhuma promoção de confiança por autoavaliação.

## 7. Auditoria estrutural REA/Reversa (pós-reparo)

A pedido do usuário, o pacote entregue foi auditado estaticamente com REA 6.8.0 (CLI `inspect-artifact`, Evidence `ev_3f9f…`) e com a metodologia Reversa aplicada localmente nas fases *scout* e *archaeologist*. Resultado: ZIP íntegro, 288 entradas idênticas entre REA e `zipfile`, 0 relações quebradas, 0 `r:id` não declarados, 0 órfãos em tabelas/drawings/charts/mídia/comments/VML/printerSettings/externalLinks, 161 nomes definidos sem aba inexistente.

Foram registrados dois achados **preexistentes no original**, não introduzidos por R1293: 17 hyperlinks em drawings com aba inexistente (15 para `Rede Neural |n79|n119|n33|n89|`, 2 para `1. Introdução`) e 1 `externalLink` com `xlPathMissing`. Ambos são dívida técnica de baixa severidade e não foram corrigidos por falta de autorização. O gateway `ecosystem_rea(analyze=...)` falhou por `unsupported_target` (rota JavaScript), e os subagentes Reversa falharam por assinatura OpenCode Go ausente; nenhum desses eventos invalida o pacote.

**Limite:** nenhuma abertura no Excel foi executada; a ausência do diálogo de reparo depende de reabertura pelo operador. Detalhes em `RELATORIO_AUDITORIA_REA_REVERSA_R1293.md`.

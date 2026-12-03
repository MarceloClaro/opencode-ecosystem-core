---
spec_id: SPEC-935-R1296
title: Versão v2 auditável do workbook RNA/TEA — hyperlinks, UX didática e estatística exploratória
component: producao_cientifica/auditoria/Redes_Neurais_TEA_Dataset_VBA_REFEITO_v2.xlsm
status: delivered
round_id: R1296
test_file: tests/test_r1296_v2_ux_estatistica.py
---

# SPEC-935-R1296 — v2 do workbook RNA/TEA

## 1. Diagnóstico

A auditoria R1295 encontrou 17 fragmentos de hyperlink em `xl/drawings/_rels/drawing*.xml.rels`
apontando para destinos inexistentes: 15 para `Rede Neural |n79|n119|n33|n89|`
(2 em cada aba de RNA e 1 em cada uma das cinco abas seguintes) e 2 para
`1. Introdução` (a aba real é `1. INTRODUÇÃO`). Além disso, a aba
`EXPERIMENTOS | RESUMO` reconstruída em R1293 é correta, mas pouco didática, e
não há camada estatística calculada: apenas cache original de desempenho, já
rotulado como não validado. O usuário solicitou explicitamente correção dos
hyperlinks, UX mais didática e "estatisticamente cada resultado calculado e
validado com anova e outros como indice de confianças e correlações".

## 2. Objetivo

Gerar uma **cópia nova** (`..._v2.xlsm`) do REFEITO R1293, sem sobrescrever
nenhum estado anterior, com: (a) zero hyperlinks quebrados; (b) camada de UX
didática; (c) estatística exploratória recalculada a partir do cache original,
com ANOVA, diagnósticos, intervalos de confiança e correlações; (d) Onda 3
autorizada pelo usuário, com registro antes/depois e divergência explícita.

## 3. Decisões do usuário (registradas nesta rodada)

1. Base estatística: **cache original rotulado** — recalcular sobre as 30
   observações por aba; não é desempenho validado nem pós-correção do K20.
2. Onda 3: **autorizada** — editar a fórmula textual do IC e registrar mudança.
3. Imagens: **fora da v2** — usuário fornecerá proveniência, consentimento,
   anonimização, log e referência-padrão em rodada separada.

## 4. Escopo

### Incluído
- Cópia determinística do pacote REFEITO (`0842155107…`) para novo nome.
- Remapeamento dos 17 hyperlinks: 15 → `EXPERIMENTOS | RESUMO` (topologia
  `n79|n119|n33|n89` não existe no workbook; redirecionamento documental, não
  equivalência semântica); 2 → `1. INTRODUÇÃO` (correção de caixa).
- Novas abas: `GUIA RAPIDO | UX`, `DADOS | CACHE 150`, `ESTATISTICA | DIAGNOSTICO`.
- Cálculo com `numpy`/`scipy`: Wilson, t-Student, ANOVA de um fator, Levene,
  Kruskal-Wallis, qui-quadrado, Cramér's V, point-biserial/Pearson com Fisher z.
- Edição da nota textual do IC em `AUDITORIA_M7!A25`, com antes/depois.
- Gate SDD/TDD próprio e auditoria estrutural do ZIP resultante.

### Fora de escopo
- Execução de Solver, VBA, Excel, LibreOffice ou qualquer motor externo.
- Integração das 30 imagens.
- Alegação de acurácia validada, desempenho pós-correção, validade diagnóstica,
  superioridade de arquitetura, Qualis, nota, aceite ou revisão externa.
- Commit, push ou publicação.

## 5. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | Original, pré-r1291, pós-Solver e REFEITO preservados com hashes inalterados | gate R1296 + R1293 |
| AC-2 | Saída é arquivo novo, ZIP íntegro e distinto da base | `test_v02_*` |
| AC-3 | Exatamente 17 remapeamentos e zero fragmentos antigos no pacote | contagem no gate |
| AC-4 | Todos os alvos de hyperlink internos existem como aba | validação por conjunto de nomes |
| AC-5 | 29 planilhas, botão único preservado, `SOLVER1` não redefinido | gate R1296 + R1293 |
| AC-6 | Aba `DADOS | CACHE 150` contém 150 observações rastreáveis | contagem de linhas |
| AC-7 | ANOVA, Levene, Kruskal, qui-quadrado, ICs e correlações presentes com números finitos | leitura por openpyxl |
| AC-8 | Onda 3 registra antes/depois e declara divergência sem apagar o histórico | `AUDITORIA_M7!A25` + nota |
| AC-9 | Nenhuma imagem integrada; nenhuma alegação de validação externa | varredura de strings |
| AC-10 | Gerador determinístico: mesmo hash em execuções repetidas | subprocess no gate |
| AC-11 | Gate R1293 permanece verde | 13 passed |

## 6. Método estatístico e limites

- Unidade: observação por imagem (30 por arquitetura, 150 no total).
- Desfecho de acerto: 1 se `G145:G174 == R145:R174`, 0 caso contrário.
- ANOVA de um fator sobre acerto ~ arquitetura; Levene (center=median) como
  diagnóstico; Kruskal-Wallis como sensibilidade quando a homocedasticidade falha.
- Qui-quadrado 5×2 e Cramér's V para a natureza categórica do desfecho.
- IC Wilson para proporções; IC t-Student para médias; Fisher z para correlações.
- Correlações: point-biserial entre escore `K` e rótulo/correção; Pearson entre
  `K` e `o3` (`Q`). Todas descritivas, in-sample, sem ajuste para multiplicidade.
- **Limite**: ANOVA sobre variável binária é linear-probabilidade aproximada;
  qui-quadrado é o teste primário. Nenhum teste aqui valida diagnóstico clínico,
  generalização ou desempenho do modelo corrigido. Múltiplos testes sem correção são
  exploratórios.

## 7. Entrega

Gerador `producao_cientifica/auditoria/gerar_v2_r1296.py`, módulo
`producao_cientifica/auditoria/estatistica_r1296.py`, gate
`tests/test_r1296_v2_ux_estatistica.py`, relatório
`producao_cientifica/auditoria/RELATORIO_R1296.md` e ciclo R1296 em
`evolution/cycles.json`. Nada foi commitado ou publicado.

## 8. Evidências observadas

- Saída v2: `a7babead5ceb68e48d35dca0dc664ae18cab6e37cac0f83de11987da529cc2ef`.
- Gate v2: 12 passed; gate R1293: 13 passed; `doctor`: 16 passed / 6 warned / 0 failed.
- 17 remapeamentos (15 + 2), zero fragmentos antigos, zero hyperlinks internos
  inválidos, zero relações quebradas, zero `r:id` não declarados, zero tabelas
  órfãs, 291 entradas no ZIP (288 + 3 novas abas).
- Onda 3: `[0,758863; 0,950323]` → Wilson recalculado `[0,743789; 0,9654]`;
  causa identificada como `z²/(4n³)` na fórmula textual antiga.
- REA CLI indisponível nesta sessão; auditoria da v2 feita com `zipfile` de
  forma determinística. Nenhuma abertura no Excel foi realizada.

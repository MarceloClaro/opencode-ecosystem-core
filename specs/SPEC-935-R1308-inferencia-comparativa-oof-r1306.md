---
spec_id: SPEC-935-R1308
title: Relevância formula-driven das dimensões de embedding R1306
component: producao_cientifica/auditoria/Laboratorio_RNA_TEA_v16_Comparativo_OpenFace_VGG19_Hibrida.xlsx
status: specified
round_id: R1308
test_file: tests/test_r1308_inferencia_oof_r1306.py
---

# SPEC-935-R1308 — Relevância de embeddings calculada por fórmulas na planilha

## 1. Pergunta

Identificar quais dimensões dos embeddings brutos OpenFace e VGG19 apresentam
maior associação univariada com a classe TEA/NAO_TEA, calculando escores e rankings
por fórmulas do Excel, atualizados automaticamente quando a pasta de trabalho
recalcular. A análise deve preservar o pareamento definido em R1306.

## 2. Entradas e limites

- Fonte local: as abas de atributos brutos da v16, com 1.960 amostras OpenFace e
  2.526 VGG19. Para ranking comparável, VGG19 deve usar apenas as 1.960 linhas
  pareadas por categoria + nome da imagem; as 566 sem par permanecem preservadas,
  mas fora da comparação compartilhada.
- As fórmulas da nova aba `V16 Relevancia` calculam, por dimensão, médias por
  classe, diferença média, correlação ponto-bisserial assinada, valor absoluto,
  Cohen d e posto dentro da modalidade e global.
- Não inserir valores numéricos calculados em Python como resultados; as células
  de estatística e ranking são fórmulas Excel com recálculo automático.
- Não há identificador de participante; a associação é por imagem e não corrige
  possível agrupamento por pessoa.
- Proibido alegar importância condicional do MLP, contribuição causal, seleção de
  atributos validada, generalização ou validade clínica.

## 3. Plano da planilha

1. Adicionar uma planilha finita, `V16 Relevancia`, com 4.224 dimensões: 128
   OpenFace + 4.096 VGG19 pareadas.
2. Codificar TEA=1/NAO_TEA=0. Calcular `r_pb` pela expressão de Pearson com
   somas-produto (algebricamente equivalente a `CORREL(x,y)` para rótulo binário),
   `|r_pb|` para ordenação e Cohen d assinado para escala padronizada.
3. Usar média TEA/NAO_TEA e `Δ média = média_TEA − média_NAO_TEA` para expor a
   direção. As estatísticas VGG19 aplicam a máscara `SIM` da aba
   `V16 Alinhamento`, excluindo os 566 registros sem par.
4. Gerar ranking de posto único por modalidade e global, além de listas Top 20
   com fórmulas `INDEX/MATCH` que referenciem os escores calculados, nunca valores
   fixos.
5. Incluir nota de que associação univariada não é importância condicional do
   classificador: correlação pode ser redundante e não mede ganho incremental ou
   interação entre atributos.
6. Solicitar recálculo automático ao abrir (`calcMode=auto`, `fullCalcOnLoad=1`);
   não executar Excel/LibreOffice no ambiente de geração.

## 4. Critérios de aceitação

| ID | Critério | Evidência |
|---|---|---|
| AC-1 | Nova aba contém 4.224 dimensões: 128 OpenFace e 4.096 VGG19; fonte VGG usa máscara das 1.960 linhas pareadas | gate OOXML |
| AC-2 | Média por classe, delta, correlação ponto-bisserial, valor absoluto, Cohen d e ranking são fórmulas Excel, sem resultado numérico hard-coded | gate de fórmulas |
| AC-3 | Ranking modular/global é único e Top 20 usa INDEX/MATCH para apontar à dimensão correta | testes |
| AC-4 | Workbook solicita recálculo automático; nenhuma fórmula de relevância foi calculada em Python ou por Excel no host | OOXML/auditoria |
| AC-5 | Central e guia autodidata apontam para a aba e definem interpretação de r_pb/Cohen d e direção | gate textual |
| AC-6 | Guia/relatório declaram associação univariada, possível redundância, ausência de ID de participante e falta de importância condicional/validade clínica | gate textual |
| AC-7 | Nenhum record_id, caminho ou valor bruto de imagem é inserido na nova aba/relatório; dados não são enviados a executores externos | teste/auditoria |

## 5. Decisão interpretativa

O ranking identifica dimensões com associação linear isolada ao rótulo na coorte
pareada. Ele não demonstra que a dimensão melhora o MLP, não controla correlação
entre dimensões e não constitui feature importance do modelo. Importância
condicional ou permutation importance exigiria avaliar/reexecutar o classificador;
esta entrega não fará essa alegação.

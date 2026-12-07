---
spec_id: SPEC-935-R1434
title: Roteamento por calibração — Brier por agente e categoria alimentando o TrustEngine
component: trust.trust_engine; mci.confidence_calibrator; benchmarks.autonomy_harness
status: proposed
test_file: tests
depends_on:
  - SPEC-935-R1431
  - SPEC-007
---

# SPEC-935-R1434 — Roteamento por calibração (rascunho)

## Ideia

Hoje o `TrustScorer` aprende com o resultado (sucesso ou falha). Um agente que
acerta por sorte e um que acerta sabendo quando não sabe recebem o mesmo
crédito. A proposta é medir a **calibração** (Brier e ECE) por agente e
categoria nas avaliações do harness e usá-la no roteamento.

## Regras propostas

1. Fonte única: os relatórios do harness (dev) gravados pelo gate R1431. A
   autoavaliação do agente nunca entra.
2. Mínimo de 30 respostas com confiança por par (agente, categoria) antes de
   qualquer efeito no roteamento.
3. O roteamento escolhe entre os agentes elegíveis pelo menor Brier, com
   exploração limitada (ε ≤ 0,1) para não congelar a escolha.
4. Nenhum efeito sobre `confidence_ledger` nem sobre o estado epistêmico de
   claims científicos.

## Critérios previstos

- C1: Brier/ECE por par reproduzível a partir dos relatórios com hash.
- C2: abaixo de 30 amostras, o roteamento não muda.
- C3: um agente com autoavaliação inflada não ganha prioridade.

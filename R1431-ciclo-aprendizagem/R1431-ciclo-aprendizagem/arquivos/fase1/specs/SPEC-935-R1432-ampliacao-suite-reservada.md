---
spec_id: SPEC-935-R1432
title: Ampliação da suíte reservada com tarefas científicas de ponta a ponta e nova trava
component: benchmarks.autonomy_tasks; benchmarks.autonomy_suite.lock; benchmarks.learning_dev_tasks
status: proposed
test_file: tests
depends_on:
  - SPEC-935-R1431
  - SPEC-935-R1105
---

# SPEC-935-R1432 — Ampliação da suíte reservada (rascunho)

## Problema

Com 13 tarefas heldout, o gate R1431 só promove uma lição com pelo menos 5
vitórias e nenhuma derrota. Quase toda lição real fica `inconclusive`. As
tarefas também são curtas e fechadas: não medem pesquisa científica.

## Proposta

1. Chegar a **≥ 100 tarefas heldout** e **≥ 100 dev**, sem sobreposição de
   fonte, distribuídas por categoria e risco (meta: ≥ 25% `high`).
2. Novas categorias, todas com gabarito verificável:
   - `meta_analysis_reproduction`: recalcular k, OR/RR, tau², Q e I² de
     meta-análises públicas a partir dos dados primários (o caso BCG já validado
     é o modelo); a resposta é numérica com tolerância declarada;
   - `seeded_error_detection`: manuscritos sintéticos com erro plantado
     (estatística, citação inexistente, desenho incompatível com a conclusão);
     a resposta é o id do erro;
   - `grade_rating`: classificar a certeza da evidência com justificativa por
     domínio;
   - `retraction_screening`: identificar estudo retratado numa lista de
     referências (a fonte do gabarito precisa ter data de corte).
3. Uma tolerância numérica por tarefa (`expected.tolerance`) exige estender
   `_is_correct` no harness, numa spec separada ou nesta.
4. Nova trava gerada **por decisão humana registrada**. O orçamento de heldout
   recomeça porque o hash muda. O histórico da trava anterior é preservado em
   `benchmarks/autonomy_suite.lock.history`.

## Critérios previstos

- C1: ≥ 100 tarefas por split, validadas por `validate_tasks`, sem vazamento.
- C2: cada tarefa de reprodução cita a fonte primária com DOI e hash do
  arquivo de dados.
- C3: o adaptador perfeito (gabarito) atinge 100% e o adaptador nulo
  (abstém-se sempre) passa em zero tarefas `answer`; isso confere o oráculo.
- C4: a nova trava confere, e a trava anterior está no histórico.

## Fora de escopo

Gerar tarefas automaticamente por LLM sem revisão humana do gabarito.

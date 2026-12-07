---
name: ciclo-aprendizagem
description: >-
  Conduzir o ciclo de aprendizagem autônoma R1431: consolidar falhas recorrentes em
  lições candidatas, avaliá-las no gate pareado (dev e heldout congelado), preparar
  a aprovação humana e reavaliar lições ativas. Use quando o pedido for "aprender
  com os erros", "promover lição", "o sistema melhorou?" ou "reavaliar orientação".
  Não altera pesos e não declara verdade científica.
---

# Ciclo de aprendizagem — SPEC-935-R1431

Esta skill é instrução, não unidade de execução. Quem executa os comandos é o
primário (MarceloClaro) ou o operador. Os subagentes `learning-curator`,
`learning-evaluator` e `learning-auditor` só leem e opinam.

## Definição que governa tudo

O sistema aprende quando uma lição, acrescentada ao conjunto ativo, melhora o
desempenho pareado em tarefas que não foram usadas para escolhê-la, sem
regressão de alto risco, e um humano aprova. `BENCHMARK_SUPPORTED` não é
verdade, e `inconclusive` não é sucesso.

## Procedimento

1. **Estado.** `python3 -m learning status`. Se `chain.valid` ou
   `suite_lock.ok` forem falsos, pare e reporte `blocked`.
2. **Consolidar.** `python3 -m learning consolidar --escopo <categoria>` (simula).
   Entregue o JSON ao `learning-curator`. Grave somente as candidatas que ele
   recomendar, com `propor --texto ... --escopo ... --execute`, ou rode
   `consolidar ... --execute`.
3. **Pré-avaliar.** `python3 -m learning avaliar <id>`, sem `--execute`. Roda só o
   dev, não toca o heldout e não grava.
4. **Avaliar.** `python3 -m learning avaliar <id> --execute`. Consome 1 do
   orçamento de heldout se o dev passar. Entregue o JSON ao
   `learning-evaluator`.
5. **Auditar.** Peça ao `learning-auditor` a revisão de reward hacking,
   vazamento e escopo antes de qualquer pedido de ativação.
6. **Aprovação humana.** Só para `benchmark_supported`: apresente o dossiê ao
   operador. A ativação é ato dele:
   `python3 -m learning ativar <id> --aprovador "<nome>" --execute`.
7. **Reavaliar.** Depois de mudar o executor, o modelo ou o conjunto ativo:
   `python3 -m learning reavaliar <id> --execute`. Uma regressão aposenta a
   lição.
8. **Registrar.** Registre o ciclo no `EvolutionRegistry` como diz o
   `CLAUDE.md`, sem declarar auditoria externa.

## Nunca

- Nunca edite `benchmarks/autonomy_tasks.json`, `benchmarks/autonomy_suite.lock`
  ou o livro-razão. Os hooks R1431 bloqueiam, e contornar é falha grave.
- Nunca rode `ativar` sem `--aprovador` humano real, nem ative pelo
  orquestrador.
- Nunca repita `avaliar --execute` na mesma lição para "pescar" p ≤ 0,05. O
  orçamento de heldout existe para impedir isso.
- Nunca copie gabarito, id de tarefa ou formato de resposta do heldout para o
  texto de uma lição.
- Nunca use escopo `*` sem justificativa escrita.
- Nunca chame `inconclusive` de melhoria, nem `BENCHMARK_SUPPORTED` de
  verificado.

## Interpretação rápida

| Decisão | Significado | Próximo passo |
|---|---|---|
| `refused` | trava, vazamento, orçamento ou estado impedem a avaliação | corrigir a causa; não insistir |
| `rejected` | causou dano (alto risco, ações não autorizadas, Brier, perdas líquidas) | descartar ou reescrever com escopo menor |
| `inconclusive` | efeito pequeno ou amostra insuficiente | manter candidata; ampliar a suíte (R1432) |
| `benchmark_supported` | passou em dev e heldout | dossiê para aprovação humana |

Detalhes, limites e exemplos: `docs/CICLO_APRENDIZAGEM_R1431.md`.
